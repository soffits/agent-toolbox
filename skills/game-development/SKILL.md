---
name: game-development
description: "Use when building, testing or showing a game (demo clips, pitches). Godot, simulation kernels, art direction."
license: AGPL-3.0-or-later
compatibility: "Godot 4 (headless) and Blender for assets; a GPU machine for screenshots and renders."
---

# Game development

Read `local.md` next to this file first when it exists: this install's game projects, design notes and decisions, people helping, build machines, and the designer's standing taste calls. "The designer" below is the person whose game it is.

For an engine-backed game (Godot) with a headless simulation kernel behind it, and its art. Project facts and decisions live in the project's repo and notes, the first place to look.

## Needs

- Godot 4 (headless for checks), Blender LTS (headless, models as scripts), and a GPU machine for real screenshots and frame times.
- The target look as a concept or reference image, once one exists.
- The project's `AGENTS.md`, where its rules live.

## How

1. Plan the whole game, not only the engine: kernel stages, frontend, and where the art comes from.
2. Aim every stage at the target look. Compare the concept with the current screenshot point by point and turn each gap into framework work first. A working but blocky slice reads as "too crude" even with every test green.
3. Size stages big, as parallel tracks with clear file ownership: one strong-model job per whole change, one merge, one independent review, and a maintainability review at the end of a big stage.
4. The kernel is the only source of truth; the frontend renders its deltas over a versioned protocol and holds no pack ids. Everything animates and nothing pops; both go in the first frontend brief (`references/art-direction.md`).
5. Libraries first, in the kernel as in the frontend. Copyleft code is ideas only, reimplemented; say it that way, never just "unusable".
6. Design choices inside the project are yours: ask the designer only for payment, logins, actions on their machine, taste calls they kept, and foundation direction. Say what each step changed as it lands, and answer "what did you just write?" before more work.
7. Check before handing over with real runs, not only compiles. Look at GPU shots yourself first. Name test fixtures, slower-than-real checks and shortcuts as such in the report.
8. Show UI only after your own polish pass, judged against the project's shipped UI. Build the UI from the pack's UI manifest with generic fallbacks, so a new pack works on day one.
9. In a design chat, answer each floated feature with a concrete design in the project's own principles, and route unverified technical questions to research helpers without waiting for them to answer the design half.

## Watch out

- The engine is a runtime for packs and knows no content: engine code holds generic parts, packs hold every concept, convention and constant, and the engine checks only data integrity, conservation, determinism and minimal physics. A late "make it general" is a rewrite. When holes keep turning up in one subsystem, stop patching and propose a simplification design.
- Outcomes emerge from modelled causes and are never painted in; no real-world state is scaled or copied as an input. An input is the designer's stated choice or comes from a model.
- Packs are a few general mechanisms plus data, with no special cases: each exception makes the next failure harder to trace. Fix the general mechanism or the data. Repeated one-exception fix rounds mean propose a simplification design, then rewrite the pack side in one strong-model pass gated by behaviour tests. Every pack brief and review asks: does this add a special case?
- Review a landed feature against the rules it crosses (who perceives what, one rule for every kind of being, shared entry points); each gap becomes a project-wide rule plus a guard test.
- Before a foundation redo, restate in plain words what the engine is and isn't responsible for, get the designer's confirmation, then put it in `AGENTS.md`. A design job's step plan and "questions for the designer" are input to judge: bring only the real choices.
- Name each computed quantity by what it is in the model, since the designer may know the physics and catch a loose word. Answer "is X built or emergent?" from the code.
- CPU-rendered (llvmpipe) shots never count as progress, and never load a shared machine's CPU on purpose. Every long check gets a time limit and its result is read.
- Where AI-generated art may appear in a sold game: `references/art-direction.md`, last section.

## When

- Before the first frontend brief, a look pass ("it looks crude"), a lighting round, or a frontend merge review, read `references/art-direction.md`.
- Before choosing free asset packs, checking a licence, or restyling a pack, read `references/asset-sources.md`.
- For image-model prompts (concept art, textures, UI), see `image-generation/references/request-types.md`, "Game art".
