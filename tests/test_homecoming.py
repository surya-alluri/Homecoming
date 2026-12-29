"""Unit tests for Homecoming.

Run with:  python3 -m unittest discover -s tests -v
No network, root, or hardware needed: the packet and state-machine logic
is tested with synthetic frames.
"""

import datetime as dt
import json
import socket
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from homecoming import (  # noqa: E402
    Device,
    Window,
    build_arp_request,
    expand_env,
    format_mac,
    load_config,
    mask_mac,
    parse_frame,
    parse_mac,
)

PHONE_MAC = parse_mac("aa:bb:cc:dd:ee:01")
MY_MAC = parse_mac("11:22:33:44:55:66")


class TestMacParsing(unittest.TestCase):
    def test_colon_dash_and_plain_forms(self):
        self.assertEqual(parse_mac("aa:bb:cc:dd:ee:01"), PHONE_MAC)
        self.assertEqual(parse_mac("AA-BB-CC-DD-EE-01"), PHONE_MAC)
        self.assertEqual(parse_mac("aabbccddee01"), PHONE_MAC)

    def test_invalid_mac_rejected(self):
        for bad in ["", "aa:bb:cc", "zz:bb:cc:dd:ee:01", "aa:bb:cc:dd:ee:01:02"]:
            with self.assertRaises(ValueError):
                parse_mac(bad)

    def test_format_and_mask(self):
        self.assertEqual(format_mac(PHONE_MAC), "aa:bb:cc:dd:ee:01")
        self.assertEqual(mask_mac(PHONE_MAC), "aa:bb:cc:**:**:**")


class TestWindows(unittest.TestCase):
    def test_same_day_window(self):
        window = Window(days=frozenset({0, 1, 2, 3, 4}),
                        start=dt.time(17, 0), end=dt.time(19, 0))
        monday_18 = dt.datetime(2026, 1, 5, 18, 0)   # a Monday
        monday_20 = dt.datetime(2026, 1, 5, 20, 0)
        saturday_18 = dt.datetime(2026, 1, 10, 18, 0)
        self.assertTrue(window.contains(monday_18))
        self.assertFalse(window.contains(monday_20))
        self.assertFalse(window.contains(saturday_18))

    def test_overnight_window(self):
        window = Window(days=frozenset({4}),  # Friday night into Saturday
                        start=dt.time(22, 0), end=dt.time(2, 0))
        self.assertTrue(window.contains(dt.datetime(2026, 1, 9, 23, 30)))   # Fri
        self.assertTrue(window.contains(dt.datetime(2026, 1, 10, 1, 30)))   # Sat 01:30
        self.assertFalse(window.contains(dt.datetime(2026, 1, 10, 23, 30)))  # Sat night
        self.assertFalse(window.contains(dt.datetime(2026, 1, 9, 12, 0)))    # Fri noon


class TestPresenceStateMachine(unittest.TestCase):
    def make_device(self):
        return Device(name="alice-phone", mac=PHONE_MAC)

    def test_arrival_edge_fires_once(self):
        device = self.make_device()
        self.assertTrue(device.record_sighting(100.0, announce_startup=True))
        self.assertFalse(device.record_sighting(101.0, announce_startup=True))
        self.assertFalse(device.record_sighting(102.0, announce_startup=True))

    def test_startup_presence_can_be_silent(self):
        device = self.make_device()
        self.assertFalse(device.record_sighting(100.0, announce_startup=False))
        self.assertEqual(device.state, "present")

    def test_away_only_after_long_silence_then_rearrival_fires(self):
        device = self.make_device()
        device.record_sighting(100.0, announce_startup=True)
        self.assertFalse(device.check_away(150.0, away_after=90))   # 50 s: still home
        self.assertTrue(device.check_away(191.0, away_after=90))    # 91 s: left
        self.assertFalse(device.check_away(300.0, away_after=90))   # edge only once
        self.assertTrue(device.record_sighting(400.0, announce_startup=False))


class TestPackets(unittest.TestCase):
    def test_arp_request_structure(self):
        frame = build_arp_request(MY_MAC, "192.168.1.10", "192.168.1.50", PHONE_MAC)
        self.assertEqual(len(frame), 42)
        self.assertEqual(frame[0:6], PHONE_MAC)          # destination
        self.assertEqual(frame[6:12], MY_MAC)            # source
        self.assertEqual(frame[12:14], struct.pack("!H", 0x0806))  # EtherType ARP
        self.assertEqual(frame[20:22], struct.pack("!H", 1))       # operation: request
        self.assertEqual(socket.inet_ntoa(frame[28:32]), "192.168.1.10")  # sender IP
        self.assertEqual(socket.inet_ntoa(frame[38:42]), "192.168.1.50")  # target IP

    def test_broadcast_request_zeroes_target_mac(self):
        frame = build_arp_request(MY_MAC, "192.168.1.10", "192.168.1.50")
        self.assertEqual(frame[0:6], b"\xff" * 6)
        self.assertEqual(frame[32:38], b"\x00" * 6)

    def test_parse_frame_reads_source_mac_and_sender_ip(self):
        # A reply-shaped frame from the phone.
        frame = build_arp_request(PHONE_MAC, "192.168.1.50", "192.168.1.10", MY_MAC)
        source_mac, sender_ip = parse_frame(frame)
        self.assertEqual(source_mac, PHONE_MAC)
        self.assertEqual(sender_ip, "192.168.1.50")

    def test_parse_frame_ignores_short_and_non_arp(self):
        self.assertEqual(parse_frame(b"\x00" * 10), (None, None))
        ipv4_frame = MY_MAC + PHONE_MAC + struct.pack("!H", 0x0800) + b"\x00" * 28
        source_mac, sender_ip = parse_frame(ipv4_frame)
        self.assertEqual(source_mac, PHONE_MAC)
        self.assertIsNone(sender_ip)


class TestConfig(unittest.TestCase):
    def write_config(self, data):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(data, handle)
        handle.close()
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        return Path(handle.name)

    def test_valid_config_loads(self):
        path = self.write_config({
            "interface": "wlan0",
            "devices": [{"name": "alice-phone", "mac": "aa:bb:cc:dd:ee:01",
                         "windows": [{"days": ["mon"], "start": "17:00", "end": "19:00"}]}],
        })
        settings, devices = load_config(path)
        self.assertEqual(settings.interface, "wlan0")
        self.assertEqual(devices[0].mac, PHONE_MAC)
        self.assertEqual(len(devices[0].windows), 1)

    def test_duplicate_mac_rejected(self):
        path = self.write_config({
            "interface": "wlan0",
            "devices": [{"name": "a", "mac": "aa:bb:cc:dd:ee:01"},
                        {"name": "b", "mac": "aa:bb:cc:dd:ee:01"}],
        })
        with self.assertRaises(ValueError):
            load_config(path)

    def test_unknown_key_rejected(self):
        path = self.write_config({
            "interface": "wlan0", "interfce_typo": True,
            "devices": [{"name": "a", "mac": "aa:bb:cc:dd:ee:01"}],
        })
        with self.assertRaises(ValueError):
            load_config(path)

    def test_env_expansion(self):
        import os
        os.environ["TEST_WEBHOOK_ID"] = "secret-id"
        try:
            self.assertEqual(expand_env("http://host/api/webhook/${TEST_WEBHOOK_ID}"),
                             "http://host/api/webhook/secret-id")
            with self.assertRaises(ValueError):
                expand_env("${DEFINITELY_NOT_SET_12345}")
        finally:
            del os.environ["TEST_WEBHOOK_ID"]


if __name__ == "__main__":
    unittest.main()
