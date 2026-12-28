"""Three chances: Real Madrid 2-3 Barcelona, 23 April 2017, last goal. Every shot is a function of its own time."""
import sys, math, json, os
FOLDER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(FOLDER, '..'))
import numpy as np
from PIL import Image, ImageDraw
from rig import *
from stage import *
import look2d as L, clip3d as C
W, H, FPS = 1080, 1920, 30
rad = math.radians
S = Stage(W, H)
R, B = 'real-madrid-2017', 'barcelona-2017'
D1, D2, D3, F1, F2, F3 = '#8a5a3c', '#a9704a', '#6b452f', '#e8b592', '#dca27c', '#f0c4a4'
mk = S.player
T_ = dict(
    MAR=mk(R, 'MARCELO', 12, skin=D2, hair='#171110', puff=.075, curl=1, boot='#3fe04a', height=1.74),
    MOD=mk(R, 'MODRIC', 19, skin=F3, hair='#b98a4e', puff=.03, boot='#ff7a3c', height=1.72),
    KRO=mk(R, 'KROOS', 8, skin=F3, hair='#d8b36a', boot='#f4f6f8', height=1.83),
    KOV=mk(R, 'KOVACIC', 16, skin=F1, hair='#5a3d28', boot='#3ad0ff', height=1.78),
    NAC=mk(R, 'NACHO', 6, skin=F1, hair='#1d1512', beard='#2b1d16', boot='#ff7ac8', height=1.80),
    CAR=mk(R, 'CARVAJAL', 2, skin=F1, hair='#3a271b', beard='#5a3b26', boot='#ffd23c', height=1.73),
    NAV=mk('keeper-green', 'NAVAS', 1, body='keeper', skin=F2, hair='#1d1512', boot='#20222a', height=1.85),
    ROB=mk(B, 'S. ROBERTO', 20, skin=F1, hair='#2c1d15', beard=None, puff=.02, height=1.78),
    MES=mk(B, 'MESSI', 10, skin=F1, hair='#5a3520', beard='#8f5630', puff=.02, height=1.70, long=True),
    GOM=mk(B, 'ANDRÉ GOMES', 21, skin=F2, hair='#1d1512', beard='#2b1d16', puff=.02, height=1.88, boot='#ff7a3c'),
    ALB=mk(B, 'JORDI ALBA', 18, skin=F1, hair='#2a1b13', height=1.70, boot='#ffd23c'),
    SUA=mk(B, 'SUÁREZ', 9, skin=F2, hair='#1d1512', height=1.82, boot='#f4f6f8'))
# places by match time, metres. Rebuilt from match reports: who passes to whom and roughly where is reported, the exact spots are ours.
K = dict(
    ROB=[(0, -34, 20), (1.3, -24.5, 17.6), (2.2, -17.6, 16.3), (3.0, -11.5, 14.6), (5, 3, 10), (6.3, 11.5, 6.5), (9, 26, 8), (12, 33, 10)],
    MOD=[(0, -25.5, 13.5), (1.3, -23.6, 16.2), (2.4, -20.5, 15.4), (5, -6, 8), (12, 22, 3)],
    MAR=[(0, -9.5, 20.5), (2.0, -13.4, 17.4), (2.7, -13.2, 16.2), (3.3, -11.0, 15.8), (4.4, -6, 14), (8, 17, 10), (12, 34, 9)],
    KOV=[(0, 8, 3), (5, 19, 3), (8, 33, 2), (11, 44.8, 1.6)], KRO=[(0, 0, -3), (4, 9, -3), (6.3, 14.5, -3.4), (8, 23, -4), (11, 35.5, -8)],
    NAC=[(0, 20, -5), (5, 28, -3), (8, 38, -3), (11, 45.5, -3.2)], CAR=[(0, 14, -17), (5, 21, -17), (8, 31, -18), (10.4, 38, -17.2), (12, 41, -14)],
    NAV=[(0, 47, 0), (8, 50, -.6), (11.2, 50.6, -.9), (12, 50.8, -1.2)],
    GOM=[(0, -12, -8), (3, 0, -8.4), (6.4, 16.5, -8.4), (7.3, 19.6, -9), (8.5, 22.6, -9.8), (12, 35, -8)],
    ALB=[(0, -16, -27), (4, 4, -27), (8.4, 26.5, -25), (9.9, 36.4, -23.0), (10.5, 39.2, -21.6), (12, 42, -20)],
    MES=[(0, -8, 6), (4, 4, 4), (7, 15.5, 1.5), (9, 25.8, -1.2), (10.6, 34.4, -2.6), (11.25, 37.4, -3.3), (12.2, 39.8, -4.2)],
    SUA=[(0, 6, -2), (5, 21, 1), (8, 34.5, 3.8), (11, 43.6, 3.6)])
BALL = [(0, 'ROB'), (6.35, 'ROB'), (7.15, 'GOM'), (8.6, 'GOM'), (9.85, 'ALB'), (10.45, 'ALB'), (11.27, 'MES')]
GOAL = np.array([52.7, .55, -3.05])


def head(n, T):
    a, b = path(K[n], T - .06), path(K[n], T + .06)
    v = (b - a) / .12
    return math.atan2(v[0], v[1]), float(np.hypot(*v))


def foot(n, T):
    y, sp = head(n, T); p = path(K[n], T); r = .62 + .28 * abs(math.sin(T * 5.2)) * min(1, sp / 6)
    return np.array([p[0] + math.sin(y) * r, .115, p[1] + math.cos(y) * r])


def ball(T):
    if T >= 11.27:
        u = min(1, (T - 11.27) / .82); a = foot('MES', 11.27); p = a + (GOAL - a) * u; p[1] = .115 + .44 * u + .55 * math.sin(math.pi * u) * .5
        if T > 12.09:
            q = T - 12.09; p = GOAL + np.array([min(1.3, q * 6), -min(.43, 4 * q * q), .1 * q])
        return p
    for (t0, a), (t1, b) in zip(BALL, BALL[1:]):
        if t0 <= T < t1:
            if a == b:
                return foot(a, T)
            u = (T - t0) / (t1 - t0); u = 1 - (1 - u) ** 1.35
            p = foot(a, t0) * (1 - u) + foot(b, t1) * u; p[1] = .115
            return p
    return foot('ROB', 0)


def roll(T):
    p = ball(T)
    return (p[2] * 500, 20, -p[0] * 500)


SHUFFLE = P(lean=14, Lab=12, Rab=12, Lsw=20, Rsw=20, Lkn=36, Rkn=36, Lan=-12, Ran=-12, Laa=34, Raa=34, Las=14, Ras=14, Lel=45, Rel=45, hp=2)
STAND = P(Lab=7, Rab=7, Lkn=10, Rkn=10, Lsw=5, Rsw=5, Laa=16, Raa=16, Lel=22, Rel=22)
LUNGE = P(lean=-10, twist=-14, hp=20, Rsw=64, Rkn=8, Ran=14, Rab=2, Lsw=10, Lkn=72, Lan=-14, Las=30, Laa=62, Lel=30, Ras=-44, Raa=50, Rel=30)
GRAB = P(lean=24, twist=10, hp=4, Lsw=34, Lkn=40, Rsw=-26, Rkn=46, Ran=26, Ras=86, Raa=8, Rel=10, Rat=-10, Las=-10, Laa=40, Lel=60)
HOLD = P(lean=12, twist=8, hp=16, hyw=24, Lsw=22, Lkn=34, Lan=-10, Rsw=6, Rkn=30, Rab=12, Lab=12, Laa=48, Raa=52, Lel=50, Rel=45, Las=10, Ras=-6)
CROSS_ = P(lean=6, twist=-22, hy=-14, hp=20, Lsw=58, Lkn=22, Lan=24, Lab=-4, Rsw=-10, Rkn=26, Ran=6, Laa=40, Las=-46, Lel=30, Raa=64, Ras=38, Rel=30)
SHOT0 = P(lean=8, twist=24, hy=16, roll=-6, hp=24, Lsw=-42, Lkn=92, Lan=34, Lab=12, Rsw=20, Rkn=26, Ran=-6, Rab=-2, Ras=42, Raa=64, Rel=25, Las=-34, Laa=46, Lel=34)
SHOT1 = P(lean=12, twist=-10, hy=-6, roll=-9, hp=30, Lsw=32, Lkn=16, Lan=30, Lab=12, Rsw=2, Rkn=30, Ran=-16, Rab=-6, Ras=-10, Raa=68, Rel=28, Las=10, Laa=50, Lel=40)
SHOT2 = P(lean=8, twist=-28, hy=-24, roll=-4, hp=8, Lsw=74, Lkn=10, Lan=20, Lab=-8, Rsw=-8, Rkn=14, Ran=8, Ras=-38, Raa=50, Rel=40, Las=36, Laa=40, Lel=45)
DIVE = P(lean=6, tip=74, air=.30, hp=-8, Lsw=30, Lkn=50, Rsw=-4, Rkn=20, Rab=18, Ran=30, Laa=120, Las=40, Lel=16, Raa=158, Ras=12, Rel=6)
JOY = P(lean=-8, hp=-18, Lsw=10, Lkn=14, Rsw=-6, Rkn=12, Laa=118, Raa=118, Las=16, Ras=16, Lel=22, Rel=22, Lab=8, Rab=8)


def guy(n, T, over=(), look_at=None, base=SHUFFLE, stride=2.7):
    """One player at match time T: runs along his path, with extra poses mixed in: over = [(from, full, until, gone, pose)]."""
    yaw, sp = head(n, T)
    p = path(K[n], T)
    r = ss(.4, 2.6, sp)
    pose = mix(base, run(sum(map(ord, n)) * .137 + travelled(K[n], T) / stride, min(1, .35 + sp / 8.5)), r)
    if look_at is not None:
        q = math.atan2(look_at[0] - p[0], look_at[1] - p[1]); d = (q - yaw + math.pi) % (2 * math.pi) - math.pi
        if sp < 2:
            yaw = yaw + d * (1 - r)
        else:
            pose['hyw'] = max(-55, min(55, math.degrees(d) * .7))
    for a, b, c, d, o in over:
        pose = mix(pose, o, ss(a, b, T) * (1 - ss(c, d, T)))
    return (T_[n], float(p[0]), float(p[1]), yaw, pose)


def everyone(T, skip=(), more={}):
    o = dict(MAR=dict(over=[(2.62, 2.88, 3.12, 3.5, LUNGE)]), GOM=dict(over=[(7.1, 7.35, 8.3, 8.6, HOLD)], look_at=path(K['ALB'], T)), ALB=dict(over=[(10.2, 10.45, 10.6, 10.95, CROSS_)]),
             MES=dict(over=[(10.95, 11.12, 11.13, 11.27, SHOT0), (11.12, 11.27, 11.29, 11.42, SHOT1), (11.27, 11.44, 11.7, 12.1, SHOT2)], look_at=ball(T)[[0, 2]] if T < 11 else None),
             NAV=dict(over=[(11.45, 11.95, 99, 100, DIVE)], look_at=ball(min(T, 11.3))[[0, 2]]))
    for n in ('KOV', 'KRO', 'NAC', 'CAR', 'MOD', 'SUA'):
        o[n] = dict(look_at=ball(T)[[0, 2]])
    out = []
    for n in T_:
        if n not in skip:
            q = guy(n, T, **{**o.get(n, {}), **more.get(n, {})})
            if n == 'NAV' and T > 11.4:
                q = (q[0], q[1], q[2] - .9 * ss(11.45, 12.05, T), math.atan2(-1, 0), q[4])
            out.append(q)
    return out
