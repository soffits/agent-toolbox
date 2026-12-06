# Image and video marks: kinds, checkers, the heavy routes

## Three kinds of mark

1. **Visible labels** (for example the Gemini sparkle): detected and filled locally, so you can see whether it worked.
2. **Metadata** (C2PA, EXIF, XMP, IPTC, TC260): stored in the file. Removing it leaves the provider's own records untouched.
3. **Invisible pixel watermarks** such as SynthID: unreadable locally.

## Checking an invisible mark

- Since 2026-10-07 Google's public checker [SynthID Detector](https://synthid.com/) also detects partner marks, OpenAI GPT image models included (`gpt-image-*-sunburst` output counts). It needs a Google sign-in and its terms forbid testing watermark removal, so use it only to check an image you didn't alter.
- The signed-out check for an unaltered OpenAI image is OpenAI's [verify page](https://openai.com/research/verify) (C2PA and SynthID), in a signed-out browser window.

## Breaking an invisible mark

- `invisible` mode regenerates the whole image to try to break the mark. It needs an NVIDIA GPU and large model downloads, changes faces, text and detail, and holds for that one file only. Hand the result over saying what changed; don't run a removal through a provider's checker.
- The other route is a ComfyUI redraw workflow: a light image-to-image pass plus a face pass. Start at the lowest strength, since stronger passes drift faces further.

## Extras

The default install covers visible marks and metadata. Install an extra only when the task needs it, and mention it: LaMa, MI-GAN, TrustMark, video, and the multi-GB diffusion and invisible-mode models.

## Video

Video needs the video extra. It runs ffmpeg on untrusted files, so use a scratch folder and timeouts. Some HDR inputs are refused rather than preserved.
