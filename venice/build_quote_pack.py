#!/usr/bin/env python3
"""Build Venice reference files (quote packs) from the web banks.

  python3 venice/build_quote_pack.py --out packs            one <slug>.txt per member
  python3 venice/build_quote_pack.py --out packs --member steve-jobs
Each pack is plain text, numbered passages, each with a citation line. A pack stays under 4.5 MB (Venice's upload limit
is 5 MB). Upload each file in your Mind under References. Rebuild after changing banks:
  python3 tools/build_web_bank.py
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT = 4_500_000


def build(slug):
    b = json.loads((ROOT / "web" / "banks" / f"{slug}.json").read_text())
    m = json.loads((ROOT / "members" / slug / "member.json").read_text())
    head = f"QUOTE PACK: {m['name']}\nEvery passage below is copied word for word from the source named under it.\n"
    if m["reported_only"]:
        head += f"These are words reported by others. Always present them as 'as reported by <author>'.\n"
    out, size = [head], len(head)
    for i, p in enumerate(b["passages"], 1):
        s = b["sources"][p["s"]]
        by = f" (as reported by {s['author']})" if s["role"] == "reported" else ""
        block = f"\n--- Passage {i} ---\n{p['t']}\nSource: {s['title']}, {s['year']}{by}. {s['url']}\n"
        if size + len(block) > LIMIT:
            break
        out.append(block)
        size += len(block)
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="packs")
    ap.add_argument("--member", action="append")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(exist_ok=True, parents=True)
    slugs = a.member or sorted(p.stem for p in (ROOT / "web" / "banks").glob("*.json"))
    for s in slugs:
        text = build(s)
        (out / f"{s}.txt").write_text(text)
        print(f"{s}: {len(text)//1024} KB")


if __name__ == "__main__":
    main()
