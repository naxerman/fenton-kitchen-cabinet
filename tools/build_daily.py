#!/usr/bin/env python3
"""Pick the quote-of-the-day pool from the banks: web/daily.json. Short, self-contained, spread across members.
  python3 tools/build_daily.py [--n 120]
The site shows pool[day-of-year mod len]. Re-run after rebuilding banks, then python3 tools/build_index.py."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_web_bank import score  # noqa: E402


DULL = re.compile(r"^(And|But|Or|So|Then|If then|This|That|These|Those|It|He|She|They|However|Yet|For|Nor|Thus|Therefore|Now|Well|Yes|No|Because|I just|Like)\b")


def best_sentences(p):
    sents = re.split(r"(?<=[.!?])[\"')\]]*\s+(?=[A-Z\"'(])", p)
    for n in (1, 2, 3):
        for i in range(len(sents) - n + 1):
            q = " ".join(sents[i:i + n])
            if 12 <= len(q.split()) <= 45 and q[0].isupper() and q[-1] in ".!?\"'" and not DULL.match(q) and q.count('"') % 2 == 0 and not re.search(r"[\u201c\u201d]", q) and not re.match(r"^[A-Z][a-z]+: ", q) and not re.search(r"\\|\b(Gutenberg|translator)\b", q) and not re.search(r"\d|\?|\b[A-Z]{2,}\b", q):
                yield q


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=120)
    a = ap.parse_args()
    per = {}
    for f in sorted((ROOT / "web" / "banks").glob("*.json")):
        b = json.loads(f.read_text())
        cand = []
        for p in b["passages"]:
            if b["sources"][p["s"]]["role"] != "own-words":
                continue
            if b["slug"] == "william-shakespeare" or re.match(r"^[A-Z][A-Z .']{2,}\.", p["t"]):
                continue
            for q in best_sentences(p["t"]):
                cand.append((score(q) + len(re.findall(r"\b(never|always|must|nothing|only|best|worst|rule|fear|truth|work|money|people|life|failure|success)\b", q, re.I)), q, p))
        cand.sort(key=lambda x: -x[0])
        per[b["slug"]] = [(q, p, b["sources"][p["s"]]) for _, q, p in cand[:12]]
    out, i = [], 0
    while len(out) < a.n and any(per.values()):
        for slug in sorted(per):
            if per[slug] and len(out) < a.n:
                q, p, s = per[slug].pop(0)
                out.append({"member": slug, "quote": q, "passage_id": p["id"], "source": s["title"], "year": s["year"], "url": s["url"]})
    (ROOT / "web" / "daily.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))
    print(len(out), "quotes in the pool")


if __name__ == "__main__":
    main()
