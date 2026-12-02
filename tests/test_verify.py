import unittest
from kc.verify import normalize, slice_by_words, verify_quote

CH = "It\u2019s a long road. We never quit \u2014 not once, not ever, and we did not stop for anyone at all. The end came late."


class Verify(unittest.TestCase):
    def test_exact_slice_passes_with_curly_quotes(self):
        self.assertTrue(verify_quote("It's a long road.", CH)[0])

    def test_changed_word_fails(self):
        self.assertFalse(verify_quote("It's a short road.", CH)[0])

    def test_case_change_fails(self):
        self.assertFalse(verify_quote("it's a long road.", CH)[0])

    def test_join_needs_long_spans(self):
        self.assertFalse(verify_quote("long road [...] The end", CH)[0])
        self.assertTrue(verify_quote("It's a long road. We never quit - not once, not ever, and we did [...] not stop for anyone at all. The end came late.", CH)[0])

    def test_slice_by_words_returns_original_characters(self):
        q = slice_by_words(CH, "We never quit", "not ever,")
        self.assertEqual(q, "We never quit \u2014 not once, not ever,")
        self.assertTrue(verify_quote(q, CH)[0])

    def test_slice_missing_words_returns_none(self):
        self.assertIsNone(slice_by_words(CH, "We never quit", "banana"))

    def test_normalize(self):
        self.assertEqual(normalize("a\u00a0  b \u201cc\u201d"), 'a b "c"')


if __name__ == "__main__":
    unittest.main()
