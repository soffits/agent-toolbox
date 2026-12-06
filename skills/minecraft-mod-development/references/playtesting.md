# The designer playtesting a pre-release

The designer tests the pre-release and reports issues one at a time while playing.

## Procedure

1. Collect, don't fix: when told "record it, fix together later", keep one issues file in the task folder (`<scratch>/<mod>-v<x.y.z>/ISSUES.md`), one numbered line per issue with the likely cause and the fix idea. Fix the batch on the go-ahead, as one patch release.
2. Answer the player question in the same reply. A "where do I go next?" gets the concrete steps (key, recipe, distance, what the sign or item says), then the missing in-game hint goes into the issues file as its own line: if the player had to ask, the game didn't tell them.
3. Read logs nobody mentioned. The latest.log shows chat (`[CHAT]` lines with the mod's system voice), commands the player ran and the mod's own timing lines; a blocked progression step or a changed spawn point there often explains the next question before it comes.
4. When the designer compares with another mod ("ours is plain", "does ours interact with vanilla X?"), check the code for the honest current answer first (grep attribute and effect uses), say it plainly, then turn the gap into a general data-driven fix rather than adding the one example named.
5. A new requirement landing while a release job runs goes to the running job as a correction file plus a message, and its `- [ ] <ID>` line goes into the job's PROGRESS.md at once (a message alone is lost if the session dies before reading it, and the line lets you check it was done). A big outside survey (another mod's whole source) gets its own research helper; its "fits this round" section becomes one more correction item, the rest goes into the roadmap under its version (no ideas folder), with reference screenshots copied into the task folder; extensions of an item append an addendum to the same file and steer again.
6. Read a terse playtest question about a settled thing ("does the X need a Y...") as "why is the Y still there", and check the roadmap and queue before answering; when the designer widens a fix later, widen the existing queue line in place.
7. Answer "is X already like this?" from a quick code skim (data files, one or two grep hits, a doc comment), not a deep read: brief checks are what's wanted, and a system table is best pulled straight from the data JSON plus the lang file in one script.
8. When the designer says to merge and release without more testing, the test gate is theirs to waive: merge main into the branch (keep both sides of queue conflicts; for decisions.md keep main's grouped file and append the branch's new lines under a temporary block for the next agent to sort), bump the version, write the CHANGELOG section with honest known limits (what no one has seen in game), drop `docs/progress/`, squash, tag, and watch the release workflow in the background, then send the release note.
9. For a cause in our UI code, look at the code before answering (a screen copied from a vanilla one keeps vanilla's fixed top offset, so it sits at the top of tall windows; centre book-style screens vertically).

## Crash reports

- mclo.gs links: fetch the raw text from `https://api.mclo.gs/1/raw/<id>` (save each log in the task folder).
- Read the top exception and its thread first, then grep the whole crash report and latest.log for the mod id. If none of our classes are in the stack, say plainly it is most likely another mod, name the mod and version that threw and the message, and show why (thread, timing: what happened just before, e.g. leaving a world while another mod's background renderer still held the old world's data).
- A coincidence in timing with our own work (our background thread finishing the same second) is stated as a coincidence with the reason it can't be the cause (different thread, no render calls), not dismissed silently.
- A client crash that opens a screen (creative inventory, tooltips) with our classes in the stack is often the client reading a data registry registered as not synced (e.g. listing every kind of a server-only registry for creative stacks). Mark the registry synced, then grep other client paths for lookups of server-only registries.
- Record it as an issue with a reproduction plan (same mods with and without ours); if it reproduces without ours, report it upstream rather than working around it. Give a workaround meanwhile (restart before creating a new world).

## Generated places the player must find

- Every generated structure or trace a guide points to needs a locate command (`/<mod> locate <kind>`) from the first version: "nothing within 48 blocks" is otherwise undebuggable. Until it exists, a debug dump command that writes positions is the fallback to offer.
- Place guide structures from the world spawn and say so in the guide: players move their own spawn with `/spawnpoint` and then look in the wrong place.
- Everything placed in the world is a multi-block build (base, body, broken pieces, paving, surroundings) at a scale players notice, never a lone block; a one-block marker is missed in play. Check each kind's data for a zero radius or tiny footprint before release.
- The first destination a guide points to must visibly pay off on arrival (something to take, do or learn). A backstory that leaves the site looted and buried reads as "why did I come here?". Guides prefer sites with something left; buried or looted sites say so on the surface and point onward to where the thing went.
- Green game tests prove the systems work, not that a player knows what to do: before release, walk the release note's steps and check each step's "how do I find / get this" is answered in game.
