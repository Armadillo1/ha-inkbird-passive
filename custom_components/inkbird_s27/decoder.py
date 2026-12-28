"""Decode one S27 advertising packet, never the merged manufacturer cache."""

import re
from struct import unpack_from
from typing import NamedTuple

SERVICE_UUID = "0000fff0-0000-1000-8000-00805f9b34fb"


def normalize_address(value: str) -> str | None:
    """Accept compact, colon or hyphen notation and reject placeholders."""
    value = value.strip().upper()
    if not re.fullmatch(r"[0-9A-F]{12}|(?:[0-9A-F]{2}:){5}[0-9A-F]{2}|(?:[0-9A-F]{2}-){5}[0-9A-F]{2}", value):
        return None
    compact = value.replace(":", "").replace("-", "")
    if compact in {"0" * 12, "F" * 12}:
        return None
    return ":".join(compact[i:i+2] for i in range(0, 12, 2))


def is_candidate(info) -> bool:
    """Identify S27 candidates even before a separate scan response arrives."""
    return info.name == "S27" and SERVICE_UUID in (s.lower() for s in info.service_uuids)


class Readings(NamedTuple):
    pit: float | None
    probe_1: float | None
    probe_2: float | None
    probe_3: float | None
    fan_output: int | None
    fan_control: bool | None
    pit_target: float | None


def _celsius(word: int) -> float | None:
    return round((word - 320) / 18, 1) if 0 < word < 6000 else None


def decode(raw: bytes | None) -> Readings | None:
    """Decode temperatures, fan output and regulation from one advertisement."""
    pos = 0
    while raw and pos < len(raw):
        size = raw[pos]
        end = pos + 1 + size
        if not size or end > len(raw):
            return None
        if size == 23 and raw[pos + 1] == 0xFF:
            # The first word occupies the BLE company-ID field. All four
            # words are little-endian tenths of °F; 6000 means no probe.
            # Offsets 8/9: output and regulation. Skip byte 10; target at 11.
            pit, p1, p2, p3, fan, enabled, target = unpack_from("<4HBBxH", raw, pos + 2)
            return Readings(
                _celsius(pit), _celsius(p1), _celsius(p2), _celsius(p3),
                fan if fan <= 100 else None,
                bool(enabled) if enabled in (0, 1) else None,
                _celsius(target) if 680 <= target <= 5720 else None,
            )
        pos = end
    return None
