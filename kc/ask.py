"""Ask the cabinet.

  python3 -m kc.ask "Should I hire a COO or promote from within?" --members steve-jobs,warren-buffett,marcus-aurelius
  python3 -m kc.ask "..." --panel "Money & Deals" --json
  python3 -m kc.ask "..."                        # the best fits among the members enabled in config/cabinet.json
  python3 -m kc.ask "..." --all-enabled          # every enabled member answers (or stays silent)
Requires the corpus (python3 ingest/fetch.py ...; python3 ingest/chunk.py) and KC_MODEL / KC_API_KEY.
"""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from . import config, library, prompts
from .bm25 import BM25
from .llm import ChatClient
from .verify import slice_by_words, verify_quote

FITS = {"Direct": 0, "Adjacent": 1, "Stretch": 2}
MIN_SCORE = 1.0   # below this the member stays silent without calling the model
NO_LLM_MIN_SCORE = 6.0   # without a model nothing else can say "off topic", so ask for a stronger keyword match


class Cabinet:
    def __init__(self, root=library.ROOT, index_dir="index", llm=None):
        self.root, self.index_dir, self.llm = root, index_dir, llm
        self.members = library.members(root)
        self.config = config.load(root, all_slugs=self.members)
        self.enabled = [s for s in self.config["enabled"] if s in self.members]
        self._idx = {}

    def _index(self, slug):
        if slug not in self._idx:
            chunks = library.load_chunks(slug, self.root, self.index_dir)
            self._idx[slug] = (chunks, BM25([c["text"] for c in chunks]) if chunks else None)
        return self._idx[slug]

    def best_score(self, slug, question):
        chunks, bm = self._index(slug)
        if not bm:
            return 0.0
        hits = bm.search(question, 1)
        return hits[0][1] if hits else 0.0

    def pick_members(self, question, top=None):
        top = top or self.config["max_members_per_question"]
        scored = sorted(((self.best_score(s, question), s) for s in self.enabled), reverse=True)
        floor = MIN_SCORE if self.llm else NO_LLM_MIN_SCORE
        return [s for sc, s in scored[:top] if sc >= floor]

    def answer(self, slug, question, claim=None, k=5):
        m = self.members[slug]
        chunks, bm = self._index(slug)
        if not bm:
            return dict(member=m["name"], slug=slug, status="silent", reason="no library built for this member")
        hits = [(i, s) for i, s in bm.search(question, k) if s >= MIN_SCORE]
        if not hits:
            return dict(member=m["name"], slug=slug, status="silent", reason="nothing in the library is related")
        if self.llm is None:
            if hits[0][1] < NO_LLM_MIN_SCORE:
                return dict(member=m["name"], slug=slug, status="silent", reason="keyword match too weak")
            return self._closest(slug, m, chunks[hits[0][0]], question)
        passages = "\n\n".join(f"[{chunks[i]['chunk_id']}] {chunks[i]['text']}" for i, _ in hits)
        system = prompts.SELECTOR_SYSTEM.format(name=m["name"], short=m["short"], notes=library.person_notes(slug, self.root))
        user = prompts.SELECTOR_USER.format(question=question, name=m["name"], passages=passages,
                                            claim=prompts.CLAIM_FENCE.format(claim=claim) if claim else "")
        raw = self.llm.chat(system, user)
        data = _parse_json(raw)
        if not data:
            return dict(member=m["name"], slug=slug, status="silent", reason="selector reply was not valid JSON")
        if data.get("skip"):
            return dict(member=m["name"], slug=slug, status="silent", reason=str(data.get("reason", "no related passage")))
        by_id = {chunks[i]["chunk_id"]: chunks[i] for i, _ in hits}
        chunk = by_id.get(data.get("chunk_id"))
        fit = data.get("fit")
        framing = str(data.get("framing", "")).strip()
        if not chunk or fit not in FITS:
            return dict(member=m["name"], slug=slug, status="silent", reason="selector named an unknown chunk or fit label")
        if chunk.get("role") == "context":
            return dict(member=m["name"], slug=slug, status="silent", reason="selected text is not the member's words")
        quote = slice_by_words(chunk["text"], str(data.get("start_words", "")), str(data.get("end_words", "")))
        if not quote:
            return dict(member=m["name"], slug=slug, status="silent", reason="could not locate the quoted span in the chunk")
        ok, why = verify_quote(quote, chunk["text"])
        if not ok:
            return dict(member=m["name"], slug=slug, status="silent", reason="verification failed: " + why)
        if re.search(r"[\"\u201c\u201d]", framing):
            framing = re.sub(r"[\"\u201c\u201d]", "", framing)
        src = library.sources(slug, self.root).get(chunk["source_id"], {})
        quote = re.sub(r"\s+", " ", quote).strip()
        cite = dict(author=src.get("author", ""), title=src.get("title", ""), year=src.get("year", ""),
                    url=src.get("url", ""), chunk_id=chunk["chunk_id"])
        if chunk.get("ref"):
            cite["ref"] = chunk["ref"]
            if chunk.get("in_gospels") is False:
                cite["in_gospels"] = False
        return dict(member=m["name"], slug=slug, status="answer", fit=fit, quote=quote, framing=framing,
                    reported=(chunk.get("role") == "reported"),
                    citation=cite,
                    verified=True)

    def _closest(self, slug, m, chunk, question):
        """No-model mode: the 1 to 3 consecutive sentences of the best chunk that share the most words with the question."""
        sents = re.split(r"(?<=[.!?])[\"')\]]*\s+(?=[A-Z\"'(])", chunk["text"])
        q = set(re.findall(r"[a-z]{3,}", question.lower()))
        best, best_score = None, -1e9
        for i in range(len(sents)):
            for n in (1, 2, 3):
                t = " ".join(sents[i:i + n])
                w = len(t.split())
                if i + n > len(sents) or w > 70 or w < 12:
                    continue
                sc = len(q & set(re.findall(r"[a-z]{3,}", t.lower()))) - 0.01 * w
                if sc > best_score:
                    best, best_score = t, sc
        quote = best or " ".join(chunk["text"].split()[:60])
        if chunk.get("role") == "context" or quote not in chunk["text"]:
            return dict(member=m["name"], slug=slug, status="silent", reason="no clean passage")
        src = library.sources(slug, self.root).get(chunk["source_id"], {})
        cite = dict(author=src.get("author", ""), title=src.get("title", ""), year=src.get("year", ""),
                    url=src.get("url", ""), chunk_id=chunk["chunk_id"])
        if chunk.get("ref"):
            cite["ref"] = chunk["ref"]
            if chunk.get("in_gospels") is False:
                cite["in_gospels"] = False
        return dict(member=m["name"], slug=slug, status="answer", fit="Stretch", quote=re.sub(r"\s+", " ", quote).strip(),
                    framing="Closest passage by keyword match; no model was used.", reported=(chunk.get("role") == "reported"),
                    citation=cite, verified=True)

    def ask(self, question, slugs, claim=None):
        with ThreadPoolExecutor(max_workers=8) as ex:
            res = list(ex.map(lambda s: self.answer(s, question, claim), slugs))
        answers = sorted([r for r in res if r["status"] == "answer"], key=lambda r: FITS[r["fit"]])
        silent = [r for r in res if r["status"] != "answer"]
        return dict(question=question, answers=answers, silent=silent)


def _parse_json(raw):
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def render(result):
    lines = [f"Question: {result['question']}", ""]
    for a in result["answers"]:
        c = a["citation"]
        who = f"{a['member']} [{a['fit']}]"
        lines.append(who)
        tag = " (as reported)" if a.get("reported") else ""
        lines.append(f'  "{a["quote"]}"{tag}')
        ref = f"{c['ref']}, " if c.get("ref") else ""
        extra = "" if c.get("in_gospels") is not False else " (outside the Gospels, as the source marks it)"
        lines.append(f"  {ref}{c['author']}, {c['title']}, {c['year']}{extra}  <{c['url']}>")
        lines.append(f"  Clerk's note (not {a['member']}'s words): {a['framing']}")
        lines.append("  Verified: exact match to source text")
        lines.append("")
    if result["silent"]:
        lines.append(f"{len(result['silent'])} stayed silent: " + ", ".join(s["member"] for s in result["silent"]))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question")
    ap.add_argument("--members", help="comma-separated member slugs")
    ap.add_argument("--panel", help="panel name, e.g. 'Money & Deals'")
    ap.add_argument("--all-enabled", action="store_true", help="ask every enabled member, not only the best fits")
    ap.add_argument("--top", type=int, default=None, help="max members to ask (default: config max_members_per_question)")
    ap.add_argument("--model")
    ap.add_argument("--base-url")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-llm", action="store_true", help="no model or key: print the closest verbatim passage per member")
    a = ap.parse_args(argv)
    cab = Cabinet(llm=None if a.no_llm else ChatClient(base_url=a.base_url, model=a.model))
    if a.members:
        slugs = [s.strip() for s in a.members.split(",") if s.strip()]
    elif a.panel:
        slugs = [s for s in cab.enabled if a.panel in cab.members[s]["panels"]]
    elif a.all_enabled:
        slugs = list(cab.enabled)
    else:
        slugs = cab.pick_members(a.question, a.top)
    unknown = [s for s in slugs if s not in cab.members]
    if unknown:
        sys.exit("Unknown member(s): " + ", ".join(unknown))
    result = cab.ask(a.question, slugs)
    print(json.dumps(result, indent=2) if a.json else render(result))


if __name__ == "__main__":
    main()
