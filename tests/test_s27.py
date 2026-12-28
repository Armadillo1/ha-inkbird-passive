"""Offline tests using only synthetic addresses and payloads."""

import runpy
import struct
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "custom_components" / "inkbird_s27"
api = runpy.run_path(str(MODULE / "decoder.py"))
decode = api["decode"]
normalize = api["normalize_address"]
candidate = api["is_candidate"]


def packet(fan=25, regulation=1, target=2480):
    payload = struct.pack("<4HBBxH9x", 2465, 1760, 1940, 6000, fan, regulation, target)
    return bytes.fromhex("0201060302f0ff040953323717ff") + payload


class PacketTests(unittest.TestCase):
    def test_temperatures(self):
        self.assertEqual(decode(packet()), (119.2, 80.0, 90.0, None, 25, True, 120.0))
        self.assertEqual(decode(packet()[12:]), decode(packet()))

    def test_idle_and_disabled_are_different(self):
        self.assertIs(decode(packet(0, 1)).fan_control, True)
        self.assertIs(decode(packet(0, 0)).fan_control, False)
        self.assertEqual(decode(packet(0, 1)).fan_output, 0)

    def test_bad_status_does_not_drop_valid_temperatures(self):
        self.assertEqual(decode(packet(255, 2, 65535)), (119.2, 80, 90, None, None, None, None))

    def test_truncated_or_other_type(self):
        self.assertIsNone(decode(None))
        for end in range(len(packet())):
            self.assertIsNone(decode(packet()[:end]))
        self.assertIsNone(decode(packet().replace(b"\x17\xff", b"\x17\x16")))


class IdentificationTests(unittest.TestCase):
    def test_address_variants_share_one_id(self):
        for text in ("0200000000ab", "02-00-00-00-00-AB", " 02:00:00:00:00:ab "):
            self.assertEqual(normalize(text), "02:00:00:00:00:AB")

    def test_reject_invalid_addresses(self):
        for text in ("", "S27", "000000000000", "FFFFFFFFFFFF", "0200000000xx", "02:00000000ab"):
            self.assertIsNone(normalize(text))

    def test_name_and_service_required(self):
        info = SimpleNamespace(name="S27", service_uuids=[api["SERVICE_UUID"].upper()])
        self.assertTrue(candidate(info))
        info.name = "Other"
        self.assertFalse(candidate(info))
        info.name, info.service_uuids = "S27", []
        self.assertFalse(candidate(info))
