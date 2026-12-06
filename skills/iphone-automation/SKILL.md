---
name: iphone-automation
description: "Use when driving a real iPhone (tap, type, read the screen) or explaining how WebDriverAgent, XCTest or a tool like Poki does it."
license: AGPL-3.0-or-later
compatibility: "Reference only, no scripts. Every route needs a paired physical iPhone with Developer Mode on. Computer routes need a Mac with Xcode, or any OS with idevice, pymobiledevice3 or go-ios."
---

# Driving a real iPhone

Read `local.md` next to this file first when it exists: this install's phones, the computers they are paired with, where pairing files are kept. Android: `android-automation`.

## Needs

- A physical iPhone, paired, with Developer Mode on. Simulators need none of the pairing, disk-image or loopback steps below.
- A computer (a Mac with Xcode, or any OS with idevice, pymobiledevice3 or go-ios), or an app on the phone that opens its own session.

## How

iOS has no public API for one app to touch another. Every working tool, jailbreak aside, borrows Xcode's UI-test machinery, so a route is always four layers. When something breaks, find the layer first:

1. **Trust**: a pairing record (lockdown plist from "Trust This Computer" over USB, or a RemotePairing record on iOS 17+).
2. **Transport** to the developer services: USB, RemotePairing over Wi-Fi or Tailscale, or the phone's own loopback.
3. **Developer Mode and a mounted Developer Disk Image (DDI)**: it provides XCTest, testmanagerd and the CoreDevice services, and is gone after a reboot.
4. **A controller**, one of three routes:

| Route | Runs on | Input | Screen | Needs |
|---|---|---|---|---|
| A. WebDriverAgent runner | started from the computer, runs on the phone | WDA HTTP API (`:8100`) | `/source` (accessibility tree XML), `/screenshot` | signed WDA runner; Settings › Developer › UI Automation on |
| B. CoreDevice services | computer | displayservice HID reports | remote AX service, screenshots | RemotePairing or USB; no runner app |
| C. In-process XCTest session | an ordinary app on the phone | `_XCT_synthesizeEvent` | XCTest accessibility client | DDI mounted; Automation Mode allowed with the passcode |

From a computer, start with A: it is the most widely used. Without a computer, C. B when no runner app can be installed.

## Watch out

- A pairing file, an open automation session and a WDA reachable on the network each give full control of every app (messages, payments, deletion). Treat them like passwords, keep WDA on `127.0.0.1` (it listens everywhere unless `USE_IP` says otherwise), and read what a third-party tool does with them first.
- A locked phone blocks reads and input, and waking the screen does not unlock it. Tools that store the passcode and tap it in from the SpringBoard keypad (pinky, Poki's AutoUnlock) work, but say so when someone turns that on.
- Accessibility snapshots hang without end when the front app's main thread is busy, and XCTest has no deadline of its own. Run each request on its own thread with a timeout and stop asking that pid until it answers. With WDA, set `waitForIdleTimeout` and `animationCoolOffTimeout` to 0 for reads, cap `snapshotMaxDepth` and `snapshotMaxChildren`, never resend `/source` after a timeout (it queues behind the first), and don't `POST /session` while WDA is busy.
- Input is fire-and-forget on route B: the phone may drop reports without an error, so read the screen again before saying it worked.
- Unicode text goes in by clipboard plus Command-V, which can show the "Allow Paste" prompt and overwrites the user's clipboard: save and restore it, and check the field's value before Return. An input method can hold composing text, so clear twice.
- Coordinates: WDA uses points, HID `0..65535`, screenshots pixels. On foldable or split-screen devices events carry a display id, and the inner screen is not display 0.
- A VPN showing "Connected" proves nothing about the 10.7.0.1 loopback. Test a TCP connect to `10.7.0.1:62078` or to the RemotePairing port.
- The XCTest selectors are private and undocumented: check each signature at runtime and fail cleanly when one is missing. In Rust on idevice, pin one rustls crypto provider before connecting; a second crate installing `ring` breaks lockdown TLS with "device socket io failed".

## When

- Before pairing, mounting the DDI, or reaching the phone's own services from an app (trust records, transport, per-iOS DDI methods, the loopback and the VPN apps that provide it, free-account signing), read `references/pairing-and-loopback.md`.
- Before building or debugging a route (WDA holders, CoreDevice services, the in-process session), read `references/routes.md`.
- To see how a working tool is built (Poki: file by file, pinned to a commit, with its measurements), read `references/poki.md`.
