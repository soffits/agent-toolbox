---
name: android-automation
description: "Use when driving a real Android phone (read the screen, tap, type, launch apps) from a computer or on the phone itself, or when choosing or explaining a phone-agent framework (Mobilerun/Droidrun, Open-AutoGLM, mobile-mcp, Operit, uiautomator2, Appium, Shizuku, adb input, AccessibilityService)."
license: AGPL-3.0-or-later
compatibility: "Reference only, no scripts. Computer routes need adb (platform-tools) and USB debugging or wireless debugging on the phone; on-device routes need an accessibility service, Shizuku or root."
---

# Driving a real Android phone

Read `local.md` next to this file first when it exists: this install's phones, how each is reached, and its rules for acting in apps.

## Needs

- From a computer: `adb` (platform-tools) and USB debugging, or wireless debugging (Android 11+: `adb pair`, then `adb connect`).
- On the phone itself: an accessibility service the user turns on, or Shizuku. Root does everything both do; use it only if the phone is already rooted.

## How

Every tool goes through one of two doors:

1. **The shell user** (adb, uid 2000): input, screenshots, UI dumps, starting apps, switching keyboards. A Java process started from that shell with `app_process` has the same rights, which is how scrcpy, uiautomator2 (`u2.jar`, port 9008) and Operit's Shower server inject input fast (`InputManager.injectInputEvent` by reflection) and read the tree (`UiAutomation`).
2. **An AccessibilityService** enabled in Settings › Accessibility: every app's window tree, node actions, gestures, back/home/recents, and screenshots on Android 11+, with no computer.

Routes: adb from a computer (simplest); a shell-level server on the phone driven from the computer (uiautomator2, scrcpy-server: faster than `adb shell input`); a helper app plus a computer agent (Mobilerun's Portal supplies the tree and a keyboard, the computer taps through adb); everything on the phone through accessibility and/or Shizuku (no computer after setup). Shizuku gives that last route shell rights without root: since Android 11 the phone pairs with itself over wireless debugging, Shizuku starts a shell-uid server, and apps use its binder. It needs Wi-Fi to turn on and is gone after a reboot; start it again over Wi-Fi, with root, or with `adb` from a computer.

Reading the screen: the accessibility tree first (`uiautomator dump`, `UiAutomation`, or a service's JSON): text, ids, bounds and clickable flags, cheap and exact. Where it is empty or partial (games, Flutter, WebViews, canvas apps) use a screenshot plus a vision model, scaling its grid coordinates (0-999 or 0-1) to the physical pixels of `wm size`, which the tree's bounds use too.

Typing: `adb shell input text` for ASCII, spaces as `%s`. For Unicode use a helper keyboard that takes text by broadcast (ADB Keyboard, Portal's IME) and set the user's keyboard back afterwards, or a helper app that fills the clipboard, then `KEYCODE_PASTE`. With accessibility, `ACTION_SET_TEXT` on the focused node replaces the whole field with no keyboard, except in fields that ignore it (some WebViews, games).

Default tool: `uiautomator2` to script, Mobilerun for an LLM agent, scrcpy to mirror.

## Watch out

- `FLAG_SECURE` screens (bank, payment, some password fields) come back black to `screencap` and MediaProjection: treat a black frame as a secure screen, don't retry.
- `uiautomator dump` takes seconds and fails during an animation ("could not get idle state"): retry, or use a long-lived `UiAutomation` server and set `window_animation_scale`, `transition_animation_scale` and `animator_duration_scale` to 0 (`settings put global`).
- `input text` breaks on shell metacharacters. Since Android 10 only the focused app or the default keyboard may read the clipboard, so a plain shell can't confirm what is on it.
- Sideloaded apps (Android 13+) have "restricted settings": the user must open App info › ⋮ › "Allow restricted settings" before their accessibility service can be enabled. Some OEM skins kill background services: exempt the app from battery optimization.
- Advanced Protection Mode (Android 16+): Google's February 2026 Canary builds refused accessibility to apps that don't declare `isAccessibilityTool`. Whether stable does is unknown; check the phone first.
- MIUI/HyperOS refuse `input` events until "USB debugging (Security settings)" is on; ColorOS has a similar "disable permission monitoring" switch. Gesture navigation changes edge swipes: `KEYCODE_BACK` is more reliable. Rotation swaps the axes.
- Lock screen: `KEYCODE_WAKEUP` plus a swipe works only with no PIN set. Typing the PIN works but means storing it. Accessibility can't see a locked keyguard.
- Mobilerun sends telemetry by default: set `MOBILERUN_TELEMETRY_ENABLED=false` before running it.
- Wireless serials (`ip:port`) change on reconnect: re-read `adb devices` before each `-s <serial>`.
- A paired wireless-debugging host, a running Shizuku server, a granted accessibility service and a helper app's HTTP or WebSocket port each give full control of the phone and every app on it. Enabling one on someone's phone is that person's call. Keep ports on loopback or behind adb forwarding, turn wireless debugging off after use, read a helper app's permission list first (Portal asks for SMS, contacts and location; its reverse connection hands control to a cloud). Banking apps often refuse to run while an accessibility service or developer options are on.

## When

- Before choosing a framework, or explaining how one works, read `references/projects.md`.
