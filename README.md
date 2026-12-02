<p align="center"><img src="assets/logo.svg" width="96" alt="Fenton Kitchen Cabinet logo"></p>

# Fenton Kitchen Cabinet

**Pull up a chair at a table of history's builders.** Ask a real question. Each member answers only with their own words, cut word for word from a public source, with the citation beside it. If a quote does not match its source exactly, that member stays silent.

- **28 members**: founders, investors, inventors, generals, writers and thinkers (see [docs/MEMBERS.md](docs/MEMBERS.md)).
- **You choose who sits.** Tick members, select all or none, or tap a preset panel: *Money & Deals*, *Leadership*, *Builders*, *Liberty & Sound Money*, *War Room*, *Conscience & Craft*.
- **Verified or silent.** The model never types a quote. It names a passage and the first and last few words; the program cuts the text out and checks it against the source.
- **Free to run.** One static web page (bring your own key, or use no key), a Python CLI with no dependencies, and ready-made files for Venice Minds and Characters.

## Try it in one minute

**Web demo** (no backend): open `web/index.html` through any static server, or deploy `web/` to GitHub Pages or Cloudflare Pages ([docs/deploy-demo.md](docs/deploy-demo.md)).
With no key you get each member's closest verbatim passage. With a key (Venice, OpenAI, OpenRouter, any OpenAI-compatible endpoint) an AI record-keeper chooses the best passage for your question.

**Command line**
```bash
python3 ingest/fetch.py --all && python3 ingest/chunk.py      # download public sources, build the index
python3 -m kc.picker --panel "Leadership"                    # who sits (or run python3 -m kc.picker for checkboxes)
python3 -m kc.ask "Should I hire for talent or for fit?" --no-llm      # no key needed
KC_API_KEY=... KC_MODEL=... python3 -m kc.ask "Should I hire for talent or for fit?"
python3 -m kc.debate "Is competition a virtue?" --a andrew-carnegie --b milton-friedman
```
More: [docs/self-host.md](docs/self-host.md).

## Choosing who sits

| Where | How |
|---|---|
| Web | Checkboxes, **Select all**, **None**, panel chips, filter box. **Copy table link** shares an exact table (`#m=steve-jobs,warren-buffett`). Your choice is remembered on the device. |
| CLI | `python3 -m kc.picker` (interactive), `--all`, `--none`, `--only a,b`, `--enable`, `--disable`, `--panel NAME`, `--list`. Saved in `config/cabinet.json`. |
| Venice Mind | Say `table`, `only: Name, Name`, `add: Name`, `remove: Name`, `all`, `none`, or `panel: Money & Deals`. |

## Features

- **Share cards.** Any answer becomes a quote image with its citation and a "matches source text" mark (1200x675 for X, or square). Download, share, or post.
- **Quote of the day** and **Debate of the week** (Opening, Rebuttal, Closing, no winner declared).
- **Debate mode** on the CLI and in the Venice Mind.
- **Install it** as an app on a phone or desktop (PWA, works offline for pages already visited).
- **Venice**: a Mind with a Moderator for the whole table, or one Character per member. [docs/venice-mind-setup.md](docs/venice-mind-setup.md).

## How accuracy works

1. Every member has a `sources.json` listing public sources only, with a URL and an access tier (`public-domain` or `free-official`).
2. `ingest/fetch.py` downloads the texts; `ingest/chunk.py` splits them into passages with stable ids.
3. For a question, BM25 finds the closest passages in each member's library. Below a minimum score the member is silent without any model call.
4. The record-keeper (a model prompt) picks one passage and the first and last words of the span. It does not write the quote.
5. The program slices the span out of the passage and checks it is a character-for-character match (curly quotes, dashes and spacing are the only things folded). No match: silent.
6. The card shows the fit (Direct, Adjacent or Stretch), a one-line framing by the record-keeper, the quote, the source link and a verified mark.

The full rules are in [rules/answer-rules.md](rules/answer-rules.md); source standards in [rules/source-standards.md](rules/source-standards.md).

## What is in the box

```
members/<slug>/      persona.md, member.json, sources.json for each member
kc/                  Python package: ask, debate, picker, verify, BM25
ingest/              fetch.py (download sources), chunk.py (passages)
web/                 static demo site (PWA) + quote banks (web/banks)
venice/              Mind instructions, Character templates, quote-pack builder
config/              cabinet.json (who is enabled), panels.json
eval/                30 sample questions + retrieval check
tools/               validate.py, build_index.py, build_web_bank.py, build_daily.py
landing/             one-page section for your own site
docs/                guides, member roster, 60-second demo script
```

## Known gaps

- **Thin libraries.** Cornelius Vanderbilt and Alexander the Great exist only as words reported by others (labelled "as reported by"). J. P. Morgan, John D. Rockefeller, Sun Tzu, Marcus Aurelius, Julius Caesar, Napoleon Bonaparte, Walt Disney, Charlie Munger, Elon Musk, Steve Jobs and Friedrich Hayek have few free sources. Contributions that add sources are welcome.
- **Manual sources.** 43 listed sources are still index pages, collections, or downloads that need a hand step. `fetch.py` reports them as `manual`; add the text by hand or skip them.
- **Partial sources.** Jesus's spoken lines are now a red-letter extract (KJV and World English Bible, with verse citations). Other sources marked `partial` (for example Hansard, own contributions only) are not yet extracted automatically.
- **Venice Minds cannot run the exact-match check in code.** Their protection is the copy-only instruction plus the passage number and source line. Use the CLI or the web demo for the hard guarantee.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Flag a quote, suggest a source, or propose a member with the issue templates. `python3 tools/validate.py` checks a contribution in one command.

## Licence

MIT. See [LICENSE](LICENSE). Quotes are excerpts of the cited sources and remain with their sources; each card links back to the original.
