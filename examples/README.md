# Examples — what each file is for

Three files, used in this order. Copy them, edit the copies, and never
put real MAC addresses or webhook IDs into anything you commit or share.

| File | What it is | What you edit |
|---|---|---|
| [`config.example.json`](config.example.json) | A complete two-person watcher config | Interface, names, MACs, arrival windows |
| [`home-assistant-automation.yaml`](home-assistant-automation.yaml) | A Home Assistant automation triggered by the arrival webhook | Webhook secret, conditions, lights/actions |
| [`homecoming.service`](homecoming.service) | The hardened systemd unit for running permanently | Usually nothing — paths are standard |

## 1. `config.example.json`

```bash
cp examples/config.example.json config.json
# edit config.json: interface (check `ip link`), names, MACs, windows
python3 homecoming.py --config config.json --check-config
sudo python3 homecoming.py --config config.json --dry-run
```

The example watches two fake devices (`aa:bb:cc:dd:ee:01` and `…:02`)
with weekday/evening windows. Webhook URLs reference environment
variables (`${ALICE_WEBHOOK_ID}`) so secrets never enter the file.
Worked variations — one person, overnight windows, tuning — are in the
[configuration guide](../docs/CONFIGURATION.md).

## 2. `home-assistant-automation.yaml`

A webhook-triggered automation: local-only, POST-only, evening time
condition, hallway light action. Create the webhook trigger in Home
Assistant, store its ID as a secret there and as an environment
variable for the watcher, then adapt the conditions and actions.
Step-by-step: [Home Assistant guide](../docs/HOME_ASSISTANT.md).

## 3. `homecoming.service`

Runs the watcher as an unprivileged `homecoming` user with only
`CAP_NET_RAW`, memory/CPU caps, and a protected filesystem. Install
commands are commented at the top of the file and explained in
[Running as a service](../docs/RUNNING_AS_A_SERVICE.md).

## Golden rules for examples

- Examples are starting points, not your live config. Keep live files
  outside the repository (`/etc/homecoming/` for the service).
- Fake values in examples stay fake. If you paste a real MAC or
  webhook ID into an example while testing, remove it before sharing
  anything — see the [privacy checklist](../docs/PRIVACY_CHECKLIST.md).
