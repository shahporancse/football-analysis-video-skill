#!/usr/bin/env node
// The flat look. fav.py runs this for match files that have "scenes"; its --help lists the commands.
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { execFileSync, spawnSync, spawn } from 'node:child_process'; import { fileURLToPath, pathToFileURL } from 'node:url';
import { resolve, audioLength } from './lib/resolve.mjs';
const HERE = path.dirname(fileURLToPath(import.meta.url)), SKILL = path.dirname(HERE), HF = 'hyperframes@0.10.59', NPX = process.platform === 'win32' ? 'npx.cmd' : 'npx', NPM = process.platform === 'win32' ? 'npm.cmd' : 'npm';
const [cmd, file, ...rest] = process.argv.slice(2), opt = (k, d) => { const i = rest.indexOf('--' + k); return i < 0 ? d : rest[i + 1] ?? true; };
const die = (m) => { console.error(m); process.exit(1); };
const HELP = `Run this through fav.py. Directly: football.mjs <command> <match.json> [options]
  new <folder> | check | list | storyboard [--count 12] | still --at 12.5,20 | thumbnail | chapters | render [--quality draft|looks|delivery]
  --format 16:9|9:16|4:5|1:1   instead of the one in the file
  --out <folder> --name <name>  where the results go and what they are called (default: next to the match file, "match")
Needs Node 22+, ffmpeg and Chrome. Set CHROME_PATH if Chrome is not found.`;

function chrome() {
  const c = [process.env.CHROME_PATH, '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/snap/bin/chromium', '/opt/pw-browsers/chromium', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    ...[process.env.PROGRAMFILES, process.env['PROGRAMFILES(X86)'], process.env.LOCALAPPDATA].filter(Boolean).flatMap((p) => [path.join(p, 'Google/Chrome/Application/chrome.exe'), path.join(p, 'Microsoft/Edge/Application/msedge.exe')])];
  return c.find((p) => p && fs.existsSync(p)) || die('Chrome was not found. Install it or set CHROME_PATH.');
}
function pkg(name) {
  const cache = path.join(os.homedir(), '.cache', 'football-analysis'), at = path.join(cache, 'node_modules', name);
  if (!fs.existsSync(at)) { fs.mkdirSync(cache, { recursive: true }); if (!fs.existsSync(path.join(cache, 'package.json'))) fs.writeFileSync(path.join(cache, 'package.json'), '{"private":true}'); console.log(`fetching ${name}`); execFileSync(NPM, ['install', '--no-audit', '--no-fund', '--silent', name], { cwd: cache, stdio: 'inherit', shell: process.platform === 'win32' }); }
  return at;
}
function load() { if (!file || !fs.existsSync(file)) die(HELP); const r = resolve(file, opt('format')); r.warns.forEach((w) => console.log('  warning: ' + w)); if (r.errors.length) { r.errors.forEach((e) => console.error('  error: ' + e)); die(`${r.errors.length} error(s). Fix the match file and run again.`); } r.out = path.resolve(opt('out', r.dir)); r.name = opt('name', 'match'); fs.mkdirSync(r.out, { recursive: true }); return r; }
const at = (r, f) => path.join(r.out, f);
const clock = (t) => `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(Math.floor(t % 60)).padStart(2, '0')}`;

function build(r) {
  const out = at(r, 'build_' + r.name), put = (src, dst) => { fs.mkdirSync(path.dirname(path.join(out, dst)), { recursive: true }); fs.copyFileSync(src, path.join(out, dst)); return dst; };
  fs.mkdirSync(out, { recursive: true });
  const faces = [], stack = [];
  r.fonts.need.forEach(([name, ...subs], i) => {
    const dir = path.join(pkg('@fontsource/' + name), 'files'), fam = 'FA' + i; stack.push(fam);
    for (const w of [700, 900]) for (const s of subs) { const f = [w, 800, 700].map((q) => `${name}-${s}-${q}-normal.woff2`).find((q) => fs.existsSync(path.join(dir, q))); if (f) faces.push({ fam, w, f: put(path.join(dir, f), 'fonts/' + f), s }); }
  });
  // Latin faces come first for latin letters; each file only claims the characters it draws.
  const uni = { latin: 'U+0000-00FF,U+0131,U+0152-0153,U+2000-206F,U+20AC,U+2122,U+2212', 'latin-ext': 'U+0100-02BA,U+1E00-1E9F,U+1EF2-1EFF,U+20A0-20C0', vietnamese: 'U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304,U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB' };
  const css = faces.map((q) => `@font-face{font-family:'${q.fam}';src:url('${q.f}') format('woff2');font-weight:${q.w};${uni[q.s] ? `unicode-range:${uni[q.s]};` : ''}}`).join('\n');
  r.data.fontStack = stack.map((f) => `'${f}'`).join(',') + ',sans-serif';
  const imgs = {}; for (const c of r.credits) imgs[c.src] = put(path.join(r.dir, c.src), 'img/' + path.basename(c.src));
  put(path.join(SKILL, 'assets/engine.cjs'), 'engine.js'); put(path.join(pkg('gsap'), 'dist/gsap.min.js'), 'gsap.min.js');
  const A = [], total = r.data.total, tag = (id, f, t, d, tr, v, x = '') => A.push(`<audio id="${id}" class="clip" src="${f}" data-start="${t.toFixed(3)}" data-duration="${d.toFixed(3)}" data-track-index="${tr}" data-volume="${v}"${x}></audio>`);
  r.voice.forEach((v, i) => { if (v.audio) tag('voice' + i, put(path.join(r.dir, v.audio), 'audio/' + path.basename(v.audio)), v.start, v.dur, 2, 1); });
  const bed = (k, tr, vol) => { const q = r.M.audio?.[k]; if (!q) return;
    // Repeat a bed that is shorter than the film, so the sound never stops half-way.
    const to = `audio/${k}.m4a`; fs.mkdirSync(path.join(out, 'audio'), { recursive: true });
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-stream_loop', '-1', '-i', path.join(r.dir, q.file), '-t', String(total), '-vn', '-c:a', 'aac', '-b:a', '160k', path.join(out, to)]);
    tag(k, to, 0, total, tr, q.volume ?? vol, ' data-fade-in="1" data-fade-out="2"');
  };
  bed('music', 3, 0.13); bed('ambience', 4, 0.16);
  const lanes = []; [...r.sfx].sort((a, b) => a.t - b.t).forEach((s, i) => { const f = path.join(r.dir, s.file), d = Math.min(audioLength(f), total - s.t); if (d <= 0) return; let l = 0; while (lanes[l] > s.t) l++; lanes[l] = s.t + d; tag('sfx' + i, put(f, 'audio/' + path.basename(s.file)), s.t, d, 5 + l, s.vol); });
  fs.writeFileSync(path.join(out, 'data.js'), 'window.MATCH=' + JSON.stringify(r.data).replace(/</g, '\\u003c') + ';\nwindow.IMAGES=' + JSON.stringify(imgs) + ';\n');
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  fs.writeFileSync(path.join(out, 'index.html'), `<!doctype html>
<html lang="${esc(r.data.lang)}"><head><meta charset="utf-8"><title>${esc(r.M.title || 'Match analysis')}</title>
<script src="gsap.min.js"></script>
<style>${css}
*{margin:0;padding:0;box-sizing:border-box}html,body{width:${r.data.W}px;height:${r.data.H}px;overflow:hidden;background:#0b1220}canvas{position:absolute;inset:0;display:block}#warm{position:absolute;opacity:.001;pointer-events:none}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="${total}" data-width="${r.data.W}" data-height="${r.data.H}">
<canvas id="pitch" width="${r.data.W}" height="${r.data.H}"></canvas>
${A.join('\n')}
</div>
<script src="data.js"></script><script src="engine.js"></script>
<script>
const q = new URLSearchParams(location.search), clock = { v: 0 }; let film = null, at = Number(q.get('t') || 0);
// A setter runs on every seek, forwards or backwards, even when a renderer mutes callbacks.
Object.defineProperty(clock, 't', { get: () => clock.v, set: (v) => { clock.v = v; at = v; if (film) film.draw(v); } });
const ready = (async () => {
  const text = JSON.stringify(window.MATCH), fams = MATCH.fontStack.split(',').slice(0, -1);
  await Promise.all(fams.flatMap((f) => [700, 900].map((w) => document.fonts.load(w + ' 40px ' + f, text))));
  const images = {};
  await Promise.all(Object.entries(IMAGES).map(async ([k, src]) => { const im = new Image(); im.src = src; await im.decode(); images[k] = im; }));
  film = FA.create(document.getElementById('pitch'), MATCH, images); film.draw(at);
  window.__timelines = window.__timelines || {};
  const tl = gsap.timeline({ paused: true }); tl.fromTo(clock, { t: 0 }, { t: MATCH.total, duration: MATCH.total, ease: 'none', immediateRender: false }, 0); window.__timelines['main'] = tl;
})().catch((e) => { const p = document.createElement('pre'); p.id = 'failed'; p.textContent = String(e && e.stack || e); document.body.append(p); console.error(e); });
</script></body></html>`);
  fs.writeFileSync(path.join(out, 'credits.md'), ['# Credits', '', ...r.credits.map((c) => `- ${c.name}: ${c.credit}`), '', '## Match facts', '', ...Object.values(r.facts).map((f) => `- ${f.claim}: ${f.url}`)].join('\n') + '\n');
  return out;
}
/* One Chrome, driven over its DevTools socket (Node 22 has WebSocket built in): wait until the film is ready, then ask for frames. */
async function browser(r, out) {
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'fa-')), port = path.join(prof, 'DevToolsActivePort'), nap = (ms) => new Promise((ok) => setTimeout(ok, ms));
  const p = spawn(chrome(), ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--disable-background-networking', '--disable-component-update', '--allow-file-access-from-files', '--remote-debugging-port=0', `--user-data-dir=${prof}`, ...(process.getuid && process.getuid() === 0 ? ['--no-sandbox'] : []), 'about:blank'], { stdio: 'ignore' });
  const close = async () => { const gone = new Promise((ok) => p.once('exit', ok)); p.kill(); await Promise.race([gone, nap(3000)]); try { fs.rmSync(prof, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { /* the system clears its temp folder */ } };
  const fail = async (m) => { await close(); die(m); };
  for (let i = 0; !fs.existsSync(port) || !fs.readFileSync(port, 'utf8').includes('\n'); i++) { if (i > 150) await fail('Chrome did not start'); await nap(100); }
  const list = await (await fetch(`http://127.0.0.1:${fs.readFileSync(port, 'utf8').split('\n')[0]}/json`)).json(), ws = new WebSocket(list.find((t) => t.type === 'page').webSocketDebuggerUrl);
  await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; });
  let id = 0; const wait = new Map(); ws.onmessage = (m) => { const d = JSON.parse(m.data); if (wait.has(d.id)) { wait.get(d.id)(d); wait.delete(d.id); } };
  const send = (method, params = {}) => new Promise((ok, no) => { wait.set(++id, (d) => (d.error ? no(new Error(d.error.message)) : ok(d.result))); ws.send(JSON.stringify({ id, method, params })); });
  const run = async (expression) => { const q = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (q.exceptionDetails) await fail('the film failed: ' + (q.exceptionDetails.exception?.description || q.exceptionDetails.text)); return q.result.value; };
  await send('Emulation.setDeviceMetricsOverride', { width: r.data.W, height: r.data.H, deviceScaleFactor: 1, mobile: false }); await send('Page.enable'); await send('Page.navigate', { url: pathToFileURL(path.join(out, 'index.html')).href });
  for (let i = 0; !(await run('typeof ready !== "undefined"')); i++) { if (i > 100) await fail('the film page did not load'); await nap(100); }
  await run('ready'); const bad = await run('document.getElementById("failed")?.textContent || ""'); if (bad) await fail('the film did not load: ' + bad);
  const shoot = async (js, to, o) => { await run(js); const q = await send('Page.captureScreenshot', o); fs.writeFileSync(to, Buffer.from(q.data, 'base64')); };
  return { audit: () => run('film.audit()'), close, still: (t, to) => shoot(`film.draw(${Number(t)})`, to, { format: 'png' }), cover: (o, to, quality) => shoot(`film.cover(${JSON.stringify(o)})`, to, { format: 'jpeg', quality }) };
}
async function many(r, out, list) { const b = await browser(r, out); for (const [t, f] of list) await b.still(t, f); await b.close(); }

if (cmd === 'new') { if (!file) die(HELP); if (fs.existsSync(path.join(file, 'match.json'))) die('that folder already has a match.json'); fs.mkdirSync(file, { recursive: true }); fs.copyFileSync(path.join(SKILL, 'assets/template.json'), path.join(file, 'match.json')); console.log(`Created ${path.join(file, 'match.json')}`); }
else if (cmd === 'check') {
  const r = load(), out = build(r), est = r.voice.filter((v) => v.est).length;
  const b = await browser(r, out), L = await b.audit(); await b.close();
  L.forEach((q) => console.log(`  frame: ${q.issue} (from ${q.from}s, about ${q.seconds}s)`));
  console.log(`${r.data.total}s, ${r.data.scenes.length} scenes, ${r.warns.length} warning(s), ${L.length} frame issue(s)${est ? `, ${est} voice section(s) on estimated timing` : ''}`); if (L.length) process.exitCode = 2;
} else if (cmd === 'still') { const r = load(), out = build(r); const l = String(opt('at', '0')).split(',').map((t) => [t, path.join(opt('stills', r.out), `${r.name}_${t}.png`)]); await many(r, out, l); l.forEach((q) => console.log(q[1])); }
else if (cmd === 'storyboard') {
  const r = load(), out = build(r), n = Number(opt('count', 12)), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'fa-sb-')), S = r.data.scenes, pts = [];
  // Goals first, then each scene once everything is on screen, then the marked mistakes, then even spacing.
  S.forEach((s) => (s.beats || []).filter((b) => b.do === 'goal').forEach((b) => pts.push(s.start + b.t + 0.9))); S.forEach((s) => pts.push(s.start + s.dur - 0.45)); S.forEach((s) => (s.beats || []).filter((b) => b.do === 'mark' || b.do === 'zone').forEach((b) => pts.push(s.start + b.t + 0.7))); for (let i = 0; i < n * 2; i++) pts.push(r.data.total * (i + 0.5) / (n * 2));
    const pick = []; for (const q of pts) { const v = +Math.min(q, r.data.total - 0.1).toFixed(2); if (pick.length < Math.max(n, S.length) && !pick.some((o) => Math.abs(o - v) < 0.6)) pick.push(v); }
  const t = pick.sort((a, b) => a - b), l = t.map((q, i) => [q, path.join(tmp, String(i).padStart(3, '0') + '.png')]); await many(r, out, l);
  const cols = r.data.W > r.data.H ? 3 : 5, to = at(r, `storyboard_${r.name}.jpg`); execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', '1', '-i', path.join(tmp, '%03d.png'), '-vf', `scale=${r.data.W > r.data.H ? 760 : 420}:-2,tile=${cols}x${Math.ceil(l.length / cols)}:padding=10:color=white`, '-frames:v', '1', '-q:v', '3', to]); fs.rmSync(tmp, { recursive: true }); console.log(`${to}\nframes at ${t.join(', ')} s`);
} else if (cmd === 'render') {
  const r = load(), out = build(r), to = at(r, r.name + '.mp4'), raw = path.join(out, 'render.mp4'); if (r.voice.some((v) => v.audio && v.est)) die('A voice section has audio but no word timings. Add "words" first, or captions will drift.');
  const win = process.platform === 'win32', q = (s) => (win ? `"${s}"` : s); // cmd.exe splits paths with spaces
  const p = spawnSync(NPX, ['--yes', HF, 'render', q(out), '-o', q(raw), '-q', opt('quality', 'looks'), '--quiet'], { stdio: 'inherit', shell: win, env: { ...process.env, HYPERFRAMES_NO_TELEMETRY: '1', DO_NOT_TRACK: '1' } }); if (p.status !== 0) process.exit(p.status || 1);
  // The level YouTube plays at, the same as the stadium look.
  if (r.voice.some((v) => v.audio) || r.sfx.length || r.M.audio?.music || r.M.audio?.ambience) { execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', raw, '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', to]); fs.rmSync(raw); } else fs.renameSync(raw, to);
  const len = audioLength(to); if (Math.abs(len - r.data.total) > 0.3) die(`the file lasts ${len}s, expected ${r.data.total}s`); console.log(`${to} (${len.toFixed(1)}s)`);
} else if (cmd === 'list') {
  const r = load(); r.data.scenes.forEach((s) => console.log(`${clock(s.start)}  ${s.dur.toFixed(1).padStart(5)}s  ${s.type.padEnd(8)} ${s.id}${s.title ? '  ' + s.title : ''}`)); console.log(`total ${clock(r.data.total)}`);
} else if (cmd === 'times') {
  // For fav.py: when each scene starts and each word is said.
  const r = load(); console.log(JSON.stringify({ total: r.data.total, sections: r.data.scenes.map((s) => ({ name: s.id, title: [s.minute, s.title || s.id].filter(Boolean).join(' '), start: s.start, end: s.start + s.dur, pitch: s.type === 'play' })), goals: r.data.scenes.flatMap((s) => (s.beats || []).filter((b) => b.do === 'goal').map((b) => +(s.start + b.t).toFixed(2))), words: r.voice.flatMap((v) => v.words.map((w) => ({ t: +(v.start + w.start).toFixed(2), text: w.text }))) }));
} else if (cmd === 'chapters') {
  // YouTube wants the first at 0:00, at least three, each 10 seconds or longer.
  const r = load(), rows = []; for (const s of r.data.scenes) if (!rows.length || s.start - rows.at(-1)[0] >= 10) rows.push([rows.length ? s.start : 0, s.title || s.lines?.[0]?.text || (s.type === 'score' ? r.data.ui.fulltime : s.id)]);
  if (rows.length > 1 && r.data.total - rows.at(-1)[0] < 10) rows.pop(); if (rows.length < 3) die('fewer than three chapters of 10 seconds: leave them out'); rows.forEach(([t, s]) => console.log(`${clock(t)} ${s}`));
} else if (cmd === 'thumbnail') {
  const r = load(), all = r.M.thumbnail || {}; let list = [].concat(all[r.name] || (r.data.H > r.data.W ? all.short : all.long) || all.long || all.short || []);
  if (!list.length) {
    // Nothing chosen: use the moments the film itself marks, with the words written next to them.
    r.data.scenes.forEach((s) => (s.beats || []).filter((b) => b.do === 'mark' && b.text && b.text.split(/\s+/).length < 5).slice(0, 1).forEach((b) => { const w = b.text.split(/\s+/), n = Math.ceil(w.length / 2), goal = s.beats.find((q) => q.do === 'goal'); list.push({ at: s.start + b.t + 0.7, lines: w.length < 3 ? [b.text] : [w.slice(0, n).join(' '), w.slice(n).join(' ')], player: b.who || goal?.who, rank: b.who ? 0 : 1 }); }));
    list = list.sort((a, b) => a.rank - b.rank).slice(0, 3); if (!list.length) die(`match.json has no "thumbnail" and no scene marks a player. Add {"long": {"at": 12.5, "lines": ["TWO", "WORDS"], "player": "home.9"}}; "at" is seconds of film. See references/publishing.md`);
    console.log('note: no "thumbnail" in match.json, so these moments were picked automatically. Choose better words if you can.');
  }
  for (const o of list) {
    if (!o.lines?.length) die('a thumbnail needs "lines": one to three words');
    const [tm, id] = String(o.player || '').split('.'); if (o.player && !r.data.teams[tm]?.players[id]) die(`thumbnail player "${o.player}" is not in the match file; write it as home.9`);
    if (o.mood && !['shocked', 'worried', 'angry', 'happy'].includes(o.mood)) die(`thumbnail mood "${o.mood}": use shocked, worried, angry or happy`);
    const n = o.lines.join(' ').split(/\s+/).length; if (n > 4) console.log(`warning: ${n} words on a thumbnail; popular ones use one to three`);
  }
  fs.readdirSync(r.out).filter((f) => new RegExp(`^thumbnail_${r.name}(_\\d)?\\.jpg$`).test(f)).forEach((f) => fs.rmSync(at(r, f)));
  const out = build(r), b = await browser(r, out), made = []; for (const [i, o] of list.entries()) { const to = at(r, `thumbnail_${r.name}${list.length > 1 ? '_' + (i + 1) : ''}.jpg`); for (const q of [95, 88, 78]) { await b.cover(o, to, q); if (fs.statSync(to).size < 2e6) break; } made.push(to); } await b.close(); made.forEach((f) => console.log(f));
} else { console.log(HELP); if (cmd && cmd !== 'help') process.exitCode = 1; }
