"""Load members, sources and chunks from the repo layout."""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def members(root: Path = ROOT):
    out = {}
    for p in sorted((root / "members").glob("*/member.json")):
        out[p.parent.name] = json.loads(p.read_text())
    return out


def sources(slug: str, root: Path = ROOT):
    data = json.loads((root / "members" / slug / "sources.json").read_text())
    return {s["id"]: s for s in data["sources"]}


def person_notes(slug: str, root: Path = ROOT) -> str:
    text = (root / "members" / slug / "persona.md").read_text()
    m = re.search(r"PERSON-SPECIFIC SOURCE NOTES[^\n]*\n(.*?)\n\nOUTPUT", text, re.S)
    return m.group(1).strip() if m else ""


def load_chunks(slug: str, root: Path = ROOT, index_dir: str = "index"):
    path = root / index_dir / f"{slug}.chunks.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
