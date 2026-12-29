<p align="center">
  <img src="assets/banner.svg" alt="Homecoming — no app, no GPS, no cloud" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green.svg"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-blue.svg">
  <img alt="Zero dependencies" src="https://img.shields.io/badge/dependencies-zero-brightgreen.svg">
  <img alt="Platform: Linux" src="https://img.shields.io/badge/platform-Linux-lightgrey.svg">
  <img alt="Vibe-coded" src="https://img.shields.io/badge/%F0%9F%8E%9B%EF%B8%8F-vibe--coded-purple.svg">
</p>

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

---

## 🧒 Explain it like I'm five

Imagine a friendly guard sitting inside your home network.

- Every phone wears a **name badge** called a **MAC address**. It never changes
  (for your home Wi-Fi) and no two phones share one.
- When a phone comes home and joins Wi-Fi, it **shouts hello** to the network:
  *"Hi! I'm here, please give me an address!"* That shout is called DHCP/ARP/mDNS.
- The guard is **always listening** for those hellos. The instant he hears a badge
  he knows, he presses a button — the **webhook** — and your lights turn on. ⚡
- Just in case a phone is shy and whispers, the guard also **politely asks**
  every 0.4 seconds during the hours that person usually arrives:
  *"Alice's phone, are you there yet?"* (That's an ARP probe.)
- And every few seconds he does a quick **roll call** of the whole street of
  addresses (a subnet sweep), in case the phone got a new house number (IP address).
- If a phone goes quiet for 90 seconds, the guard decides it left — so a phone
  taking a tiny nap never makes the lights flicker on and off.

That's the whole trick: **don't track people. Listen for the hello their phone
already shouts when it comes home.**

<p align="center">
  <img src="assets/architecture.svg" alt="Phone joins Wi-Fi, watcher recognises its MAC address three ways, webhook fires" width="100%">
</p>

---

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

## 🚀 Quick start

**You need:** an always-on Linux machine on the same home network as the phones
(old laptop / Raspberry Pi / mini PC), Python 3.9+, and the MAC address of each
phone you want to watch.

### 1. Find the phone's MAC address

On the phone, open the details of your home Wi-Fi network. Set
**"MAC address type" / "Privacy" → "Use device MAC"** (wording varies) for your
home network only, then copy the MAC address shown, e.g. `aa:bb:cc:dd:ee:01`.

> Why? Phones randomise their MAC by default for privacy. For *your own home
> network* you want the stable device MAC so the guard recognises the badge.
> Other networks keep the randomised one.

### 2. Configure

```bash
git clone https://github.com/Surya1234user/Homecoming.git
cd homecoming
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

## 🔬 How it works (the grown-up version)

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
[**docs/HOW_IT_WORKS.md**](docs/HOW_IT_WORKS.md), and
[**docs/INTERVIEW_GUIDE.md**](docs/INTERVIEW_GUIDE.md) explains the project the
way I'd talk about it in an interview.

### How it compares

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

## 🎛️ Vibe-coded, proudly

This project was **vibe-coded**: designed, directed and battle-tested by a human
on a real home network, with an AI pair-programmer writing much of the code.
Every design decision here — window-aware probing, the 90-second anti-flap rule,
edge-only webhooks — came from something that actually broke at home first.
The code is commented to be read and learned from, not just run.

## 🤝 Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
If this saved your family from installing another tracking app, a ⭐ means a lot.

## 📜 License

[MIT](LICENSE) — use it, fork it, ship it in your own projects, commercial or
otherwise. Just keep the copyright notice. No warranty; see the license text.

---

<p align="center"><i>Built at home, for home. No app. No GPS. No cloud.</i> 🏠</p>
