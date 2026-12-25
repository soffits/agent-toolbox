---
name: phone-automation
description: "Use when driving a real phone, Android or iPhone (read the screen, tap, type, launch apps), from a computer or on the phone itself, or when choosing or explaining a phone-agent framework (Mobilerun/Droidrun, Open-AutoGLM, mobile-mcp, Operit, uiautomator2, Appium, Shizuku, adb input, AccessibilityService, WebDriverAgent, XCTest, Poki)."
license: AGPL-3.0-or-later
compatibility: "Reference only, no scripts. Android: adb (platform-tools) with USB or wireless debugging, or on the phone an accessibility service, Shizuku or root. iPhone: a paired physical phone with Developer Mode on, and for computer routes a Mac with Xcode, or any OS with idevice, pymobiledevice3 or go-ios."
---

# Driving a real phone

Read `local.md` next to this file first when it exists: this install's phones, how each is reached, and its rules for acting in apps.

- Android: read `references/android.md`. Before choosing a framework, or explaining how one works, also `references/android-projects.md`.
- iPhone: read `references/iphone.md`, then what the step needs:
  - Before pairing, mounting the DDI, or reaching the phone's own services from an app (trust records, transport, per-iOS DDI methods, the loopback and the VPN apps that provide it, free-account signing), read `references/iphone-pairing-and-loopback.md`.
  - Before building or debugging a route (WDA holders, CoreDevice services, the in-process session), read `references/iphone-routes.md`.
  - To see how a working tool is built (Poki: file by file, pinned to a commit, with its measurements), read `references/iphone-poki.md`.

On both, every route that works gives whoever holds it full control of every app on the phone (messages, payments, deletion), so turning one on is the phone's owner's call. Read the screen again after acting, before saying it worked.
