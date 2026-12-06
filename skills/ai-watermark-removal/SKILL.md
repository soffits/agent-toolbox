---
name: ai-watermark-removal
description: "Use when removing or checking AI watermarks in text, images or video."
license: AGPL-3.0-or-later
compatibility: "Python 3.11+ for scripts/naturalize.py (needs an OpenAI-compatible chat endpoint); scripts/raiw needs uv."
---

# AI watermark removal

Read `local.md` next to this file first when it exists: which rewrite model and endpoint this install may use, where `raiw` lives, GPU machines and tuned redraw workflows.

## Needs

- Text: `scripts/naturalize.py` and an OpenAI-compatible chat endpoint serving a model that is neither Claude nor Gemini (providers go in the `[naturalize]` table of the toolbox config; `--help` lists them).
- Images and video: [`remove-ai-watermarks`](https://github.com/wiltodelta/remove-ai-watermarks) (Apache-2.0) through `scripts/raiw`, which refuses a modifying command without `-o`. Install it with `uv tool install remove-ai-watermarks`; `raiw --self-update` upgrades it, only when asked, so a new upstream release isn't run unreviewed. Run `raiw` by path or link it onto `PATH`. Usage: `raiw <identify|visible|metadata|invisible> input -o output [--keep-metadata]` passes through to upstream (`raiw <command> --help` for each); `raiw --self-update` is the only option of its own.

## How

Text. Claude's mark sits in word choice, with no hidden characters, so only a rewrite by another model breaks it.

1. `python3 scripts/naturalize.py draft.md -o final.md` (default `--strength medium`). Exit 3 means the rewrite lost a URL, number, email or code span: put it back.
2. On a `kept_4grams` warning, run it again on its own output.
3. Read the result against the draft for meaning, facts and tone.
4. Report "reworded by <model>, X% of 4-word runs kept".

Images and video:

1. Copy the source into a scratch folder, `sha256sum` it, then `raiw identify input.png --json > identify-before.json`.
2. Do only what was asked:
   ```bash
   raiw visible input.png -o visible-clean.png --keep-metadata
   raiw metadata input.png --check
   raiw metadata input.png --remove -o metadata-clean.png
   raiw erase input.png --region x,y,width,height -o region-clean.png --keep-metadata
   ```
3. Check: source hash unchanged, output has the right format and size, the edited area at full resolution (blur patches, repeated texture, halos, damaged text or faces; redo a bad fill), `raiw identify` on the output against before. For video also duration, streams, audio and frames around the edit.
4. Report what was removed and checked ("the sparkle is gone; corner clean at full size", "no local signal found, so inconclusive").

## Watch out

- Never reword with Claude or Gemini: each stamps its own mark on the new text. An open-weights model is clean, and so is an OpenAI API model with its watermark off (the API default, but the customer's choice).
- Synonym swaps barely dent the mark, since the signal lives in runs of consecutive tokens: the sentence structure has to change.
- Keep `medium`: `light` changes only about a fifth of the tokens and leaves the 4-word runs the detector keys on.
- A rewrite can soften "must" to "should" or drift in register. Fix by hand only sparingly: a Claude edit adds marked tokens back.
- Reword only text where AI involvement needn't be disclosed and a machine-written look would hurt it. Where a school, employer or venue requires AI use to be declared, rewording to hide it is dishonest, so don't. Everyday mail and public docs stay as they are, since a rewrite makes them stiffer.
- Removing provenance labels is restricted in some places (China's AI-content labelling measures, EU AI Act Art. 50 disclosure duties for deepfakes) and by some providers' terms. Do it only for the user's own content where no disclosure is required, never to pass generated media off as real.
- The text detector is private, so success can't be checked. Never claim "clean", "human-made", "undetectable" or "all AI traces removed".
- `raiw metadata --remove` overwrites the source without `-o`; always write to a separate file.
- Upstream strips visible marks and metadata together: pass `--keep-metadata` unless both were asked. Metadata removal leaves the provider's own records untouched.
- "Nothing detected" means unknown. A SynthID note from C2PA data is metadata, not a pixel check, and screenshots or social uploads strip metadata but keep pixel marks.
- Invisible pixel watermarks (SynthID) can't be read locally. The `invisible` mode regenerates the whole image (NVIDIA GPU), so faces, text and detail change and the result holds for that one file only: say what changed. Never use a provider's checker to test a removal: their terms forbid it (Google's SynthID Detector does).
- The default OpenCV fill smears texture, fur and hard edges. MI-GAN and LaMa fill better but download models; say so when installing extras.
- If auto-detection misses a label, name the provider only if you know it.
- Video runs ffmpeg on untrusted files: use a scratch folder and timeouts. Some HDR inputs are refused.

## When

- Before judging how a text watermark works, whether it can come off, or how sure a result is, read `references/text-watermark-research.md`.
- Before invisible-mark work, a ComfyUI redraw, or checking whether an image carries a mark, read `references/image-marks.md`.
