# Frequently asked questions

## Does Homecoming track where my family is?

No. It never knows where anyone is. It only notices a known phone
joining your home Wi-Fi, from inside your own network. No GPS, no
location history, no cloud, no account. See the
[privacy checklist](PRIVACY_CHECKLIST.md).

## Do I need to install anything on the phones?

No app, no permissions, no battery drain. The only phone-side step is
setting **MAC address type / Privacy → Use device MAC** for your home
Wi-Fi network, so the phone shows its stable badge at home. Other
networks keep the randomised MAC.

## Which phones work?

Any phone that joins your Wi-Fi and can use its device MAC on that
network — Android and iPhone both expose that setting per network.
If a phone "forgets" the network, the setting resets and must be set
again. That is the single most common cause of "it stopped working".

## What hardware do I need?

Any always-on Linux machine on the same network segment as the phones:
an old laptop, a Raspberry Pi, a mini PC. Python 3.9+, zero
dependencies, about 11 MB of RAM and effectively no CPU. It happily
shares a machine with Home Assistant.

## Does it work on Windows or macOS?

No. Detection uses Linux raw packet sockets (`AF_PACKET`), and the
service setup is systemd. Windows support is a research item on the
[roadmap](../README.md#-roadmap), not a promise.

## My router is a locked ISP box. Is that a problem?

Usually the opposite: Homecoming exists because the author's ISP
router has no API. No router API, OpenWrt or UniFi is needed. What
*does* break it is deliberate isolation — guest networks, client/AP
isolation, or phones and watcher in different VLANs. Those features
hide devices from each other by design.

## How fast is detection?

Passive listening catches the join announcement itself, so on the
author's setup the webhook fired about a second after the phone joined
Wi-Fi. The slow part is usually the phone deciding to join — screen
off, weak signal at the gate, aggressive battery saver. Homecoming
cannot speed that up; widening the arrival window helps probing cover
the real arrival time.

## Can it tell *who* arrived, or only *someone*?

Who. Each MAC is a separate device entry with its own webhook, so
different people trigger different automations. One person with two
devices gets two entries; let Home Assistant decide what either
arrival means.

## What about guests?

Only watch devices of people who know and agree. A guest would also
need the device-MAC setting changed on their phone, which is a lot to
ask for a visit. For guests, a door or motion sensor (which detects
*someone*, not *who*) is the better tool — see the comparison table in
the [README](../README.md#how-it-compares-by-approach).

## Does it detect leaving?

Approximately, if you enable `send_left_events`. "Left" means 90
seconds of silence (`away_after_seconds`), which also matches a phone
that died, had Wi-Fi switched off, or wandered out of range. Arrival
is the strong signal; treat departure as a hint.

## It fired when nobody arrived. Why?

Usually the phone rejoined after a router reboot or a dropout longer
than `away_after_seconds`, joined from the street before the person
entered, or the watcher restarted with
`announce_devices_present_at_startup` on. Fixes for each are in
[Troubleshooting](TROUBLESHOOTING.md#8-it-fires-when-nobody-arrived).

## Is there a video that explains it?

Yes — a [3-minute video](https://www.youtube.com/watch?v=Hju4p2XZQ-4)
and eight 30-second Shorts (hook, privacy, how it works, family
arrivals, automations, comparisons, honest limits) on the
[Homecoming YouTube channel](https://www.youtube.com/@HomecomingHA),
also embedded in the [Shorts row on the website](https://surya-alluri.github.io/Homecoming/#shorts).

## Where do I ask for help?

Open an issue with your config (**MACs masked**), the dry-run log
around a failed arrival, your router model, and whether guest network,
client isolation, mesh or VLANs are involved. Never post real MACs,
webhook IDs or arrival logs — see [Contributing](../CONTRIBUTING.md).
