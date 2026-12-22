/* Football analysis engine: a deterministic match renderer.
 * draw(t) paints the frame for second t and depends on nothing else, so any
 * renderer that can seek (HyperFrames, headless Chrome) gets the same picture.
 * The simulation half (FA.simulate) is pure and also runs in Node for checks. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.FA = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const LEN = 105, WID = 68, STEP = 0.05;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, u) => a + (b - a) * u;
  const smooth = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
  const easeOut = (u) => 1 - Math.pow(1 - clamp(u, 0, 1), 3);
  const back = (u) => { u = clamp(u, 0, 1) - 1; return 1 + 2.6 * u * u * u + 1.6 * u * u; };
  const run = (u) => 0.55 * u + 0.45 * smooth(u);
  const isRef = (v) => typeof v === 'string';

  function gauss(arr, sigma) {
    const r = Math.ceil(sigma * 2.5 / STEP), k = [], out = new Float64Array(arr.length);
    if (r < 1) return Float64Array.from(arr);
    let sum = 0;
    for (let i = -r; i <= r; i++) { const w = Math.exp(-0.5 * (i * STEP / sigma) ** 2); k.push(w); sum += w; }
    for (let i = 0; i < arr.length; i++) {
      let v = 0;
      for (let j = -r; j <= r; j++) v += arr[clamp(i + j, 0, arr.length - 1)] * k[j + r];
      out[i] = v / sum;
    }
    return out;
  }
  function sample(arr, t) {
    const f = clamp(t / STEP, 0, arr.length - 1), i = Math.floor(f), j = Math.min(i + 1, arr.length - 1);
    return lerp(arr[i], arr[j], f - i);
  }

  /* Formation -> ten outfield spots in metres. `attack` is the side the team plays towards. */
  function shapeSpots(spec, attack) {
    const rows = String(spec.shape).split('-').map(Number);
    const line = spec.line ?? 26, depth = spec.depth ?? 34, width = spec.width ?? 50, shift = spec.shift ?? 0;
    const spots = [];
    rows.forEach((n, r) => {
      const x = line + (rows.length === 1 ? 0 : depth * r / (rows.length - 1));
      const w = n === 1 ? 0 : width * (n === 2 ? 0.42 : n === 3 ? 0.72 : 1);
      for (let i = 0; i < n; i++) {
        // List players right to left as the team sees it: the right back is first.
        const off = n === 1 ? 0 : (i / (n - 1) - 0.5) * w;
        const wide = n > 2 && (i === 0 || i === n - 1) ? 2.5 : 0;
        spots.push([x + wide, 34 - off + shift]);
      }
    });
    const flip = attack === 'left';
    // Own goal on the left: the team's right is the near touchline (y = 68).
    return spots.map(([x, y]) => (flip ? [LEN - x, WID - y] : [x, y])).map(([x, y]) => [x, clamp(y, 2, 66)]);
  }
  function keeperSpot(spec, attack) {
    const x = spec.keeper ?? clamp((spec.line ?? 26) * 0.22, 3, 14);
    return attack === 'left' ? [LEN - x, 34] : [x, 34];
  }

  function simulate(scene, teams) {
    const n = Math.ceil(scene.dur / STEP) + 2;
    const P = {}, moves = {}, warnings = [];
    const attackOf = (tm) => tm === 'home' ? (scene.attack || 'right') : ((scene.attack || 'right') === 'right' ? 'left' : 'right');
    for (const tm of ['home', 'away']) {
      const s = (scene.setup || {})[tm];
      if (!s) continue;
      if (s.shape) {
        const order = s.players || teams[tm].order.slice(0, 11);
        const spots = [keeperSpot(s, attackOf(tm)), ...shapeSpots(s, attackOf(tm))];
        order.slice(0, spots.length).forEach((id, i) => { P[`${tm}.${id}`] = spots[i].slice(); });
      }
      for (const [id, xy] of Object.entries(s.at || {})) P[`${tm}.${id}`] = xy.slice();
    }
    const push = (ref, m) => (moves[ref] = moves[ref] || []).push(m);
    const beats = scene.beats || [];
    for (const b of beats) {
      if (b.do === 'move') push(b.who, { t: b.t, dur: b.dur ?? 1.2, path: Array.isArray(b.to[0]) ? b.to : [b.to] });
      if (b.do === 'shape') {
        const order = b.players || (((scene.setup || {})[b.team] || {}).players) || teams[b.team].order.slice(0, 11);
        const spots = [keeperSpot(b, attackOf(b.team)), ...shapeSpots(b, attackOf(b.team))];
        order.slice(0, spots.length).forEach((id, i) => push(`${b.team}.${id}`, { t: b.t, dur: b.dur ?? 1.6, path: [spots[i]], group: true }));
      }
    }
    const tracks = {};
    for (const [ref, p0] of Object.entries(P)) {
      const ms = (moves[ref] || []).sort((a, b) => a.t - b.t);
      const X = new Float64Array(n), Y = new Float64Array(n);
      let cur = p0.slice(), act = null, k = 0;
      for (let i = 0; i < n; i++) {
        const t = i * STEP;
        while (k < ms.length && ms[k].t <= t + 1e-9) {
          act = { ...ms[k], pts: [cur.slice(), ...ms[k].path] }; k++;
          act.seg = act.pts.slice(1).map((q, j) => Math.hypot(q[0] - act.pts[j][0], q[1] - act.pts[j][1]));
          act.len = act.seg.reduce((a, b) => a + b, 0) || 1e-6;
        }
        if (act) {
          let d = run(clamp((t - act.t) / act.dur, 0, 1)) * act.len, j = 0;
          while (j < act.seg.length - 1 && d > act.seg[j]) { d -= act.seg[j]; j++; }
          const u = act.seg[j] ? clamp(d / act.seg[j], 0, 1) : 1;
          cur = [lerp(act.pts[j][0], act.pts[j + 1][0], u), lerp(act.pts[j][1], act.pts[j + 1][1], u)];
        }
        X[i] = cur[0]; Y[i] = cur[1];
      }
      tracks[ref] = { X: gauss(X, 0.12), Y: gauss(Y, 0.12), scripted: ms.some((m) => !m.group) };
    }
    const pos = (ref, t) => { const k = tracks[ref]; return k ? [sample(k.X, t), sample(k.Y, t)] : [LEN / 2, WID / 2]; };
    const goalX = (ref) => (attackOf(ref.split('.')[0]) === 'right' ? LEN : 0);
    const holdPos = (ref, t) => {
      const a = pos(ref, t - 0.15), b = pos(ref, t + 0.15);
      let dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy);
      const gx = Math.sign(goalX(ref) - b[0]) || 1, w = clamp(d / 0.6, 0, 1);
      dx = d > 1e-6 ? lerp(gx, dx / d, w) : gx; dy = d > 1e-6 ? lerp(0.35, dy / d, w) : 0.35;
      const p = pos(ref, t);
      return [p[0] + dx * 0.75, p[1] + dy * 0.75, 0.12];
    };
    /* Ball: a chain of "held by" and "in flight" states. */
    const chain = [{ t: 0, hold: isRef(scene.ball) ? scene.ball : null, at: isRef(scene.ball) ? null : (scene.ball || null) }];
    const flights = [];
    for (const b of beats.filter((b) => b.do === 'pass' || b.do === 'shot').sort((a, b) => a.t - b.t)) {
      const last = chain[chain.length - 1];
      if (b.from && last.hold !== b.from) warnings.push({ t: b.t, msg: `${b.do} from ${b.from}, but the ball is with ${last.hold || 'nobody'} at that moment` });
      if (b.t < last.t - 1e-6) warnings.push({ t: b.t, msg: `${b.do} starts before the previous one arrives` });
      const f = { ...b, t0: b.t, t1: b.t + (b.dur ?? 0.8), by: b.from || last.hold };
      flights.push(f);
      chain.push({ t: f.t0, flight: f });
      chain.push({ t: f.t1, hold: isRef(b.to) ? b.to : null, at: isRef(b.to) ? null : [b.to[0], b.to[1], b.do === 'shot' ? 0.12 : 0.12] });
    }
    let F = [];
    function ballAt(t) {
      let c = chain[0];
      for (const s of chain) if (s.t <= t + 1e-9) c = s;
      if (c.flight) {
        const f = c.flight, i = flights.indexOf(f), A = F[i].A, B = F[i].B;
        const u = clamp((t - f.t0) / (f.t1 - f.t0), 0, 1), e = 1 - Math.pow(1 - u, 1.18);
        return [lerp(A[0], B[0], e), lerp(A[1], B[1], e), lerp(A[2], B[2], e) + 4 * (f.height ?? 0) * u * (1 - u)];
      }
      if (c.hold) return holdPos(c.hold, t);
      if (c.at) {
        const prev = flights.filter((f) => Math.abs(f.t1 - c.t) < 1e-6)[0];
        const z0 = prev && prev.z ? prev.z : 0.12, drop = Math.max(0.12, z0 - 5 * (t - c.t) ** 2);
        return [c.at[0], c.at[1], drop];
      }
      return null;
    }
    function solve() {
      F = [];
      for (const f of flights) {
        F.push(null);
        const i = F.length - 1;
        const A = ballBefore(f) || [LEN / 2, WID / 2, 0.12];
        const B = isRef(f.to) ? holdPos(f.to, f.t1) : [f.to[0], f.to[1], f.z ?? 0.12];
        if (f.header) A[2] = 1.9;
        F[i] = { A, B };
      }
    }
    function ballBefore(f) {
      let c = chain[0];
      for (const s of chain) { if (s.flight === f) break; c = s; }
      return c.hold ? holdPos(c.hold, f.t0) : (c.at ? [c.at[0], c.at[1], 0.12] : null);
    }
    solve();
    /* Players without their own run shuffle with the ball, the way a block does. */
    if (ballAt(0)) {
      const bx = new Float64Array(n), by = new Float64Array(n);
      for (let i = 0; i < n; i++) { const b = ballAt(i * STEP); bx[i] = b[0]; by[i] = b[1]; }
      const sx = gauss(bx, 0.9), sy = gauss(by, 0.9);
      Object.entries(tracks).forEach(([ref, k], idx) => {
        if (k.scripted) return;
        const own = ref.endsWith('.' + teams[ref.split('.')[0]].order[0]);
        const gx = own ? 0.03 : 0.13 + 0.02 * (idx % 3), gy = own ? 0.05 : 0.15;
        for (let i = 0; i < n; i++) {
          k.X[i] = clamp(k.X[i] + clamp((sx[i] - sx[0]) * gx, -7, 7), 0.6, LEN - 0.6);
          k.Y[i] = clamp(k.Y[i] + clamp((sy[i] - sy[0]) * gy, -6, 6) + (own ? 0 : 0.35 * Math.sin(i * STEP * 0.9 + idx * 1.7)), 0.6, WID - 0.6);
        }
      });
      solve();
    }
    for (const k of Object.values(tracks)) {
      k.D = new Float64Array(n);
      for (let i = 1; i < n; i++) k.D[i] = k.D[i - 1] + Math.hypot(k.X[i] - k.X[i - 1], k.Y[i] - k.Y[i - 1]);
    }
    const speed = (ref, t) => { const k = tracks[ref]; return k ? (sample(k.D, t + 0.1) - sample(k.D, t - 0.1)) / 0.2 : 0; };
    return { n, tracks, pos, speed, ballAt, flights, F: () => F, attackOf, warnings, dur: scene.dur };
  }

  /* ---------------------------------------------------------------- renderer */
  function create(canvas, D, images) {
    let ctx = canvas.getContext('2d'); const W = D.W, H = D.H, tall = H > W, feed = tall && H < W * 1.5, narrow = H >= W, U = Math.min(W, H) / 1080;
    const FONT = D.fontStack, rtl = D.dir === 'rtl', FOC = tall ? 1.05 * H : 1.5 * H;
    const col = Object.assign({ accent: '#ffd23f', mistake: '#ff3b3b', good: '#3ddc84', info: '#4cc9f0', panel: '#0c1322', ink: '#ffffff', grass: '#2f8f3a', grass2: '#37a043' }, D.colors || {});
    canvas.width = W; canvas.height = H;
    let boxes = [], scene = null, cam = null;

    const digits = (s) => (D.digitChars ? String(s).replace(/[0-9]/g, (c) => D.digitChars[c]) : String(s));
    const lum = (hex) => { const h = hex.replace('#', ''); const v = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((c) => c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
    const inkOn = (hex) => (lum(hex) > 0.36 ? '#0b1220' : '#ffffff');
    const rgba = (hex, a) => { const h = hex.replace('#', ''); return `rgba(${parseInt(h.slice(0, 2), 16)},${parseInt(h.slice(2, 4), 16)},${parseInt(h.slice(4, 6), 16)},${a})`; };
    const shade = (hex, k) => { const h = hex.replace('#', ''); return '#' + [0, 2, 4].map((i) => clamp(Math.round(parseInt(h.slice(i, i + 2), 16) * k), 0, 255).toString(16).padStart(2, '0')).join(''); };
    const font = (px, w = 700) => `${w} ${px}px ${FONT}`;
    const measure = (s, px, w) => { ctx.font = font(px, w); return ctx.measureText(s).width; };
    function text(s, x, y, px, o = {}) {
      s = o.ltr && rtl ? `\u202d${s}\u202c` : String(s); // Arabic digits would swap 2-1 into 1-2 without the override
      ctx.save(); ctx.font = font(px, o.w || 700); ctx.direction = rtl && !o.ltr ? 'rtl' : 'ltr'; // scores and minutes pass ltr: home is always on the left
      ctx.textAlign = o.align || 'center'; ctx.textBaseline = 'alphabetic';
      const w = ctx.measureText(s).width;
      if (o.stroke) { ctx.lineJoin = 'round'; ctx.lineWidth = o.stroke; ctx.strokeStyle = o.strokeColor || 'rgba(0,0,0,.85)'; ctx.strokeText(s, x, y); }
      ctx.fillStyle = o.color || col.ink; ctx.fillText(s, x, y);
      if (!o.quiet && ctx.globalAlpha > 0.5) {
        const m = ctx.getTransform(), al = ctx.textAlign;
        const lx = al === 'center' ? x - w / 2 : al === 'right' ? x - w : x;
        boxes.push({ s, x: m.a * lx + m.e, y: m.d * (y - px * 0.78) + m.f, w: w * m.a, h: px * 0.95 * m.d, px: px * m.d, kind: o.kind || 'panel' });
      }
      ctx.restore();
      return w;
    }
    const seg = typeof Intl !== 'undefined' && Intl.Segmenter ? new Intl.Segmenter(D.lang, { granularity: 'word' }) : null;
    function wrap(s, px, max, w) {
      const parts = seg ? [...seg.segment(s)].map((q) => q.segment) : s.split(/(\s+)/);
      const lines = []; let cur = '';
      for (const p of parts) {
        const punct = /^[\p{P}]+$/u.test(p);
        if (cur.trim() && !punct && measure((cur + p).trim(), px, w) > max) { lines.push(cur.trim()); cur = p.trimStart(); } else cur += p;
      }
      if (cur.trim()) lines.push(cur.trim());
      return lines;
    }
    /* Largest size at which the text fits the box: long words in any language never spill. */
    function fit(s, px, max, o = {}) {
      const rows = o.lines || 1; let size = px, L;
      for (; size > px * 0.4; size *= 0.94) {
        L = rows === 1 ? [String(s)] : wrap(String(s), size, max, o.w);
        if (L.length <= rows && L.every((q) => measure(q, size, o.w) <= max)) break;
      }
      return { size, lines: L };
    }
    function block(s, x, y, px, max, o = {}) {
      const f = fit(s, px, max, o), lh = f.size * (o.lh || 1.28);
      f.lines.forEach((q, i) => text(q, x, y + i * lh, f.size, o));
      return { h: f.lines.length * lh, size: f.size };
    }
    function rr(x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, Math.min(r, w / 2, h / 2)); }
    function alpha(a, fn) { if (a <= 0.004) return; ctx.save(); ctx.globalAlpha *= clamp(a, 0, 1); fn(); ctx.restore(); }

    /* ---- camera ---- */
    function setCam(c) {
      const el = c.tilt * Math.PI / 180, yw = c.yaw * Math.PI / 180, view = c.view * (tall ? 0.56 : 1), d = view * FOC / W;
      const o = [Math.sin(yw) * Math.cos(el), Math.cos(yw) * Math.cos(el), Math.sin(el)];
      const f = o.map((v) => -v), r = [Math.cos(yw), -Math.sin(yw), 0];
      const u = [f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0]];
      cam = { C: [c.x + o[0] * d, c.y + o[1] * d, o[2] * d], f, r, u, cy: H * (tall ? 0.47 : 0.53), d };
    }
    const toCam = (x, y, z) => { const a = x - cam.C[0], b = y - cam.C[1], c = z - cam.C[2]; return [a * cam.r[0] + b * cam.r[1] + c * cam.r[2], a * cam.u[0] + b * cam.u[1] + c * cam.u[2], a * cam.f[0] + b * cam.f[1] + c * cam.f[2]]; };
    const toScr = (q) => [W / 2 + FOC * q[0] / q[2], cam.cy - FOC * q[1] / q[2], FOC / q[2]];
    const proj = (x, y, z = 0) => { const q = toCam(x, y, z); return q[2] < 0.5 ? null : toScr(q); };
    function poly(pts, fill) {
      const q = pts.map((p) => toCam(p[0], p[1], p[2] || 0)), out = [], N = 0.6;
      q.forEach((a, i) => {
        const b = q[(i + 1) % q.length];
        if (a[2] >= N) out.push(a);
        if ((a[2] >= N) !== (b[2] >= N)) { const u = (N - a[2]) / (b[2] - a[2]); out.push([lerp(a[0], b[0], u), lerp(a[1], b[1], u), N]); }
      });
      if (out.length < 3) return;
      ctx.beginPath(); out.map(toScr).forEach((s, i) => (i ? ctx.lineTo(s[0], s[1]) : ctx.moveTo(s[0], s[1]))); ctx.closePath();
      if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    }
    function line3(pts, m, color, minPx = 1.4) {
      ctx.strokeStyle = color; ctx.lineCap = 'round';
      // Split long lines so that width follows the perspective along the whole line.
      pts = pts.flatMap((p, i) => { if (!i) return [p]; const o = pts[i - 1], n = Math.ceil(Math.hypot(p[0] - o[0], p[1] - o[1]) / 5) || 1; return Array.from({ length: n }, (_, j) => [0, 1, 2].map((k) => lerp(o[k] || 0, p[k] || 0, (j + 1) / n))); });
      for (let i = 1; i < pts.length; i++) {
        let a = toCam(...pts[i - 1], ...(pts[i - 1].length < 3 ? [0] : [])), b = toCam(...pts[i], ...(pts[i].length < 3 ? [0] : [])); const N = 0.6;
        if (a[2] < N && b[2] < N) continue;
        if (a[2] < N) { const u = (N - a[2]) / (b[2] - a[2]); a = a.map((v, k) => lerp(v, b[k], u)); }
        if (b[2] < N) { const u = (N - b[2]) / (a[2] - b[2]); b = b.map((v, k) => lerp(v, a[k], u)); }
        const p = toScr(a), q = toScr(b);
        ctx.lineWidth = Math.max(minPx * U, m * (p[2] + q[2]) / 2); ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]); ctx.stroke();
      }
    }
    const arc = (cx, cy, r, a0, a1, k = 40) => Array.from({ length: k + 1 }, (_, i) => { const a = lerp(a0, a1, i / k); return [cx + r * Math.cos(a), cy + r * Math.sin(a), 0]; });
    const PITCH = (() => {
      const a = Math.acos(5.5 / 9.15), out = [];
      out.push([[0, 0, 0], [LEN, 0, 0]], [[0, WID, 0], [52.5, WID, 0], [LEN, WID, 0]], [[0, 0, 0], [0, 34, 0], [0, WID, 0]], [[LEN, 0, 0], [LEN, 34, 0], [LEN, WID, 0]], [[52.5, 0, 0], [52.5, 34, 0], [52.5, WID, 0]]);
      out.push(arc(52.5, 34, 9.15, 0, Math.PI * 2, 72), arc(11, 34, 9.15, -a, a, 24), arc(94, 34, 9.15, Math.PI - a, Math.PI + a, 24));
      for (const [g, s] of [[0, 1], [LEN, -1]]) {
        out.push([[g, 13.84, 0], [g + s * 16.5, 13.84, 0], [g + s * 16.5, 54.16, 0], [g, 54.16, 0]], [[g, 24.84, 0], [g + s * 5.5, 24.84, 0], [g + s * 5.5, 43.16, 0], [g, 43.16, 0]]);
      }
      return out;
    })();
    let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const crowd = (() => {
      const pal = [D.teams.home.color, shade(D.teams.home.color, 0.62), '#d9dde6', '#20283a', '#39435a', '#8b93a7', D.teams.away.color].map((c) => ({ c, p: [] }));
      const w = [0.34, 0.5, 0.62, 0.74, 0.86, 0.95, 1.01];
      const add = (x, y, z) => { if (rnd() < 0.06) return; const k = rnd(); pal[w.findIndex((v) => k < v)].p.push([x, y, z, rnd() * 6.28]); };
      for (let r = 0; r < 26; r++) for (let x = -34; x < 139; x += 1.15) add(x + rnd() * 0.5, -8 - r * 1.05, 1.6 + r * 0.72);
      for (let r = 0; r < 20; r++) for (let y = -8; y < 84; y += 1.2) { add(-9 - r * 1.05, y + rnd() * 0.5, 1.6 + r * 0.72); add(LEN + 9 + r * 1.05, y + rnd() * 0.5, 1.6 + r * 0.72); }
      return pal;
    })();
    function stadium(t, cheer) {
      const g = ctx.createLinearGradient(0, 0, 0, H * 0.6); g.addColorStop(0, '#080c16'); g.addColorStop(1, '#141b2b');
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
      poly([[-60, -36, 21], [165, -36, 21], [165, -7, 1], [-60, -7, 1]], '#0f1626');
      poly([[-32, -36, 17], [-8, -8, 1], [-8, 110, 1], [-32, 110, 17]], '#0f1626'); poly([[LEN + 32, -36, 17], [LEN + 8, -8, 1], [LEN + 8, 110, 1], [LEN + 32, 110, 17]], '#0f1626');
      for (const { c, p } of crowd) {
        ctx.fillStyle = c; ctx.beginPath();
        for (const [x, y, z, ph] of p) {
          const s = proj(x, y, z + (cheer ? cheer * 0.55 * Math.abs(Math.sin(t * 7 + ph)) : 0));
          if (!s || s[0] < -9 || s[0] > W + 9 || s[1] < -9 || s[1] > H) continue;
          const k = s[2] * 0.62; ctx.rect(s[0] - k / 2, s[1] - k, k, k * 1.25);
        }
        ctx.fill();
      }
      ctx.fillStyle = 'rgba(6,9,18,.38)'; ctx.fillRect(0, 0, W, H);
      poly([[-8, -7.5], [LEN + 8, -7.5], [LEN + 8, 100], [-8, 100]], shade(col.grass, 0.86));
      const cols = [D.teams.home.color, '#111a2e', col.accent, '#111a2e'];
      const label = (D.boards || '').trim();
      for (let i = 0; i < 9; i++) {
        const x0 = -5 + i * 12.8, x1 = x0 + 12.8, c = cols[i % 4];
        poly([[x0, -5, 1.25], [x1, -5, 1.25], [x1, -5, 0], [x0, -5, 0]], c);
        const a = proj(x0 + 6.4, -5, 0.33), b = proj(x0 + 7.4, -5, 0.33);
        if (label && a && b && a[0] > -300 && a[0] < W + 300) {
          ctx.save(); ctx.transform(b[0] - a[0], b[1] - a[1], 0, a[2], a[0], a[1]); ctx.scale(0.01, 0.01);
          const f = fit(label, 78, 1160, { w: 900 }); text(label, 0, 0, f.size, { w: 900, color: inkOn(c), quiet: true }); ctx.restore();
        }
      }
      for (let i = 0; i < 20; i++) poly([[i * 5.25, -2.5], [i * 5.25 + 5.3, -2.5], [i * 5.25 + 5.3, 71], [i * 5.25, 71]], i % 2 ? col.grass : col.grass2);
      PITCH.forEach((p) => line3(p, 0.13, 'rgba(245,252,246,.92)'));
      for (const gx of [0, LEN]) {
        const s = gx ? 1 : -1, y0 = 30.34, y1 = 37.66, h = 2.44, dp = 2.1;
        const net = 'rgba(235,240,248,.34)';
        for (let i = 0; i <= 10; i++) { const y = lerp(y0, y1, i / 10); line3([[gx, y, h], [gx + s * dp * 0.5, y, h * 0.96], [gx + s * dp, y, 0]], 0.02, net, 0.8); }
        for (let i = 1; i <= 4; i++) { const u = i / 5; line3([[gx + s * dp * (1 - u * 0.5), y0, h * u * 0.96], [gx + s * dp * (1 - u * 0.5), y1, h * u * 0.96]], 0.02, net, 0.8); }
        line3([[gx, y0, 0], [gx, y0, h], [gx, y1, h], [gx, y1, 0]], 0.16, '#ffffff', 2.4);
      }
    }

    /* ---- players ---- */
    const FIG = D.figureScale || 1.5;
    function figure(ref, p, s, st) {
      const [tm, id] = ref.split('.'), T = D.teams[tm], pl = T.players[id], gk = T.order[0] === id;
      const shirt = gk ? T.keeper : T.color, shorts = gk ? shade(T.keeper, 0.7) : (T.shorts || T.color), sock = T.socks || shirt;
      const skin = pl.skin || '#c99a72', hair = pl.hair || '#2a1f1a', k = s * 1.85 * FIG / 100;
      ctx.save(); ctx.translate(p[0], p[1]); ctx.scale(k, k);
      ctx.fillStyle = 'rgba(0,0,0,.34)'; ctx.beginPath(); ctx.ellipse(0, 0, 21, 7, 0, 0, 7); ctx.fill();
      const amp = clamp(st.v / 6, 0, 1), sw = Math.sin(st.d * 2.1) * amp, bob = -Math.abs(Math.cos(st.d * 2.1)) * 3 * amp - (st.cheer ? Math.abs(Math.sin(st.t * 7)) * 9 : 0);
      ctx.translate(0, bob); ctx.rotate(clamp(st.vx * 0.016, -0.14, 0.14));
      ctx.lineJoin = 'round'; ctx.lineCap = 'round';
      const limb = (x0, y0, x1, y1, w, c) => { ctx.strokeStyle = '#0a0f1a'; ctx.lineWidth = w + 3.5; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); ctx.strokeStyle = c; ctx.lineWidth = w; ctx.stroke(); };
      for (const q of [-1, 1]) {
        const kx = q * 7 + q * sw * 8, lift = Math.max(0, q * sw) * 12;
        limb(q * 6, -36, kx, -20 - lift * 0.3, 8.5, skin); limb(kx, -19 - lift * 0.3, kx - q * sw * 3, -5 - lift, 8, sock);
        ctx.fillStyle = '#0a0f1a'; ctx.beginPath(); ctx.ellipse(kx - q * sw * 3 + 1.5 * Math.sign(st.vx || 1), -2 - lift, 6.5, 3.6, 0, 0, 7); ctx.fill();
      }
      ctx.fillStyle = shorts; ctx.strokeStyle = '#0a0f1a'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(-12, -47); ctx.lineTo(12, -47); ctx.lineTo(13.5, -31); ctx.lineTo(1.5, -31); ctx.lineTo(0, -37); ctx.lineTo(-1.5, -31); ctx.lineTo(-13.5, -31); ctx.closePath(); ctx.fill(); ctx.stroke();
      for (const q of [-1, 1]) {
        const up = st.cheer; const ex = q * (up ? 22 : 18), ey = up ? -84 : -56 + q * sw * 3, hx = q * (up ? 20 : 17) - (up ? 0 : sw * 9), hy = up ? -101 : -43 - Math.abs(sw) * 5;
        limb(ex, ey, hx, hy, 6, skin); limb(q * 12, -70, ex, ey, 8.5, T.sleeve && !gk ? T.sleeve : shirt);
      }
      ctx.fillStyle = shirt; ctx.strokeStyle = '#0a0f1a'; ctx.lineWidth = 2.2; ctx.beginPath(); ctx.moveTo(-15, -74); ctx.quadraticCurveTo(0, -80, 15, -74); ctx.lineTo(12.5, -46); ctx.lineTo(-12.5, -46); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.font = `900 19px ${FONT}`; ctx.textAlign = 'center'; ctx.fillStyle = T.numberColor && !gk ? T.numberColor : inkOn(shirt); ctx.fillText(String(pl.n), 0, -54);
      ctx.fillStyle = skin; ctx.strokeStyle = '#0a0f1a'; ctx.lineWidth = 2.2; ctx.beginPath(); ctx.ellipse(0, -87, 8.6, 9.8, 0, 0, 7); ctx.fill(); ctx.stroke();
      ctx.fillStyle = hair; ctx.beginPath(); ctx.ellipse(0, -90.5, 8.8, 7, 0, Math.PI, 0); ctx.quadraticCurveTo(0, -93, -8.8, -90.5); ctx.fill();
      ctx.restore();
    }
    const headOf = (x, y) => { const p = proj(x, y, 0); return p && { x: p[0], y: p[1] - p[2] * 1.85 * FIG * 0.99, foot: p[1], s: p[2] }; };

    /* ---- scene preparation: camera path, label layout ---- */
    const CAPY = feed ? H * 0.9 : tall ? H * 0.735 : H - 78 * U, CAPS = (tall ? 74 : 62) * U;
    const HUD = [{ x: 0, y: 0, w: W, h: (narrow ? 250 : 128) * U }, { x: W * (narrow ? 0.03 : 0.2), y: CAPY - CAPS * 1.15, w: W * (narrow ? 0.94 : 0.6), h: CAPS * 1.7 }];
    const overlap = (a, b, m = 0) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) + m) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) + m);
    const toneCol = (t) => ({ mistake: col.mistake, good: col.good, info: col.info, key: col.accent })[t || 'key'];
    const nameOf = (ref) => { const [tm, id] = ref.split('.'); return D.teams[tm].players[id].name; };
    function prepare(sc) {
      sc.sim = simulate(sc, D.teams);
      const n = sc.sim.n, X = new Float64Array(n), Y = new Float64Array(n), V = new Float64Array(n), A = new Float64Array(n), T = new Float64Array(n);
      const cams = [{ t: -1, on: 'ball', view: 58, yaw: 0, tilt: 33, ...(sc.camera || {}) }];
      (sc.beats || []).filter((b) => b.do === 'camera').forEach((b) => cams.push({ ...cams[cams.length - 1], ...b }));
      for (let i = 0; i < n; i++) {
        const t = i * STEP; let c = cams[0]; for (const q of cams) if (q.t <= t) c = q;
        let p = c.on === 'ball' ? (sc.sim.ballAt(t) || [LEN / 2, WID / 2]) : c.on === 'pitch' ? [LEN / 2, 36] : isRef(c.on) ? sc.sim.pos(c.on, t) : c.on;
        const g = (sc.beats || []).find((b) => b.do === 'goal' && t > b.t + 0.25);
        if (g && c.on === 'ball') { const q = sc.sim.pos(g.who, t); p = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]; } // keep the scorer in shot
        const half = c.view * (tall ? 0.28 : 0.5);
        X[i] = clamp(p[0], Math.min(52.5, half - 14), Math.max(52.5, LEN + 14 - half)); Y[i] = clamp(p[1], 12, 58); V[i] = c.view; A[i] = c.yaw; T[i] = c.tilt;
      }
      sc.path = { X: gauss(X, 0.5), Y: gauss(Y, 0.6), V: gauss(V, 0.55), A: gauss(A, 0.7), T: gauss(T, 0.7) };
      sc.marks = (sc.beats || []).filter((b) => b.do === 'mark').map((b, i) => ({ ...b, key: 'm' + i, t1: b.t + (b.dur ?? 2.2) }));
      const named = new Set(sc.names === 'all' ? Object.keys(sc.sim.tracks) : []);
      if (sc.names !== 'none' && sc.names !== 'all') {
        (sc.beats || []).filter((b) => b.do !== 'link').forEach((b) => ['who', 'from', 'to'].forEach((k) => [].concat(isRef(b[k]) || (Array.isArray(b[k]) && isRef(b[k][0])) ? b[k] : []).forEach((r) => named.add(r))));
        if (isRef(sc.ball)) named.add(sc.ball); (sc.show || []).forEach((r) => named.add(r));
      }
      sc.named = [...named].filter((r) => sc.sim.tracks[r]);
      (sc.beats || []).filter((b) => b.do === 'goal').forEach((b) => { b.box = bannerSpot(sc, b); });
      layout(sc);
    }
    /* The goal banner takes the corner that hides neither the scorer, the ball nor the goal. */
    const BW = 800 * U, BH = 250 * U;
    function bannerSpot(sc, g) {
      const end = Math.min(sc.dur, g.t + (g.dur ?? 2.4)), top = HUD[0].h + 20 * U, low = HUD[1].y - BH - 6 * U;
      const xs = tall ? [(W - BW) / 2] : [50 * U, W - BW - 50 * U], ys = tall ? [top + 110 * U, low] : [top, low];
      return xs.flatMap((x) => ys.map((y) => ({ x, y, w: BW, h: BH }))).map((b, i) => {
        let bad = i * 0.01;
        for (let t = g.t; t < end; t += 0.2) { camAt(sc, t); const p = sc.sim.pos(g.who, t), h = headOf(p[0], p[1]), q = sc.sim.ballAt(t), s = q && proj(...q);
          if (h && overlap(b, { x: h.x - 50 * U, y: h.y - 60 * U, w: 100 * U, h: h.foot - h.y + 70 * U })) bad += 3; if (s && s[0] > b.x && s[0] < b.x + b.w && s[1] > b.y && s[1] < b.y + b.h) bad += 2; }
        return { b, bad };
      }).sort((a, b) => a.bad - b.bad)[0].b;
    }
    function camAt(sc, lt) {
      const p = sc.path, k = 1 - 0.05 * clamp(lt / sc.dur, 0, 1);
      setCam({ x: sample(p.X, lt), y: sample(p.Y, lt), view: sample(p.V, lt) * k, yaw: sample(p.A, lt), tilt: sample(p.T, lt) });
    }
    const NAMEPX = (tall ? 31 : 27) * U, MARKPX = (tall ? 40 : 38) * U;
    function labelSize(it) {
      const nm = it.ref ? nameOf(it.ref) : '';
      if (it.mark) {
        const f = fit(it.mark.text, MARKPX, W * (tall ? 0.6 : 0.3), { w: 700, lines: 2 });
        const nw = nm ? measure(nm, NAMEPX, 700) : 0, tw = Math.max(...f.lines.map((q) => measure(q, f.size, 700)));
        return { f, nm, w: Math.max(tw, nw) + 34 * U, h: f.lines.length * f.size * 1.25 + (nm ? NAMEPX * 1.35 : 0) + 18 * U };
      }
      return { nm, w: measure(nm, NAMEPX, 700) + 20 * U, h: NAMEPX * 1.42 };
    }
    /* Labels pick free space 10 times a second and hold their slot, so they never cover each other. */
    function layout(sc) {
      const dt = 0.1, n = Math.ceil(sc.dur / dt) + 1, S = {}; const prev = {};
      sc.lab = { dt, S };
      const put = (key, i, v) => { (S[key] = S[key] || new Array(n).fill(null))[i] = v; };
      for (let i = 0; i < n; i++) {
        const t = Math.min(i * dt, sc.dur); camAt(sc, t);
        const marks = sc.marks.filter((m) => m.text && t >= m.t - 0.1 && t < m.t1), items = [];
        const marked = new Set(marks.map((m) => m.who).filter(Boolean));
        marks.forEach((m) => items.push({ key: m.key, ref: m.who, mark: m, at: m.at_ }));
        const bl = sc.sim.ballAt(t);
        sc.named.filter((r) => !marked.has(r)).map((r) => { const p = sc.sim.pos(r, t); return { key: r, ref: r, d: bl ? Math.hypot(p[0] - bl[0], p[1] - bl[1]) : 0 }; }).sort((a, b) => a.d - b.d).forEach((q) => items.push(q));
        const placed = [];
        const heads = sc.named.map((r) => { const h = headOf(...sc.sim.pos(r, t)); return h && { r, x: h.x - 0.45 * h.s * FIG, y: h.y, w: 0.9 * h.s * FIG, h: (h.foot - h.y) * 0.75 }; }).filter(Boolean);
        const zt = (sc.beats || []).filter((b) => (b.do === 'zone' || b.do === 'line') && b.text && t >= b.t && t < b.t + (b.dur ?? 2.5)).map(groundLabelBox).filter(Boolean);
        (sc.beats || []).filter((b) => b.do === 'goal' && t >= b.t - 0.2 && t < b.t + (b.dur ?? 2.4)).forEach((b) => zt.push(b.box));
        for (const it of items) {
          const p = it.ref ? sc.sim.pos(it.ref, t) : it.mark.at_, h = p && headOf(p[0], p[1]);
          if (!h || h.x < -40 || h.x > W + 40 || h.foot < 0 || h.y > H + 20) { put(it.key, i, { hide: true }); continue; }
          const z = labelSize(it), g = 9 * U, bw = (h.foot - h.y) * 0.24;
          const c = [[-z.w / 2, -z.h - g], [bw, -z.h * 0.5], [-bw - z.w, -z.h * 0.5], [-z.w / 2, h.foot - h.y + g * 1.6], [bw * 0.4, -z.h - g * 3], [-z.w - bw * 0.4, -z.h - g * 3], [-z.w / 2, -z.h * 2.1 - g * 2]];
          if (it.mark) for (const k of [1.6, 2.6, 3.8]) c.push([-z.w / 2, -z.h * k - g * 4], [g * 6, -z.h * k], [-z.w - g * 6, -z.h * k], [g * 6, (h.foot - h.y) + z.h * (k - 1.3)], [-z.w - g * 6, (h.foot - h.y) + z.h * (k - 1.3)]);
          let best = null;
          c.forEach(([dx, dy], k) => {
            let b = { x: h.x + dx, y: h.y + dy, w: z.w, h: z.h };
            const cx = clamp(b.x, 16 * U, W - 16 * U - b.w); b.x = cx;
            let hard = 0; for (const q of [...placed, ...HUD, ...zt]) hard += overlap(b, q, 5 * U);
            if (b.y < 0 || b.y + b.h > H) hard += z.w * z.h;
            let soft = 0; for (const q of heads) if (q.r !== it.ref) soft += overlap(b, q) / (q.w * q.h + 1);
            const cost = hard * 50 / (z.w * z.h) + soft * 2.2 + k * 0.22 + (prev[it.key] !== undefined && prev[it.key] !== k ? 1.6 : 0);
            if (!best || cost < best.cost) best = { cost, k, b, hard };
          });
          const tooMuch = best.hard > z.w * z.h * 0.02;
          if (tooMuch && !it.mark) { put(it.key, i, { hide: true }); continue; }
          prev[it.key] = best.k; placed.push(best.b); put(it.key, i, { dx: best.b.x - h.x, dy: best.b.y - h.y, z });
        }
      }
    }
    function labelAt(sc, key, t) {
      const a = sc.lab.S[key]; if (!a) return null;
      let dx = 0, dy = 0, w = 0, vis = 0, z = null; const c = Math.round(t / sc.lab.dt);
      const now = a[clamp(c, 0, a.length - 1)];
      for (let j = -2; j <= 2; j++) { const v = a[c + j]; if (v && !v.hide) { dx += v.dx; dy += v.dy; w++; z = z || v.z; } vis += v && !v.hide ? 1 : 0; }
      if (!w || !now || now.hide) return null;
      return { dx: dx / w, dy: dy / w, z: now.z, a: smooth(vis / 4) };
    }

    /* ---- ground graphics ---- */
    function groundLabelBox(b) {
      const at = b.do === 'zone' ? [(b.rect[0] + b.rect[2]) / 2, (b.rect[1] + b.rect[3]) / 2] : (b.labelAt || [b.from ? (b.from[0] + b.to[0]) / 2 : b.x, b.from ? (b.from[1] + b.to[1]) / 2 : 6]);
      const p = proj(at[0], at[1]); if (!p) return null;
      const f = fit(b.text, 42 * U, W * 0.36, { w: 700, lines: 2 }), w = Math.max(...f.lines.map((q) => measure(q, f.size, 700))) + 24 * U, h = f.size * 1.3 * f.lines.length;
      return { x: clamp(p[0] - w / 2, 14 * U, W - w - 14 * U), y: clamp(p[1] - h / 2, HUD[0].h + 8 * U, HUD[1].y - h - 8 * U), w, h, f };
    }
    function ground(sc, t) {
      for (const b of sc.beats || []) {
        const dur = b.dur ?? 2.5, a = Math.min(smooth((t - b.t) / 0.3), smooth((b.t + dur - t) / 0.3)); if (t < b.t || t > b.t + dur) continue;
        const c = toneCol(b.tone);
        if (b.do === 'zone') alpha(a, () => { const [x0, y0, x1, y1] = b.rect; poly([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], rgba(c, 0.27)); line3([[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]], 0.16, rgba(c, 0.9), 2.5); });
        if (b.do === 'line') alpha(a, () => { const A = b.from || [b.x, 0], B = b.to || [b.x, WID], u = easeOut((t - b.t) / 0.5); line3([A, [lerp(A[0], B[0], u), lerp(A[1], B[1], u)]], 0.3, c, 4); });
        if (b.do === 'link') alpha(a, () => line3(b.who.map((r) => sc.sim.pos(r, t)), 0.24, c, 4));
      }
      const F = sc.sim.F();
      sc.sim.flights.forEach((f, i) => {
        const keep = f.keep ?? 1.4, a = smooth((f.t1 + keep - t) / 0.4); if (t < f.t0 || a <= 0) return;
        const u = clamp((t - f.t0) / (f.t1 - f.t0), 0, 1), { A, B } = F[i], c = f.do === 'shot' ? col.accent : (f.tone ? toneCol(f.tone) : '#ffffff'), pts = [], sh = [];
        const N = 26; for (let k = 0; k <= N; k++) { const v = u * k / N, e = 1 - Math.pow(1 - v, 1.18); const z = lerp(A[2], B[2], e) + 4 * (f.height ?? 0) * v * (1 - v); pts.push([lerp(A[0], B[0], e), lerp(A[1], B[1], e), Math.max(0.05, z - 0.1)]); sh.push([lerp(A[0], B[0], e), lerp(A[1], B[1], e), 0]); }
        alpha(a, () => { if (f.height) line3(sh, 0.12, 'rgba(0,0,0,.28)', 2); line3(pts, 0.24, rgba(c, 0.92), 4.5); });
      });
      for (const b of sc.beats || []) if (b.do === 'move' && b.trail) {
        const t1 = b.t + (b.dur ?? 1.2), a = smooth((t1 + 1.2 - t) / 0.4); if (t < b.t || a <= 0) continue;
        const e = Math.min(t, t1), pts = []; for (let q = b.t; q < e; q += 0.06) pts.push(sc.sim.pos(b.who, q)); pts.push(sc.sim.pos(b.who, e));
        alpha(a, () => { for (let k = 1; k < pts.length; k++) if (k % 4 < 2) line3([pts[k - 1], pts[k]], 0.22, col.info, 4); });
      }
      for (const m of sc.marks) {
        if (t < m.t || t > m.t1) continue; const p = m.who ? sc.sim.pos(m.who, t) : m.at_, c = toneCol(m.tone), a = Math.min(smooth((t - m.t) / 0.25), smooth((m.t1 - t) / 0.25));
        alpha(a, () => { const r = 1.5 + 0.18 * Math.sin((t - m.t) * 6); poly(arc(p[0], p[1], r, 0, 6.2832, 36), rgba(c, 0.3)); line3(arc(p[0], p[1], r, 0, 6.2832, 36), 0.16, c, 3.5); const r2 = 1.5 + 2 * ((t - m.t) % 1.1) / 1.1; ctx.globalAlpha *= 1 - (r2 - 1.5) / 2; line3(arc(p[0], p[1], r2, 0, 6.2832, 36), 0.1, c, 2); });
      }
    }
    function ballDraw(b) {
      const g = proj(b[0], b[1], 0), p = proj(b[0], b[1], b[2]); if (!g || !p) return;
      const r = Math.max(6 * U, p[2] * 0.24);
      ctx.fillStyle = 'rgba(0,0,0,.35)'; ctx.beginPath(); ctx.ellipse(g[0], g[1], r, r * 0.4, 0, 0, 7); ctx.fill();
      ctx.fillStyle = '#fff'; ctx.strokeStyle = '#0a0f1a'; ctx.lineWidth = Math.max(1.5, r * 0.2); ctx.beginPath(); ctx.arc(p[0], p[1] - r * 0.4, r, 0, 7); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#0a0f1a'; ctx.beginPath(); ctx.arc(p[0], p[1] - r * 0.4, r * 0.34, 0, 7); ctx.fill();
    }
    function labels(sc, t) {
      const names = sc.named.filter((r) => !sc.marks.some((m) => m.text && m.who === r && t >= m.t - 0.1 && t < m.t1));
      const drawName = (z, x, y, c) => { rr(x, y, z.w, z.h, 7 * U); ctx.fillStyle = 'rgba(8,12,24,.86)'; ctx.fill(); ctx.fillStyle = c; ctx.fillRect(rtl ? x + z.w - 5 * U : x, y, 5 * U, z.h); text(z.nm, x + z.w / 2 + (rtl ? -2 : 2) * U, y + z.h * 0.71, NAMEPX, { kind: 'label' }); };
      for (const r of names) {
        const L = labelAt(sc, r, t), h = headOf(...sc.sim.pos(r, t)); if (!L || !h) continue;
        alpha(L.a, () => drawName(L.z, h.x + L.dx, h.y + L.dy, D.teams[r.split('.')[0]].color));
      }
      for (const m of sc.marks) {
        if (!m.text || t < m.t || t >= m.t1) continue; const p = m.who ? sc.sim.pos(m.who, t) : m.at_, h = headOf(p[0], p[1]), L = labelAt(sc, m.key, t); if (!h || !L) continue;
        const c = toneCol(m.tone), z = L.z, x = h.x + L.dx, y = h.y + L.dy, a = Math.min(smooth((t - m.t) / 0.2), smooth((m.t1 - t) / 0.2));
        alpha(a, () => {
          const ax = clamp(h.x, x + 10 * U, x + z.w - 10 * U), ay = y + z.h < h.y ? y + z.h : y > h.y ? y : h.y;
          ctx.strokeStyle = c; ctx.lineWidth = 4 * U; ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(h.x, clamp(ay, h.y, h.foot)); ctx.stroke();
          rr(x, y, z.w, z.h, 9 * U); ctx.fillStyle = c; ctx.fill();
          let ty = y + 9 * U;
          if (z.nm) { text(z.nm, x + z.w / 2, ty + NAMEPX * 0.95, NAMEPX, { color: inkOn(c), kind: 'label' }); ty += NAMEPX * 1.35; }
          z.f.lines.forEach((q, i) => text(q, x + z.w / 2, ty + z.f.size * (0.95 + i * 1.25), z.f.size, { w: 700, color: inkOn(c), kind: 'label' }));
        });
      }
      for (const b of sc.beats || []) if ((b.do === 'zone' || b.do === 'line') && b.text && t >= b.t && t < b.t + (b.dur ?? 2.5)) {
        const q = groundLabelBox(b); if (!q) continue; const a = Math.min(smooth((t - b.t) / 0.3), smooth((b.t + (b.dur ?? 2.5) - t) / 0.3));
        alpha(a, () => { rr(q.x, q.y, q.w, q.h, 8 * U); ctx.fillStyle = 'rgba(8,12,24,.8)'; ctx.fill(); q.f.lines.forEach((s, i) => text(s, q.x + q.w / 2, q.y + q.f.size * (1 + i * 1.3), q.f.size, { color: toneCol(b.tone), kind: 'label' })); });
      }
    }

    /* ---- HUD ---- */
    function photo(ph, x, y, w, h, r) {
      const im = images[ph.src]; rr(x, y, w, h, r); ctx.save(); ctx.clip();
      if (im) { const z = ph.zoom || 1, k = Math.max(w / im.width, h / im.height) * z, [fx, fy] = ph.focus || [0.5, 0.25]; const dw = im.width * k, dh = im.height * k; ctx.drawImage(im, clamp(x + w / 2 - fx * dw, x + w - dw, x), clamp(y + h / 2 - fy * dh, y + h - dh, y), dw, dh); }
      else { ctx.fillStyle = '#1b2742'; ctx.fillRect(x, y, w, h); }
      ctx.restore();
    }
    function portrait(ref, x, y, w, h, r) {
      const [tm, id] = ref.split('.'), T = D.teams[tm], pl = T.players[id];
      if (pl.photo && images[pl.photo.src]) return photo(pl.photo, x, y, w, h, r);
      rr(x, y, w, h, r); ctx.save(); ctx.clip(); const g = ctx.createLinearGradient(x, y, x, y + h); g.addColorStop(0, shade(col.grass, 0.75)); g.addColorStop(1, shade(col.grass, 0.45)); ctx.fillStyle = g; ctx.fillRect(x, y, w, h);
      figure(ref, [x + w / 2, y + h * 1.32], h * 1.18 / (1.85 * FIG), { v: 0, vx: 0, d: 0, t: 0 }); ctx.restore();
    }
    const goalsAll = []; let sc0 = [0, 0];
    D.scenes.forEach((s) => { s.score0 = s.score || sc0; sc0 = s.score0; (s.beats || []).filter((b) => b.do === 'goal').forEach((b) => { goalsAll.push({ sc: s, at: s.start + b.t, minute: s.minute, team: b.who.split('.')[0], own: b.own, score: b.score }); sc0 = b.score; }); });
    const minuteNum = (m) => { const q = String(m || '').replace(/[^\d+]/g, '').split('+').map(Number); return clamp((q[0] || 0) + Math.min(q[1] || 0, 4) * 0.5, 0, D.fullTime || 90); };
    function hud(sc, T) {
      const sNow = goalsAll.filter((g) => g.sc === sc && g.at <= T).reduce((_, g) => g.score, sc.score0);
      const px = 40 * U, h = 66 * U, y = 34 * U, pad = 20 * U; let x = 40 * U;
      const cell = (s, bg, w) => { ctx.fillStyle = bg; ctx.fillRect(x, y, w, h); text(s, x + w / 2, y + h * 0.7, px, { w: 900, ltr: true, color: inkOn(bg.length === 7 ? bg : '#000000') }); x += w; };
      const A = D.teams.home, B = D.teams.away;
      cell(A.short, A.color, measure(A.short, px, 900) + pad * 2); cell(digits(`${sNow[0]}–${sNow[1]}`), col.panel, 118 * U); cell(B.short, B.color, measure(B.short, px, 900) + pad * 2);
      if (sc.minute) { const s = digits(sc.minute), w = measure(s, px * 0.9, 700) + pad * 2; ctx.fillStyle = 'rgba(12,19,34,.88)'; ctx.fillRect(x, y, w, h); text(s, x + w / 2, y + h * 0.69, px * 0.9, { ltr: true, color: col.accent }); x += w; }
      if (goalsAll.length) {
        const x0 = narrow ? 40 * U : W - 660 * U, w = narrow ? W - 80 * U : 620 * U, yy = narrow ? 128 * U : y, hh = 66 * U, a = x0 + 34 * U, b = x0 + w - 34 * U, my = yy + hh * 0.5;
        rr(x0, yy, w, hh, 10 * U); ctx.fillStyle = 'rgba(12,19,34,.82)'; ctx.fill(); ctx.strokeStyle = 'rgba(255,255,255,.4)'; ctx.lineWidth = 3 * U; ctx.beginPath(); ctx.moveTo(a, my); ctx.lineTo(b, my); ctx.stroke();
        ctx.beginPath(); ctx.moveTo((a + b) / 2, my - 10 * U); ctx.lineTo((a + b) / 2, my + 10 * U); ctx.stroke();
        const now = sc.minute ? lerp(a, b, minuteNum(sc.minute) / (D.fullTime || 90)) : null;
        goalsAll.forEach((g) => { const done = g.at <= T, q = lerp(a, b, minuteNum(g.minute) / (D.fullTime || 90)); ctx.beginPath(); ctx.arc(q, my, 11 * U, 0, 7); ctx.fillStyle = done ? D.teams[g.own ? (g.team === 'home' ? 'away' : 'home') : g.team].color : '#26314a'; ctx.fill(); ctx.strokeStyle = '#fff'; ctx.lineWidth = 2.5 * U; ctx.stroke(); });
        if (now) { ctx.strokeStyle = col.accent; ctx.lineWidth = 4 * U; ctx.beginPath(); ctx.arc(now, my, 18 * U, 0, 7); ctx.stroke(); }
      }
    }
    function goalBanner(sc, t) {
      for (const g of (sc.beats || []).filter((b) => b.do === 'goal')) {
        const e = t - g.t, dur = Math.min(g.dur ?? 2.4, sc.dur - g.t); if (e < 0 || e > dur) continue;
        if (e < 0.18) { ctx.fillStyle = `rgba(255,255,255,${0.5 * (1 - e / 0.18)})`; ctx.fillRect(0, 0, W, H); }
        const T = D.teams[g.who.split('.')[0]], bg = T.color, z = back(e / 0.35), a = Math.min(smooth(e / 0.12), smooth((dur - e) / 0.25));
        const cx = g.box.x + g.box.w / 2, cy = g.box.y + 90 * U;
        alpha(a, () => {
          ctx.translate(cx, cy); ctx.scale(lerp(0.7, 1, z), lerp(0.7, 1, z)); ctx.translate(-cx, -cy);
          const w = 740 * U, h = 150 * U, x = cx - w / 2, y = cy - h / 2, k = 26 * U;
          ctx.beginPath(); ctx.moveTo(x + k, y); ctx.lineTo(x + w + k, y); ctx.lineTo(x + w - k, y + h); ctx.lineTo(x - k, y + h); ctx.closePath(); ctx.fillStyle = bg; ctx.fill();
          const pw = 168 * U, hasP = 1; if (hasP) { ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(x + pw * 0.62, cy + 26 * U, 104 * U, 0, 7); ctx.fill(); portrait(g.who, x + pw * 0.62 - 97 * U, cy + 26 * U - 97 * U, 194 * U, 194 * U, 97 * U); }
          const tx = cx + 100 * U, f = fit(D.ui.goal, 112 * U, w - 270 * U, { w: 900 }); text(D.ui.goal, tx, cy + f.size * 0.34, f.size, { w: 900, color: inkOn(bg) });
          const s = `${nameOf(g.who)}  \u2066\u202d${digits(sc.minute || '')}\u202c\u2069`, q = fit(s, 46 * U, w - 270 * U, { w: 700 }), bw = w - 230 * U; rr(tx - bw / 2, y + h - 4 * U, bw, 68 * U, 6 * U); ctx.fillStyle = col.panel; ctx.fill(); text(s, tx, y + h + 44 * U, q.size, { color: col.accent });
        });
      }
    }
    function tag(sc, t) {
      if (!sc.title) return; const d = sc.titleDur ?? 2.4, a = Math.min(smooth((t - 0.2) / 0.25), smooth((d - t) / 0.25)); if (t > d) return;
      alpha(a, () => { const px = 48 * U, max = narrow ? W - 140 * U : 800 * U, f = fit(sc.title, px, max, { w: 700, lines: 2 }), w = Math.max(...f.lines.map((q) => measure(q, f.size, 700))) + 48 * U, h = f.lines.length * f.size * 1.3 + 22 * U, x = narrow ? (W - w) / 2 : 40 * U, y = narrow ? 214 * U : 122 * U; ctx.fillStyle = col.panel; ctx.fillRect(x, y, w, h); ctx.fillStyle = col.accent; ctx.fillRect(rtl ? x + w - 8 * U : x, y, 8 * U, h); f.lines.forEach((q, i) => text(q, x + w / 2, y + f.size * (1.12 + i * 1.3), f.size, {})); });
    }
    function captions(T) {
      const g = D.captions.find((q) => T >= q.t0 && T < q.t1); if (!g) return;
      let px = CAPS; const sp = (p) => (g.join === '' ? 0 : p * 0.27), width = (p) => g.words.reduce((a, q) => a + measure(q.text, p, 900), 0) + sp(p) * (g.words.length - 1);
      while (width(px) > W * (narrow ? 0.9 : 0.58) && px > 26 * U) px *= 0.95;
      const w = width(px); let x = rtl ? W / 2 + w / 2 : W / 2 - w / 2;
      const a = smooth((T - g.t0) / 0.1 + 0.4);
      alpha(a, () => g.words.forEach((q) => { const m = measure(q.text, px, 900); text(q.text, rtl ? x - m / 2 : x + m / 2, CAPY, px, { w: 900, color: T >= q.t ? col.accent : '#fff', stroke: px * 0.2, kind: 'caption' }); x += (rtl ? -1 : 1) * (m + sp(px)); }));
    }

    /* ---- scenes ---- */
    function pitchView(sc, t, T) {
      camAt(sc, t); const goal = (sc.beats || []).filter((b) => b.do === 'goal' && b.t <= t).pop(), cheer = goal ? smooth((t - goal.t) / 0.2) : 0;
      stadium(T, cheer); ground(sc, t);
      const order = Object.keys(sc.sim.tracks).map((r) => ({ r, p: sc.sim.pos(r, t) })), b = sc.sim.ballAt(t), depth = (p) => (p[0] - cam.C[0]) * cam.f[0] + (p[1] - cam.C[1]) * cam.f[1];
      const list = order.map((o) => ({ ...o, z: depth(o.p) })); if (b) list.push({ ball: b, z: depth(b) - 0.05 }); list.sort((a, c) => c.z - a.z);
      for (const o of list) {
        if (o.ball) { ballDraw(o.ball); continue; } const s = proj(o.p[0], o.p[1]); if (!s || s[0] < -90 || s[0] > W + 90 || s[1] < -20 || s[1] > H + 260) continue;
        const q = sc.sim.pos(o.r, t + 0.1), q0 = sc.sim.pos(o.r, t - 0.1);
        figure(o.r, s, s[2], { v: sc.sim.speed(o.r, t), vx: (q[0] - q0[0]) / 0.2, d: sample(sc.sim.tracks[o.r].D, t), t, cheer: goal && t > goal.t + 0.2 && o.r === goal.who });
      }
      for (const f of (sc.beats || []).filter((q) => q.do === 'freeze')) { const a = Math.min(smooth((t - f.t) / 0.15), smooth((f.t + (f.dur ?? 1.5) - t) / 0.15)); if (a > 0 && t < f.t + (f.dur ?? 1.5)) { ctx.save(); ctx.globalCompositeOperation = 'saturation'; ctx.globalAlpha = a * 0.75; ctx.fillStyle = '#777'; ctx.fillRect(0, 0, W, H); ctx.restore(); } }
      return goal;
    }
    function playScene(sc, t, T) {
      pitchView(sc, t, T); labels(sc, t); hud(sc, T); tag(sc, t); goalBanner(sc, t);
      if (D.ui.reconstructed) text(D.ui.reconstructed, W - 28 * U, H - 22 * U, 22 * U, { align: 'right', color: 'rgba(255,255,255,.78)', stroke: 4 * U, kind: 'note' });
    }
    function backdrop(t, T, dark = 0.62) {
      setCam({ x: 52.5 + 5 * Math.sin(T * 0.07), y: 30, view: 96, yaw: 7 * Math.sin(T * 0.09), tilt: 24 }); stadium(T, 0); ctx.fillStyle = `rgba(6,10,20,${dark})`; ctx.fillRect(0, 0, W, H);
    }
    const pop = (t, at) => ({ a: smooth((t - at) / 0.25), dy: (1 - easeOut((t - at) / 0.45)) * 40 * U });
    function titleScene(sc, t, T) {
      if (sc.photo) { photo({ ...sc.photo, zoom: (sc.photo.zoom || 1) * (1 + 0.05 * t / sc.dur) }, 0, 0, W, H, 0); ctx.fillStyle = 'rgba(6,10,20,.58)'; ctx.fillRect(0, 0, W, H); } else backdrop(t, T, 0.5);
      const L = sc.lines || [], fs = L.map((l) => fit(l.text, (l.size || (tall ? 104 : 118)) * U, W * 0.84, { w: 900, lines: 3 })), hs = fs.map((f) => f.lines.length * f.size * 1.22), extra = sc.cta ? 130 * U : 0;
      let y = (H - hs.reduce((a, b) => a + b, 0) - extra) / 2 - (tall ? H * 0.06 : 20 * U);
      L.forEach((l, i) => { const p = pop(t, l.t || 0); alpha(p.a, () => fs[i].lines.forEach((q, k) => text(q, W / 2, y + p.dy + fs[i].size * (0.95 + k * 1.22), fs[i].size, { w: 900, color: l.accent ? col.accent : '#fff', stroke: fs[i].size * 0.09 }))); y += hs[i]; });
      if (sc.cta) { const p = pop(t, sc.cta.t || 0), px = 56 * U, w = measure(sc.cta.text, px, 900) + 90 * U; alpha(p.a, () => { rr(W / 2 - w / 2, y + 36 * U + p.dy, w, 100 * U, 50 * U); ctx.fillStyle = D.teams.home.color; ctx.fill(); text(sc.cta.text, W / 2, y + 105 * U + p.dy, px, { w: 900, color: inkOn(D.teams.home.color) }); }); }
    }
    function scoreScene(sc, t, T) {
      backdrop(t, T); const w = Math.min(W * 0.9, 1040 * U), h = 500 * U, x = (W - w) / 2, y = (H - h) / 2 - 40 * U, p = pop(t, 0);
      alpha(p.a, () => { ctx.translate(0, p.dy); rr(x, y, w, h, 18 * U); ctx.fillStyle = 'rgba(12,19,34,.95)'; ctx.fill(); ctx.strokeStyle = col.accent; ctx.lineWidth = 4 * U; ctx.stroke(); text(D.ui.fulltime, W / 2, y + 74 * U, 44 * U, { color: col.accent });
        const R = D.result || [0, 0]; text(digits(`${R[0]} - ${R[1]}`), W / 2, y + 262 * U, 176 * U, { w: 900, ltr: true });
        [['home', x + 160 * U], ['away', x + w - 160 * U]].forEach(([k, cx]) => { const q = D.teams[k]; ctx.beginPath(); ctx.arc(cx, y + 200 * U, 84 * U, 0, 7); ctx.fillStyle = q.color; ctx.fill(); ctx.strokeStyle = '#fff'; ctx.lineWidth = 5 * U; ctx.stroke(); const f = fit(q.short, 58 * U, 140 * U, { w: 900 }); text(q.short, cx, y + 200 * U + f.size * 0.35, f.size, { w: 900, color: inkOn(q.color) }); const g = fit(q.name, 42 * U, 290 * U); text(q.name, cx, y + 342 * U, g.size); });
        if (sc.info || D.info) { const s = sc.info || D.info, f = fit(s, 38 * U, w - 80 * U); ctx.fillStyle = D.teams.home.color; ctx.fillRect(x, y + h - 92 * U, w, 64 * U); text(s, W / 2, y + h - 47 * U, f.size, { color: inkOn(D.teams.home.color) }); } });
    }
    function statsScene(sc, t, T) {
      backdrop(t, T, 0.72); const rows = sc.rows, n = rows.length, w = Math.min(W * 0.92, 1320 * U), top = (tall ? 330 : 172) * U, bot = CAPY - CAPS * 1.4, rh = Math.min((bot - top) / n, 170 * U), x = (W - w) / 2;
      if (sc.title) block(sc.title, W / 2, (tall ? 240 : 112) * U, 66 * U, w, { w: 900 });
      rows.forEach((r, i) => { const p = pop(t, r.t || 0), y = top + i * rh, u = easeOut((t - (r.t || 0)) / 0.8), tot = r.home + r.away || 1, bw = w - 330 * U, bx = x + 165 * U, bh = Math.min(40 * U, rh * 0.28), by = y + rh * 0.46, hw = (bw - 8 * U) * r.home / tot * u, aw = (bw - 8 * U) * r.away / tot * u, dec = Math.max(...[r.home, r.away].map((v) => (String(v).split('.')[1] || '').length)), val = (v) => digits((v * u).toFixed(dec)) + (r.unit || '');
        alpha(p.a, () => { const f = fit(r.label, 42 * U, bw); text(r.label, W / 2, y + rh * 0.32, f.size); rr(bx, by, bw, bh, 8 * U); ctx.fillStyle = 'rgba(255,255,255,.13)'; ctx.fill(); ctx.fillStyle = D.teams.home.color; rr(bx, by, hw, bh, 8 * U); ctx.fill(); ctx.fillStyle = D.teams.away.color; rr(bx + bw - aw, by, aw, bh, 8 * U); ctx.fill(); text(val(r.home), x + 76 * U, by + bh * 0.92, 60 * U, { w: 900, ltr: true, color: r.home >= r.away ? col.accent : '#fff' }); text(val(r.away), x + w - 76 * U, by + bh * 0.92, 60 * U, { w: 900, ltr: true, color: r.away >= r.home ? col.accent : '#fff' }); }); });
      if (sc.source) text(sc.source, W - 28 * U, H - 22 * U, 22 * U, { align: 'right', color: 'rgba(255,255,255,.78)', kind: 'note' });
    }
    function playersScene(sc, t, T) {
      backdrop(t, T, 0.72); const c = sc.cards, n = c.length, per = tall ? 2 : Math.min(n, 5), g = 28 * U, cw = Math.min((W * 0.92 - g * (per - 1)) / per, 380 * U), rowsN = Math.ceil(n / per), top = (tall ? 310 : 175) * U, ch = Math.min((CAPY - CAPS * 1.4 - top - g * (rowsN - 1)) / rowsN, 660 * U);
      if (sc.title) block(sc.title, W / 2, (tall ? 230 : 118) * U, 66 * U, W * 0.9, { w: 900 });
      c.forEach((q, i) => { const r = Math.floor(i / per), inRow = Math.min(per, n - r * per), k = i % per, x = (W - inRow * cw - (inRow - 1) * g) / 2 + (rtl ? inRow - 1 - k : k) * (cw + g), y = top + r * (ch + g), p = pop(t, q.t || 0), T0 = D.teams[q.who.split('.')[0]];
        alpha(p.a, () => { const yy = y + p.dy, ph = ch * 0.56; rr(x, yy, cw, ch, 16 * U); ctx.fillStyle = col.panel; ctx.fill(); portrait(q.who, x, yy, cw, ph, 16 * U); ctx.fillStyle = T0.color; ctx.fillRect(x, yy + ph, cw, 7 * U); const f = fit(nameOf(q.who), 40 * U, cw - 30 * U, { w: 900 }); text(nameOf(q.who), x + cw / 2, yy + ph + 56 * U, f.size, { w: 900 }); const lh = (ch - ph - 80 * U) / 3; block(q.text, x + cw / 2, yy + ph + 104 * U, Math.min(31 * U, lh * 0.8), cw - 34 * U, { lines: 3, color: '#d5ddec' }); }); });
    }
    function quoteScene(sc, t, T) {
      backdrop(t, T, 0.7); const p = pop(t, sc.t || 0), pw = sc.photo ? (tall ? 420 : 520) * U : 0, w = tall ? W * 0.86 : W * 0.82 - pw, x = tall ? W / 2 : (sc.photo ? W * 0.07 + w / 2 : W / 2);
      if (sc.photo) alpha(p.a, () => (tall ? photo(sc.photo, (W - pw) / 2, (feed ? 230 : 330) * U, pw, pw * 1.15, 18 * U) : photo(sc.photo, W * 0.93 - pw, 170 * U, pw, 690 * U, 18 * U)));
      alpha(p.a, () => { const y0 = tall ? (sc.photo ? (feed ? 800 : 930) : feed ? 420 : 620) * U : 340 * U, b = block(sc.text, x, y0 + p.dy, 70 * U, w, { lines: 6, w: 700, lh: 1.34 }); text('— ' + sc.by, x, y0 + p.dy + b.h + 44 * U, 42 * U, { color: col.accent }); });
    }
    const KIND = { play: playScene, title: titleScene, score: scoreScene, stats: statsScene, players: playersScene, quote: quoteScene };
    D.scenes.forEach((s) => { if (s.type === 'play') prepare(s); });
    function draw(T) {
      T = clamp(T, 0, D.total - 1e-3); boxes = []; scene = D.scenes[0]; for (const s of D.scenes) if (s.start <= T + 1e-9) scene = s;
      ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; KIND[scene.type](scene, T - scene.start, T); captions(T);
      for (const s of D.scenes.slice(1)) { const e = (T - s.start) / 0.28; if (Math.abs(e) >= 1 || s.cut === 'hard') continue; const k = W * 0.5, x = lerp(-W * 1.5 - k, W + k, (e + 1) / 2); ctx.fillStyle = D.teams[(s.beats || []).some((b) => b.do === 'goal' && b.who.startsWith('away')) ? 'away' : 'home'].color; ctx.beginPath(); ctx.moveTo(x + k * 0.5, 0); ctx.lineTo(x + W * 1.5 + k * 0.5, 0); ctx.lineTo(x + W * 1.5, H); ctx.lineTo(x, H); ctx.closePath(); ctx.fill(); }
    }
    /* Look at real frames for text that collides, leaves the screen or is too small, and for a lost ball. */
    function audit(step = 0.25) {
      const seen = {}, note = (k, T) => { const q = (seen[k] = seen[k] || { n: 0, first: T }); q.n++; };
      for (let T = 0; T < D.total; T += step) {
        if (D.scenes.slice(1).some((s) => Math.abs(T - s.start) < 0.3)) continue; draw(T);
        boxes.forEach((b, i) => {
          const tg = `"${b.s}"`;
          if (b.x < 0 || b.y < 0 || b.x + b.w > W || b.y + b.h > H) note(`off-screen text ${tg}`, T);
          if (b.px < 20 * U) note(`text too small (${b.px.toFixed(0)}px) ${tg}`, T);
          boxes.slice(i + 1).forEach((c) => { const m = Math.min(b.w * b.h, c.w * c.h); if (overlap(b, c) > m * 0.12) note(`overlap ${tg} / "${c.s}"`, T); });
        });
        if (scene.type === 'play') { const t = T - scene.start, b = scene.sim.ballAt(t); if (b) { const p = proj(...b); if (!p || p[0] < 0 || p[0] > W || p[1] < 0 || p[1] > H) note(`ball off screen in scene "${scene.id}"`, T); }
          scene.marks.forEach((m) => { if (t > m.t + 0.3 && t < m.t1 - 0.2) { const q = m.who ? scene.sim.pos(m.who, t) : m.at_, p = proj(...q); if (!p || p[0] < 0 || p[0] > W || p[1] < 0 || p[1] > H) note(`marked player off screen: ${m.who || m.text}`, T); } }); }
      }
      return Object.entries(seen).filter(([, v]) => v.n > 1).map(([k, v]) => ({ issue: k, from: +v.first.toFixed(2), seconds: +(v.n * step).toFixed(2) })).sort((a, b) => a.from - b.from);
    }
    /* A large face in the team's shirt, for thumbnails. Drawn in a 1000 x 1040 box, looking at the pitch on the left. */
    function face(ref, mood) {
      const [tm, id] = ref.split('.'), T = D.teams[tm], pl = T.players[id], gk = T.order[0] === id, shirt = gk ? T.keeper : T.color, sleeve = T.sleeve && !gk ? T.sleeve : shirt, skin = pl.skin || '#c99a72', hair = pl.hair || '#2a1f1a', ink = '#12141c', dim = shade(skin, 0.78);
      const path = (pts, fill, w) => { ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(...p) : ctx.moveTo(...p))); ctx.closePath(); ctx.fillStyle = fill; ctx.fill(); if (w) { ctx.strokeStyle = ink; ctx.lineWidth = w; ctx.stroke(); } };
      const oval = (x, y, a, b, fill, w, from = 0, to = 7) => { ctx.beginPath(); ctx.ellipse(x, y, a, b, 0, from, to); ctx.fillStyle = fill; ctx.fill(); if (w) { ctx.strokeStyle = ink; ctx.lineWidth = w; ctx.stroke(); } };
      const stroke = (pts, c, w) => { ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(...p) : ctx.moveTo(...p))); ctx.strokeStyle = c; ctx.lineWidth = w; ctx.stroke(); };
      ctx.lineJoin = 'round'; ctx.lineCap = 'round';
      path([[330, 690], [170, 740], [75, 830], [30, 1060], [970, 1060], [925, 830], [830, 740], [670, 690]], sleeve, 13);
      path([[345, 690], [215, 745], [235, 1060], [765, 1060], [785, 745], [655, 690]], shirt, 8);
      path([[395, 560], [605, 560], [625, 700], [500, 780], [375, 700]], dim, 13); stroke([[365, 695], [500, 800], [635, 695]], shade(shirt, 0.7), 26);
      ctx.font = `900 230px ${FONT}`; ctx.textAlign = 'center'; ctx.fillStyle = T.numberColor && !gk ? T.numberColor : inkOn(shirt); ctx.fillText(digits(String(pl.n)), 500, 1020);
      oval(262, 390, 42, 60, dim, 13); oval(738, 390, 42, 60, dim, 13);
      const head = new Path2D(); for (let i = 0; i < 90; i++) { const a = Math.PI * 2 * i / 90, c = Math.cos(a), s = Math.sin(a), p = [500 + 228 * Math.sign(c) * Math.abs(c) ** 0.82, 375 + (s > 0 ? 262 : 250) * Math.sign(s) * Math.abs(s) ** 0.9]; i ? head.lineTo(...p) : head.moveTo(...p); } head.closePath();
      ctx.fillStyle = dim; ctx.fill(head); ctx.save(); ctx.clip(head); oval(437, 355, 228, 300, skin); ctx.restore(); ctx.strokeStyle = ink; ctx.lineWidth = 13; ctx.stroke(head);
      ctx.beginPath(); ctx.moveTo(258, 352); ctx.bezierCurveTo(215, 170, 300, 95, 390, 90); ctx.bezierCurveTo(440, 30, 500, 60, 530, 74); ctx.bezierCurveTo(620, 30, 690, 90, 700, 124); ctx.bezierCurveTo(780, 180, 755, 280, 742, 352); ctx.bezierCurveTo(710, 240, 640, 215, 500, 214); ctx.bezierCurveTo(380, 220, 300, 250, 258, 352); ctx.closePath(); ctx.fillStyle = hair; ctx.fill(); ctx.lineWidth = 13; ctx.stroke();
      const eye = { shocked: 62, worried: 50, angry: 40, happy: 46 }[mood], [inn, outer] = { shocked: [272, 284], worried: [268, 318], angry: [352, 290], happy: [302, 306] }[mood];
      for (const [s, x] of [[-1, 402], [1, 598]]) { oval(x, 380, 58, eye, '#fff', 9); oval(x - 17, 381, 23, 23, '#18161a'); oval(x - 25, 371, 7, 7, '#fff'); if (mood === 'angry') path([[x - s * 66, 330], [x + s * 66, 300], [x + s * 66, 338], [x - s * 66, 376]], skin); stroke([[x - s * 62, inn], [x, (inn + outer) / 2 - 12], [x + s * 72, outer]], shade(hair, 0.7), 30); }
      stroke([[498, 400], [474, 470], [512, 478]], shade(skin, 0.5), 11);
      if (mood === 'shocked') { oval(500, 563, 68, 58, '#460c12', 10); oval(500, 590, 42, 26, '#d6565c'); }
      else if (mood === 'angry') { ctx.beginPath(); ctx.roundRect(402, 520, 196, 72, 28); ctx.fillStyle = '#fff'; ctx.fill(); ctx.strokeStyle = ink; ctx.lineWidth = 10; ctx.stroke(); stroke([[410, 556], [590, 556]], '#9696a0', 5); for (let x = 436; x < 590; x += 33) stroke([[x, 526], [x, 586]], '#9696a0', 5); }
      else if (mood === 'happy') oval(500, 520, 112, 92, '#fff', 10, 0.15, Math.PI - 0.15);
      else { ctx.beginPath(); ctx.arc(500, 610, 82, Math.PI * 1.13, Math.PI * 1.87); ctx.strokeStyle = ink; ctx.lineWidth = 15; ctx.stroke(); path([[700, 190], [724, 246], [700, 268], [676, 246]], '#82d7ff', 6); }
    }
    /* Thumbnail or cover: the moment on the pitch, one big face, one to three words in slanted boxes. */
    function cover(o) {
      const T = clamp(o.at || 0, 0, D.total - 1e-3), sc = [...D.scenes].reverse().find((s) => s.start <= T + 1e-9) || D.scenes[0], main = ctx;
      ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1;
      // The film keeps the ball in the middle; here the face covers part of the picture, so the pitch moves over.
      const sheet = () => { const c = document.createElement('canvas'); c.width = W; c.height = H; return c; };
      let s = sheet(); ctx = s.getContext('2d'); if (sc.type === 'play') pitchView(sc, T - sc.start, T); else backdrop(0, 0, 0.35); ctx = main;
      ctx.filter = 'saturate(1.35) brightness(1.1)'; if (tall) ctx.drawImage(s, 0, -H * (feed ? 0.2 : 0.17)); else if (narrow) ctx.drawImage(s, -W * 0.1, -H * 0.36, W * 1.2, H * 1.2); else if (!o.player) ctx.drawImage(s, 0, 0); else ctx.drawImage(s, -W * 0.27, -H * 0.2, W * 1.2, H * 1.2); ctx.filter = 'none';
      const lines = o.lines, two = lines.length > 1, max = tall ? W * 0.86 : W * (narrow ? 0.8 : o.player ? 0.56 : 0.8), fs = lines.map((l) => fit(l, (two ? 190 : 250) * U, max, { w: 900 }).size), hs = fs.map((f) => f * 1.32), all = hs.reduce((a, b) => a + b, 0), low = tall || narrow;
      const mid = H * (feed || narrow ? 0.5 : 0.54), team = o.player ? o.player.split('.')[0] : 'home', c = D.teams[team].color, pts = low ? [[0, mid + 60 * U], [W, mid - 40 * U], [W, H], [0, H]] : [[W * 0.78, 0], [W, 0], [W, H], [W * 0.69, H]];
      if (o.player || low) {
        ctx.save(); ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(...p) : ctx.moveTo(...p))); ctx.closePath(); ctx.fillStyle = c; ctx.fill(); ctx.clip(); ctx.fillStyle = inkOn(c) === '#fff' ? 'rgba(255,255,255,.15)' : 'rgba(20,30,60,.12)'; const ox = low ? W / 2 : W * 0.85, oy = low ? H * 0.75 : H / 2;
        for (let i = 0; i < 8; i++) { const a = Math.PI * i / 4; ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(ox + 3 * W * Math.cos(a), oy + 3 * W * Math.sin(a)); ctx.lineTo(ox + 3 * W * Math.cos(a + 0.36), oy + 3 * W * Math.sin(a + 0.36)); ctx.fill(); } ctx.restore();
        ctx.beginPath(); ctx.moveTo(...pts[0]); ctx.lineTo(...(low ? pts[1] : pts[3])); ctx.strokeStyle = '#fff'; ctx.lineWidth = 16 * U; ctx.stroke();
      }
      if (o.player) {
        const h = low ? H - mid - all / 2 + 40 * U : H * 0.89, k = h / 1040, r = 7 * U; s = sheet(); ctx = s.getContext('2d'); ctx.translate((low ? W / 2 : W * 0.815) - 500 * k, H - h); ctx.scale(k, k); face(o.player, o.mood || 'shocked'); ctx = main;
        ctx.save(); ctx.filter = [[r, 0], [-r, 0], [0, r], [0, -r]].map(([a, b]) => `drop-shadow(${a}px ${b}px 0 #fff)`).join(' '); ctx.drawImage(s, 0, 0); ctx.restore();
      }
      ctx.save(); const ax = low ? W / 2 : 50 * U; let y = low ? mid - all / 2 - 20 * U : H - all - 60 * U; ctx.translate(ax, y + all / 2); ctx.rotate(-0.038); ctx.translate(-ax, -y - all / 2);
      lines.forEach((l, i) => { const last = i === lines.length - 1; ctx.font = `900 ${fs[i]}px ${FONT}`; const w = ctx.measureText(l).width + fs[i] * 0.55, x = low ? W / 2 - w / 2 : ax, q = 24 * U; ctx.save(); ctx.shadowColor = 'rgba(0,0,0,.55)'; ctx.shadowBlur = 18 * U; ctx.fillStyle = last ? '#ffda00' : '#12141c'; ctx.beginPath(); ctx.moveTo(x + q, y); ctx.lineTo(x + w, y); ctx.lineTo(x + w - q, y + hs[i]); ctx.lineTo(x, y + hs[i]); ctx.closePath(); ctx.fill(); ctx.restore(); text(l, x + w / 2, y + hs[i] * 0.76, fs[i], { w: 900, color: last ? '#12141c' : '#fff' }); y += hs[i]; });
      ctx.restore();
      if (o.kicker) text(o.kicker, low ? W / 2 : 60 * U, (low ? mid - all / 2 : H - all) - 100 * U, fit(o.kicker, 60 * U, max).size, { align: low ? 'center' : 'left', stroke: 8 * U });
      const cy = (feed ? 110 : tall ? 330 : 100) * U, x0 = low && !narrow ? W / 2 - (o.score ? 170 : 62) * U : 110 * U; let x1 = x0 + 124 * U;
      if (o.score && D.result) { x1 = x0 + 340 * U; rr(x0, cy - 58 * U, 340 * U, 116 * U, 20 * U); ctx.fillStyle = '#12141c'; ctx.fill(); text(digits(`${D.result[0]} - ${D.result[1]}`), x0 + 170 * U, cy + 30 * U, 84 * U, { w: 900, ltr: true }); }
      ctx.strokeStyle = '#fff'; ctx.lineWidth = 5 * U; for (const [k, bx] of [['away', x1], ['home', x0]]) { const q = D.teams[k]; ctx.beginPath(); ctx.arc(bx, cy, 66 * U, 0, 7); ctx.fillStyle = q.color; ctx.fill(); ctx.stroke(); const z = fit(q.short, 48 * U, 112 * U, { w: 900 }).size; text(q.short, bx, cy + z * 0.35, z, { w: 900, color: inkOn(q.color) }); }
    }
    return { draw, audit, cover };
  }
  return { simulate, create, LEN, WID };
});
