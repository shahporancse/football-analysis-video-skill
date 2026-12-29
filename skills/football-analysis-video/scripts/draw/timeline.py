"""Scene runtime: tracks, ball, time-warp, overlays, HUD, frame rendering."""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageChops
from config import say
from engine import *

def ease(s):
    s = min(1.0, max(0.0, s))
    return s * s * (3 - 2 * s)

def lerp(a, b, s):
    return a + (b - a) * s

# ------------------------------------------------------------------ tracks
class Track:
    """keys: list of (t, x, y). Smooth Catmull-Rom; keys closer than 0.05s are hard cuts."""
    def __init__(self, keys):
        self.k = sorted(keys)

    def pos(self, t):
        k = self.k
        if t <= k[0][0]:
            return k[0][1], k[0][2]
        if t >= k[-1][0]:
            return k[-1][1], k[-1][2]
        i = 0
        while k[i + 1][0] < t:
            i += 1
        t0, x0, y0 = k[i]; t1, x1, y1 = k[i + 1]
        dt = t1 - t0
        if dt < 0.05:
            return x1, y1
        s = (t - t0) / dt
        # tangents (zero at ends / cuts), Catmull-Rom otherwise
        def tg(j):
            if j <= 0 or j >= len(k) - 1:
                return (0.0, 0.0)
            ta, xa, ya = k[j - 1]; tb, xb, yb = k[j + 1]
            if k[j][0] - ta < 0.05 or tb - k[j][0] < 0.05:
                return (0.0, 0.0)
            return ((xb - xa) / (tb - ta), (yb - ya) / (tb - ta))
        m0, m1 = tg(i), tg(i + 1)
        h00 = 2 * s ** 3 - 3 * s ** 2 + 1; h10 = s ** 3 - 2 * s ** 2 + s
        h01 = -2 * s ** 3 + 3 * s ** 2; h11 = s ** 3 - s ** 2
        return (h00 * x0 + h10 * dt * m0[0] + h01 * x1 + h11 * dt * m1[0],
                h00 * y0 + h10 * dt * m0[1] + h01 * y1 + h11 * dt * m1[1])

    def vel(self, t, h=0.05):
        a = self.pos(t - h); b = self.pos(t + h)
        return (b[0] - a[0]) / (2 * h), (b[1] - a[1]) / (2 * h)

    def way(self, t):
        """Metres run since the first key, cuts left out: the stride follows it."""
        if not hasattr(self, '_way'):
            a, b = self.k[0][0], self.k[-1][0]
            ts = np.linspace(a, b, max(2, int((b - a) * 10) + 1)) if b > a else np.array([a, a + 1])
            p = np.array([self.pos(q) for q in ts])
            step = np.hypot(*np.diff(p, axis=0).T)
            step[step > 1.3] = 0
            self._way = ts, np.r_[0, np.cumsum(step)]
        return float(np.interp(t, *self._way))

    def around(self, t):
        """The stretch between two cuts that holds t."""
        a, b = -1e9, 1e9
        for (t0, *_), (t1, *_) in zip(self.k, self.k[1:]):
            if t1 - t0 < 0.05:
                if t >= t1:
                    a = t1
                else:
                    b = min(b, t0)
        return a, b

GRID = 0.025   # seconds between the postures that a movement is blended from

class Scene:
    def __init__(self, name, duration, voice, voice_at=0.5):
        self.name, self.duration, self.voice, self.voice_at = name, duration, voice, voice_at
        self.tracks = {}
        self.poses = []      # (t0,t1,pid,pose,rot,lift) in play time
        self.ball = []       # segments in play time
        self.warp = [(0, 0), (1000, 1000)]
        self.cam = []        # (t, tx, ty, dist, h, fov, yaw) scene time
        self.eyes = []       # dicts, see recipe.eyes(): the picture as one player sees it
        self.cam_follow = []  # (t, weight) scene time
        self.ov = []         # overlays dicts with t0,t1 scene time
        self.hud = []        # hud dicts
        self.ripple = {}     # goal x -> play time of goal
        self.flashes = []    # scene times
        self.score = (0, 0); self.minute = ''
        self.score_changes = []  # (scene_t, score)
        self.sfx = []        # (scene_t, name, gain_db)
        self.labels = 'all'  # 'all' | set of pids | 'none'
        self.highlights = []  # (t0,t1,pid) scene time -> yellow label
        self.crowd_excite = []  # (t0,t1)
        self.words = []
        self.show_players = True
        self.dim = []        # (t0,t1,alpha) scene time dark overlay
        self._postures = {}

    # --- authoring helpers
    def P(self, pid, *keys):
        self.tracks[pid] = Track(list(keys))
    def place(self, form, t=0):
        for pid, (x, y) in form.items():
            if pid not in self.tracks:
                self.tracks[pid] = Track([(t, x, y)])
    def move(self, pid, *keys):
        """append keys to existing track"""
        k = self.tracks[pid].k if pid in self.tracks else []
        self.tracks[pid] = Track(k + list(keys))
    def pose(self, t0, t1, pid, pose, rot=0, lift=0.0):
        self.poses.append((t0, t1, pid, pose, rot, lift))
    def hold(self, t0, t1, pid):
        self.ball.append(dict(k='hold', t0=t0, t1=t1, pid=pid))
    def kick(self, t0, t1, a, b, peak=0.0, za=0.0, zb=0.0):
        self.ball.append(dict(k='pass', t0=t0, t1=t1, a=a, b=b, peak=peak, za=za, zb=zb))
    def add(self, **kw):
        self.ov.append(kw)
    def addh(self, **kw):
        self.hud.append(kw)

    # --- evaluation
    def play_t(self, st):
        w = self.warp
        for i in range(len(w) - 1):
            if w[i][0] <= st <= w[i + 1][0]:
                a, b = w[i], w[i + 1]
                return lerp(a[1], b[1], (st - a[0]) / max(1e-6, b[0] - a[0]))
        return st - w[-1][0] + w[-1][1]

    def rate(self, st):
        return (self.play_t(st + 0.02) - self.play_t(st - 0.02)) / 0.04

    def ppos(self, pid, t):
        return self.tracks[pid].pos(t)

    def facing(self, pid, t):
        vx, vy = self.tracks[pid].vel(t)
        if abs(vx) > 0.3:
            return vx < 0
        bx, by, _ = self.ball_pos(t)
        x, y = self.ppos(pid, t)
        return bx < x

    def _resolve(self, p, t):
        if isinstance(p, str):
            x, y = self.ppos(p, t)
            fl = self.facing_raw(p, t)
            return x + (-0.45 if fl else 0.45), y + 0.25
        return p[0], p[1]

    def facing_raw(self, pid, t):
        vx, vy = self.tracks[pid].vel(t)
        if abs(vx) > 0.3:
            return vx < 0
        return team_of(pid) == 'away'

    def ball_pos(self, t):
        segs = sorted(self.ball, key=lambda s: s['t0'])
        if not segs:
            return (-100, -100, 0)
        cur = None
        for s in segs:
            if s['t0'] <= t:
                cur = s
        if cur is None:
            cur = segs[0]; t = cur['t0']
        if cur['k'] == 'hold':
            tt = min(t, cur['t1'])
            x, y = self._resolve(cur['pid'], tt)
            return x, y, 0.0
        tt = min(t, cur['t1'])
        s = (tt - cur['t0']) / max(1e-6, cur['t1'] - cur['t0'])
        a = self._resolve(cur['a'], cur['t0']); b = self._resolve(cur['b'], cur['t1'])
        se = s if cur['peak'] > 0.5 or cur.get('even') else 1 - (1 - s) ** 1.6  # ground passes decelerate
        x, y = lerp(a[0], b[0], se), lerp(a[1], b[1], se)
        z = lerp(cur.get('za', 0), cur.get('zb', 0), s) + 4 * cur['peak'] * s * (1 - s)
        return x, y, z

    def pose_at(self, pid, t):
        for t0, t1, p, pose, rot, lift in self.poses:
            if p == pid and t0 <= t <= t1:
                return pose, rot, lift
        vx, vy = self.tracks[pid].vel(t)
        sp = math.hypot(vx, vy)
        return ('run' if sp > 0.6 else 'idle'), 0, 0.0

    def _posture(self, pid, n):
        key = pid, n
        if key not in self._postures:
            t, tr, u, length = n * GRID, self.tracks[pid], 0.5, 1
            pose, rot, lift = self.pose_at(pid, t)
            for a, b, p, *_ in self.poses:
                if p == pid and a <= t <= b:
                    u, length = (t - a) / max(1e-6, b - a), b - a
                    break
            seed = PLAYERS[pid][1]
            if pose == 'jump' and length > 1.2:     # stays up, such as a wall that jumps in a freeze
                u = min(0.5, u * length)
            self._postures[key] = figure.posture(pose, u, min(11, math.hypot(*tr.vel(t))), 5.5 * t + 1.25 * tr.way(t) + seed, t, seed % 7, rot, lift, -1 if self.facing(pid, t) else 1)
        return self._postures[key]

    def posture(self, pid, t):
        """The joints at match time t, blended over a sixth of a second so that nothing snaps."""
        lo, hi = self.tracks[pid].around(t)
        near = [n for n in range(math.ceil((t - 0.08) / GRID), math.floor((t + 0.08) / GRID) + 1) if lo <= n * GRID <= hi]
        if not near:
            return self._posture(pid, math.ceil(lo / GRID) if t - lo < hi - t else math.floor(hi / GRID))
        w = [1.001 + math.cos(math.pi * (n * GRID - t) / 0.08) for n in near]
        total = sum(w)
        return [sum(a * b for a, b in zip(w, q)) / total for q in zip(*(self._posture(pid, n) for n in near))]

    def key_players(self, st):
        """Who is being talked about: the highlighted players and those named in a mark on the grass."""
        out = {p for a, b, p in self.highlights if a <= st <= b}
        for o in self.ov:
            if o['t0'] <= st <= o['t1']:
                out |= {o[q] for q in ('p', 'a', 'b') if isinstance(o.get(q), str)} | {q for q in o.get('pts') or () if isinstance(q, str)}
        return out & set(self.tracks)

    def camera(self, st):
        for v in self.eyes:
            if v['t0'] <= st <= v['t1']:
                return self._eyes(v, st)
        c = self.cam
        if len(c) == 1:
            v = c[0][1:]
        else:
            v = c[-1][1:]
            for i in range(len(c) - 1):
                if c[i][0] <= st <= c[i + 1][0]:
                    dt = c[i + 1][0] - c[i][0]
                    s = ease((st - c[i][0]) / dt) if dt > 0.05 else 1
                    v = tuple(lerp(a, b, s) for a, b in zip(c[i][1:], c[i + 1][1:]))
                    break
            if st < c[0][0]:
                v = c[0][1:]
        tx, ty, dist, hgt, fov, yaw = v
        wgt = float(os.environ.get('VFOLLOW', 0)) if VERT else 0.0
        for t, w_ in self.cam_follow:
            if t <= st:
                wgt = w_
        if wgt > 0:
            # smoothed ball x/y
            xs, ys = [], []
            for dt in np.linspace(-0.6, 0.6, 7):
                b = self.ball_pos(self.play_t(st + dt))
                xs.append(b[0]); ys.append(b[1])
            tx = lerp(tx, float(np.mean(xs)), wgt)
            ty = lerp(ty, lerp(34, float(np.mean(ys)), 0.35), wgt)
        if VERT:
            dist, hgt, yaw = dist * float(os.environ.get('VZOOM', 0.62)), hgt * 0.95, yaw * 0.5
        cam = Camera(tx, ty, dist, hgt, fov, yaw)
        cam._ty, cam._d = ty, dist
        return cam

    def _eyes(self, v, st):
        """From the head of player v['p'] towards v['look'] (a player, a point, or the ball), averaged over half a second so that it turns like a head."""
        at, to = [], []
        for d in np.linspace(-0.25, 0.25, 5):
            t = self.play_t(min(v['t1'], max(v['t0'], st + d)))
            at.append(self.ppos(v['p'], t))
            to.append(self.ball_pos(t)[:2] if v['look'] == 'ball' else self.ppos(v['look'], t) if isinstance(v['look'], str) else v['look'])
        (x, y), (tx, ty) = np.mean(at, 0), np.mean(to, 0)
        far = max(math.hypot(tx - x, ty - y), 0.5)
        look = max(far, 6)      # someone very close: look past him, not down at him
        tx, ty = x + (tx - x) / far * look, y + (ty - y) / far * look
        push = 0.6 * (st - v['t0']) / max(1e-6, v['t1'] - v['t0'])       # half a step forward: a still picture looks dead
        return Camera.eyes(x + (tx - x) / look * push, y + (ty - y) / look * push, v['h'], tx, ty, v['aim'], v['fov'] * (0.8 if VERT else 1))

# ------------------------------------------------------------------ ground overlay drawing (top-down texture space)
def tp(x, y):
    return g2t(x, y)

def ground_arrow(d, pts, col, width_m=0.45, dashed=False, head=True, prog=1.0, glow=True, big=1.0, flow=0.0):
    """pts: list of world (x,y) polyline (already curved)."""
    if prog <= 0 or len(pts) < 2:
        return
    # cut by progress along length
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    L = sum(segs) * prog
    out = [pts[0]]
    acc = 0
    for i, sl in enumerate(segs):
        if acc + sl >= L:
            r = (L - acc) / sl if sl else 0
            out.append((lerp(pts[i][0], pts[i + 1][0], r), lerp(pts[i][1], pts[i + 1][1], r)))
            break
        acc += sl
        out.append(pts[i + 1])
    tpts = [tp(*p) for p in out]
    wpx = int(width_m * GS)
    if glow:
        d.line(tpts, fill=col[:3] + (70,), width=wpx * 3, joint='curve')
    if dashed:
        dash, gap = 1.4, 0.9
        at = np.cumsum([0] + [math.dist(p, q) for p, q in zip(out, out[1:])])
        px, py = zip(*out)
        for start in np.arange(flow % (dash + gap) - dash - gap, at[-1], dash + gap):
            a, b = max(0, start), min(at[-1], start + dash)
            if b - a > 0.05:
                d.line([tp(np.interp(q, at, px), np.interp(q, at, py)) for q in np.linspace(a, b, 5)], fill=col, width=wpx)
    else:
        d.line(tpts, fill=col, width=wpx, joint='curve')
    if head and len(out) >= 2:
        (x0, y0), (x1, y1) = out[-2], out[-1]
        ang = math.atan2(y1 - y0, x1 - x0)
        hl, hw = 1.6 * big, 1.0 * big
        p = [(x1 + math.cos(ang) * 0.4, y1 + math.sin(ang) * 0.4),
             (x1 - math.cos(ang) * hl + math.cos(ang + math.pi / 2) * hw, y1 - math.sin(ang) * hl + math.sin(ang + math.pi / 2) * hw),
             (x1 - math.cos(ang) * hl - math.cos(ang + math.pi / 2) * hw, y1 - math.sin(ang) * hl - math.sin(ang + math.pi / 2) * hw)]
        d.polygon([tp(*q) for q in p], fill=col)

def curve(a, b, bend=0.0, n=24):
    """quadratic curve from a to b with perpendicular bend (m)."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / L * bend, my + dx / L * bend
    return [((1 - s) ** 2 * a[0] + 2 * (1 - s) * s * cx + s * s * b[0], (1 - s) ** 2 * a[1] + 2 * (1 - s) * s * cy + s * s * b[1]) for s in np.linspace(0, 1, n)]

YEL = (255, 214, 0, 255)
CYAN = (0, 220, 255, 255)
RED = (255, 60, 60, 255)
WHITE = (255, 255, 255, 255)
GREEN = (60, 240, 120, 255)

def fade(st, o, fi=0.35, fo=0.35):
    a = min(1, (st - o['t0']) / fi) if fi else 1
    b = min(1, (o['t1'] - st) / fo) if fo else 1
    return max(0, min(a, b))

def metres(d):
    """A distance as it goes on the screen. Player positions are reconstructed, so never more exact than a whole metre."""
    return f"ABOUT {max(1, round(d))} M"

# ------------------------------------------------------------------ screen helpers
def text_tag(img, x, y, txt, bg=(255, 214, 0), fg=(10, 10, 10), size=30, alpha=1.0, anchor='mb', pointer=True):
    txt = say(txt)
    f = font(BCB, size)
    tw = f.getlength(txt)
    pw, ph = tw + size * 0.9, size * 1.35
    if anchor == 'mb':
        x0, y0 = x - pw / 2, y - ph - (14 if pointer else 0)
    else:
        x0, y0 = x - pw / 2, y - ph / 2
    if VERT and -160 < x < W + 160:  # keep tags readable in 9:16
        x0 = max(12, min(W - pw - 12, x0))
    lay = Image.new('RGBA', (int(pw) + 20, int(ph) + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, pw, ph], radius=6, fill=bg + (int(235 * alpha),))
    if pointer and anchor == 'mb':
        d.polygon([(pw / 2 - 9, ph - 1), (pw / 2 + 9, ph - 1), (pw / 2, ph + 13)], fill=bg + (int(235 * alpha),))
    d.text((pw / 2, ph / 2 + 1), txt, font=f, fill=fg + (int(255 * alpha),), anchor='mm')
    img.alpha_composite(lay, (int(x0), int(y0)))

def rounded_panel(w, h, col=(12, 14, 22, 225), r=14):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=col)
    return im

# ------------------------------------------------------------------ main frame render
def player_scale(cam):
    """How much larger than life to draw the players: a lot in wide shots, where they would be specks, a little up close."""
    real = cam.F * 2.1 / np.linalg.norm(cam.target - cam.pos)     # a player's height in pixels at the middle of the shot
    return max(1.0, ((138 if VERT else 108) + 0.84 * real) / real) * CFG.get('player_size', 1.0)


SHADE = [v * 95 // 255 for v in range(256)]

def put(img, pic, at):
    """Pastes a picture that may stick out of the frame."""
    x, y = at
    box = (max(0, -x), max(0, -y), min(pic.width, img.width - x), min(pic.height, img.height - y))
    if box[2] > box[0] and box[3] > box[1]:
        img.alpha_composite(pic if box == (0, 0, *pic.size) else pic.crop(box), (x + box[0], y + box[1]))

def room(r, taken):
    """1 when a name can stand in rectangle r, 0 when it would cover something, and in between while things move."""
    area, over = (r[2] - r[0]) * (r[3] - r[1]), 0.0
    for q, much in taken:
        w, h = min(r[2], q[2]) - max(r[0], q[0]), min(r[3], q[3]) - max(r[1], q[1])
        if w > 0 and h > 0:
            over += much * w * h / area
    return min(1.0, max(0.0, (0.13 - over) / 0.07))

def busy(sc, st):
    """Where the score, the headline and the captions are: no names there."""
    if VERT:
        y = 1150 if FEED else int(H * 0.73)
        return [(0, 0, W, 330), (90, y - 75, W - 90, y + 20)]
    return [(0, -200, W, 0), (30, 20, 470, 100), (W - 450, 20, W, 100), (430, 925, W - 430, 1005)]


class Renderer:
    def __init__(self):
        self.A = Assets()

    def frame(self, sc, st, prev_ball=None):
        A = self.A
        t = sc.play_t(st)
        cam = sc.camera(st)
        cam.k = player_scale(cam)
        img = A.sky.copy()
        # stands
        excite = any(a <= st <= b for a, b in sc.crowd_excite)
        ci = (int(st * (10 if excite else 2.5))) % 3
        cw, ch = A.crowd[0].size
        warp_plane(img, A.crowd[ci], [(0, 0), (cw, 0), (cw, ch), (0, ch)], [(-45, -40, 30), (150, -40, 30), (150, -7, 1.0), (-45, -7, 1.0)], cam)
        ymax = min(100.0, cam._ty + cam._d * 0.5)
        frac = (ymax + 40) / 140.0
        for gx, s_ in ((-9, -1), (114, 1)):
            u0, u1 = (0, cw * frac) if s_ > 0 else (cw, cw * (1 - frac))      # the left end is seen from its other side
            warp_plane(img, A.crowd[(ci + 1) % 3], [(u0, 0), (u1, 0), (u1, ch), (u0, ch)], [(gx + s_ * 32, -40, 30), (gx + s_ * 32, ymax, 30), (gx, ymax, 1.0), (gx, -7, 1.0)], cam)
        if cam.low and cam.f[1] < 0.6:     # from the pitch, the stand behind the usual camera can be seen too
            warp_plane(img, A.crowd[(ci + 2) % 3], [(cw, 0), (0, 0), (0, ch), (cw, ch)], [(-45, 108, 30), (150, 108, 30), (150, 75, 1.0), (-45, 75, 1.0)], cam)
        draw_floodlights(img, cam, st)
        if excite:
            d = ImageDraw.Draw(img)
            rng = np.random.default_rng(int(st * 30) + 1000)
            for _ in range(10):
                sx, sy, _ = cam.project(rng.uniform(-30, 135), rng.uniform(-35, -10), rng.uniform(3, 25))
                d.ellipse([sx - 3, sy - 3, sx + 3, sy + 3], fill=(255, 255, 255, 230))
        draw_ground(img, A, cam, cam._ty, cam._d)
        bw, bh = A.boards.size
        warp_plane(img, A.boards, [(0, 0), (bw, 0), (bw, bh), (0, bh)], [(-12, -4, 1.0), (118, -4, 1.0), (118, -4, 0), (-12, -4, 0)], cam)
        if cam.low and cam.f[1] < 0.6:
            warp_plane(img, A.boards, [(bw, 0), (0, 0), (0, bh), (bw, bh)], [(-12, 72, 1.0), (118, 72, 1.0), (118, 72, 0), (-12, 72, 0)], cam)
        ew, eh = A.boards_end.size
        warp_plane(img, A.boards_end, [(0, 0), (ew, 0), (ew, eh), (0, eh)], [(-5, 74, 1.0), (-5, -6, 1.0), (-5, -6, 0), (-5, 74, 0)], cam)
        warp_plane(img, A.boards_end, [(0, 0), (ew, 0), (ew, eh), (0, eh)], [(110, -6, 1.0), (110, 74, 1.0), (110, 74, 0), (110, -6, 0)], cam)
        # a freeze darkens everything except the marks and the players it is about
        night = max([fade(st, o, 0.2, 0.2) for o in sc.hud if o['type'] == 'freeze' and o['t0'] <= st <= o['t1']] or [0]) * 0.42
        key = sc.key_players(st)
        if night:
            img.alpha_composite(Image.new('RGBA', (W, H), figure.NIGHT + (int(255 * night),)))
        marks = Marks()
        for o in sc.ov:
            if o['t0'] <= st <= o['t1'] and o['type'] in ('arrow', 'zone', 'ring', 'line', 'circle', 'band', 'measure'):
                self.ground_ov(marks, sc, o, st, t)
        marks.show(img, cam)
        # objects sorted by depth
        d = ImageDraw.Draw(img)
        objs, people = [], []
        for gx, tw in ((0, 1), (105, -1)):
            objs.append((cam.project(gx - tw, 34)[2], 'goal', gx, tw))
        if sc.show_players:
            for pid in sc.tracks:
                p = self.person(sc, pid, t, cam, night if key and pid not in key else 0.0)
                if p:
                    people.append(p)
                    objs.append((p['far'], 'p', p))
        bx, by, bz = sc.ball_pos(t)
        self.shadows(img, cam, people, (bx, by, bz))
        objs.append((cam.project(bx, by)[2] - 0.3, 'ball'))
        objs.sort(key=lambda o: -o[0])
        for o in objs:
            if o[1] == 'goal':
                rip = 0.0
                if o[2] in sc.ripple:
                    dtg = t - sc.ripple[o[2]]
                    if 0 <= dtg < 1.6:
                        rip = math.sin(dtg * 9) * math.exp(-dtg * 2.2) + (0.6 * dtg / 0.06 if dtg < 0.06 else 0.6 * max(0, 1 - (dtg - 0.06) / 0.25))
                draw_goal(d, cam, o[2], rip, o[3], night)
            elif o[1] == 'p':
                put(img, o[2]['pic'], o[2]['at'])
            else:
                rate = max(0.05, sc.rate(st))
                rise = lambda q: (q[0], q[1], q[2] + min(q[2], 2.2) * (cam.k - 1))   # a header still meets the head
                trail = [rise(sc.ball_pos(t - k * 0.035 * min(1.0, rate))) for k in range(8, -1, -1)]
                if math.dist(trail[0][:2], (bx, by)) < 0.4 or any(math.dist(p[:2], q[:2]) > 4 for p, q in zip(trail, trail[1:])):
                    trail = []
                draw_ball(img, cam, *rise((bx, by, bz)), trail, cam.k)
        self.names = []
        if sc.show_players and NAMES == 'above' and sc.labels != 'none':
            self.draw_names(img, sc, st, people, key, night)
        elif sc.show_players:
            self.pointers(img, sc, st, people)
        # screen-space world overlays
        for o in sc.ov:
            if o['t0'] <= st <= o['t1'] and o['type'] in ('tag', 'eye', 'xmark', 'pulse_tag', 'ghost', 'measure'):
                self.screen_ov(img, sc, o, st, t, cam)
        img.alpha_composite(A.vignette)
        # dim
        for t0, t1, al in sc.dim:
            if t0 <= st <= t1:
                a = min(1, (st - t0) / 0.4, (t1 - st) / 0.4)
                img.alpha_composite(Image.new('RGBA', (W, H), (6, 8, 14, int(al * a))))
        return img, cam, t

    # ---------------------------------------------------------- players
    def person(self, sc, pid, t, cam, night=0.0):
        """A player's picture and place on the screen, or None when out of the shot."""
        x, y = sc.ppos(pid, t)
        if x < -30:
            return None
        sx, sy, far = cam.project(x, y)
        # seen from straight above a player would shrink to a dot, so near the camera the height of the middle of the shot counts
        tall = max(sy - cam.project(x, y, 2.2)[1], 2.2 * cam.F / max(far, 0.6) * math.sqrt(max(0.05, 1 - cam.f[2] ** 2))) * cam.k
        if far < (1.1 if cam.low else 0.6) or tall < 6 or not (-tall < sx < W + tall and -tall < sy < H + 1.6 * tall):
            return None
        v = sc.posture(pid, t)
        v[11] = max(0.0, v[11])
        up = sy - cam.project(x, y, v[11])[1]
        fx, fy = math.floor(sx), math.floor(sy - up)
        pic, (ox, oy) = figure_of(pid, v, tall, (sx - fx, sy - up - fy), night, 3 if tall < 260 else 2)
        return dict(pid=pid, x=x, y=y, sx=sx, sy=sy, up=up, far=far, tall=tall, v=v, pic=pic, at=(fx - int(ox), fy - int(oy)), foot=(ox, oy))

    def shadows(self, img, cam, people, ball):
        """Floodlight shadows: each player's outline laid down on the grass, and a soft spot under the feet and the ball."""
        mask = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(mask)
        edge = [W, H, 0, 0]
        def grown(x0, y0, x1, y1):
            edge[0], edge[1], edge[2], edge[3] = min(edge[0], x0), min(edge[1], y0), max(edge[2], x1), max(edge[3], y1)
        for p in people:
            m = p['tall'] * p['far'] / cam.F / figure.TALL / math.sqrt(max(0.05, 1 - cam.f[2] ** 2))     # metres per unit of the figure
            u = p['tall'] / figure.TALL
            low = p['v'][11] / m
            def ground(i, j):   # from a pixel of the picture to the screen
                a, b = (i - p['foot'][0]) / u * m, ((p['foot'][1] - j) / u + low) * m
                return cam.project(p['x'] + a * cam.r[0] + 0.6 * b, p['y'] - a * cam.r[1] - 0.6 * b)[:2]
            w, h = p['pic'].size
            o, e, f = np.array(ground(0, h)), np.array(ground(w, h)), np.array(ground(0, 0))
            ax = np.array([(e - o) / w, (o - f) / h]).T     # a step right and a step down in the picture
            corners = np.array([o, e, f, e + f - o])
            x0, y0 = np.floor(corners.min(0)).astype(int); x1, y1 = np.ceil(corners.max(0)).astype(int)
            x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(W, int(x1)), min(H, int(y1))
            if x1 - x0 > 1 and y1 - y0 > 1 and abs(np.linalg.det(ax)) > 1e-4:
                inv = np.linalg.inv(ax)
                c = inv @ (np.array([x0, y0]) - f)
                lay = p['pic'].getchannel('A').transform((x1 - x0, y1 - y0), Image.AFFINE, (inv[0, 0], inv[0, 1], c[0], inv[1, 0], inv[1, 1], c[1]), Image.BILINEAR)
                box = (x0, y0, x1, y1)
                mask.paste(ImageChops.lighter(mask.crop(box), lay.point(SHADE)), box)
                grown(*box)
            r = p['tall'] * 0.2 * (1 - min(0.5, p['v'][11] * 0.5))
            if abs(p['v'][10]) < 40:
                box = (int(p['sx'] - r), int(p['sy'] - r * 0.3), int(p['sx'] + r) + 1, int(p['sy'] + r * 0.3) + 1)
                d.ellipse(box, fill=100); grown(*box)
        bx, by, _ = cam.project(ball[0], ball[1]); r = ball_size(cam, ball[0], ball[1], cam.k) * 1.15
        if -50 < bx < W + 50 and -50 < by < H + 50:
            box = (int(bx - r), int(by - r * 0.42), int(bx + r) + 1, int(by + r * 0.42) + 1)
            d.ellipse(box, fill=105); grown(*box)
        box = (max(0, edge[0]), max(0, edge[1]), min(W, edge[2]), min(H, edge[3]))
        if box[2] > box[0] and box[3] > box[1]:
            img.paste((0, 0, 0, 255), box, mask.crop(box))

    def pointers(self, img, sc, st, people):
        """The names are on the shirts, so the player who is being talked about only gets a small yellow arrow over the head."""
        for p in people:
            a = max([fade(st, dict(t0=t0, t1=t1), 0.2, 0.2) for t0, t1, q in sc.highlights if q == p['pid'] and t0 <= st <= t1] or [0])
            if a < 0.05:
                continue
            w = max(11, min(40, 0.095 * p['tall']))
            head = p['sy'] - p['up'] - p['tall'] * (0.62 if abs(p['v'][10]) >= 40 else 0.94) - p['v'][9] * p['tall'] / figure.TALL
            tip = head - w * (0.45 + 0.2 * math.sin(st * 5))
            m = 3       # drawn three times as large, for smooth edges
            pic = Image.new('RGBA', (int(w * 2.6) * m, int(w * 2.2) * m), (10, 14, 22, 0))
            cx, y1 = pic.width / 2, pic.height - w * 0.3 * m
            pts = [(cx - w * m, y1 - w * 1.3 * m), (cx + w * m, y1 - w * 1.3 * m), (cx, y1)]
            d = ImageDraw.Draw(pic)
            d.line([*pts, pts[0], pts[1]], fill=(10, 14, 22, 255), width=int(w * 0.42 * m), joint='curve')
            d.polygon(pts, fill=(255, 214, 0, 255))
            pic = pic.reduce(m)
            if a < 1:
                pic.putalpha(pic.getchannel('A').point(lambda v: int(v * a)))
            at = (int(p['sx'] - pic.width / 2), int(tip + w * 0.3 - pic.height))
            put(img, pic, at)
            self.names.append((at[0], at[1], at[0] + pic.width, at[1] + pic.height))

    def draw_names(self, img, sc, st, people, key, night):
        """A name stands above its own player, or below the feet when there is no room above. Where both places are taken it fades out: the number is on the shirt.
        Everything is a fade, so nothing jumps or drifts to another player."""
        lit = {p for a, b, p in sc.highlights if a <= st <= b}
        rank = getattr(sc, '_rank', None)
        if rank is None:
            told = [p for _, _, p in sc.highlights] + [o['p'] for o in sc.ov if isinstance(o.get('p'), str)]
            rank = sc._rank = {p: (-told.count(p), i) for i, p in enumerate(sc.tracks)}
        faces = {}
        for p in people:
            if abs(p['v'][10]) < 40:
                c, top, tall = p['sx'], p['sy'] - p['up'], p['tall']
                faces[p['pid']] = (c - 0.13 * tall, top - 0.93 * tall, c + 0.13 * tall, top - 0.42 * tall)
        taken = [(r, 1.0) for r in busy(sc, st)]
        out = []
        for p in sorted(people, key=lambda q: (q['pid'] not in lit, q['pid'] not in key, rank[q['pid']])):
            pid = p['pid']; hl = pid in lit
            if sc.labels != 'all' and pid not in sc.labels and not hl:
                continue
            size = int(max(16, min(25, p['tall'] * 0.155)) * (1.2 if hl else 1) * (1.15 if VERT else 1))
            lb = label_img(pid, size, hl)
            w, h = lb.size
            head = p['sy'] - p['up'] - p['tall'] * (0.62 if abs(p['v'][10]) >= 40 else 0.93) - p['v'][9] * p['tall'] / figure.TALL
            above = (p['sx'] - w / 2, head - h - 3, p['sx'] + w / 2, head - 3)
            below = (p['sx'] - w / 2, p['sy'] + p['tall'] * 0.05 + 2, p['sx'] + w / 2, p['sy'] + p['tall'] * 0.05 + 2 + h)
            if above[2] < 0 or above[0] > W:
                continue
            if hl:      # always there; two of them side by side make room for each other
                x0, y1 = above[0], above[3]
                for (a0, b0, a1, b1), _ in taken:
                    beside = min(x0 + w, a1) - max(x0, a0)
                    if (a0, b0, a1, b1) in [q for q, _ in out] and beside > 0 and y1 > b0 and y1 - h < b1:
                        y1 -= (y1 - b0 + 2) * min(1, beside / 40)
                places = [((x0, y1 - h, x0 + w, y1), 1.0)]
            else:
                others = [(r, 0.8) for q, r in faces.items() if q != pid]
                a = room(above, taken + others)
                b = room(below, taken + others) * (1 - a)
                places = [(above, a), (below, b)]
            for r, a in places:
                if a > 0.03:
                    taken.append(((r[0] - 3, r[1] - 3, r[2] + 3, r[3] + 3), a))
                    out.append((taken[-1][0], None))
                    pic = label_img(pid, size, hl, round(16 * a * (1 if hl or pid in key else 1 - night)))
                    put(img, pic, (int(r[0]), int(r[1])))
                    if a > 0.3:
                        self.names.append(r)

    # ---------------------------------------------------------- overlays
    def ground_ov(self, d, sc, o, st, t):
        a = fade(st, o, o.get('fi', 0.35), o.get('fo', 0.35))
        col = o.get('col', YEL)
        col = col[:3] + (int(col[3] * a),)
        typ = o['type']
        def P(p):
            return sc.ppos(p, t) if isinstance(p, str) else p
        if typ == 'arrow':
            pts = o.get('pts')
            if pts is None:
                pts = curve(P(o['a']), P(o['b']), o.get('bend', 0))
            grow = o.get('grow', 0.6)
            prog = min(1, (st - o['t0']) / grow) if grow else 1
            ground_arrow(d, pts, col, o.get('w', 0.42), o.get('dashed', False), True, prog, o.get('glow', True), o.get('head', 1.0), st * 1.6)
        elif typ == 'zone':
            poly = [tp(*P(p)) for p in o['poly']]
            fa = o.get('fill', 70)
            pul = 1.0
            if o.get('pulse'):
                pul = 0.75 + 0.25 * math.sin(st * 6)
            d.polygon(poly, fill=col[:3] + (int(fa * a * pul),), outline=col[:3] + (int(220 * a),), width=3)
        elif typ == 'ring':
            x, y = P(o['p'])
            r = o.get('r', 1.3)
            pr = 1 + 0.12 * math.sin(st * 7)
            for rr, al, wd in ((r * pr, 255, 5), (r * pr * 1.5, 90, 3)):
                x0, y0 = tp(x - rr, y - rr); x1, y1 = tp(x + rr, y + rr)
                d.ellipse([x0, y0, x1, y1], outline=col[:3] + (int(al * a),), width=wd)
            x0, y0 = tp(x - r, y - r); x1, y1 = tp(x + r, y + r)
            d.ellipse([x0, y0, x1, y1], fill=col[:3] + (int(o.get('fill', 60) * a),))
        elif typ == 'circle':
            x, y = P(o['p'])
            r = o['r'] * (min(1, (st - o['t0']) / 0.5) if o.get('grow', True) else 1)
            x0, y0 = tp(x - r, y - r); x1, y1 = tp(x + r, y + r)
            d.ellipse([x0, y0, x1, y1], fill=col[:3] + (int(o.get('fill', 50) * a),), outline=col[:3] + (int(230 * a),), width=4)
        elif typ == 'line':
            pts = [P(p) for p in o['pts']]
            prog = min(1, (st - o['t0']) / o.get('grow', 0.5))
            n = len(pts)
            upto = prog * (n - 1)
            out = []
            for i in range(n):
                if i <= upto:
                    out.append(pts[i])
            k = int(upto)
            if k < n - 1:
                f = upto - k
                out.append((lerp(pts[k][0], pts[k + 1][0], f), lerp(pts[k][1], pts[k + 1][1], f)))
            tpts = [tp(*p) for p in out]
            if len(tpts) > 1:
                d.line(tpts, fill=col[:3] + (int(80 * a),), width=int(1.4 * GS))
                d.line(tpts, fill=col, width=int(0.3 * GS))
            for p in out[:int(upto) + 1]:
                x0, y0 = tp(p[0] - 0.5, p[1] - 0.5); x1, y1 = tp(p[0] + 0.5, p[1] + 0.5)
                d.ellipse([x0, y0, x1, y1], fill=col)
        elif typ == 'measure':
            a_, b_ = P(o['a']), P(o['b'])
            grow = ease((st - o['t0']) / 0.5)
            b_ = lerp(a_[0], b_[0], grow), lerp(a_[1], b_[1], grow)
            L = math.dist(a_, b_) or 1
            nx, ny = -(b_[1] - a_[1]) / L * 0.7, (b_[0] - a_[0]) / L * 0.7
            for p, q in ((a_, b_), ((a_[0] - nx, a_[1] - ny), (a_[0] + nx, a_[1] + ny)), ((b_[0] - nx, b_[1] - ny), (b_[0] + nx, b_[1] + ny))):
                d.line([tp(*p), tp(*q)], fill=col, width=int(0.24 * GS))
        elif typ == 'band':
            # translucent band between two lines of players
            pa = [P(p) for p in o['a']]; pb = [P(p) for p in o['b']]
            poly = [tp(*p) for p in pa + pb[::-1]]
            d.polygon(poly, fill=col[:3] + (int(o.get('fill', 50) * a),))

    def screen_ov(self, img, sc, o, st, t, cam):
        a = fade(st, o, 0.25, 0.25)
        def P(p):
            return sc.ppos(p, t) if isinstance(p, str) else p
        typ = o['type']
        if typ in ('tag', 'pulse_tag'):
            x, y = P(o['p'])
            z = o.get('z', 3.4)
            if isinstance(o['p'], str):     # close above the head; a name label needs more room
                z *= getattr(cam, 'k', 1) * (0.76 if NAMES == 'shirt' and hasattr(cam, 'F') else 1)
            sx, sy, zc = cam.project(x + o.get('dx', 0), y + o.get('dy', 0), z)
            bg = o.get('bg', (255, 214, 0)); fg = o.get('fg', (10, 10, 10))
            size = o.get('size', 30)
            if typ == 'pulse_tag':
                size = int(size * (1 + 0.05 * math.sin(st * 8)))
            if isinstance(o['p'], str) and hasattr(cam, 'F'):   # a note about a player sits above the names, not on them
                half = font(BCB, size).getlength(say(o['text'])) / 2
                for x0, y0, x1, y1 in sorted(self.names, key=lambda r: -r[3]):
                    beside = min(sx + half, x1) - max(sx - half, x0)
                    if beside > 0 and y0 < sy and y1 > sy - size * 1.6:
                        sy -= (sy - y0 + 4) * min(1, beside / 40)
                sy = max(sy, min(100 + size * 1.6, cam.project(x, y, z)[1]))
            top = (345 if VERT else 14) + size * 1.7
            if hasattr(cam, 'F') and cam.project(x, y)[1] > top:      # never cut off by the edge of the picture or the headline
                half = font(BCB, size).getlength(say(o['text'])) / 2 + size
                if not VERT:       # nor behind the score or the channel name
                    top += 90 * min(1, max(0, 530 - sx + half, sx + half - W + 510) / 60)
                right = sx + half - W + 350      # nor behind the PAUSED badge
                top += (92 if VERT else 62) * min(1, max(0, right) / 60)
                if cam.project(x, y)[1] > top:
                    sy = max(sy, top)
            text_tag(img, sx, sy, o['text'], bg, fg, size, a, pointer=o.get('pointer', True))
        elif typ == 'ghost':  # where a player really was, `back` seconds of match time ago
            x, y = sc.ppos(o['p'], t - o['back'])
            if math.dist((x, y), sc.ppos(o['p'], t)) < 1.5:
                return
            sx, sy, _ = cam.project(x, y)
            if hasattr(cam, 'F'):
                tall = (sy - cam.project(x, y, 2.2)[1]) * cam.k
                sp, (ox, oy) = figure_of(o['p'], figure.posture('idle', seed=3, turn=-1 if sc.facing(o['p'], t) else 1), tall)
                sp = sp.copy()
                sp.putalpha(sp.getchannel('A').point(lambda v: int(v * 0.42 * a)))
                put(img, sp, (int(sx - ox), int(sy - oy)))
                sy += 30
            else:
                ImageDraw.Draw(img).ellipse([sx - 25, sy - 25, sx + 25, sy + 25], outline=(255, 255, 255, int(170 * a)), width=4)
                sy += 58
            text_tag(img, sx, sy, o.get('text', 'WAS HERE'), (60, 66, 82), (255, 255, 255), 22, a * 0.9, pointer=False)
        elif typ == 'measure':
            (x0, y0), (x1, y1) = P(o['a']), P(o['b'])
            if cam.project(x0, y0)[2] > 0.6 or cam.project(x1, y1)[2] > 0.6:
                q = o.get('at', 0.5)
                sx, sy, _ = cam.project(lerp(x0, x1, q), lerp(y0, y1, q))
                col = o.get('col', YEL)[:3]
                text_tag(img, sx, sy, metres(math.dist((x0, y0), (x1, y1))), col, (10, 10, 10) if sum(col) > 420 else (255, 255, 255), o.get('size', 34), a, 'mm', False)
        elif typ == 'eye':
            d = ImageDraw.Draw(img)
            x, y = P(o['p'])
            bx, by, bz = sc.ball_pos(t)
            p0 = cam.project(x, y, 1.7 * getattr(cam, 'k', 1))[:2]; p1 = cam.project(bx, by, bz + 0.1)[:2]
            n = 18
            for i in range(0, n, 2):
                q0 = (lerp(p0[0], p1[0], i / n), lerp(p0[1], p1[1], i / n))
                q1 = (lerp(p0[0], p1[0], (i + 1) / n), lerp(p0[1], p1[1], (i + 1) / n))
                d.line([q0, q1], fill=(255, 90, 90, int(230 * a)), width=3)
            # eye icon
            ex, ey = p0[0], p0[1] - 34
            d.ellipse([ex - 14, ey - 8, ex + 14, ey + 8], fill=(255, 255, 255, int(240 * a)), outline=(200, 30, 30, int(255 * a)), width=3)
            d.ellipse([ex - 5, ey - 5, ex + 5, ey + 5], fill=(20, 20, 20, int(255 * a)))
        elif typ == 'xmark':
            d = ImageDraw.Draw(img)
            x, y = P(o['p'])
            sx, sy, zc = cam.project(x, y, o.get('z', 1.0))
            r = o.get('r', 18)
            d.ellipse([sx - r - 6, sy - r - 6, sx + r + 6, sy + r + 6], fill=(200, 20, 20, int(230 * a)))
            d.line([sx - r * 0.6, sy - r * 0.6, sx + r * 0.6, sy + r * 0.6], fill=(255, 255, 255, int(255 * a)), width=6)
            d.line([sx - r * 0.6, sy + r * 0.6, sx + r * 0.6, sy - r * 0.6], fill=(255, 255, 255, int(255 * a)), width=6)
