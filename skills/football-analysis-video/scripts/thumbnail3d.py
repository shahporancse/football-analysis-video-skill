"""Draws the 3D picture of a thumbnail with Blender: the marked moment on a real pitch, a stadium, one big player and 3D words.

thumbnail.py writes the scene as JSON and runs this file, with the `bpy` package (pip install bpy) or with an installed Blender:
  python thumbnail3d.py scene.json        or        blender -b --factory-startup -P thumbnail3d.py -- scene.json
Everything is built from code, so there are no models to download. Pitch metres: x 0-105, y 0-68 (0 = far side); in Blender y is turned around.
"""
import json, math, random, sys
import bpy, bmesh
from mathutils import Euler, Matrix, Vector

LENS, SENSOR = 40, 36
UP = Vector((0, 0, 1))


# ------------------------------------------------------------------ small helpers
def lin(c, a=1.0):
    """0-255 sRGB to Blender's linear colour."""
    return tuple((v / 255 / 12.92 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4) for v in c[:3]) + (a,)


def mix(c, d, k):
    return tuple(a + (b - a) * k for a, b in zip(c, d))


def material(name, col, rough=0.55, emit=0.0, skin=False, cloth=False, coat=0.0, bump=None):
    key = f'{name}-{tuple(int(v) for v in col)}-{emit}'
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = lin(col)
        b.inputs['Emission Strength'].default_value = emit
    if skin:
        b.inputs['Subsurface Weight'].default_value = 0.18
        b.inputs['Subsurface Radius'].default_value = (0.05, 0.02, 0.01)
        b.inputs['Subsurface Scale'].default_value = 0.4
    if cloth:
        b.inputs['Sheen Weight'].default_value = 0.35
    if bump:
        size, strength = bump
        tc, tx, bp = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeTexNoise'), n.new('ShaderNodeBump')
        tx.inputs['Scale'].default_value, tx.inputs['Detail'].default_value = size, 4
        bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = strength, 0.02
        l.new(tc.outputs['Object'], tx.inputs['Vector']); l.new(tx.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def add(name, data, parent=None, mat=None, coll=None):
    o = bpy.data.objects.new(name, data)
    (coll or bpy.context.scene.collection).objects.link(o)
    if parent:
        o.parent = parent
    if mat:
        data.materials.append(mat)
    return o


def mesh(name, verts, faces, smooth=True, **kw):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return add(name, me, **kw)


def ball(shape=None, seg=48, ring=32):
    """Points and faces of a unit ball; `shape` moves each point."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=1)
    v = [shape(p.co.copy()) if shape else p.co.copy() for p in bm.verts]
    f = [[p.index for p in q.verts] for q in bm.faces]
    bm.free()
    return v, f


def limb(a, b, ra, rb, seg=20):
    """A rounded cone from a to b."""
    a, b = Vector(a), Vector(b)
    q = (b - a).to_track_quat('Z', 'Y')
    n = (b - a).length
    v, f = ball(None, seg, 14)
    out = []
    for p in v:
        k = (0 if p.z < 0 else 1)
        r = rb if k else ra
        out.append(a + q @ Vector((p.x * r, p.y * r, p.z * r + n * k)))
    return out, f


def melt(name, parts, voxel, smooth, **kw):
    """Several shapes melted into one soft skin."""
    v, f = [], []
    for pv, pf in parts:
        n = len(v)
        v += pv
        f += [[i + n for i in q] for q in pf]
    o = mesh(name, v, f, **kw)
    r = o.modifiers.new('melt', 'REMESH')
    r.mode, r.voxel_size, r.use_smooth_shade = 'VOXEL', voxel, True
    s = o.modifiers.new('soft', 'SMOOTH')
    s.factor, s.iterations = 0.5, smooth
    return o


def tube(name, pts, radii, **kw):
    """A smooth tube; radii may differ along the way."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = '3D', 1.0, 4, True
    sp = cu.splines.new('NURBS')
    sp.points.add(len(pts) - 1)
    for q, p, r in zip(sp.points, pts, radii):
        q.co, q.radius = (*p, 1), r
    sp.order_u, sp.use_endpoint_u, sp.resolution_u = min(4, len(pts)), True, 8
    return add(name, cu, **kw)


# ------------------------------------------------------------------ the head
def skull(p):
    x, y, z = p
    low = max(0, -z)
    x *= 0.84 - 0.20 * low ** 1.7
    y = y * (0.92 - 0.10 * low ** 2) - 0.05 * low
    if y < 0:   # a flatter face
        y *= 0.94
    return Vector((x, y, z * (1.0 if z > 0 else 1.12)))


def hairline(p, style):
    """True where hair grows, on the unit ball."""
    front = max(0.0, -p.y)
    return p.z > (0.90 if style != 1 else 0.80) * front ** 0.8 - 0.42 * max(0.0, p.y) + (0.10 if p.y < 0.25 else 0)


def head(root, who, mood, fine):
    skin, hair, style = who['skin'], who['hair'], who['style']
    ms = material('skin', skin, 0.48, skin=True)
    mh = material('hair', mix(hair, (0, 0, 0), 0.1), 0.55, bump=(34, 0.7) if style == 1 else None)
    grp = bpy.data.objects.new('head', None)
    bpy.context.scene.collection.objects.link(grp)
    grp.parent = root
    nose = ball(lambda p: Vector((p.x * 0.125, p.y * 0.17 - 0.93, p.z * 0.12 - 0.12)), 20, 14)
    bridge = limb((0, -0.80, 0.18), (0, -0.92, -0.08), 0.07, 0.085, 14)
    ears = [ball(lambda p, s=s: Vector((s * 0.83 + p.x * 0.09, p.y * 0.17 + 0.02, p.z * 0.24 - 0.04)), 20, 14) for s in (-1, 1)]
    cheeks = [ball(lambda p, s=s: Vector((s * 0.40 + p.x * 0.26, p.y * 0.2 - 0.50, p.z * 0.24 - 0.28)), 20, 14) for s in (-1, 1)]
    sk = melt('face', [ball(skull, 64, 48), nose, bridge, *ears, *cheeks, limb((0, 0.08, -0.7), (0, 0.12, -1.55), 0.42, 0.46)], 0.03 if fine else 0.07, 5 if fine else 2, parent=grp, mat=ms)
    if fine and mood in ('shocked', 'happy', 'angry'):   # a real open mouth, cut into the face
        inside = material('mouth', (70, 10, 18), 0.5)
        size = {'shocked': (0.21, 0.30, 0.25, -0.60), 'happy': (0.36, 0.30, 0.20, -0.52), 'angry': (0.32, 0.30, 0.13, -0.56)}[mood]
        def lips(p):
            z = p.z * size[2] + size[3]
            if mood == 'happy':
                z += 0.55 * (p.x * size[0]) ** 2 * 2.2 - (0.10 if p.z > 0 else 0) * p.z
            return Vector((p.x * size[0], p.y * size[1] - 0.86, z))
        cut = mesh('cut', *ball(lips, 40, 28), parent=grp, mat=inside)
        cut.hide_render = True
        sk.data.materials.append(inside)
        bo = sk.modifiers.new('mouth', 'BOOLEAN')
        bo.object, bo.operation, bo.solver, bo.material_mode = cut, 'DIFFERENCE', 'EXACT', 'TRANSFER'
        teeth = material('teeth', (250, 248, 240), 0.25, coat=0.5)
        up = size[3] + size[2] * (0.62 if mood != 'angry' else 0.45)
        mesh('teeth', *ball(lambda p: Vector((p.x * size[0] * 0.86, p.y * 0.12 - 0.74 + 0.5 * (p.x * size[0]) ** 2, max(-1, min(1, p.z * 1.6)) * 0.065 + up + (1.2 * (p.x * size[0]) ** 2 if mood == 'happy' else 0))), 32, 18), parent=grp, mat=teeth)
        if mood == 'angry':
            mesh('teeth2', *ball(lambda p: Vector((p.x * size[0] * 0.8, p.y * 0.12 - 0.72 + 0.5 * (p.x * size[0]) ** 2, max(-1, min(1, p.z * 1.6)) * 0.055 + size[3] - size[2] * 0.5)), 32, 18), parent=grp, mat=teeth)
        else:
            mesh('tongue', *ball(lambda p: Vector((p.x * size[0] * 0.62, p.y * 0.18 - 0.70, p.z * 0.09 + size[3] - size[2] * 0.72)), 24, 16), parent=grp, mat=material('tongue', (214, 78, 88), 0.35, skin=True))
    elif fine:
        lip = material('lip', mix(skin, (90, 20, 20), 0.55), 0.5)
        tube('frown', [(-0.27, -0.80, -0.68), (-0.14, -0.885, -0.585), (0, -0.91, -0.56), (0.14, -0.885, -0.585), (0.27, -0.80, -0.68)], [0.012, 0.03, 0.036, 0.03, 0.012], parent=grp, mat=lip)
    # eyes: the pupil is where the ball faces the look direction
    look = Vector((-0.42, -0.90, -0.04)).normalized()
    me = bpy.data.materials.get('eye') or bpy.data.materials.new('eye')
    if not me.use_nodes or 'ramp' not in me.node_tree.nodes:
        me.use_nodes = True
        n, l = me.node_tree.nodes, me.node_tree.links
        tc, dot, ramp = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeVectorMath'), n.new('ShaderNodeValToRGB')
        ramp.name = 'ramp'
        nm = n.new('ShaderNodeVectorMath'); nm.operation = 'NORMALIZE'
        dot.operation = 'DOT_PRODUCT'
        dot.inputs[1].default_value = look
        ramp.color_ramp.interpolation = 'CONSTANT'
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = 0, lin((252, 252, 252))
        e[1].position, e[1].color = 0.835, lin((40, 22, 12))
        for pos, c in ((0.85, (112, 66, 32)), (0.935, (8, 6, 6))):
            q = e.new(pos); q.color = lin(c)
        b = n['Principled BSDF']
        b.inputs['Roughness'].default_value, b.inputs['Coat Weight'].default_value = 0.12, 1.0
        l.new(tc.outputs['Object'], nm.inputs[0]); l.new(nm.outputs[0], dot.inputs[0]); l.new(dot.outputs['Value'], ramp.inputs['Fac']); l.new(ramp.outputs['Color'], b.inputs['Base Color'])
    size = {'shocked': 0.29, 'worried': 0.26, 'angry': 0.25, 'happy': 0.26}[mood]
    for s in (-1, 1):
        eye = mesh('eye', *ball(None, 40, 28), parent=grp, mat=me)
        eye.location, eye.scale = (s * 0.315, -0.60, 0.13), (size, size * 0.98, size * (1.12 if mood == 'shocked' else 1))
        if fine:
            # lids: a slightly larger shell, cut by a tilted plane
            for upper in (True, False):
                cutz = {'shocked': (0.86, -0.92), 'worried': (0.42, -0.72), 'angry': (0.22, -0.55), 'happy': (0.74, -0.66)}[mood][0 if upper else 1]
                tilt = {'worried': 0.42, 'angry': -0.55}.get(mood, 0) * s * (1 if upper else 0)
                bm = bmesh.new()
                bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=40, radius=1.07)
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cutz), plane_no=(tilt, 0, 1), clear_inner=upper, clear_outer=not upper)
                bm.verts.index_update()
                lid = mesh('lid', [p.co.copy() for p in bm.verts], [[p.index for p in q.verts] for q in bm.faces], parent=grp, mat=ms)
                bm.free()
                lid.location, lid.scale = eye.location, eye.scale
                so = lid.modifiers.new('t', 'SOLIDIFY'); so.thickness = 0.06
        inner, mid, outer = {'shocked': (0.54, 0.62, 0.50), 'worried': (0.58, 0.49, 0.32), 'angry': (0.28, 0.42, 0.52), 'happy': (0.52, 0.58, 0.40)}[mood]
        if fine or mood:
            r = 0.075 if fine else 0.08
            tube('brow', [(s * 0.10, -0.88, inner), (s * 0.24, -0.88, (inner + mid) / 2 + 0.03), (s * 0.42, -0.80, mid + 0.01), (s * 0.62, -0.62, outer)], [r * 0.8, r * 1.15, r, r * 0.35], parent=grp, mat=mh)
    # hair
    rnd = random.Random(who['number'] * 7 + style)
    puff = {0: 1.06, 1: 1.045, 2: 1.07}[style]
    v, f = ball(None, 96, 72)
    keep = [hairline(p, style) for p in v]
    f = [q for q in f if all(keep[i] for i in q)]
    cap = mesh('cap', [skull(p) * puff for p in v], f, parent=grp, mat=mh)
    so = cap.modifiers.new('t', 'SOLIDIFY'); so.thickness, so.offset = 0.09, -1
    if style != 1:
        n = 340 if fine else 60
        got = 0
        while got < n:
            p = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            if not hairline(p, style) or (style == 0 and p.z < -0.15) or (p.y < -0.3 and p.z < 0.62):
                continue
            got += 1
            base = skull(p) * 1.0
            if style == 0:   # short, swept up and to one side
                way = (Vector((0.95, -0.35 if p.y < 0.2 else 0.5, 0.10)) + p * 0.42 + Vector((rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), rnd.uniform(-.1, .25)))).normalized()
                n_ = rnd.uniform(0.30, 0.46) * (1.2 if p.z > 0.55 else 0.5)
                pts = [base * 0.97, base * 1.04 + way * n_ * 0.45 + p * 0.05, base * 1.02 + way * n_]
                rad = [0.08, 0.068, 0.006]
            else:            # long, falling back and down
                down = Vector((p.x * 0.35, 0.45 + 0.3 * abs(p.x), -1)).normalized()
                n_ = rnd.uniform(0.6, 1.0) * (1.0 if p.z < 0.5 else 0.7)
                side = Vector((p.x, max(p.y, -0.2), 0)) * 0.12
                pts = [base * 1.0, base * 1.09 + down * n_ * 0.35 + side, base * 1.06 + down * n_ * 0.75 + side, base * 0.99 + down * n_ * 1.05 + side]
                rad = [0.07, 0.075, 0.06, 0.008]
            tube('lock', pts, rad if fine else [r * 1.7 for r in rad], parent=grp, mat=mh)
    if fine and mood == 'worried':
        drop = mesh('sweat', *ball(lambda p: Vector((p.x * 0.075 * (1 - 0.75 * max(0, p.z)), p.y * 0.06, p.z * 0.13)), 24, 20), parent=grp, mat=material('sweat', (120, 210, 255), 0.05, 0.25, coat=1.0))
        drop.location = (0.62, -0.72, 0.36)
    return grp


# ------------------------------------------------------------------ the body
ARMS = {   # elbow and wrist of the arm on his left, then on his right; x points away from the body
    'shocked': [((0.52, -0.16, 1.40), (0.30, -0.24, 1.66)), ((0.52, -0.16, 1.40), (0.30, -0.24, 1.66))],
    'worried': [((0.44, 0.02, 1.02), (0.47, -0.10, 0.74)), ((0.44, 0.02, 1.02), (0.47, -0.10, 0.74))],
    'angry': [((0.52, 0.06, 1.12), (0.62, -0.30, 1.25)), ((0.44, 0.02, 1.02), (0.47, -0.10, 0.74))],
    'happy': [((0.56, -0.05, 1.42), (0.60, -0.16, 1.80)), ((0.44, 0.02, 1.02), (0.47, -0.10, 0.74))],
    'run': [((0.40, 0.24, 1.08), (0.40, 0.02, 0.92)), ((0.40, -0.16, 1.10), (0.30, -0.36, 1.26))],
    'stand': [((0.42, 0.04, 1.06), (0.44, -0.08, 0.80)), ((0.42, 0.04, 1.06), (0.44, -0.08, 0.80))],
}


def hand(at, frm, side, fist):
    """Palm, four fingers and a thumb, all to be melted together."""
    d = (Vector(at) - Vector(frm)).normalized()
    across = d.cross(Vector((0, -1, 0)))
    across = across.normalized() if across.length > 0.1 else Vector((1, 0, 0))
    a = Vector(at)
    parts = [limb(a - d * 0.02, a + d * 0.065, 0.046, 0.055, 14)]
    for k in range(4):
        root = a + d * 0.085 + across * (k - 1.5) * 0.028
        if fist:
            parts.append(limb(root, root + Vector((0, -0.045, 0)) - d * 0.03, 0.021, 0.02, 10))
        else:
            parts.append(limb(root, root + (d + across * (k - 1.5) * 0.10).normalized() * (0.085 if k in (1, 2) else 0.07), 0.018, 0.0145, 10))
    parts.append(limb(a + d * 0.02, a + d * 0.07 - across * side * 0.075 + Vector((0, -0.03, 0)), 0.021, 0.017, 10))
    return parts


def numbers(people):
    """The shirt numbers as flat meshes, all made before the players: turning text into a mesh makes Blender work through the whole scene."""
    out = {}
    for who, fine in people:
        cu = bpy.data.curves.new('number', 'FONT')
        cu.body, cu.font, cu.size, cu.align_x, cu.align_y, cu.resolution_u = str(who['number']), FONT, 0.40 if fine else 0.40, 'CENTER', 'CENTER', 6
        out[who['number'], fine] = add('number', cu, mat=material('number', who['num'], 0.6, 0.12))
    dg = bpy.context.evaluated_depsgraph_get()
    for key, o in out.items():
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        bpy.data.objects.remove(o)
        bm = bmesh.new(); bm.from_mesh(me)
        for _ in range(3 if key[1] else 1):
            bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.03], cuts=1)
        bm.to_mesh(me); bm.free()
        out[key] = me
    return out


def player(who, pose, mood='worried', fine=False, turn=0.0):
    """One footballer, 1.95 m, facing -y. Returns the empty that carries him."""
    root = bpy.data.objects.new(who['name'], None)
    bpy.context.scene.collection.objects.link(root)
    vox = 0.014 if fine else 0.03
    kit = lambda c, n='kit': material(n, c, 0.72, cloth=True, bump=(5, 0.55) if fine else None)
    ms = material('skin', who['skin'], 0.48, skin=True)
    # shirt
    body = [ball(lambda p: Vector((p.x * 0.255, p.y * 0.155, p.z * 0.30 + 1.13)), 32, 24), ball(lambda p: Vector((p.x * 0.225, p.y * 0.15, p.z * 0.22 + 0.93)), 32, 24), limb((-0.20, 0, 1.33), (0.20, 0, 1.33), 0.095, 0.095)]
    skin, cuffs = [], []
    for s, (el, wr) in zip((1, -1), ARMS[pose]):
        sh, el, wr = Vector((s * 0.245, 0, 1.33)), Vector((s * el[0], el[1], el[2])), Vector((s * wr[0], wr[1], wr[2]))
        end = sh + (el - sh) * 0.72
        body.append(limb(sh, end, 0.098, 0.092))
        cuffs.append((end, (el - sh).normalized()))
        skin += [limb(sh + (el - sh) * 0.55, el, 0.062, 0.055, 16), limb(el, wr, 0.056, 0.042, 16), *hand(wr, el, s, pose in ('happy', 'run') and not (pose == 'happy' and s < 0))]
    shirt = melt('shirt', body, vox, 6 if fine else 2, parent=root, mat=kit(who['shirt']))
    if who['sleeve'] != who['shirt']:   # coloured sleeves: by distance from the middle
        m = shirt.data.materials[0].copy(); shirt.data.materials[0] = m
        n, l = m.node_tree.nodes, m.node_tree.links
        tc, sep, ab, gt, mx = (n.new(f'ShaderNode{t}') for t in ('TexCoord', 'SeparateXYZ', 'Math', 'Math', 'Mix'))
        ab.operation, gt.operation, mx.data_type = 'ABSOLUTE', 'GREATER_THAN', 'RGBA'
        gt.inputs[1].default_value = 0.27
        l.new(tc.outputs['Object'], sep.inputs[0]); l.new(sep.outputs['X'], ab.inputs[0]); l.new(ab.outputs[0], gt.inputs[0]); l.new(gt.outputs[0], mx.inputs['Factor'])
        mx.inputs[6].default_value, mx.inputs[7].default_value = lin(who['shirt']), lin(who['sleeve'])
        l.new(mx.outputs[2], n['Principled BSDF'].inputs['Base Color'])
    melt('arms', skin, 0.010 if fine else 0.024, 4 if fine else 1, parent=root, mat=ms)
    trim = kit(who['trim'] or mix(who['shirt'], (255, 255, 255), 0.25), 'trim')
    if fine:
        ring = lambda c, d, r, w: tube('trim', [Vector(c) + d.to_track_quat('Z', 'Y') @ Vector((r * math.cos(a), r * math.sin(a), 0)) for a in [math.tau * i / 16 for i in range(17)]], [w] * 17, parent=root, mat=trim)
        for c, d in cuffs:
            ring(c + d * 0.075, d, 0.074, 0.016)
        ring((0, -0.012, 1.425), Vector((0, -0.25, 1)).normalized(), 0.115, 0.022)
    # number, laid on the chest
    num = add('number', NUMBERS[who['number'], fine], parent=root)
    num.location, num.rotation_euler = (0, -0.6, 1.10 if fine else 1.12), (math.pi / 2, 0, 0)
    w = num.modifiers.new('lay', 'SHRINKWRAP')
    w.target, w.wrap_method, w.use_project_z, w.use_negative_direction, w.use_positive_direction, w.offset = shirt, 'PROJECT', True, True, False, 0.006
    # shorts, legs, boots: only seen on the pitch
    if not fine:
        run = pose == 'run'
        for s in (1, -1):
            hip = Vector((s * 0.105, 0, 0.84))
            knee = Vector((s * 0.12, (-0.22 if s > 0 else 0.10) if run else -0.02, 0.50 if run and s > 0 else 0.46))
            foot = Vector((s * 0.12, (-0.12 if s > 0 else 0.42) if run else 0.0, 0.12 if not run or s > 0 else 0.30))
            melt('shorts', [limb(hip, hip + (knee - hip) * 0.62, 0.135, 0.125)], 0.03, 2, parent=root, mat=kit(who['shorts']))
            mesh('leg', *limb(hip, knee, 0.085, 0.07), parent=root, mat=ms)
            mesh('sock', *limb(knee + (foot - knee) * 0.12, foot, 0.072, 0.055), parent=root, mat=kit(who['socks'], 'sock'))
            mesh('boot', *limb(foot + Vector((0, 0.03, -0.06)), foot + Vector((0, -0.14, -0.075)), 0.055, 0.045), parent=root, mat=material('boot', (28, 28, 34), 0.3))
    h = head(root, who, mood, fine)
    k = 0.262
    h.location, h.scale = (0, -0.01, 1.75), (k, k, k)
    h.rotation_euler = Euler((0.04, 0.05 if mood == 'worried' else 0, turn * 0.4))
    root.rotation_euler = (0, 0, turn)
    return root


# ------------------------------------------------------------------ the ground
def ground(near):
    """Grass with stripes, white lines, goals, boards and full stands."""
    m = bpy.data.materials.new('grass'); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']; b.inputs['Roughness'].default_value = 0.85
    tc, sep, mul, fr, gt, mx, no, mx2, bp = (n.new(f'ShaderNode{t}') for t in ('TexCoord', 'SeparateXYZ', 'Math', 'Math', 'Math', 'Mix', 'TexNoise', 'Mix', 'Bump'))
    mul.operation, fr.operation, gt.operation = 'MULTIPLY', 'FRACT', 'GREATER_THAN'
    mul.inputs[1].default_value, gt.inputs[1].default_value = 1 / 10.5, 0.5
    mx.data_type = mx2.data_type = 'RGBA'
    mx.inputs[6].default_value, mx.inputs[7].default_value = lin((44, 134, 44)), lin((72, 168, 58))
    no.inputs['Scale'].default_value, no.inputs['Detail'].default_value = 9, 8
    mx2.blend_type = 'MULTIPLY'; mx2.inputs['Factor'].default_value = 0.55
    l.new(tc.outputs['Object'], sep.inputs[0]); l.new(sep.outputs['X'], mul.inputs[0]); l.new(mul.outputs[0], fr.inputs[0]); l.new(fr.outputs[0], gt.inputs[0]); l.new(gt.outputs[0], mx.inputs['Factor'])
    l.new(tc.outputs['Object'], no.inputs['Vector']); l.new(mx.outputs[2], mx2.inputs[6]); l.new(no.outputs['Fac'], mx2.inputs[7]); l.new(mx2.outputs[2], b.inputs['Base Color'])
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 0.6, 0.05
    l.new(no.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    mesh('grass', [(-12, 10, 0), (117, 10, 0), (117, -90, 0), (-12, -90, 0)], [(3, 2, 1, 0)], smooth=False, mat=m)
    white = material('line', (245, 250, 245), 0.7, 0.35)
    def line(pts, w=0.07):
        v, f = [], []
        for a, b_ in zip(pts, pts[1:]):
            a, b_ = Vector((a[0], -a[1])), Vector((b_[0], -b_[1]))
            q = (b_ - a).normalized() * w; r = Vector((-q.y, q.x)); k = len(v)
            v += [(*(p), 0.012) for p in (a - q + r, b_ + q + r, b_ + q - r, a - q - r)]; f.append((k + 3, k + 2, k + 1, k))
        mesh('line', v, f, smooth=False, mat=white)
    box = lambda x0, y0, x1, y1: line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])
    arc = lambda cx, cy, r, a0, a1: line([(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / 48)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / 48))) for i in range(49)])
    box(0, 0, 105, 68); line([(52.5, 0), (52.5, 68)]); arc(52.5, 34, 9.15, 0, 360)
    for x, s in ((0, 1), (105, -1)):
        box(x, 13.84, x + s * 16.5, 54.16); box(x, 24.84, x + s * 5.5, 43.16)
        arc(x + s * 11, 34, 9.15, -53 if s > 0 else 127, 53 if s > 0 else 233)
        arc(x + s * 11, 34, 0.1, 0, 360)
        post = material('post', (250, 250, 250), 0.3, 0.2)
        for y in (30.34, 37.66):
            mesh('post', *limb((x, -y, 0), (x, -y, 2.44), 0.07, 0.07, 12), mat=post)
        mesh('bar', *limb((x, -30.34, 2.44), (x, -37.66, 2.44), 0.07, 0.07, 12), mat=post)
        net = material('net', (235, 238, 245), 0.8)
        for i in range(25):
            y = -30.34 - 7.32 * i / 24
            mesh('net', *limb((x - s * 0.9, y, 2.4), (x - s * 2.1, y, 0), 0.012, 0.012, 5), mat=net)
        for i in range(9):
            z = 2.4 * i / 8
            mesh('net', *limb((x - s * (2.1 - 0.5 * z), -30.34, z), (x - s * (2.1 - 0.5 * z), -37.66, z), 0.012, 0.012, 5), mat=net)
    # boards and stands on the far side and both ends
    home, away = SPEC['home'], SPEC['away']
    rnd = random.Random(4)
    sides = [((-14, 4), (119, 4), Vector((0, 1))), ((-7, -72), (-7, 4), Vector((-1, 0))), ((112, 4), (112, -72), Vector((1, 0)))]
    for a, b_, out in sides:
        a, b_ = Vector(a), Vector(b_)
        n_ = int((b_ - a).length // 9)
        for i in range(n_):
            p, q = a + (b_ - a) * i / n_, a + (b_ - a) * (i + 1) / n_
            mesh('board', [(*p, 0), (*q, 0), (*q, 1.1), (*p, 1.1)], [(0, 1, 2, 3)], smooth=False, mat=material('board', [home, (250, 204, 0), (20, 26, 60), away][i % 4], 0.4, 0.9))
        lo, hi = 3.0, 34.0
        c = [a + out * lo, b_ + out * lo, b_ + out * hi, a + out * hi]
        mesh('stand', [(*c[0], 1.0), (*c[1], 1.0), (*c[2], 21), (*c[3], 21)], [(0, 1, 2, 3)], smooth=False, mat=material('stand', (26, 30, 46), 0.9))
        groups, wide = {}, (b_ - a).length
        bv, bf = ball(None, 8, 6)
        for row in range(30):
            for i in range(int(wide / 0.95)):
                if rnd.random() < 0.10:
                    continue
                p = a + (b_ - a) * ((i + rnd.random() * 0.5) * 0.95 / wide) + out * (lo + 0.4 + row)
                z = 1.0 + 20 * (row + 0.4) / 31
                col = rnd.choice(['fan'] * 5 + ['light', 'dark', 'skin'])
                g = groups.setdefault(col, ([], [])); h = groups.setdefault('face', ([], []))
                for (gv, gf), r, dz in ((g, 0.36, 0.35), (h, 0.17, 0.92)):
                    k = len(gv); gv += [(p.x + q.x * r, p.y + q.y * r, z + dz + q.z * r) for q in bv]; gf += [[j + k for j in q] for q in bf]
        for col, (gv, gf) in groups.items():
            mesh('crowd', gv, gf, mat=material('crowd', {'fan': home, 'light': (225, 228, 235), 'dark': (40, 44, 60), 'skin': (170, 60, 60), 'face': (206, 160, 126)}[col], 0.8, 0.12))
        for i in range(4):   # floodlights
            p = a + (b_ - a) * (i + 0.5) / 4 + out * (hi + 1)
            for j in range(5):
                q = p + (b_ - a).normalized() * (j - 2) * 1.5
                mesh('lamp', *ball(lambda v, q=q: Vector((q.x + v.x * 0.55, q.y + v.y * 0.55, 25 + v.z * 0.55)), 12, 8), mat=material('lamp', (255, 252, 240), 0.5, 40))


# ------------------------------------------------------------------ marks
def disc(x, y, col, r=1.6):
    glow = material('glow', col, 0.5, 1.6)
    a = [math.tau * i / 64 for i in range(64)]
    v = [(x + q * math.cos(t), -y + q * math.sin(t), 0.05) for q in (r, r * 0.80) for t in a]
    mesh('ring', v, [(i, (i + 1) % 64, 64 + (i + 1) % 64, 64 + i) for i in range(64)], smooth=False, mat=glow).modifiers.new('t', 'SOLIDIFY').thickness = 0.14
    m = material('fill', col, 0.6, 0.9)
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.42
    mesh('fill', [(x + r * 0.8 * math.cos(t), -y + r * 0.8 * math.sin(t), 0.03) for t in a], [list(range(64))], smooth=False, mat=m)


def arrow(pts, col, w=0.45):
    """A thick 3D arrow that rises over the grass."""
    p = [Vector((x, -y, 0)) for x, y in pts]
    if len(p) == 2:
        p = [p[0] + (p[1] - p[0]) * i / 16 for i in range(17)]
    total = sum((b - a).length for a, b in zip(p, p[1:])) or 1
    done, path = 0, []
    for i, q in enumerate(p):
        done += (q - p[i - 1]).length if i else 0
        path.append((done / total, q))
    lift = min(1.3, total * 0.10)
    path = [(k, q + UP * (0.28 + lift * math.sin(math.pi * k))) for k, q in path]
    head_ = min(2.0, total * 0.4)
    cut = 1 - head_ * 0.85 / total
    shaft = [q for k, q in path if k <= cut]
    tip = path[-1][1]
    d = (tip - shaft[-1]); d.z = 0; d.normalize()
    side = Vector((-d.y, d.x, 0))
    v, f = [], []
    for i, q in enumerate(shaft):
        e = (shaft[min(i + 1, len(shaft) - 1)] - shaft[max(i - 1, 0)]); e.z = 0; e.normalize()
        s = Vector((-e.y, e.x, 0)) * w * (0.35 + 0.65 * min(1, i / max(1, len(shaft) * 0.6)))
        v += [q + s, q - s]
        if i:
            f.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    k = len(v); b = shaft[-1]
    v += [b + side * w * 2.5, b - side * w * 2.5, tip]; f.append((k, k + 1, k + 2))
    o = mesh('arrow', v, f, smooth=False, mat=material('arrow', col, 0.35, 0.85))
    t = o.modifiers.new('t', 'SOLIDIFY'); t.thickness, t.offset = 0.28, 0
    e = o.modifiers.new('b', 'BEVEL'); e.width, e.segments = 0.05, 2


def zone(poly, col):
    v = [Vector((x, -y, 0.04)) for x, y in poly]; n = len(v)
    m = material('zone', col, 0.6, 1.0)
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.38
    mesh('zone', v, [list(range(n))], smooth=False, mat=m)
    wall = material('wall', col, 0.6, 1.4)
    wall.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.30
    mesh('wall', v + [q + UP * 1.1 for q in v], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], smooth=False, mat=wall)


# ------------------------------------------------------------------ camera, light, words
class View:
    """The same pinhole camera Blender has, to find where it must stand."""
    def __init__(self, tx, ty, dist, tilt, turn, w, h):
        e, a = math.radians(tilt), math.radians(turn)
        self.at = Vector((tx, -ty, 0.9)) + dist * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        self.rot = (Vector((tx, -ty, 0.9)) - self.at).to_track_quat('-Z', 'Y')
        self.f, self.w, self.h = LENS / SENSOR * max(w, h), w, h

    def px(self, p):
        q = self.rot.inverted() @ (Vector(p) - self.at)
        return self.w / 2 + self.f * q.x / -q.z, self.h / 2 - self.f * q.y / -q.z


def aim(points, box, w, h, tilt, turn):
    x0, y0, x1, y1 = box
    cx, cy = (sum(f([p[i] for p in points]) for f in (min, max)) / 2 for i in (0, 1))
    for step in range(90):
        dist, tx, ty = 9 + step * 0.8, cx, cy
        for _ in range(30):
            v = View(tx, ty, dist, tilt, turn, w, h)
            xy = [v.px((x + dx, -y, z)) for x, y in points for z in (0, 1.95) for dx in (-1.3, 1.3)]
            l, r, t, b = min(p[0] for p in xy), max(p[0] for p in xy), min(p[1] for p in xy), max(p[1] for p in xy)
            tx += ((l + r) / 2 - (x0 + x1) / 2) / v.f * dist * 0.9
            ty += ((t + b) / 2 - (y0 + y1) / 2) / v.f * dist / math.sin(math.radians(tilt)) * 0.7
        if l >= x0 - 3 and r <= x1 + 3 and t >= y0 - 3 and b <= y1 + 3:
            break
    return v


def lamp(kind, name, energy, col, size=1.0, at=(0, 0, 0), to=None, parent=None):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = energy, lin(col)[:3]
    if kind == 'AREA':
        d.size = size
    if kind == 'SUN':
        d.angle = size
    o = add(name, d, parent=parent)
    o.location = at
    if to is not None:
        o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    return o


def words(cam, lines, box, w, h):
    """3D letters in front of everything, the last line yellow. `box` is the space for them, in pixels."""
    f = LENS / SENSOR * max(w, h)
    dist = 3.0
    m = dist / f    # metres for one pixel at that distance
    x0, y0, x1, y1 = box
    gap = 0.10
    each = (y1 - y0) / (len(lines) + gap * (len(lines) - 1))
    root = bpy.data.objects.new('words', None)
    bpy.context.scene.collection.objects.link(root); root.parent = cam
    root.location = (((x0 + x1) / 2 - w / 2) * m, (h / 2 - (y0 + y1) / 2) * m, -dist)
    root.rotation_euler = (math.radians(-7), math.radians(9 if w > h else 0), math.radians(2.5))
    for i, line in enumerate(lines):
        last = i == len(lines) - 1
        size = None
        rim = [(math.cos(math.tau * k / 28), math.sin(math.tau * k / 28)) for k in range(28)]   # the dark edge: 28 shifted copies, because Blender's own offset grows spikes on N and V
        for dx, dy in rim + [(0, 0)]:
            layer = 'back' if (dx, dy) != (0, 0) else 'front'
            cu = bpy.data.curves.new('text', 'FONT')
            cu.body, cu.font, cu.align_x, cu.align_y = line, FONT, 'CENTER', 'CENTER'
            cu.size = 1
            o = add('text', cu, parent=root)
            bpy.context.view_layer.update()
            if size is None:
                bb = [Vector(c) for c in o.bound_box]
                tw, th = max(c.x for c in bb) - min(c.x for c in bb), max(c.y for c in bb) - min(c.y for c in bb)
                size = min(each * m / th, (x1 - x0) * m * 0.97 / tw)
                mid = (max(c.y for c in bb) + min(c.y for c in bb)) / 2
                midx = (max(c.x for c in bb) + min(c.x for c in bb)) / 2
            cu.size = size
            if layer == 'back':
                cu.extrude = size * 0.10
                cu.materials.append(material('textback', (10, 12, 22), 0.4))
            else:
                cu.extrude, cu.bevel_depth, cu.bevel_resolution = size * 0.075, size * 0.012, 3
                cu.materials.append(material('text', (255, 206, 0) if last else (255, 255, 255), 0.25, 0.32, coat=0.6))
            o.location = (-midx * size + dx * size * 0.05, ((len(lines) - 1) / 2 - i) * each * (1 + gap) * m - mid * size + dy * size * 0.05, (0 if layer == 'back' else size * 0.09))


def main(path):
    global SPEC, FONT, NUMBERS
    SPEC = json.load(open(path, encoding='utf-8'))
    s = SPEC
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    FONT = bpy.data.fonts.load(s['font'])
    w, h = s['size']
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, s.get('percent', 67)
    sc.render.engine = 'CYCLES'
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.denoiser = 'CPU', s.get('samples', 24), True, 'OPENIMAGEDENOISE'
    sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold = True, 0.04
    sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 5, 12
    sc.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('sky'); sc.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = lin((92, 130, 205))
    world.node_tree.nodes['Background'].inputs[1].default_value = 0.55
    NUMBERS = numbers([(p, False) for p in s['players']] + ([(s['hero'], True)] if s.get('hero') else []))
    ground(s)
    v = aim([tuple(q) for q in s['points']], s['box'], w, h, s.get('tilt', 19), s.get('yaw', -6))
    marked = {(r_['x'], r_['y']) for r_ in s['rings']}
    for p in s['players']:
        px, py = v.px((p['x'], -p['y'], 1.0))   # nobody half hidden behind the words or the big face
        a, b, c, d = s['text_box']
        if (p['x'], p['y']) not in marked and ((a - 60 < px < c + 60 and py > b - 90) or (s.get('hero') and abs(px - s['hero']['x']) < s['hero']['height'] * 0.42 and py > s['hero']['y_top'] - 60)):
            continue
        o = player(p, p['pose'], 'worried' if p.get('star') else 'happy', turn=p['turn'])
        k = s.get('player_scale', 1.5)
        o.location, o.scale = (p['x'], -p['y'], 0), (k, k, k)
    for r in s['rings']:
        disc(r['x'], r['y'], r['col'])
    for a in s['arrows']:
        arrow(a['pts'], a['col'])
    for z in s['zones']:
        zone(z['poly'], z['col'])
    if s.get('ball'):
        mesh('ball', *ball(lambda p: Vector((p.x * 0.17 + s['ball'][0], p.y * 0.17 - s['ball'][1], p.z * 0.17 + 0.17)), 24, 16), mat=material('ball', (250, 250, 250), 0.35, 0.15))
    cd = bpy.data.cameras.new('cam'); cam = add('cam', cd); sc.camera = cam
    cd.lens, cd.sensor_width, cd.sensor_fit, cd.clip_start, cd.clip_end = LENS, SENSOR, 'AUTO', 0.1, 400
    cam.location, cam.rotation_mode, cam.rotation_quaternion = v.at, 'QUATERNION', v.rot
    lamp('SUN', 'sun', 3.2, (255, 244, 224), math.radians(4), (60, -80, 60), (52, -34, 0))
    on_pitch = bpy.data.collections.new('pitch'); near = bpy.data.collections.new('near')
    before = set(bpy.data.objects)
    if s.get('hero'):
        q = s['hero']
        hero = player(q, q['mood'], q['mood'], True, turn=math.radians(q.get('turn', -16)))
        dist = 2.6
        m = dist / v.f
        k = q['height'] * m / 1.2     # from the chest to the top of the hair
        hero.parent = cam
        hero.rotation_euler = (Matrix.Rotation(-math.pi / 2, 3, 'X') @ Matrix.Rotation(hero.rotation_euler.z, 3, 'Z') @ Matrix.Rotation(0, 3, 'X')).to_euler()
        top = q['y_top']
        hero.scale = (k, k, k)
        hero.location = ((q['x'] - w / 2) * m, (h / 2 - top) * m - 2.10 * k, -dist)
        for name, e, col, at, size in (('key', 62, (255, 246, 235), (-1.5, 1.2, -0.6), 1.2), ('fill', 22, (200, 220, 255), (1.8, 0.2, -0.4), 1.5), ('rim', 60, s['rim'], (1.7, 1.1, -4.2), 0.8), ('rim2', 45, (120, 190, 255), (-1.0, 1.0, -4.4), 0.7)):
            lamp('AREA', name, e, col, size, at, (hero.location.x, 0.05, -dist), cam)
    words(cam, s['lines'], s['text_box'], w, h)
    # the sun must not throw the big player's shadow across the whole pitch, and his lamps must not light the grass
    for o in set(bpy.data.objects):
        if o.type in ('LIGHT', 'EMPTY', 'CAMERA'):
            continue
        (on_pitch if o in before else near).objects.link(o)
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            c = on_pitch if o.name.startswith('sun') else near
            o.light_linking.receiver_collection = c
            o.light_linking.blocker_collection = c
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = s['out']
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(args[0])
