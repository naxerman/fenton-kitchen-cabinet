/* Core logic shared by the page and the tests: normalise, verify, slice, BM25. No DOM access here. */
(function (root) {
  const TABLE = {"\u2018":"'","\u2019":"'","\u201a":"'","\u201b":"'","\u201c":'"',"\u201d":'"',"\u201e":'"',"\u2013":"-","\u2014":"-","\u2212":"-","\u00a0":" "};
  const fold = (s) => s.replace(/[\u2018\u2019\u201a\u201b\u201c\u201d\u201e\u2013\u2014\u2212\u00a0]/g, (c) => TABLE[c]);
  const normalize = (s) => fold(s.normalize("NFKC")).replace(/\s+/g, " ").trim();
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const MIN_SPAN_WORDS = 8;

  // A quote is shown only if it is a character-for-character slice of its source passage.
  function verifyQuote(quote, passage) {
    if (!quote || !quote.trim()) return [false, "empty quote"];
    const hay = normalize(passage);
    const spans = quote.split(/\s*\[(?:\.\.\.|\u2026)\]\s*/).filter((s) => s.trim());
    if (!spans.length) return [false, "empty quote"];
    for (const sp of spans) {
      const needle = normalize(sp);
      if (spans.length > 1 && needle.split(" ").length < MIN_SPAN_WORDS) return [false, "joined span too short"];
      if (!hay.includes(needle)) return [false, "not a verbatim slice of the source passage"];
    }
    return [true, "ok"];
  }

  // The model names the first and last few words; the page cuts the text out of the passage.
  function sliceByWords(passage, startWords, endWords, maxWords = 120) {
    const pat = (w) => { const t = normalize(w || "").split(" ").filter(Boolean).map(esc); return t.length ? new RegExp(t.join("\\s+")) : null; };
    const ps = pat(startWords), pe = pat(endWords);
    if (!ps || !pe) return null;
    const folded = fold(passage); // same length as passage: 1 char -> 1 char
    const m = ps.exec(folded);
    if (!m) return null;
    const rest = folded.slice(m.index);
    const e = pe.exec(rest);
    if (!e) return null;
    const text = passage.slice(m.index, m.index + e.index + e[0].length);
    const n = text.split(/\s+/).length;
    return n > maxWords || n < 1 ? null : text;
  }

  const STOP = new Set("a an the and or but if of to in on at for with by from as is are was were be been it its this that these those i you he she we they my your his her our their not no so do does did have has had will would can could should may might than then there what which who whom how why when where about into over under also very just".split(" "));
  const tokens = (s) => (normalize(s).toLowerCase().match(/[a-z][a-z'-]+/g) || []).filter((w) => !STOP.has(w) && w.length > 2).map((w) => w.replace(/(ing|ed|es|s)$/, (x, y, off, str) => (str.length - y.length >= 4 ? "" : y)));

  function buildIndex(passages) {
    const docs = passages.map((p) => tokens(p.t));
    const df = {};
    docs.forEach((d) => new Set(d).forEach((w) => (df[w] = (df[w] || 0) + 1)));
    const avg = docs.reduce((a, d) => a + d.length, 0) / Math.max(1, docs.length);
    return { docs, df, avg, n: docs.length };
  }

  function search(index, passages, query, k = 5) {
    const q = [...new Set(tokens(query))];
    const k1 = 1.5, b = 0.75;
    const scored = index.docs.map((d, i) => {
      const tf = {};
      d.forEach((w) => (tf[w] = (tf[w] || 0) + 1));
      let s = 0;
      for (const w of q) {
        if (!tf[w]) continue;
        const idf = Math.log(1 + (index.n - index.df[w] + 0.5) / (index.df[w] + 0.5));
        s += (idf * tf[w] * (k1 + 1)) / (tf[w] + k1 * (1 - b + (b * d.length) / index.avg));
      }
      return [s, i];
    });
    return scored.filter((x) => x[0] > 0).sort((a, b2) => b2[0] - a[0]).slice(0, k).map(([s, i]) => ({ score: s, p: passages[i] }));
  }

  // Retrieval-only quote: the 1-3 consecutive sentences of a passage that share the most words with the question.
  function bestWindow(passageText, query, maxWords = 70) {
    const sents = passageText.split(/(?<=[.!?])["')\]]*\s+(?=[A-Z"'(])/);
    const q = new Set(tokens(query));
    let best = null;
    for (let i = 0; i < sents.length; i++) {
      for (let n = 1; n <= 3 && i + n <= sents.length; n++) {
        const t = sents.slice(i, i + n).join(" ");
        const words = t.split(/\s+/).length;
        if (words > maxWords || words < 12) continue;
        const hit = tokens(t).filter((w) => q.has(w)).length;
        const score = hit - 0.01 * words;
        if (!best || score > best.score) best = { score, t };
      }
    }
    if (!best) return passageText.split(/\s+/).slice(0, maxWords).join(" ");
    // return the exact characters from the passage
    const at = passageText.indexOf(best.t);
    return at >= 0 ? passageText.slice(at, at + best.t.length) : best.t;
  }

  const api = { normalize, verifyQuote, sliceByWords, buildIndex, search, bestWindow, tokens };
  if (typeof module !== "undefined") module.exports = api; else root.KCCore = api;
})(typeof window !== "undefined" ? window : globalThis);
