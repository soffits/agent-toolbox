# Art direction: from "crude" to concept-level

The spec to hand a frontend agent when the look must reach a painted concept (written for a stylised outdoor scene with buildings, vegetation and water; adapt the list to the game). Procedural boxes and noise shaders top out at "crude", so brief the first look pass with this list and a palette sampled from the concept, not with bug fixes. Order is rough priority.

1. Buildings with craft: bevelled edges, thick eaves with a shadow band, modelled tile or slate courses and ridge, timber frames that differ per house, stone plinths, inset windows with sills and shutters, dormers, chimney caps, flower boxes, lean-tos, porches. 3 to 5 silhouette breaks per building, several variants per kind chosen by structure id plus a stable seed, hero models for landmark structures.
2. A scale bible, written into `art/README.md` and enforced: door about 1.2x a character, fences hip high, trees 1.5 to 3x a roof ridge, smoke and crops at real size. Oversized characters and trees are the strongest single "toy" signal.
3. Organic layout, decided in the view from kernel tiles and deterministic per tile: houses face the nearest road, varied setback and size, a dense core with shared walls, roads bending to doors, worn lighter in the middle, cobbled at focal points, with soft grass edges.
4. Ground as painting: large soft colour zones, wear near paths and doors, tufts, stones and flowers breaking every material edge. Fine uniform speckle reads as carpet.
5. Vegetation kit: five or more kinds (conifer, columnar, round broadleaf, blossom, shrub) with painted gradient canopies, placed in clusters (copses, edge forest, rows along roads and water, orchard), never evenly sprinkled. Instance them (MultiMesh).
6. Light and value: one warm low key light, warm never-black shadows, cool shadow side, AO in crevices, rim light on ridges and treetops, contact shadow at every base. Brightest: plaster, crops, foam; darkest: conifers, cliff shadow. Lighting gets its own pass (see Lighting rounds): rounds that only build craft leave the engine's basic sun and shadows on, and the scene reads "rough" however good the models are.
7. Materials: painted texture per surface (image model), edge wear, curvature highlight, moss and dirt at bases; water with depth fade and soft foam; cliffs with fractures, strata and lit/shadow planes.
8. Story props concentrated at focal points (square, bridge, mill, church), calm areas in between.
9. Framing: a tighter default camera on the core, subtle tilt-shift and edge haze, HUD clear of the subject.

Put the palette in the looks data. The agent judges each GPU round side by side with the concept (`ffmpeg ... hstack`) and its Final lists the pairs and what still differs.

## Turning "it still looks crude" into work

Run vision as an art director on the concept (craft per surface, vegetation kinds, palette as base/highlight/shadow hex) and on the latest GPU shot (ranked causes of cheapness), merge both into a numbered spec in the order above with the sampled palette, write it to a file in the job's task dir, and hand it to the running frontend job as one correction item.

## Tools and where art files live

- Blender headless (an LTS release; models as Python scripts in the repo, exported GLB).
- `image-generation/scripts/gen-image.py`: reads its key itself and never prints it, safe to hand to agents; about 25 s per image. Prompts and the `art/README.md` record: `image-generation/references/request-types.md`, "Game art".
- When Blender-scripted models still read as crude, try free packs before more hand modelling: `references/asset-sources.md`.
- Godot loads only files inside its project folder (symlinks don't work on Windows), so images the game uses live under the Godot project (e.g. `godot/textures/`), while `art/` keeps direction, prompts and concept pieces. Say this in the frontend brief so the agent doesn't invent a copy step.

## Frontend brief defaults

- Animation: every player action and world change (paint, sculpt, structures appearing, changing or disappearing, characters arriving, walking, changing activity, camera moves, HUD panels, speed and day/night changes) gets a matching transition, and the idle world keeps moving (turning wheels, smoke, water, foliage sway). Nothing pops. This is part of the framework being done right, so it goes in the first frontend brief. Drive it from the kernel's deltas (the view decides how a change looks, never what changes) and keep timings and easing in the looks data so packs can tune them.
- Camera for a 2.5D overview game: free orbit (middle-drag orbit and tilt, hold-to-turn keys with eased acceleration and a little inertia, a snap back to the nearest 45° view) plus eased pan and zoom. Fixed 90° steps feel like something is missing. Check every effect (shadows, underside, clouds, post pass) from arbitrary angles.
- Libraries first covers the whole frontend: camera rigs (Phantom Camera, MIT), animation (Godot's AnimationTree), UI themes, scatter, audio, meshing crates, noise, and for large open scenes atmosphere, volumetric clouds, FFT ocean, chunked LOD and star fields. Hand-rolled first versions of these show as sparkle, tiled stars and a missing limb haze. Vendor the chosen library pinned under `godot/addons/<name>/` with its LICENSE and a `THIRD_PARTY.md` line, keep game-specific glue in the project's own scripts, prefer CC0 assets (Poly Haven, ambientCG, NASA star maps), and check it runs on the project's Godot version first. Reject a crate only for a stated reason (e.g. non-deterministic float maths breaks replays), recorded in the progress file. When existing libraries are asked for, put a one-time audit of the hand-written frontend in the next stage plan (replace what an addon does better; don't rewrite working code just to swap). Flat-heightmap terrain addons (Terrain3D) don't fit a world that isn't a flat heightmap, such as a sphere.
- A vendored addon that suddenly costs far more than its own shading (100+ ms frames even where its output isn't sampled) is usually a Godot-version incompatibility: measure per-pass cost with on/off toggles in the shot tour, search the addon's issues for the Godot version in use, ship it disabled until fixed, and record the cause.
- Anchor painterly post effects (paper grain, fibres, pigment wobble, bleed) to the world or to the camera's pan and zoom, never to screen pixels (`SCREEN_UV * VIEWPORT_SIZE`): a screen-fixed texture stays still while the scene slides under it, and reads as "a layer of glass" over the game. Review camera-pan frame sequences, not only stills, to catch it.

## Reviewing a frontend round before merge

Look at its final GPU shots yourself with vision against the concept (overview, a close-up, the feature shots) and list the gaps, including one lighting-only question per shot, since flat lighting goes unnoticed when every review looks at layout and models. Check every checklist item, including ones added mid-run, against the commits. Gaps the frontend owns go back as a second part of the same job (open `- [ ]` items, old `## Final` heading renamed). Gaps caused on the other side (terrain the generator sends, such as a straight coast) are not the frontend's: merge the working frontend, write those gaps into `docs/queue.md`, and give them their own polish job with explicit file ownership.

## Lighting rounds

- Audit before briefing: grep the environment setup (`ssao_enabled`, `ssil_enabled`, `sdfgi_enabled`, ambient and reflection source, shadow settings) and ask vision on 2-3 GPU shots, lighting only, for cast-shadow strength against lit ground, contact darkening at bases, shadow-side temperature, water reflection, and lifted darks. The usual first fixes are Godot's built-ins (SSAO, SSIL, sky ambient and reflections, stronger shadows, water fresnel and glint); a stylised post pass must keep the darks it receives.
- Judge only same-camera pairs or triples at a few fixed spots (a close-up, a street, a forest edge, the coast) and at dusk: simulation clock paused, time of day fixed, every variant shot in one tour run (re-light live between shots, or lay the earlier round's looks over the current ones). Pairs with a moved camera or another hour make vision judge framing instead of light. Back the vision read with numbers from the full-size PNGs (`ffmpeg -i x.png -vf "crop=iw*0.6:ih*0.75:iw*0.2:ih*0.1,signalstats,metadata=print:file=-" -f null -`, comparing YAVG/YLOW/YHIGH and SATAVG per round) and frame times on the target GPU.
- Paused-clock tours never show per-frame rebuild costs, so measure frame times for anything that moves with the camera or a followed person with the clock running.
- The usual swing: a first pass with AO, sky ambient and deeper shadows crushes the darks under canopy; the lift that fixes it washes the frame flat and olive. Ask for the in-between explicitly (lift only what sits in shadow, keep cast shadows and contact darks, remove global haze and colour cast). Check that a shadow-floor setting reaches every material that draws the thing.
- The final balance is the designer's taste call unless they leave it to you: then decide in one brief, merge once a round lands at a usable balance, and leave further polish to art-direction work. Once the look is chosen, have the next round delete the comparison scaffolding (old-round look snapshots, relight registries); git keeps the old looks.

## Where generated art may appear (store pages)

If the game is sold, decide early what the store page and trailer show. Real in-game captures keep the page accurate and avoid arguments about generated marketing art; follow the store's own disclosure rules for generated content in the game. Use generated content where it is the product itself (generated dialogue, say). Generated images are internal direction, textures, sky, character parts, portraits and icons; buildings, props and vegetation are Blender-scripted models; terrain is engine geometry.

The frontend's first brief gets the strongest model, since it must judge its own screenshots over many rounds; weaker models accept the look too early.
