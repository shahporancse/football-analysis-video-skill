"""Three chances, the realistic version. Who runs where is nearly the same as in toon3d/example-three-chances, but here Marcelo runs beside him and does not lunge, as the match reports say; the men move like recorded players.

    python film.py 10 all            shot 10, every picture of it, as raw/10_0000.png ... (shots here: 1, 3, 5 and 10)
    python film.py 5 6,36,70         only these pictures. A picture that exists is skipped, -f makes it again
    python finish.py out.mp4         words, score, the change from clip to 3D and sound on top

15 to 30 seconds a picture on 4 cores without a graphics card.
"""
import sys, os, time, math
T00 = time.time()
FOLDER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(FOLDER, '..'), os.path.join(FOLDER, '..', '..', 'toon3d')]
from world import *
import moves as M
from moves import CANON, IX
from rig import P, ss, path, lerp
OUT = os.path.join(FOLDER, 'raw')
R_, B = 'real-madrid-2017', 'barcelona-2017'
CAST = dict(
    MAR=(R_, 'MARCELO', 12, dict(height=1.74, skin='#8a5a3c', hair='#0c0807', style='curls', african=.55, boot='#3fe04a', seed=3)), MOD=(R_, 'MODRIC', 19, dict(height=1.72, skin='#eebfa0', hair='#6a4826', style='long', boot='#ff7a3c', seed=4)),
    KRO=(R_, 'KROOS', 8, dict(height=1.83, skin='#efc1a2', hair='#b98f4c', boot='#f4f6f8', seed=5)), KOV=(R_, 'KOVACIC', 16, dict(height=1.78, skin='#e4ae8c', hair='#4a3020', boot='#3ad0ff', seed=6)),
    NAC=(R_, 'NACHO', 6, dict(height=1.80, skin='#dfa885', hair='#1a120e', beard='#3a271c', boot='#ff7ac8', seed=7)), CAR=(R_, 'CARVAJAL', 2, dict(height=1.73, skin='#e2ab89', hair='#33221a', beard='#5a3b26', boot='#ffd23c', seed=8)),
    NAV=('keeper-green', 'NAVAS', 1, dict(height=1.85, skin='#d59b76', hair='#15100d', boot='#20222a', long=True, glove='#e8ecee', seed=9)),
    ROB=(B, 'S. ROBERTO', 20, dict(height=1.78, skin='#e0a987', hair='#3a281a', seed=1)), MES=(B, 'MESSI', 10, dict(height=1.70, skin='#dfa684', hair='#2e1a12', style='swept', beard='#4e2413', full=2.6, under='#2263bd', seed=2)),
    GOM=(B, 'ANDRÉ GOMES', 21, dict(height=1.88, skin='#d8a07c', hair='#17100d', beard='#2b1d16', boot='#ff7a3c', seed=10)), ALB=(B, 'JORDI ALBA', 18, dict(height=1.70, skin='#e2ab89', hair='#241812', boot='#ffd23c', seed=11)),
    SUA=(B, 'SUÁREZ', 9, dict(height=1.82, skin='#d8a07c', hair='#120d0b', boot='#f4f6f8', seed=12)))
K = dict(
    ROB=[(0, -34, 20), (1.3, -24.5, 17.6), (2.2, -17.6, 16.3), (3.0, -11.5, 14.6), (5, 3, 10), (6.3, 11.5, 6.5), (9, 26, 8), (12, 33, 10)],
    MOD=[(0, -25.5, 13.5), (1.3, -23.6, 16.2), (2.4, -20.5, 15.4), (5, -6, 8), (12, 22, 3)],
    MAR=[(0, -12.5, 15.6), (1.0, -17.0, 15.2), (1.7, -17.6, 14.7), (2.3, -15.9, 14.3), (2.8, -13.35, 13.95), (3.3, -10.9, 13.3), (4.4, -6, 12.4), (8, 17, 10), (12, 34, 9)],
    KOV=[(0, 8, 3), (5, 19, 3), (8, 33, 2), (11, 44.8, 1.6)], KRO=[(0, 0, -3), (4, 9, -3), (6.3, 14.5, -3.4), (8, 23, -4), (11, 35.5, -8)],
    NAC=[(0, 20, -5), (5, 28, -3), (8, 37, -2.2), (10.6, 43.4, -1.2), (11.6, 43.9, -1.9), (12.4, 44.2, -2.3)], CAR=[(0, 14, -17), (5, 21, -17), (8, 31, -18), (10.4, 38, -17.2), (12, 41, -14)],
    NAV=[(0, 47, 0), (8, 50, -.6), (11.2, 50.6, -.9), (12, 50.8, -1.2)],
    GOM=[(0, -12, -8), (3, 0, -8.4), (6.4, 16.5, -8.4), (7.3, 19.6, -9), (8.5, 22.6, -9.8), (12, 35, -8)],
    ALB=[(0, -16, -27), (4, 4, -27), (8.4, 26.5, -25), (9.9, 36.4, -23.0), (10.5, 39.2, -21.6), (12, 42, -20)],
    MES=[(0, -8, 6), (4, 4, 4), (7, 15.5, 1.5), (9, 25.8, -1.2), (10.4, 34.6, -2.9), (11.25, 37.5, -3.3), (12.2, 39.4, -3.6)],
    SUA=[(0, 6, -2), (5, 21, 1), (8, 34.5, 3.8), (11, 43.6, 3.6)])
GOAL = np.array([52.7, .55, -3.05]); HIT = 11.27; SPOT = np.array([38.0, .11, -3.45])
P3 = lambda n, T: path(K[n], T)
HOLD = P(lean=-3, twist=10, Laa=70, Las=34, Lel=92, Raa=74, Ras=-34, Rel=66)          # arms up and away: he runs beside him and does not touch him
LUNGE = P(lean=-6, twist=-14, hp=20, Rsw=62, Rkn=10, Ran=12, Rab=2, Lsw=8, Lkn=70, Lan=-14, Las=30, Laa=58, Lel=34, Ras=-40, Raa=46, Rel=34)
READY = P(lean=20, Lab=16, Rab=16, Lsw=28, Rsw=28, Lkn=46, Rkn=46, Lan=-14, Ran=-14, Laa=34, Raa=34, Las=26, Ras=26, Lel=48, Rel=48, hp=-6)
DIVE0 = P(lean=20, roll=-16, Lab=28, Rab=10, Lsw=30, Rsw=40, Lkn=40, Rkn=72, Laa=70, Raa=60, Las=50, Ras=60, Lel=30, Rel=40, hp=0)
DIVE = P(lean=4, tip=78, air=.35, hp=-10, Lsw=26, Lkn=52, Rsw=-6, Rkn=16, Rab=18, Ran=30, Laa=128, Las=26, Lel=14, Raa=158, Ras=12, Rel=8)
LAND = P(lean=6, tip=88, hp=14, Lsw=34, Lkn=64, Rsw=10, Rkn=40, Rab=4, Lab=2, Ran=24, Laa=112, Las=44, Lel=20, Raa=120, Ras=60, Rel=34)
JOY = P(lean=-6, hp=-14, Laa=112, Raa=112, Las=22, Ras=22, Lel=24, Rel=24)
STAND = P(lean=6, Lab=8, Rab=8, Lkn=14, Rkn=14, Lsw=8, Rsw=8, Laa=18, Raa=18, Lel=28, Rel=28)


def heading(n, T):
    v = (path(K[n], T + .08) - path(K[n], T - .08)) / .16; return math.atan2(v[0], v[1]), float(np.hypot(*v))


_run = {}
def stride_of(v): return 2.25 if v < 2.8 else 2.25 + (v - 2.8) * .32
def phase(n, T):
    """How many strides he has run: feet meet the grass where they should."""
    if n not in _run:
        t = np.arange(0, 12.6, .02); v = np.array([heading(n, x)[1] for x in t]); _run[n] = (t, np.cumsum(v / np.array([stride_of(q) for q in v])) * .02 + sum(map(ord, n)) * .137)
    return float(np.interp(T, *_run[n]))


def look(R, yaw, target):
    """Turns head and neck towards a place: target = angle in the world."""
    d = (target - yaw + math.pi) % (2 * math.pi) - math.pi; d = max(-1.15, min(1.15, d)); R = R.copy()
    for p, k in (('Spine1', .12), ('Neck1', .4), ('Head', .75)): R[IX[p]] = M.rotY(d * k) @ R[IX[p]]
    return R


def running(n, T):
    yaw, v = heading(n, T); ph = phase(n, T); (a, ha), (b, hb), (c, hc) = M.cycle('jog', ph), M.cycle('run', ph), M.cycle('sprint', ph); u = ss(2.6, 4.0, v); w = .55 * ss(5.0, 7.5, v); R = M.blend(M.blend(a, b, u), c, w); air = (ha * (1 - u) + hb * u) * (1 - w) + hc * w; r = ss(.5, 2.0, v)
    return M.blend(M.pose(STAND), R, r), air * r, yaw, v


def man(n, T, more=None):
    """-> turns, height above the grass, place, heading of one player at match time T."""
    p = P3(n, T); R, air, yaw, v = running(n, T); b = ball(T); to = math.atan2(b[0] - p[0], b[2] - p[1]); whole = False
    if n == 'MES' and T > HIT - .95:
        aim = math.atan2(*(GOAL - SPOT)[[0, 2]]); S, h, up = M.clip('shot', T - HIT); u = ss(HIT - .85, HIT - .5, T) * (1 - ss(HIT + .42, HIT + .80, T)); d = (aim - yaw + math.pi) % (2 * math.pi) - math.pi; yaw = yaw + d * u
        q = SPOT + M.rotY(aim) @ (h * [1, 0, 1]); R = M.blend(R, S, u); air = air * (1 - u) + up * u; p = p * (1 - u) + q[[0, 2]] * u; w = ss(HIT + .55, HIT + .95, T); J = M.blend(R, M.pose(JOY), w); arms = [IX[k] for k in IX if 'Arm' in k or 'Hand' in k or k == 'Head']; R = R.copy(); R[arms] = J[arms]
    elif n == 'MAR':
        u = ss(2.35, 2.70, T) * (1 - ss(3.3, 3.9, T)); arms = [IX[k] for k in IX if 'Arm' in k or 'Hand' in k]; J = M.blend(R, M.pose(HOLD), .92 * u); R = R.copy(); R[arms] = J[arms]; R = look(R, yaw, to)
    elif n == 'MOD':
        u = ss(1.28, 1.52, T) * (1 - ss(1.78, 2.2, T)); R = M.blend(R, M.pose(LUNGE), u); air *= 1 - u; yaw = yaw + ((to - yaw + math.pi) % (2 * math.pi) - math.pi) * u if u else yaw; R = look(R, yaw, to) if u < .5 else R
    elif n == 'NAV':
        yaw = to; R = M.pose(READY); air = 0; u = ss(HIT + .10, HIT + .30, T); w = ss(HIT + .26, HIT + .62, T)
        if u > 0: R = M.blend(R, M.pose(DIVE0), u); R = M.blend(R, M.pose(DIVE), w); v = ss(HIT + .60, HIT + .84, T); R = M.blend(R, M.pose(LAND), v); air = .42 * math.sin(math.pi * min(1, max(0, (T - HIT - .28) / .56))); whole = True; p = p - [0, 1.15 * ss(HIT + .2, HIT + .9, T)]; yaw = -math.pi / 2
    elif n == 'NAC' and T > HIT - .3: u = ss(HIT - .1, HIT + .28, T) * (1 - ss(HIT + .7, HIT + 1.1, T)); yaw = to if T < HIT else math.atan2(SPOT[0] - p[0], SPOT[2] - p[1]); R = M.blend(R, M.pose({**LUNGE, 'Lsw': 58, 'Lkn': 12, 'Lab': 24, 'Rsw': 6, 'Rkn': 66, 'Lan': 6}), u); air *= 1 - u
    elif n == 'ROB':          # a man with the ball looks down at it
        R = R.copy(); nod = .13 + .08 * math.sin(phase(n, T) * 2 * math.pi)
        for q, k in (('Neck1', .5), ('Head', 1.0)): R[IX[q]] = turn((1, 0, 0), nod * k) @ R[IX[q]]
    else: R = look(R, yaw, to)
    if more: R, air, p, yaw = more(n, T, R, air, p, yaw)
    return R, air, p, yaw, whole


def foot(n, T):
    """Where the ball is while he has it: he pushes it once a stride and catches up."""
    yaw, v = heading(n, T); p = P3(n, T); r = .55 + .42 * abs(math.sin(math.pi * phase(n, T))) * min(1, v / 6); return np.array([p[0] + math.sin(yaw) * r, .11, p[1] + math.cos(yaw) * r])


BALL = [(0, 'ROB'), (6.35, 'ROB'), (7.15, 'GOM'), (8.6, 'GOM'), (9.85, 'ALB'), (10.45, 'ALB'), (HIT, 'MES')]
def ball(T):
    if T >= HIT:
        u = min(1, (T - HIT) / .72); p = SPOT + (GOAL - SPOT) * u; p[1] = .11 + .44 * u + .42 * math.sin(math.pi * u) * .5
        if T > HIT + .72: q = T - HIT - .72; p = GOAL + np.array([min(1.5, q * 7) - .5 * ss(.2, .8, q), -min(.44, 4.4 * q * q), .1 * q])
        return p
    for (t0, a), (t1, b) in zip(BALL, BALL[1:]):
        if t0 <= T < t1:
            if a == b: return foot(a, T)
            u = 1 - (1 - (T - t0) / (t1 - t0)) ** 1.35; p = foot(a, t0) * (1 - u) + (SPOT if b == 'MES' else foot(b, t1)) * u; p[1] = .11; return p
    return foot('ROB', 0)


def rolling(T):
    p = ball(T); return turn((1, 0, 0), p[2] / .11) @ turn((0, 0, 1), -p[0] / .11)


class Film:
    def __init__(self, near, only=None):
        bpy.ops.wm.read_factory_settings(use_empty=True); self.G = Ground(); self.near = near; self.men = {n: Footballer(k, nm, num, near=n in near, **q) for n, (k, nm, num, q) in CAST.items() if not only or n in only}; self.last = {}; self.G.fill_light(); print('built %.0f s' % (time.time() - T00), flush=True)

    def put(self, n, T, dt, fresh, more=None):
        f = self.men[n]; R, air, p, yaw, whole = man(n, T, more); m = f.frames(M.named(M.turned(R, yaw)), CANON); y = -(f.lowest(m) if whole else f.low(m)) + air; at = (p[0], y, p[1]); f.place(m, at, dt=max(dt, 1e-3), sim=n in self.near, first=fresh); self.last[n] = (m, np.array(at)); return m, at

    def scene(self, T, dt, cut=False, more=None, still=False):
        """Everybody at match time T. cut: a new shot, so let the clothes settle first."""
        for n in self.men:
            if cut and n in self.near:
                for i in range(9): self.put(n, T - (9 - i) * .04, .04, i == 0, more)
                self.put(n, T, .04, False, more)
            elif not still or cut: self.put(n, T, dt, cut, more)
        self.G.ball_at(ball(T), rolling(T))
        q = ss(HIT + .70, HIT + .84, T) - .55 * ss(HIT + .95, HIT + 1.6, T); self.G.push_net(1, GOAL + [1.6, .1, 0], .55 * max(0, q)) if T > HIT + .6 else None

    def hide(self, who, on=True):
        f = self.men[who]
        for o in [p[0] for p in f.pieces] + [g['o'] for g in f.moving] + [h[0] for h in f.hairs] + list(f.balls.values()): o.hide_render = on

    def shoot(self, file, eye, at, fov, focus, stop=2.8, roll=0, lawn=None, r=8, clip=.05, power=0):
        self.G.fill_at(eye, at, power); self.G.grass_at(*(lawn if lawn is not None else (at[0], at[2])), r); camera(eye, at, fov, focus, stop, roll).data.clip_start = clip; bpy.context.scene.render.filepath = file; bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- the shots: film time from the start of the shot -> (match time, eye, at, fov, focus, stop, roll)
def lerp3(a, b, u): return np.array(a, float) * (1 - u) + np.array(b, float) * u
FZ, C0, C1 = .50, .78, 1.42


def tvcam(T):          # like a television camera low in the stand, a little ahead of them: both men from the front side, half the picture high
    p, m = P3('ROB', T), P3('MAR', T); c = np.array([lerp(p[0], m[0], .5), .86, lerp(p[1], m[1], .5)]); a, e = math.radians(34), math.radians(12.5); return c + 30 * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]), c, 6.6


def shot1(u):
    T = min(2.80, 2.80 - FZ + u); a = tvcam(T)
    if u < C1: return (T, *a, a[1], 8, 0)
    k = ss(C1, 2.9, u); b = np.array([-18.0, .95, 16.3]), np.array([-13.0, 1.08, 14.4]), 40; at = lerp3(a[1], b[1], k); da, db = a[0] - a[1], b[0] - b[1]; r = math.exp(lerp(math.log(np.linalg.norm(da)), math.log(np.linalg.norm(db)), ss(0, .55, k) ** .8)); f = lambda d: (math.atan2(d[0], d[2]), math.asin(d[1] / np.linalg.norm(d))); (y0, e0), (y1, e1) = f(da), f(db); y, e = lerp(y0, y1, k), lerp(e0, e1, ss(0, .8, k))
    eye = at + r * np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)]); size = lerp(math.tan(math.radians(a[2] / 2)) * np.linalg.norm(da), math.tan(math.radians(b[2] / 2)) * np.linalg.norm(db), k); p = P3('ROB', T); return T, eye, at, math.degrees(2 * math.atan(size / r)), np.array([p[0], 1.0, p[1]]), 5.6 if u < 2.2 else 2.8, 0


S5B, S5C, HIT10 = .95, 1.90, .86
def shot5(u):          # he could pull the shirt and does not: from the front, over his shoulder, then Roberto alone
    if u < S5B: T = 2.62 + .50 * u; p, m = P3('ROB', T), P3('MAR', T); c = (p + m) / 2; return T, np.array([c[0] + 4.0, .85, c[1] + 1.1]), np.array([c[0], 1.02, c[1] + .05]), 38, np.array([p[0], 1.2, p[1]]), 2.8, -2
    if u < S5C: T = 3.05 + .75 * (u - S5B); p, m = P3('ROB', T), P3('MAR', T); d = (p - m) / np.linalg.norm(p - m); return T, np.array([m[0] - 1.75, 1.62, m[1] + .62]), np.array([p[0], 1.05, p[1] + .1]), 46, np.array([p[0], 1.1, p[1]]), 2.8, 1
    T = 3.75 + .8 * (u - S5C); p = P3('ROB', T); return T, np.array([p[0] + 4.6, .7, p[1] - 1.7]), np.array([p[0] + .1, 1.02, p[1] + .1]), 36, np.array([p[0], 1.2, p[1]]), 1.8, 2


def shot10(u):
    hit = HIT10; T = HIT - .105 + .105 * min(1, u / (hit - .06)) if u < hit else HIT + (u - hit) * .55 + .02
    if u < hit: k = u / hit; return T, np.array([SPOT[0] + 3.0 - .25 * k, .24, SPOT[2] - .75]), np.array([SPOT[0] - .1, .84, SPOT[2] + .24]), 42, np.array([SPOT[0] - .2, .9, SPOT[2]]), 4.0, 2          # almost stopped: the ball rolls in from his left and meets the boot
    if u >= 1.95: k = ss(1.95, 2.88, u); return T, np.array([56.35 - .2 * k, .98, -2.35 - .2 * k]), np.array([50.5, .98, -3.0]), 50, np.array([54.0, .4, -3.1]), 5.6, -2          # behind the net: the ball arrives, the man who hit it is far behind
    b = ball(T); d = GOAL - SPOT; d /= np.linalg.norm(d); q = ss(HIT + .1, HIT + .7, T); back = lerp(3.0, 2.1, q); x = b[0] - d[0] * back; s = 47.2; x = x if x < s else s + 1.9 * (1 - math.exp(-(x - s) / 1.9)); w = ss(HIT + .45, HIT + .80, T)          # the camera brakes in front of the keeper and lets the ball go
    eye = np.array([x, b[1] * (1 - w) + .35 * w + lerp(.55, .30, q), (b[2] - d[2] * back + .35) * (1 - w) - 3.32 * w]); return T, eye, np.array([b[0] + d[0] * 4, lerp(1.0, .8, q), b[2] + d[2] * 4 + .15]) * (1 - w) + np.array([54.5, .82, -2.62]) * w, 56 - 12 * w, b, 2.8, 0


def shot3(u):          # Modric sticks a leg out, Roberto is past him
    T = 1.20 + .62 * u; p = P3('ROB', T); k = ss(0, 1.5, u); return T, np.array([-19.4 + .5 * k, .42, 19.4]), np.array([lerp(p[0], -22.6, .25), .98, 16.9]), 42, np.array([p[0], 1.0, p[1]]), 2.2, 2


SHOTS = {1: (shot1, 2.95), 3: (shot3, 1.4), 5: (shot5, 3.5), 10: (shot10, 2.88)}
CUTS = {1: [0], 3: [0], 5: [0, S5B, S5C], 10: [0, HIT10, 1.95]}
NEAR = {1: ('ROB', 'MAR', 'MOD'), 3: ('ROB', 'MOD', 'MAR'), 5: ('ROB', 'MAR', 'MOD'), 10: ('MES', 'NAV')}
FILL = {3: lambda q: 130, 5: lambda q: 130, 10: lambda q: 170 if q[0] <= HIT + .02 else 0, 1: lambda q: 0}          # a soft lamp beside the camera, so that faces are not black under the floodlights


def run(shot, frames, fps, spp, size=(720, 1280), every=1):
    f, n = SHOTS[shot]; F = Film(NEAR[shot]); quality(*size, spp); os.makedirs(OUT, exist_ok=True); last = None
    for i in frames:
        file = f'{OUT}/{shot:02d}_{i:04d}.png'; u = i / fps + 1e-4; q = f(u); T = q[0]; cut = last is None or i - last[1] != 1 or any((i - 1) / fps < c - 1e-3 <= u for c in CUTS[shot][1:])
        if os.path.exists(file) and '-f' not in sys.argv: continue
        if shot == 1 and FZ + 1 / fps < u < C1 and last and os.path.exists(twin := f'{OUT}/01_{i - 1:04d}.png'):          # the frozen picture: the same one again
            import shutil; shutil.copy(twin, file); last = (T, i); continue
        t = time.time(); F.scene(T, 0 if last is None else T - last[0], cut=cut, still=last is not None and abs(T - last[0]) < 1e-6); t1 = time.time(); last = (T, i); p = q[2]; lawn = (p[0], p[2]); lawn = tuple(P3('ROB', T)) if shot == 1 else lawn
        if shot == 1 and not os.path.exists(OUT + '/mask.png') and u > FZ:          # where the players stand, for the change from clip to 3D
            sc = bpy.context.scene; F.G.grass_at(*lawn, 14); off = [o for o in bpy.data.objects if not o.hide_render and o.type in ('MESH', 'CURVE') and not any(o in ([p[0] for p in m.pieces] + [g['o'] for g in m.moving] + [h[0] for h in m.hairs]) for m in F.men.values()) and o != F.G.ball]
            for o in off: o.hide_render = True
            sc.render.film_transparent = True; sc.cycles.samples = 2; F.shoot(OUT + '/mask.png', *q[1:], lawn=lawn, r=14, clip=22); sc.render.film_transparent = False; sc.cycles.samples = spp
            for o in off: o.hide_render = False
        F.shoot(file, *q[1:], lawn=lawn, r=(20 if u < C1 else 32) if shot == 1 else 11, clip=22 if shot == 1 and u < 1.7 else .05, power=FILL[shot](q)); print(shot, i, 'move %.1f render %.1f' % (t1 - t, time.time() - t1), flush=True)


if __name__ == '__main__':
    s = int(sys.argv[1]); fps, spp = 24, int(sys.argv[3]) if len(sys.argv) > 3 else 8; n = round(SHOTS[s][1] * fps); a = sys.argv[2]; frames = range(n) if a == 'all' else range(*[int(x) for x in a.split(':')]) if ':' in a else [int(x) for x in a.split(',')]; run(s, frames, fps, spp)
