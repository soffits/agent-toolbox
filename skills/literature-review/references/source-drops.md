# Large source drops

When someone hands over a big code or content archive (a decompiled mod or app, tens of thousands of files) and asks what is in it.

- Look for analysis docs already inside the archive (`*.md` at the root, often in another language) before briefing anyone, and point the brief at them so the helper does not redo them. Then answer the question actually asked: gameplay concepts and code quality are different reports.
- Zips made on Windows can store `\` in entry names, so a plain extract gives flat files named `a\b\c.java`. Extract with Python and rewrite the names: `for i in z.infolist(): p=i.filename.replace('\\','/')`, then write each entry to `src/<p>`.
- Player-facing sources usually explain concepts faster than code: guide books (for a Minecraft mod, Patchouli's `patchouli_books/*/<lang>/`), lang files, `data/` folders. Enum files give the full lists (realms, races).
- The concept survey is a cheap-model job. Spot-check 4 to 6 of its central claims with greps (enum lists, counts, thresholds) before relaying, and file the result next to the project's notes.
