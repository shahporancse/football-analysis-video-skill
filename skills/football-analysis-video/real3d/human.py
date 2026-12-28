"""A realistic person for Blender, built from the MakeHuman base body (CC0): the shape, the bones, and clothes cut out of the body's own surface.

Everything is worked out here in MakeHuman's own axes (y is up, z is forward) and turned to Blender's axes last.
"""
import pathlib
import sys

import bpy
import bmesh  # only there once bpy is loaded
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from body import base, bone_of, skeleton, target, weights  # noqa: E402

TURN = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12)
clamp = lambda x, a=0.0, b=1.0: np.minimum(np.maximum(x, a), b)
smooth = lambda x, a=0.0, b=1.0: (lambda t: t * t * (3 - 2 * t))(clamp((np.asarray(x, float) - a) / (b - a)))


def turn(axis, angle):
    x, y, z = unit(axis)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(angle) * K + (1 - np.cos(angle)) * K @ K


def about(R, was, now):
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, np.asarray(now) - R @ np.asarray(was)
    return M


def to_blender(M):
    T = np.eye(4)
    T[:3, :3] = TURN
    return Matrix((T @ M @ T.T).tolist())


def mesh(name, V, faces, material, uv=None, levels=1, thick=0.0, closed=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata((V @ TURN.T).tolist(), [], faces)
    if closed:
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    if uv is not None:
        me.uv_layers.new(name="UV").data.foreach_set("uv", np.asarray(uv, "f").ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(material)
    if thick:
        s = o.modifiers.new("Thick", "SOLIDIFY")
        s.thickness, s.offset = thick, 1
    if levels:
        s = o.modifiers.new("Smooth", "SUBSURF")
        s.levels = s.render_levels = levels
    return o


def colour(o, name, values):
    a = o.data.attributes.new(name, "FLOAT_COLOR" if values.ndim == 2 else "FLOAT", "POINT")
    a.data.foreach_set("color" if values.ndim == 2 else "value", values.astype("f").ravel())


def strands(name, P, radius, material):
    """P: strands x points x 3. Real hairs for Cycles."""
    n, k, _ = P.shape
    c = bpy.data.hair_curves.new(name)
    c.add_curves([k] * n)
    c.attributes["position"].data.foreach_set("vector", (P @ TURN.T).astype("f").ravel())
    r = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")
    r.data.foreach_set("value", np.tile(radius * np.linspace(1, .25, k), n).astype("f"))
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    c.materials.append(material)
    return o


class Human:
    def __init__(self, mixture, height):
        V, self.VT, self.F = base()
        for path, k in mixture.items():
            V = V + target(path) * k
        body = V[:13380]
        low = body[:, 1].min()
        self.scale = height / (body[:, 1].max() - low)
        V = (V - [0, low, 0]) * self.scale
        self.V, self.height = V, height
        rig = skeleton()
        joint = lambda n: V[rig["joints"][n]].mean(0)
        order = lambda b: 0 if rig["bones"][b]["parent"] is None else 1 + order(rig["bones"][b]["parent"])
        self.names, self.parent, self.head, self.tail = [], {}, {}, {}
        first = {"upperarm": "upperarm01", "lowerarm": "lowerarm01", "upperleg": "upperleg01", "lowerleg": "lowerleg01"}
        for b in sorted(rig["bones"], key=order):
            k = bone_of(b)
            if k in self.names:
                continue
            stem, side = (k.split(".") + [""])[:2]
            full = first.get(stem, stem) + ("." + side if side else "")
            q = rig["bones"][full]
            up = q["parent"]
            while up is not None and bone_of(up) == k:
                up = rig["bones"][up]["parent"]
            self.names.append(k)
            self.parent[k] = None if up is None else bone_of(up)
            self.head[k] = joint(q["head"])
            end = full.replace("01", "02") if stem in first else full
            self.tail[k] = joint(rig["bones"][end]["tail"])
        # parents always come before their children
        self.names.sort(key=self.depth)
        W = weights(self.names)
        W[W.sum(1) == 0, self.names.index("head")] = 1
        self.W = W / W.sum(1, keepdims=True)
        self.main = np.array(self.names)[self.W.argmax(1)]
        N = np.zeros_like(V)
        for g in self.F.values():
            for f in g:
                i = [q[0] for q in f]
                N[i] += np.cross(V[i[2]] - V[i[0]], V[i[3 if len(i) > 3 else 1]] - V[i[1]])
        self.N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
        self.morph, self.pieces = {}, []
        self.eyes = {}
        for s in "lr":
            i = sorted({q[0] for f in self.F[f"helper-{s}-eye"] for q in f})
            self.eyes[s] = ((V[i].max(0) + V[i].min(0)) / 2, float(np.ptp(V[i][:, 1]) / 2))

    def depth(self, b):
        return 0 if self.parent[b] is None else 1 + self.depth(self.parent[b])

    def is_(self, *stems):
        return np.array([m.split(".")[0] in stems for m in self.main])

    def along(self, bone):
        t = np.zeros(len(self.V))
        for s in (".L", ".R"):
            a, e, m = self.head[bone + s], self.tail[bone + s], self.main == bone + s
            t[m] = ((self.V[m] - a) @ (e - a)) / ((e - a) @ (e - a))
        return t

    def piece(self, name, groups, keep, material, push=0.0, levels=1, thick=0.0):
        """A part of the body as its own object. It follows the pose."""
        ids, faces, uv, at = [], [], [], {}
        for g in groups:
            for f in self.F[g]:
                if not all(keep[q[0]] for q in f):
                    continue
                for q in f:
                    if q[0] not in at:
                        at[q[0]] = len(ids)
                        ids.append(q[0])
                    uv.append(self.VT[q[1]])
                faces.append([at[q[0]] for q in f])
        ids = np.array(ids)
        rest = self.V[ids] + self.N[ids] * np.reshape(np.broadcast_to(push, len(self.V))[ids], (-1, 1))
        o = mesh(name, rest, faces, material, uv, levels, thick)
        self.pieces.append([o, ids, rest, self.W[ids]])
        return o, ids

    def lashes(self, material, rng):
        """Single curved lashes along the edge of each lid. They blink with the lids."""
        ids, mix, off, faces = [], [], [], []
        for s in "lr":
            c, r = self.eyes[s]
            for strip in "12":
                q = np.array(sorted({x[0] for f in self.F[f"helper-{s}-eyelashes-{strip}"] for x in f}))
                P = self.V[q] - c
                upper = P[:, 1].mean() > 0
                edges = np.linspace(P[:, 0].min(), P[:, 0].max() + 1e-6, 13)
                line = [q[m][np.linalg.norm(P[m], axis=1).argmin()] for a, b in zip(edges, edges[1:]) if (m := (P[:, 0] >= a) & (P[:, 0] < b)).any()]
                for _ in range(130 if upper else 60):
                    k = rng.integers(len(line) - 1); t = rng.random(); a, b = line[k], line[k + 1]
                    root = self.V[a] * (1 - t) + self.V[b] * t - c
                    x = root[0] / r
                    L = (.0062 if upper else .0032) * rng.uniform(.75, 1.1) * (1 - .3 * abs(x))
                    ahead = unit([x * .8 + rng.normal() * .12, .15 if upper else -.55, 1])
                    lift = np.array([0, (.55 if upper else -.25), 0])
                    curve = [ahead * L * h + lift * L * h * h for h in (0, .35, .7, 1)]
                    side, w, j = np.array([1, 0, 0]), .00017, len(ids)
                    for n, v in enumerate(curve):
                        for e in ((-1, 1) if n < 3 else (0,)):
                            ids.append((a, b)); mix.append((1 - t, t)); off.append(v + side * e * w * (1 - n * .25))
                    faces += [(j, j + 1, j + 3, j + 2), (j + 2, j + 3, j + 5, j + 4), (j + 4, j + 5, j + 6)]
        ids, mix, off = np.array(ids), np.array(mix), np.array(off)
        blend = lambda A: np.einsum("nk,nkj->nj", mix, A[ids])
        o = mesh("lashes", blend(self.V) + off, faces, material, None, 0)
        self.pieces.append([o, (ids, mix), blend(self.V) + off, blend(self.W)])

    def cut(self, name, groups, field, material, push, levels=1, thick=.002, relax=0):
        """Clothes, cut exactly along the line where field is 0."""
        idx, pos, wei, val, faces = {}, [], [], [], []
        P0 = self.V + self.N * np.reshape(np.broadcast_to(push, len(self.V)), (-1, 1))
        if relax:
            near = {}
            for g in groups:
                for f in self.F[g]:
                    q = [x[0] for x in f]
                    for a, b in zip(q, q[1:] + q[:1]):
                        near.setdefault(a, set()).add(b)
                        near.setdefault(b, set()).add(a)
            i = np.array(sorted(near))
            for _ in range(relax):
                P0[i] = np.array([P0[k] * .5 + P0[list(near[k])].mean(0) * .5 for k in i])

        def point(a, b=None, t=0.0):
            if (a, b) not in idx:
                idx[(a, b)] = len(pos)
                mix = lambda A: A[a] if b is None else A[a] * (1 - t) + A[b] * t
                pos.append(mix(P0)); wei.append(mix(self.W)); val.append(mix(field))
            return idx[(a, b)]
        for g in groups:
            for f in self.F[g]:
                q, out = [x[0] for x in f], []
                for a, b in zip(q, q[1:] + q[:1]):
                    if field[a] >= 0:
                        out.append(point(a))
                    if (field[a] >= 0) != (field[b] >= 0):
                        lo, hi = min(a, b), max(a, b)
                        out.append(point(lo, hi, field[lo] / (field[lo] - field[hi])))
                if len(out) > 2:
                    faces.append(out)
        rest = np.array(pos)
        o = mesh(name, rest, faces, material, None, levels, thick)
        colour(o, "edge", np.array(val))
        self.pieces.append([o, None, rest, np.array(wei)])
        return o

    def surface(self, groups=("body",)):
        faces = [[q[0] for q in f] for g in groups for f in self.F[g]]
        return BVHTree.FromPolygons(self.V.tolist(), faces), faces
