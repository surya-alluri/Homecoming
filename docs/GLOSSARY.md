# Glossary — the words in plain language

Homecoming is built from ordinary networking ideas. Here is every term
used in the docs, explained without assuming networking knowledge.

| Term | Plain meaning |
|---|---|
| **MAC address** | A phone's permanent name badge on a network, like `aa:bb:cc:dd:ee:01`. Homecoming recognises people by this badge. |
| **Device MAC** | The phone's real, stable badge. For your home Wi-Fi you ask the phone to use this one, so the watcher recognises it every time. |
| **Randomised MAC** | A fake, changing badge phones use on networks for privacy. Good everywhere else; on your own home network it makes the phone unrecognisable, so you turn it off for home only. |
| **IP address** | The temporary house number the router gives a phone, like `192.168.1.50`. It can change; the MAC does not. That is why Homecoming watches MACs, not IPs. |
| **DHCP** | The router handing out IP addresses. When a phone joins Wi-Fi it asks for one — that request is one of the "hellos" Homecoming hears. |
| **ARP** | The network's way of asking "who has this address?" Phones announce themselves with ARP when they join, and Homecoming can also ask directly with an ARP probe. |
| **mDNS** | Phones and gadgets announcing services ("I'm a printer!") to the local network. Another join-time hello Homecoming can hear. |
| **Passive sniffing** | Just listening. The watcher reads frames already travelling on the network and checks whether the sender's MAC is a watched phone. |
| **ARP probe** | Actively asking one phone "are you there?" and listening for its reply. Used as a backup when the join announcement was missed. |
| **Subnet sweep** | Asking every address on the local network segment, one by one, to find a phone whose IP changed. The self-healing backup. |
| **LAN / network segment** | Your home network — the set of devices that can talk to each other directly. The watcher and the phones must be on the same segment. |
| **Guest network / client isolation** | Router features that deliberately hide devices from each other. They also hide phones from Homecoming, by design. |
| **Arrival window** | The hours a person usually comes home, e.g. 17:00–19:00 on weekdays. Probing is fast inside the window and gentle outside it. |
| **Edge (absent → present)** | The *moment* of change, not the state. Homecoming fires once when a phone goes from absent to present — not repeatedly while it stays home. |
| **Anti-flap / away debounce** | Waiting for 90 seconds of silence before deciding a phone left, so a sleeping phone does not cause flickering automations. |
| **Webhook** | A simple HTTP POST to a URL you configure. It is how Homecoming says "Alice arrived" to Home Assistant. |
| **Dry-run** | Running the watcher so it logs what it *would* do, without firing webhooks. Always test this way first. |
| **CAP_NET_RAW** | The one Linux permission needed to read raw network frames. The systemd service grants only this — not full root. |
| **systemd service** | The standard Linux way to run something permanently: starts on boot, restarts if it crashes, logs in one place. |

Still stuck on a word? The [FAQ](FAQ.md) answers common questions, and
[How it works](HOW_IT_WORKS.md) explains the full mechanism.
