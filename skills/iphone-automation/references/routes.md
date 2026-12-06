# The three routes in detail

## A. WebDriverAgent (appium/WebDriverAgent)

WDA is a UI-test bundle and lives only while something holds its test session open with testmanagerd. The holder can be Xcode or `xcodebuild`, or, without a Mac, `pymobiledevice3 developer dvt xcuitest`, go-ios, or idevice's `run_over_rsd`. In Poki's measurements the runner died 23 to 32 s after the holder died. WDA listens on every interface unless the `USE_IP` environment variable says otherwise, so pin it to `127.0.0.1` on a shared network. This is the most widely used route (Appium's XCUITest driver), and a new Xcode has broken it more than once, so check the tool's issue tracker when it stops right after an update.

## B. CoreDevice services directly (Poki's `native/bridge`, Rust on idevice)

No runner app. Touch is a media session on `com.apple.coredevice.displayservice` that sends HID contacts in the range `0..65535`. Keyboard input registers a UniversalHID keyboard, which types US layout only. The accessibility tree comes over DTX from the remote AX service (`com.apple.accessibility.axAuditDaemon.remoteAXService`), and apps are launched through RemoteXPC AppService. Input is fire-and-forget: the phone accepts reports and may drop them without an error. A DDI that `devicectl` calls usable can still lack displayservice. If another crate installs `ring` as the process-wide rustls provider, lockdown TLS fails with "device socket io failed": pin one provider (Poki pins aws-lc) before anything connects.

## C. In-process XCTest (Poki's default since late 2026)

A normal app `dlopen`s `XCTestCore`, `XCUIAutomation` and `XCTestSupport` from `/System/Developer`. Then it opens `+[XCTRunnerDaemonSession sessionWithConnection:completion:]` with testmanagerd and calls `enableAutomationModeWithError:`, at which iOS asks for the passcode. Taps are `XCPointerEventPath` paths inside an `XCSynthesizedEventRecord`, sent through `[[session daemonProxy] _XCT_synthesizeEvent:...]`. The screen is read through the XCTest accessibility client (`XCUIDevice.sharedDevice.accessibilityInterface`; screenshots through `XCUIScreen`), the way WDA's `FBXCAXClientProxy` does it, because `XCUIApplication` refuses to exist outside a test bundle. Once the session is open, no computer and no loopback are needed until the next reboot. All of these selectors are private and undocumented.
