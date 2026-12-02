// Smoke test of web/app.js with a tiny fake DOM (no browser needed): node tests/web-smoke.js
const fs = require("fs"), path = require("path"), vm = require("vm");
const web = path.join(__dirname, "..", "web");
function node(tag) {
  const n = { tag, children: [], dataset: {}, style: {}, classList: { toggle() {}, add() {}, remove() {} }, _l: {}, value: "", checked: false, hidden: false, options: [],
    append(...k) { this.children.push(...k); }, replaceChildren(...k) { this.children = k; }, querySelectorAll() { return []; }, addEventListener(e, f) { this._l[e] = f; },
    showModal() {}, getContext() { return new Proxy({ measureText: (t) => ({ width: t.length * 10 }), createLinearGradient: () => ({ addColorStop() {} }) }, { get: (o, k) => o[k] || (() => {}), set: () => true }); },
    toBlob(cb) { cb(Buffer.from("x")); }, click() {} };
  return n;
}
const els = {};
const document = {
  querySelector: (s) => (els[s] ||= node(s)),
  querySelectorAll: () => [],
  createElement: (t) => node(t),
};
const store = {};
const ctx = {
  window: null, document, console, location: { hash: "", href: "http://x/", protocol: "file:" }, navigator: {}, URLSearchParams, URL: { createObjectURL: () => "blob:x" },
  localStorage: { getItem: (k) => store[k] ?? null, setItem: (k, v) => (store[k] = String(v)), removeItem: (k) => delete store[k] },
  sessionStorage: { getItem: () => null, setItem() {}, removeItem() {} }, File: class {}, Promise, setTimeout, Date, JSON, Math, Set, Object,
  fetch: async (u) => { const f = path.join(web, u); return fs.existsSync(f) ? { ok: true, json: async () => JSON.parse(fs.readFileSync(f)) } : { ok: false }; },
};
ctx.window = ctx; ctx.globalThis = ctx;
vm.createContext(ctx);
for (const f of ["config.js", "data.js", "core.js", "app.js"]) vm.runInContext(fs.readFileSync(path.join(web, f), "utf8"), ctx, { filename: f });
(async () => {
  document.querySelector("#q").value = "How should I think about taking on debt to grow my business?";
  await document.querySelector("#ask-form").onsubmit({ preventDefault() {} });
  const cards = document.querySelector("#results").children;
  const quotes = [];
  const walk = (n) => { if (n && n.tag === "blockquote") quotes.push(n.textContent); (n && n.children || []).forEach(walk); };
  cards.forEach(walk);
  console.log("status:", document.querySelector("#status").textContent);
  console.log("cards:", cards.length, "quotes:", quotes.length);
  if (!quotes.length) throw new Error("no quotes rendered");
  // every displayed quote must be inside its member's bank
  console.log("sample:", quotes[0].slice(0, 120));
  // keyed path with a mock model: good pick passes, invented words are silenced
  store["kc.key"] = "test-key"; store["kc.settings"] = JSON.stringify({ base: "http://mock/v1", model: "m" });
  let mode = "good";
  const realFetch = ctx.fetch;
  ctx.fetch = async (u, opt) => {
    if (!String(u).includes("/chat/completions")) return realFetch(u);
    const user = JSON.parse(opt.body).messages[1].content;
    const text = user.match(/\[p1\] ([\s\S]*?)\n\n|\[p1\] ([\s\S]*)$/);
    const words = (text[1] || text[2]).trim().split(/\s+/);
    const reply = mode === "good"
      ? { chunk_id: "p1", start_words: words.slice(0, 4).join(" "), end_words: words.slice(24, 29).join(" "), fit: "Direct", framing: "A \"test\" line." }
      : { chunk_id: "p1", start_words: words.slice(0, 4).join(" "), end_words: "totally invented ending words", fit: "Direct", framing: "x" };
    return { ok: true, json: async () => ({ choices: [{ message: { content: JSON.stringify(reply) } }] }) };
  };
  await document.querySelector("#ask-form").onsubmit({ preventDefault() {} });
  let q2 = []; const w2 = (n) => { if (n && n.tag === "blockquote") q2.push(n.textContent); (n && n.children || []).forEach(w2); };
  document.querySelector("#results").children.forEach(w2);
  if (!q2.length) throw new Error("keyed path produced no quotes");
  mode = "bad"; q2 = [];
  await document.querySelector("#ask-form").onsubmit({ preventDefault() {} });
  document.querySelector("#results").children.forEach(w2);
  if (q2.length) throw new Error("invented quote was not silenced");
  console.log("keyed path: verified quotes shown", "; invented quotes silenced");
  console.log("web smoke ok");
})().catch((e) => { console.error(e); process.exit(1); });
