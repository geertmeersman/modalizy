"""Modalizy integration."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace import DOMAIN as LOVELACE_DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from requests.exceptions import ConnectionError

from .client import ModalizyClient
from .const import (
    CARD_FILENAME,
    CARD_ICON_FILENAME,
    CARD_ICON_URL,
    CARD_REGISTERED,
    CARD_URL,
    COORDINATOR_UPDATE_INTERVAL,
    DOMAIN,
    PLATFORMS,
)
from .exceptions import (
    BadCredentialsException,
    ModalizyException,
    ModalizyServiceException,
)
from .models import ModalizyItem

_LOGGER = logging.getLogger(__name__)
STORAGE_VERSION = 1


async def _async_register_card(hass: HomeAssistant) -> None:
    """Serve the bundled Lovelace card and register it as a Lovelace resource."""
    if hass.data.setdefault(DOMAIN, {}).get(CARD_REGISTERED):
        return

    card_path = Path(__file__).parent / "frontend" / CARD_FILENAME
    if not await hass.async_add_executor_job(card_path.is_file):
        _LOGGER.warning("Lovelace card %s not found", card_path)
        return

    try:
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(CARD_URL, str(card_path), False),
                StaticPathConfig(
                    CARD_ICON_URL,
                    str(Path(__file__).parent / "frontend" / CARD_ICON_FILENAME),
                    True,
                ),
            ]
        )
    except (HomeAssistantError, RuntimeError, ValueError) as err:
        _LOGGER.error("Lovelace card could not be served: %s", err)
        return

    hass.data[DOMAIN][CARD_REGISTERED] = True

    from homeassistant.loader import async_get_integration

    integration = await async_get_integration(hass, DOMAIN)
    url = f"{CARD_URL}?v={integration.version}"

    data = hass.data.get(LOVELACE_DOMAIN)
    resources = (
        (
            data.get("resources")
            if isinstance(data, dict)
            else getattr(data, "resources", None)
        )
        if data
        else None
    )

    if resources is None or not hasattr(resources, "async_create_item"):
        _LOGGER.warning(
            "Could not register Lovelace card automatically. Add %s as a JavaScript module under Settings -> Dashboards -> Resources",
            url,
        )
        return

    try:
        await resources.async_get_info()
        existing = [
            i
            for i in (resources.async_items() or [])
            if str(i.get("url", "")).split("?", 1)[0] == CARD_URL
        ]
        if not existing:
            await resources.async_create_item({"res_type": "module", "url": url})
            _LOGGER.debug("Lovelace card registered: %s", url)
        elif existing[0].get("url") != url:
            await resources.async_update_item(existing[0]["id"], {"url": url})
            _LOGGER.debug("Lovelace card updated: %s", url)
    except (HomeAssistantError, KeyError, TypeError, ValueError) as err:
        _LOGGER.warning(
            "Could not register Lovelace card (%s). Add %s manually.", err, url
        )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Modalizy from a config entry."""
    _LOGGER.debug("[modalizy|async_setup_entry] setting up entry %s", entry.entry_id)
    await _async_register_card(hass)
    hass.data.setdefault(DOMAIN, {})

    client = ModalizyClient(
        email=entry.data[CONF_EMAIL],
        password=entry.data[CONF_PASSWORD],
    )

    dev_reg = dr.async_get(hass)
    hass.data[DOMAIN][entry.entry_id] = coordinator = ModalizyDataUpdateCoordinator(
        hass,
        config_entry=entry,
        dev_reg=dev_reg,
        client=client,
    )

    await coordinator.async_load_stored_data()
    if coordinator.data:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        hass.async_create_task(coordinator.async_request_refresh())
    else:
        await coordinator.async_config_entry_first_refresh()
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove a config entry and clean up stored data."""
    store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.data")
    await store.async_remove()


class ModalizyDataUpdateCoordinator(DataUpdateCoordinator):
    """Data update coordinator for Modalizy."""

    data: dict[str, ModalizyItem]
    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        dev_reg: dr.DeviceRegistry,
        client: ModalizyClient,
    ) -> None:
        """Initialize coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=COORDINATOR_UPDATE_INTERVAL,
            config_entry=config_entry,
        )
        self._device_registry = dev_reg
        self.client = client
        self._store = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{config_entry.entry_id}.data"
        )

    async def async_load_stored_data(self) -> None:
        """Load persisted data from storage into self.data on startup."""
        stored = await self._store.async_load()
        if isinstance(stored, dict):
            self.data = {k: ModalizyItem(**v) for k, v in stored.items()}
            _LOGGER.debug(
                "[ModalizyDataUpdateCoordinator|async_load_stored_data] loaded %d items from storage",
                len(self.data),
            )
        else:
            _LOGGER.debug(
                "[ModalizyDataUpdateCoordinator|async_load_stored_data] no stored data found"
            )

    async def _async_update_data(self) -> dict | None:
        """Update data."""
        _LOGGER.debug(
            "[ModalizyDataUpdateCoordinator|_async_update_data] fetching data"
        )
        try:
            data = await self.hass.async_add_executor_job(self.client.fetch_data)
            await self._store.async_save({k: vars(v) for k, v in data.items()})
            _LOGGER.debug(
                "[ModalizyDataUpdateCoordinator|_async_update_data] saved %d items to store",
                len(data),
            )
            return data
        except BadCredentialsException as exception:
            raise ConfigEntryAuthFailed(exception) from exception
        except ConnectionError as exception:
            raise UpdateFailed(f"ConnectionError {exception}") from exception
        except ModalizyServiceException as exception:
            raise UpdateFailed(f"ModalizyServiceException {exception}") from exception
        except ModalizyException as exception:
            raise UpdateFailed(f"ModalizyException {exception}") from exception
        except Exception as exception:
            raise UpdateFailed(f"Exception {exception}") from exception
