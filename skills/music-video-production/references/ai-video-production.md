# AI video production craft

How to get from approved designs to usable generated shots. Models turn over every few months; check what's current before reusing names. Scripts named here (`draw_frames.py`, `keyframes.py`, `or_video.py`, `upscale.py`, the audio scripts) are project scripts in the MV repo's `scripts/` folder, not shipped with this skill. Code-built shots: `code-built-shots.md`; 3D characters: `3d-characters.md`.

## Project and route

- A project repo holds treatment, lyrics analysis, production plan, rhythm plan, prompt library, workflows, scripts, and a dated log (`docs/log.md`).
- A route that works: an image model for designs and frames, a strong cloud video model for character shots, a local video model on a production machine for environments, your own code for analysis, cutting, and post.
- Shot list format: `shots/<segment>.json` with beat-snapped start/end, lyric word times, which reference sheets it uses, start-frame description, a one-action video prompt, post steps.
- Pacing defaults that held: up-tempo songs use 1–2 bar shots; a shot of 5 s or more must play out a small story with a turn (a slow zoom on an object won't hold).
- Footage review: contact sheets for overview, then consecutive frames at 5–6 fps over the moving part. Vision-model scores miss hand chirality and depth and can mark down clips the director likes.

## Who does what

- **Image model** (an editing endpoint that takes reference images for consistency) draws character sheets, start frames and, when needed, keyframes.
- **Video model** animates one action from an approved start frame (image-to-video), or in-betweens drawn keys. Text-to-video drifts characters, so keep it for shots without them.
- **Your own code** does audio analysis, cut points, colour, transitions, particles and light, compositing and upscaling. Graphic shots (screen grids, countdowns, colour washes) are often better built in code than generated; see `code-built-shots.md`.
- Choose the main video model by a same-shot comparison; price comes second. A free local model is fine for environments; character shots go to whichever model held the characters best.

## Character sheets

1. One shared style block in every prompt, including what to avoid ("not 3D, not photoreal, not glossy digital"); saying "2D" once gets overridden.
2. First round: three distinct directions per character on the same layout (full body front, front three-quarter, back, three expression heads, no text).
3. Mixing: pass the liked sheets to `/images/edits` and say which element comes from which image. Derived forms (dark form, other outfits): edit the approved sheet with "draw the same woman" plus the changes.
4. Draw the approved characters together once before locking, to see them side by side.
5. Keep the approved full-resolution PNGs as references for all later edits; small JPGs go in the repo.

Expect: a rear three-quarter when you asked for front; accessories switching sides between views; close-up heads looking younger than the body (ask for a longer face, defined jaw, natural eye size); fine novel details (aperture irises, skin seams) left out unless given their own close-up edit.

Costume redesigns: offer three directions that differ in what they say about the character (ornate, everyday, tailored), each with a dark form recoloured from the same cut, and list old elements to remove, or chains and slits survive the edit. Recoloured dark forms drift to plain red; name the colours wanted and check shoes and accessories.

**Redraw from scratch after a big design change.** Chained edits keep the old sheet's habits: hair fanning sideways like wings into a matching pastel background, and hair spread behind the body in the back view. Vision models score these sheets highly while the problem is obvious to a person, so look yourself. For the fresh sheet pass only a face crop, and ask for a flat mid-tone background, hair hanging with gravity and covering the back, darker shadow plus ink outline on pale hair. When checking, ask vision directly about back-view layering and silhouette.

Show options one per image at full size; stacked images are unreadable on a phone. If a round varies only one thing, say so in the first line. Keep each option's prompt and a small copy in the repo, with what still needs fixing.

## Start frames for a segment

`draw_frames.py shots/<segment>.json [--only S03,L1] [--workers 4]` draws every shot's start frame in parallel. The prompt is shared blocks (style, one identity line per character, world, a frozen-time block for shots marked FROZEN, a hands rule) plus the shot's own text, and references go in the order of the shot's `uses` list, named by position in the prompt ("image 1 is the hero's character sheet").

- The image model returns 3:2; keep important content in the central band for a 16:9 crop.
- Write scale and gaze in capitals when they carry the story ("the small figure is TINY, looking UP"); the default is a big front-facing character.
- Genre words override "2D" (a named painting genre comes back glossy photoreal even with a 2D reference). Describe the look in 2D terms (flat washes, ink outlines on every object) instead of naming the genre.
- Review all frames on one labelled 4×3 contact sheet (`ffmpeg` `hstack`/`vstack`), redraw only failures.

## Image-to-video prompting

- Start from a dense, on-concept frame; a lone object on black gives a thin clip however good the prompt.
- Describe the motion: who does what, how hair, cloth and light move, the camera. Re-describing the image invites repainting.
- **Short and action-first**: 2–4 s, main action on frame 1 ("immediately, on the first frame…"). Every model pads clips with idle time at both ends; you keep the best 1–2 s and trim the rest.
- **One action per clip.** Second and third beats get skipped or garbled; get them from the next cut.
- **2D camera grammar for drawn characters**: locked, side-on, pans, push-ins. Orbits and flythroughs give the background real 3D parallax while the characters act like cut-out standees and flicker between linework and 3D shading. Keep orbits for character-free or photoreal shots. State the end framing; models still drift into push-ins.
- **Fast full-body action breaks characters**: a spin becomes a blur-morph where figures swap places, and costumes change afterwards. Use keyframes, split big actions across a cut.
- **Busy costumes shimmer**: fine patterns on fast-moving fabric become harsh crawling lines while the body smears. Give detailed characters a simplified motion costume (large colour shapes) for action shots.
- **Thin or translucent signature elements vanish**: a faint glow or outline reads as haze and is dropped in the first second. Draw them bold, opaque and saturated in the sheet and every start frame (dark rim on bright backgrounds). If one disappears, trace it back through sheet → pair image → start frame before blaming the video model.
- **Pale on pale melts**: a pale character on a pale background dissolves mid-motion. Darken the background behind the character or add a rim shadow.
- Hands reaching toward the camera can come out mirrored, and hand-on-glass gets the depth wrong; keep hands away from the lens.
- **Keep a short negative list per shot type**: name what you have seen go wrong or what the references would leak (a character sheet's grey backdrop and panel borders, a coat or bag worn in the reference but not wanted) and pair each entry with the positive it protects. Leave out things the references don't contain; naming them can put them in.
- **Keep texture words off faces**: pores, subsurface scatter and film grain belong on fabric, night scenes and backgrounds. For a photoreal face ask for even soft light and a live highlight on the cheekbones; pore and grain words age a young character, and "glass skin" reads as plastic.
- **Write an expression as a reaction to an event**: the cause (a sound, a touch, a line) comes first, then the brows, jaw and lips, where the eyes go, a breath or swallow, and the end state. "Sad" alone plays at full volume from frame one; "eyes wet, no tear falls" holds back.

## Keyframe in-betweening (only when a single start frame fails)

Try one start frame on a strong cloud model first; it usually beats a dense keyframe chain on a weaker model for far less work. When keys are needed:

1. Draw each key with `/images/edits`: image 1 = previous key (pose continuity), image 2 = the master frame (stops background and light drifting), then the character sheets; prompt "keep everything identical…; change only the pose: …". Project script: `keyframes.py shots/<shot>.json [--only K3]`. Images cost far less than video, so draw as many keys as the motion needs.
2. Add a key at the extreme of a big action (the turn caught back-to-camera, hair flying flat); start and end alone give a smear-morph.
3. Hero motion: a key every ~4–6 frames; ambient motion: start and end only. Compare every key with the master frame as well as its neighbour: over a long chain the image model redraws busy costumes, and the in-betweener faithfully animates the change.
4. Animate each pair as its own segment with first + last frame and a motion-only prompt plus "fixed camera, framing and lighting never change, no added effects, both figures stay solid".
5. Join with ffmpeg, dropping the duplicate first frame of each later segment (`trim=start_frame=1,setpts=PTS-STARTPTS`, then `concat`). Review at 8 fps around each key; ghosting just before or after a key shows where another is needed.

## Picking cloud video models

1. List what the provider actually offers: OpenRouter `GET /api/v1/models?output_modalities=video`, then `GET /api/v1/videos/models` for each model's `supported_frame_images`, durations and resolutions.
2. Check current blind-vote leaderboards (Artificial Analysis, Arena video arena), image-to-video and text-to-video separately, and recent community reports on 2D/anime.
3. Shortlist 3–4 current models, record why in the project repo, and run them on the same frame and shot as the local model. Deliver a labelled side-by-side grid video.

OpenRouter's video API is in its docs; a 404 "ZDR violation (account settings)" means the account's zero-data-retention setting excludes every video provider; the account holder has to relax it at openrouter.ai/settings/privacy. Project script: `or_video.py`.

Record each model's verdict per shot type in the project repo. Failure modes worth testing for: a first-frame-only model gliding on sideways runs, scenery popping in on flythroughs, requested effects rendered as generic laser streaks, and 2D colour over a real street turning into glossy 3D liquid. A pricier cloud tier of the same model family is not automatically better than its local build.

A local open video model on a GPU machine (through ComfyUI) typically holds painted environments and a warm human character, loses intricate glass or iridescent designs in big motion, and has no snappy cartoon timing. Use it for environments, atmosphere, short cuts and in-betweening; send hero close-ups to a stronger model.

## Upscaling painterly footage

Generate at the model's native maximum and upscale in post (`upscale.py`): `hqdn3d` denoise on the source, Lanczos to 1920×1080, optional 30–50 % blend with an anime upscale, no sharpening.

- Denoise before scaling; it calms the shimmering "wormy" texture on moving detail without smearing edges.
- Skip sharpening: unsharp mask turns that shimmer into glittering lines that are easy to spot.
- Real-ESRGAN `realesr-animevideov3` crisps lines but flattens watercolour into plastic blobs, hence the partial blend. Leave temporal frame-mixing off; it ghosts fast motion.
- When an artifact appears, compare the same crop raw-resized, processed and denoised to tell generation from post.

## Audio analysis

`analyze_audio.py` (librosa: tempo, beats, downbeats, sections, per-second loudness and onset density), `lyric_times.py` (faster-whisper word times: timings good, words often misheard, so take the text from official lyrics), `plot_timeline.py` (energy chart with sections). Run with `uv run --python 3.12 --with ...`; decode audio with ffmpeg yourself for faster-whisper, and clear `PYTHONPATH` before matplotlib so another environment's Pillow isn't picked up.

Keep a list of outside MV/PV tools read but not tested in the project notes.
