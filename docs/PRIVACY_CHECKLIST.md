# Privacy checklist

Privacy is Homecoming's primary objective: no app on family phones, no
GPS, no cloud, and detection that never leaves your home network. This
checklist covers the part only you can do — running it responsibly
inside your own home.

## Before you install

- [ ] **Everyone watched knows and agrees.** A MAC address seen at a
      time is a record of someone's routine. Privacy-first means the
      data stays home; it does not remove the need for consent inside
      it.
- [ ] **Only your own network, only known devices.** Never point
      Homecoming at a network you do not own, and never add a device
      whose owner has not agreed.
- [ ] **Understand what it detects:** a phone joining Wi-Fi — not a
      person walking through the door. A phone left at home, dead, or
      with Wi-Fi off produces no arrival.

## Secrets and config

- [ ] **Webhook IDs live in the environment**, never in `config.json`.
      Anyone who knows a webhook ID can trigger that automation.
- [ ] **Keep the Home Assistant trigger local** (`local_only: true`
      in the example) or use a long random webhook ID.
- [ ] **Never commit your real `config.json`.** It is git-ignored;
      keep it that way. The example config uses fake MACs
      (`aa:bb:cc:dd:ee:01`) — yours must never appear in a repo,
      issue or screenshot.
- [ ] **Protect the service files:** config readable only by root and
      the service group, environment file readable only by root. The
      [service guide](RUNNING_AS_A_SERVICE.md) sets these permissions.

## Logs and sharing

- [ ] **Treat logs as personal data.** Even with MACs masked, arrival
      times describe a household's routine. Decide how long you keep
      them (`journalctl` retention is yours to set).
- [ ] **Mask before you share.** Asking for help? Remove real MACs,
      webhook IDs, SSIDs and exact arrival times from configs, logs
      and screenshots first.
- [ ] **Check screenshots twice.** Router admin pages and Home
      Assistant screens love to show device names, MACs and webhook
      IDs in corners you were not looking at.

## What Homecoming itself guarantees

- No telemetry, analytics or accounts — there is no server to phone home to.
- MAC addresses never leave your LAN; the only network call is the
  webhook POST *you* configured, normally to Home Assistant at home.
- Logs mask MAC addresses.
- Zero dependencies: the whole watcher is one readable Python file
  using only the standard library, so you can audit exactly what runs.

The design detail behind these guarantees is in
[How it works — privacy design](HOW_IT_WORKS.md#privacy-design--the-primary-objective).
