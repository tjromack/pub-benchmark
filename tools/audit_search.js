// The audit and review pages' document search (PB-DEC 049). Pure functions, no DOM; served at /search.js.
// --- matcher (pure; tested by tests/test_audit_search.py through node) ---
// Search runs only over the document text already on the page: it reads nothing else and suggests no label.
const TOK = /\d{1,3}(?:,\d{3})+|[\p{L}\p{N}]+/gu;
const STOP = new Set("a an and are as at be by can do does for from has have how if in into is it its of on or that the their this to under was were what when where which who whether will with".split(" "));
const fold = (w) => w.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/,/g, "");
function stem(w) {
  if (/^\d+$/.test(w)) return w;
  let s = w.length > 5 ? w.replace(/(ational|ations|ation|ments|ment|ings|ing|ies|ied|ed|es|ly)$/, "") : w;
  if (s.length > 3 && s.endsWith("s") && !s.endsWith("ss")) s = s.slice(0, -1);
  return s;
}
function tokens(text) {   // [{s: stem, i, j}] with positions in the raw text; hyphenated words also as one joined stem
  const out = [];
  for (const m of text.matchAll(TOK)) out.push({ s: stem(fold(m[0])), i: m.index, j: m.index + m[0].length });
  for (const m of text.matchAll(/[\p{L}\p{N}]+(?:-[\p{L}\p{N}]+)+/gu)) out.push({ s: stem(fold(m[0].replace(/-/g, ""))), i: m.index, j: m.index + m[0].length });
  return out;
}
function oneEdit(a, b) {   // edit distance <= 1, counting a swap of neighbours as one edit
  if (Math.abs(a.length - b.length) > 1) return false;
  let i = 0; while (i < a.length && i < b.length && a[i] === b[i]) i++;
  if (a.length === b.length) return a.slice(i + 1) === b.slice(i + 1) || (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2));
  return a.length > b.length ? a.slice(i + 1) === b.slice(i) : a.slice(i) === b.slice(i + 1);
}
function termMatch(q, t) {
  if (q === t) return true;
  if (Math.min(q.length, t.length) >= 4 && (t.startsWith(q) || q.startsWith(t))) return true;
  return q.length >= 5 && t.length >= 5 && !/\d/.test(q) && oneEdit(q, t);
}
function parseQuery(q) {   // -> {words: [stem], phrases: [RegExp]}
  const phrases = [], rest = q.replace(/"([^"]+)"?/g, (_, p) => {
    const ws = p.match(TOK); if (ws) phrases.push(new RegExp(ws.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("\\W+"), "giu"));
    return " ";
  });
  let words = (rest.match(TOK) || []).map(fold);
  if (words.some((w) => !STOP.has(w))) words = words.filter((w) => !STOP.has(w));
  return { words: [...new Set(words.map(stem))], phrases };
}
function search(sentences, q) {   // sentences: [text] -> {hits: [{n, ranges}], terms, best}
  const { words, phrases } = parseQuery(q), terms = words.length + phrases.length;
  if (!terms) return { hits: [], terms: 0, best: 0 };
  const toks = sentences.map(tokens);
  const vocab = new Set(toks.flatMap((ts) => ts.map((t) => t.s)));
  const ok = words.map((w) => new Set([...vocab].filter((t) => termMatch(w, t))));
  const scored = sentences.map((text, n) => {
    const ranges = []; let score = 0;
    for (const set of ok) {
      const found = toks[n].filter((t) => set.has(t.s));
      if (found.length) { score++; ranges.push(...found.map((t) => [t.i, t.j])); }
    }
    for (const re of phrases) {
      const found = [...text.matchAll(re)];
      if (found.length) { score++; ranges.push(...found.map((m) => [m.index, m.index + m[0].length])); }
    }
    return { n, score, ranges };
  });
  const best = Math.max(0, ...scored.map((x) => x.score));
  return { hits: best ? scored.filter((x) => x.score === best) : [], terms, best };
}
// --- end matcher ---
