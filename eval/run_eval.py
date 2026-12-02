#!/usr/bin/env python3
"""Retrieval check (no model, no key): does each expected member have something relevant for each question?

  python3 eval/run_eval.py
For every (question, expected member) pair we look at the member's best passage. It counts as a hit when its BM25 score is at
least MIN_SCORE and it shares at least one of the question's keywords. Trap questions (off-topic) should produce few hits.
Run after fetching and chunking. Prints the hit rate, the misses, and thin members.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kc.ask import NO_LLM_MIN_SCORE as MIN_SCORE, Cabinet  # noqa: E402


def best(cab, slug, text):
    chunks, bm = cab._index(slug)
    if not bm:
        return 0.0, ""
    hits = bm.search(text, 1)
    return (hits[0][1], chunks[hits[0][0]]["text"]) if hits else (0.0, "")


def main():
    data = json.loads((ROOT / "eval" / "questions.json").read_text())
    cab = Cabinet(llm=None)
    total = hit = 0
    misses = []
    for q in data["questions"]:
        for slug in q["expect"]:
            total += 1
            score, text = best(cab, slug, q["question"])
            if score >= MIN_SCORE and any(k in text.lower() for k in q["keywords"]):
                hit += 1
            else:
                misses.append((q["id"], slug, round(score, 2)))
    spoke_total = 0
    for t in data["traps"]:
        spoke_total += sum(1 for s in cab.members if best(cab, s, t)[0] >= MIN_SCORE)
    built = sum(1 for s in cab.members if cab._index(s)[1])
    print(f"libraries built: {built}/{len(cab.members)}")
    print(f"expected-member hits: {hit}/{total} ({100*hit//max(1,total)}%)")
    print(f"off-topic questions: on average {spoke_total / len(data['traps']):.1f} of {len(cab.members)} members clear the keyword threshold")
    print("(keyword matching cannot tell off-topic from on-topic; with a model, members skip when nothing fits)")
    for m in misses:
        print("  miss", *m)


if __name__ == "__main__":
    main()
