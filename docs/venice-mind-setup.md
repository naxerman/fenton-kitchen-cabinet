# Put the Cabinet in Venice (Mind or Characters)

Two ways. Pick one, or do both.

| | Venice Mind | Venice Characters |
|---|---|---|
| What you get | One Mind with a Moderator and the whole table | One Character per member |
| Best for | "Ask the table", panels, debates | Talking to one library at a time |
| Needs | A paid Venice plan to build (free accounts can use a published Mind) | An account that can create Characters |
| Files | 28 quote packs attached as References | One quote pack per Character |

Venice's screens change. These steps follow the docs at learn.venice.ai/minds as last checked; if a label differs, look for the nearest match.

## 0. Build the quote packs (once)
```bash
python3 ingest/fetch.py --all        # download the public sources
python3 ingest/chunk.py
python3 tools/build_web_bank.py      # verbatim passages
python3 venice/build_quote_pack.py --out packs
```
You now have `packs/<member>.txt`, each under 4.5 MB.
If you do not want to fetch anything, a ready set can be attached to a release; use that instead.

## 1. Create the Mind
1. In Venice, open **Minds** and choose **New Mind**.
2. **General:** name it `Fenton Kitchen Cabinet`. Short description: "A table of history's builders. Every quote is word for word, with its source."
3. **Settings:** choose an Agent Model with a long context. Turn Reasoning Mode off for speed, or on for tougher questions. Paste the contents of `venice/mind/instructions.template.md` into **System Prompt** and replace `{{TABLE}}` with `The full cabinet (everyone).` or with the names you want seated (see "Choosing who sits" below).
4. **References:** upload the `packs/*.txt` files for the members you want. Fewer files make answers sharper.
5. **Tools / Sub-Agents:** leave off.
6. **Pricing:** set markup to 0% for a free Mind.
7. Test with three questions (see "Check it works").

## 2. Publish
Publish, fill in the checklist (name, category, description, instructions, avatar, cover image), then **Submit for Review**. Review is automatic and the Mind must suit a general audience. Use **Copy Link** to share it.
Use `web/logo.svg` (export to PNG) as the avatar.

## 3. Choosing who sits
Inside the chat the user can say: `table`, `only: Steve Jobs, Warren Buffett`, `add: Ray Dalio`, `remove: Elon Musk`, `all`, `none`, `panel: Money & Deals`.
To pre-seat a table, edit the `THE TABLE` line of the instructions. The demo site's **Use in Venice** tab writes that line for whichever members you ticked.

## 4. Characters (optional)
For each member: Venice **Characters** → create → paste the instructions from `venice/characters/<slug>.md` → upload `packs/<slug>.txt` as the document (limit 5 MB) → publish with a share link.

## 5. Use Venice as the engine for the demo site or the CLI
Venice's API is OpenAI-compatible. In `web/` choose **Key & model** → Provider **Venice**, paste your Venice API key, click **Load model list**. For the CLI:
```bash
export KC_BASE_URL=https://api.venice.ai/api/v1
export KC_API_KEY=...        # your key
export KC_MODEL=...          # any text model id from Venice's model list
python3 -m kc.ask "How should I think about hiring?"
```

## Check it works
1. "What do you do after a public failure?": expect 2 to 5 members, each quote followed by a source line.
2. `only: Warren Buffett` then "How do you judge a manager?": only one member answers.
3. "What would Napoleon say about Bitcoin?": expect silence or a Stretch fit, never an invented quote.

## Honest limits
A Mind cannot run the exact-match check that the CLI and the demo site run in code. Its protection is the instruction to copy from the packs, plus the passage number and source line, so a reader can check any quote in seconds. If you need the hard guarantee, use the CLI or the demo site.

## To confirm in your Venice account
- Maximum number and total size of Reference files on a Mind.
- Whether a Mind can call an external API or tools (this repo does not need it).
- Whether Minds run in the mobile app on your plan.
- Whether a featured or partner listing path exists.
