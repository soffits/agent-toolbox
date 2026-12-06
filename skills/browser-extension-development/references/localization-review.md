# Reviewing an extension's UI text in every language

For a full terminology and accuracy pass over all locale files, or for making one wording fix land in every language. Every shipped language should be finished, not only the ones the agent can read.

## Procedure

1. **Inventory.** List the locale registries (for example `src/shared/locales/*.ts` and `public/_locales/*/messages.json`) and the language list the UI exposes (`languageLabels`). Run `node scripts/locale-audit.mts` once (`--help` for its settings) to get key counts, placeholder mismatches, leftover `...`, strings identical to English, invalid `messages.json` files and over-long English strings.
2. **Fan out.** One helper agent per language (regional variants of one language can share one, since their term decisions depend on each other). Each brief names its exact files and says: don't touch other files, don't commit, never add/remove/rename keys, keep `{placeholders}`. The brief also lists what to check: one term per concept, references to other controls use that control's real label, wrong meaning / leftover English, side-panel buttons say so, register and punctuation per language. It also passes the term decisions already made (the glossary, and any regional wording rule). Each helper agent writes its glossary and change log to `<scratch>/<lang>.md` as it goes.
3. **Merge check.** When they report back, run the audit script again until it reports no problems. Read the English diff in full and spot-read one translated diff. Then run Prettier, the type check, unit tests, the build, and the browser tests (tests click by `aria-label`, so label changes can break them).
4. **Propagation check.** For every English string whose meaning changed in this pass, print that key across all locales (`node scripts/locale-audit.mts <key> ...`). Helpers that ran in parallel with the English one work from the English they read at the start and still have the old meaning. Fix those by hand.
5. **Glossary into the repo.** Write or update `docs/translation-glossary.md`: what it is for, where strings live, general rules, a term table per language group, and short per-language notes. Link it from `docs/README.md` and reference it in the repo `AGENTS.md` localization rule ("use these terms; add new concepts in the same change"). Before committing, check every table cell against the real strings with the audit script: a glossary that disagrees with the files misleads every later agent.
6. Commit (one commit for the text pass, one for the doc if separate), push, rebuild, send the new zip. In the reply, list the open choices the translators flagged (kept English terms, renamed built-in agent labels, an untranslated confirm word the code compares literally).

## Pitfalls

- A confirm phrase the code compares against what the user types (`RESET`) must stay identical to what the UI tells them to type; translating it is a product decision.
- Built-in mode names ("Browse" / "Ask") are labels, not the generic word for the concept; translate them as names, consistently with any action of the same name elsewhere in the UI.
- "Assistant" may legitimately stay where it means the assistant role in chat messages (debug logging), even after settings text moved to "agent".
