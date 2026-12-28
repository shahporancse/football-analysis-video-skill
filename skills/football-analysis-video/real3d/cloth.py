"""Shirts and shorts that hang, fold and swing: a small cloth simulation on numpy. The body pushes the cloth out, the collar holds it."""
import numpy as np
import scipy.sparse as sp
from scipy.spatial import cKDTree


def split(P, faces, data):
    """Every face into smaller four-sided ones. data: arrays with one row per point."""
    n, mid, F = len(P), {}, []
    A, B, T = [], [], []
    def edge(a, b):
        k = (min(a, b), max(a, b))
        if k not in mid: mid[k] = n + len(A); A.append(k[0]); B.append(k[1])
        return mid[k]
    halves = [[edge(f[i], f[(i + 1) % len(f)]) for i in range(len(f))] for f in faces]
    c0 = n + len(A)
    for q, (f, h) in enumerate(zip(faces, halves)):
        for i in range(len(f)): F.append((f[i], h[i], c0 + q, h[i - 1]))
    A, B = np.array(A), np.array(B)
    cen = lambda X: np.array([X[list(f)].mean(0) for f in faces])
    add = lambda X: np.concatenate([X, (X[A] + X[B]) / 2, cen(X)])
    return add(P), F, [add(X) for X in data]


def normals(P, F):
    n = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, 3]] - P[F[:, 1]]); N = np.zeros_like(P)
    for k in range(4):
        for a in range(3): N[:, a] += np.bincount(F[:, k], n[:, a], len(P))
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


class Cloth:
    def __init__(self, rest, F, hold, loose=1.0, bend=.12):
        """rest: points in the pose it was cut in. hold: 0..1 per point, how much it stays where the body carries it."""
        self.F = F = np.array(F); n = len(rest); self.hold = hold[:, None]
        E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); E.sort(1); E = np.unique(E, axis=0)
        D = np.concatenate([F[:, [0, 2]], F[:, [1, 3]]])
        A = sp.csr_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)); A2 = sp.triu(A @ A, 1).tocoo()
        near = sp.triu(A, 1).tolil(); far = np.stack([A2.row, A2.col], 1)[A2.data == 1]           # two steps apart in a straight line
        self.E = np.concatenate([E, D, far]); L = np.linalg.norm(rest[self.E[:, 0]] - rest[self.E[:, 1]], axis=1) * loose
        self.L = L[:, None]; self.k = np.concatenate([np.full(len(E), 1.0), np.full(len(D), .55), np.full(len(far), bend)])[:, None]
        m = len(self.E); I = np.r_[self.E[:, 0], self.E[:, 1]]; J = np.r_[np.arange(m), np.arange(m)]
        self.S = sp.csr_matrix((np.r_[np.ones(m), -np.ones(m)], (I, J)), (n, m)); w = np.asarray(sp.csr_matrix((np.r_[self.k[:, 0], self.k[:, 0]], (I, J)), (n, m)).sum(1)); self.w = 1.0 / np.maximum(w, 1e-6)
        self.x = self.v = self.near = None

    def partners(self, rest, body, k=28):
        """Which points of the body each point of the cloth can touch. Kept from the pose it was cut in, so that a leg never ends up outside."""
        self.near = cKDTree(body).query(rest, k=k)[1]

    def step(self, goal, body, bodyN, margin, dt, sub=5, it=14, wind=(0, 0, 0), g=9.8, first=False):
        """Moves the cloth on by dt. goal: where the body alone would carry each point; body, bodyN: points and normals of the body now."""
        if self.x is None or first: self.x, self.v, self.gp, self.bp = goal.copy(), np.zeros_like(goal), goal.copy(), body.copy()
        h = dt / sub; a = np.array([0, -g, 0]) + np.asarray(wind, float)
        for s in range(sub):
            u = (s + 1) / sub; G, B = self.gp + (goal - self.gp) * u, self.bp + (body - self.bp) * u
            N = bodyN; x0 = self.x.copy(); self.v = self.v * .985 + a * h; x = x0 + self.v * h
            c = B[self.near] - x[:, None]; j = np.take_along_axis(self.near, (c * c).sum(2).argmin(1)[:, None], 1)[:, 0]
            hold = 1 - (1 - self.hold) ** (1 / sub)
            for i in range(it):
                d = x[self.E[:, 0]] - x[self.E[:, 1]]; q = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
                x += (self.S @ (-(q - self.L) * .5 * self.k * d / q)) * self.w * 1.7
                if i % 3 == 2 or i == it - 1:
                    x += (G - x) * hold
                    off = ((x - B[j]) * N[j]).sum(1, keepdims=True); deep = np.maximum(0, margin[j][:, None] - off); x += deep * N[j]
            hit = deep > 0
            drag = np.where(hit, .35, 0.0); move = (body - self.bp)[j] / sub
            x0b = x0 + ((x - x0) - move) * drag                      # cloth that touches the body is carried along
            self.v = np.clip((x - x0b) / h, -14, 14); self.x = x
        self.gp, self.bp = goal.copy(), body.copy()
        return x
