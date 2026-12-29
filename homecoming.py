#!/usr/bin/env python3
"""Homecoming — instant home-arrival detection without a phone app.

The idea in one sentence:
    A phone announces itself on the home network the moment it joins Wi-Fi,
    so instead of asking the phone "where are you?" (GPS), we listen for
    that announcement and recognise the phone by its MAC address — the
    permanent "name badge" of its network hardware.

How detection works (three paths, fastest one wins):
    1. Passive listening — any Ethernet frame sent by a watched MAC address
       (ARP, DHCP and mDNS broadcasts happen automatically at Wi-Fi join)
       means "this device is here", usually within a fraction of a second.
    2. Active ARP probes — we politely ask "who has this IP?" directly to
       the watched device every 0.4 s during its expected arrival window
       (every 2 s outside it), so even a quiet phone answers quickly.
    3. Subnet sweep — a broadcast ARP sweep every 4 s in-window (30 s
       outside) catches the device even if its DHCP address changed.

On the absent -> present edge we POST a small JSON webhook (Home Assistant
or anything else). Present -> absent only happens after 90 s of silence,
so the state never flaps when a phone naps.

Zero dependencies: Python 3.9+ standard library only.
Linux only: raw packet sockets (AF_PACKET) need root or CAP_NET_RAW.

Vibe-coded: built with AI assistance, human-directed and tested on a real
home network. See README.md for the full story.
"""

from __future__ import annotations

import argparse
import datetime as dt
import ipaddress
import json
import logging
import os
import re
import signal
import socket
import struct
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Optional

__version__ = "1.0.0"

log = logging.getLogger("homecoming")

BROADCAST_MAC = b"\xff" * 6
ETHERTYPE_ARP = 0x0806
DAY_NAMES = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


# --------------------------------------------------------------------------
# Small helpers: MAC addresses and config values
# --------------------------------------------------------------------------

def parse_mac(text: str) -> bytes:
    """Turn 'aa:bb:cc:dd:ee:ff' (or aa-bb-..., or plain hex) into 6 bytes."""
    cleaned = re.sub(r"[:\-.]", "", text.strip().lower())
    if not re.fullmatch(r"[0-9a-f]{12}", cleaned):
        raise ValueError(f"invalid MAC address: {text!r} (expected aa:bb:cc:dd:ee:ff)")
    return bytes.fromhex(cleaned)


def format_mac(mac: bytes) -> str:
    return ":".join(f"{byte:02x}" for byte in mac)


def mask_mac(mac: bytes) -> str:
    """Show only the vendor half in logs; a full MAC identifies a person."""
    return format_mac(mac[:3]) + ":**:**:**"


def expand_env(value: Any) -> Any:
    """Replace ${VAR} in config strings from the environment.

    This keeps secrets (for example a Home Assistant webhook ID) out of the
    config file itself:  "webhook_url": "http://host:8123/api/webhook/${HA_WEBHOOK_ID}"
    """
    if isinstance(value, str):
        def replace(match: re.Match) -> str:
            name = match.group(1)
            if name not in os.environ:
                raise ValueError(f"environment variable {name} is not set (used in config)")
            return os.environ[name]
        return ENV_PATTERN.sub(replace, value)
    if isinstance(value, list):
        return [expand_env(item) for item in value]
    if isinstance(value, dict):
        return {key: expand_env(item) for key, item in value.items()}
    return value


# --------------------------------------------------------------------------
# Arrival windows: "probe fast when this person is expected home"
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Window:
    days: frozenset  # Monday=0 ... Sunday=6
    start: dt.time
    end: dt.time

    def contains(self, moment: dt.datetime) -> bool:
        now = moment.time()
        if self.start <= self.end:  # ordinary same-day window, e.g. 17:00-19:00
            return moment.weekday() in self.days and self.start <= now <= self.end
        # Overnight window, e.g. 22:00-02:00: the evening part belongs to
        # today's weekday, the after-midnight part to yesterday's.
        if now >= self.start:
            return moment.weekday() in self.days
        if now <= self.end:
            return (moment.weekday() - 1) % 7 in self.days
        return False


def parse_window(raw: dict, device_name: str) -> Window:
    try:
        days = frozenset(DAY_NAMES[day.strip().lower()[:3]] for day in raw["days"])
        start = dt.time.fromisoformat(raw["start"])
        end = dt.time.fromisoformat(raw["end"])
    except (KeyError, ValueError, AttributeError) as exc:
        raise ValueError(
            f"device {device_name!r}: each window needs days/start/end, "
            f"e.g. {{\"days\": [\"mon\", \"tue\"], \"start\": \"16:00\", \"end\": \"17:00\"}}"
        ) from exc
    if not days:
        raise ValueError(f"device {device_name!r}: window has no days")
    return Window(days=days, start=start, end=end)


# --------------------------------------------------------------------------
# Devices and their presence state machine
# --------------------------------------------------------------------------

@dataclass
class Device:
    name: str
    mac: bytes
    ip: Optional[str] = None
    webhook_url: Optional[str] = None
    windows: list = field(default_factory=list)
    state: str = "unknown"  # unknown -> present -> absent -> present ...
    last_seen: float = 0.0

    def in_window(self, moment: dt.datetime) -> bool:
        # No windows configured means "always expect this device": probe fast.
        return not self.windows or any(window.contains(moment) for window in self.windows)

    def record_sighting(self, now: float, announce_startup: bool) -> bool:
        """Note that we just saw this device. Return True on an arrival edge."""
        self.last_seen = now
        if self.state == "present":
            return False
        first_ever = self.state == "unknown"
        self.state = "present"
        # A device already home when the watcher starts is not an "arrival"
        # unless the user asked us to announce it anyway.
        return announce_startup or not first_ever

    def check_away(self, now: float, away_after: float) -> bool:
        """Return True on the present -> absent edge (after long silence)."""
        if self.state == "present" and now - self.last_seen > away_after:
            self.state = "absent"
            return True
        return False


@dataclass
class Settings:
    interface: str
    local_ip: Optional[str] = None
    sweep_network: Optional[str] = None
    probe_interval_fast: float = 0.4
    probe_interval_slow: float = 2.0
    sweep_interval_fast: float = 4.0
    sweep_interval_slow: float = 30.0
    away_after_seconds: float = 90.0
    announce_devices_present_at_startup: bool = True
    send_left_events: bool = False
    state_file: Optional[str] = None
    webhook_timeout_seconds: float = 3.0


def load_config(path: Path) -> tuple:
    """Read and validate the JSON config. Returns (Settings, [Device, ...])."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"config file not found: {path} (copy examples/config.example.json)")
    except json.JSONDecodeError as exc:
        raise ValueError(f"config file {path} is not valid JSON: {exc}") from exc
    raw = expand_env(raw)

    if not isinstance(raw, dict) or "interface" not in raw:
        raise ValueError('config must be a JSON object with at least "interface" and "devices"')

    known = {f.name for f in Settings.__dataclass_fields__.values()}
    unknown = set(raw) - known - {"devices"}
    if unknown:
        raise ValueError(f"unknown config keys: {sorted(unknown)} (typo?)")
    settings = Settings(**{key: value for key, value in raw.items() if key in known})

    for name in ("probe_interval_fast", "probe_interval_slow", "sweep_interval_fast",
                 "sweep_interval_slow", "away_after_seconds", "webhook_timeout_seconds"):
        if getattr(settings, name) <= 0:
            raise ValueError(f"{name} must be greater than 0")

    devices: list = []
    seen_names: set = set()
    seen_macs: set = set()
    for entry in raw.get("devices", []):
        if "name" not in entry or "mac" not in entry:
            raise ValueError('each device needs at least "name" and "mac"')
        device = Device(
            name=str(entry["name"]),
            mac=parse_mac(str(entry["mac"])),
            ip=entry.get("ip"),
            webhook_url=entry.get("webhook_url"),
            windows=[parse_window(w, entry["name"]) for w in entry.get("windows", [])],
        )
        if device.ip is not None:
            ipaddress.IPv4Address(device.ip)  # raises ValueError if malformed
        if device.name in seen_names:
            raise ValueError(f"duplicate device name: {device.name!r}")
        if device.mac in seen_macs:
            raise ValueError(f"duplicate MAC address for device {device.name!r}")
        seen_names.add(device.name)
        seen_macs.add(device.mac)
        devices.append(device)

    if not devices:
        raise ValueError("config lists no devices to watch")
    return settings, devices


# --------------------------------------------------------------------------
# Finding ourselves on the network
# --------------------------------------------------------------------------

def default_route() -> tuple:
    """Return (interface, gateway_ip) from /proc/net/route, or (None, None)."""
    try:
        lines = Path("/proc/net/route").read_text().splitlines()[1:]
    except OSError:
        return None, None
    for line in lines:
        fields = line.split()
        if len(fields) >= 3 and fields[1] == "00000000":  # destination 0.0.0.0 = default
            gateway = socket.inet_ntoa(struct.pack("<I", int(fields[2], 16)))
            return fields[0], gateway
    return None, None


def detect_local_ip(settings: Settings) -> str:
    if settings.local_ip:
        return settings.local_ip
    _, gateway = default_route()
    target = gateway or "192.168.1.1"
    # A UDP "connect" sends no packets; it just asks the kernel which of our
    # addresses would be used to reach the gateway. That is our LAN address.
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect((target, 80))
        return probe.getsockname()[0]
    except OSError as exc:
        raise ValueError(
            "could not detect this machine's LAN IP; set \"local_ip\" in the config"
        ) from exc
    finally:
        probe.close()


def interface_mac(interface: str) -> bytes:
    try:
        text = Path(f"/sys/class/net/{interface}/address").read_text().strip()
    except OSError as exc:
        raise ValueError(
            f"network interface {interface!r} not found; check `ip link` and fix the config"
        ) from exc
    return parse_mac(text)


# --------------------------------------------------------------------------
# ARP packets: building requests and reading frames
# --------------------------------------------------------------------------

def build_arp_request(src_mac: bytes, src_ip: str, target_ip: str,
                      target_mac: bytes = BROADCAST_MAC) -> bytes:
    """Build one Ethernet frame carrying an ARP 'who has target_ip?' request.

    Ethernet header:  destination MAC | source MAC | EtherType 0x0806 (ARP)
    ARP body:         hardware type 1 (Ethernet), protocol 0x0800 (IPv4),
                      address sizes 6/4, operation 1 (request),
                      sender MAC/IP, target MAC (zeros if broadcast), target IP
    """
    ethernet = target_mac + src_mac + struct.pack("!H", ETHERTYPE_ARP)
    arp = struct.pack("!HHBBH", 1, 0x0800, 6, 4, 1)
    arp += src_mac + socket.inet_aton(src_ip)
    arp += b"\x00" * 6 if target_mac == BROADCAST_MAC else target_mac
    arp += socket.inet_aton(target_ip)
    return ethernet + arp


def parse_frame(frame: bytes) -> tuple:
    """Return (source_mac, arp_sender_ip_or_None) for a raw Ethernet frame."""
    if len(frame) < 14:
        return None, None
    source_mac = frame[6:12]
    sender_ip = None
    # ARP body starts at byte 14; the sender IP sits at bytes 28..32.
    if frame[12:14] == struct.pack("!H", ETHERTYPE_ARP) and len(frame) >= 42:
        sender_ip = socket.inet_ntoa(frame[28:32])
    return source_mac, sender_ip


# --------------------------------------------------------------------------
# Webhooks and remembered IPs
# --------------------------------------------------------------------------

class WebhookSender:
    def __init__(self, timeout: float, dry_run: bool = False):
        self.timeout = timeout
        self.dry_run = dry_run

    def send(self, device: Device, event: str) -> None:
        payload = {
            "event": event,  # "arrived" or "left"
            "device": device.name,
            "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
        if device.ip:
            payload["ip"] = device.ip
        if self.dry_run or not device.webhook_url:
            log.info("%s: %s (webhook %s)", device.name, event,
                     "dry-run, not sent" if self.dry_run else "not configured")
            return
        request = urllib.request.Request(
            device.webhook_url,
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                response.read()
            log.info("%s: %s (webhook delivered)", device.name, event)
        except (urllib.error.URLError, OSError) as exc:
            # Never log the URL itself: webhook URLs usually contain a secret ID.
            log.warning("%s: %s but webhook failed: %s", device.name, event, exc)


def load_state(path: Optional[str], devices: Iterable[Device]) -> None:
    """Restore last-known IPs so the first probes after a restart are aimed well."""
    if not path:
        return
    try:
        saved = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return
    for device in devices:
        if device.ip is None and saved.get(device.name):
            device.ip = saved[device.name]


def save_state(path: Optional[str], devices: Iterable[Device]) -> None:
    if not path:
        return
    data = {device.name: device.ip for device in devices if device.ip}
    target = Path(path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        temporary.replace(target)  # atomic: a crash never leaves a half file
    except OSError as exc:
        log.warning("could not save state file: %s", exc)


# --------------------------------------------------------------------------
# The watcher loop
# --------------------------------------------------------------------------

class Watcher:
    def __init__(self, settings: Settings, devices: list, dry_run: bool = False):
        self.settings = settings
        self.devices = devices
        self.by_mac = {device.mac: device for device in devices}
        self.webhooks = WebhookSender(settings.webhook_timeout_seconds, dry_run=dry_run)
        self.local_ip = detect_local_ip(settings)
        self.local_mac = interface_mac(settings.interface)
        network = settings.sweep_network or f"{self.local_ip}/24"
        self.sweep_hosts = [
            str(host) for host in ipaddress.IPv4Network(network, strict=False).hosts()
            if str(host) != self.local_ip
        ]
        if len(self.sweep_hosts) > 1024:
            raise ValueError(
                f"sweep network {network} has {len(self.sweep_hosts)} hosts; "
                "keep it to 1024 or fewer so sweeps stay polite"
            )
        self.running = True

    def stop(self, *_args) -> None:
        self.running = False

    def _send(self, sock: socket.socket, frame: bytes) -> None:
        try:
            sock.send(frame)
        except OSError:
            pass  # interface hiccup; the next probe round will retry

    def _probe_devices(self, sock: socket.socket) -> None:
        for device in self.devices:
            if device.ip:
                # Unicast straight to the phone's MAC (reaches it even if it
                # ignores broadcast while dozing), plus a broadcast for the IP
                # in case the address now belongs to a fresh DHCP lease.
                self._send(sock, build_arp_request(
                    self.local_mac, self.local_ip, device.ip, device.mac))
                self._send(sock, build_arp_request(
                    self.local_mac, self.local_ip, device.ip))

    def _sweep(self, sock: socket.socket) -> None:
        for host in self.sweep_hosts:
            self._send(sock, build_arp_request(self.local_mac, self.local_ip, host))

    def _handle_frame(self, frame: bytes, now: float) -> None:
        source_mac, sender_ip = parse_frame(frame)
        device = self.by_mac.get(source_mac) if source_mac else None
        if device is None:
            return
        if sender_ip and sender_ip != device.ip and \
                ipaddress.IPv4Address(sender_ip).is_private:
            log.debug("%s: learned new IP", device.name)
            device.ip = sender_ip
            save_state(self.settings.state_file, self.devices)
        if device.record_sighting(now, self.settings.announce_devices_present_at_startup):
            log.info("%s: arrived (MAC %s seen)", device.name, mask_mac(device.mac))
            self.webhooks.send(device, "arrived")

    def run(self) -> None:
        load_state(self.settings.state_file, self.devices)
        try:
            sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW,
                                 socket.htons(0x0003))  # ETH_P_ALL: every frame
        except PermissionError:
            raise ValueError(
                "raw packet socket needs root or CAP_NET_RAW; run with sudo or "
                "use the systemd unit in examples/ (it grants only that capability)"
            )
        sock.bind((self.settings.interface, 0))
        sock.settimeout(0.1)

        log.info("watching %d device(s) on %s (%s); fast probing inside arrival windows",
                 len(self.devices), self.settings.interface, self.local_ip)
        self._probe_devices(sock)

        last_probe = 0.0
        last_sweep = 0.0
        while self.running:
            now = time.time()
            fast = any(device.in_window(dt.datetime.now()) for device in self.devices)
            probe_every = (self.settings.probe_interval_fast if fast
                           else self.settings.probe_interval_slow)
            sweep_every = (self.settings.sweep_interval_fast if fast
                           else self.settings.sweep_interval_slow)
            if now - last_probe >= probe_every:
                last_probe = now
                self._probe_devices(sock)
            if now - last_sweep >= sweep_every:
                last_sweep = now
                self._sweep(sock)
            try:
                frame = sock.recv(65535)
            except (socket.timeout, OSError):
                frame = None
            if frame:
                self._handle_frame(frame, now)
            for device in self.devices:
                if device.check_away(now, self.settings.away_after_seconds):
                    log.info("%s: left (silent for %.0fs)",
                             device.name, self.settings.away_after_seconds)
                    if self.settings.send_left_events:
                        self.webhooks.send(device, "left")
        sock.close()
        log.info("stopped")


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------

def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="homecoming",
        description="Instant home-arrival detection by MAC address. "
                    "No phone app, no GPS, no cloud.")
    parser.add_argument("--config", default="config.json",
                        help="path to the JSON config (default: config.json)")
    parser.add_argument("--check-config", action="store_true",
                        help="validate the config and exit")
    parser.add_argument("--dry-run", action="store_true",
                        help="detect and log arrivals, but do not send webhooks")
    parser.add_argument("--verbose", action="store_true", help="debug logging")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    try:
        settings, devices = load_config(Path(args.config))
        if args.check_config:
            print(f"config OK: {len(devices)} device(s) on interface {settings.interface}")
            for device in devices:
                windows = ", ".join(
                    f"{'/'.join(sorted(DAY_NAMES, key=DAY_NAMES.get)[d] for d in sorted(w.days))} "
                    f"{w.start:%H:%M}-{w.end:%H:%M}" for w in device.windows) or "always fast"
                print(f"  - {device.name}: MAC {mask_mac(device.mac)}, windows: {windows}")
            return 0
        watcher = Watcher(settings, devices, dry_run=args.dry_run)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    signal.signal(signal.SIGINT, watcher.stop)
    signal.signal(signal.SIGTERM, watcher.stop)
    watcher.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
