# Probing a running program

For what static reading can't give: run order, timing, values inside unnamed library code, whether a path executes at all. Read what you can first, so each run has a named question and probes placed to answer it.

## Before the run

- Work on a copy: of the app bundle, and of the user's data or save, with sync off. Put the objects the scene needs into the copied save by editing it, and keep the unedited copy. The originals are never opened.
- Make the debug build final before anyone is asked to click a permission dialog. On macOS an ad-hoc re-signed binary gets a new identity, so every rebuild prompts again. Launch the binary itself (a launchd agent works), not through a shell, so the dialog names it.
- A breakpoint that resumes by running the displaced instruction elsewhere breaks on PC-relative branches (`cbz`, `cbnz`, `b.cond`): put the probe on a neighbouring instruction.
- A page-protection write watch loses writes on a busy page (atomics, shared data). Poll the address instead, armed only above a threshold, and snapshot every thread at the change.

## With a person at the machine

- Drive the input yourself where coarse input is enough (place, shoot, wait). Precise assembly through screenshots is too slow: ask for those few minutes, with numbered steps.
- Before asking them to build a scene, settle from the reporter's footage and words what the setup really is (where each part sits, what "covered" or "closed" means there). A scene built on your guess wastes their run. Check each step you hand them against the live state too (the save by the name the menu shows, what is already there, how long a resource lasts).
- A helper reading probes while they play takes no single step longer than about 30 s: messages reach it only between steps, and the person sits waiting. When one part waits on someone outside, the parts that don't go on.
- Check the window is really on screen before saying so (a running process may have none).
- Ask before quitting the program while they are at it, and keep the debug build, its caches and the edited save in one named folder until the question is closed: deleting them after each run makes the person wait through a rebuild and another dialog.

## After

Keep a rerun kit (the patch against a named commit, build and launch files, the edited save, the parse scripts, a README with relaunch and cleanup commands) outside throwaway folders, remove everything from their machine, and date any build deliberately left there.
