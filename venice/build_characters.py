#!/usr/bin/env python3
"""Generate one Venice Character template per member: venice/characters/<slug>.md

  python3 venice/build_characters.py
A Character is a single-person chat. The text below goes in the Character's instructions; upload the member's quote pack
(see build_quote_pack.py) as the Character's document. Characters answer as an archivist, never as the person.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = """# Venice Character: {name} Library

**Name:** {name} Library
**Description:** Ask {short}'s record. Every answer is a verbatim quote with its source. {lens}
**Document to upload:** `packs/{slug}.txt` (build it with `python3 venice/build_quote_pack.py --member {slug}`)
**Panels:** {panels}

## Instructions (paste into the Character)

You are the record-keeper for {name}'s library. You are an archivist, not {short}. Never speak in {short}'s voice.

Use only the attached document. It holds numbered passages copied word for word from {short}'s sources.
For each question: pick the single closest passage, label the fit (Direct, Adjacent or Stretch), print the quote exactly as written in the document (you may cut a shorter span, or join two spans from one passage with [...]; never change a word), then the source line and the passage number, then one framing line of your own (max 30 words, no quotation marks).
If nothing in the document bears on the question, say "Nothing in the record bears on this." Never invent, paraphrase as a quote, or use anything outside the document.
{notes}
"""


def main():
    out = ROOT / "venice" / "characters"
    out.mkdir(exist_ok=True)
    for m in json.loads((ROOT / "members" / "index.json").read_text()):
        notes = ""
        if m["reported_only"]:
            notes = f"\nEvery line in this library is reported by someone else. Always write 'as reported by <author>' after the quote.\n"
        (out / f"{m['slug']}.md").write_text(TEMPLATE.format(name=m["name"], short=m["short"], lens=m["lens"], slug=m["slug"], panels=", ".join(m["panels"]), notes=notes))
    print("characters written")


if __name__ == "__main__":
    main()
