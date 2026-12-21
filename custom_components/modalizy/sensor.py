"""Modalizy sensor platform."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType

from . import ModalizyDataUpdateCoordinator
from .const import DOMAIN
from .entity import ModalizyEntity
from .models import ModalizyItem

_LOGGER = logging.getLogger(__name__)


@dataclass
class ModalizySensorDescription(SensorEntityDescription):
    """Class to describe a Modalizy sensor."""


SENSOR_DESCRIPTIONS: list[ModalizySensorDescription] = [
    ModalizySensorDescription(
        key="budget", icon="mdi:wallet", native_unit_of_measurement="EUR"
    ),
    ModalizySensorDescription(
        key="transaction", icon="mdi:swap-horizontal", native_unit_of_measurement="EUR"
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Modalizy sensors."""
    coordinator: ModalizyDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[ModalizySensor] = []

    SUPPORTED_KEYS = {d.key: d for d in SENSOR_DESCRIPTIONS}

    if coordinator.data:
        for item in coordinator.data.values():
            if description := SUPPORTED_KEYS.get(item.type):
                sensor_description = ModalizySensorDescription(
                    key=str(item.key),
                    translation_key=item.translation_key or None,
                    name=item.name if not item.translation_key else None,
                    icon=description.icon,
                    native_unit_of_measurement=description.native_unit_of_measurement,
                )
                entities.append(
                    ModalizySensor(
                        coordinator=coordinator,
                        description=sensor_description,
                        item=item,
                    )
                )

        async_add_entities(entities)


class ModalizySensor(ModalizyEntity, SensorEntity):
    """Representation of a Modalizy sensor."""

    entity_description: ModalizySensorDescription

    def __init__(
        self,
        coordinator: ModalizyDataUpdateCoordinator,
        description: EntityDescription,
        item: ModalizyItem,
    ) -> None:
        """Set entity ID."""
        super().__init__(coordinator, description, item)
        self.entity_id = f"sensor.{DOMAIN}_{self.item.key}"

    @property
    def native_value(self) -> StateType:
        """Return the state of the sensor."""
        return self.item.state

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return attributes for sensor."""
        if not self.coordinator.data:
            return {}
        return {"last_synced": self.last_synced, **self.item.extra_attributes}
