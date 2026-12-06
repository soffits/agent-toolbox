---
name: literature-review
description: "Use when finding, reading or reviewing papers, or explaining how a software project or paper works from its code and docs."
license: AGPL-3.0-or-later
compatibility: "Web access; arXiv and publisher pages are read over HTTP."
---

# Literature review

Read `local.md` next to this file first when it exists: this install's notes, tools, accounts and where papers are filed.

## Needs

- The arXiv and Semantic Scholar APIs, or a search tool that wraps them.
- `markitdown` or `pypdf` for PDFs; `git` for cloning a project's code.

## How

Finding:
1. Pin down the question, date range, venues, what is in and out, and the output wanted before searching.
2. Start from any DOI, arXiv ID, PMID, author or repo the user gave. Write the queries down so it is clear later what was covered. GitHub code search finds papers tied to code.
3. Keep one record per paper, deduped by DOI, URL and normalised title, with how much you got: metadata only, abstract, full text, or failed.
4. Read arXiv at `https://arxiv.org/abs/<id>` (or the HTML version); web readers often reject PDFs, so convert one with `markitdown <pdf-url>`. Save PDFs in the task folder, and the ones worth keeping where the user files papers.
5. For a local PDF, extract the text layer to a `.txt` once and read that: `uv run --with pypdf python -c "import pypdf; r=pypdf.PdfReader('x.pdf'); open('x.txt','w').write('\n\n'.join(p.extract_text() for p in r.pages))"`.

Explaining how a software project or paper works ("how does X do this", "can it do Y"):
1. Check the user's own records first: they may already run it, and their setup and measurements make the answer concrete.
2. Read primary sources, not only the README: clone the repo to a scratch folder, read the paper and design docs (`docs/`, `DETAILS.md`, `HOW_IT_WORKS.md`), and grep the code for what decides the question (hard-coded shapes, `static_assert`s, flags, which modes exist). Do this pass up front for anything beyond a one-line overview.
3. Say which parts are implemented by default, implemented but opt-in, measured (and on what machine), the authors' estimates, and your own inference. Quote the commit read and name the documents not read.
4. For "can it be extended", first check whether the repo already does it (search docs for the flag or mode); then give the limiting mechanism with the project's own numbers and a clear verdict. Label projections to the user's hardware as guesses.

Reading and writing the review:
1. Notes carry their location (page, section, table, figure). Keep apart what a source found, how its authors read it, and how you compare sources.
2. Group notes by the question they answer, with disagreements, limits and gaps.
3. Draft only from the notes, each citation tied to its passage. Before handing over: no claim without a source, no citation that does not support its sentence, then look for missing counterevidence and a central claim with weak support.
4. A large review lives in files (source list, notes, drafts) so it can pause and resume.

## Watch out

- Report access exactly: with a snippet or a paywalled paper, say so, and leave out abstracts, page numbers and citations you did not see. A made-up detail in a review costs the whole review its trust.
- Claims about methods or results rest on full text; an abstract-only source supports background only, labelled so.
- Cite the version you read (`2402.03300v2`), since papers change between versions.
- A missing value stays blank, and uncertain extraction or OCR is marked: a neighbouring paper's number belongs to that paper.
- A cheap-model survey is fine for breadth, but spot-check 4 to 6 of its central claims with a grep or a read before relaying them.

## When

- Before working through a large source drop (a decompiled app or mod, tens of thousands of files, a zip from another OS), read `references/source-drops.md`.
