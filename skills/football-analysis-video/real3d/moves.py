"""Movement for the players: recorded runs and shots (moves.npz, from the CMU motion capture database), and hand-made poses for what nobody recorded.

Everything comes out in one form: {part: 3x3 turn}, against a man who stands with his arms straight out, and who faces +z.

    python moves.py <cmu-mocap folder>        makes moves.npz again from the recordings (github.com/una-dinosauria/cmu-mocap), only to add a clip
"""
import os, sys, math
import numpy as np
from mocap import PARTS, read

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'toon3d')); IX = {p: i for i, p in enumerate(PARTS)}
CANON = {**{s + 'Arm': np.array([q, 0, 0.]) for s, q in (('Left', 1), ('Right', -1))}, **{s + 'ForeArm': np.array([q, 0, 0.]) for s, q in (('Left', 1), ('Right', -1))}, **{s + k: np.array([0, -1., 0]) for s in ('Left', 'Right') for k in ('UpLeg', 'Leg')}}
SWAP = [IX[p.replace('Left', '#').replace('Right', 'Left').replace('#', 'Right')] for p in PARTS]; FLIP = np.diag([-1., 1, 1])


def between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v, c = np.cross(a, b), a @ b
    if c < -.9999: return np.diag([-1., 1, -1])
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


def rotY(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def blend(A, B, t):
    """Between two sets of turns (n, 3, 3). Good enough for turns less than about 120 degrees apart."""
    if t <= 0: return A
    if t >= 1: return B
    U, _, V = np.linalg.svd(A * (1 - t) + B * t); D = np.tile(np.eye(3), (len(U), 1, 1)); D[:, 2, 2] = np.linalg.det(U @ V); return U @ D @ V


def canon(m):
    """A recording against the straight pose: feet keep their own rest, it is flat in both."""
    R = m['R'].copy()
    for p, d in CANON.items():
        if p in m['rest']: R[:, IX[p]] = R[:, IX[p]] @ between(d, m['rest'][p])
    return R


def mirrored(R): return FLIP @ R[:, SWAP] @ FLIP


def pack(folder, out):
    """Cuts the clips we use out of the recordings."""
    D = {}
    def level(m, a, b):
        lo = np.minimum.reduce([m['toe'][s][:, 1] for s in ('Left', 'Right')]); fl = np.percentile(lo[2:], 4); return np.maximum(0, lo[a:b] - fl - .012)
    for name, file in (('sprint', '127/127_08'), ('run', '16_45'), ('jog', '16_35')):
        f = os.path.join(folder, 'data', file if '/' in file else '0' + file[:2] + '/' + file) + '.bvh'; m = read(f); R = canon(m); h = m['hips']; n = len(R); best = None
        for a in range(6, n - 60, 2):                                     # one whole stride that ends as it began
            for b in range(a + int(.52 * 120), min(n - 4, a + int(1.05 * 120)), 1):
                e = ((R[a] - R[b]) ** 2).sum() + ((R[a + 2] - R[b + 2]) ** 2).sum()
                if best is None or e < best[0]: best = (e, a, b)
        e, a, b = best; d = h[b] - h[a]; yaw = math.atan2(d[0], d[2]); Y = rotY(-yaw); q = np.linspace(0, b - a, 49)[:-1]; S = []
        for x in q:
            i = int(x); u = x - i; r = blend(R[a + i], R[a + i + 1], u); w = x / (b - a)                       # the last fifth melts into the first
            if w > .8: j = a - (b - a) + i; r = blend(r, R[j], (w - .8) / .2 * 1.0) if j >= 0 else blend(r, R[a] if w > .98 else r, .5)
            S.append(Y @ r)
        air = np.interp(q, np.arange(b - a), level(m, a, b)); S = np.array(S); k = int((S[:, IX['LeftUpLeg']] @ np.array([0, -1., 0]))[:, 2].argmax()); S, air = np.roll(S, -k, 0), np.roll(air, -k)          # every loop starts with the left thigh highest, so that they can be mixed
        D[name] = S.astype('f4'); D[name + '_stride'] = np.hypot(d[0], d[2]); D[name + '_time'] = (b - a) / m['fps']; D[name + '_air'] = air
        print(name, 'frames', a, b, 'misfit %.3f' % e, 'stride %.2f m' % D[name + '_stride'], 'speed %.2f' % (D[name + '_stride'] / D[name + '_time']), 'air max %.3f' % air.max())
    for name, file, hit in (('shot', '010/10_03', 138), ('shot2', '011/11_01', 407)):
        m = read(os.path.join(folder, 'data', file) + '.bvh'); a, b = max(2, hit - 110), min(len(m['R']) - 1, hit + 100); R = mirrored(canon(m)[a:b]); P = m['hips'][a:b] * [-1, 1, 1]; toe = m['toe']['Right'][a:b] * [-1, 1, 1]; i = hit - a; v = toe[i + 3] - toe[i - 3]; Y = rotY(-math.atan2(v[0], v[2]))
        D[name] = (Y @ R).astype('f4')[::2]; P = (P - toe[i] * [1, 0, 1]) @ Y.T - [0, 0, .17]; D[name + '_hips'] = P[::2]; D[name + '_hit'] = i / 120; D[name + '_air'] = level(m, a, b)[::2]; print(name, len(D[name]), 'hit at %.2f s' % (i / 120), 'approach', ((P[i] - P[max(0, i - 60)]) / .5).round(2), 'hips at hit', P[i].round(2))
    np.savez_compressed(out, **D); print(os.path.getsize(out) // 1024, 'KB')


if __name__ == '__main__': pack(sys.argv[1], os.path.join(HERE, 'moves.npz')); sys.exit()

Z = dict(np.load(os.path.join(HERE, 'moves.npz')))


def cycle(name, ph):
    """The loop 'run' or 'jog' at phase ph (1 = one stride) -> turns, height of the lower foot above the grass."""
    A = Z[name]; x = (ph % 1) * len(A); i = int(x) % len(A); j = (i + 1) % len(A); u = x - int(x); return blend(A[i].astype(float), A[j].astype(float), u), float(Z[name + '_air'][i] * (1 - u) + Z[name + '_air'][j] * u)


def clip(name, t):
    """A recorded shot, t = seconds from the moment the ball is hit -> turns, hips (from the ball), height."""
    A = Z[name]; x = min(len(A) - 1.001, max(0, (t + float(Z[name + '_hit'])) * 60)); i = int(x); u = x - i; P = Z[name + '_hips']; return blend(A[i].astype(float), A[i + 1].astype(float), u), P[i] * (1 - u) + P[i + 1] * u, float(Z[name + '_air'][i])


import rig as Q
_rig = Q.Rig('slim'); _al = {}
for _s in ('Left', 'Right'):
    for _a, _b in (('UpLeg', 'Leg'), ('Leg', 'Foot'), ('Arm', 'ForeArm'), ('ForeArm', 'Hand')): _al[_s + _a] = between(CANON[_s + _a], _rig.J[Q.ID[_s + _b]] - _rig.J[Q.ID[_s + _a]])
_NAME = {'LowerBack': 'Spine', 'Spine': 'Spine1', 'Spine1': 'Spine2', 'Neck1': 'Neck'}


def pose(p):
    """Numbers from rig.P() as turns."""
    _rig.solve(0, 0, 0, p); return np.array([_rig.world[_NAME.get(n, n)][1] @ _al.get(n, np.eye(3)) for n in PARTS])


def turned(R, yaw): return rotY(yaw) @ R
def named(R): return {p: R[i] for i, p in enumerate(PARTS)}


def AL(rig, bone):
    """How this body's bone lies in its mesh, against the straight pose of the recordings."""
    k = {'Arm': 'ForeArm', 'ForeArm': 'Hand', 'UpLeg': 'Leg', 'Leg': 'Foot'}; side = 'Left' if bone.startswith('Left') else 'Right'; a = bone[len(side):] if bone.startswith(side) else ''
    c = rig.__dict__.setdefault('_canon', {})
    if bone not in c: c[bone] = between(CANON[bone], rig.J[Q.ID[side + k[a]]] - rig.J[Q.ID[bone]]) if a in k else np.eye(3)
    return c[bone]
