---
name: Bug report
about: Detection didn't fire, fired wrongly, or crashed
labels: bug
---

<!-- ⚠️ Mask all personal data: real MACs, webhook IDs, schedules, SSIDs. -->

**What happened?**

**What did you expect?**

**Dry-run log around the event**
<!-- sudo python3 homecoming.py --config config.json --dry-run --verbose -->

**Config (MACs masked)**

**Network layout**
- Router model:
- Guest network / client isolation / VLANs / mesh?:
- Watcher machine (old laptop / Pi / ...), OS, interface:
- Phone model and OS:

**Checklist**
- [ ] Phone set to "Use device MAC" for the home Wi-Fi
- [ ] `--check-config` passes
- [ ] Watcher and phone on the same network segment
