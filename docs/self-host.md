# Run it yourself

Needs Python 3.9+ and, for the PDFs, `pdftotext` (poppler). No other packages.

```bash
git clone <your fork>
cd fenton-kitchen-cabinet
python3 ingest/fetch.py --all          # downloads the public sources into corpus/ (a few minutes)
python3 ingest/chunk.py                # builds index/
export KC_BASE_URL=https://api.venice.ai/api/v1   # or https://api.openai.com/v1, OpenRouter, or a local Ollama server (its OpenAI-compatible /v1 address)
export KC_API_KEY=...
export KC_MODEL=...
python3 -m kc.picker --panel "Money & Deals"      # who is at the table (or just run python3 -m kc.picker)
python3 -m kc.ask "Should I take on debt to grow?"
python3 -m kc.debate "Is competition a virtue?" --a andrew-carnegie --b milton-friedman
```

Sources marked `manual` in `members/*/sources.json` are index pages or collections (a speech archive, a compiled quotes page). `fetch.py` lists them; add the text by hand as `corpus/<slug>/<id>.txt` starting with the three header lines it shows, or skip them.

`python3 -m kc.ask "..." --all-enabled` asks every enabled member. Without it, the best-fitting members answer, up to `max_members_per_question` in `config/cabinet.json`.

Without any API key, `python3 -m kc.ask "..." --no-llm` prints the closest verbatim passage per member.
