import json
import tempfile
import unittest
from pathlib import Path

from kc import config
import kc.ask
from kc.ask import Cabinet

TEXT = ("Cash is king in a panic and a firm that keeps plenty of cash can buy when others must sell, so we always keep far more "
        "cash than the textbooks say we need because the day of need never sends a warning to anyone at all.")


class MockLLM:
    def __init__(self, reply):
        self.reply = reply

    def chat(self, system, user):
        return json.dumps(self.reply)


def make_root(tmp):
    root = Path(tmp)
    (root / "members" / "ann-example").mkdir(parents=True)
    (root / "members" / "bob-example").mkdir(parents=True)
    for slug, name in (("ann-example", "Ann Example"), ("bob-example", "Bob Example")):
        (root / "members" / slug / "member.json").write_text(json.dumps(
            {"slug": slug, "name": name, "short": name.split()[0], "lens": "x" * 12, "panels": ["Leadership"], "living": False, "reported_only": False}))
        (root / "members" / slug / "sources.json").write_text(json.dumps(
            {"member": name, "slug": slug, "sources": [{"id": f"{slug}-01", "title": "Letters", "author": name, "year": "1900", "role": "own-words",
                                                         "access": "public-domain", "url": "https://example.org/x", "fetch": "html"}]}))
        (root / "members" / slug / "persona.md").write_text("PERSON-SPECIFIC SOURCE NOTES\nnone\n\nOUTPUT\n")
    (root / "index").mkdir()
    for slug in ("ann-example", "bob-example"):
        text = TEXT if slug == "ann-example" else "The weather was pleasant in the garden and the roses were blooming along the old stone wall."
        (root / "index" / f"{slug}.chunks.jsonl").write_text(json.dumps(
            {"chunk_id": f"{slug}-01:00001", "member": slug, "source_id": f"{slug}-01", "role": "own-words", "start": 0, "end": len(text), "text": text}) + "\n")
    return root


class Pipeline(unittest.TestCase):
    def setUp(self):
        kc.ask.NO_LLM_MIN_SCORE = 1.0   # tiny test library: scores are small
        self.tmp = tempfile.TemporaryDirectory()
        self.root = make_root(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def good(self):
        return {"chunk_id": "ann-example-01:00001", "start_words": "Cash is king", "end_words": "buy when others must sell,", "fit": "Direct", "framing": "On liquidity."}

    def test_verified_answer(self):
        cab = Cabinet(root=self.root, llm=MockLLM(self.good()))
        r = cab.answer("ann-example", "How much cash should a firm keep in a panic?")
        self.assertEqual(r["status"], "answer")
        self.assertEqual(r["quote"], "Cash is king in a panic and a firm that keeps plenty of cash can buy when others must sell,")
        self.assertTrue(r["verified"])

    def test_invented_span_is_silent(self):
        bad = dict(self.good(), end_words="and they all lived happily")
        cab = Cabinet(root=self.root, llm=MockLLM(bad))
        self.assertEqual(cab.answer("ann-example", "How much cash should a firm keep in a panic?")["status"], "silent")

    def test_unknown_chunk_is_silent(self):
        cab = Cabinet(root=self.root, llm=MockLLM(dict(self.good(), chunk_id="nope")))
        self.assertEqual(cab.answer("ann-example", "How much cash should a firm keep in a panic?")["status"], "silent")

    def test_unrelated_member_is_silent_without_calling_model(self):
        class Boom:
            def chat(self, *a):
                raise AssertionError("model must not be called")
        cab = Cabinet(root=self.root, llm=Boom())
        self.assertEqual(cab.answer("bob-example", "How much cash should a firm keep in a panic?")["status"], "silent")

    def test_no_llm_mode_quotes_verbatim(self):
        cab = Cabinet(root=self.root, llm=None)
        r = cab.answer("ann-example", "How much cash should a firm keep in a panic?")
        self.assertEqual(r["status"], "answer")
        self.assertIn(r["quote"], TEXT)

    def test_disabled_member_is_not_picked(self):
        cfg = config.load(self.root, all_slugs=["ann-example", "bob-example"])
        cfg["enabled"] = ["bob-example"]
        config.save(cfg, self.root)
        cab = Cabinet(root=self.root, llm=None)
        self.assertEqual(cab.pick_members("How much cash should a firm keep in a panic?"), [])
        cfg["enabled"] = ["ann-example"]
        config.save(cfg, self.root)
        self.assertEqual(Cabinet(root=self.root, llm=None).pick_members("How much cash should a firm keep in a panic?"), ["ann-example"])


if __name__ == "__main__":
    unittest.main()
