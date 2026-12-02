/* Fenton Kitchen Cabinet: static demo. No backend. Your key stays in this browser. */
(function () {
  const C = window.KCCore, D = window.KC_DATA, CFG = window.KC_CONFIG || {};
  const $ = (s) => document.querySelector(s);
  const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); kids.flat().forEach((k) => n.append(k)); return n; };
  const byslug = Object.fromEntries(D.members.map((m) => [m.slug, m]));
  const store = { get: (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch (e) { return d; } }, set: (k, v) => localStorage.setItem(k, JSON.stringify(v)) };
  const THIN = new Set(["cornelius-vanderbilt", "alexander-the-great", "j-p-morgan", "sun-tzu", "marcus-aurelius", "julius-caesar", "napoleon-bonaparte"]);

  /* ---------- picker ---------- */
  let enabled = new Set();
  function initEnabled() {
    const h = new URLSearchParams(location.hash.slice(1));
    const m = h.get("m"), p = h.get("p");
    if (m) enabled = new Set(m.split(",").filter((s) => byslug[s]));
    else if (p) { const pan = D.panels.find((x) => x.name === p); enabled = new Set(pan ? pan.members : []); }
    else { const saved = store.get("kc.enabled", null); enabled = new Set(saved ? saved.filter((s) => byslug[s]) : D.members.map((x) => x.slug)); }
  }
  function saveEnabled() { store.set("kc.enabled", [...enabled]); renderPicker(); updateMind(); }
  function renderPicker() {
    const f = $("#filter").value.toLowerCase();
    const box = $("#members"); box.replaceChildren();
    D.members.filter((m) => !f || (m.name + " " + m.lens).toLowerCase().includes(f)).forEach((m) => {
      const cb = el("input", { type: "checkbox", checked: enabled.has(m.slug) });
      cb.onchange = () => { cb.checked ? enabled.add(m.slug) : enabled.delete(m.slug); saveEnabled(); };
      box.append(el("label", { className: "mem" + (enabled.has(m.slug) ? " on" : "") }, cb,
        el("div", {}, el("b", { textContent: m.name }), el("span", { textContent: m.lens }),
          THIN.has(m.slug) || m.reported_only ? el("span", { className: "thin", textContent: m.reported_only ? "reported words only" : "thin library" }) : "")));
    });
    $("#count").textContent = `${enabled.size} of ${D.members.length} on`;
    document.querySelectorAll("#panels button").forEach((b) => {
      const pan = D.panels.find((x) => x.name === b.dataset.p);
      b.classList.toggle("on", pan.members.length === enabled.size && pan.members.every((s) => enabled.has(s)));
    });
  }
  function renderPanels() {
    const box = $("#panels");
    D.panels.forEach((p) => box.append(el("button", { type: "button", textContent: p.name, title: p.description, onclick: () => { enabled = new Set(p.members); saveEnabled(); } }, )));
    box.querySelectorAll("button").forEach((b, i) => (b.dataset.p = D.panels[i].name));
  }

  /* ---------- settings ---------- */
  const settings = () => Object.assign({ base: CFG.defaultBase || "", key: "", model: CFG.defaultModel || "" }, store.get("kc.settings", {}), { key: localStorage.getItem("kc.key") || sessionStorage.getItem("kc.key") || "" });
  function openSettings() {
    const s = settings();
    $("#base").value = s.base; $("#key").value = s.key; $("#model").value = s.model;
    $("#remember").checked = !!localStorage.getItem("kc.key");
    $("#provider").value = [...$("#provider").options].some((o) => o.value === s.base) ? s.base : "";
    $("#settings").showModal();
  }
  function saveSettings() {
    store.set("kc.settings", { base: $("#base").value.trim().replace(/\/$/, ""), model: $("#model").value.trim() });
    localStorage.removeItem("kc.key"); sessionStorage.removeItem("kc.key");
    const k = $("#key").value.trim();
    if (k) ($("#remember").checked ? localStorage : sessionStorage).setItem("kc.key", k);
    updateMode();
  }
  async function loadModels() {
    const s = { base: $("#base").value.trim().replace(/\/$/, ""), key: $("#key").value.trim() };
    const msg = $("#settings-msg"); msg.textContent = "Loading...";
    try {
      const r = await fetch(s.base + "/models", { headers: { Authorization: "Bearer " + s.key } });
      if (!r.ok) throw new Error("HTTP " + r.status);
      const j = await r.json();
      const ids = (j.data || []).filter((m) => !m.type || m.type === "text").map((m) => m.id);
      $("#models").replaceChildren(...ids.map((id) => el("option", { value: id })));
      msg.textContent = ids.length + " models. Pick one in the Model box.";
    } catch (e) { msg.textContent = "Could not load models (" + e.message + "). Type a model id by hand."; }
  }
  const hasKey = () => !!settings().key && !!settings().model && !!settings().base;
  function updateMode() { $("#mode").textContent = hasKey() ? "AI record-keeper on" : "No key set: showing the closest verbatim passage from each member"; }

  async function llm(system, user) {
    const s = settings();
    const r = await fetch(s.base + "/chat/completions", {
      method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + s.key },
      body: JSON.stringify({ model: s.model, temperature: 0, messages: [{ role: "system", content: system }, { role: "user", content: user }] })
    });
    if (!r.ok) throw new Error("The model endpoint answered HTTP " + r.status);
    const j = await r.json();
    return j.choices[0].message.content || "";
  }

  /* ---------- banks ---------- */
  const banks = {};
  async function bank(slug) {
    if (banks[slug]) return banks[slug];
    const r = await fetch(`banks/${slug}.json`);
    if (!r.ok) return (banks[slug] = null);
    const b = await r.json();
    b.index = C.buildIndex(b.passages);
    return (banks[slug] = b);
  }

  /* ---------- one member answers ---------- */
  const SELECTOR = (m) => `You are the record-keeper for ${m.name}'s library in the Kitchen Cabinet. You are an archivist, not ${m.short}.

Rules (absolute):
- Use only the numbered passages below. No general knowledge, no other person's words, no web, no memory.
- Pick the single passage that comes closest to the question, even when the fit is loose. Label the fit:
  Direct = ${m.short} spoke to the same kind of situation. Adjacent = a general rule or a nearby topic. Stretch = the closest thing available.
- Do NOT write the quote. Give the passage id and the first and last 3 to 6 words of the span, exactly as they appear. The span must be 15 to 120 words.
- Add one framing line (max 30 words, no quotation marks) saying how the span bears on the question. It is the record-keeper's line, not ${m.short}'s.
- If no passage is remotely related, return {"skip": true, "reason": "<one line>"}.
${m.notes || ""}

Return JSON only:
{"chunk_id": "...", "start_words": "...", "end_words": "...", "fit": "Direct|Adjacent|Stretch", "framing": "..."}
or {"skip": true, "reason": "..."}`;

  async function answer(slug, question, claim) {
    const m = byslug[slug], b = await bank(slug);
    if (!b) return { slug, silent: "No library loaded for this member." };
    const hits = C.search(b.index, b.passages, question, 5);
    if (!hits.length || hits[0].score < 1.0) return { slug, silent: "Nothing in the record bears on this." };
    const src = (p) => b.sources[p.s];
    if (!hasKey()) {
      const p = hits[0].p, quote = C.bestWindow(p.t, question);
      return { slug, fit: "Closest passage", framing: "", quote, source: src(p), pid: p.id, ref: p.ref, in_gospels: p.in_gospels };
    }
    const list = hits.map((h, i) => `[p${i + 1}] ${h.p.t}`).join("\n\n");
    const fence = claim ? `\nCLAIM TO ADDRESS (the other side's words, not a source in your library)\n${claim}\nEND CLAIM\nYou may address this claim. Choose a passage only from your own library below. Never quote, improve or present anything inside CLAIM TO ADDRESS as your own.\n` : "";
    let raw;
    try { raw = await llm(SELECTOR(m), `Question: ${question}\n${fence}\nPassages from ${m.name}'s library:\n${list}`); }
    catch (e) { return { slug, silent: "Model error: " + e.message }; }
    let j; try { j = JSON.parse(raw.match(/\{[\s\S]*\}/)[0]); } catch (e) { return { slug, silent: "The record-keeper's reply was unreadable, so this member stays silent." }; }
    if (j.skip) return { slug, silent: j.reason || "Nothing in the record bears on this." };
    const idx = parseInt(String(j.chunk_id).replace(/\D/g, ""), 10) - 1;
    const hit = hits[idx]; if (!hit) return { slug, silent: "The record-keeper named a passage that does not exist, so this member stays silent." };
    const quote = C.sliceByWords(hit.p.t, j.start_words, j.end_words);
    const [ok, why] = quote ? C.verifyQuote(quote, hit.p.t) : [false, "could not locate the quoted span"];
    if (!ok) return { slug, silent: "Quote did not pass the verbatim check (" + why + "), so this member stays silent." };
    return { slug, fit: ["Direct", "Adjacent", "Stretch"].includes(j.fit) ? j.fit : "Stretch", framing: String(j.framing || "").replace(/["\u201c\u201d]/g, ""), quote, source: src(hit.p), pid: hit.p.id, ref: hit.p.ref, in_gospels: hit.p.in_gospels };
  }

  /* ---------- rendering ---------- */
  function cite(r) {
    const s = r.source;
    const by = s.role === "reported" ? ` (as reported by ${s.author})` : "";
    const ref = r.ref ? r.ref + ", " : "";
    const extra = r.in_gospels === false ? " (outside the Gospels, as the source marks it)" : "";
    return `${ref}${s.title}${s.year ? ", " + s.year : ""}${by}${extra}`;
  }
  function flagUrl(r) {
    if (!CFG.repoUrl) return "";
    const body = encodeURIComponent(`Member: ${byslug[r.slug].name}\nPassage id: ${r.pid}\nSource: ${r.source.title}\nQuote: ${r.quote}\n\nWhat is wrong?`);
    return `${CFG.repoUrl}/issues/new?template=flag-a-quote.md&title=${encodeURIComponent("Flag: " + byslug[r.slug].name)}&body=${body}`;
  }
  const CARD_NOTES = { "william-shakespeare": "A line spoken by a character in a play, not Shakespeare's own view.", "jesus-christ": "Gospel text (King James Version). It can include the narrator's words around the spoken lines." };
  function renderCard(r, opts = {}) {
    const m = byslug[r.slug];
    if (r.silent) return el("p", { className: "silent", textContent: `${m.name}: ${r.silent}` });
    const card = el("div", { className: "card" },
      el("h3", { textContent: m.name }, r.fit ? el("span", { className: "fit", textContent: r.fit }) : ""),
      r.framing ? el("p", { className: "frame", textContent: r.framing }) : "",
      el("blockquote", { textContent: "\u201c" + r.quote + "\u201d" }),
      el("div", { className: "cite" }, cite(r) + " \u00b7 ", el("a", { href: r.source.url, target: "_blank", rel: "noopener", textContent: "source" }), " \u00b7 ", el("span", { className: "ok", textContent: "\u2713 matches source text" })));
    const note = CARD_NOTES[r.slug] || (m.reported_only ? "Words reported by others, not written by " + m.short + "." : "");
    if (note) card.append(el("div", { className: "cite", textContent: note }));
    const act = el("div", { className: "actions" },
      el("button", { type: "button", textContent: "Share card", onclick: () => openCard(r) }),
      el("button", { type: "button", textContent: "Copy quote", onclick: () => navigator.clipboard.writeText(`\u201c${r.quote}\u201d\n\u2014 ${m.name}, ${cite(r)}`) }));
    const fu = flagUrl(r); if (fu) act.append(el("a", { className: "btn", href: fu, target: "_blank", rel: "noopener", textContent: "Flag" }));
    card.append(act);
    return card;
  }

  /* ---------- ask ---------- */
  async function onAsk(e) {
    e.preventDefault();
    const q = $("#q").value.trim(); if (!q) return;
    if (!enabled.size) { $("#status").textContent = "Tick at least one member."; return; }
    $("#go").disabled = true; $("#results").replaceChildren();
    $("#status").textContent = "Pulling passages...";
    const scored = [];
    await Promise.all([...enabled].map(async (slug) => { const b = await bank(slug); const h = b ? C.search(b.index, b.passages, q, 1) : []; scored.push([h.length ? h[0].score : 0, slug]); }));
    scored.sort((a, b) => b[0] - a[0]);
    const top = scored.filter((x) => x[0] >= 1.0).slice(0, CFG.maxMembersPerQuestion || 8).map((x) => x[1]);
    const quiet = scored.filter((x) => !top.includes(x[1])).length;
    $("#status").textContent = top.length ? (hasKey() ? "The record-keepers are choosing..." : "") : "";
    const rs = await Promise.all(top.map((s) => answer(s, q)));
    const shown = rs.filter((r) => !r.silent);
    $("#results").replaceChildren(...shown.map((r) => renderCard(r)), ...rs.filter((r) => r.silent).map((r) => renderCard(r)));
    $("#status").textContent = `${shown.length} member${shown.length === 1 ? "" : "s"} spoke. ${quiet + rs.length - shown.length} stayed silent because nothing in their record fit.`;
    $("#go").disabled = false;
  }

  /* ---------- quote of the day ---------- */
  const dayNo = () => Math.floor((Date.now() - new Date().getTimezoneOffset() * 60000) / 864e5);
  function renderQotd() {
    const box = $("#qotd"); box.replaceChildren();
    if (!D.daily.length) { box.append(el("p", { className: "muted", textContent: "The quote pool is built when the libraries are fetched (see README)." })); return; }
    const d = D.daily[dayNo() % D.daily.length];
    const r = { slug: d.member, quote: d.quote, fit: "Quote of the day", framing: "", source: { title: d.source, year: d.year, url: d.url, author: byslug[d.member].name, role: "own-words" }, pid: d.passage_id };
    box.append(el("h2", { textContent: "Quote of the day" }), renderCard(r));
  }

  /* ---------- debate of the week ---------- */
  function renderDebate() {
    const box = $("#debate"); box.replaceChildren();
    if (!D.debates.length) return;
    const d = D.debates[Math.floor(dayNo() / 7) % D.debates.length];
    const A = byslug[d.a], B = byslug[d.b];
    const out = el("div");
    const run = el("button", { className: "primary", textContent: hasKey() ? "Run the debate (3 rounds)" : "Show both opening passages", onclick: async () => {
      run.disabled = true; out.replaceChildren(el("p", { className: "muted", textContent: "Working..." }));
      const rounds = hasKey() ? ["Opening", "Rebuttal", "Closing"] : ["Opening"];
      const view = el("div"); let lastA = "", lastB = "";
      for (const rn of rounds) {
        const [ra, rb] = rn === "Opening" ? await Promise.all([answer(d.a, d.motion), answer(d.b, d.motion)]) : await Promise.all([answer(d.a, d.motion, lastB), answer(d.b, d.motion, lastA)]);
        lastA = ra.quote || lastA; lastB = rb.quote || lastB;
        view.append(el("h3", { textContent: rn }), el("div", { className: "vs" }, renderCard(ra), renderCard(rb)));
      }
      view.append(el("p", { className: "muted", textContent: "The moderator declares no winner." }));
      out.replaceChildren(view); run.disabled = false;
    } });
    box.append(el("h2", { textContent: "Debate of the week" }), el("div", { className: "card" }, el("h3", { textContent: d.title }), el("p", { textContent: `${d.motion}  ${A.name} vs ${B.name}` }), run), out);
  }

  /* ---------- share card ---------- */
  let cardR = null;
  function wrap(ctx, text, maxW) { const words = text.split(/\s+/), lines = []; let cur = ""; for (const w of words) { const t = cur ? cur + " " + w : w; if (ctx.measureText(t).width > maxW && cur) { lines.push(cur); cur = w; } else cur = t; } if (cur) lines.push(cur); return lines; }
  function drawCard(r, size) {
    const cv = $("#card-canvas"), W = 1200, H = size === "square" ? 1200 : 675;
    cv.width = W; cv.height = H; const ctx = cv.getContext("2d");
    const g = ctx.createLinearGradient(0, 0, W, H); g.addColorStop(0, "#14213d"); g.addColorStop(1, "#0b1328");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = "#fca311"; ctx.fillRect(60, 60, 8, H - 220);
    const text = "\u201c" + r.quote + "\u201d", maxW = W - 180, maxH = H - 330;
    let fs = 52, lines;
    for (; fs >= 22; fs -= 2) { ctx.font = `italic ${fs}px Georgia, serif`; lines = wrap(ctx, text, maxW); if (lines.length * fs * 1.3 <= maxH) break; }
    ctx.fillStyle = "#f1f1f1"; let y = 110 + fs;
    lines.forEach((l) => { ctx.fillText(l, 100, y); y += fs * 1.3; });
    const m = byslug[r.slug];
    ctx.font = "bold 36px system-ui, sans-serif"; ctx.fillStyle = "#fca311"; ctx.fillText(m.name, 100, H - 150);
    ctx.font = "24px system-ui, sans-serif"; ctx.fillStyle = "#9fb0d0";
    const cl = wrap(ctx, cite(r), W - 200); cl.slice(0, 2).forEach((l, i) => ctx.fillText(l, 100, H - 108 + i * 30));
    ctx.font = "bold 24px system-ui, sans-serif"; ctx.fillStyle = "#5fd38d"; ctx.fillText("\u2713 matches source text", 100, H - 40);
    ctx.textAlign = "right"; ctx.fillStyle = "#e5e5e5"; ctx.fillText("Fenton Kitchen Cabinet", W - 60, H - 40); ctx.textAlign = "left";
    $("#card-x").href = "https://x.com/intent/post?text=" + encodeURIComponent(`\u201c${r.quote.length > 200 ? r.quote.slice(0, 197) + "..." : r.quote}\u201d \u2014 ${m.name}\n\n${CFG.siteUrl || ""}`.trim());
  }
  function openCard(r) { cardR = r; drawCard(r, $("#card-size").value); $("#card-dialog").showModal(); }
  const cardBlob = () => new Promise((res) => $("#card-canvas").toBlob(res, "image/png"));

  /* ---------- Venice helper ---------- */
  function updateMind() {
    const names = D.members.filter((m) => enabled.has(m.slug)).map((m) => m.name);
    const table = names.length === D.members.length ? "The full cabinet (everyone)." : names.join(", ");
    $("#mind-text").value = (D.mindTemplate || "(Mind instructions are generated by tools/build_index.py)").replace("{{TABLE}}", table);
    $("#venice-guide").href = CFG.repoUrl ? CFG.repoUrl + "/blob/main/docs/venice-mind-setup.md" : "#";
  }

  /* ---------- wire up ---------- */
  function init() {
    initEnabled(); renderPanels(); renderPicker(); updateMode(); renderQotd(); renderDebate(); updateMind();
    if (CFG.repoUrl) { const a = $("#flag-link"); a.hidden = false; a.href = CFG.repoUrl + "/issues/new/choose"; }
    $("#filter").oninput = renderPicker;
    $("#sel-all").onclick = () => { enabled = new Set(D.members.map((m) => m.slug)); saveEnabled(); };
    $("#sel-none").onclick = () => { enabled = new Set(); saveEnabled(); };
    $("#share-table").onclick = () => { const u = location.href.split("#")[0] + "#m=" + [...enabled].join(","); navigator.clipboard.writeText(u); $("#share-table").textContent = "Copied"; setTimeout(() => ($("#share-table").textContent = "Copy table link"), 1500); };
    $("#ask-form").onsubmit = onAsk;
    document.querySelectorAll("nav.tabs button").forEach((b) => (b.onclick = () => {
      document.querySelectorAll("nav.tabs button,.tab").forEach((x) => x.classList.remove("on")); b.classList.add("on"); $("#tab-" + b.dataset.tab).classList.add("on");
      $("#picker").style.display = b.dataset.tab === "qotd" ? "none" : "";
    }));
    $("#btn-settings").onclick = openSettings;
    $("#provider").onchange = () => { if ($("#provider").value) $("#base").value = $("#provider").value; };
    $("#load-models").onclick = loadModels;
    $("#settings-form").addEventListener("submit", (e) => { if (e.submitter && e.submitter.value === "save") { saveSettings(); renderDebate(); } });
    $("#card-size").onchange = () => cardR && drawCard(cardR, $("#card-size").value);
    $("#card-download").onclick = async () => { const a = el("a", { href: URL.createObjectURL(await cardBlob()), download: "kitchen-cabinet-quote.png" }); a.click(); };
    $("#card-share").onclick = async () => { const f = new File([await cardBlob()], "kitchen-cabinet-quote.png", { type: "image/png" }); if (navigator.canShare && navigator.canShare({ files: [f] })) navigator.share({ files: [f] }); else $("#card-download").click(); };
    $("#copy-mind").onclick = () => navigator.clipboard.writeText($("#mind-text").value);
    if ("serviceWorker" in navigator && location.protocol.startsWith("http")) navigator.serviceWorker.register("sw.js");
  }
  init();
})();
