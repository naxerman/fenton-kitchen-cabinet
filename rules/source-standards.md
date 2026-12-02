# Source standards

Allowed sources, in two tiers:
- **public-domain**: texts in the public domain (Project Gutenberg, Internet Archive, Wikisource, government and library archives).
- **free-official**: texts the author or institution publishes free to read on its own site (shareholder letters, official archives, transcripts and interviews posted by the publisher).

Not accepted: texts behind a purchase or login, copies on third-party mirrors, and anything whose origin you cannot name.
Each source needs a stable public URL, the title, author, year, a role (`own-words` or `reported`) and an access tier.
Biographies and analysis are not sources of a member's words. Use them only as pointers to where the primary text is.
The web demo bundles full passages from public-domain sources and short excerpts (at most 60 per member by default) from free-official sources, each linked back to its original page.

Optional fields in `sources.json`:
- `quotable: false` keeps a source listed as a pointer but never uses it for quote cards (for example, scripture that is not the person's own speech).
- `extract: {"between": [start_regex, end_regex]}` keeps only the part of a long text between two heading lines (for example, the four Gospels inside a whole Bible).
- `note`: free text shown to maintainers.
