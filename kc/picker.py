"""Choose which cabinet members are on the table (checkbox-style).

  python3 -m kc.picker                      interactive: number = tick/untick, a = all, n = none, p = panel, s = save
  python3 -m kc.picker --list               show the table
  python3 -m kc.picker --all | --none
  python3 -m kc.picker --only steve-jobs,warren-buffett
  python3 -m kc.picker --enable a,b --disable c
  python3 -m kc.picker --panel "Money & Deals"   switch on exactly that panel
Writes config/cabinet.json, which kc.ask and kc.debate respect.
"""
import argparse

from . import config, library


def show(members, enabled):
    for i, (slug, m) in enumerate(members.items(), 1):
        print(f"{i:2d}. [{'x' if slug in enabled else ' '}] {m['name']:<22} {m['lens']}")
    print(f"\n{len(enabled)} of {len(members)} members on the table.")


def interactive(members, enabled):
    slugs = list(members)
    panels = sorted({p for m in members.values() for p in m["panels"]})
    while True:
        show(members, enabled)
        cmd = input("number(s) toggle | a all | n none | p panel | s save | q quit > ").strip().lower()
        if cmd == "q":
            return enabled, False
        if cmd == "s":
            return enabled, True
        if cmd == "a":
            enabled = set(slugs)
        elif cmd == "n":
            enabled = set()
        elif cmd == "p":
            name = input("panel (" + ", ".join(panels) + ") > ").strip()
            enabled = {s for s, m in members.items() if name in m["panels"]} or enabled
        else:
            for tok in cmd.replace(",", " ").split():
                if tok.isdigit() and 1 <= int(tok) <= len(slugs):
                    enabled ^= {slugs[int(tok) - 1]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--none", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--enable")
    ap.add_argument("--disable")
    ap.add_argument("--panel")
    a = ap.parse_args(argv)
    members = library.members()
    cfg = config.load(all_slugs=members)
    enabled = {s for s in cfg["enabled"] if s in members}
    split = lambda v: {x.strip() for x in v.split(",") if x.strip()}
    changed = False
    if a.all:
        enabled, changed = set(members), True
    if a.none:
        enabled, changed = set(), True
    if a.only:
        enabled, changed = split(a.only), True
    if a.panel:
        enabled, changed = {s for s, m in members.items() if a.panel in m["panels"]}, True
    if a.enable:
        enabled, changed = enabled | split(a.enable), True
    if a.disable:
        enabled, changed = enabled - split(a.disable), True
    unknown = enabled - set(members)
    if unknown:
        raise SystemExit("Unknown member(s): " + ", ".join(sorted(unknown)))
    if a.list:
        show(members, enabled)
        return
    if not changed:
        enabled, changed = interactive(members, enabled)
    if changed:
        cfg["enabled"] = [s for s in members if s in enabled]
        config.save(cfg)
        print(f"Saved config/cabinet.json: {len(enabled)} members enabled.")


if __name__ == "__main__":
    main()
