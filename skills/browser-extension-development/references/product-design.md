# Designing extension features

Read this before proposing, designing or reviewing a feature, a setting, a new surface or an onboarding flow.

## No per-site or per-vendor code, including in proposals

Avoid designs that need a hostname check, a site's class names, an adapter for one player or vendor, or guessing from model names. Before presenting any plan or merging any diff, ask which part only works because it knows *which* site, service or model this is, and find a general signal instead: page structure, ARIA, computed style, content format, a capability the server reports, or an explicit setting. If none exists, present the trade-off as a choice. Research helpers often recommend adapters because the products they surveyed use them, so filter their plans through this rule.

## Standing rules

- Look at how mature products do it first (real source, docs, user complaints) before deciding. GPL code can be studied for design but not copied into a differently licensed project. Give each product choice that belongs to the maintainer a recommendation, then wait for the answer.
- A new surface is for convenience, not more features. Removing and merging come before adding. Hidden entry points (toolbar right-click menus, strips that only show on some pages) don't count as solutions.
- One control per thing: no switch next to a picker that already has "Off", no in-app toggle for something the browser manages, no two buttons where one only prepares the other. After a check succeeds, the flow continues by itself, with no dead ends.
- The user's explicit request is the consent. No Allow/Confirm step for something the user just asked for; keep local confirmations for untrusted origins (sync, page content acting on its own) and destructive actions.
- A control that can't work on the current page stays visible and disabled, with a tooltip saying why, so the layout doesn't jump.
- The engine the user picked does the work; never silently fall back to another kind of engine.
- Nothing leaves the browser without the user setting it up. A feature that would send content to a third party is done locally instead.
- "Rewrite" (CSS, theme) means a full rewrite that looks and moves at least as well as before, proven with before/after captures: `references/visual-overhaul.md`.
- In-page UI that must stay private from the page needs more than a closed shadow root (`references/in-page-selection-toolbar.md`, "The page is the attacker").
- In-page features that touch every site are off by default, with per-site controls. Anything that starts by itself may only use signals the page explicitly marks.
