# Configuration guide

The README has the full configuration reference table
(in the [README](../README.md), under "Configuration reference").
This guide shows complete, copyable examples for common homes and
explains the choices behind them. Every MAC and IP below is a fake
example — replace them with yours, and never commit your real
`config.json` (it is git-ignored for exactly this reason).

Always validate before running:

```bash
python3 homecoming.py --config config.json --check-config
```

## Example 1 — one person, simplest possible

Good for a first dry-run test. No webhook yet: you are only checking
that detection sees the phone.

```json
{
  "interface": "wlan0",
  "devices": [
    { "name": "alice-phone", "mac": "aa:bb:cc:dd:ee:01" }
  ]
}
```

With no `windows`, probing stays fast all the time. With no
`webhook_url`, arrivals are only logged. Add both once detection works.

## Example 2 — two people, different arrival windows

Each person gets their own device entry, their own webhook, and the
hours they usually arrive. Probing is fast (0.4 s) inside a person's
window and gentle (2 s) outside it.

```json
{
  "interface": "eth0",
  "devices": [
    {
      "name": "alice-phone",
      "mac": "aa:bb:cc:dd:ee:01",
      "webhook_url": "http://192.168.1.10:8123/api/webhook/${ALICE_WEBHOOK_ID}",
      "windows": [
        { "days": ["mon", "tue", "wed", "thu", "fri"],
          "start": "17:00", "end": "19:00" }
      ]
    },
    {
      "name": "bob-phone",
      "mac": "aa:bb:cc:dd:ee:02",
      "webhook_url": "http://192.168.1.10:8123/api/webhook/${BOB_WEBHOOK_ID}",
      "windows": [
        { "days": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
          "start": "18:30", "end": "20:30" }
      ]
    }
  ]
}
```

Notes:

- **Secrets stay out of the file.** `${ALICE_WEBHOOK_ID}` is expanded
  from the environment at startup. Set it in your shell for testing, or
  in `/etc/homecoming/environment` for the service — see
  [Running as a service](RUNNING_AS_A_SERVICE.md).
- **`interface` is the one on the home LAN.** Run `ip link` and pick
  the interface connected to the same network as the phones.
- **Windows are a speed hint, not a gate.** Arrival is still detected
  outside the window; probing is just slower there. Put hard rules
  ("only after 17:00", "once per day") in Home Assistant, not here.

## Example 3 — overnight window (night shift)

Windows may cross midnight. This watches fast from 22:00 to 02:00:

```json
"windows": [
  { "days": ["mon", "tue", "wed", "thu", "fri"],
    "start": "22:00", "end": "02:00" }
]
```

Test overnight windows with `--dry-run` around the boundary times
before trusting them with real automations.

## Tuning: what to change, and what to leave alone

Start with the defaults for at least a few days. They are the timings
proven in the author's home. Then, only if you have a symptom:

| Symptom | Change | Why |
|---|---|---|
| Wi-Fi blips cause false "arrived" events | Raise `away_after_seconds` (e.g. 90 → 180) | A brief dropout no longer counts as leaving |
| Restarts fire arrivals for people already home | Set `announce_devices_present_at_startup` to `false` | Only genuine joins count |
| You want a "left" webhook too | Set `send_left_events` to `true` | Departure is approximate: it means 90 s of silence |
| Phone's IP keeps changing and detection lags | Leave it — the sweep relearns IPs automatically | Add `state_file` so learned IPs survive restarts |
| Watcher is on a network that is not a `/24` | Set `sweep_network` to your CIDR | Sweep range must cover the phones (max 1024 hosts) |

Leave `probe_interval_*` and `sweep_interval_*` at their defaults
unless you understand the trade-off: faster probing is more network
chatter for very little extra speed, because passive listening usually
wins anyway.

## Checklist before going live

- [ ] `--check-config` passes
- [ ] `--dry-run` shows `arrived` when the phone rejoins Wi-Fi
- [ ] Webhook IDs are in the environment, not in `config.json`
- [ ] Each phone uses its **device MAC** on the home Wi-Fi
- [ ] Everyone being watched knows and agrees — see the
      [privacy checklist](PRIVACY_CHECKLIST.md)
