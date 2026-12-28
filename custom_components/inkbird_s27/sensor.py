"""Passive Inkbird S27 temperatures and fan output."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, SIGNAL_STRENGTH_DECIBELS_MILLIWATT, EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import CONF_REFRESH, DEFAULT_REFRESH, InkbirdEntity

TEMPERATURES = (
    ("pit", "Pit", "0"),
    ("probe_1", "Probe 1", "1"),
    ("probe_2", "Probe 2", "2"),
    ("probe_3", "Probe 3", "3"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Keep the original four temperature unique IDs."""
    coordinator, reception, samples = entry.runtime_data
    async_add_entities([
        *(MeasuredTemperature(samples, *channel) for channel in TEMPERATURES),
        InkbirdTemperature(coordinator, "pit_target", "Pit target", "pit_target"),
        FanOutput(coordinator, "fan_output", "Fan output", "fan_output"),
        Receiver(reception, "receiver", "Bluetooth receiver", "receiver"),
        SignalStrength(reception, "rssi", "Signal strength", "rssi"),
        LastAdvertisement(reception, "last_advertisement", "Last advertisement", "last_advertisement"),
        LastAdvertisement(samples, "last_valid_packet", "Last valid temperature packet", "last_valid_packet"),
        UpdateInterval(samples, "update_interval", "Data update interval", "update_interval"),
    ])


class InkbirdSensor(InkbirdEntity, SensorEntity):
    """A numeric reading from the same packet as the control indicator."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> float | None:
        return self.reading


class InkbirdTemperature(InkbirdSensor):
    """A probe temperature or the pit setpoint."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1


class MeasuredTemperature(InkbirdTemperature):
    """Publish changes immediately and repeat only on a fresh sample when due."""

    _attr_force_update = True

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self._last_reading = self.reading
        self._last_write = self.hass.loop.time()

    @callback
    def _handle_coordinator_update(self) -> None:
        value = self.reading
        now = self.hass.loop.time()
        if value == self._last_reading:
            seconds = self.coordinator.config_entry.options.get(CONF_REFRESH, DEFAULT_REFRESH)
            if value is None or not seconds or now - self._last_write < seconds:
                return
        self._last_reading = value
        self._last_write = now
        self.async_write_ha_state()


class FanOutput(InkbirdSensor):
    """Controller output percentage, not measured RPM."""

    _attr_icon = "mdi:fan"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_suggested_display_precision = 0


class ReceptionSensor(InkbirdEntity, SensorEntity):
    """Keep the last observation visible when the cooking readings expire."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return self.reading


class Receiver(ReceptionSensor):
    """Scanner that forwarded the latest packet."""

    _attr_icon = "mdi:bluetooth"


class SignalStrength(ReceptionSensor):
    """RSSI measured by that scanner."""

    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT


class LastAdvertisement(ReceptionSensor):
    """HA receipt time, including repeated identical advertisements."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP


class UpdateInterval(ReceptionSensor):
    """Elapsed seconds between valid receptions, including multiple scanners."""

    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_suggested_display_precision = 3
    _attr_icon = "mdi:timer-outline"
