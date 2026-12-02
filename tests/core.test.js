// Run: node tests/core.test.js
const assert = require("assert");
const C = require("../web/core.js");
assert(C.verifyQuote("It\u2019s a dog", "It's a dog-eat-dog")[0]);
assert(!C.verifyQuote("It's a cat", "It's a dog")[0]);
assert(!C.verifyQuote("a [...] b", "a x b")[0]);
const p = "Alpha beta gamma \u2014 delta epsilon. Zeta eta theta.";
assert.strictEqual(C.sliceByWords(p, "beta gamma", "delta epsilon."), "beta gamma \u2014 delta epsilon.");
assert.strictEqual(C.sliceByWords(p, "beta gamma", "nonsense"), null);
const ps = [{ t: "The cat sat on the mat." }, { t: "Money grows with discipline and patience." }];
const ix = C.buildIndex(ps);
assert.strictEqual(C.search(ix, ps, "growing money", 3)[0].p.t, ps[1].t);
const w = C.bestWindow("First sentence is here about something else entirely today. Money grows with discipline and patience over many long years. Last bit follows right after that one.", "money discipline");
assert(w.includes("Money grows"));
console.log("core ok");
