# Android phone-automation projects, read from source

## Which tool

- **A library to script against:** `uiautomator2` (openatx, Python, MIT): selectors, XPath, watchers, fast. Appium's UiAutomator2 driver if you are already on WebDriver.
- **An LLM agent framework, computer-driven:** Mobilerun (formerly Droidrun, MIT, very active). It uses the accessibility tree and plans first. Set `MOBILERUN_TELEMETRY_ENABLED=false` (on by default). Open-AutoGLM (Zhipu, Apache-2.0) is screenshot-only and built around its own 9B phone model; no push after 2026-03.
- **MCP server for any agent, Android and iOS:** `mobile-mcp` (mobile-next, Apache-2.0).
- **Mirror and control by hand, or as a fast input pipe:** scrcpy.
- **Standalone on the phone:** Operit (LGPL-3.0, active, Chinese-first UI); with Shizuku it can run a task on a virtual display while the user keeps using the phone.

Checked 2026-11-25 at the commits named. Stars and last push are from the GitHub API that day and drift; recheck before relying on an activity claim. Nothing here was run on a device.

| Project | License | Stars / last push | Read at |
|---|---|---|---|
| [droidrun/mobilerun](https://github.com/droidrun/mobilerun) (formerly Droidrun) + [mobilerun-portal](https://github.com/droidrun/mobilerun-portal) | MIT (portal: see repo) | 10.1k / 2026-11-24 | `e340042`, portal `49d9211`, PyPI `mobilerun-core-local` 0.7.2 |
| [zai-org/Open-AutoGLM](https://github.com/zai-org/Open-AutoGLM) | Apache-2.0 | 26.7k / 2026-03-06 | `86f5538` |
| [mobile-next/mobile-mcp](https://github.com/mobile-next/mobile-mcp) | Apache-2.0 | 10.9k / 2026-11-24 | `6747dff` |
| [AAswordman/Operit](https://github.com/AAswordman/Operit) | LGPL-3.0 | 9.8k / 2026-11-18 | `7a39941` |
| [openatx/uiautomator2](https://github.com/openatx/uiautomator2) | MIT | 8.5k / 2026-11-17 | `96f581d` |
| [Genymobile/scrcpy](https://github.com/Genymobile/scrcpy) | Apache-2.0 | 156k / 2026-11-24 | not read; well known |
| [RikkaApps/Shizuku](https://github.com/RikkaApps/Shizuku) | Apache-2.0 | 34.6k / 2025-06-18 | not read |

Also seen and not read: X-PLUG/MobileAgent (research agents, 9.4k), minitap-ai/mobile-use (Android and iOS, 3.4k), aiselp/AutoX (on-device JavaScript automation, 2k), Ayush0Chaudhary/blurr (on-device agent, 1k, last push 2026-01), google-research/android_world (benchmark).

## Mobilerun (computer agent plus Portal app)

- Taps and swipes go through adb (`async_adbutils` `device.click` / `swipe`, which is `input tap`): `mobilerun_core_local/driver/android/adb.py`.
- The screen state comes from the Portal app, an AccessibilityService that serialises the window tree to JSON (`a11y_tree`), reached through adb port forwarding to its HTTP server (8080) or through its ContentProvider (`adb shell content query --uri content://com.mobilerun.portal/...`): `transport/android/portal_client.py`.
- Text goes through Portal's own IME (`portal/input/MobilerunKeyboardIME.kt`), with `adb shell input text` as the fallback.
- Portal can also act alone: `GestureController.kt` uses `dispatchGesture`, `performGlobalAction` for back, home and recents, plus WebRTC screen streaming and a reverse WebSocket to Mobilerun's cloud.
- The agent: a manager that plans and an executor that acts (reasoning mode), or a CodeAct agent that writes Python against the actions `click`, `long_press`, `type`, `system_button`, `swipe`, `open_app`, `get_state`, `take_screenshot`, `complete`. Per-app instruction "app cards" live in `mobilerun/config/app_cards/`. It is LLM-agnostic. Telemetry goes to PostHog EU and is on by default (`mobilerun/telemetry/tracker.py`, `MOBILERUN_TELEMETRY_ENABLED`).

## Open-AutoGLM (screenshot agent with its own model)

- Everything goes through `adb shell`: `input tap/swipe/keyevent`, `screencap -p` (`phone_agent/adb/`). There is no accessibility tree; the model sees only the picture.
- A failed screenshot (a `FLAG_SECURE` page) becomes a black image flagged `is_sensitive` (`adb/screenshot.py`).
- Text: switches to ADB Keyboard (`ime set com.android.adbkeyboard/.AdbIME`), sends `am broadcast -a ADB_INPUT_B64`, then restores the previous IME (`adb/input.py`).
- The model answers on a 0-999 grid, which is scaled to pixels (`actions/handler.py`). It also has HarmonyOS (`hdc`) and iOS (WebDriverAgent) back ends. The AutoGLM-Phone-9B model is published separately.

## mobile-mcp (MCP server, Android and iOS)

- Android is plain adb: `exec-out screencap -p`, `shell input swipe/text/keyevent`, and the `uiautomator dump` tree (`src/android.ts`).
- Non-ASCII text needs its helper app `com.mobilenext.devicekit`: a broadcast sets the clipboard, then `KEYCODE_PASTE`, then the clipboard is cleared. Without the app it refuses non-ASCII text.

## uiautomator2 (Python library)

- Pushes `u2.jar` to `/data/local/tmp` and starts it with `CLASSPATH=... app_process / com.wetest.uia2.Main -p 9008`, a shell-uid server that wraps UiAutomator. The Python side talks to it over adb forwarding (`uiautomator2/core.py`).
- No APK install is needed in current versions. It gives fast selectors, XPath, watchers for pop-ups, and screen recording.

## Operit (standalone on the phone)

- Tools are grouped by permission level (`core/tools/system/AndroidPermissionLevel.kt`): STANDARD, ACCESSIBILITY, DEBUGGER, ADMIN, ROOT. Each level has its own UI tool implementation under `core/tools/defaultTool/` (`accessbility/`, `debugger/`, `root/`, ...).
- DEBUGGER runs shell commands through Shizuku: `uiautomator dump` (with `--display-id` for virtual displays) and `input tap` (`debugger/DebuggerUITools.kt`).
- "Shower" (`tools/shower/`) is a scrcpy-style server started as `CLASSPATH=.../shower-server.jar app_process / com.ai.assistance.shower.Main` (`core/tools/agent/ShowerServerManager.kt`). It creates a virtual display and injects input with `InputManager.injectInputEvent` by reflection. That lets the agent run an app on a second screen while the person keeps using the phone.
- The accessibility service ships as a separate APK inside the app's assets (`accessibility.apk`).
