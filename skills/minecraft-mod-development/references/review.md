# Reviewing or cleaning up a mod ("is the code clean", "can we ship 1.0")

1. Read every source file yourself when the mod is small (under ~1-2k lines); a brief costs more. Also read the mod metadata, the mixin config, `build.gradle` and the release workflow, since dependency and loading bugs live there, not in Java.
2. Before calling a dependency, option or path unused, run `git log -S<name>` to see why it was added. A dependency often outlived the code that needed it, and the designer may remember the original reason, so state both in the finding.
3. Prefer the library's own API over hand-rolled loops; check the API jar with `javap` from the Gradle cache instead of guessing signatures.
4. Check optional-mod integrations against the target mod's current source (its GitHub branch for the MC version) so the injection target still exists.
5. Verify behaviour with a temporary GameTest on a dedicated server, including the optional-mod path with the real optional jars dropped into the run's `mods/`, and a plain server start without them. Toolchain, mixin loading rules, the GameTest recipe and headless server runs: `neoforge-verification.md`. Delete the temporary test and run dirs before committing.
6. Release-readiness answer: a feature whose real path was never exercised in a release (just fixed, or never actually loaded) argues for one more beta before 1.0, even when the code is clean. Say what was verified and what still needs a real in-game encounter.
