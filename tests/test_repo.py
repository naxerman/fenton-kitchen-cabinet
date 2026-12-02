import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Repo(unittest.TestCase):
    def test_validate_passes(self):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "validate.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_every_member_has_a_character_template(self):
        for m in json.loads((ROOT / "members" / "index.json").read_text()):
            self.assertTrue((ROOT / "venice" / "characters" / f"{m['slug']}.md").exists(), m["slug"])

    def test_panels_reference_real_members(self):
        slugs = {m["slug"] for m in json.loads((ROOT / "members" / "index.json").read_text())}
        for p in json.loads((ROOT / "config" / "panels.json").read_text()):
            self.assertTrue(set(p["members"]) <= slugs, p["name"])

    def test_every_source_is_public_with_a_tier(self):
        for f in (ROOT / "members").glob("*/sources.json"):
            for s in json.loads(f.read_text())["sources"]:
                self.assertTrue(s["url"].startswith("http"))
                self.assertIn(s["access"], ("public-domain", "free-official"))

    def test_eval_expectations_are_real_members(self):
        slugs = {m["slug"] for m in json.loads((ROOT / "members" / "index.json").read_text())}
        for q in json.loads((ROOT / "eval" / "questions.json").read_text())["questions"]:
            self.assertTrue(set(q["expect"]) <= slugs, q["id"])

    def test_validator_rejects_a_bad_member(self):
        import tempfile, shutil
        sys.path.insert(0, str(ROOT / "tools"))
        import validate
        d = Path(tempfile.mkdtemp()) / "bad-member"
        shutil.copytree(ROOT / "members" / "steve-jobs", d)
        s = json.loads((d / "sources.json").read_text())
        s["sources"][0]["access"] = "bought-it"
        (d / "sources.json").write_text(json.dumps(s))
        errs = validate.validate_member(d)
        self.assertTrue(any("access" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
