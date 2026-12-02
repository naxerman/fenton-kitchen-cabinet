"""Quote verification: a quote is only shown if it is a character-for-character slice of its source chunk.

Normalisation is deliberately small: Unicode NFKC, typographic quotes and dashes folded to ASCII, and runs of
whitespace collapsed. Nothing else is forgiven (no case folding, no punctuation stripping, no word changes).
"""
import re
import unicodedata

MIN_SPAN_WORDS = 8
JOIN_RE = re.compile(r"\s*\[(?:\.\.\.|\u2026)\]\s*")

_TABLE = {
    ord("\u2018"): "'", ord("\u2019"): "'", ord("\u201a"): "'", ord("\u201b"): "'",
    ord("\u201c"): '"', ord("\u201d"): '"', ord("\u201e"): '"',
    ord("\u2013"): "-", ord("\u2014"): "-", ord("\u2212"): "-",
    ord("\u00a0"): " ",
}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_TABLE)
    return re.sub(r"\s+", " ", text).strip()


def verify_quote(quote: str, chunk_text: str):
    """Return (ok, reason). Spans joined with [...] are each checked and must be >= MIN_SPAN_WORDS words."""
    if not quote or not quote.strip():
        return False, "empty quote"
    haystack = normalize(chunk_text)
    spans = [s for s in JOIN_RE.split(quote) if s.strip()]
    if not spans:
        return False, "empty quote"
    for span in spans:
        needle = normalize(span)
        if len(spans) > 1 and len(needle.split()) < MIN_SPAN_WORDS:
            return False, f"joined span shorter than {MIN_SPAN_WORDS} words"
        if needle not in haystack:
            return False, "quote is not a verbatim slice of the source chunk"
    return True, "ok"


def slice_by_words(chunk_text: str, start_words: str, end_words: str, max_words: int = 120):
    """Server-side quote extraction. The model names the first and last few words; the server prints the text.

    Returns the exact slice of chunk_text (original characters, original spacing) or None.
    """
    def pattern(words: str) -> re.Pattern:
        toks = [re.escape(t) for t in normalize(words).split()]
        if not toks:
            return None
        return re.compile(r"\s+".join(toks))

    p_start, p_end = pattern(start_words), pattern(end_words)
    if p_start is None or p_end is None:
        return None
    # match on a typographically folded copy that keeps character offsets aligned with the original
    folded = unicodedata.normalize("NFKC", chunk_text).translate(_TABLE)
    if len(folded) != len(chunk_text):
        folded = chunk_text.translate(_TABLE)
    m = p_start.search(folded)
    if not m:
        return None
    e = p_end.search(folded, m.start())
    if not e:
        return None
    text = chunk_text[m.start():e.end()]
    if len(text.split()) > max_words or len(text.split()) < 1:
        return None
    return text
