"""Monitor Inkbird S27 advertisements without opening a connection."""

import logging
from datetime import datetime
from typing import NamedTuple

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .decoder import decode

DOMAIN = "inkbird_s27"
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]
STALE_SECONDS = 120
CONF_REFRESH = "refresh_seconds"
DEFAULT_REFRESH = 30
_LOGGER = logging.getLogger(__name__)


class Reception(NamedTuple):
    """Most recent packet, including packets with no cooking data."""

    receiver: str
    rssi: int | None
    last_advertisement: datetime


class Sample(NamedTuple):
    """Temperatures and timing of usable packets."""

    pit: float | None
    probe_1: float | None
    probe_2: float | None
    probe_3: float | None
    last_valid_packet: datetime | None
    update_interval: float | None


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Use the entry's unique ID, also present on early single-device installs."""
    address = entry.unique_id
    if not address:
        raise ConfigEntryError("Missing Bluetooth address. Remove and add the entry again.")
    coordinator, reception, samples = entry.runtime_data = tuple(
        DataUpdateCoordinator(hass, _LOGGER, name=f"{entry.title} {label}", config_entry=entry)
        for label in ("settings", "reception", "samples")
    )
    coordinator.async_set_updated_data(None)
    timer = None
    previous = None

    @callback
    def expire() -> None:
        """Expire cooking readings, preserving last-seen metadata."""
        coordinator.async_set_updated_data(None)
        samples.async_set_updated_data(
            samples.data._replace(pit=None, probe_1=None, probe_2=None, probe_3=None)
        )

    @callback
    def cancel_timer() -> None:
        nonlocal timer
        if timer is not None:
            timer.cancel()
            timer = None

    @callback
    def received(info: bluetooth.BluetoothServiceInfoBleak) -> None:
        nonlocal timer, previous
        received_at = dt_util.utcnow()
        tick = hass.loop.time()
        source = info.source
        scanner = bluetooth.async_scanner_by_source(hass, source) if source else None
        name = getattr(scanner, "name", None) or source or "Unknown scanner"
        reception.async_set_updated_data(
            Reception(name, info.rssi if info.rssi != 127 else None, received_at)
        )
        values = decode(info.raw)
        if values is None:
            return
        cancel_timer()
        timer = hass.loop.call_later(STALE_SECONDS, expire)
        last_valid = interval = None
        if any(value is not None for value in values[:4]):
            last_valid = received_at
            if previous is not None:
                interval = round(tick - previous, 3)
            previous = tick
        elif samples.data is not None:
            last_valid = samples.data.last_valid_packet
            interval = samples.data.update_interval
        samples.async_set_updated_data(Sample(*values[:4], last_valid, interval))
        if values != coordinator.data:
            coordinator.async_set_updated_data(values)

    entry.async_on_unload(cancel_timer)
    entry.async_on_unload(
        bluetooth.async_register_advertisement_callback(hass, received, address)
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Release both platforms and the entry's packet subscription."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)


class InkbirdEntity(CoordinatorEntity):
    """One field of a specific S27; preserve zero and off as valid readings."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, field: str, name: str, suffix: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        address = entry.unique_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, address)}, name=entry.title,
            manufacturer="Inkbird", model="ISC-027BW (S27)"
        )
        self._field = field
        self._attr_name = name
        self._attr_unique_id = f"{address}_{suffix}"

    @property
    def reading(self):
        return getattr(self.coordinator.data, self._field, None)

    @property
    def available(self) -> bool:
        return super().available and self.reading is not None
