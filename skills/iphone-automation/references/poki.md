# Poki: how it drives an iPhone

[JosssphZhou/poki](https://github.com/JosssphZhou/poki) (AGPL-3.0). An app on the iPhone that runs a model loop with the user's own API key, reads the screen and taps through other apps. A Mac or Windows PC is needed only once, for install and pairing. Read at commit `5bb2515` (2026-11-25); links below are pinned to it. Nothing here was run on a device by us: "measured" means Poki's own docs report it from their test phones.

Base URL for the paths: `https://github.com/JosssphZhou/poki/blob/5bb2515/`.

## Shape

```
MCP client ──HTTPS──▶ user's own Cloudflare Worker ──WebSocket (phone dials out)──▶ Poki app
Poki app ──TCP 10.7.0.1 (loopback)──▶ the phone's own lockdownd / RemotePairing
         ──▶ mount DDI, sign itself, (optional) launch WDA runner on 127.0.0.1:8100
Poki app ──in-process XCTest session──▶ testmanagerd ──▶ taps, accessibility tree, screenshots
```

- App shell: SwiftUI (`native/ios-app`). Model loop: PiSwift, on the phone, with Anthropic, OpenAI, Gemini, DeepSeek, OpenRouter, "Sign in with ChatGPT" or any OpenAI-compatible server.
- `PokiCore` (`native/ios/PokiCore`, Swift, builds on Linux): MCP server, look/do tools, approvals for sensitive steps (payments, deletions, Wallet).
- `PokiLauncher` (`native/launcher`, Rust on jkcoxson/idevice, C ABI): pairing, CDTunnel and RSD, DDI mount, runner launch, keep-alive, and the self-signer (Poki Setup's core linked in: Apple GSA sign-in, anisette from SideStore's servers, install via installation_proxy and misagent).
- `PokiLoopback` / `PokiTunnel` (`native/ios/PokiLoopback`, `native/ios-app/PokiTunnel`): the address-swapping packet tunnel. A second "external" build leaves it out for free-account signing.
- `native/bridge`: the computer-side Rust bridge for route B (CoreDevice services). `native/NATIVE.md` documents every op.
- `src/` (Node): the older Mac-hosted Poki MCP server (security maintenance only now).

## Files that answer "how"

| Question | File |
|---|---|
| In-process session, taps, typing, tree reads, unlock | `native/ios-app/Poki/Native/InProcess.m` (session open and a trial tap: `separateSessionTrialAt:hold:`; event dispatch near `_XCT_synthesizeEvent`; `PKBounded` for hung accessibility reads; `unlockPhoneWithPasscode:`) |
| Private selectors and how they were found | `native/ios-app/Poki/Native/RecoveredNative.m` (`+[XCTRunnerDaemonSession sharedSessionPromiseAndImplicitlyInitiateSession:]`, `typeText:atOffset:typingSpeed:shouldRedact:`, the `sharedSession` stale-session fix) |
| Launching a WDA runner without Xcode | `native/launcher/src/launch.rs`, patch `native/patches/idevice-xctest-run-over-rsd.patch` |
| Which DDI mount method per iOS | `native/launcher/src/ddi.rs` |
| Loopback design and acceptance | `docs/ios-loopback.md` |
| Relay protocol, PokiCore API, launcher C ABI, on-device pairing | `docs/ios-core.md` |
| Why one app can't be both test host and launcher | `docs/single-bundle.md` |
| WDA settings for reliable tree reads | `docs/research-ax-tree-reliability.md` |
| CoreDevice input and accessibility without WDA | `native/NATIVE.md` |
| Remote control over LAN or Tailscale | `docs/remote-iphone.md` |
| Background accessibility experiments | `experiments/background-ax-probe/` |

## Details worth knowing

- **Opening the session** (`InProcess.m`): `dlopen` `/System/Developer/Library/PrivateFrameworks/XCTestSupport.framework/XCTestSupport`, `/System/Developer/usr/lib/lib_TestingInterop.dylib`, `.../XCTestCore.framework/XCTestCore` and `/System/Developer/Library/Frameworks/XCUIAutomation.framework/XCUIAutomation` with `RTLD_NOW | RTLD_GLOBAL`. Then `+[XCTRunnerDaemonSession connectionForInitiatingSharedSession]`, `sessionWithConnection:completion:`, and `enableAutomationModeWithError:`. The first time, iOS shows the Automation Mode sheet and asks for the passcode; if the user cancels, Poki doesn't ask again until it is turned on again.
- **Stale shared session**: after a session closes and a new one opens, XCTest's accessibility client still answers through `+[XCTRunnerDaemonSession sharedSession]`, which points at the closed one, and every read hangs. Poki swaps in its own session while it holds one.
- **Hung reads**: a synchronous accessibility request to an app with a busy main thread had not returned after 12 minutes, and everything queued behind it. `PKBounded` runs each request on its own thread with a deadline and marks the pid as hung until it answers.
- **Launcher order** (route A): the "IDE side" opens the testmanagerd control and main sessions, starts the daemon session, launches the runner through dtservicehub process control, then authorizes its pid (`_IDE_authorizeTestSessionWithProcessID`). The IDE side must exist before the runner starts and outlive it.
- **Loopback route contract**: interface `10.7.0.2/32`, the only included route is `10.7.0.1/32`, the default route is excluded, IPv4 TCP only, no DNS, IPv6 or proxy, fragments dropped, nothing logged. Setup passes only when 49152 (or the Bonjour-named port) or 62078 accepts a TCP connection.
- **When the loopback isn't there** (cellular): if the DDI is already mounted, the launcher reports `local_ddi` and the app opens its in-process session anyway, since that needs no loopback. Signing, updates and the first mount after a restart still need Wi-Fi.
- **On-device pairing (iOS 27)**: the launcher listens on a TCP port, the app advertises `_remotepairing-pairable-host._tcp` with the TXT record the launcher provides, iOS shows a PIN prompt, the launcher saves the RPPairing file. It only works after the passcode is entered when iOS asks; a failure there looks like "no pairing code ever appears".
- **Approvals**: on by default; payments, deletions and Wallet actions always wait for the person, answerable from the Lock Screen or Dynamic Island.
- **Measured** (Poki's docs): route B on local Wi-Fi drew a 500-point stroke in 3000 ms as scheduled; each input call costs about 1 s of media-session warm-up. Physical testing is reported on iOS 27 phones, in portrait.
