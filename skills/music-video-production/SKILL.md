---
name: music-video-production
description: "Use when developing artistic music videos or music-led edits, including AI-generated footage."
license: AGPL-3.0-or-later
compatibility: "ffmpeg, Python 3, an image and video model route, and a GPU machine for local diffusion."
---

# Music-video creative workflows

Read `local.md` next to this file first when it exists: this install's current project, production machine and GPU-job rules, accounts and the director's taste. "The director" is the person whose film it is.

## Needs

- ffmpeg, Python 3, an image-generation route and a video-generation route (cloud, or local diffusion on a GPU machine).
- The director's taste, from `local.md` or their notes. If none is recorded, ask what they love and avoid, look at what they brought, and write it down before designing: a wrong look costs a whole round.
- One private Git repo per project, in English, with a dated log of decisions and test results; commit as you go. Large media stays out of Git (production machine, then a file library). A short summary in the director's own language can link to the repo.

## How

1. Settle what is being made: an edit of existing footage, a generated MV, an illustrated or animated PV, or a mix. A song, references and a loose scene are enough to start; ask only what changes the next decision.
2. Read the full lyrics first, bridge and ending included, from an official source where possible. Keep apart what the song states, plausible readings, fan theories and the director's adaptation; call a sequel, death or reunion "canon" only with a source.
3. Reflect the concept back before changing it, then build the visual concept: arc, motifs, colour progression, a few signature moments (`references/concept.md`).
4. Choose the production route after the concept. Read a tool's actual code, docs and skill files, beyond its README, run a small on-concept test, and log the result.
5. Measure the track before judging any pacing: tempo, beats and bars, sections, loudness, hit density, when each lyric line is sung. Busy-hit sections cut on bars or beats; loud sections on sustained chords get speed from motion inside the frame, not more cuts.
6. Test the hardest moment first: a style frame and a short sequence for the hardest look or continuity problem. Expand only once it works.
7. Produce a segment frames-first: the shot list as data, all start frames drawn, reviewed on one labelled contact sheet (story beat, on-model, signature elements, hands, crop), failures redrawn, and only then spend on video.
8. Review real footage throughout, frame to frame over the moving parts, since flicker, mirror-flips and dead holds only show there. Find out whether a defect comes from generation or post before fixing it.

## Watch out

- Be an artistic collaborator: the director brings inspiration and rough images and talks in pictures. Develop them into a stronger concept, keep what matters to them, suggest improvements with reasons, track which ideas they accepted. They should not have to specify shots or learn film terms.
- A note like "cut faster" or "this looks flat" opens a discussion: check it against the audio analysis and the frames, agree or argue. When someone says something looks off there is usually a real defect; find it in the frames.
- Author the picture: the image model draws each start frame and the video model performs one simple action from it. Use the least drawing that works, extra keys only for shots that fail without them.
- Design effects yourself (light, cracks, particles, colour bursts) and composite them in post; model effect presets and effect prompts look cheap and dated.
- Characters must read in motion: a few large, readable costume shapes hold up; fine iridescent textures and segments in hair break up and read as unsettling.
- Every clip shown is judged as a sample of the film, so make even a pipeline test on-concept, on-tempo and dense, or label it a pipeline test.
- Say timing was analysed only after running the analysis, and whether a tool was only read, smoke-tested, or used for reviewed footage. Vision-model scores are a first pass: the director decides from the clips.
- When the ask is only lyrics or concept, deliver interpretation and ideas: local installs and small free tests are fine, but paid renders and GPU jobs wait until the director asks to make it. Then carry it through real renders and playback checks.
- If the production machine is shared with other uses, check its usage rules before every GPU job and stop at once when asked to pause: a render can take the GPU from whoever else needs it.

## When

- Before reflecting a concept back, building the visual concept or choosing a route, read `references/concept.md`.
- Before character sheets, start frames, video prompts, keyframes, picking a cloud video model, upscaling or audio analysis, read `references/ai-video-production.md`.
- Before building shots in code (geometry, text, grids timed to beats), read `references/code-built-shots.md`.
- Before aiming for a unified 3D look from generated designs, read `references/3d-characters.md`.
