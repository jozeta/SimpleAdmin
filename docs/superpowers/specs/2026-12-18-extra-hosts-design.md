# EXTRA_HOSTS: extra names SimpleAdmin answers to (short design)

Approved 2026-12-18.

## Why

SimpleAdmin answers only to the names it knows (`localhost`, the computer's name, `<name>.local`, its
own IP addresses) and puts exactly those in its certificate. That Host allow-list is the defence
against DNS rebinding, but it also refuses legitimate names: a router DNS name
(`server.home.arpa`), a Tailscale name (`studio.tail1234.ts.net`), or a VPN address the server
doesn't see as its own. Opening SimpleAdmin through one of those gives "Bad request".

## Design

- Setting `EXTRA_HOSTS = []` in the config block: a list of host names or IP addresses. Default empty.
  A config file without the line (an older copy) counts as empty.
- Each entry joins the Host allow-list and the certificate's names. The first start after a change
  makes a new certificate (the browser asks once). The console's "Listening on" lines include them.
- Strict validation, refusing to start with a clear message otherwise:
  - a host name: labels of letters, digits and hyphens (not at a label's start or end), 1–63
    characters each, joined by dots, at most 253 characters; one trailing dot allowed; case-folded;
  - or an IPv4 or IPv6 address (no zone, no brackets needed).
  - No wildcards, ports, schemes, paths, spaces or commas.
- `ALLOWED_NETWORKS` is still checked first: this adds names, never networks. README: list only names
  you control.
- Python now. The Windows server gets the same setting and rules in its next round (`head.ps1`,
  `10-settings.ps1`, certificate names, Host allow-list).

## Approaches

- One list for names and addresses (chosen): one thing to learn.
- Separate names / addresses settings: more to learn, no gain.
- Wildcards (`*.example.com`): rejected, they weaken the rebinding defence.

## Left to the builder

Where validation lives (with the other settings), the exact error wording, and how the console
lists the extra names.
