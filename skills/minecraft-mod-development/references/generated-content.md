# Per-world generated content, map overlays, API shifts

For a mod whose items, techniques, groups or names are generated from the world seed. Check each fact against the target version (re-verify).

## Registries, seed output, sync

- Items, blocks, entity types, effects and component types are fixed at startup and must match client and server, so generated content can't be new items. Use a few generic registered items whose stacks carry an id into world data.
- Mod-defined synced data registries (Fabric `DynamicRegistries.registerSynced`, NeoForge `DataPackRegistryEvent.NewRegistry`) load before the seed is known, so they hold the shipped grammar (word parts with meaning tags, templates), not seed output.
- Seed output: generate once into world saved data, never regenerate, store the generator version; later generator versions only add entries from a separate sub-seed. Golden tests (fixed seed to expected output) catch drift. Hex Casting's per-world patterns are the precedent.
- Sync the saved data during the configuration phase (both loaders have configuration tasks and packet splitters for large payloads).
- Looks: vanilla item model definitions with stacked grayscale layers, selection by a string on the stack and tints from it; no runtime resource-pack library needed.
- Names: store word-part ids plus a pattern and render through translation keys, so every language file works.

## Design guards

- Against "procedural oatmeal": every part carries a fixed meaning players can learn, and generated things tie into mechanics and causes (a generated group's history explains its element and enemies).
- Generation only feels generated with enough parts: a dozen item kinds from 5 properties and 7 effects, or abilities from 4 delivery methods x 7 payloads, play like a hard-coded list even when seeded. When the designer says a system "feels hard-coded", count the data parts (`find data/<mod>/<mod>/<registry> -name '*.json' | wc -l`, the codex `count`s, the building-block classes) before blaming the architecture, and propose widening the part vocabularies rather than restructuring.
- Keep the rule skeleton (progression tiers, element cycle, damage pipeline) fixed per world and randomise only what grows on it; a random skeleton leaves players nothing to learn. Fixed still means shipped data, replaceable by a datapack.

## History and places grounded in terrain

To measure what a terrain mod really does (early sampling vs generated chunks, sample cost, village finding): decompile the server jar, run a small offline benchmark and a probe mod on a real dedicated server with Chunky, and keep the worked example and numbers in the project's `docs/research/`.

- The map is needed before chunks exist: sample what noise/density functions expose at world creation (heights, biomes, climate, structure placement) for the coarse plan, and bind things only visible after chunk generation (feature-placed islands, decorations) to placeholders that resolve when those chunks generate, so the history stays consistent wherever the player goes first.
- Measured on 26.3: `ChunkGenerator.getBaseHeight` (every generator must implement it) gives column height and fluid levels without chunks at about 0.2 ms per sample (about 10k samples/s on 2 threads); it matches real chunks within a few blocks for vanilla, Tectonic and Terralith, but not surfaces, carvers, features or structures. Feature-built islands (Terralith skylands) are invisible early, only their biome shows. Validate early samples against the spawn chunks, which already exist at startup, and fall back to chunk-driven placement for a dimension whose generator lies. Chunk pre-generation (about 30-60 chunks/s on 2 cores) is too slow to be the default.
- Bind a placeholder only once its whole region has generated, using a seeded scan, so the chosen spot doesn't depend on chunk order.

## 26.x API shifts that break older plans (checked 2026-12-06)

- Villager trades are data-driven since 26.1 (Fabric's `TradeOfferHelper` removed, no NeoForge trade event); per-world trade content goes through a custom loot function inside static trade entries.
- In 26.3 `ultrawarm`, `natural`, `piglin_safe`, `bed_works` moved from dimension_type to environment attributes; classify dimensions from the remaining fields, those attributes and measurements.

## Map overlays and map mods

- A data-driven layer registry (which world field, colouring, who may see it); the server sends only what the player knows; draw through our own minimal view plus adapters for popular map mods' APIs.
- Map mod adapters (26.3 picture, re-verify): JourneyMap has the only documented in-game overlay API (the server can push polygons to one player; `-common` API jar for multiloader); BlueMap (MIT, plain-Java API) for server web maps; Xaero has the most users but no overlay API (others mixin into it). Web maps show every layer to anyone, so only admin-public layers go there. Pattern: one shared renderer and sync, thin adapters (Create's train map).
