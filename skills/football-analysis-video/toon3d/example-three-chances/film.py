"""Three chances, drawn: the men run and shoot like recorded players, the picture looks like a clean drawing."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', 'real3d')]
import numpy as np
from PIL import Image, ImageDraw
from rig import *
from stage import *
import moves as M
from moves import IX
import look2d as L, clip3d as C, functools
W, H, FPS = 1080, 1920, 30
rad = math.radians
turn = lambda ax, a: _axis(ax, a)
def _axis(ax, a): x, y, z = np.array(ax, float) / np.linalg.norm(ax); K_ = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + math.sin(a) * K_ + (1 - math.cos(a)) * K_ @ K_
S = Stage(W, H)
R_, B = 'real-madrid-2017', 'barcelona-2017'
D1, D2, D3, F1, F2, F3 = '#8a5a3c', '#a9704a', '#6b452f', '#e8b592', '#dca27c', '#f0c4a4'
mk = S.player
T_ = dict(
    MAR=mk(R_, 'MARCELO', 12, skin=D2, hair='#171110', puff=.075, curl=1, boot='#3fe04a', height=1.74),
    MOD=mk(R_, 'MODRIC', 19, skin=F3, hair='#b98a4e', puff=.03, boot='#ff7a3c', height=1.72),
    KRO=mk(R_, 'KROOS', 8, skin=F3, hair='#d8b36a', boot='#f4f6f8', height=1.83),
    KOV=mk(R_, 'KOVACIC', 16, skin=F1, hair='#5a3d28', boot='#3ad0ff', height=1.78),
    NAC=mk(R_, 'NACHO', 6, skin=F1, hair='#1d1512', beard='#2b1d16', boot='#ff7ac8', height=1.80),
    CAR=mk(R_, 'CARVAJAL', 2, skin=F1, hair='#3a271b', beard='#5a3b26', boot='#ffd23c', height=1.73),
    NAV=mk('keeper-green', 'NAVAS', 1, body='keeper', skin=F2, hair='#1d1512', boot='#20222a', height=1.85),
    ROB=mk(B, 'S. ROBERTO', 20, skin=F1, hair='#2c1d15', beard=None, puff=.02, height=1.78),
    MES=mk(B, 'MESSI', 10, skin=F1, hair='#5a3520', beard='#8f5630', puff=.02, height=1.70, under='#2f74cf'),
    GOM=mk(B, 'ANDRÉ GOMES', 21, skin=F2, hair='#1d1512', beard='#2b1d16', puff=.02, height=1.88, boot='#ff7a3c'),
    ALB=mk(B, 'JORDI ALBA', 18, skin=F1, hair='#2a1b13', height=1.70, boot='#ffd23c'),
    MSH=mk('barcelona-undershirt', '', 10, skin=F1, hair='#5a3520', beard='#8f5630', puff=.02, height=1.70, long=True),
    SUA=mk(B, 'SUÁREZ', 9, skin=F2, hair='#1d1512', height=1.82, boot='#f4f6f8'),
    REF=mk('referee-yellow', '', 0, skin=F2, hair='#2b1d16', height=1.80, boot='#15161b'))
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
    SUA=[(0, 6, -2), (5, 21, 1), (8, 34.5, 3.8), (11, 43.6, 3.6)],
    REF=[(0, -20, 5), (3, -9, 4), (5, 0, 2), (7, 10, 0), (9, 20, -2), (11, 28.5, -6), (12.4, 31, -7)])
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
    elif n == 'ALB' and T > 10.0:          # he hooks it back with the left foot
        S_, h, up = M.clip('shot', (T - 10.45) * .9); aim = math.atan2(SPOT[0] - p[0], SPOT[2] - p[1]); u = ss(10.05, 10.32, T) * (1 - ss(10.75, 11.1, T)); d = (aim - .55 - yaw + math.pi) % (2 * math.pi) - math.pi; yaw += d * u; R = M.blend(R, S_, u); air = air * (1 - u) + up * u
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



def one(n, T, more=None):
    R, air, p, yaw, whole = man(n, T, more); return (T_[n], float(p[0]), float(p[1]), 0.0, dict(turns=M.turned(R, yaw), air=air, whole=whole))


def everyone(T, skip=(), more={}): return [one(n, T, more.get(n)) for n in K if n not in skip and not (n == 'REF' and 'noref' in skip)]


# ------------------------------------------------ people round the pitch: photographers, stewards, the bench. All made up.
CREW = dict(
    PH1=mk('press', '', 0, skin=F1, hair='#3a271b', long=True, pants='#2b2e3a', boot='#23252e', height=1.80), PH2=mk('press', '', 0, skin=D2, hair='#171110', beard='#171110', long=True, pants='#3b3f4c', boot='#23252e', height=1.76),
    PH3=mk('press', '', 0, skin=F3, hair='#8f8a86', long=True, pants='#23252e', boot='#15161b', height=1.72), ST1=mk('steward', '', 0, skin=F2, hair='#1d1512', long=True, pants='#23252e', boot='#15161b', height=1.84), ST2=mk('steward', '', 0, skin=D1, hair='#171110', long=True, pants='#23252e', boot='#15161b', height=1.80),
    COA=mk('coach', '', 0, skin=F1, hair='#8a8580', puff=.024, long=True, pants='#1d2030', boot='#15161b', height=1.82), SUB=mk('bench', '', 0, skin=F2, hair='#2c1d15', long=True, pants='#2b2550', boot='#f4f6f8', height=1.80), SU2=mk('bench', '', 0, skin=D3, hair='#171110', long=True, pants='#2b2550', boot='#f4f6f8', height=1.84))
KNEEL = P(hp=2, lean=14, Lsw=88, Lkn=92, Lan=-4, Rsw=4, Rkn=96, Ran=34, Las=62, Laa=34, Lel=104, Ras=58, Raa=34, Rel=108)
WATCH = P(lean=1, Lab=8, Rab=8, Laa=20, Raa=20, Las=26, Ras=26, Lel=58, Rel=58)
SHOUT = P(lean=9, twist=12, Lab=10, Rab=10, Lsw=10, Rsw=-6, Lkn=10, Rkn=8, Laa=88, Las=62, Lel=10, Raa=36, Ras=40, Rel=88)
SHOCK = P(lean=-4, Lab=8, Rab=8, Laa=118, Raa=118, Las=30, Ras=30, Lel=128, Rel=128)
CREW_AT = [('PH%d' % (i % 3 + 1), 55.35 + .25 * (i % 2), z, 'kneel') for i, z in enumerate((-21.5, -19.6, -17.9, -14.6, -12.9, -10.2, -8.4, -6.3, 6.1, 7.9, 9.4, 12.6, 14.4, 17.7, 19.5))]
CREW_AT += [('ST%d' % (i % 2 + 1), 59.0, z, 'watch') for i, z in enumerate((-24, -13.5, -3.2, 7.4, 17.8))] + [('ST%d' % (i % 2 + 1), x, sg * 40.4, 'watch') for i, (x, sg) in enumerate((x, sg) for sg in (-1, 1) for x in (-38, -23, -8, 9, 24, 39))]
CREW_AT += [('COA', -11.5, -35.6, 'shout'), ('SUB', -14.6, -36.9, 'watch'), ('SU2', -16.0, -37.1, 'watch'), ('SUB', -17.6, -36.8, 'watch'), ('SU2', -8.2, -37.0, 'watch')]


def box(p, yaw, size, tip=0.0): m = np.eye(4); m[:3, :3] = M.rotY(yaw) @ turn((1, 0, 0), tip) @ np.diag(size); m[:3, 3] = p; return m


def crew(cam, t, look_at=(0, 0), shock=False):
    """The people round the pitch that this camera can see -> (people, props)."""
    A, B_ = [], []
    for i, (n, x, z, what) in enumerate(CREW_AT):
        d = math.hypot(x - cam.eye[0], z - cam.eye[2]); q = cam.project((x, .9, z), W, H); m = 900 / max(d, .5) + 60
        if q is None or not -m < q[0] < W + m or not -2 * m < q[1] < H + 2 * m or d < 1.3: continue
        pose = dict(dict(kneel=KNEEL, watch=WATCH, shout=SHOUT)[what]); k = math.sin(t * (1.1 + .13 * (i % 5)) + i * 1.7); yaw = math.atan2(look_at[0] - x, look_at[1] - z) if what != 'watch' or abs(z) < 38 else math.atan2(0, -z) + .25 * k
        if what == 'kneel': pose['lean'] += 2 * k
        elif shock and what != 'kneel' and n[:2] != 'ST': pose = dict(SHOCK); pose['lean'] += 2 * k
        elif what == 'shout': pose['Laa'] += 16 * math.sin(t * 6); pose['Raa'] += 14 * math.sin(t * 6 + .6)
        else: pose['lean'] += 1.5 * k
        if what == 'kneel': pose['whole'] = True
        A.append((CREW[n], x, z, yaw, pose))
        if what == 'kneel' and d < 45:          # the camera with its long lens in front of the face
            f = np.array([math.sin(yaw), 0, math.cos(yaw)]); CREW[n].rig.solve(x, z, yaw, pose, CREW[n].scale); h = CREW[n].rig.world['Head'][0] + f * .24 + [0, .06, 0]; B_ += [('box', box(h, yaw, (.15, .11, .09)), '#1b1d26'), ('box', box(h + f * .17, yaw, (.085, .085, .26)), '#e9e9ee' if i % 3 == 0 else '#2c2f3b'), ('box', box(h + f * .31, yaw, (.10, .10, .04)), '#14151c')]
    return A, B_


def spin(T):
    p = ball(T); return (p[2] / .11 * 57.3 % 360, 0, -p[0] / .11 * 57.3 % 360)
