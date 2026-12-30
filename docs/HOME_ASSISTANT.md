# Home Assistant guide

Homecoming's job ends at one moment: firing a webhook when a known
phone joins your Wi-Fi. Home Assistant decides what that arrival
*means* — which lights, what time window, once per day or every time.
This guide connects the two.

## How the pieces fit

```text
phone joins Wi-Fi → Homecoming recognises its MAC → webhook POST
        → Home Assistant automation runs (lights, fan, scene…)
```

Each device in `config.json` has its own `webhook_url`, so Alice's
arrival and Bob's arrival can trigger completely different automations.

## Step 1 — create the automation in Home Assistant

1. In Home Assistant, create a new automation.
2. Add a **Webhook** trigger and copy the webhook ID it generates.
   Treat this ID like a password: anyone who knows it can trigger
   the automation.
3. Keep the trigger local: the example in
   [`examples/home-assistant-automation.yaml`](../examples/home-assistant-automation.yaml)
   sets `local_only: true` and `allowed_methods: [POST]`, so only
   devices on your own network can fire it.
4. Add your conditions (time window, light already off, once per day)
   and actions (lights, fan, notification).

## Step 2 — give Homecoming the webhook ID (as a secret)

The URL goes in `config.json`, but the secret part does not:

```json
"webhook_url": "http://192.168.1.10:8123/api/webhook/${ALICE_WEBHOOK_ID}"
```

Replace `192.168.1.10` with your Home Assistant machine's LAN address.
Then set the variable where the watcher runs:

```bash
# testing in a shell
export ALICE_WEBHOOK_ID=<the-id-from-home-assistant>

# or, for the systemd service, in /etc/homecoming/environment:
# ALICE_WEBHOOK_ID=<the-id-from-home-assistant>
```

## Step 3 — test in the right order

1. **Detection first:** run with `--dry-run`, toggle the phone's
   Wi-Fi, and confirm an `arrived` log line. No webhook fires yet.
2. **Webhook second:** drop `--dry-run`, toggle Wi-Fi again, and
   watch the automation run in Home Assistant.
3. **If detection works but the automation does not:** check the
   automation's own conditions first — time gates and once-per-day
   latches silently eat events by design. Then check the webhook ID
   variable is actually set in the watcher's environment, and that
   the Home Assistant address is reachable from the watcher machine.
   More in [Troubleshooting](TROUBLESHOOTING.md#9-webhook-fails-in-the-log).

You can also test the receiving side without Homecoming at all:

```bash
curl -X POST http://192.168.1.10:8123/api/webhook/<webhook-id> -d '{}'
```

## What Homecoming sends

```json
{"event": "arrived", "device": "alice-phone",
 "timestamp": "2026-01-05T17:42:10+00:00", "ip": "192.168.1.50"}
```

- `event` — `arrived`, or `left` if `send_left_events` is enabled.
- `device` — the `name` from your config.
- `timestamp` — when the arrival edge was detected (UTC).
- `ip` — the phone's current IP, if known.

Most automations ignore the payload and use one webhook per person.
The payload is there for advanced setups that share one endpoint.

## Design rule of thumb

Keep the watcher dumb and Home Assistant smart. Arrival windows in
`config.json` only control probing speed; real rules — "only in the
evening", "only if nobody is home yet", "only once a day" — belong in
the automation, where you can see and change them in the UI.
