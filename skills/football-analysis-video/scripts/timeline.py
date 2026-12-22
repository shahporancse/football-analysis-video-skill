"""Scene runtime: tracks, ball, time-warp, overlays, HUD, frame rendering."""
import os, math, json, functools
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance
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

class Scene:
    def __init__(self, name, duration, voice, voice_at=0.5):
        self.name, self.duration, self.voice, self.voice_at = name, duration, voice, voice_at
        self.tracks = {}
        self.poses = []      # (t0,t1,pid,pose,rot,lift) in play time
        self.ball = []       # segments in play time
        self.warp = [(0, 0), (1000, 1000)]
        self.cam = []        # (t, tx, ty, dist, h, fov, yaw) scene time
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
        se = s if cur['peak'] > 0.5 else 1 - (1 - s) ** 1.6  # ground passes decelerate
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

    def camera(self, st):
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

# ------------------------------------------------------------------ ground overlay drawing (top-down texture space)
def tp(x, y):
    return g2t(x, y)

def ground_arrow(d, pts, col, width_m=0.45, dashed=False, head=True, prog=1.0, glow=True, big=1.0):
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
        dash = 1.4; gap = 0.9
        pos = 0; on = True
        for i in range(len(out) - 1):
            a, b = out[i], out[i + 1]
            sl = math.dist(a, b)
            s = 0
            while s < sl:
                step = min((dash if on else gap) - pos, sl - s)
                if on:
                    p0 = (lerp(a[0], b[0], s / sl), lerp(a[1], b[1], s / sl))
                    p1 = (lerp(a[0], b[0], (s + step) / sl), lerp(a[1], b[1], (s + step) / sl))
                    d.line([tp(*p0), tp(*p1)], fill=col, width=wpx)
                s += step; pos += step
                if pos >= (dash if on else gap) - 1e-6:
                    pos = 0; on = not on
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
    return max(1.0, (62 + 0.86 * real) / real) * CFG.get('player_size', 1.0)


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
            warp_plane(img, A.crowd[(ci + 1) % 3], [(0, 0), (cw * frac, 0), (cw * frac, ch), (0, ch)], [(gx + s_ * 32, -40, 30), (gx + s_ * 32, ymax, 30), (gx, ymax, 1.0), (gx, -7, 1.0)], cam)
        draw_floodlights(img, cam, st)
        if excite:
            d = ImageDraw.Draw(img)
            rng = np.random.default_rng(int(st * 30) + 1000)
            for _ in range(10):
                sx, sy, _ = cam.project(rng.uniform(-30, 135), rng.uniform(-35, -10), rng.uniform(3, 25))
                d.ellipse([sx - 3, sy - 3, sx + 3, sy + 3], fill=(255, 255, 255, 230))
        # ground overlays
        gov = [o for o in sc.ov if o['t0'] <= st <= o['t1'] and o['type'] in ('arrow', 'zone', 'ring', 'line', 'circle', 'band')]
        overlay = None
        if gov:
            gw, gh = A.ground.size
            overlay = Image.new('RGBA', (gw, gh), (0, 0, 0, 0))
            d = ImageDraw.Draw(overlay)
            for o in gov:
                self.ground_ov(d, sc, o, st, t)
        draw_ground(img, A, cam, cam._ty, cam._d, overlay)
        bw, bh = A.boards.size
        warp_plane(img, A.boards, [(0, 0), (bw, 0), (bw, bh), (0, bh)], [(-12, -4, 1.0), (118, -4, 1.0), (118, -4, 0), (-12, -4, 0)], cam)
        ew, eh = A.boards_end.size
        warp_plane(img, A.boards_end, [(0, 0), (ew, 0), (ew, eh), (0, eh)], [(-5, -6, 1.0), (-5, 74, 1.0), (-5, 74, 0), (-5, -6, 0)], cam)
        warp_plane(img, A.boards_end, [(0, 0), (ew, 0), (ew, eh), (0, eh)], [(110, 74, 1.0), (110, -6, 1.0), (110, -6, 0), (110, 74, 0)], cam)
        # objects sorted by depth
        d = ImageDraw.Draw(img)
        objs = []
        for gx, tw in ((0, 1), (105, -1)):
            objs.append((cam.project(gx - tw, 34)[2], 'goal', gx, tw))
        pinfo = {}
        if sc.show_players:
            for pid in sc.tracks:
                x, y = sc.ppos(pid, t)
                if x < -30:
                    continue
                zc = cam.project(x, y)[2]
                objs.append((zc, 'p', pid))
                pinfo[pid] = (x, y, zc)
        bx, by, bz = sc.ball_pos(t)
        objs.append((cam.project(bx, by)[2] - 0.3, 'ball'))
        objs.sort(key=lambda o: -o[0])
        for o in objs:
            if o[1] == 'goal':
                rip = 0.0
                if o[2] in sc.ripple:
                    dtg = t - sc.ripple[o[2]]
                    if 0 <= dtg < 1.6:
                        rip = math.sin(dtg * 9) * math.exp(-dtg * 2.2) * 1.0 + (0.6 if dtg < 0.25 else 0)
                draw_goal(d, cam, o[2], rip, o[3])
            elif o[1] == 'p':
                self.draw_player(img, d, sc, o[2], t, cam)
            else:
                trail = []
                rate = max(0.05, sc.rate(st))
                for k in range(1, 9):
                    trail.append(sc.ball_pos(t - k * 0.035 * min(1.0, rate * 1.0)))
                trail = trail[::-1]
                if math.dist(trail[0][:2], (bx, by)) < 0.4:
                    trail = []
                draw_ball(img, cam, bx, by, bz + min(bz, 2.2) * (cam.k - 1), trail, cam.k)   # a header still meets the head
        # labels
        self.names = []
        if sc.show_players and sc.labels != 'none':
            placed, names = [], []
            for pid, (x, y, zc) in sorted(pinfo.items(), key=lambda kv: kv[1][2]):   # nearest first: names further back make room
                hl = any(a <= st <= b and p == pid for a, b, p in sc.highlights)
                if sc.labels != 'all' and pid not in sc.labels and not hl:
                    continue
                pose, rot, lift = sc.pose_at(pid, t)
                hx, hy, _ = cam.project(x, y, 2.5 * cam.k + lift)
                if rot and abs(rot) >= 60:
                    hx, hy, _ = cam.project(x, y, 1.2 * cam.k + lift)
                size = max(16, min(32, cam.F / zc * 0.42 * cam.k))
                if hl:
                    size = min(38, size * 1.25)
                lb = label_img(pid, int(size), hl)
                if -200 < hx < W + 200 and -100 < hy < H + 100:
                    x0, y1 = hx - lb.width / 2, hy
                    for px0, py0, px1, py1 in sorted(placed, key=lambda r: -r[3]):
                        beside = min(x0 + lb.width, px1) - max(x0, px0)
                        if beside > 0 and y1 > py0 and y1 - lb.height < py1:
                            y1 -= (y1 - py0) * min(1, beside / 40)   # eased in, so a name slides instead of jumping
                    placed.append((x0, y1 - lb.height, x0 + lb.width, y1))
                    names.append((lb, (int(x0), int(y1 - lb.height))))
            self.names = placed
            for lb, at in reversed(names):
                img.alpha_composite(lb, at)
        # screen-space world overlays
        for o in sc.ov:
            if o['t0'] <= st <= o['t1'] and o['type'] in ('tag', 'eye', 'xmark', 'pulse_tag', 'ghost'):
                self.screen_ov(img, sc, o, st, t, cam)
        # freeze tint
        frz = [o for o in sc.hud if o['type'] == 'freeze' and o['t0'] <= st <= o['t1']]
        if frz:
            a = fade(st, frz[0], 0.2, 0.2)
            gray = ImageEnhance.Color(img).enhance(1 - 0.45 * a)
            img = Image.blend(img, gray, 1.0)
        img.alpha_composite(A.vignette)
        # dim
        for t0, t1, al in sc.dim:
            if t0 <= st <= t1:
                a = min(1, (st - t0) / 0.4, (t1 - st) / 0.4)
                img.alpha_composite(Image.new('RGBA', (W, H), (6, 8, 14, int(al * a))))
        return img, cam, t

    # ---------------------------------------------------------- players
    def draw_player(self, img, d, sc, pid, t, cam):
        x, y = sc.ppos(pid, t)
        pose, rot, lift = sc.pose_at(pid, t)
        sx, sy, zc = cam.project(x, y, 0)
        hx, hy, _ = cam.project(x, y, 2.2)
        hp = max(8, int(round((sy - hy) * cam.k / 2) * 2))
        if sx < -200 or sx > W + 200:
            return
        flip = sc.facing(pid, t)
        fr = 0
        if pose == 'run':
            # phase from time & speed
            vx, vy = sc.tracks[pid].vel(t)
            sp = math.hypot(vx, vy)
            fr = int((t * (1.2 + sp * 0.35) * 8)) % 8
        sh = hp * 0.26
        d.ellipse([sx - sh, sy - sh * 0.25, sx + sh, sy + sh * 0.25], fill=(0, 0, 0, 85))
        r = -rot if not flip else rot
        sp_ = sprite(pid, pose, fr, flip, hp, r)
        ly = 0
        if lift:
            ly = (sy - cam.project(x, y, lift)[1])
        if rot and abs(rot) >= 60:
            img.alpha_composite(sp_, (int(sx - sp_.width / 2), int(sy - sp_.height * 0.75 - ly)))
        else:
            img.alpha_composite(sp_, (int(sx - sp_.width / 2), int(sy - sp_.height + hp * 0.035 - ly)))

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
            ground_arrow(d, pts, col, o.get('w', 0.42), o.get('dashed', False), True, prog, o.get('glow', True), o.get('head', 1.0))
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
            z = o.get('z', 3.4) * (getattr(cam, 'k', 1) if isinstance(o['p'], str) else 1)
            sx, sy, zc = cam.project(x + o.get('dx', 0), y + o.get('dy', 0), z)
            bg = o.get('bg', (255, 214, 0)); fg = o.get('fg', (10, 10, 10))
            size = o.get('size', 30)
            if typ == 'pulse_tag':
                size = int(size * (1 + 0.05 * math.sin(st * 8)))
            if isinstance(o['p'], str) and hasattr(cam, 'k'):   # a note about a player sits above the names, not on them
                half = font(BCB, size).getlength(say(o['text'])) / 2
                for x0, y0, x1, y1 in sorted(self.names, key=lambda r: -r[3]):
                    beside = min(sx + half, x1) - max(sx - half, x0)
                    if beside > 0 and y0 < sy and y1 > sy - size * 1.6:
                        sy -= (sy - y0 + 4) * min(1, beside / 40)
                sy = max(sy, min(100 + size * 1.6, cam.project(x, y, z)[1]))
            text_tag(img, sx, sy, o['text'], bg, fg, size, a, pointer=o.get('pointer', True))
        elif typ == 'ghost':  # where a player really was, `back` seconds of match time ago
            x, y = sc.ppos(o['p'], t - o['back'])
            if math.dist((x, y), sc.ppos(o['p'], t)) < 1.5:
                return
            sx, sy, _ = cam.project(x, y)
            if hasattr(cam, 'F'):
                sp = sprite(o['p'], 'idle', 0, sc.facing(o['p'], t), max(8, int((sy - cam.project(x, y, 2.2)[1]) * cam.k / 2) * 2), 0).copy()
                sp.putalpha(sp.getchannel('A').point(lambda v: int(v * 0.42 * a)))
                img.alpha_composite(sp, (int(sx - sp.width / 2), int(sy - sp.height)))
                sy += 30
            else:
                ImageDraw.Draw(img).ellipse([sx - 25, sy - 25, sx + 25, sy + 25], outline=(255, 255, 255, int(170 * a)), width=4)
                sy += 58
            text_tag(img, sx, sy, o.get('text', 'WAS HERE'), (60, 66, 82), (255, 255, 255), 22, a * 0.9, pointer=False)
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
