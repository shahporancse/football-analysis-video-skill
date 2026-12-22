// match.json -> render data: every anchor becomes seconds, every mistake becomes a message.
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process'; import { createRequire } from 'node:module';
import { fontsFor, isRtl, noSpaces, UI_EN, base, nativeDigits } from './languages.mjs';
const FA = createRequire(import.meta.url)('../../assets/engine.cjs');
const TYPES = ['play', 'title', 'score', 'stats', 'players', 'quote'];
const DO = { move: ['who', 'to'], pass: ['to'], shot: ['to'], shape: ['team', 'shape'], camera: [], mark: [], zone: ['rect'], line: [], link: ['who'], freeze: [], goal: ['who', 'score'] };
const nfc = (s) => String(s).normalize('NFC');
const bare = (s) => nfc(s).toLowerCase().replace(/[\p{P}\p{S}]+/gu, '');
const strip = (s) => nfc(s).replace(/\[[^\]]*\]/g, ' ').replace(/\s+/g, ' ').trim();

export function audioLength(file) {
  return Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file], { encoding: 'utf8' }));
}
export function tokens(text, lang) {
  if (!noSpaces(lang)) return strip(text).split(' ').filter(Boolean);
  const out = [];
  for (const s of new Intl.Segmenter(lang, { granularity: 'word' }).segment(strip(text))) {
    if (!s.segment.trim()) continue;
    if (!s.isWordLike && out.length) out[out.length - 1] += s.segment; else out.push(s.segment);
  }
  return out;
}
// Accepts [{text,start,end}], {words:[...]} and speech-to-text exports with spacing or audio events.
function readWords(file) {
  const raw = JSON.parse(fs.readFileSync(file, 'utf8')), list = Array.isArray(raw) ? raw : raw.words;
  if (!Array.isArray(list)) throw new Error('no word list inside');
  return list.filter((w) => (!w.type || w.type === 'word') && !/^\[.*\]$/.test((w.text ?? w.word ?? '').trim()) && (w.text ?? w.word ?? '').trim())
    .map((w) => ({ text: nfc(w.text ?? w.word).trim(), start: w.start, end: w.end }));
}
function estimate(text, lang, dur) {
  const tk = tokens(text, lang), size = (w) => [...w].length + (noSpaces(lang) ? 0 : 1.5) + (/[.,!?;:।،؟。、！？]$/u.test(w) ? 4 : 0), sum = tk.reduce((a, w) => a + size(w), 0);
  const total = dur || sum / (noSpaces(lang) ? 6.5 : 14.5); let t = 0;
  return { dur: total, words: tk.map((w) => { const d = size(w) / sum * total, q = { text: w, start: t, end: t + d * 0.92 }; t += d; return q; }) };
}

export function resolve(file, format) {
  const dir = path.dirname(path.resolve(file)), errors = [], warns = [], E = (m) => errors.push(m), WN = (m) => warns.push(m);
  let M; try { M = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { return { errors: [`match file is not valid JSON: ${e.message}`], warns }; }
  const lang = M.language || 'en';
  try { new Intl.Locale(lang); } catch { E(`language "${lang}" is not a language code such as en, bn, es or ar`); return { errors, warns }; }

  /* teams */
  const teams = {};
  for (const k of ['home', 'away']) {
    const T = (M.teams || {})[k]; if (!T) { E(`teams.${k} is missing`); continue; }
    for (const f of ['name', 'short', 'color', 'keeper']) if (!T[f]) E(`teams.${k}.${f} is missing`);
    for (const f of ['color', 'keeper', 'shorts', 'socks', 'sleeve', 'numberColor']) if (T[f] && !/^#[0-9a-f]{6}$/i.test(T[f])) E(`teams.${k}.${f} must look like #c8102e`);
    const players = {}, order = [];
    for (const p of T.players || []) {
      const id = String(p.n);
      if (players[id]) E(`teams.${k}: two players wear number ${id} (${players[id].name}, ${p.name})`);
      if (!p.name) E(`teams.${k}: player ${id} has no name`);
      if (p.photo) {
        if (!fs.existsSync(path.join(dir, p.photo.src || ''))) E(`photo not found for ${p.name}: ${p.photo.src}`);
        if (!p.photo.focus) E(`photo of ${p.name} needs "focus": [x, y], the centre of the face from 0 to 1, or the head can be cut off`);
        if (!p.photo.credit) E(`photo of ${p.name} needs "credit" with author, licence and link`);
      }
      players[id] = p; order.push(id);
    }
    if (order.length < 11) WN(`teams.${k} lists ${order.length} players; formations need the starting 11, goalkeeper first`);
    teams[k] = { ...T, players, order };
  }
  if (errors.length) return { errors, warns, M };
  const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), near = (a, b) => Math.hypot(...rgb(a).map((v, i) => v - rgb(b)[i])) < 90;
  if (near(teams.home.color, teams.away.color)) E('the two team colours are too similar to tell apart; use a change kit');

  /* facts: each number on screen or in the script must trace back to a source */
  const facts = {}, known = new Set();
  const isNd = (cp) => /\p{Nd}/u.test(String.fromCodePoint(cp));
  const plain = (s) => nfc(s).replace(/\p{Nd}/gu, (c) => { const cp = c.codePointAt(0), low = cp % 16; return String(isNd(cp - low) ? low : low - 6); }); // any script's digits to 0-9
  const nums = (s) => plain(s).match(/\d+(?:[.,]\d+)?/g) || [];
  for (const f of M.facts || []) {
    if (!f.id || !f.claim) { E(`fact ${JSON.stringify(f.id || f)} needs "id" and "claim"`); continue; }
    if (!f.url) E(`fact "${f.id}" has no source "url"`);
    facts[f.id] = f; nums(f.claim).forEach((n) => known.add(n.replace(',', '.')));
  }
  (M.result || []).forEach((n) => known.add(String(n)));
  Object.values(teams).forEach((T) => T.order.forEach((n) => known.add(n)));
  const numbersOk = (s, where) => { const miss = nums(s).filter((n) => !known.has(n.replace(',', '.'))); if (miss.length) WN(`${where}: ${[...new Set(miss)].join(', ')} is not in any fact`); };
  const factOk = (o, where) => { if (!o.fact) E(`${where} needs "fact" (the id of its source)`); else [].concat(o.fact).forEach((id) => { if (!facts[id]) E(`${where} points to unknown fact "${id}"`); }); };

  /* interface words */
  const ui = { ...UI_EN, ...(M.ui || {}) };
  if (base(lang) !== 'en') for (const k of Object.keys(UI_EN)) if (!(M.ui || {})[k]) E(`ui.${k} is missing: translate "${UI_EN[k]}" into ${lang}`);

  /* voice sections become one clock */
  const gap = M.gap ?? 0.5, voice = {}, order = []; let clock = M.lead ?? 0.4;
  for (const v of M.voice || []) {
    if (!v.id || !v.text) { E('every voice section needs "id" and "text"'); continue; }
    if (voice[v.id]) E(`voice id "${v.id}" is used twice`);
    let dur = v.duration, words;
    const af = v.audio && path.join(dir, v.audio);
    if (af && !fs.existsSync(af)) E(`voice "${v.id}": audio not found: ${v.audio}`); else if (af) { try { dur = audioLength(af); } catch { E(`voice "${v.id}": cannot read ${v.audio} (is ffprobe installed?)`); } }
    if (v.words) { try { words = readWords(path.join(dir, v.words)); dur = dur || words[words.length - 1].end; } catch (e) { E(`voice "${v.id}": words file: ${e.message}`); } }
    if (af && !v.words) WN(`voice "${v.id}" has audio but no word timings; captions and actions use estimates and will drift`);
    const est = !words; if (!words) { const q = estimate(v.text, lang, dur); words = q.words; dur = q.dur; }
    numbersOk(strip(v.text), `voice "${v.id}"`);
    voice[v.id] = { ...v, start: clock, dur, words, est }; order.push(v.id); clock += dur + (v.pause ?? gap);
  }
  const total = +(clock - (order.length ? voice[order[order.length - 1]].pause ?? gap : 0) + (M.tail ?? 1.5)).toFixed(3);

  /* anchors: 2.5 | "word" | {word, nth, plus} | {beat, plus} */
  const find = (vid, a, where) => {
    const v = voice[vid]; if (!v) { E(`${where}: no voice section to look for "${a.word}" in`); return 0; }
    const want = bare(a.word); let k = 0;
    const seqs = v.words.map((w, i) => ({ w, s: bare(w.text), run: v.words.slice(i, i + 5).map((q) => bare(q.text)).join('') }));
    const exact = seqs.some((q) => q.s === want), hit = seqs.filter((q) => (exact ? q.s === want : q.s.includes(want) || (/\s/.test(a.word.trim()) || noSpaces(lang)) && q.run.startsWith(bare(a.word))));
    k = (a.nth || 1) - 1;
    if (!hit[k]) { E(`${where}: "${a.word}"${a.nth ? ` (number ${a.nth})` : ''} is not spoken in voice "${vid}". Spoken: ${v.words.map((w) => w.text).join(' ')}`); return v.start; }
    return v.start + hit[k].w.start + (a.plus || 0);
  };
  const scenes = [];
  (M.scenes || []).forEach((s, i) => {
    const where = `scene ${s.id || i + 1}`;
    if (!TYPES.includes(s.type)) return E(`${where}: type must be one of ${TYPES.join(', ')}`);
    const vid = s.voice; if (vid && !voice[vid]) return E(`${where}: unknown voice "${vid}"`);
    let start; if (s.from !== undefined) start = typeof s.from === 'number' ? s.from : find(vid, typeof s.from === 'string' ? { word: s.from } : s.from, where) - 0.15;
    else start = i === 0 ? 0 : vid ? Math.max(0, voice[vid].start - gap * 0.6) : NaN;
    if (Number.isNaN(start)) return E(`${where}: needs "voice" or "from"`);
    scenes.push({ ...s, id: s.id || `s${i + 1}`, start: i === 0 ? 0 : +start.toFixed(3), where });
  });
  scenes.forEach((s, i) => { s.dur = +((i + 1 < scenes.length ? scenes[i + 1].start : total) - s.start).toFixed(3); if (s.dur < 0.8) E(`${s.where}: lasts ${s.dur}s; scenes must follow the order of the narration`); });
  if (!scenes.length) E('no scenes');
  const when = (s, a, where, beats = {}) => {
    if (a === undefined) return 0; if (typeof a === 'number') return a; if (typeof a === 'string') return find(s.voice, { word: a }, where) - s.start;
    if (a.beat !== undefined) { const b = beats[a.beat]; if (!b) { E(`${where}: no earlier beat named "${a.beat}"`); return 0; } return b.t + (a.edge === 'start' ? 0 : b.dur ?? 0) + (a.plus || 0); }
    if (a.word !== undefined) return find(a.voice || s.voice, a, where) - s.start; E(`${where}: cannot read "at": ${JSON.stringify(a)}`); return 0;
  };
  const refOk = (r, where) => { const [tm, id] = String(r).split('.'); if (!teams[tm] || !teams[tm].players[id]) { const n = Object.entries(teams).flatMap(([k, T]) => T.order.map((q) => `${k}.${q} ${T.players[q].name}`)); E(`${where}: "${r}" is not a player. Write team.number, for example ${n[0]}`); return false; } return true; };
  const xyOk = (p, where) => { if (!Array.isArray(p) || p.length !== 2 || p.some((v) => typeof v !== 'number')) return E(`${where}: a position is [x, y] in metres`); if (p[0] < -3 || p[0] > 108 || p[1] < -3 || p[1] > 71) E(`${where}: [${p}] is outside the 105 x 68 pitch`); };
  const shapeOk = (q, where) => { if (q.shape && String(q.shape).split('-').reduce((a, b) => a + Number(b), 0) !== 10) E(`${where}: shape ${q.shape} does not add up to 10 outfield players`); };

  let run = [0, 0];
  for (const s of scenes) {
    const w = s.where;
    if (s.photo) { if (!fs.existsSync(path.join(dir, s.photo.src || ''))) E(`${w}: photo not found: ${s.photo.src}`); if (!s.photo.credit) E(`${w}: photo needs "credit"`); }
    if (s.type === 'title') { (s.lines || []).forEach((l) => { l.t = when(s, l.at, w); numbersOk(l.text, w); }); if (s.cta) s.cta.t = when(s, s.cta.at, w); }
    if (s.type === 'stats') { if (!s.rows?.length) E(`${w}: needs rows`); (s.rows || []).forEach((r) => { r.t = when(s, r.at, w); factOk(r, `${w}: row "${r.label}"`); for (const f of [].concat(r.fact || [])) if (facts[f]) for (const v of [r.home, r.away]) if (!nums(facts[f].claim).map((q) => Number(q.replace(',', '.'))).includes(Number(v))) E(`${w}: row "${r.label}" shows ${v}, but fact "${f}" says: ${facts[f].claim}`); }); }
    if (s.type === 'players') (s.cards || []).forEach((c) => { c.t = when(s, c.at, w); refOk(c.who, w); if (nums(c.text).length) factOk(c, `${w}: card for ${c.who}`); numbersOk(c.text, w); });
    if (s.type === 'quote') { factOk(s, w); s.t = when(s, s.at, w); if (!s.by) E(`${w}: quote needs "by"`); }
    if (s.type === 'score' && !M.result) E(`${w}: result is missing`);
    if (s.type !== 'play') continue;
    for (const [k, q] of Object.entries(s.setup || {})) { if (!teams[k]) { E(`${w}: setup has unknown team "${k}"`); continue; } shapeOk(q, w); (q.players || []).forEach((id) => refOk(`${k}.${id}`, w)); Object.entries(q.at || {}).forEach(([id, p]) => { refOk(`${k}.${id}`, w); xyOk(p, w); }); }
    if (typeof s.ball === 'string') refOk(s.ball, w); else if (s.ball) xyOk(s.ball, w);
    if (s.camera && typeof s.camera.on === 'string' && !['ball', 'pitch'].includes(s.camera.on)) refOk(s.camera.on, w);
    if (s.score) run = s.score;
    const by = {};
    s.beats = (s.beats || []).map((b, i) => {
      const bw = `${w}, beat ${i + 1} (${b.do})`; if (!DO[b.do]) { E(`${bw}: "do" must be one of ${Object.keys(DO).join(', ')}`); return null; }
      for (const f of DO[b.do]) if (b[f] === undefined) E(`${bw}: needs "${f}"`);
      const q = { ...b, t: +when(s, b.at, bw, by).toFixed(3) }; delete q.at;
      if (q.spot) { xyOk(q.spot, bw); q.at_ = q.spot; }
      if (['move', 'mark', 'goal'].includes(b.do) && b.who) refOk(b.who, bw); if (b.do === 'link') b.who?.forEach((r) => refOk(r, bw));
      if (b.do === 'mark' && !b.who && !b.spot) E(`${bw}: needs "who" or "spot"`);
      if (b.from && typeof b.from === 'string') refOk(b.from, bw);
      if (['pass', 'shot'].includes(b.do)) (typeof b.to === 'string' ? refOk(b.to, bw) : xyOk(b.to, bw)); if (b.do === 'move' && b.to) (Array.isArray(b.to[0]) ? b.to : [b.to]).forEach((p) => xyOk(p, bw));
      if (b.do === 'camera' && typeof b.on === 'string' && !['ball', 'pitch'].includes(b.on)) refOk(b.on, bw);
      if (b.do === 'shape') { if (!teams[b.team]) E(`${bw}: unknown team`); shapeOk(b, bw); }
      if (b.do === 'line' && b.x === undefined && !(b.from && b.to)) E(`${bw}: needs "x", or "from" and "to"`);
      if (q.t < -0.6 || q.t > s.dur) E(`${bw}: starts at ${q.t}s, outside its scene (0 to ${s.dur}s)`); q.t = Math.max(0, q.t);
      if (b.id) by[b.id] = q; if (b.do === 'goal') {
        const a = b.score, side = b.who.split('.')[0], d = [a[0] - run[0], a[1] - run[1]], team = b.own ? (side === 'home' ? 'away' : 'home') : side;
        if (d[0] + d[1] !== 1 || d[team === 'home' ? 0 : 1] !== 1) E(`${bw}: score goes from ${run.join('-')} to ${a.join('-')}, which does not match a goal by ${b.who}${b.own ? ' (own goal)' : ''}`); run = a; if (!s.minute) E(`${w}: a goal scene needs "minute"`);
      }
      return q;
    }).filter(Boolean);
    [s.title, ...s.beats.map((b) => b.text)].filter(Boolean).forEach((x) => numbersOk(x, w));
    if (errors.length) continue;
    /* football checks on the simulated play */
    const sim = FA.simulate(s, teams); sim.warnings.forEach((q) => E(`${w} at ${q.t.toFixed(1)}s: ${q.msg}`));
    for (const b of s.beats) { for (const r of ['who', 'from', 'to'].flatMap((k) => [].concat(b[k] ?? [])).filter((r) => typeof r === 'string')) if (!sim.tracks[r]) E(`${w}: ${r} is used in a beat but is not in setup`); }
    for (const [ref, k] of Object.entries(sim.tracks)) { let top = 0, at = 0; for (let t = 0; t < s.dur; t += 0.1) { const v = sim.speed(ref, t); if (v > top) { top = v; at = t; } } if (top > 10.5) WN(`${w}: ${ref} ${teams[ref.split('.')[0]].players[ref.split('.')[1]].name} moves at ${top.toFixed(0)} m/s around ${at.toFixed(1)}s (a sprint is 8 to 10); lengthen "dur" or shorten the run`); }
    for (const f of sim.flights) if (typeof f.to === 'string' && f.by && !f.setPiece && f.to.split('.')[0] === f.by.split('.')[0]) {
      const tm = f.to.split('.')[0], opp = tm === 'home' ? 'away' : 'home', dirn = sim.attackOf(tm) === 'right' ? 1 : -1, X = (r) => sim.pos(r, f.t0)[0] * dirn;
      const def = Object.keys(sim.tracks).filter((r) => r.startsWith(opp)).map(X).sort((a, b) => b - a); if (def.length < 2) continue;
      const rx = X(f.to), bx = sim.ballAt(f.t0)[0] * dirn; if (rx > def[1] + 0.3 && rx > bx && rx > 52.5 * dirn) WN(`${w} at ${f.t0.toFixed(1)}s: ${f.to} is ${(rx - def[1]).toFixed(1)} m offside when the pass is played; fix the positions, or set "setPiece": true for a corner or throw-in`);
    }
  }
  if (M.result && scenes.some((s) => (s.beats || []).some((b) => b.do === 'goal')) && run.join() !== M.result.join()) WN(`goals shown end at ${run.join('-')}, but the result is ${M.result.join('-')}`);

  /* captions: short groups, each word lit as it is spoken */
  const captions = [], join = noSpaces(lang) ? '' : ' ';
  if (M.captions !== false) for (const id of order) {
    const v = voice[id]; let g = [];
    const flush = () => { if (g.length) captions.push({ join, t0: v.start + g[0].start, t1: v.start + g[g.length - 1].end + 0.35, words: g.map((w) => ({ text: w.text, t: v.start + w.start })) }); g = []; };
    for (const w of v.words) { g.push(w); const len = [...g.map((q) => q.text).join(join)].length; if (g.length >= (noSpaces(lang) ? 7 : 4) || len > (noSpaces(lang) ? 13 : 21) || /[.!?।؟。！？,،、:;؛]$/u.test(w.text)) flush(); } flush();
  }
  captions.forEach((c, i) => { if (captions[i + 1]) c.t1 = Math.min(c.t1, captions[i + 1].t0); });

  /* sound effects follow the action */
  const sfx = [], S = (M.audio || {}).sfx || {}, cue = (k, t, vol) => { if (S[k]) sfx.push({ file: S[k], t: Math.max(0, +t.toFixed(3)), vol }); };
  scenes.forEach((s, i) => { if (i) cue('transition', s.start - 0.25, 0.4); (s.beats || []).forEach((b) => { if (b.do === 'goal') cue('goal', s.start + b.t - 0.1, 0.55); if (b.do === 'pass' && (b.height || 0) > 2 || b.do === 'shot') cue('kick', s.start + b.t, 0.5); if (b.do === 'mark') cue('mark', s.start + b.t, 0.35); }); (s.rows || s.cards || []).forEach((r) => cue('mark', s.start + r.t, 0.35)); });
  for (const f of [...new Set(sfx.map((q) => q.file)), M.audio?.music?.file, M.audio?.ambience?.file].filter(Boolean)) if (!fs.existsSync(path.join(dir, f))) E(`sound not found: ${f}`);

  const [W, H] = { '16:9': [1920, 1080], '9:16': [1080, 1920], '4:5': [1080, 1350], '1:1': [1080, 1080] }[format || M.format || '16:9'] || []; if (!W) E('format must be 16:9, 9:16, 4:5 or 1:1');
  const data = { W, H, lang, dir: isRtl(lang) ? 'rtl' : 'ltr', digitChars: M.digits === 'native' ? nativeDigits(lang) : null, ui, teams, scenes: scenes.map(({ where, ...s }) => s), captions, total, result: M.result, info: M.info, boards: M.boards || '', colors: M.colors, figureScale: M.figureScale, fullTime: M.fullTime || 90, thumbnail: M.thumbnail };
  const fonts = fontsFor(JSON.stringify(data), lang); if (fonts.unknown.length) E(`no font known for: ${fonts.unknown.join(' ')} (add its script in scripts/lib/languages.mjs)`);
  const credits = [...Object.values(teams).flatMap((T) => Object.values(T.players)), ...scenes].filter((q) => q.photo).map((q) => ({ name: q.name || q.id, src: q.photo.src, credit: q.photo.credit }));
  return { errors, warns, M, dir, data, fonts, voice: order.map((id) => voice[id]), sfx, credits, facts };
}
