"""Modalizy binary sensor platform."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ModalizyDataUpdateCoordinator
from .const import DOMAIN
from .entity import ModalizyEntity
from .models import ModalizyItem

_LOGGER = logging.getLogger(__name__)


@dataclass
class ModalizyBinarySensorDescription(BinarySensorEntityDescription):
    """Class to describe a Modalizy binary sensor."""


BINARY_SENSOR_DESCRIPTIONS: list[ModalizyBinarySensorDescription] = [
    ModalizyBinarySensorDescription(
        key="card_status",
        icon="mdi:credit-card",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Modalizy binary sensors."""
    coordinator: ModalizyDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[ModalizyBinarySensor] = []

    SUPPORTED_KEYS = {d.key: d for d in BINARY_SENSOR_DESCRIPTIONS}

    if coordinator.data:
        for item in coordinator.data.values():
            if description := SUPPORTED_KEYS.get(item.type):
                sensor_description = ModalizyBinarySensorDescription(
                    key=str(item.key),
                    translation_key=item.translation_key or None,
                    name=item.name if not item.translation_key else None,
                    icon=description.icon,
                )
                entities.append(
                    ModalizyBinarySensor(
                        coordinator=coordinator,
                        description=sensor_description,
                        item=item,
                    )
                )

        async_add_entities(entities)


class ModalizyBinarySensor(ModalizyEntity, BinarySensorEntity):
    """Representation of a Modalizy binary sensor."""

    entity_description: ModalizyBinarySensorDescription

    def __init__(
        self,
        coordinator: ModalizyDataUpdateCoordinator,
        description: EntityDescription,
        item: ModalizyItem,
    ) -> None:
        """Set entity ID."""
        super().__init__(coordinator, description, item)
        self.entity_id = f"binary_sensor.{DOMAIN}_{self.item.key}"

    @property
    def is_on(self) -> bool:
        """Return true if card is active."""
        state = self.item.state
        return state == 1 or str(state).upper() == "ACTIVE"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return attributes for sensor."""
        if not self.coordinator.data:
            return {}
        return {"last_synced": self.last_synced, **self.item.extra_attributes}
