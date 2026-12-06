# Code-built shots (ManimGX)

ManimGX (Manim CE's Python API on a Rust/wgpu renderer, PBR lights, bloom, `ImageMobject`, Typst text with CJK fonts) suits shots that are geometry, text or layout: points / circles / waves / fractals, countdown titles, grids of the project's own frames, anything timed exactly to beats. It does not replace image/video generation: it cannot draw hand-drawn characters or their motion, and has no glass refraction.

- Run without installing: `uv tool run --python 3.14 manimgx render scene.py -r 1280x720 --fps 30` for drafts; agent docs at `https://manimgx.academa.ai/llms-full.txt` (grep it locally, it is ~2.5 MB).
- Check with `manimgx inspect scene.py [-t 1.5,end]` and look at the storyboard PNG before rendering the full shot.
- Render heavy drafts on a GPU machine; a GPU-less container falls back to CPU lavapipe and takes ~15 s per second of 720p30 for a simple 3D scene.
- In a `ThreeDScene`, pin 2D overlays (image grids, titles) with `add_fixed_in_frame_mobjects`, or the camera angle skews them.
- Bloom (`self.camera.bloom`) only spreads light from mobjects with a `Material` lit brighter than white; plain mobjects never glow. A translucent `Sphere` reads as a tinted wireframe ball, so draw hero glass objects with the image model and composite.
- Mixed Latin + CJK text falls back to a different font for the CJK glyphs; set one font that covers both when it shows.
- New, fast-moving project: re-check the version and docs before relying on an API, and keep it to a few shots rather than the whole film.
