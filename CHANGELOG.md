# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- YouTube channel renamed to **Local Lab**
  ([youtube.com/@LocalLabHQ](https://www.youtube.com/@LocalLabHQ)) — one
  channel for Homecoming, PrintBridge and future projects, with a new
  black-and-white LL logo, banner and "Your House Knows" video thumbnail.
  All channel links and thumbnail images updated.

### Added

- Project video (3:02) and eight 30-second Shorts on the
  [Local Lab YouTube channel](https://www.youtube.com/@LocalLabHQ),
  covering the hook, router lag, how detection works, privacy, family
  arrivals, automations, comparisons and honest limits.
- Website Watch section (click-to-load, nothing sent to YouTube before
  play) and a scrollable Shorts row with crisp local poster frames.

- Documentation guides: a documentation map (`docs/README.md`),
  configuration cookbook with copyable examples, Home Assistant setup
  guide, systemd service guide (install, logs, update, uninstall),
  FAQ, plain-language glossary, privacy checklist, and an examples
  guide. README gained a Documentation section linking them all, and
  Troubleshooting gained a symptom table for faster diagnosis.
- Fixed clone instructions in README and CONTRIBUTING
  (`cd Homecoming` — the repository folder is case-sensitive on Linux).

### Changed

- Documentation: professional "Explanation" section replaces the ELI5
  wording; added Features at a glance, How does it work flow, comparison
  with existing presence projects, and a References section.
- Removed the interview guide from the repository.
- Credited Muse by Meta for vibe-coded development.
- Dual-licensed under MIT OR Apache-2.0 (was MIT only).

## [1.0.0] - 2026-12-29

### Added

- Passive MAC sniffing via raw `AF_PACKET` sockets: any frame from a watched
  device means "arrived", typically sub-second after Wi-Fi join.
- Active ARP probes every 0.4 s inside per-person arrival windows
  (2 s outside), unicast to the device MAC plus broadcast for its IP.
- Subnet ARP sweep every 4 s in-window (30 s outside) with automatic
  learning of changed DHCP addresses, persisted across restarts.
- Per-device presence state machine with 90 s anti-flap away detection;
  webhooks fire once on the absent→present edge (optional left events).
- JSON config with weekday/overnight arrival windows and `${ENV_VAR}`
  expansion so webhook secrets stay out of the config file.
- `--check-config` and `--dry-run` modes; masked-MAC logging.
- Hardened systemd unit (unprivileged user + `CAP_NET_RAW` only),
  Home Assistant automation example, 16 unit tests, full documentation.

### Notes

- First public release. The detection core ran in production on the
  author's home network before open-sourcing; this release generalises it
  (config-driven devices/windows, no personal data) without changing the
  proven detection timings.
