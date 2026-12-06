# Starting a new mod: toolchain, loaders, version

For "start a new mod / pick the stack". Aim for one shared codebase that builds for every loader that matters, chosen by what the community uses now. Check every fact below live, since they move each release; the procedure is the durable part. CI and releases: `ci-and-release.md`.

## Procedure

1. Run two read-only research helpers in parallel, each writing a findings file early: one on the build toolchain and loader landscape, one on how the feature class works in the current game version (registries, data components, sync) plus prior art. Brief them that MC versions are year-based now and their memory is stale.
2. Decide from what big multi-loader mods actually do: read the `build.gradle`/`settings.gradle` of JEI, Sodium, Iris, Balm and similar on their branch for the target version, not blog posts.
3. Count loader share from Modrinth search facets for the target version (`api.modrinth.com/v2/search?facets=[["versions:<mc>"],["categories:<loader>"],["project_type:modpack"]]`). A loader with a handful of packs is not worth a build even if it still ships releases.
4. Pin versions from the loader's own sources at scaffold time (`maven.neoforged.net/api/maven/latest/version/releases/net/neoforged/neoforge`, the Fabric example-mod branch's `gradle.properties`); a template's pins are launch-day versions.
5. `mod_author` and `license` in `gradle.properties` end up in both loaders' metadata and the in-game mod list: use the author credit and licence the designer chose (`local.md` has this install's) with the full licence text as `LICENSE` and a README licence line. Set them at scaffold time instead of a template placeholder or someone's legal name.
6. Record every choice with its reason in the repo's `docs/decisions.md`, copy the research files into `docs/research/`, and point out the one choice the designer might reasonably overrule (usually the target MC version vs the big modpack version).

## Picture as of the 26.3 era (checked 2026-12-06; re-verify)

- Layout: jaredlll08/MultiLoader-Template (CC0): `common` (ModDevGradle vanilla mode) + `fabric` (Fabric Loom) + `neoforge` (ModDevGradle). No runtime library for players. Architectury is the fallback when a per-loader adapter layer is unwanted (LGPL runtime dep, its Loom lags). Stonecutter only when one codebase must build several MC versions.
- Loaders: Fabric + NeoForge. Forge still ships but has almost no packs on 26.x; Quilt loads the Fabric jar.
- Java, not Kotlin (Kotlin needs a language-runtime mod per loader).
- Target the latest release for a project that will take months; backport to the big modpack version (1.21.1 NeoForge) only on demand, since it means the old obfuscated toolchain.
- JDK: 26.x needs Java 25; install it in a user-level tools folder (`jdk-25`) and use `JAVA_HOME`, leaving the system Java alone.
