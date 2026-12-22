# Remote screen (possible feature, not planned yet)

Date: 2026-12-21. Status: an idea the owner asked about ("is it possible to add a RDP feature?"),
recorded as a possible feature after 0.6. Nothing is built; the owner decides whether it goes on
the roadmap. Research on 2026-12-21; claims marked (unverified) still need checking.

## What it would be

A **Remote screen** section that shows this computer's desktop in the browser and lets you use it
with mouse and keyboard, behind the same login, HTTPS and network allow-list as everything else.

SimpleAdmin installs nothing, so it would not be a remote-desktop server itself. It would connect
the page to the remote-desktop server the computer already has, on the computer itself
(`127.0.0.1`), and relay the bytes over its own HTTPS WebSocket, the way the Terminal relays a
shell:

```
browser (viewer in the page)  ──HTTPS WebSocket──▶  SimpleAdmin  ──localhost TCP──▶  the computer's
                                                    (relay only)                   VNC / RDP server
```

So the desktop's own server never has to be open to the network: only SimpleAdmin's port is.

## Per platform

| Platform | Server already on the computer | Viewer in the page | Effort |
| --- | --- | --- | --- |
| macOS | Screen Sharing (VNC, port 5900), switched on in System Settings › General › Sharing | noVNC 1.7.0 (MPL-2.0, plain JavaScript modules, vendored like xterm.js) | Moderate: about the Terminal's size |
| Linux | GNOME Remote Desktop (VNC or RDP), wayvnc (Sway, Hyprland), x11vnc or TigerVNC on X11 | noVNC | Moderate; Wayland desktops may ask on the local screen before sharing |
| Windows | Remote Desktop (RDP, port 3389; Pro and Enterprise only, not Home) | IronRDP's web client (MIT/Apache, WebAssembly) | Large: it needs a small RDP helper ("RDCleanPath") in SimpleAdmin that is documented only as Rust code |

How you'd use it (macOS example): turn on Screen Sharing once in System Settings, open **Remote
screen** in SimpleAdmin, sign in with your Mac account (macOS asks the viewer for it), and the
desktop appears in the page, scaled to fit, with buttons for full screen, Ctrl+Alt+Del style keys
and view-only. If the computer has no server running, the section says how to switch one on.

## Security

- Off by default (`FEATURES["screen"] = False`): full desktop control is more than most people
  need, so it is switched on on purpose.
- The relay only ever connects to this computer (`127.0.0.1` and the configured port), never to a
  host the page names, so it can't be used to reach other machines.
- The desktop server's own password (Mac account or VNC password) is typed in the page each time
  and passed through; SimpleAdmin never stores it.
- Mouse and keyboard count as activity for the idle and session timeouts; the picture doesn't.
- The confirmation rules of other sections don't apply inside the desktop: it is like sitting at
  the computer.

## Phases (my proposal)

1. **macOS and Linux (VNC):** vendor noVNC's core (no stock UI), `WS /ws/screen` relay to
   localhost, a `SCREEN_PORT` setting (default 5900), the section with its "not switched on"
   state. First a spike: does noVNC run under SimpleAdmin's strict Content Security Policy
   (unverified), and does macOS account sign-in (Apple's type 30) work on the current macOS
   (unverified; a 2022 noVNC issue was reported fixed).
2. **Nicer:** view-only mode, clipboard, Linux hints (how to switch GNOME Remote Desktop or
   wayvnc on), scaling and quality choice.
3. **Windows (RDP):** a spike with IronRDP and the RDCleanPath helper written in C#, or relaying
   to a VNC server if one is already installed. Only if the spike shows it can be done without
   extra programs.

## Open risks

- noVNC under the strict CSP and Trusted Types: untested (its own UI uses inline styles; the core
  may not).
- macOS: newer Screen Sharing modes and Screen Recording permission prompts not yet tested.
- Wayland desktops: some only share after someone at the computer clicks Allow.
- Windows: RDCleanPath has no written specification; Windows Home has no RDP server; IronRDP's
  WebAssembly adds an estimated 1–3 MB to the file (unverified).
