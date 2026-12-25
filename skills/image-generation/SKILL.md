---
name: image-generation
description: "Use when generating or editing images, or hooking up an image provider or model."
license: AGPL-3.0-or-later
compatibility: "Python 3.11+ and an OpenAI-compatible images endpoint for scripts/gen-image.py."
---

# Image generation

Read `local.md` next to this file first when it exists: which provider and model this install uses, where the keys live, standing style and avatar preferences.

When someone asks for an image, deliver the image.

## Needs

- An image route: the harness's own image tool, or `scripts/gen-image.py` against an OpenAI-compatible images endpoint (`--prompt-file p.txt --out x.png [--size] [--quality] [--model] [--ref ...]`; with `--ref` it edits). Its settings are the `[image]` table of the toolbox config; `--help` lists the keys.
- A stored key. The script reads it itself, so coding agents get the script, never the key.
- Local diffusion instead: ComfyUI on a GPU machine.

## How

1. Read the request: subject, style, composition, aspect ratio, use, text or not, references, new image or edit. A broad but sufficient request gets a tasteful default and a draft, not style questions.
2. Pick the route. A new tested route may replace the script's default (note the old value, tell the user afterwards); ask first only for a paid provider or plan.
3. Test only a new or changed route, with one low-quality square image and no text. A model ID works once an image file comes out and opens.
4. Write the prompt: composition and how it reads as a thumbnail, the look in words (no living artists' names), few concrete negatives, quality to match how polished it must be.
5. Check the file, then the picture. `scripts/inspect_image.py <file>` gives the real format and size of a PNG, JPEG or WebP (providers ignore `size` and may return JPEG or WebP). Then look at it with an image viewer for prompt match, apparent age, thumbnail readability, stray text or watermarks, extra limbs, hands, eyes, jewellery. Regenerate when a flaw ruins it for its use.
6. Send it as a native attachment with a short note; for a requested surprise, only the image.

## Watch out

- "No image models" is often wrong: a chat provider can serve image models without being a registered image backend. List its models first.
- An edit of an edit after a big redesign keeps the old pose, hair and background habits. Start fresh from a minimal reference such as a face crop.
- Candidates stacked into one image are unreadable on a phone. Send one per image.
- Game item and block textures: never downsample model art to 16x16, it turns to mush. Ship items at 64 px and block faces at 32 px when the game allows; a hand-drawn 16 px grid only for a strictly vanilla look.

## When

- Before avatars, portraits, image-to-3D reference sheets, game art, UI concepts or a batch render, read `references/request-types.md`.
