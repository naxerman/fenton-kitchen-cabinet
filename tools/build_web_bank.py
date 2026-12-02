#!/usr/bin/env python3
"""Build the demo site's quote banks from the chunked corpus: web/banks/<slug>.json (+ web/daily.json).

  python3 ingest/fetch.py --all && python3 ingest/chunk.py && python3 tools/build_web_bank.py

A bank is a set of verbatim passages (40-150 words) lifted unchanged from the member's listed sources, each tagged with
its source id. Public-domain sources can fill a bank; free-official sources contribute short excerpts only (default 60
per member) and always link back to the original page. The browser app can only quote what is in these files.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIN_W, MAX_W = 40, 150
FIRST = re.compile(r"\b(I|my|me|we|our|us)\b")
APHOR = re.compile(r"\b(never|always|must|only|nothing|everything|rule|principle|best|worst|key|wealth|money|power|fear|courage|"
                   r"man|men|work|time|success|failure|mistake|learn|truth|life|people|business|company|product)\b", re.I)


def clean(t):
    return re.sub(r"\s+", " ", t).strip()


def passages(text):
    for para in re.split(r"\n\s*\n", text):
        para = clean(para)
        words = para.split()
        if len(words) <= MAX_W:
            if len(words) >= MIN_W:
                yield para
            continue
        sents = re.split(r"(?<=[.!?])[\"')\]]*\s+(?=[A-Z\"'(])", para)
        cur = []
        for s in sents:
            cur.append(s)
            if sum(len(x.split()) for x in cur) >= 60:
                p = " ".join(cur)
                if MIN_W <= len(p.split()) <= MAX_W:
                    yield p
                cur = []


def score(p):
    w = p.split()
    n = len(w)
    letters = sum(c.isalpha() for c in p) / max(1, len(p))
    digits = sum(c.isdigit() for c in p) / max(1, len(p))
    s = 0.0
    s += min(3, len(FIRST.findall(p)) * 0.4)
    s += min(3, len(APHOR.findall(p)) * 0.25)
    s += 1.5 if 50 <= n <= 110 else 0
    s -= 4 * max(0, digits - 0.03) * 10
    s -= 5 * max(0, 0.78 - letters)
    s -= 2 if p.isupper() or p.count("  ") else 0
    s -= 1.5 if re.search(r"(Chapter|CHAPTER|Illustration|\[|Page \d)", p) else 0
    s -= 2 if p.count('"') > 6 else 0
    s -= 6 if re.search(r"\b(translat\w+|editor\w*|preface|this edition|footnote|Gutenberg|Illustration)\b", p, re.I) else 0
    s -= 3 if p.count('"') % 2 else 0
    s -= 4 if re.search(r"\b(PDF|HTML|click here|http|www\.|Annual Report|copyright|Copyright|all rights reserved|Chairman's Letter|transcript|Transcript)\b", p) else 0
    return s


def build(slug, cap_pd, cap_free):
    chunks = ROOT / "index" / f"{slug}.chunks.jsonl"
    if not chunks.exists():
        return None
    srcs = json.loads((ROOT / "members" / slug / "sources.json").read_text())["sources"]
    meta = {s["id"]: s for s in srcs}
    per = {}
    rows = [json.loads(line) for line in chunks.read_text().splitlines()]
    span = {}
    for c in rows:
        span[c["source_id"]] = max(span.get(c["source_id"], 0), c["end"])
    for c in rows:
        if c["role"] not in ("own-words", "reported") or c["source_id"] not in meta:
            continue
        # skip front matter (prefaces, translators' and editors' introductions) in long public-domain books
        if meta[c["source_id"]]["access"] == "public-domain" and span[c["source_id"]] > 100_000 and c["start"] < 0.04 * span[c["source_id"]]:
            continue
        texts = [c["text"]] if c.get("ref") else list(passages(c["text"]))
        recs = per.setdefault(c["source_id"], {})
        for psg in texts:
            sc = score(psg) + (1.5 if c.get("ref") and c.get("in_gospels") is not False else 0)
            prev = recs.get(psg)
            if prev is None or sc > prev[0]:
                recs[psg] = (sc, c.get("ref"), c.get("in_gospels"))
    picked = {}
    for sid, d in per.items():
        free = meta[sid]["access"] == "free-official"
        ranked = sorted(d.items(), key=lambda kv: -kv[1][0])
        picked[sid] = [(p, info[1], info[2]) for p, info in ranked if info[0] > 1.0][: (cap_free if free else cap_pd)]
    # round-robin so no single book dominates, within the caps
    out, seen = [], set()
    total_cap = {True: cap_free, False: cap_pd}
    counts = {True: 0, False: 0}
    i = 0
    while any(picked.values()):
        for sid in list(picked):
            if not picked[sid]:
                continue
            p, ref, in_gospels = picked[sid].pop(0)
            free = meta[sid]["access"] == "free-official"
            if p in seen or counts[free] >= total_cap[free]:
                continue
            seen.add(p)
            counts[free] += 1
            item = {"id": hashlib.sha1((sid + p).encode()).hexdigest()[:10], "s": sid, "t": p}
            if ref:
                item["ref"] = ref
            if in_gospels is False:
                item["in_gospels"] = False
            out.append(item)
    used = {o["s"] for o in out}
    sources = {s: {k: meta[s].get(k, "") for k in ("title", "author", "year", "url", "access", "role")} for s in used}
    return {"slug": slug, "sources": sources, "passages": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pd-cap", type=int, default=260)
    ap.add_argument("--free-cap", type=int, default=60)
    ap.add_argument("--member", action="append")
    a = ap.parse_args()
    bank_dir = ROOT / "web" / "banks"
    bank_dir.mkdir(exist_ok=True, parents=True)
    slugs = a.member or sorted(p.name for p in (ROOT / "members").iterdir() if p.is_dir())
    for slug in slugs:
        b = build(slug, a.pd_cap, a.free_cap)
        if b is None:
            print(f"{slug}: no chunks (run ingest/fetch.py and ingest/chunk.py)")
            continue
        (bank_dir / f"{slug}.json").write_text(json.dumps(b, ensure_ascii=False, separators=(",", ":")))
        print(f"{slug}: {len(b['passages'])} passages from {len(b['sources'])} sources")


if __name__ == "__main__":
    main()
