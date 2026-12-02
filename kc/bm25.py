"""Small dependency-free BM25 index."""
import math
import re
from collections import Counter, defaultdict

_TOKEN = re.compile(r"[a-z0-9']+")
STOP = set("a an and are as at be but by for from has have he her him his i if in into is it its me my no not of on or our she so that the their them then there they this to us was we were what when which who will with you your".split())


def tokenize(text: str):
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOP and len(t) > 1]


class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(tokenize(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = (sum(self.len) / len(self.len)) if self.len else 0.0
        df = defaultdict(int)
        for c in self.tf:
            for t in c:
                df[t] += 1
        n = len(docs)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        self.inv = defaultdict(list)
        for i, c in enumerate(self.tf):
            for t in c:
                self.inv[t].append(i)

    def search(self, query: str, k: int = 5):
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
        return sorted(scores.items(), key=lambda x: -x[1])[:k]
