---
name: audio-music
description: "Use when generating music or sound effects with local models (AudioCraft, HeartMuLa) or analysing a track."
license: AGPL-3.0-or-later
compatibility: "Local models (AudioCraft, HeartMuLa) need a GPU machine; Suno prompts need nothing."
---

# Audio and music

Read `local.md` next to this file first when it exists: which GPU machine this install runs music models on, and how to reach it.

Local music and sound generation, and analysing a track. Lyrics and prompts for hosted song generators such as Suno are a separate job. Timing analysis (tempo, beats, sections, lyric times): `music-video-production/references/ai-video-production.md`, "Audio analysis".

## Needs

- A GPU machine (`remote-machine-access` reaches another one; ComfyUI there can also host audio nodes). Check the model supports that GPU generation first: Blackwell needs a recent PyTorch/CUDA build, and upstream issues report problems on some RTX 50-series cards, so test a short sample on one before planning around it.
- `uv` and `ffmpeg`.

## How

1. Full songs with vocals from lyrics: HeartMuLa, or a hosted generator like Suno. Instrumentals or sound effects from a text description: AudioCraft (MusicGen, AudioGen).
2. Install into a throwaway environment, e.g. `uv run --python 3.11 --with audiocraft==<version> python gen.py`. Pin the version: an unpinned install takes whatever upstream released last, and a take you want to redo needs the same code.
3. Make one short sample (10 to 30 s) before the full length. Keep the prompt or lyrics, tags, seed, model version and output path with the result, so a good take can be redone.
4. Check the result by listening, or look at its spectrogram (`ffmpeg` `showspectrumpic`).

AudioCraft: usage and parameters are on the model cards (`facebook/musicgen-*`, `facebook/audiogen-medium`); every size fits a 16 GB card. Calls up to about 30 s work best; longer pieces need continuation. For weak output, raise `cfg_coef` and make the prompt more specific.

HeartMuLa (open-source, Suno-like; Apache-2.0): repo `github.com/HeartMuLa/heartlib`, models `HeartMuLa/*` on Hugging Face. A full song from lyrics plus tags takes about real time on a GPU, MP3 at 48 kHz. The official HeartMuLa agent skill has the install, the two transformers-5.x source patches, the checkpoint downloads and the parameters.

## Watch out

- The system Python or another tool's environment has pinned dependencies that the install breaks: always a throwaway environment.
- Done means listened to or its spectrogram looked at, not only `ffprobe` passing.
- HeartMuLa on 16 GB: `--lazy_load true` (the 3B peaks around 6 GB). Keep HeartCodec at fp32, since bf16 hurts quality.
- Tags are comma-separated with no spaces (`piano,happy,female-vocal`); lyrics use `[Verse]`, `[Chorus]` and so on. The model often follows the lyrics over the tags.
