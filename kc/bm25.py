"""Small dependency-free BM25 index, with a conservative rare-term promotion step.

If the top hit is missing distinctive words from the question that do appear later in the
candidate pool, those candidates are moved up. Pure BM25 is used first; promotion never
drops a candidate, it only reorders.
"""
import math
import re
from collections import Counter, defaultdict

_TOKEN = re.compile(r"[a-z0-9']+")
_WORD = re.compile(r"[a-z][a-z'-]{2,}")
STOP = set("a an and are as at be but by for from has have he her him his i if in into is it its me my no not of on or our she so that the their them then there they this to us was we were what when which who will with you your".split())
PROMOTE_STOP = STOP | set("should would could how than about into over also just very really something anything everything".split())


def tokenize(text: str):
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOP and len(t) > 1]


class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.docs_lower = [d.lower() for d in docs]
        self.tf = [Counter(tokenize(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = (sum(self.len) / len(self.len)) if self.len else 0.0
        df = defaultdict(int)
        raw_df = defaultdict(int)
        for c, raw in zip(self.tf, self.docs_lower):
            for t in c:
                df[t] += 1
            for t in set(_WORD.findall(raw)):
                raw_df[t] += 1
        n = len(docs)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        self.raw_df = dict(raw_df)
        self.n = n
        self.inv = defaultdict(list)
        for i, c in enumerate(self.tf):
            for t in c:
                self.inv[t].append(i)

    def search(self, query: str, k: int = 5, pool: int = 25):
        q = tokenize(query)
        scores = defaultdict(float)
        for t in set(q):
            idf = self.idf.get(t)
            if idf is None:
                continue
            for i in self.inv[t]:
                f = self.tf[i][t]
                denom = f + self.k1 * (1 - self.b + self.b * self.len[i] / (self.avg or 1))
                scores[i] += idf * f * (self.k1 + 1) / denom
        ranked = sorted(scores.items(), key=lambda x: -x[1])[: max(k, pool)]
        ranked = self._promote_rare(query, ranked, k=k)
        return ranked[:k]

    def _promote_rare(self, query: str, ranked, k_rare: int = 3, k: int = 5):
        """If the top hit is missing the question's rarest in-library words, prefer a later hit that has them."""
        if len(ranked) < 2 or self.n == 0:
            return ranked
        terms = [t for t in set(_WORD.findall(query.lower())) if t not in PROMOTE_STOP and t in self.raw_df]
        if not terms:
            return ranked

        def idf_raw(t):
            d = self.raw_df.get(t, 0)
            return math.log(1 + (self.n - d + 0.5) / (d + 0.5))

        rare = sorted(terms, key=lambda t: -idf_raw(t))[:k_rare]
        i0, s0 = ranked[0]

        def got(i):
            text = self.docs_lower[i]
            return sum(1 for t in rare if t in text)

        g0 = got(i0)
        if g0 >= len(rare):
            return ranked
        # For a single top hit (no-model mode and member picking), only promote a
        # candidate that already clears a competitive floor, so we never swap a
        # strong hit for a weak one. For a shortlist (k>1), just make sure the
        # rare-term chunk is inside the top k so the record-keeper can see it.
        if k <= 1:
            floor = max(6.0, 0.5 * s0)
            better = [(i, s) for i, s in ranked[1:] if got(i) > g0 and s >= floor]
            if not better:
                return ranked
            best = max(better, key=lambda xs: (got(xs[0]), xs[1]))
            return [best] + [x for x in ranked if x is not best]
        best = max(ranked, key=lambda xs: (got(xs[0]), xs[1]))
        if best in ranked[:k]:
            return ranked
        return [ranked[0], best] + [x for x in ranked[1:] if x is not best]
