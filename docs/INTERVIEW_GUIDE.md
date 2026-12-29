# Talking about this project in an interview

This guide exists so future-me can explain Homecoming clearly —
in 30 seconds, in 2 minutes, or under deep technical questioning — years
after building it. It is also a fair summary for anyone evaluating the project.

## The 30-second version

> "I wanted my home to react when a family member arrived — lights on, fan on —
> without installing a tracking app on their phones. GPS geofencing kept getting
> killed by battery savers and felt invasive. So I built a small Linux service
> that listens to the home network itself: when a phone joins Wi-Fi it announces
> its MAC address, and my watcher recognises whose phone it is and fires a
> webhook to Home Assistant. Detection is sub-second after the phone joins,
> it uses about 11 MB of RAM, it's one Python file with zero dependencies,
> and it works with a basic ISP router that has no API."

## The 2-minute version (problem → attempts → insight → result)

1. **Problem.** Automate arrival at home for family members who won't install
   apps or share location. The router is a locked ISP box with no API.
2. **What failed first.** GPS/companion-app geofencing: background-kill by
   aggressive Android battery savers, minutes of delay, privacy cost.
   Ping/nmap scanning: sleeping phones stop answering ICMP, so presence
   flapped home/away/home. Polling every minute was far too slow for
   "lights on as you walk in".
3. **Insight.** Don't ask the phone where it is, and don't ask the router who
   is connected. *Listen to the network*: joining Wi-Fi forces a phone to
   broadcast DHCP/ARP/mDNS frames carrying its MAC address. That announcement
   is instant, free, and already happening.
4. **Design.** Three detection paths, fastest wins:
   passive sniffing of every frame's source MAC; active hand-built ARP probes
   every 0.4 s inside each person's expected arrival window (2 s outside);
   a subnet ARP sweep every 4 s in-window to survive DHCP address changes.
   A per-device state machine fires one webhook on the absent→present edge
   and needs 90 s of silence before declaring "left", so it never flaps.
5. **Result.** Sub-second detection after Wi-Fi join in real daily use,
   ~11 MB RAM on an old laptop alongside Home Assistant, zero dependencies,
   config-driven so anyone can run it, MIT-licensed and open-sourced.

## Numbers worth remembering

| Metric | Value | Context |
|---|---|---|
| Detection latency | sub-second after phone joins Wi-Fi | passive path catches the join frames |
| Webhook delivery | ~1 s after join | measured on the author's home setup |
| Fast probe interval | 0.4 s in arrival window | 2 s outside — speed only when plausible |
| Subnet sweep | every 4 s in-window, 30 s outside | 42-byte frames; negligible load |
| Away debounce | 90 s of silence | kills home/away flapping |
| Memory | ~11 MB observed | capped at 64 MB in the systemd unit |
| Dependencies | 0 | Python standard library only |
| Tests | 16 unit tests | packets, windows, state machine, config |

## Deep-dive Q&A (the questions a good interviewer asks)

**"Walk me through an ARP packet you build."**
Ethernet header: destination MAC, source MAC, EtherType `0x0806`. ARP body:
hardware type 1, protocol `0x0800`, sizes 6/4, operation 1 (request), sender
MAC/IP, target MAC, target IP — 42 bytes total, assembled with `struct.pack`.
For broadcast, destination is `ff:ff:ff:ff:ff:ff` and target MAC is zeroed.
Reading a frame is the mirror: source MAC is bytes 6–12; if EtherType is ARP,
sender IP is bytes 28–32.

**"Why not just ping?"**
ICMP is answered by the phone's OS network stack, which sleeps aggressively;
a dozing phone drops most pings, so presence flaps. ARP is answered at a
lower level and, more importantly, the phone *initiates* ARP/DHCP traffic when
it joins — we don't have to ask at the right moment, we just listen.

**"Why three detection paths? Isn't one enough?"**
Each covers the others' blind spots. Passive is instant but only sees join
traffic. Probes catch a phone that joined quietly. The sweep survives DHCP
changes that make targeted probes aim at a stale IP. Defence in depth, with
the state machine merging them into one clean event.

**"How do you avoid false triggers and flapping?"**
Edge-triggered events (fire once on absent→present), a 90-second silence
requirement before "left", and human rules (time windows, once-per-day
latches) kept in Home Assistant rather than the sensor. Separation of
concerns: the watcher reports facts; the automation decides meaning.

**"What are the failure modes?"**
Phone off / Wi-Fi off / phone left home (we detect devices, not people);
randomised MAC if the phone forgets the network; client isolation, guest
networks or VLANs hiding Layer-2 traffic; slow Wi-Fi join by the phone
itself. Each is documented honestly in the README — knowing your system's
limits is part of engineering it.

**"Security considerations?"**
Raw sockets need `CAP_NET_RAW`; the systemd unit grants only that capability
to an unprivileged user with sandboxing flags, instead of running as root.
Webhook secrets come from environment variables, never the config file, and
are never logged. Logs mask MAC addresses because arrival timestamps are
personal data. And the tool is explicitly for your own network with consent.

**"Why Python? Why one file? Why no dependencies?"**
The bottleneck is network events, not CPU; a single stdlib-only file is
trivial to audit, copy to an old laptop or Raspberry Pi, and keep running for
years with no dependency rot. Constraints (3.7 GB RAM home server, always-on)
drove the design more than fashion did.

**"What would you do next?"**
MQTT output, IPv6 neighbour-discovery as a fourth sighting path, a Home
Assistant `device_tracker` template example, and packaging (.deb). Also
metrics: log detection-path statistics to prove which path fires most.

**"Was this AI-assisted?"** *(answer honestly — it's a strength when framed right)*
"Yes — vibe-coded. I directed the design, set the constraints, tested on my
real home network, and debugged the failures that shaped it: the flapping,
the randomised MAC, the timezone bug in the automation layer. The AI pair
wrote much of the code; I can explain every packet it builds. That's how a
lot of real software gets built now, and I think being able to direct, verify
and own the result is the skill that matters."

## Concepts this project demonstrates

- OSI Layer 2 vs Layer 3 (MAC vs IP, ARP bridging them)
- Raw sockets (`AF_PACKET`), packet construction/parsing with `struct`
- Event-driven design vs polling; edge-triggered state machines; debouncing
- DHCP behaviour and why IPs are unstable identifiers but MACs (at home) aren't
- Linux services: systemd units, capabilities, least privilege, sandboxing
- Config design, secret handling via environment variables
- Testing network code without a network (synthetic frames)
- Product thinking: privacy, consent, honest limitations, documentation

## If you have 10 minutes before the interview

Re-read `build_arp_request()` and `parse_frame()` in the main file, skim the
state machine (`record_sighting` / `check_away`), and rehearse the 2-minute
version out loud once. You've got this. 🏠⚡
