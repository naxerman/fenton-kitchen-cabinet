# Changelog

## 0.1.1
- Red-letter extracts of the spoken lines of Jesus (KJV and World English Bible, eBible USFM), with verse citations and an in_gospels flag. A quote is shown only if it is an exact slice of that extract.
- Deeper libraries: J. P. Morgan's Pujo testimony, Rockefeller letters of gift and *Random Reminiscences*, Wesco chairman's letters, Disney's 1947 House testimony, Tesla's *The Problem of Increasing Human Energy*, Satoshi's emails and forum posts, and *Make Something Wonderful* (local corpus from the official Archive EPUB).
- Retrieval: distinctive words from the question that appear in the library but not in the top hit are promoted, without dropping a competitive hit. Expected-member keyword hits on the 30-question set: 84/126 (66%) before, 90/126 (71%) after.
- Quote of the day: a verified pool of short, self-contained quotes, weighted toward strategy, capital, people and life.

## 0.1.0
- 28 members, each with a neutral persona and a `sources.json` of public sources.
- Verified-quote gate: a quote is shown only if it is an exact slice of its source passage.
- Member picker (CLI and web), preset panels, debate mode.
- Static demo site (PWA) with share cards, quote of the day, debate of the week.
- Venice Mind instructions, per-member Character templates, quote-pack builder.
- Contribution templates, validator, CI workflow.
