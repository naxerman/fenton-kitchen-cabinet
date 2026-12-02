# Add a member

1. Copy this folder to `members/<slug>/` (slug: lowercase, hyphens, e.g. `adam-smith`).
2. Fill in `member.json` (who they are, one-line lens, which panels they belong in).
3. List sources in `sources.json`: only public-domain texts or texts the rights holder posts free to read.
   Every source needs a public URL, a role (`own-words` or `reported`) and an access tier (`public-domain` or `free-official`).
4. Copy the persona text from any existing member and change the name and the person-specific notes. Keep every rule.
5. Run `python3 tools/validate.py members/<slug>` until it prints 0 problems.
6. Run `python3 tools/build_index.py`, then open a pull request using the "New member" template.

Aim for at least 3 sources and about 50,000 words of the person's own words. Thinner libraries are accepted only if labelled Thin.
Never include a quote that is not in a listed source. Never paste text from a book that is not freely available.
