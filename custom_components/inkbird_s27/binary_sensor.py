"""Read-only S27 fan regulation indicator."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import InkbirdEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Expose regulation separately from instantaneous output."""
    async_add_entities([
        FanControl(entry.runtime_data[0], "fan_control", "Fan control", "fan_control")
    ])


class FanControl(InkbirdEntity, BinarySensorEntity):
    """Whether the controller has fan regulation enabled."""

    _attr_icon = "mdi:fan-auto"

    @property
    def is_on(self) -> bool | None:
        return self.reading
