# Verifying a NeoForge mod on a real server

## Toolchain

- NeoForge 1.21.x needs JDK 21 and the Gradle version the CI uses. Keep them in a user-level tools folder (`jdk-21`, `gradle-<ver>`) and run with `JAVA_HOME=<tools>/jdk-21 nice -n 10 gradle <task> --no-daemon -q --max-workers=2`.
- Dependency jars (API, full mod, NeoForge sources) are in `~/.gradle/caches/modules-2/files-2.1/`; `jar xf` + `javap -p` answers API questions faster than docs.
- Treat `-Xlint:deprecation` notes as findings: in `ModConfigSpec`, the `defineListAllowEmpty` overload without a new-element supplier is deprecated because the config screen then cannot add list entries.

## Mixins on NeoForge 21.1 (FML 4)

- FML reads mixin configs only from `[[mixins]]` in `neoforge.mods.toml` (`config=...`, optional `requiredMods=["othermod"]`). The `MixinConfigs` jar-manifest attribute is ignored, so a mixin declared only there silently never applies, even though the build and server start cleanly.
- `requiredMods` replaces a hand-written `IMixinConfigPlugin` presence check.
- Prefer MixinExtras (bundled with NeoForge) such as `@WrapWithCondition` over `@Redirect`: two mods redirecting the same call conflict, wrapped conditions chain.
- Prove application by reflection inside a test: the target class gains methods named like `wrapWithCondition$...$<yourmod>$<handler>`. Zero such methods means the mixin is not loaded.

## Temporary GameTest recipe

Temporary only: never commit the test, structure, or build.gradle edits (save the real build.gradle aside and restore it).

1. build.gradle: add a run `gameTestServer { type = "gameTestServer"; gameDirectory = project.file('run/gametest'); systemProperty 'neoforge.enabledGameTestNamespaces', '<modid>' }`. If the test touches a dependency's internal classes (e.g. Mekanism `ModuleContainer.addModule`), temporarily switch `compileOnly ...:api` to `implementation` of the full jar.
2. Structure: write a tiny gzip NBT at `src/main/resources/data/<modid>/structure/empty.nbt` (DataVersion 3955 for 1.21.1, size [3,3,3], one air palette entry, one block, empty entities).
3. Test class: `@GameTestHolder(MODID) @PrefixGameTestTemplate(false)` and `@GameTest(template = "empty")`. With the holder, a template written as `modid:empty` gets the namespace prepended twice and crashes the server.
4. Players: `helper.makeMockServerPlayerInLevel()` has no network channel, so mods that send packets (syncing player data) throw. Build a `ServerPlayer` with a `ServerGamePacketListenerImpl` subclass whose `send(...)` overloads do nothing.
5. Fire the mod's tick logic by posting `PlayerTickEvent.Post` to `NeoForge.EVENT_BUS`; `player.doTick()` runs every mod's tick and hits the packet problem again.
6. Use `damageSources().fellOutOfWorld()` (or similar bypassing types) to test pure protection logic without armor absorption muddying the numbers.
7. Log a marker line per check (`LOGGER.info("TMPTEST ...")`) and grep the run log for it plus `required tests passed/failed`.
8. Optional-mod path: download the optional mod and its library deps from Modrinth (`/v2/project/<slug>/version?loaders=["neoforge"]&game_versions=["<mc>"]`) into `run/gametest/mods/`. Then also start `runServer` without them to confirm the mod still loads.

## Running a dedicated server non-interactively

- `runServer` waits on stdin and does not exit on its own; run it under `timeout -s KILL <secs>` with `< /dev/null` inside one call, then grep for `Done (`. A foreground call without a timeout hangs the tool.
- Pre-create `run/server/eula.txt` (`eula=true`; the person running the server accepts Mojang's EULA, so confirm with them first) and a flat-world `server.properties` so startup is a few seconds.
