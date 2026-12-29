# Security Policy

## Scope and safe use

Homecoming is designed to run on **your own home network**, watching
devices of people who know and agree to it. Arrival timestamps are personal
data: protect the machine it runs on, its logs, and any automation history
downstream (for example Home Assistant's recorder).

Built-in protections:

- Runs unprivileged with only `CAP_NET_RAW` via the example systemd unit.
- Webhook secrets are read from environment variables, never required in the
  config file, and webhook URLs are never logged.
- Log lines mask MAC addresses (`aa:bb:cc:**:**:**`).
- No data leaves your LAN except webhooks you configure.

## Reporting a vulnerability

Please do **not** open a public issue for security problems. Instead, use
GitHub's private vulnerability reporting on this repository
(Security → Report a vulnerability), or contact the maintainer via their
GitHub profile. Include reproduction steps with all personal data removed.

## Supported versions

The latest release on the `main` branch is supported. This is a small
home-automation tool; fixes are best-effort and usually fast.
