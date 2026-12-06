# Text watermarks: what is known

Use this when someone asks how Claude's (or another vendor's) text watermark works, whether it can be removed, or how sure one can be.

## Mechanism

- Claude's mark is Anthropic's variant of Google DeepMind's SynthID-Text. At sampling time, a secret key plus the previous few tokens decide which of several plausible next tokens gets picked. Over a long passage this leaves a statistical pattern that only someone with the key can test for.
- No hidden Unicode and no metadata. Stripping invisible characters does nothing for this mark; it only helps with other, cruder schemes.
- It is applied in Anthropic's sampler at the model level, on every surface (app, API, Claude Code, cloud partners). Users can't turn it off, and prompting Claude to "write without a watermark" does nothing.
- Files (png, jpg, svg) get signed C2PA metadata instead. That is a separate thing, handled by the image steps in SKILL.md.
- Coverage: models released after 2026-08-02 have it from launch; older ones were retrofitted in waves for the EU AI Act's December deadline (Mythos 5, Opus 4.7 and Sonnet 4.6 from 2026-11-03; Opus 4.6, Opus 4.5, Sonnet 4.5 and Haiku 4.5 from 2026-11-16; The Decoder, 2026-11-04). On several retrofitted models the mark applies only while `temperature`, `top_p` and `top_k` stay at their defaults. Check Anthropic's help-center model table (support.claude.com, "How Claude marks AI-generated content") for the current list instead of trusting memory.
- Detection: Anthropic's detector API is in private preview (regulators, researchers, press, educators). There is no public detector, so no removal can be verified.

## What breaks it (research)

- Synonym substitution alone: SynthID-Text still scores about F1 0.88 (SynGuard, arXiv 2508.20228). Not enough.
- Meaning-preserving paraphrase by another model: in one study the mark was no longer detectable in 98.3% of texts (arXiv 2607.16010). WaterPark measured the detection rate dropping to about 0.50 after moderate paraphrase and 0.23 after translation.
- ETH SRI: SynthID-Text is easier to scrub than other state-of-the-art schemes, even with off-the-shelf paraphrasers.
- Short texts carry too little signal to detect anyway. Light edits dilute the mark but don't remove it, and long texts keep a signal longer.
- Rule of thumb shared by tools and papers: change the sentence skeleton, and keep few of the source's 4-word runs.

## Open-source tools (for reference, not installed)

- `Shreyan1/ai-text-watermark-remover` (`reweave`): rebuilds text from its meaning with a local open-weight model and checks that the facts survived.
- `guillaumemeyer/watermarks-remover`: Layer A strips Unicode, Layer B rewrites, plus C2PA cleanup. Very popular, but its author admits the rewrite step isn't proven to work.
- `ClariSortAi/claude-watermark-removal`: an n-gram recast skill that refuses to run on Claude. It measures 4-gram and 3-gram overlap.
- `balakhonoff/claude-watermark-remover`: an MCP server using OpenRouter free models. It masks links, numbers and quotes before rewriting.

`scripts/naturalize.py` follows the same approach: a non-Claude model, a structural recast, protected spans, and an overlap report. Adopt one of these instead if ours turns out short, for example for verification through a MarkLLM harness.

## Other vendors (checked 2026-10-31; OpenAI added 2026-12-02)

- OpenAI: its text watermark (textGrain, October 2026) is on by default only for ChatGPT and Codex users in the EU; API customers choose, and it ships off. So an OpenAI API model with it off is a clean rewrite model.

- Gemini: app and web text watermarked with SynthID since May 2024. For the API, Google staff contradicted each other on its forum (Aug 5 no, Aug 19 yes, incl. AI Studio and Antigravity); ETH SRI Lab's tests (2026-10-21, sri.inf.ethz.ch/blog/probing-synthid-gemini-apis) found every Gemini model marked, thinking text too, keyed on the previous 4 tokens; Gemini 4 Argon uses a different tokenizer, so a different key, still marked. So never rewrite with Gemini either: it swaps one mark for another.
- Google's public SynthID Detector (open to all since 2026-10-06) checks images, video and audio, not text. No vendor offers public text detection. Open-weights models carry no mark.

## How to report it

Say "reworded by <model>, X% of 4-word runs kept", never "watermark removed" or "undetectable". A hit from the detector means "Claude was involved". Proofreading or translating with Claude also leaves the mark, and no hit doesn't prove a human wrote the text.
