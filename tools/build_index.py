#!/usr/bin/env python3
"""Regenerate derived files after members change:
  members/index.json   all members in one file
  config/panels.json   preset panels (one-tap member selections)
  config/cabinet.json  default enabled list (kept if it already exists)
  web/data.js          data for the demo web app
Run:  python3 tools/build_index.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT))
from kc import library  # noqa: E402
PANEL_TEXT = {
    "Money & Deals": "Capital, deals, competition and cost.",
    "Leadership": "Hiring, leading, motivating, recovering.",
    "Builders": "Products, invention and ambition.",
    "Liberty & Sound Money": "Sound money, individual liberty and limited power.",
    "War Room": "Strategy, speed, morale and conflict.",
    "Conscience & Craft": "Character, duty and human nature.",
}


def main():
    members = []
    for p in sorted((ROOT / "members").glob("*/member.json")):
        members.append(json.loads(p.read_text()))
    (ROOT / "members" / "index.json").write_text(json.dumps(members, indent=1) + "\n")
    panels = [{"name": n, "description": d, "members": [m["slug"] for m in members if n in m["panels"]]} for n, d in PANEL_TEXT.items()]
    panels.append({"name": "Full Cabinet", "description": "Everyone.", "members": [m["slug"] for m in members]})
    (ROOT / "config" / "panels.json").write_text(json.dumps(panels, indent=1) + "\n")
    cfg = ROOT / "config" / "cabinet.json"
    if not cfg.exists():
        cfg.write_text(json.dumps({"version": 1, "enabled": [m["slug"] for m in members], "max_members_per_question": 8, "selection": "auto"}, indent=2) + "\n")
    mind = (ROOT / "venice" / "mind" / "instructions.template.md")
    data = {"members": [dict({k: m[k] for k in ("slug", "name", "short", "lens", "panels", "reported_only", "living")}, notes=library.person_notes(m["slug"])) for m in members],
            "panels": panels, "mindTemplate": mind.read_text() if mind.exists() else ""}
    for opt in ("daily", "debates"):
        f = ROOT / "web" / f"{opt}.json"
        data[opt] = json.loads(f.read_text()) if f.exists() else []
    rows = ["# Members", "", f"{len(members)} members. Source counts are what each member's `sources.json` lists; `reported` means words reported by others.", "",
            "| Member | What their record is useful for | Panels | Sources | Free-official | Reported |", "|---|---|---|---|---|---|"]
    for m in members:
        src = json.loads((ROOT / "members" / m["slug"] / "sources.json").read_text())["sources"]
        rows.append(f"| {m['name']} | {m['lens']} | {', '.join(m['panels'])} | {len(src)} | {sum(s['access'] == 'free-official' for s in src)} | {sum(s['role'] == 'reported' for s in src)} |")
    (ROOT / "docs" / "MEMBERS.md").write_text("\n".join(rows) + "\n")
    (ROOT / "web" / "data.js").write_text("window.KC_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
    print(f"{len(members)} members, {len(panels)} panels")


if __name__ == "__main__":
    main()
