<p align="center">
  <a href="https://surya-alluri.github.io/Homecoming/"><img src="assets/banner.svg" alt="Homecoming — no app, no GPS, no cloud" width="100%"></a>
</p>

<p align="center">
  <a href="LICENSE-MIT"><img alt="License: MIT OR Apache-2.0" src="https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-green.svg"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-blue.svg">
  <img alt="Zero dependencies" src="https://img.shields.io/badge/dependencies-zero-brightgreen.svg">
  <img alt="Platform: Linux" src="https://img.shields.io/badge/platform-Linux-lightgrey.svg">
  <img alt="Privacy first" src="https://img.shields.io/badge/privacy-first-1f7a4d.svg">
  <img alt="Vibe-coded" src="https://img.shields.io/badge/%F0%9F%8E%9B%EF%B8%8F-vibe--coded-purple.svg">
</p>
<p align="center"><a href="https://www.youtube.com/@HomecomingHA"><img alt="YouTube channel" src="https://img.shields.io/badge/YouTube-%40HomecomingHA-red?style=for-the-badge&logo=youtube"></a></p>
<p align="center"><a href="https://surya-alluri.github.io/Homecoming/"><img alt="Live website" src="https://img.shields.io/badge/Live_website-Visit_now-1f7a4d?style=for-the-badge"></a></p>
<p align="center"><a href="https://surya-alluri.github.io/Homecoming/">👉 Take a look at the live website — animated demo, features, comparison and quick start.</a></p>

# Homecoming

**Know the moment a phone joins your home Wi-Fi — without installing anything on the phone.**

**Built primarily for [Home Assistant](https://www.home-assistant.io/).**
When a family member walks in, their phone quietly joins the home Wi-Fi. This tiny
Linux service notices that exact moment, recognises *whose* phone it is, and fires a
Home Assistant webhook — so your automations turn on the lights, the fan, or
whatever "welcome home" means in your house. It runs like butter alongside
Home Assistant on the same old laptop: **effectively no CPU usage** and about
11 MB of RAM, so Home Assistant never even notices it is there.

No companion app. No GPS tracking. No cloud account. No smart router required.
Just the network you already have. (Anything that accepts an HTTP POST works too,
but Home Assistant is the home this was built for.)

## ▶ Watch the video

<p align="center">
  <a href="https://www.youtube.com/watch?v=Hju4p2XZQ-4"><img src="assets/video-thumbnail.png" alt="Watch: The House Knows You're Home — No App, No GPS, No Cloud | Homecoming" width="640"></a>
</p>

<p align="center"><strong><a href="https://www.youtube.com/watch?v=Hju4p2XZQ-4">The House Knows You're Home — No App, No GPS, No Cloud</a></strong> · 3:02 · on the <a href="https://www.youtube.com/@HomecomingHA">Homecoming YouTube channel</a></p>

Three minutes on why Homecoming exists, how it notices an arrival, and what
privacy-first presence detection looks like in a real home.

Eight 30-second Shorts explain the hook, privacy, how it works, family arrivals, automations, comparisons and honest limits — watch them in the [Shorts row on the website](https://surya-alluri.github.io/Homecoming/#shorts) or on the [Homecoming YouTube channel](https://www.youtube.com/@HomecomingHA).

---

## 🔒 Privacy first — the primary objective

I built Homecoming for my own family, and privacy was the primary objective
from day one — not a feature added later. My parents should not need an app on
their phones, location tracking, or a cloud account just so the lights turn on
when they reach home.

- **No app on their phones.** Nothing to install, no permissions to grant, no
  battery drain, nothing for a battery saver to kill.
- **No GPS, no location tracking, no location history.** Homecoming never knows
  where anyone is — only that a known phone joined the home Wi-Fi.
- **No cloud, no accounts, no telemetry, no analytics.** There is no server to
  sign up for and nothing phones home. Ever.
- **MAC addresses never leave your LAN.** Detection happens on a machine inside
  your house, listening to broadcasts your phones already send on your own
  network.
- **Only a local webhook fires.** The single network call Homecoming makes is
  the POST *you* configure — normally to Home Assistant on the same network.
- **Data stays home.** Config and state live in local files on your machine.
  Even the logs mask MAC addresses.

Honest limits, said out loud: a MAC address seen at a time is still a record
of someone's routine, so treat logs that way and only watch devices of people
who know and agree. Homecoming detects a *phone joining Wi-Fi*, not a person
walking through the door. Privacy-first means the data never leaves home — it
does not remove the need for consent inside it.

---

## 📖 Explanation

Think of Homecoming as a watcher sitting inside your home network.

- Every phone wears a **name badge** called a **MAC address**. It never changes
  (for your home Wi-Fi) and no two phones share one.
- When a phone comes home and joins Wi-Fi, it **shouts hello** to the network:
  *"Hi! I'm here, please give me an address!"* That shout is called DHCP/ARP/mDNS.
- The guard is **always listening** for those hellos. The instant he hears a badge
  he knows, he presses a button — the **webhook** — and your lights turn on. ⚡
- Just in case a phone is shy and whispers, the watcher also **actively probes**
  every 0.4 seconds during the hours that person usually arrives:
  *"Alice's phone, are you there yet?"* (That's an ARP probe.)
- And every few seconds it does a quick **roll call** of the whole street of
  addresses (a subnet sweep), in case the phone got a new house number (IP address).
- If a phone goes quiet for 90 seconds, the watcher decides it left — so a phone
  taking a tiny nap never makes the lights flicker on and off.

That's the whole trick: **don't track people. Listen for the hello their phone
already shouts when it comes home.**

<p align="center">
  <img src="assets/architecture.svg" alt="Phone joins Wi-Fi, watcher recognises its MAC address three ways, webhook fires" width="100%">
</p>

---

## ⭐ Features at a glance

| Feature | Why it matters |
|---|---|
| **Three detection paths** | Passive packet listening, active ARP probes and subnet sweep run together — whichever sees the phone first wins |
| **Window-aware probing** | Different probing intervals inside vs outside each person's expected arrival window |
| **Anti-flap state machine** | Arrival fires once on the absent→present edge; no repeated triggers from a sleeping phone |
| **Self-healing IP discovery** | Learns the phone's new IP address automatically when DHCP changes it |
| **Per-device identity** | Different arrival events for different registered devices — knows *who*, not just *someone* |
| **Per-device webhooks** | Each device can notify a different automation destination |
| **No router API** | Works with ordinary LAN infrastructure and locked ISP routers |
| **Zero dependencies** | Python standard library only — nothing to install |
| **Low resource usage** | Approximately 11 MB RAM and effectively no CPU in the author's home setup |

## ✨ Why this exists (the pros)

I tried the usual ways to automate "someone reached home" first. GPS geofencing
needed an app on every family member's phone, location permission always on, and
the phones' battery savers kept killing it in the background. Ping and nmap
scanning were slow and flaky because sleeping phones stop answering. My ISP
router has no API to ask "who is connected?".

This approach fixes all of that:

| ✅ Advantage | Why it matters |
|---|---|
| **Nothing to install on phones** | Works for parents, guests, anyone — if their phone joins your Wi-Fi, it works. No permissions, no battery drain, no "the app got killed again". |
| **Sub-second detection** | Passive listening catches the join announcement itself. On the author's home setup the MAC was seen in well under a second and the webhook fired about a second after the phone joined. |
| **Works with a dumb ISP router** | No router API, no OpenWrt, no UniFi needed. The watcher runs on any always-on Linux box on the same LAN — an old laptop, a Raspberry Pi, a mini PC. |
| **Private by design** | No GPS, no location history, no cloud. Nothing leaves your home network except the webhook *you* configure. Logs even mask MAC addresses. |
| **Built for Home Assistant** | The primary target: a local webhook trigger your automations react to instantly. Arrival-window, once-a-day and already-home rules live in Home Assistant, where they belong. Example automation included. |
| **Effectively no CPU usage** | It sleeps in the kernel waiting for packets (`select` on a raw socket) instead of polling in a loop, and wakes only to send a tiny ARP probe. ~11 MB RAM observed in production alongside Home Assistant on an old laptop — runs like butter, decade-old hardware included. |
| **Feather-light** | One Python file, **zero dependencies** — standard library only. Nothing to install, nothing to update, nothing to break. |
| **Knows *who*, not just *someone*** | Each MAC is a person. Alice's arrival and Bob's arrival can trigger completely different automations. |
| **Window-aware probing** | Probes fast (0.4 s) only during each person's expected arrival window, gently (2 s) otherwise — instant when it matters, polite when it doesn't. |
| **Anti-flap built in** | Arrival fires once on the absent→present edge; "left" needs 90 s of silence. Sleeping phones don't cause flickering automations. |
| **Self-healing addresses** | If DHCP gives the phone a new IP, the sweep finds it and the watcher learns the new address automatically. |
| **Any webhook target, too** | Home Assistant first, but Node-RED or a tiny script of your own also work — if it accepts an HTTP POST, it works. |

---

### How does it work?

```mermaid
flowchart TD
    A[📱 Your phone joins Wi-Fi] --> B[🐧 Linux server detects its MAC address]
    B --> C[🪝 Webhook notification]
    C --> D[🏠 Home Assistant automation]
```

1. **Your phone joins Wi-Fi** and announces itself to the network (DHCP/ARP/mDNS).
2. **The Linux server detects its MAC address** — passively from that announcement, or via ARP probes/sweep.
3. **A webhook notification** is POSTed for that specific device.
4. **Your Home Assistant automation** runs: lights, fan, a welcome-home scene — whatever you configured.

## 📚 Documentation

New here? Start with the [documentation map](docs/README.md) — it routes
you by goal. The guides:

| Guide | For |
|---|---|
| [Configuration guide](docs/CONFIGURATION.md) | Copyable configs: one person, family windows, overnight, tuning |
| [Home Assistant guide](docs/HOME_ASSISTANT.md) | Webhook setup, payload, testing in the right order |
| [Running as a service](docs/RUNNING_AS_A_SERVICE.md) | systemd install, logs, update, uninstall |
| [How it works](docs/HOW_IT_WORKS.md) | The three detection paths and privacy design in detail |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Symptom-by-symptom fixes for "it didn't fire" |
| [FAQ](docs/FAQ.md) | Quick answers: phones, routers, guests, leaving |
| [Glossary](docs/GLOSSARY.md) | Every networking word in plain language |
| [Privacy checklist](docs/PRIVACY_CHECKLIST.md) | Consent, secrets and log hygiene |
| [Examples guide](examples/README.md) | What each example file is for, in order |

## 🚀 Quick start

**You need:** an always-on Linux machine on the same home network as the phones
(old laptop / Raspberry Pi / mini PC), Python 3.9+, and the MAC address of each
phone you want to watch.

### 1. Find the phone's MAC address

On the phone, open the details of your home Wi-Fi network. Set
**"MAC address type" / "Privacy" → "Use device MAC"** (wording varies) for your
home network only, then copy the MAC address shown, e.g. `aa:bb:cc:dd:ee:01`.

> Why? Phones randomise their MAC by default for privacy. For *your own home
> network* you want the stable device MAC so the watcher recognises the device.
> Other networks keep the randomised one.

### 2. Configure

```bash
git clone https://github.com/surya-alluri/Homecoming.git
cd Homecoming
cp examples/config.example.json config.json
# edit config.json: your interface (check `ip link`), names, MACs, windows
python3 homecoming.py --config config.json --check-config
```

Webhook secrets never go in the config file. Reference an environment variable
instead — `"webhook_url": "http://192.168.1.10:8123/api/webhook/${ALICE_WEBHOOK_ID}"` —
and set it in your shell or systemd environment file.

### 3. Try it (dry-run first)

```bash
sudo python3 homecoming.py --config config.json --dry-run
```

Toggle the phone's Wi-Fi off and on. You should see an `arrived` log line within
about a second of it rejoining. Drop `--dry-run` when you're happy.

> Raw packet sockets need root or the `CAP_NET_RAW` capability. For everyday
> use, install the systemd unit in [`examples/`](examples/homecoming.service) —
> it runs as an unprivileged user with *only* that one capability.

### 4. Connect Home Assistant (the main event)

Create a webhook-triggered automation in Home Assistant, put its webhook ID in
the watcher's environment, and adapt
[`examples/home-assistant-automation.yaml`](examples/home-assistant-automation.yaml).
The watcher reports every arrival; Home Assistant decides what it means
(time window, once per day, which lights).

---

## ⚙️ Configuration reference

| Key | Default | Meaning |
|---|---|---|
| `interface` | *(required)* | Network interface on the home LAN, e.g. `wlan0` or `eth0` (see `ip link`) |
| `devices[].name` | *(required)* | Friendly name, used in logs and the webhook payload |
| `devices[].mac` | *(required)* | The phone's device MAC for your home Wi-Fi |
| `devices[].ip` | — | Last-known IP; optional, learned automatically and remembered |
| `devices[].webhook_url` | — | POSTed on arrival; supports `${ENV_VAR}` for secrets |
| `devices[].windows` | always fast | Expected arrival windows: `days` (`mon`…`sun`), `start`, `end` (`HH:MM`, overnight OK) |
| `probe_interval_fast` / `_slow` | `0.4` / `2.0` s | How often to ARP-probe watched devices in / out of window |
| `sweep_interval_fast` / `_slow` | `4.0` / `30.0` s | How often to sweep the subnet in / out of window |
| `away_after_seconds` | `90` | Silence needed before a device counts as "left" |
| `announce_devices_present_at_startup` | `true` | Fire arrival for devices already home when the watcher starts |
| `send_left_events` | `false` | Also POST a webhook when a device leaves |
| `state_file` | — | Where to remember learned IPs across restarts |
| `sweep_network` | local `/24` | CIDR to sweep, e.g. `192.168.1.0/24` (max 1024 hosts) |
| `local_ip` | auto | Override if auto-detection picks the wrong address |

Webhook payload:

```json
{"event": "arrived", "device": "alice-phone", "timestamp": "2026-01-05T17:42:10+00:00", "ip": "192.168.1.50"}
```

---

## 🔬 How it works (technical detail)

Three detection paths run at once; whichever sees the phone first wins:

1. **Passive sniffing** — a raw `AF_PACKET` socket reads every Ethernet frame on
   the interface. If the source MAC matches a watched device, it's home. Phones
   broadcast ARP/DHCP/mDNS the moment they join Wi-Fi, so this is usually instant.
2. **Active ARP probes** — hand-built ARP request frames (yes, the bytes are
   assembled manually with `struct`) sent unicast to the phone's MAC at its known
   IP, plus a broadcast for that IP. Every 0.4 s inside arrival windows, 2 s outside.
3. **Subnet sweep** — broadcast ARP requests across the local `/24` every 4 s
   in-window (30 s outside), so a changed DHCP lease is found and learned.

A tiny state machine per device (`unknown → present → absent → present`) turns
sightings into clean edges: one `arrived` event, and `left` only after 90 s of
silence. Full packet-level detail, design decisions and trade-offs are in
[**docs/HOW_IT_WORKS.md**](docs/HOW_IT_WORKS.md).

### How it compares with existing projects

Presence detection is a well-explored space. These projects are excellent at
what they do — Homecoming simply targets a different point in the design space:

| Project | Main focus |
|---|---|
| [room-assistant](https://github.com/mKeRix/room-assistant) | Room-level occupancy and Bluetooth tracking |
| [openwrt-ha-presence](https://github.com/vjt/openwrt-ha-presence) | Wi-Fi access-point-based presence (OpenWrt RSSI per station) |
| [ESPectre](https://github.com/francescopace/espectre) | Wi-Fi signal-based (CSI) motion sensing on ESP32 |
| **Homecoming (this project)** | **Lightweight device-arrival detection on ordinary Linux machines** |

### How it compares by approach

| Approach | Phone app? | Speed | Knows who? | Downsides |
|---|---|---|---|---|
| **Homecoming** | ❌ | ⚡ sub-second after join | ✅ | Linux box on LAN; phone must join Wi-Fi |
| GPS geofence (Companion app, Life360) | ✅ + always-on location | minutes, drifty | ✅ | battery, background-kill, privacy |
| Ping / nmap scanning | ❌ | 10 s – minutes | ⚠️ by IP | sleeping phones don't answer; flaps |
| Router API (UniFi/OpenWrt/pfSense) | ❌ | fast | ✅ | needs a supported router |
| Bluetooth beacons (ESPresense) | ⚠️ beacon/app | fast, room-level | ✅ | extra hardware per room |
| Door / motion sensors | ❌ | instant | ❌ someone, not who | can't tell family from guests |

---

## ⚠️ Honest disclaimers (the few cons)

- **It detects the phone, not the person.** Phone left at home, dead, or with
  Wi-Fi off means no arrival event. For most homes that's the right trade-off,
  but know it.
- **The phone must use its device MAC on your home Wi-Fi** (step 1 above).
  If it forgets the network or resets, set it again.
- **Same network segment required.** Client/AP isolation, guest networks and
  separate VLANs hide phones from the watcher — that's those features doing
  their job.
- **Detection is instant *after* the phone joins Wi-Fi.** How fast a phone
  decides to join (screen off, weak signal at the gate) is up to the phone.
- Only run this on **your own network**, watching devices of people who know
  and agree. Arrival times are personal data.

---

## 🧪 Tests

```bash
python3 -m unittest discover -s tests -v
```

16 tests cover MAC parsing, arrival windows (including overnight), the
presence state machine, ARP packet construction/parsing, and config
validation — no network or root needed.

## 🗺️ Roadmap

- [ ] MQTT output alongside webhooks
- [ ] Optional Home Assistant `device_tracker` template example
- [ ] IPv6 neighbour-discovery sightings as a fourth detection path
- [ ] `.deb` / install script
- [ ] Guided setup wizard (scan LAN, pick devices, write config)
- [ ] Home Assistant add-on / HACS packaging
- [ ] Windows support research

## 🔗 References and related projects

### Related presence projects

- [room-assistant](https://github.com/mKeRix/room-assistant) — room-level occupancy and Bluetooth tracking
- [openwrt-ha-presence](https://github.com/vjt/openwrt-ha-presence) — Wi-Fi access-point-based presence via OpenWrt and MQTT
- [ESPectre](https://github.com/francescopace/espectre) — Wi-Fi CSI motion sensing on ESP32
- [iphonedetect](https://github.com/mudape/iphonedetect) — detect sleeping iPhones on the LAN via mDNS probe + ARP cache
- [Bermuda](https://github.com/agittins/bermuda) — room-level BLE trilateration with ESPHome Bluetooth proxies
- [ESPresense](https://github.com/ESPresense/ESPresense) — ESP32 BLE indoor positioning nodes over MQTT

### Home Assistant presence integrations

- [Home Assistant](https://www.home-assistant.io/) — the platform Homecoming is built for
- [Nmap Tracker](https://www.home-assistant.io/integrations/nmap_tracker/) — subnet scanning device tracker
- [Ping (ICMP)](https://www.home-assistant.io/integrations/ping/) — ping-based presence
- [UniFi Network](https://www.home-assistant.io/integrations/unifi/) — router/AP-based device tracking
- [FRITZ!Box](https://www.home-assistant.io/integrations/fritz/) — FRITZ!Box device tracking
- [ASUSWRT](https://www.home-assistant.io/integrations/asuswrt/) — ASUS router device tracking
- [OpenWrt (ubus)](https://www.home-assistant.io/integrations/ubus/) — OpenWrt device tracking
- [Device tracker](https://www.home-assistant.io/integrations/device_tracker/) — how HA models presence
- [Person](https://www.home-assistant.io/integrations/person/) — combining trackers per human
- [Webhook trigger](https://www.home-assistant.io/docs/automation/trigger/#webhook-trigger) — what Homecoming fires

### Further reading

- [ARP — RFC 826](https://www.rfc-editor.org/rfc/rfc826) — the protocol behind the probes
- [DHCP — RFC 2131](https://www.rfc-editor.org/rfc/rfc2131) — why phones announce themselves on join
- [mDNS — RFC 6762](https://www.rfc-editor.org/rfc/rfc6762) — multicast DNS announcements

## 🎛️ Vibe-coded, proudly

This project was **vibe-coded** with **[Muse](https://muse.ai) by Meta**:
designed, directed and battle-tested by **Surya Alluri** on a real home
network, with Muse as the AI pair-programmer writing much of the code.
Every design decision here — window-aware probing, the 90-second anti-flap rule,
edge-only webhooks — came from something that actually broke at home first.
The code is commented to be read and learned from, not just run.

## 🙏 Acknowledgements

- **[Muse](https://muse.ai) by Meta** — AI pair-programmer for the
  vibe-coded development of this project.
- The **Home Assistant** community and the authors of the related projects
  linked above, whose work mapped the design space this project sits in.

## 🤝 Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
If this saved your family from installing another tracking app, a ⭐ means a lot.

## 📜 License

Dual-licensed under **MIT OR Apache-2.0** (SPDX: `MIT OR Apache-2.0`) — pick
whichever suits your project:

- [MIT License](LICENSE-MIT) — short and permissive; keep the copyright notice.
- [Apache License 2.0](LICENSE-APACHE) — permissive, with an explicit patent grant.

Use it, fork it, ship it in your own projects, commercial or otherwise.
Copyright © 2026 Surya Alluri. No warranty; see the licence texts.

---

<p align="center"><i>Built at home, for home. No app. No GPS. No cloud.</i> 🏠</p>
