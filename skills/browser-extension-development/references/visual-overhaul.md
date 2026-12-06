# Visual overhauls: CSS rewrites, themes, decorations

Use when restyling an extension's UI, rewriting its stylesheets, adding themes or palettes, adding decorations, or answering "is the code clean?".

## Ground rules

- "Rewrite it" means a full rewrite. Offer a staged refactor only if the maintainer hasn't decided yet; once they say rewrite, don't argue for staging.
- The result must look at least as good as before, with at least as much motion. Nothing may get flatter or more static.
- Theme palettes taken from a brand or a set of reference colours: carry the colors onto large surfaces (header, page wash, composer, user bubble, selected rows, buttons) as soft tints, so the result looks designed and calm. Thin decorative stripes look cheap.
- **Harmony matters more than saturation.** Soft, light-tinted themes work; what jars is text colors that don't match their theme. So:
  - Accent text, icons, and pill labels must come from the same hue family as the surfaces they sit on. One `primary` hue across every surface puts pink labels on blue themes and a navy pill on a maroon page.
  - Before making any palette bolder, show the maintainer the screenshots and let them judge. Don't send a "make it stronger" round on the strength of a vision model's verdict.
- **Decorations follow the theme.** A seasonal badge or confetti takes its surface, border and pill from the theme accent tokens; its own color only tints the icon and particles, mixed toward the accent: `color-mix(in oklab, var(--decor) 45%, var(--accent-text))`. A raw decoration color on a theme of another hue is the same "color doesn't match its theme" defect as mismatched accent text. Check it by capturing the decoration in several themes, light and dark, with the date pinned. Date-driven features use the local date only (no network), are data-driven, have a switch, and show nothing festive on days of mourning.
- Visual polish stays inside the UI library's own theme layer (theme config, CSS variables, component defaults, chart props), not forks, wrappers or overrides of library internals, so major library upgrades stay easy. On a base theme (a blog or docs theme) keep customisations in one marked override file, and still push the look clearly past the stock theme (type pairing, accent, hero, cards, code blocks); a stock theme looks plain. Have the job screenshot the stock theme too and compare.
- Three or more user-visible features make a minor version (0.1.x becomes 0.2.0), not a patch.

## Procedure

1. **Before any edit**, have the job capture a baseline from main:
   - side panel: empty, chat with tool steps, composer focused, a menu open, history;
   - options: General, an expanded card, providers;
   - in-page UI (toolbar) over a white page and over a dark page;
   - each in light and dark, at a fixed panel width.
   Write an inventory of every keyframe and transition into the progress file, to tick off afterwards.
2. Pin everything that makes the diffs noisy: the scroll position, and a fake `Date` (otherwise a date-driven decoration appears only in the "after" shots).
3. **Theme layer.**
   - One table of seeds per theme, with every token derived in code (OKLCH).
   - One `applyTheme` helper, used by every surface: side panel, options, and in-page UI.
   - One default constant.
   - Unknown stored values fall back to the default without a migration; test this.
   - A unit test computes text contrast (≥ 4.5:1) for every text/surface pair the themes create.
   - **One accent seed per theme** for text, icons, links, the focus ring, and pill fills, taken from a hue the theme's own page wash shows. Separate `primary` and `surface` seeds from different hues are what put pink labels on blue pills. Make the pill fill one token, derived in TS, and add it to the contrast pairs. Add a test that the accent hue is within about 30° of a wash hue, in every theme and in both light and dark.
   - **Dark popovers** sit at a fixed lightness a clear step above the page, leaning toward the theme hue. Test the lightness gap.
4. **Elevation.** Use one shared scale: a contact shadow plus an ambient shadow, and in dark mode a faint light inner ring. Apply it to every floating surface: menus, popovers, tooltips, dialogs, and the in-page toolbar.
5. Capture "after" for every state. Also capture every theme in light and dark, plus one overview sheet with one row per theme (light chat, dark chat, light empty, dark empty). Build before/after side-by-side sheets.
6. Review each sheet with the vision model, asking about regressions specifically. Fix bugs (clipping, contrast, seams, plurals) in one round. Taste calls, such as "bolder" or "more recognizable", go to the maintainer first.
7. **Showing the result**: small side-by-side images, previous vs current, 2 themes each, light and dark; not one tall 12-row sheet, which is unreadable on a phone.
8. **If the current look is approved while a fix round is running:**
   - stop the wrapper loop first, then the run;
   - save the uncommitted diff as a `.patch` in the job folder, and restore the tree to the last commit;
   - rename the old progress file so a resume can't pick it up;
   - brief a new round with the approver's exact wording.

## Review checklist

- **Text color doesn't match its theme.** Examples: a pink label on a blue, grey or yellow theme; a periwinkle button label on a navy pill over a warm maroon page; purple text on a pale yellow pill. Check every accent-colored text and icon against the surface underneath. A vision model saying the palette is "too faint" is not a finding until a person agrees.
- **Every hue the palette needs is present.** A multi-hue palette usually loses its yellow; in dark mode, light yellows on large areas turn olive.
- **Tinted page, neutral surfaces.** When the page background gets the theme tint but popovers and menus stay neutral grey, dark menus lose their elevation and look off-hue. Derive popover surfaces from the theme, one clear step lighter than the page.
- **Seams.** A tinted message area between a white header and a white composer reads as three slabs. Pills that straddle the boundary lose their edge. Tint the whole panel or none of it. A docked composer with its own top border and its own background fade cuts the panel's gradient at a line; one background running top to bottom looks better, so dock areas stay transparent over the panel wash.
- **Hover flicker on gradient buttons.** A shared button's `:hover` that swaps `background` to a flat colour makes a gradient button flash, because a gradient can't transition into a colour. Give the gradient button its own background in every state (including `:hover`/`:active`) and change only `filter`/transform on hover.
- **Selectable chrome.** People notice when legends, axis labels, buttons, chips or nav text get highlighted by a click or drag. Set one global rule (`user-select: none` on interface chrome, content such as names, scores, hashes, code and prose stays selectable) rather than per-element fixes, and check by drag-selecting across the page; a control run with the rule disabled proves the check catches it.
- **Legend colour drift.** A legend built separately from the series shows colours that don't match. Derive it from the same colour map the chart draws, and test that each swatch equals its series colour.
- **Theme toggle traps users out of auto.** A two-state light/dark button over a `defaultColorScheme="auto"` setup pins the choice forever after one click. Use a three-state cycle (device ◐, light, dark) starting on device, with the current state in the tooltip.
- **Contrast on a tint.** Thin borders, table header bands and icon chips fade on tinted backgrounds.
- **Swatch rows.** Rows of differently shaped swatches (circles vs icons) need the same spacing and the same selected ring, plus accessible names.

## "Is the code clean?" audit

Answer with measurements, not impressions (`npx` fetches each tool's newest release: pin `tool@version` when a result must be repeatable):

- **Size and escape hatches:** file sizes over the repo limit; counts of `any`, `as unknown as`, `@ts-ignore`, `eslint-disable`, `TODO`.
- **Duplication:** `npx jscpd src entrypoints --min-lines 12`. The report lists clone pairs and the percentage.
- **Unused exports:** `npx knip`. Without a config, WXT entrypoints are reported as unused files, so ignore that list or add a knip config with the `entrypoints/` globs. The "unused exports/types" list is still useful.
- **Test names:** test files named after review rounds (`sync-review7-*.test.ts`) record the history, not the behavior. Regroup them by behavior.
- **Lint:** whether ESLint runs at all; react-hooks rules catch bugs the type check doesn't.

Report what is already good, then the findings ranked by value. If a big branch is touching the same files, queue the clean-up PR after it merges, and write the queued list into the project note so a later session can pick it up.
