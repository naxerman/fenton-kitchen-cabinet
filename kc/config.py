"""Which members are switched on. Stored in config/cabinet.json (edit by hand, with `python3 -m kc.picker`, or in web/)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = {"version": 1, "enabled": None, "max_members_per_question": 8, "selection": "auto"}


def load(root: Path = ROOT, all_slugs=None):
    path = root / "config" / "cabinet.json"
    cfg = dict(DEFAULTS)
    if path.exists():
        cfg.update(json.loads(path.read_text()))
    if cfg["enabled"] is None and all_slugs is not None:
        cfg["enabled"] = list(all_slugs)
    return cfg


def save(cfg, root: Path = ROOT):
    path = root / "config" / "cabinet.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2) + "\n")
