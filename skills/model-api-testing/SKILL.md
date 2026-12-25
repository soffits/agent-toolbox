---
name: model-api-testing
description: "Use when testing whether a model API key or custom provider works, before adding it or when its calls fail."
license: AGPL-3.0-or-later
compatibility: "Python 3.11+ for scripts/probe.py (standard library only) and an API key for the provider under test."
---

# Testing a custom model API key

Read `local.md` next to this file first when it exists: this install's notes, tools and accounts for this work.

This proves that a route and key work for each model. Judging how good a model is (benchmarks, a trial task, a verdict) is a separate job.

## Needs

- The client's provider entry: endpoint host, protocol (OpenAI-style or Anthropic-style) and model IDs.
- The key in an environment variable or a one-line file, never in argv or output. A key delivered as a one-line file inside a ZIP: check member count, encryption, symlinks and size, then read it in memory without extracting.
- Python 3.11+ for `scripts/probe.py`.

## How

1. Read the provider entry and where the key came from without printing it; note whether existing entries already have keys.
2. Probe the exact HTTPS host already tied to the provider, one tiny request per model:
   `python3 scripts/probe.py --base https://host/prefix/v1 --protocol openai|anthropic --model <id> [--model ...] --key-env VAR|--key-file FILE [--config <client config>]`
   It prints the protocol and base, then a table of status, tokens and the reply or a sanitised error (the key is masked in both); success is an OK status and returned text. A model on the models list may still be unusable, so test each and report per model. `--config` prints the config's digest before and after, to show testing changed nothing.
3. If the client uses a different SDK and that matters, test through that client with a per-invocation override: the direct probe proves the endpoint, the client test proves the client's configuration.
4. After a success, configure the client the task is for. Keep existing working keys; a different key or protocol gets its own provider entry. Do one test through the client before saying it works.

## Watch out

- "Test it again" means only test: leave provider settings, the active conversation model and services as they are. Vary the request in memory, never the saved provider.
- A provider's display name says nothing about the protocol its client uses.
- Every probe spends the gateway's real quota: one per distinct question, none when the answer is in the client's code or in the request it would send. Capturing the client's own request body with a fake `fetch` shows what a config sends for free.
- A reasoning level (`--reasoning-effort`, once per candidate) counts only when the reply shows reasoning tokens: unknown values are often accepted silently with thinking off. Check the client's model list and the provider's docs first; if the level is unsupported, use the nearest supported one and say which.
- When token counts matter (evals, cost comparisons), compare the table's input tokens across endpoints: some gateways add thousands of tokens of their own instructions per call.
- The probe never follows a redirect with the auth header, so a redirect is reported, not chased. It sends a desktop-browser User-Agent because some gateways behind a bot filter reject urllib's default one with a 403 that says nothing about the key; the key is the only credential it sends.

## When

- When a call through an existing provider fails, or the probe's route is rejected, read `references/failures.md`.
