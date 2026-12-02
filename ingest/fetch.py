#!/usr/bin/env python3
"""Rebuild the corpus from public URLs.

  python3 ingest/fetch.py --member steve-jobs
  python3 ingest/fetch.py --all --pd-only        # public-domain sources only
  python3 ingest/fetch.py --all --limit 3        # first 3 sources per member (smoke test)

Reads members/<slug>/sources.json, writes corpus/<slug>/<source id>.txt with a [Source:] header. Standard library
only; PDFs need `pdftotext` (poppler). Sources whose `fetch` kind is "manual" are listed, not fetched.
Be polite: one request per second per run, a plain User-Agent, results cached on disk (re-runs skip finished files).
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = "fenton-kitchen-cabinet/0.1 (open-source reading tool)"
_last = [0.0]


def get(url: str, binary=False, timeout=90):
    wait = 1.0 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    return data if binary else data.decode("utf-8", "replace")


class _Text(HTMLParser):
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre", "section", "article"}

    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "nav", "footer", "header", "noscript"):
            self.skip += 1
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav", "footer", "header", "noscript") and self.skip:
            self.skip -= 1
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_text(raw: str) -> str:
    p = _Text()
    p.feed(raw)
    text = html.unescape("".join(p.out))
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", text).strip()


def pdf_to_text(data: bytes) -> str:
    if not shutil.which("pdftotext"):
        raise RuntimeError("pdftotext not found (install poppler-utils)")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data)
        f.flush()
        return subprocess.run(["pdftotext", f.name, "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace")


def strip_gutenberg(text: str) -> str:
    s = re.search(r"\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n", text)
    if s:
        text = text[s.end():]
    return re.split(r"\*\*\* ?END OF (?:THE|THIS) PROJECT GUTENBERG", text)[0].strip()


def fetch_gutenberg(url):
    out = []
    for n in re.findall(r"/ebooks/(\d+)", url):
        last = None
        for cand in (f"https://www.gutenberg.org/cache/epub/{n}/pg{n}.txt", f"https://www.gutenberg.org/ebooks/{n}.txt.utf-8",
                     f"https://www.gutenberg.org/files/{n}/{n}-0.txt", f"https://gutenberg.pglaf.org/cache/epub/{n}/pg{n}.txt"):
            try:
                out.append(strip_gutenberg(get(cand)))
                break
            except Exception as ex:  # try the next URL form
                last = ex
        else:
            raise RuntimeError(f"gutenberg {n}: {last}")
    return "\n\n".join(out)


def fetch_archive(url):
    ident = url.split("/details/")[1].split("/")[0].split("?")[0]
    return get(f"https://archive.org/download/{ident}/{ident}_djvu.txt")


def fetch_wikisource(url):
    title = url.split("/wiki/", 1)[1]
    return html_to_text(get(f"https://en.wikisource.org/w/index.php?title={title}&action=render"))


def fetch_pdf(url):
    return pdf_to_text(get(url, binary=True))


def fetch_html(url):
    return html_to_text(get(url))


def fetch_berkshire(url, title):
    years = [int(y) for y in re.findall(r"(19\d\d|20\d\d)", title)]
    if len(years) == 2:
        years = list(range(years[0], years[1] + 1))
    parts = []
    for y in years:
        for cand, kind in ((f"https://www.berkshirehathaway.com/letters/{y}.html", "html"), (f"https://www.berkshirehathaway.com/letters/{y}ltr.pdf", "pdf")):
            try:
                parts.append(f"[Berkshire Hathaway chairman's letter {y}]\n" + (html_to_text(get(cand)) if kind == "html" else fetch_pdf(cand)))
                break
            except Exception:
                continue
        else:
            raise RuntimeError(f"no letter found for {y}")
    return "\n\n".join(parts)


HANDLERS = {"gutenberg": fetch_gutenberg, "archive": fetch_archive, "wikisource": fetch_wikisource, "pdf": fetch_pdf, "html": fetch_html}


def run(slugs, out: Path, pd_only: bool, limit: int):
    ok = fail = manual = 0
    for slug in slugs:
        doc = json.loads((ROOT / "members" / slug / "sources.json").read_text())
        (out / slug).mkdir(parents=True, exist_ok=True)
        for s in doc["sources"][: limit or None]:
            if pd_only and s["access"] != "public-domain":
                continue
            target = out / slug / f"{s['id']}.txt"
            if target.exists():
                ok += 1
                continue
            if s["fetch"] == "manual":
                manual += 1
                print(f"MANUAL  {slug}: {s['title']}  <{s['url']}>")
                continue
            try:
                text = fetch_berkshire(s["url"], s["title"]) if s["fetch"] == "berkshire-letter" else HANDLERS[s["fetch"]](s["url"])
                header = f"[Source: {s['author']}, {s['title']} ({s['year']}). {s['url']}]\n[Role: {s['role']}]\n[Access: {s['access']}]\n\n"
                target.write_text(header + text.strip() + "\n")
                ok += 1
                print(f"ok      {slug}: {s['title'][:70]}  ({len(text.split())} words)")
            except Exception as ex:
                fail += 1
                print(f"FAILED  {slug}: {s['title'][:70]}  ({ex})", file=sys.stderr)
    print(f"\ndone: {ok} ok, {fail} failed, {manual} need manual download")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--member", action="append", help="member slug (repeatable)")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--pd-only", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", default=str(ROOT / "corpus"))
    a = ap.parse_args()
    slugs = sorted(p.parent.name for p in (ROOT / "members").glob("*/sources.json")) if a.all else (a.member or [])
    if not slugs:
        ap.error("give --member <slug> or --all")
    run(slugs, Path(a.out), a.pd_only, a.limit)


if __name__ == "__main__":
    main()
