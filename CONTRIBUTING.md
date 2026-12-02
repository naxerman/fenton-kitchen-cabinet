# Contributing

Thank you. Every contribution arrives in the same shape so it can be checked in seconds.

## Ways to help
1. **Flag a quote**: open an issue with the "Flag a quote" template (the demo site's Flag button fills it in).
2. **Suggest a source**: "Source suggestion" template. A public URL, who said it, and why it is useful.
3. **Request or add a member**: "New member" template, or a pull request using `templates/new-member/`.
4. **Improve a persona**: persona rules are shared across members; changes to the common rules need a note on why.
5. **Add questions to `eval/questions.json`**.

## Adding a member in a pull request
```bash
cp -r templates/new-member members/<slug>
# edit member.json, sources.json, persona.md
python3 tools/validate.py members/<slug>
python3 tools/build_index.py
python3 -m unittest discover tests
```
Rules:
- Only sources allowed by `rules/source-standards.md`.
- Never add a quote by hand. Add a source and let the fetch and verify steps do the work.
- Keep the framing neutral. No endorsements, no invented dialogue.
- Thin libraries are welcome if labelled; say so in the PR.

## Pull request checklist
- [ ] `python3 tools/validate.py` prints 0 problems
- [ ] tests pass
- [ ] every new source has a public URL and an access tier
- [ ] no keys, tokens or private paths

By contributing you agree your contribution is released under the MIT licence.
