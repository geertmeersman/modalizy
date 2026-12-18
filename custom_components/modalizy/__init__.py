"""Modalizy integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from requests.exceptions import ConnectionError

from .client import ModalizyClient
from .const import COORDINATOR_UPDATE_INTERVAL, DOMAIN, PLATFORMS
from .exceptions import (
    BadCredentialsException,
    ModalizyException,
    ModalizyServiceException,
)
from .models import ModalizyItem

_LOGGER = logging.getLogger(__name__)
STORAGE_VERSION = 1


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Modalizy from a config entry."""
    _LOGGER.debug("[modalizy|async_setup_entry] setting up entry %s", entry.entry_id)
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
            _LOGGER.debug("[ModalizyDataUpdateCoordinator|async_load_stored_data] loaded %d items from storage", len(self.data))
        else:
            _LOGGER.debug("[ModalizyDataUpdateCoordinator|async_load_stored_data] no stored data found")

    async def _async_update_data(self) -> dict | None:
        """Update data."""
        _LOGGER.debug("[ModalizyDataUpdateCoordinator|_async_update_data] fetching data")
        try:
            data = await self.hass.async_add_executor_job(self.client.fetch_data)
            await self._store.async_save({k: vars(v) for k, v in data.items()})
            _LOGGER.debug("[ModalizyDataUpdateCoordinator|_async_update_data] saved %d items to store", len(data))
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
