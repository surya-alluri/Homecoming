# Running Homecoming as a service

Dry-run testing is for the terminal. For everyday use, run Homecoming
as a systemd service: it starts on boot, restarts if it crashes, and
runs as an unprivileged user with exactly one extra capability
(`CAP_NET_RAW`, needed for raw packet sockets) — never as root.

The unit file is
[`examples/homecoming.service`](../examples/homecoming.service).
Read it before installing; every line is commented.

## Install

```bash
# 1. Dedicated system user (no login, no home directory)
sudo useradd --system --no-create-home homecoming

# 2. The watcher itself
sudo install -m 0755 homecoming.py /usr/local/bin/homecoming

# 3. Config directory and config (readable by root + the service group)
sudo install -d -m 0750 -o root -g homecoming /etc/homecoming
sudo install -m 0640 -o root -g homecoming config.json /etc/homecoming/config.json

# 4. Webhook secrets, readable only by root
sudo install -m 0600 /dev/null /etc/homecoming/environment
sudoedit /etc/homecoming/environment
#    ALICE_WEBHOOK_ID=<the-id-from-home-assistant>

# 5. The service unit
sudo install -m 0644 examples/homecoming.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now homecoming
```

Tip: if your config sets `state_file`, point it at
`/var/lib/homecoming/state.json`. The unit's `StateDirectory=homecoming`
creates that directory with the right owner, so learned IP addresses
survive restarts.

## Check it is healthy

```bash
systemctl status homecoming          # running? since when?
journalctl -u homecoming -f          # live log; toggle Wi-Fi and watch
journalctl -u homecoming --since today
```

A healthy start logs the interface and watched devices (MACs masked).
An `arrived` line when a phone rejoins Wi-Fi means the full loop works.

## Everyday operations

| Task | Command |
|---|---|
| Restart after editing config | `sudo systemctl restart homecoming` |
| Stop temporarily | `sudo systemctl stop homecoming` |
| Disable start-on-boot | `sudo systemctl disable homecoming` |
| Follow the log | `journalctl -u homecoming -f` |

Config and environment are read at startup, so always restart after
changing either. Validate first with
`python3 homecoming.py --config /etc/homecoming/config.json --check-config`
so a typo does not take the service down.

## Update

```bash
git pull
sudo install -m 0755 homecoming.py /usr/local/bin/homecoming
sudo systemctl restart homecoming
journalctl -u homecoming -n 20       # confirm a clean start
```

Your config, secrets and state live outside the repository, so updating
never overwrites them.

## Uninstall

```bash
sudo systemctl disable --now homecoming
sudo rm /etc/systemd/system/homecoming.service
sudo systemctl daemon-reload
sudo rm /usr/local/bin/homecoming
sudo rm -rf /etc/homecoming /var/lib/homecoming
sudo userdel homecoming
```

## Safety notes

- The unit caps memory (`MemoryMax=64M`) and CPU (`CPUQuota=20%`) —
  generous headroom over the ~11 MB observed in production, and a hard
  guarantee it can never starve Home Assistant on the same machine.
- `ProtectSystem=strict`, `ProtectHome=true` and `PrivateTmp=true`
  mean the service cannot write outside its state directory.
- If the service fails to start, the journal says why. The usual
  causes are a config typo, a missing environment variable, or the
  wrong interface name — see [Troubleshooting](TROUBLESHOOTING.md).
