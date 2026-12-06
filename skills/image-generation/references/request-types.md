# Recipes for particular image requests

Avatars, portraits, 3D reference sheets, game art, UI concepts, batch renders, article illustrations.

## A portrait from what is known about someone

When asked to draw a person with no photo to work from, gather what the requester has already said about them first. Keep known facts (preferences, life) apart from unknowns (their real appearance), make a few definite choices about the person, clothes, and setting, and pick one or two interests rather than all of them. If they want a surprise, work from what you have instead of asking more questions.

## Avatars

Fit the crop to the subject (person, animal, object, icon).

For a human or anime avatar: original young adult, head and shoulders, face large enough to read as an icon, restrained palette with one motif, square, clean atmospheric background, "no text, no logo, no watermark, no extra people, no chibi proportions, no childlike appearance". Choose the palette fresh each time; one that worked once is just one option.

Say whose avatar each candidate is before showing it. When someone asks for "an avatar" for their own app, draw their style (`local.md` may note it) and keep any other character's look out of it.

Look at each candidate yourself at full size and as a small circle before picking; redraw until it works at both sizes.

## Reference images for image-to-3D (Tripo, Meshy, TRELLIS, Hunyuan3D)

- One figure per image, full body, front view.
- Symmetric A-pose with the arms about 35° out so flat background shows along the whole inner arm; open hands; legs apart where the outfit allows.
- Eye-level straight-on camera, flat even lighting with little paint texture.
- Solid background in a colour that contrasts with the hair and clothes; a clear margin above the head and below the feet.
- Long hair goes behind the back: hair in the arm-torso gap fuses arm and body into one mesh.
- Draw it fresh with the approved sheet as a reference instead of cropping the sheet (expression rows, mixed poses and perspective confuse the 3D tools).
- Check the result with vision for exactly these points and redraw once with a targeted edit if the gaps or margins fail.
- Say what will still come out badly (wide hair, long skirts, thin coat tails) and that the back is guessed unless a matching back view is added for multi-image mode.

### Multi-view sheets (front/back/left/right for Hunyuan3D-2mv and similar)

Draw each view as its own edit with the approved front A-pose, the design sheet and (for sides) the finished back view as references, same prompt body plus a VIEW block.

Side views drift to a 3/4 twist with swinging arms and staggered feet, and accessories land on the wrong side. Say "strict 90-degree profile, only the edge of the coat opening visible, arms hang at the sides, far foot hidden behind the near foot", and name the nose direction and which side's accessories are visible or hidden. Check each side view with vision for nose direction, twist and accessory sides, and redraw; it typically takes two or three rounds.

## Game art (concept art, textures, sprites, portraits)

A generated scene is one painting with loose perspective, so it can't be sliced into tiles or pieces that join cleanly. What the image model makes and what is modelled instead: `game-development/references/art-direction.md`, "Where AI art may and may not appear".

- For the image model: concept art and palette, tileable ground textures, paper-doll character parts drawn separately (hair, face, clothes) for random combination, portraits and expressions, icons. Explain the split with the first concept image, then ask only the direction choices (style, setting).
- Keep each image the game uses in the repo's `art/` folder with its model and full prompt in `art/README.md`, so later assets can match the style.
- "Seamless tileable" in a prompt is a request, not a guarantee: tile each texture 2x2 with ffmpeg (`split=4`, `hstack`, `vstack`) and check the centre seams with vision before using it. A strip of several 2x2 textures is fine for your own check; send one 2x2 image per texture for review.

## UI concepts for a game or app

- Write one shared style paragraph (material, palette, restraint, "buildable as pixel art / nine-slice", short text in the product's language, no watermark) and prepend it to every screen's prompt; list what each screen really holds from the code's screen docs so the concept matches the product.
- Render a whole set as a batch (below). Sub-tabs pass their main screen as `--ref` with "keep the same layout and style, change only the open tab". When the style changes mid-run, rewrite the style paragraph as well.
- A style word from the requester names the material feel, not a ban on shapes; ask the model to pick the form per component.
- A concept for an app that already exists (a page or plugin in a web UI) is drawn from a real screenshot of that app passed as `--ref`, with "use the reference as the exact style and shell, keep the sidebar" in the prompt, and the page's real tab names and card list written out. Described in words alone the model invents its own style (a generic dashboard look), because it has no picture of the look. Take the screenshot from an existing page (scratch screenshots, a plugin's `assets/`). Placeholder numbers and fake labels in the image are said to be placeholders when it is shown.
- Check every image with vision for garbled text, wrong binding or form, and logic slips (an unmet requirement with an enabled button) before the set is called done.
- The model fills unspecified panels with invented game terms (made-up level tags, two example talents shown as the whole set). Give the project's real terms and counts in the prompt, and say concept text is placeholder.
- UI piece sheets: some endpoints ignore a key background colour (magenta) and return real transparency, so cut by alpha or key. Ask for flat, straight-on pieces in every widget state and ornaments as separate overlays, and verify by rebuilding screens from the cut sprites at several sizes. Nine-slice alone loses the material's light; add a stretched lighting layer (or a whole painted background for fixed-size screens). Game-specific rules: `game-development`.

## Batch renders

- One background runner script that skips files that exist, retries a failed call a few times (gateways return timeouts such as 524 under load), and reports each image as it lands (a message or a file in a shared folder). Queue later additions by appending to the list and rerunning.
- When the style changes mid-run, stop the runner by its PID, move the finished renders aside, and restart. Don't `pkill -f <pattern>` from a shell command: the pattern also matches that shell's own command line and kills the call.

## Article illustrations and explainer comics

Dedicated skills for these (`baoyu-article-illustrator`, `baoyu-comic`) carry the full method when installed. In short: settle audience and teaching point first, fix a small set of motifs, palette and type rules for the series, keep any text in the image short (models garble long copy, and non-Latin scripts worst), and for comics define recurring characters and panel beats before generating.
