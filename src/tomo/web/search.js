// The same search as src/tomo/engine.py, for the offline explorer. tests/test_explorer.py compares both.
function tomoSearch(rows, synonyms, C) {
  const WORD = /[\p{L}\p{N}]+(?:\+\+|#)?/gu, stop = new Set(C.stop);
  function undouble(w) { return w.length > 3 && w.at(-1) === w.at(-2) && !'ls'.includes(w.at(-1)) ? w.slice(0, -1) : w; }
  function stem(w) {
    if (w === 'booking' || w === 'bookings') return 'booking';
    if (w.length > 4 && w.endsWith('ies')) return w.slice(0, -3) + 'y';
    if (w.length > 5 && w.endsWith('ing')) w = undouble(w.slice(0, -3));
    else if (w.length > 4 && w.endsWith('ed')) w = undouble(w.slice(0, -2));
    else if (w.length > 4 && /(sses|shes|ches|xes)$/.test(w)) w = w.slice(0, -2);
    else if (w.length > 3 && w.endsWith('s') && !/(ss|us|is)$/.test(w)) w = w.slice(0, -1);
    return w.length > 4 && w.endsWith('e') ? w.slice(0, -1) : w;
  }
  const DISTANCE = /\b[0-9]+(?:[.,][0-9]+)? *(?:km|kilomet(?:er|re)s?|miles?)\b/g;
  const tokens = s => (String(s).toLowerCase().match(WORD) || []).map(stem);
  const asText = v => v == null ? '' : Array.isArray(v) ? v.map(asText).join(' ') : typeof v === 'object' ? Object.values(v).map(asText).join(' ') : String(v);
  const byId = new Map(rows.map(r => [r.id, r])), weights = new Map(), where = new Map(), phrases = new Map(), df = new Map(), norm = new Map(), idf = new Map();
  for (const r of rows) {
    const w = new Map(), at = new Map();
    for (const [field, boost] of Object.entries(C.fields)) {
      if (!r[field]) continue;
      const count = new Map();
      for (const t of tokens(asText(r[field]))) count.set(t, (count.get(t) || 0) + 1);
      for (const [t, n] of count) if (!stop.has(t)) {
        w.set(t, (w.get(t) || 0) + boost * n / (n + 0.6) * 1.6);
        if (!at.has(t)) at.set(t, []);
        at.get(t).push(field);
      }
    }
    weights.set(r.id, w); where.set(r.id, at); norm.set(r.id, 1 / (0.75 + 0.25 * w.size / 28));
    phrases.set(r.id, [r.name, ...(r.aliases || [])].map(a => [new Set(tokens(a).filter(t => !stop.has(t))), a]));
    for (const t of w.keys()) df.set(t, (df.get(t) || 0) + 1);
  }
  const N = Math.max(1, rows.length);
  for (const [t, d] of df) idf.set(t, Math.log(1 + (N - d + 0.5) / (d + 0.5)));
  const syn = new Map(Object.entries(synonyms).map(([k, v]) => [tokens(k).join(' '), v.toLowerCase().split(/\s+/).filter(Boolean).map(stem)]));

  // Ratcliff-Obershelp similarity, as in Python's difflib.
  function matching(a, b) {
    let best = 0, ai = 0, bi = 0;
    for (let i = 0; i < a.length; i++) for (let j = 0; j < b.length; j++) {
      let k = 0;
      while (i + k < a.length && j + k < b.length && a[i + k] === b[j + k]) k++;
      if (k > best) { best = k; ai = i; bi = j; }
    }
    return best ? best + matching(a.slice(0, ai), b.slice(0, bi)) + matching(a.slice(ai + best), b.slice(bi + best)) : 0;
  }
  function closest(t) {
    const letters = w => [...w].sort().join(''), mine = letters(t);
    let top = null, swapped = null;
    const better = (s, v, old) => !old || s > old[0] || (s === old[0] && v > old[1]);
    for (const v of idf.keys()) {
      if (v[0] !== t[0] || Math.abs(v.length - t.length) >= 2) continue;
      const s = 2 * matching(v, t) / (v.length + t.length);
      if (s < 0.75) continue;
      if (better(s, v, top)) top = [s, v];
      if (letters(v) === mine && better(s, v, swapped)) swapped = [s, v];
    }
    return swapped ? swapped[1] : t.length > 4 && top ? top[1] : null;
  }
  // Words found only in search phrases count by how much of one phrase was said, as in engine.py.
  function heard(id, hit) {
    const best = new Map(), at = where.get(id), only = new Set(hit.filter(t => at.get(t).length === 1 && at.get(t)[0] === 'aliases'));
    if (only.size) for (const [words] of phrases.get(id).slice(1)) {
      const both = [...words].filter(t => hit.includes(t));
      for (const t of both) if (only.has(t)) best.set(t, Math.max(best.get(t) || 0, Math.sqrt(Math.min(1, both.length / Math.min(words.size, 4)))));
    }
    return best;
  }
  function confidence(words, matched, coverage, phrase) {
    if (phrase && coverage >= 0.45 || coverage >= 0.6 && (matched > 1 || words === 1)) return 'strong';
    return coverage >= 0.45 && matched > 1 || words < 3 && coverage >= 0.6 || coverage >= 0.3 && matched > 2 ? 'partial' : 'weak';
  }
  function parse(query) {
    const raw = tokens(query.slice(0, 600).toLowerCase().replace(DISTANCE, 'km')), notes = [];
    let out = new Map(), i = 0;
    while (i < raw.length) {
      const n = [3, 2, 1].find(n => i + n <= raw.length && syn.has(raw.slice(i, i + n).join(' ')));
      if (n) {
        for (const t of syn.get(raw.slice(i, i + n).join(' '))) out.set(t, Math.max(out.get(t) || 0, 0.9));
        if (n === 1 && idf.has(raw[i]) && !stop.has(raw[i])) out.set(raw[i], 1);
        i += n; continue;
      }
      if (!stop.has(raw[i])) out.set(raw[i], 1);
      i++;
    }
    const kinds = new Set(), alias = { librari: 'library', harnes: 'harness' };
    for (const w of out.keys()) for (const k of C.kinds[w] || C.kinds[alias[w] || w] || []) kinds.add(k);
    const said = new Set(out.keys()), content = new Map([...out].filter(([t]) => !C.kinds[t]));
    if (content.size) out = content;
    const final = new Map(), put = (t, w) => final.set(t, Math.max(final.get(t) || 0, w));
    for (const [t, w] of out) {
      if (idf.has(t) || t.length < 4) { put(t, w); continue; }
      const near = closest(t);
      if (near) { put(near, 0.7); notes.push(`read “${t}” as “${near}”`); } else final.set(t, w);
    }
    for (const t of final.keys()) said.add(t);
    return { q: final, kinds, notes, said };
  }
  function search(query, limit = 40, pass = () => true) {
    query = query.trim();
    if (byId.has(query) && pass(byId.get(query))) return [{ row: byId.get(query), score: 100, confidence: 'exact', why: 'Exact identifier', notes: [] }];
    const { q, kinds, notes, said } = parse(query);
    if (!q.size) return [];
    const unknown = Math.log(1 + rows.length), scored = [];
    let total = 0;
    for (const [t, w] of q) total += (idf.has(t) ? idf.get(t) : unknown) * (w > 0.7 ? w : 1.4);  // 0.7 marks a guessed spelling
    for (const [id, w] of weights) {
      const hit = [...q.keys()].filter(t => w.has(t)), row = byId.get(id);
      if (!hit.length || row.subcategory === 'look' || !pass(row)) continue;
      const share = heard(id, hit), part = t => share.has(t) ? share.get(t) : 1;
      const coverage = hit.reduce((s, t) => s + idf.get(t) * q.get(t) * part(t), 0) / total;
      let score = hit.reduce((s, t) => s + idf.get(t) * q.get(t) * w.get(t) * part(t), 0) * norm.get(id) * (0.35 + coverage), phrase = null;
      for (const [words, text] of phrases.get(id))
        if (words.size && [...words].every(t => said.has(t)) && (words.size > 1 || q.size === 1) && (!phrase || words.size > phrase[0])) phrase = [words.size, text];
      if (phrase) score *= 1.25 + 0.2 * Math.min(phrase[0], 3);
      if (kinds.size) score *= kinds.has(row.type) ? 1.7 : 0.8;
      if (row.type === 'terminology' && !phrase && !kinds.size) score *= 0.75;
      if (row.status === 'archived' || row.status === 'deprecated') score *= 0.35;
      scored.push({ row, score, coverage, phrase, hit });
    }
    // An entry whose name is the whole query comes first. Its score stays the same.
    const top = scored.reduce((m, s) => Math.max(m, s.score), 0);
    const named = s => { const n = phrases.get(s.row.id)[0][0]; return n.size === said.size && [...n].every(t => said.has(t)) ? 0 : 1; };
    scored.sort((a, b) => named(a) - named(b) || b.score - a.score || (a.row.id < b.row.id ? -1 : 1));
    return scored.filter(s => s.score >= top * 0.3 && (s.coverage >= 0.2 || s.phrase)).slice(0, limit).map(s => ({
      row: s.row, score: s.score, notes, confidence: confidence(q.size, s.hit.length, s.coverage, s.phrase),
      why: s.phrase ? `Matches “${s.phrase[1]}”` : 'Matches ' + s.hit.join(', ') }));
  }
  // Everyday words in, ids of professional words out. The same rules as translate() in engine.py.
  let told = null;
  function translate(wish, use, most = 8) {
    if (!told) {
      const docs = new Map(), idf = new Map(), size = new Map(); let sum = 0;
      for (const r of rows) if (r.say || r.subcategory === 'look') {
        const c = new Map(); let n = 0;
        for (const f of ['name', 'aliases', 'summary', 'heard']) for (const t of tokens(asText(r[f]))) if (!stop.has(t)) { c.set(t, (c.get(t) || 0) + 1); n++; }
        docs.set(r.id, c); size.set(r.id, n); sum += n;
        for (const t of c.keys()) idf.set(t, (idf.get(t) || 0) + 1);
      }
      for (const [t, n] of idf) idf.set(t, Math.log(1 + (docs.size - n + 0.5) / (n + 0.5)));
      for (const [i, n] of size) size.set(i, 1.2 * (0.3 + 0.7 * n / (sum / docs.size)));
      told = { docs, idf, size };
    }
    wish = wish.split(/\s+/).filter(Boolean).join(' ').slice(0, 600);
    const { docs, idf, size } = told, said = [...new Set(tokens(wish))].filter(t => !stop.has(t)).sort(), meant = [];
    const total = said.reduce((s, t) => s + (idf.get(t) ?? Math.log(1 + docs.size)), 0);
    for (const [i, c] of docs) {
      const hit = said.filter(t => c.has(t)), score = hit.reduce((s, t) => s + idf.get(t) * c.get(t) * 2.2 / (c.get(t) + size.get(i)), 0);
      const share = hit.length ? hit.reduce((s, t) => s + idf.get(t), 0) / total : 0;
      const sure = score >= C.clear || score >= C.guess && share >= 0.6 || score >= C.guess / 2 && share > 0.99;
      if (sure || score >= C.guess) meant.push([+score.toFixed(6), i, sure]);
    }
    if (!meant.length) return null;
    meant.sort((a, b) => b[0] - a[0] || (a[1] < b[1] ? -1 : 1));
    const [top, best, sure] = meant[0], near = meant.filter(([s, i]) => s >= 0.75 * top && byId.get(i).say).slice(0, 4).map(m => m[1]);
    const lk = sure && meant.find(([s, i]) => s >= 0.9 * top && byId.get(i).subcategory === 'look'), look = lk ? byId.get(lk[1]) : null;
    const ids = sure ? [...new Set([...(near[0] === best ? [best] : []), ...(look ? look.items : [])])] : [];
    if (!ids.length && !near.length) return null;
    if (!use) {
      const at = p => { const m = new RegExp(p, 'i').exec(wish); return m ? m.index : Infinity; }, p = at(C.picture), b = at(C.build), first = byId.get((ids.length ? ids : near)[0]);
      use = p < b ? 'picture' : b < p ? 'build' : (look || first).category === 'creative' ? 'picture' : 'build';
      if (!first.say[use]) use = use === 'picture' ? 'build' : 'picture';
    }
    const words = ids.filter(i => byId.get(i).say[use]).slice(0, most);
    return { wish, sure: words.length > 0, use, look, ids, words, maybe: near.filter(i => !words.includes(i)).slice(0, 3) };
  }
  return { search, byId, parse, translate };
}
if (typeof module !== 'undefined') module.exports = tomoSearch;
