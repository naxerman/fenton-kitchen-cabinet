#!/usr/bin/env python3
"""Validate the repo so outside contributions arrive in one consistent shape.

  python3 tools/validate.py            check everything
  python3 tools/validate.py members/steve-jobs
Checks: member.json and sources.json against schema/, persona.md has the required rules, every source has a public
http(s) URL and an access tier, ids are unique, reported-only members carry the 'as reported by' rule, nobody
quotes private paths or keys. Exit code 1 on any problem. Uses the standard library only.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED_PERSONA = ["YOUR ONLY SOURCE", "FIT LABELS", "FRAMING", "KC-ANSWER", "KC-SKIP", "PERSON-SPECIFIC SOURCE NOTES"]
SECRET = re.compile(r"(sk-[A-Za-z0-9]{20,}|api[_-]?key\s*[:=]\s*['\"][A-Za-z0-9]{16,}|/" + "home/|/" + "Users/)")


def check_type(val, spec, path, errs):
    t = spec.get("type")
    py = {"string": str, "object": dict, "array": list, "boolean": bool}.get(t)
    if py and not isinstance(val, py):
        errs.append(f"{path}: expected {t}")
        return
    if "enum" in spec and val not in spec["enum"]:
        errs.append(f"{path}: {val!r} not one of {spec['enum']}")
    if t == "string":
        if "pattern" in spec and not re.search(spec["pattern"], val):
            errs.append(f"{path}: {val!r} does not match {spec['pattern']}")
        if len(val) < spec.get("minLength", 0):
            errs.append(f"{path}: shorter than {spec['minLength']}")
        if len(val) > spec.get("maxLength", 10**9):
            errs.append(f"{path}: longer than {spec['maxLength']}")
    if t == "array":
        if len(val) < spec.get("minItems", 0):
            errs.append(f"{path}: needs at least {spec['minItems']} item(s)")
        for i, item in enumerate(val):
            if "items" in spec:
                check_type(item, spec["items"], f"{path}[{i}]", errs)
    if t == "object":
        for k in spec.get("required", []):
            if k not in val:
                errs.append(f"{path}: missing '{k}'")
        for k, sub in spec.get("properties", {}).items():
            if k in val:
                check_type(val[k], sub, f"{path}.{k}", errs)


def validate_member(d: Path):
    errs = []
    schema_m = json.loads((ROOT / "schema" / "member.schema.json").read_text())
    schema_s = json.loads((ROOT / "schema" / "sources.schema.json").read_text())
    for name in ("member.json", "sources.json", "persona.md"):
        if not (d / name).exists():
            errs.append(f"{d.name}: missing {name}")
    if errs:
        return errs
    m = json.loads((d / "member.json").read_text())
    s = json.loads((d / "sources.json").read_text())
    check_type(m, schema_m, f"{d.name}/member.json", errs)
    check_type(s, schema_s, f"{d.name}/sources.json", errs)
    if m.get("slug") != d.name or s.get("slug") != d.name:
        errs.append(f"{d.name}: slug must equal the folder name")
    ids = [x.get("id") for x in s.get("sources", [])]
    if len(ids) != len(set(ids)):
        errs.append(f"{d.name}: duplicate source ids")
    persona = (d / "persona.md").read_text()
    for needle in REQUIRED_PERSONA:
        if needle not in persona:
            errs.append(f"{d.name}/persona.md: missing required section '{needle}'")
    if m.get("reported_only") and "as reported by" not in persona:
        errs.append(f"{d.name}/persona.md: reported-only member must carry the 'as reported by' rule")
    for f in (d / "member.json", d / "sources.json", d / "persona.md"):
        if SECRET.search(f.read_text()):
            errs.append(f"{f.relative_to(ROOT)}: looks like a key or a private path")
    return errs


def main():
    targets = [ROOT / a for a in sys.argv[1:]] or sorted(p for p in (ROOT / "members").iterdir() if p.is_dir())
    errs = []
    for d in targets:
        errs += validate_member(d)
    cfg = ROOT / "config" / "cabinet.json"
    if cfg.exists():
        slugs = {p.name for p in (ROOT / "members").iterdir() if p.is_dir()}
        for s in json.loads(cfg.read_text())["enabled"]:
            if s not in slugs:
                errs.append(f"config/cabinet.json: unknown member '{s}'")
    for e in errs:
        print("ERROR", e)
    print(f"{len(targets)} member folder(s) checked, {len(errs)} problem(s).")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
