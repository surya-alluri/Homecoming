# How Homecoming works

This document explains the system at packet level: what it listens to, what it
sends, and why each design decision was made. For the plain-language version, see the
Explanation section in the README.

## The core insight

Presence detection usually asks the *phone* where it is (GPS) or asks the
*router* who is connected (router API). Both have friction: apps get killed by
battery savers, location permission is invasive, and cheap ISP routers expose
no API.

But there is a third witness: **the network itself**. The moment a phone joins
Wi-Fi it must announce itself at Layer 2 to get an IP address and talk to
anything:

- **DHCP** broadcasts ("give me an address") — source MAC in every frame.
- **ARP** requests/replies ("who has 192.168.1.1?") — source MAC in every frame.
- **mDNS** announcements — same.

Every Ethernet frame carries its sender's MAC address in bytes 6–12. So a
program on any machine on the same LAN can recognise a phone the instant it
arrives, with nothing installed on the phone and no cooperation from the router.

## The three detection paths

### 1. Passive sniffing (the fast path)

```python
sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0003))
sock.bind((interface, 0))
```

`AF_PACKET` + `ETH_P_ALL (0x0003)` delivers every Ethernet frame on the
interface. For each frame we compare `frame[6:12]` (source MAC) against the
watched set — a dict lookup, so cost per frame is negligible even on a busy LAN.
If the frame is ARP (`EtherType 0x0806`, ≥42 bytes), bytes 28–32 hold the
sender's IP, which we learn and remember.

This path alone usually detects arrival in well under a second, because the
phone's own join traffic *is* the signal.

### 2. Active ARP probes (the reliable path)

A phone that joined quietly, or whose join frames we somehow missed, still
answers ARP. We hand-build ARP request frames:

```
Ethernet header (14 bytes)
  destination MAC   phone's MAC (unicast) or ff:ff:ff:ff:ff:ff (broadcast)
  source MAC        watcher's MAC
  EtherType         0x0806 (ARP)

ARP body (28 bytes)
  hardware type     1 (Ethernet)
  protocol type     0x0800 (IPv4)
  address sizes     6 (MAC) / 4 (IP)
  operation         1 (request)
  sender MAC / IP   watcher
  target MAC        phone's MAC, or 00:00:00:00:00:00 for broadcast
  target IP         phone's last-known IP
```

Two probes per device per round: unicast to the phone's MAC (reaches it even
if it ignores broadcast while dozing) and broadcast for its IP (covers a fresh
DHCP lease at the same address).

**Window-aware rate:** probes run every **0.4 s** while any watched person is
inside their expected arrival window, every **2 s** otherwise. Speed exactly
when an arrival is plausible; near-silence the rest of the day. Windows support
weekdays and overnight spans (e.g. Friday 22:00 → Saturday 02:00).

### 3. Subnet sweep (the self-healing path)

Every **4 s** in-window (**30 s** outside), broadcast ARP requests go to every
host in the local `/24` (configurable, capped at 1024 hosts). If the phone's
DHCP address changed, its reply reveals the new IP, which is learned, saved to
the state file, and used for targeted probes from then on. No static IP
reservation needed in the router.

## The state machine (why it never flaps)

```
            sighting                    90 s of silence
  unknown ───────────► present ─────────────────────────► absent
                          ▲                                   │
                          └───────────── sighting ────────────┘
```

- Sightings only refresh `last_seen`; the webhook fires **once**, on the
  absent→present *edge*.
- `present → absent` requires **90 seconds** without a single sighting, so a
  phone napping between ARP answers never toggles the state.
- A device already present at watcher startup can be announced or silently
  adopted (`announce_devices_present_at_startup`), because "the watcher
  restarted" is not the same event as "someone arrived".

Downstream (Home Assistant) adds the human rules — time-of-day gates,
once-per-day latches, "only if nobody is home yet" — keeping this service a
dumb, honest sensor: *this MAC was seen; this MAC went quiet.*

## Resource profile

- One Python file, standard library only, single thread, no polling loops
  tighter than the probe schedule; the socket blocks with a 100 ms timeout.
- Observed ~**11 MB RAM** and **effectively no CPU usage** in production on an
  old laptop that also runs Home Assistant — the process blocks in `select()`
  waiting for packets rather than polling, so between probes it costs nothing.
  The example systemd unit still caps it at 64 MB / 20% CPU as a safety net,
  not because it ever gets near either.
- Network load: a 42-byte frame per probe; the full sweep is ~253 tiny frames
  every 4 s in-window. Invisible next to normal home traffic.

## Privacy design — the primary objective

Privacy is the primary objective of this project, ahead of speed and ahead of
features. The design rule is simple: **family presence detection must not
require an app on anyone's phone, GPS or location tracking, a cloud service,
or an account.** Everything below follows from that rule.

### What is seen

- Broadcast frames (ARP / DHCP / mDNS) that phones already send on the local
  network when they join Wi-Fi, plus replies to Homecoming's own ARP probes.
- Only the source MAC address is matched against the watched list. Payloads
  are not inspected, stored, or forwarded; unwatched devices are ignored.
- Nothing outside the LAN is visible: no location, no browsing, no app usage,
  no signal history. A phone that is away is simply not seen.

### What is stored

- The local config file you write (names, MAC addresses, windows, webhook
  URLs) and small local state files (last-seen IP per device).
- Logs with MAC addresses masked to the vendor half (`aa:bb:cc:**:**:**`).
  Even masked, arrival times describe a routine — keep logs local and
  short-lived, and only watch devices of people who know and agree.
- No database, no history service, no analytics, no telemetry. Deleting the
  config, state and logs deletes everything Homecoming knows.

### What leaves the house

- **Nothing, by default.** The only outbound call is the webhook POST you
  configure, normally to Home Assistant on the same LAN. Point it at a local
  address and no packet about your family's arrivals ever leaves the house.
- There is no cloud account to create, no update check, no crash reporting,
  no usage statistics. If the internet connection dies, Homecoming keeps
  working exactly as before.

### Randomised MAC addresses

Phones randomise their MAC per network to stop tracking in public — that
protection stays fully on everywhere else. For the home SSID only, the phone
is set to its stable device MAC so the watcher can recognise it. That is a
deliberate, visible trade: recognisable *at home, on your own network*, still
randomised on every other network. If that trade is not acceptable for a
device, do not watch that device.

## Security choices

- **Least privilege:** raw sockets need `CAP_NET_RAW`. The systemd unit runs as
  a dedicated unprivileged user with only that capability, `NoNewPrivileges`,
  `ProtectSystem=strict`, `ProtectHome=true` — not root.
- **Secrets stay out of config:** webhook URLs support `${ENV_VAR}` expansion,
  and webhook URLs are never written to logs (they contain secret IDs).
- **Masked logs:** only the vendor half of a MAC is logged (`aa:bb:cc:**:**:**`).
  A full MAC + timestamps is a person's routine; treat it that way.
- **Consent:** watch only devices of people who know and agree. This tool
  detects *devices on your own network*; using it on networks you don't own,
  or to track people without their knowledge, is out of scope and likely
  unlawful where you live.

## Known limits (by design)

| Limit | Reason |
|---|---|
| Phone ≠ person | We see hardware join Wi-Fi, not a human walk in. |
| Device MAC required for home SSID | Randomised MACs change identity; the badge must be stable at home. |
| Same Layer-2 segment only | ARP and broadcasts don't cross routers, VLANs, or client isolation. |
| Join speed is the phone's choice | We detect instantly *after* joining; a phone with screen off may scan for Wi-Fi slowly. |
| Departure is fuzzy (90 s) | Phones don't say goodbye; silence is the only signal, so we wait to be sure. |
| Linux only | `AF_PACKET` raw sockets are a Linux interface. |

## Alternatives considered

- **GPS geofencing** — app + always-on location on every phone; battery savers
  kill it; minutes of delay; privacy cost. Rejected.
- **Ping / nmap** — sleeping phones drop ICMP; scans are slow and flap.
  Rejected as the primary signal (ARP is answered at a lower level).
- **Router APIs (UniFi/OpenWrt/pfSense)** — excellent when available; the
  target home had a locked ISP router. This project fills that gap.
- **Bluetooth / ESPresense** — room-level presence, but extra hardware and a
  beacon/app per person. Complementary, not a replacement.
- **Door/motion sensors** — instant but anonymous: *someone* arrived, not *who*.

## File map

```
homecoming.py     the whole service (read this!)
examples/
  config.example.json       annotated-by-README example config
  home-assistant-automation.yaml
  homecoming.service   hardened systemd unit
tests/test_homecoming.py       16 unit tests, no network needed
docs/HOW_IT_WORKS.md        this file
docs/TROUBLESHOOTING.md     when it doesn't fire
```
