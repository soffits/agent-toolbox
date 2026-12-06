---
name: minecraft-mod-development
description: "Use when building or reviewing a Minecraft Java mod."
license: AGPL-3.0-or-later
compatibility: "JDK 21+, Gradle and the GitHub CLI (gh)."
---

# Minecraft mod development

Read `local.md` next to this file first when it exists: this install's mods, repos and accounts, and the designer's own rules for their mods. "The designer" below is the person whose mod it is.

## Needs

- JDK 21+ (26.x needs 25) and the Gradle version the project's CI uses, plus `gh`.
- The project's target Minecraft version and loaders.

## How

1. Take Minecraft, Java, loader, mappings and dependency versions from the project's target and current official sources; remembered versions are usually stale. Live sources: minecraft.wiki answers plain fetches with 403 but serves wikitext at `<page>?action=raw` through curl with a browser User-Agent; Fabric API javadoc is at maven.fabricmc.net/docs/fabric-api-<ver>/, NeoForge 26.x javadoc at lexxie.dev/neoforge/<mc>/, and mod upkeep (loaders, versions, last update, licence) at api.modrinth.com.
2. Before designing, look for the designer's earlier mods on the same theme (in the project notes or the designer's repos), then read their player docs and `AGENTS.md`, and record what to adopt in the new repo's `docs/research/`.
3. The designer's own rules for their mods go into a new mod's `AGENTS.md` on day one and into every brief, since agents drift from them by default. They belong to the designer, so they live in `local.md`.
4. Before coding, pick the smallest end-to-end thing a player would see working.
5. Defaults unless the designer's rules differ: data-driven content that addons can override; compatibility decided by measurement, never id lists; join vanilla's mechanisms instead of replacing them; optional integrations as thin adapters with our own fallback; performance designed in against a stated budget; few keys with context-sensitive taps; every player-visible string localized.
6. Keep gameplay logic free of loader APIs; Fabric and NeoForge registration and event code go in per-loader adapters.

## Watch out

- One loader building says nothing about the other: build and smoke-test each separately.
- A feature counts as working once a real client or server run reaches the intended game state. A compile, green CI or an animation only shows that something started.
- Borrowing from another mod: restate every idea in this mod's own terms (its grade ladders, world rules) before proposing it. Relaying the other mod's structure as is copies tiers and terms that don't fit this world.
- NeoForge 21.1 reads mixin configs only from `[[mixins]]` in `neoforge.mods.toml`. A config named only in the jar manifest is ignored, so the mixin never applies while the build and server start cleanly.
- A dependency is declared in several places: when adding or removing one, update mod metadata, `build.gradle` run deps and the release workflow's Modrinth and CurseForge dependency lists together.
- Run the game tests locally before pushing, push only work that passes, and never rerun a failed CI run before finding the cause: private-repo minutes are limited, and cancelled runs still bill.
- Before calling a dependency, option or path unused, run `git log -S<name>`: it often outlived the code that needed it, or has a reason the designer remembers.

## When

- Before starting a mod or picking its stack, loaders and target version, read `references/new-mod-setup.md`.
- Before setting up CI or cutting a release, read `references/ci-and-release.md`; for registry publishing, `package-registry-submission/references/minecraft-mod-release-automation.md`.
- Before building content generated per world (items, names, histories), map overlays, or porting across 26.x API changes, read `references/generated-content.md`.
- Before reviewing or cleaning up a mod ("is the code clean", "can we ship 1.0"), read `references/review.md`.
- Before verifying on a real dedicated server, writing a temporary GameTest or fixing mixin loading, read `references/neoforge-verification.md`.
- When a GameTest fails on a branch that can't reach it, CI minutes run short, or the roadmap, `AGENTS.md` and `docs/decisions.md` need upkeep, read `references/project-workflow.md`.
- When the designer playtests a pre-release (collecting issues, crash reports, generated places the player must find), read `references/playtesting.md`.
