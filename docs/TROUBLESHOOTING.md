# Troubleshooting

Work through these in order; the first three cover almost every "it didn't fire".

## Find your symptom first

| Symptom | Most likely cause | Go to |
|---|---|---|
| Config rejected at startup | JSON, MAC, window or env-var mistake | [1. Check the config](#1-check-the-config-first) |
| No `arrived` log at all | Randomised MAC, wrong segment, or wrong interface | [3](#3-is-the-phone-using-its-device-mac-on-this-network), [4](#4-same-network-segment), [5](#5-right-interface) |
| `arrived` logs, automation does nothing | Webhook ID, reachability, or automation conditions | [2](#2-run-in-dry-run-and-watch-the-logs), [9](#9-webhook-fails-in-the-log) |
| Permission error at startup | Raw socket needs root or `CAP_NET_RAW` | [6](#6-permission-errors) |
| Detection works but feels slow | Phone joins Wi-Fi slowly, not the watcher | [7](#7-detection-works-but-feels-slow) |
| Fires when nobody arrived | Rejoin after dropout/reboot, street-range join, restart announce | [8](#8-it-fires-when-nobody-arrived) |

New to the words used here? The [glossary](GLOSSARY.md) explains them
in plain language, and the [FAQ](FAQ.md) covers the common questions.

## 1. Check the config first

```bash
python3 homecoming.py --config config.json --check-config
```

This validates the JSON, MAC addresses, windows and environment variables
without touching the network.

## 2. Run in dry-run and watch the logs

```bash
sudo python3 homecoming.py --config config.json --dry-run --verbose
```

Toggle the phone's Wi-Fi off, wait 10 seconds, turn it back on.

- **You see `arrived`** → detection works; the problem is the webhook or the
  automation on the receiving side. Check the webhook URL, that the receiver
  is reachable from the watcher machine, and its own conditions (time gates
  and once-per-day latches love to silently eat events).
- **You see nothing** → keep reading.

## 3. Is the phone using its device MAC on this network?

The single most common cause. Phones randomise their MAC per network by
default. On the phone, open your home Wi-Fi network's settings and set
**MAC address type / Privacy → Use device MAC**, then copy *that* MAC into the
config. If the phone ever "forgets" the network, this setting resets.

Verify from the watcher machine while the phone is home:

```bash
ip neigh          # look for the phone's IP and MAC
arp -a            # same idea on older systems
```

## 4. Same network segment?

The watcher must be on the **same LAN segment** as the phones:

- ❌ Phones on the **guest network** while the watcher is on the main network.
- ❌ **Client/AP isolation** enabled in the router ("isolate wireless clients").
- ❌ Phones and watcher in **different VLANs** or subnets.
- ⚠️ Some mesh/extender setups relay traffic in ways that hide the phone's
  real MAC. Try the watcher on the main router's segment.

Quick test: from the watcher machine, `ping <phone-ip>` while the phone is
awake, then check `ip neigh` shows the phone's real MAC.

## 5. Right interface?

`ip link` lists interfaces; the config's `interface` must be the one connected
to the home LAN (`wlan0`, `eth0`, …). A wrong interface usually errors at
startup; a *second* interface on another network starts fine and sees nothing.

## 6. Permission errors

`raw packet socket needs root or CAP_NET_RAW` — run with `sudo` for testing,
or install the systemd unit in `examples/`, which grants only that capability
to an unprivileged user.

## 7. Detection works but feels slow

The watcher reacts in well under a second *after the phone joins Wi-Fi*. If
the total feels slow, the phone is joining slowly: screen off, aggressive
battery saver, or weak signal at the door. Widen the arrival window so fast
probing (0.4 s) covers the real arrival time, and check the phone isn't set
to "switch to mobile data when Wi-Fi is weak".

## 8. It fires when nobody arrived

- The phone rejoined Wi-Fi after a router reboot or a brief dropout longer
  than `away_after_seconds` (90 s). Raise it if your Wi-Fi blips often.
- The phone joined from the street/gate before the person entered — Wi-Fi
  range is bigger than the house. Gate the automation in Home Assistant
  (time window, once per day) rather than in the watcher.
- `announce_devices_present_at_startup` is on and the watcher restarted.
  Turn it off if restarts shouldn't count as arrivals.

## 9. Webhook fails in the log

The log shows the error but never the URL (it contains a secret). Check:
receiver powered on, correct IP/port, webhook ID environment variable actually
set in the service's environment file, and no firewall between watcher and
receiver. Test the URL manually with `curl -X POST <url> -d '{}'`.

## Still stuck?

Open an issue with: your config (MACs masked!), the dry-run log around a
failed arrival, router model, and whether client isolation / guest network /
mesh is involved. See [CONTRIBUTING.md](../CONTRIBUTING.md).
