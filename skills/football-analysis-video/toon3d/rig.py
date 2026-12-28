"""Footballers with a skeleton: body meshes, poses in degrees, and the run cycle.

Coordinates in metres: x along the pitch (-52.5 .. 52.5), y up, z across (-34 .. 34). Yaw 0 looks along +z, 90 along +x.
Pose numbers: lean/twist/roll of the trunk, hy hips turn, hp/hyw head down/turn, air off the ground, tip whole body sideways, back = whole body backwards.
L and R are the player's own left and right: sw leg forward, ab leg out, tw leg turn, kn knee bend, an toes down, as arm forward, aa arm out, at arm turn, el elbow bend.
"""
import math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BONES = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'LeftUpLeg', 'LeftLeg', 'LeftFoot',
         'LeftToeBase', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand', 'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase']
PAR = [-1, 0, 1, 2, 3, 4, 3, 6, 7, 8, 0, 10, 11, 12, 3, 14, 15, 16, 0, 18, 19, 20]
ID = {n: i for i, n in enumerate(BONES)}
PARTS = ['skin', 'eye', 'shirt', 'shorts', 'sock', 'boot', 'glove', 'hair']


def _mirror(half):
    """The joints are symmetrical apart from the first six and the two shoulders."""
    mid, ls, rs, left = half
    return np.array(mid + [ls] + left[:3] + left[3:] + [rs] + [[-x, y, z] for x, y, z in left[:3]] + [[-x, y, z] for x, y, z in left[3:]])


BODY = {
    'slim': dict(h=1.78, hip=.9757, eye=(.0284, 1.6745, .1261), head=((-.0833, 1.5588, -.0442), (.0833, 1.78, .169)), J=_mirror((
        [[-.0015, 1.0231, .0127], [0, 1.1075, .0268], [0, 1.2143, .0075], [0, 1.3365, -.0443], [0, 1.5399, .0144], [.0023, 1.5819, .0215]],
        [.0633, 1.5057, .0161], [-.0635, 1.4956, .0189],
        [[.2026, 1.4382, .0213], [.3748, 1.2378, .0225], [.511, 1.1059, .2189], [.108, .9757, -.0033], [.146, .5196, .0302], [.1987, .0742, .0123], [.1956, .0289, .162]]))),
    'big': dict(h=1.95, hip=1.0872, eye=(.0299, 1.8383, .1325), head=((-.0872, 1.7167, -.0465), (.0872, 1.95, .1773)), J=_mirror((
        [[-.0022, 1.1353, .0153], [0, 1.2441, .0296], [0, 1.3473, .017], [0, 1.4831, -.0452], [0, 1.6959, .0149], [.0024, 1.7411, .0227]],
        [.0667, 1.6602, .0183], [-.0643, 1.6475, .0203],
        [[.2047, 1.5909, .0216], [.407, 1.3628, .0279], [.5541, 1.2189, .2426], [.114, 1.0872, -.0028], [.1541, .5569, .0319], [.2113, .0818, .0062], [.2081, .03, .171]]))),
    'keeper': dict(h=1.91, hip=1.0606, eye=(.0301, 1.7986, .1333), head=((-.0905, 1.677, -.0455), (.0905, 1.91, .18)), J=_mirror((
        [[-.0015, 1.1123, .0137], [0, 1.2019, .028], [0, 1.3204, .0083], [0, 1.4488, -.0449], [0, 1.6591, .0148], [.0021, 1.7023, .0235]],
        [.0668, 1.6231, .0199], [-.066, 1.6135, .0198],
        [[.2094, 1.5543, .0219], [.3998, 1.3333, .0268], [.5405, 1.1972, .2286], [.1125, 1.0606, -.0029], [.1523, .5361, .0315], [.202, .0795, .0082], [.1975, .0298, .1686]]))),
}

BASE = dict(tip=0, back=0, lean=0, twist=0, roll=0, hy=0, air=0, hp=0, hyw=0, Lsw=0, Lab=4, Ltw=0, Lkn=5, Lan=0, Rsw=0, Rab=4, Rtw=0, Rkn=5, Ran=0,
            Las=0, Laa=14, Lat=0, Lel=20, Ras=0, Raa=14, Rat=0, Rel=20)


def P(**o):
    bad = set(o) - set(BASE)
    if bad:
        raise KeyError(f'unknown pose numbers: {sorted(bad)}')
    return {**BASE, **o}


def lerp(a, b, t):
    return a + (b - a) * t


def ss(a, b, x):
    """0 before a, 1 after b, smooth in between."""
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return {k: lerp(a[k], b[k], t) for k in BASE}


def keys(ks, t):
    """ks = [(time, pose), ...]; the pose at time t."""
    if t <= ks[0][0]:
        return ks[0][1]
    for (t0, a), (t1, b) in zip(ks, ks[1:]):
        if t < t1:
            return mix(a, b, ss(t0, t1, t))
    return ks[-1][1]


def _cyc(T, V, x):
    x %= 1.0
    n = len(T)
    for i in range(n):
        a, b = T[i], T[i + 1] if i + 1 < n else 1 + T[0]
        if a <= x < b:
            u = (x - a) / (b - a)
            p0, p1, p2, p3 = (V[(i + j) % n] for j in (-1, 0, 1, 2))
            return p1 + .5 * u * (p2 - p0 + u * (2 * p0 - 5 * p1 + 4 * p2 - p3 + u * (3 * (p1 - p2) + p3 - p0)))
    return V[0]


_K = [0, .12, .3, .45, .6, .75, .9]
_TH, _KN, _AN = [32, 10, -26, -8, 36, 60, 46], [20, 36, 16, 82, 112, 74, 28], [-4, -12, 30, 34, 15, 0, -6]


def run(ph, a=1.0):
    """The run cycle. ph = distance run / stride length (about 2.6 m jogging, 3.4 m sprinting), a = effort 0..1."""
    c = math.sin(2 * math.pi * (ph + .06))
    return P(lean=6 + 9 * a, twist=13 * a * c, hy=-7 * a * c, hp=6, air=.035 * a * max(0, math.sin(4 * math.pi * (ph - .3))),
             Lsw=a * _cyc(_K, _TH, ph), Lkn=8 + a * _cyc(_K, _KN, ph), Lan=a * _cyc(_K, _AN, ph),
             Rsw=a * _cyc(_K, _TH, ph + .5), Rkn=8 + a * _cyc(_K, _KN, ph + .5), Ran=a * _cyc(_K, _AN, ph + .5), Lab=2, Rab=2,
             Las=5 - 48 * a * c, Ras=5 + 48 * a * c, Laa=16, Raa=16, Lel=78 - 14 * c, Rel=78 + 14 * c, Lat=-18, Rat=-18)


def _e(x, y, z, order='YXZ'):
    """Rotation matrix from degrees, applied like three.js: first letter outermost."""
    x, y, z = math.radians(x), math.radians(y), math.radians(z)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    M = {'X': np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]), 'Y': np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]), 'Z': np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])}
    return M[order[0]] @ M[order[1]] @ M[order[2]]


def _slerp(A, B, t):
    """Turn part of the way from rotation A to rotation B."""
    R = A.T @ B
    c = min(1.0, max(-1.0, (np.trace(R) - 1) / 2))
    an = math.acos(c)
    if an < 1e-5:
        return A
    ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * math.sin(an) + 1e-12)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return A @ (np.eye(3) + math.sin(an * t) * K + (1 - math.cos(an * t)) * K @ K)


def _to_down(d):
    """Rotation that turns direction d into straight down."""
    d = d / np.linalg.norm(d)
    b = np.array([0, -1.0, 0])
    v, c = np.cross(d, b), d @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


class Rig:
    """Turns a pose into 22 bone matrices. One per body shape."""

    def __init__(self, body):
        self.B = BODY[body]
        self.J = self.B['J']
        self.al = {}
        for s in ('Left', 'Right'):
            for a, b in (('UpLeg', 'Leg'), ('Leg', 'Foot'), ('Arm', 'ForeArm'), ('ForeArm', 'Hand')):
                self.al[s + a] = _to_down(self.J[ID[s + b]] - self.J[ID[s + a]])

    def solve(self, x, z, yaw, p, scale=1.0, y=0.0):
        I, J, W = ID, self.J, [None] * 22
        if 'turns' in p:          # a moment of a recording (see moves.py): every bone's turn is known
            return self._place(x, z, yaw, self._recorded(p['turns']), p, scale, y)
        hips, chest = _e(p['lean'] * .45, p['hy'], p['roll'] * .5), _e(p['lean'], p['hy'] + p['twist'], p['roll'])
        W[0], W[1], W[2], W[3] = hips, _slerp(hips, chest, .3), _slerp(hips, chest, .65), chest
        W[4], W[5] = _slerp(chest, _e(p['hp'], p['hyw'], 0), .5), _e(p['hp'], p['hyw'], p['roll'] * .4)
        for s, g in (('Left', 1), ('Right', -1)):
            c = s[0]
            th = _e(0, p['hy'], 0) @ _e(-p[c + 'sw'], g * p[c + 'tw'], g * p[c + 'ab'], 'ZYX')
            sn = th @ _e(p[c + 'kn'], 0, 0)
            W[I[s + 'UpLeg']], W[I[s + 'Leg']] = th @ self.al[s + 'UpLeg'], sn @ self.al[s + 'Leg']
            W[I[s + 'Foot']] = W[I[s + 'ToeBase']] = sn @ _e(p[c + 'an'], g * 8, 0)
            ua = chest @ _e(-p[c + 'as'], 0, g * p[c + 'aa'], 'ZXY') @ _e(0, g * p[c + 'at'], 0)
            fa = ua @ _e(-p[c + 'el'], 0, 0)
            W[I[s + 'Shoulder']], W[I[s + 'Arm']] = chest, ua @ self.al[s + 'Arm']
            W[I[s + 'ForeArm']] = W[I[s + 'Hand']] = fa @ self.al[s + 'ForeArm']
        if p['tip'] or p['back']:
            T = _e(-p['back'], 0, p['tip'], 'XZY')
            W = [T @ w for w in W]
        return self._place(x, z, yaw, W, p, scale, y)

    FROM = {'Hips': 'Hips', 'Spine': 'LowerBack', 'Spine1': 'Spine', 'Spine2': 'Spine1', 'Neck': 'Neck1', 'Head': 'Head', 'LeftToeBase': 'LeftFoot', 'RightToeBase': 'RightFoot'}

    def _recorded(self, R):
        import moves          # the recordings, shared with the realistic look (real3d/moves.py, moves.npz)
        return [R[moves.IX[self.FROM.get(n, n)]] @ moves.AL(self, n).T for n in BONES]

    def _place(self, x, z, yaw, W, p, scale=1.0, y=0.0):
        I, J = ID, self.J
        whole = p.get('whole', False); p = {**BASE, **{k: v for k, v in p.items() if k in BASE}}
        pos = [np.zeros(3)] * 22
        for i in range(1, 22):
            pos[i] = pos[PAR[i]] + W[PAR[i]] @ (J[i] - J[PAR[i]])
        low = 9.0
        for s in ('Left', 'Right'):
            f = I[s + 'Foot']
            for dz in (.22, -.05):
                low = min(low, (pos[f] + W[f] @ np.array([0, -J[f][1], dz]))[1])
        if whole or abs(p['tip']) > 20 or abs(p['back']) > 20:
            for n in ('Spine', 'Spine2', 'LeftArm', 'RightArm', 'LeftUpLeg', 'RightUpLeg'):
                low = min(low, pos[I[n]][1] - .14)
        up = np.array([0, -low + p['air'], 0])
        Y = _e(0, math.degrees(yaw), 0)
        M = np.zeros((22, 4, 4), 'f4')
        self.world = {}
        for i in range(22):
            R = Y @ W[i] * scale
            o = Y @ (pos[i] + up) * scale + np.array([x, y, z])
            M[i, :3, :3], M[i, :3, 3], M[i, 3, 3] = R, o - R @ J[i], 1
            self.world[BONES[i]] = (o, Y @ W[i])
        return M


def reach(rig, x, z, yaw, pose, target, side='R', scale=1.0, y=0.0, joint='Hand'):
    """The same pose with one hand at a place in the world, such as a shirt to pull. Returns (pose, how far off in metres)."""
    ks, pose = [side + k for k in ('as', 'aa', 'at', 'el')], dict(pose)
    name, target = {'R': 'Right', 'L': 'Left'}[side] + joint, np.array(target, float)

    def off(v):
        rig.solve(x, z, yaw, {**pose, **dict(zip(ks, v))}, scale, y)
        return float(np.linalg.norm(rig.world[name][0] - target)) + 2e-5 * float(abs(v[2]) + max(0, -v[3]) * 200 + max(0, v[3] - 140) * 200)
    v = np.array([pose[k] for k in ks], float)
    best, step = off(v), 24.0
    while step > .4:
        hit = False
        for i in range(4):
            for d in (step, -step):
                w = v.copy(); w[i] += d; q = off(w)
                if q < best:
                    v, best, hit = w, q, True
        step = step if hit else step / 2
    pose.update(zip(ks, map(float, v)))
    return pose, best


def path(K, t):
    """Smooth position through K = [(time, x, z), ...]."""
    if t <= K[0][0]:
        return np.array(K[0][1:3], float)
    if t >= K[-1][0]:
        return np.array(K[-1][1:3], float)
    q = [np.array(k[1:3], float) for k in K]
    T = [k[0] for k in K]
    i = next(i for i in range(1, len(K)) if t < T[i])

    def vel(j):
        a, b = max(0, j - 1), min(len(K) - 1, j + 1)
        return (q[b] - q[a]) / (T[b] - T[a])
    h = T[i] - T[i - 1]
    u = (t - T[i - 1]) / h
    return ((2 * u ** 3 - 3 * u * u + 1) * q[i - 1] + (u ** 3 - 2 * u * u + u) * h * vel(i - 1) + (-2 * u ** 3 + 3 * u * u) * q[i] + (u ** 3 - u * u) * h * vel(i))


def travelled(K, t, dt=.04):
    """Metres run along K up to time t: feeds the run cycle, so feet don't slide."""
    d, a = 0.0, path(K, K[0][0])
    n = max(1, int((t - K[0][0]) / dt))
    for i in range(1, n + 1):
        b = path(K, K[0][0] + (t - K[0][0]) * i / n)
        d += float(np.hypot(*(b - a)))
        a = b
    return d
