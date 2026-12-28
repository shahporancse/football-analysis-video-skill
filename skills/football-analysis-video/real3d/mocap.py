"""Recorded movement for the players: reads BVH files of the CMU motion capture database (mocap.cs.cmu.edu, free for use in research and
commercial projects). moves.py picks the few clips we need.

A clip is, per picture, the turn of 20 body parts against a person who stands upright with the arms out, and the place of the hips in metres.
"""
import numpy as np

PARTS = ['Hips', 'LowerBack', 'Spine', 'Spine1', 'Neck1', 'Head', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand',
         'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'RightUpLeg', 'RightLeg', 'RightFoot']
UNIT = .056444         # one length unit of these files in metres


def _rot(ax, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); R = np.zeros((len(deg), 3, 3)); i = 'XYZ'.index(ax); j, k = (i + 1) % 3, (i + 2) % 3
    R[:, i, i] = 1; R[:, j, j] = R[:, k, k] = c; R[:, j, k] = -s; R[:, k, j] = s
    return R


def read(file):
    """-> dict(R [t, part, 3, 3] turns in the world, hips [t, 3], feet {side: [t, 3]}, fps, off {part: rest direction})"""
    head, data = open(file).read().split('MOTION')
    names, par, off, chans, stack = [], [], [], [], []
    for l in head.splitlines():
        p = l.split()
        if not p: continue
        if p[0] in ('ROOT', 'JOINT'): names.append(p[1]); par.append(stack[-1] if stack else -1); off.append(None); chans.append(None); cur = len(names) - 1
        elif p[0] == 'End': names.append(names[-1] + '_end'); par.append(stack[-1]); off.append(None); chans.append([]); cur = len(names) - 1
        elif p[0] == '{': stack.append(cur)
        elif p[0] == '}': stack.pop()
        elif p[0] == 'OFFSET': off[cur] = np.array([float(x) for x in p[1:4]])
        elif p[0] == 'CHANNELS': chans[cur] = p[2:]
    L = data.strip().splitlines(); n = int(L[0].split()[1]); fps = 1 / float(L[1].split()[-1]); D = np.array([[float(x) for x in l.split()] for l in L[2:2 + n]])
    G, P, c = [], [], 0
    for i, nm in enumerate(names):
        R, T = np.tile(np.eye(3), (n, 1, 1)), np.tile(off[i], (n, 1))
        for ch in chans[i]:
            if ch.endswith('position'): T[:, 'XYZ'.index(ch[0])] += D[:, c]
            else: R = R @ _rot(ch[0], D[:, c])
            c += 1
        if par[i] < 0: G.append(R); P.append(T)
        else: G.append(G[par[i]] @ R); P.append(P[par[i]] + np.einsum('tij,tj->ti', G[par[i]], T - 0))
    ix = {nm: i for i, nm in enumerate(names)}
    kid = {'LeftArm': 'LeftForeArm', 'LeftForeArm': 'LeftHand', 'RightArm': 'RightForeArm', 'RightForeArm': 'RightHand', 'LeftUpLeg': 'LeftLeg', 'LeftLeg': 'LeftFoot', 'RightUpLeg': 'RightLeg', 'RightLeg': 'RightFoot', 'LeftFoot': 'LeftToeBase', 'RightFoot': 'RightToeBase'}
    rest = {a: off[ix[b]] / np.linalg.norm(off[ix[b]]) for a, b in kid.items()}
    return dict(R=np.stack([G[ix[p]] for p in PARTS], 1), hips=P[0] * UNIT, toe={s: P[ix[s + 'ToeBase']] * UNIT for s in ('Left', 'Right')}, ankle={s: P[ix[s + 'Foot']] * UNIT for s in ('Left', 'Right')}, fps=fps, rest=rest)

