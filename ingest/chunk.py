#!/usr/bin/env python3
"""Turn corpus/<slug>/*.txt into index/<slug>.chunks.jsonl (stable chunk ids with character offsets).

  python3 ingest/chunk.py            # all members
  python3 ingest/chunk.py --member steve-jobs
Chunks are about 1,200 characters, split on paragraph or sentence boundaries. Text marked [Editor's note ...] or
[Context ...] is tagged role "context" and is never offered as the member's words.
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = 1200
CONTEXT = re.compile(r"\[(Editor's note|Editors' note|Context)\b", re.I)
HEADER = re.compile(r"\A\[Source: (.*?)\]\n\[Role: (.*?)\]\n\[Access: (.*?)\]\n\n", re.S)
INLINE_SOURCE = re.compile(r"^\[Source: .*\]\s*$", re.M)


BOILER = re.compile(r"(Trending|Subscribe|Sign up|Sign in|Newsletter|Cookie|Advertisement|Read More|Read more|Related (Stories|Articles|Posts)|"
                    r"Share this|Privacy Policy|Terms of (Use|Service)|All [Rr]ights [Rr]eserved|\u00a9|Follow us|Click here|Skip to (main )?content|"
                    r"Most Popular|Recommended|Leave a comment|Posted (by|on)|Tweet\b|Pinterest|Facebook|Instagram|Back to top|"
                    r"Manage Consent|technical storage or access|View preferences|Save preferences|We use cookies|Accept  Deny)")

VERSE_LINE = re.compile(r"^\[([^\]|]+)(?:\s*\|\s*in_gospels:(true|false))?\]\s+(.*)$", re.M)


def split_units(body: str):
    """Yield (start, end) spans of paragraphs; very long paragraphs are split on sentence ends."""
    for m in re.finditer(r"\S[\s\S]*?(?=\n\s*\n|\Z)", body):
        s, e = m.start(), m.end()
        span = body[s:e]
        if BOILER.search(span) and (e - s < 2000 or span.lower().count("consent") + span.lower().count("cookie") >= 2):
            continue
        if e - s <= TARGET:
            yield s, e
            continue
        pos = s
        for sm in re.finditer(r"(?<=[.!?\"'])\s+", body[s:e]):
            cut = s + sm.end()
            if cut - pos >= TARGET * 0.7:
                yield pos, cut
                pos = cut
        if pos < e:
            yield pos, e


def chunk_text(body: str):
    cur_s = cur_e = None
    for s, e in split_units(body):
        if cur_s is None:
            cur_s, cur_e = s, e
        elif e - cur_s <= TARGET:
            cur_e = e
        else:
            yield cur_s, cur_e
            cur_s, cur_e = s, e
    if cur_s is not None:
        yield cur_s, cur_e


def verse_units(body: str):
    """Yield (start, end, ref, in_gospels) for lines like '[Matthew 5:3-12 | in_gospels:true] Blessed...'."""
    for m in VERSE_LINE.finditer(body):
        yield m.start(3), m.end(3), m.group(1).strip(), (m.group(2) != "false")


def extract(body: str, rule: dict) -> str:
    """Keep only the part of a long text between two heading lines (the last match of each), e.g. the Gospels in a whole Bible."""
    start_pat, end_pat = rule["between"]
    starts = list(re.finditer(start_pat, body, re.M))
    ends = [m for m in re.finditer(end_pat, body, re.M) if starts and m.start() > starts[-1].start()]
    if not starts or not ends:
        return body
    return body[starts[-1].start(): ends[-1].start()]


def build(slug: str, root: Path = ROOT, corpus="corpus", index="index"):
    meta = {s["id"]: s for s in json.loads((root / "members" / slug / "sources.json").read_text())["sources"]}
    out = root / index
    out.mkdir(exist_ok=True)
    n = 0
    with (out / f"{slug}.chunks.jsonl").open("w") as f:
        for path in sorted((root / corpus / slug).glob("*.txt")):
            info = meta.get(path.stem, {})
            if info.get("quotable") is False:
                continue
            raw = path.read_text()
            m = HEADER.match(raw)
            role = m.group(2) if m else "own-words"
            body = INLINE_SOURCE.sub("", raw[m.end():] if m else raw)
            if info.get("extract"):
                body = extract(body, info["extract"])
            if info.get("format") == "verses":
                units = list(verse_units(body))
            else:
                units = [(s, e, None, None) for s, e in chunk_text(body)]
            for i, (s, e, ref, in_gospels) in enumerate(units, 1):
                text = body[s:e].strip()
                min_len = 40 if ref else 80
                if len(text) < min_len:
                    continue
                rec = {"chunk_id": f"{path.stem}:{i:05d}", "member": slug, "source_id": path.stem,
                       "role": "context" if CONTEXT.search(text) else role, "start": s, "end": e, "text": text}
                if ref:
                    rec["ref"] = ref
                    rec["in_gospels"] = bool(in_gospels)
                f.write(json.dumps(rec) + "\n")
                n += 1
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--member", action="append")
    a = ap.parse_args()
    slugs = a.member or sorted(p.name for p in (ROOT / "corpus").iterdir() if p.is_dir())
    for s in slugs:
        print(f"{s}: {build(s)} chunks")


if __name__ == "__main__":
    main()
