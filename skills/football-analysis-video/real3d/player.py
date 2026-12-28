"""One footballer for Blender: body, skin, hair, shirt that moves, shorts, socks and boots, moved by recorded movement or by a pose.

Positions are in pitch coordinates: x along the pitch, y up, z across, metres. The body is the MakeHuman base body (CC0) through human.py.
"""
import math, os, pathlib, sys
HERE = pathlib.Path(__file__).parent; sys.path[:0] = [str(HERE), str(HERE.parent / 'toon3d')]
from human import *            # noqa: E402,F403
from body import FACES         # noqa: E402
import kits                    # noqa: E402
import cloth as CL             # noqa: E402
from PIL import Image

SRC = {'root': 'Hips', 'spine05': 'Hips', 'spine04': 'LowerBack', 'spine03': 'LowerBack', 'spine02': 'Spine', 'spine01': 'Spine1', 'neck01': 'Neck1', 'head': 'Head', 'clavicle': 'Shoulder', 'upperarm': 'Arm',
       'lowerarm': 'ForeArm', 'wrist': 'Hand', 'upperleg': 'UpLeg', 'lowerleg': 'Leg', 'foot': 'Foot'}


def between(a, b):
    """The smallest turn that takes direction a to direction b."""
    a, b = unit(a), unit(b); v, c = np.cross(a, b), a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c + 1e-9)


def rgb(h):
    if isinstance(h, str): h = int(h.strip('#'), 16)
    c = [(h >> s & 255) / 255 for s in (16, 8, 0)]
    return tuple(x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


# ---------------------------------------------------------------- materials
def material(name, build=None, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links; b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    for key, v in k.items(): b.inputs[key.replace('_', ' ')].default_value = v
    if build: build(n, l, b)
    return m


def node(n, kind, **k):
    x = n.new('ShaderNode' + kind)
    for key, v in k.items():
        if key in x.inputs: x.inputs[key].default_value = v
        else: setattr(x, key, v)
    return x


def picture(name, im, linear=False):
    """A PIL picture as a Blender image, without a file next to it."""
    a = np.asarray(im.convert('RGBA'))[::-1].astype('f') / 255
    q = bpy.data.images.new(name, im.width, im.height, alpha=True); q.colorspace_settings.name = 'Non-Color' if linear else 'sRGB'; q.pixels.foreach_set(a.ravel()); q.update(); q.pack()
    return q


def mix_rgb(n, l, a, b, f, kind='MIX'):
    m = n.new('ShaderNodeMix'); m.data_type, m.blend_type = 'RGBA', kind
    for s, v in ((0, f), (6, a), (7, b)):
        if hasattr(v, 'links') or hasattr(v, 'is_output'): l.new(v, m.inputs[s])
        else: m.inputs[s].default_value = (*v, 1) if isinstance(v, tuple) else v
    return m.outputs[2]


def cloth_bump(n, l, b, wrinkle=.8):
    k = n.new('ShaderNodeAttribute'); k.attribute_name = 'rest'
    weave = node(n, 'TexVoronoi', Scale=520); l.new(k.outputs['Vector'], weave.inputs['Vector'])
    m = node(n, 'Mapping'); m.inputs['Scale'].default_value = (1.5, .62, 1.5); m.inputs['Rotation'].default_value = (.5, 0, .45); l.new(k.outputs['Vector'], m.inputs['Vector'])
    fold = node(n, 'TexNoise', noise_type='RIDGED_MULTIFRACTAL', Scale=5.5, Detail=2.2, Roughness=.42, Distortion=.9); l.new(m.outputs[0], fold.inputs['Vector'])
    a = node(n, 'Bump', Strength=wrinkle, Distance=.030); l.new(fold.outputs[0], a.inputs['Height'])
    c = node(n, 'Bump', Strength=.22, Distance=.0007); l.new(weave.outputs[0], c.inputs['Height']); l.new(a.outputs[0], c.inputs['Normal']); l.new(c.outputs[0], b.inputs['Normal'])


def shirt_material(k, name, num):
    front = picture('shirt_' + name, kits.shirt(k, name, num))
    L = 512; s = np.zeros((4, L, 3), 'u1'); s[:] = kits._px(k['shirt']); cw = k.get('cuff_w', .03)
    t = np.linspace(0, 1.2, L)
    for a, b_ in k.get('hoops', []): s[:, (t > .66 - b_) & (t < .66 - a)] = kits._px(k['hoop'])
    s[:, t > .66 - cw] = kits._px(k['cuff']) if not k.get('hoops') or k.get('cuff_w') else s[0, 0]
    if k.get('hoops') and not k.get('cuff_w'):
        for a, b_ in k['hoops']: s[:, (t > .66 - b_) & (t < .66 - a)] = kits._px(k['hoop'])
    sleeve = picture('sleeve_' + name, Image.fromarray(s))
    q = np.zeros((4, 256, 4), 'u1'); u = np.linspace(-.1, .1, 256)
    if k.get('side'):
        q[..., :3] = kits._px(k['side'])
        for c in (-.026, 0, .026): q[:, np.abs(u - c) < .0075, 3] = 255
    side = picture('side_' + name, Image.fromarray(q))

    def build(n, l, b):
        uv = lambda q: (lambda x: (setattr(x, 'uv_map', q), x.outputs[0])[1])(n.new('ShaderNodeUVMap'))
        def tex(im, q, ext='EXTEND'):
            x = n.new('ShaderNodeTexImage'); x.image, x.extension = im, ext; l.new(uv(q), x.inputs[0]); return x
        at = lambda nm: (lambda x: (setattr(x, 'attribute_name', nm), x.outputs['Fac'])[1])(n.new('ShaderNodeAttribute'))
        c = tex(front, 'UV').outputs[0]; e = tex(side, 'side'); f = node(n, 'Math', operation='MULTIPLY'); l.new(e.outputs[1], f.inputs[0]); l.new(at('flank'), f.inputs[1])
        c = mix_rgb(n, l, c, e.outputs[0], f.outputs[0]); c = mix_rgb(n, l, c, tex(sleeve, 'sleeve').outputs[0], at('arm'))
        g = node(n, 'Math', operation='LESS_THAN'); g.inputs[1].default_value = .016; l.new(at('edge'), g.inputs[0])
        c = mix_rgb(n, l, c, rgb(k['collar']), g.outputs[0]); c = mix_rgb(n, l, (0., 0., 0.), c, .86); l.new(c, b.inputs['Base Color']); cloth_bump(n, l, b)
    return material('shirt_' + name, build, Roughness=.62, Specular_IOR_Level=.10)


def shorts_material(k, name, num):
    im = Image.new('RGBA', (512, 512), kits._px(k['shorts']) + (255,)); im.alpha_composite(kits.shorts_number(k, num).resize((150, 150)), (90, 270)); front = picture('shorts_' + name, im)
    q = np.zeros((4, 256, 4), 'u1'); u = np.linspace(-.1, .1, 256)
    if k.get('shorts_side'):
        q[..., :3] = kits._px(k['shorts_side'])
        for c in (-.026, 0, .026): q[:, np.abs(u - c) < .0075, 3] = 255
    side = picture('sside_' + name, Image.fromarray(q))

    def build(n, l, b):
        def tex(im, q):
            v = n.new('ShaderNodeUVMap'); v.uv_map = q; x = n.new('ShaderNodeTexImage'); x.image, x.extension = im, 'EXTEND'; l.new(v.outputs[0], x.inputs[0]); return x
        at = lambda nm: (lambda x: (setattr(x, 'attribute_name', nm), x.outputs['Fac'])[1])(n.new('ShaderNodeAttribute'))
        e = tex(side, 'side'); f = node(n, 'Math', operation='MULTIPLY'); l.new(e.outputs[1], f.inputs[0]); l.new(at('flank'), f.inputs[1]); c = mix_rgb(n, l, tex(front, 'UV').outputs[0], e.outputs[0], f.outputs[0])
        if k.get('shorts_edge'):
            g = node(n, 'Math', operation='LESS_THAN'); g.inputs[1].default_value = .018; l.new(at('hem'), g.inputs[0]); c = mix_rgb(n, l, c, rgb(k['shorts_edge']), g.outputs[0])
        l.new(c, b.inputs['Base Color']); cloth_bump(n, l, b, .7)
    return material('shorts_' + name, build, Roughness=.7, Specular_IOR_Level=.10)


def sock_material(k, name):
    L = 512; s = np.zeros((4, L, 3), 'u1'); s[:] = kits._px(k['sock']); t = np.linspace(0, .5, L)          # metres below the top edge
    for a, b_, c in k['bands']: s[:, (t > a) & (t < b_)] = kits._px(c)
    im = picture('sock_' + name, Image.fromarray(s))

    def build(n, l, b):
        v = n.new('ShaderNodeUVMap'); v.uv_map = 'UV'; x = n.new('ShaderNodeTexImage'); x.image, x.extension = im, 'EXTEND'; l.new(v.outputs[0], x.inputs[0]); l.new(x.outputs[0], b.inputs['Base Color'])
        r = n.new('ShaderNodeAttribute'); r.attribute_name = 'rest'; w = node(n, 'TexNoise', Scale=900, Detail=1); l.new(r.outputs['Vector'], w.inputs['Vector'])
        c = node(n, 'Bump', Strength=.35, Distance=.0008); l.new(w.outputs[0], c.inputs['Height']); l.new(c.outputs[0], b.inputs['Normal'])
    return material('sock_' + name, build, Roughness=.9, Specular_IOR_Level=.10)


def skin_nodes(n, l, b):
    c, k = node(n, 'Attribute', attribute_name='tone'), node(n, 'Attribute', attribute_name='rest')
    spots = node(n, 'TexNoise', Scale=60, Detail=6); l.new(k.outputs['Vector'], spots.inputs['Vector'])
    m = node(n, 'HueSaturation'); l.new(c.outputs['Color'], m.inputs['Color']); r = node(n, 'MapRange'); r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = .84, 1.14
    l.new(spots.outputs[0], r.inputs['Value']); l.new(r.outputs[0], m.inputs['Value']); l.new(m.outputs[0], b.inputs['Base Color'])
    pores = node(n, 'TexNoise', Scale=700, Detail=2); l.new(k.outputs['Vector'], pores.inputs['Vector']); u = node(n, 'Bump', Strength=.16, Distance=.0007); l.new(pores.outputs[0], u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal'])
    sweat = node(n, 'TexNoise', Scale=9, Detail=2); l.new(k.outputs['Vector'], sweat.inputs['Vector']); s = node(n, 'MapRange'); s.inputs['To Min'].default_value, s.inputs['To Max'].default_value = .30, .56
    l.new(sweat.outputs[0], s.inputs['Value']); l.new(s.outputs[0], b.inputs['Roughness'])


def eye_nodes(iris, dark):
    def build(n, l, b):
        k = n.new('ShaderNodeTexCoord'); s = n.new('ShaderNodeSeparateXYZ'); l.new(k.outputs['Object'], s.inputs[0]); neg = node(n, 'Math', operation='MULTIPLY'); neg.inputs[1].default_value = -1; ac = node(n, 'Math', operation='ARCCOSINE')
        l.new(s.outputs['Y'], neg.inputs[0]); l.new(neg.outputs[0], ac.inputs[0]); r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        st = [(0, (.002, .002, .002)), (.2, (.002, .002, .002)), (.23, iris), (.42, dark), (.50, dark), (.55, (.72, .69, .66)), (1, (.7, .58, .54))]
        while len(e) < len(st): e.new(.5)
        for x, (at, c) in zip(e, st): x.position, x.color = at, (*c, 1)
        l.new(ac.outputs[0], r.inputs[0]); l.new(r.outputs[0], b.inputs['Base Color'])
    return build


def hair_material(name, c, rough=.5):
    def build(n, l, b):
        i = n.new('ShaderNodeHairInfo'); r = node(n, 'MapRange'); r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = .55, 1.5; l.new(i.outputs['Random'], r.inputs['Value']); h = node(n, 'HueSaturation'); h.inputs['Color'].default_value = (*c, 1); l.new(r.outputs[0], h.inputs['Value']); l.new(h.outputs[0], b.inputs['Base Color'])
    return material(name, build, Roughness=rough, Specular_IOR_Level=.28)


# ---------------------------------------------------------------- the player
class Footballer(Human):
    """kit: a dict from kits.KITS. hair: 'short', 'swept', 'crop', 'curls' or 'long'. under: colour of a tight long-sleeved shirt below the jersey. full: how thick the beard is."""

    def __init__(self, kit, name, num, height=1.78, skin='#d9a27e', hair='#2a1a12', style='short', beard=None, boot='#f2f4f6', african=0.0, muscle=.40, long=False, face=None, near=True, seed=1, glove=None, under=None, full=1.0):
        mix = {'macrodetails/universal-male-young-maxmuscle-averageweight': muscle, 'macrodetails/universal-male-young-averagemuscle-averageweight': .8 - muscle, 'macrodetails/universal-male-young-averagemuscle-minweight': .2,
               'macrodetails/caucasian-male-young': 1 - african, 'macrodetails/african-male-young': african}
        g = np.random.default_rng(seed + 100)            # nobody has the same face
        for path in FACES: mix[path] = float(g.uniform(0, .75)) * (g.random() < .5)
        mix.update(face or {}); mix = {k: v for k, v in mix.items() if v}
        super().__init__(mix, height)
        self.glove, self.full = glove, full; full = self.full; k = self.kit = kits.KITS[kit] if isinstance(kit, str) else kit; self.name, self.near, self.long = name, near, long
        self.rng = rng = np.random.default_rng(seed); V = self.V; s = self.s = height / 1.78
        self.moving, self.fixed, self.hairs = [], [], []
        arm, fore = self.along('upperarm'), self.along('lowerarm'); y = V[:, 1]
        trunk = self.trunk = self.is_('root', 'spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'clavicle', 'neck01'); legs = self.is_('upperleg', 'lowerleg', 'foot'); limb = self.is_('upperarm', 'lowerarm', 'wrist') | np.array([m.startswith('finger') for m in self.main])
        nk = self.head['neck01']; collar = nk[1] + .022 * s - .030 * s * np.clip((V[:, 2] - nk[2]) / .06, -1, 1)
        hip, knee, ank = self.head['upperleg.L'][1], self.head['lowerleg.L'][1], self.head['foot.L'][1]
        past = np.where(self.is_('upperarm'), arm, np.where(self.is_('lowerarm'), 1 + fore, np.where(self.is_('wrist') | np.array([m.startswith('finger') for m in self.main]), 9., 0.)))
        cut = 1.90 if long else .72; waist, hem, shorts_end, sock_top = hip + .085 * s, hip - .055 * s, knee + .115 * s, knee - .045 * s
        self.sizes = dict(collar=collar, cut=cut, waist=waist, hem=hem)

        # skin: only what the clothes leave open
        leg_y = legs & (y < sock_top - .02) | (trunk & (y < collar - .02)) | (self.is_('upperleg') & (y > shorts_end + .10 * s)) | (limb & (past < (1.88 if under else cut) - .14) & (past > -1) & ~self.is_('wrist'))
        self._skin(~leg_y, skin, hair, style, beard)
        # boots and socks
        sock = self.cut('sock', ['body'], np.where(legs, np.minimum(sock_top - y, y - ank * .62), -1), sock_material(k, name), .0045 * s, levels=1, thick=0, relax=4); self._limb_uv(sock, sock_top)
        self._boots(boot, ank)
        if under:          # a tight long-sleeved shirt under the jersey
            m = material('under_' + name, lambda n, l, b: cloth_bump(n, l, b, .5), Base_Color=(*rgb(under), 1), Roughness=.6, Specular_IOR_Level=.15); o = self.cut('under', ['body'], np.where(limb, np.minimum(past - .40, 1.90 - past) * .28 * s, -1), m, .0032 * s, levels=1, thick=0, relax=1); self._attr(o, 'rest', self.pieces[-1][2])
        # shorts, then the shirt over them
        W = self.W
        f = np.where(limb | self.is_('head', 'neck01'), -1, np.minimum(waist - y, np.where(legs, y - shorts_end, 1)))
        low = smooth(waist - y, .02, .30 * s); push = .006 + .034 * s * low
        self._garment('shorts', ['helper-tights'], f, push, shorts_material(k, name, num), dict(hold=lambda q: .9 * smooth(q['down'], .035, 0) + .012, loose=1.03, relax=9))
        f = np.where(self.is_('head') | legs & (y < hem), -1, np.where(limb, (cut - past) * .28 * s, np.minimum(collar - y, y - hem)))
        push = np.where(limb, .007 + (.016 if not long else .010) * s * smooth(past, .05, .7), .005 + .017 * s * smooth(nk[1] - .16 - y, 0, .3)) * smooth(collar - y, -.01, .07) + .003
        self._garment('shirt', ['helper-tights'], f, push, shirt_material(k, name, num), dict(hold=lambda q: np.maximum(.95 * smooth(q['edge'], .03, .0) * q['top'], np.where(q['arm'] > .5, .05, .010)), loose=1.045, relax=7))
        # a coarse body under the clothes that pushes them out
        ids = np.array(sorted({q[0] for f in self.F['helper-tights'] for q in f})); ids = ids[~self.is_('head', 'foot')[ids]]
        self.core = dict(ids=ids, rest=V[ids], N=self.N[ids], W=self.W[ids], margin={'shorts': np.full(len(ids), .004), 'shirt': np.where((y[ids] < waist + .01) & ~limb[ids], .013, .0045)})
        for g in self.moving: g['cloth'].partners(g['rest'], self.core['rest'])
        self._align()

    # ------------------------------------------------ parts
    def _attr(self, o, name, v):
        t = 'FLOAT_VECTOR' if v.ndim == 2 else 'FLOAT'; a = o.data.attributes.new(name, t, 'POINT'); a.data.foreach_set('vector' if v.ndim == 2 else 'value', np.asarray(v, 'f').ravel())

    def _uv(self, o, name, uv):
        ix = np.zeros(len(o.data.loops), 'i'); o.data.loops.foreach_get('vertex_index', ix); q = o.data.uv_layers.get(name) or o.data.uv_layers.new(name=name); q.data.foreach_set('uv', np.asarray(uv, 'f')[ix].ravel())

    def _limb_uv(self, o, top):
        P = self.pieces[-1][2]; self._uv(o, 'UV', np.stack([(top - P[:, 1]) / .5, np.full(len(P), .5)], 1)); self._attr(o, 'rest', P)

    def _boots(self, colour_, ank):
        V, y = self.V, self.V[:, 1]; f = np.where(self.is_('foot', 'lowerleg'), ank * .84 - y + .12 * np.minimum(0, V[:, 2] - self.head['foot.L'][2]), -1); s = self.s
        def build(n, l, b):
            r = n.new('ShaderNodeAttribute'); r.attribute_name = 'rest'; w = node(n, 'TexVoronoi', Scale=170); l.new(r.outputs['Vector'], w.inputs['Vector']); c = node(n, 'Bump', Strength=.25, Distance=.0012); l.new(w.outputs[0], c.inputs['Height']); l.new(c.outputs[0], b.inputs['Normal'])
            z = n.new('ShaderNodeSeparateXYZ'); l.new(r.outputs['Vector'], z.inputs[0]); g = node(n, 'Math', operation='LESS_THAN'); g.inputs[1].default_value = .017; l.new(z.outputs['Y'], g.inputs[0]); l.new(mix_rgb(n, l, rgb(colour_), (.02, .02, .022), g.outputs[0]), b.inputs['Base Color'])
        mat = material('boot_' + self.name, build, Roughness=.32, Coat_Weight=.25); ball = self.is_('foot') & (V[:, 2] > self.tail['foot.L'][2] - .02 * s)
        o = self.cut('boot', ['body'], f, mat, np.where(ball, .0085, .004) * s, levels=0, thick=0, relax=2); self.pieces.pop(); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(o.data); b.free()
        r = o.modifiers.new('r', 'REMESH'); r.mode, r.voxel_size = 'VOXEL', .0042 * s; q = o.modifiers.new('s', 'SMOOTH'); q.factor, q.iterations = .5, 14; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
        P = np.array([v.co[:] for v in me.vertices]) @ TURN; F = [list(p.vertices) for p in me.polygons]; e.to_mesh_clear(); bpy.data.objects.remove(o); low = P[:, 1].min(); P[:, 1] = np.maximum(P[:, 1] - low, .0015)
        for sd in (1, -1):         # studs
            c = P[(P[:, 0] * sd > 0) & (P[:, 1] < .004)]; z0, z1 = c[:, 2].min(), c[:, 2].max(); cx = lambda z: np.median(c[np.abs(c[:, 2] - z) < .012][:, 0])
            for z, dx in [(z0 + .025, .016), (z0 + .025, -.016), (z1 - .035, .022), (z1 - .035, -.022), (z1 - .075, .028), (z1 - .075, -.026)]:
                k0 = len(P); a = np.linspace(0, 6.283, 9)[:-1]; ring = lambda r_, y_: np.stack([cx(z) + dx * s + r_ * np.cos(a), np.full(8, y_), z + r_ * np.sin(a)], 1); P = np.concatenate([P, ring(.0065, .003), ring(.0045, -.009)]); F += [[k0 + i, k0 + (i + 1) % 8, k0 + 8 + (i + 1) % 8, k0 + 8 + i] for i in range(8)] + [[k0 + 8 + i for i in range(8)]]
        P[:, 1] += .009; o = mesh('boot_' + self.name, P, F, mat, None, 0, 0, closed=True); self._attr(o, 'rest', P)
        from scipy.spatial import cKDTree
        ids = np.where(self.is_('foot', 'lowerleg') & (np.arange(len(V)) < 13380))[0]; d, k = cKDTree(V[ids]).query(P, k=4); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); self.pieces.append([o, None, P, np.einsum('nk,nkb->nb', w, self.W[ids][k])])

    def _garment(self, name, groups, field, push, mat, how):
        """Cuts the piece from the body, makes its net finer and prepares it for the cloth simulation."""
        o = self.cut(name, groups, field, mat, push, levels=0, thick=0, relax=how['relax']); rest = self.pieces.pop()[2]; W = None
        # cut() has no weights for new points in one place we can reach, so take them from the nearest points of the body
        faces = [list(p.vertices) for p in o.data.polygons]; edge = np.array([a.value for a in o.data.attributes['edge'].data]); bpy.data.objects.remove(o)
        from scipy.spatial import cKDTree
        ids = np.array(sorted({q[0] for g in groups for f in self.F[g] for q in f})); d, j = cKDTree(self.V[ids]).query(rest, k=3); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); W = np.einsum('nk,nkb->nb', w, self.W[ids][j])
        ar = np.einsum('nk,nk->n', w, (self.is_('upperarm', 'lowerarm', 'wrist')[ids].astype(float))[j]); past = np.einsum('nk,nk->n', w, np.where(self.is_('upperarm'), self.along('upperarm'), np.where(self.is_('lowerarm'), 1 + self.along('lowerarm'), 0))[ids][j])
        lg = np.einsum('nk,nk->n', w, self.is_('upperleg')[ids].astype(float)[j])
        P, F, (W, edge, ar, past, lg) = CL.split(rest, faces, [W, edge, ar, past, lg])
        if self.near: P, F, (W, edge, ar, past, lg) = CL.split(P, F, [W, edge, ar, past, lg]) if name == 'none' else (P, F, (W, edge, ar, past, lg))
        F = np.array(F); N = CL.normals(P, F); N = -N if (N * (P - P.mean(0))).sum(1).mean() < 0 else N
        top = P[:, 1].max(); q = dict(edge=edge, down=top - P[:, 1], arm=ar, top=(P[:, 1] > self.sizes['waist'] + .2).astype(float) * (ar < .5))
        o = mesh(name + '_' + self.name, P, F.tolist(), mat, None, 1, .0016)
        c = CL.Cloth(P, F, how['hold'](q), how['loose'], .05); self._attr(o, 'rest', P); self._attr(o, 'edge', np.where(q['top'] > .5, edge, 1.0) if name == 'shirt' else edge); self._attr(o, 'arm', smooth(ar, .42, .58))
        z0 = self.head['spine03'][2] if name == 'shirt' else self.head['upperleg.L'][2]
        self._attr(o, 'flank', ((np.abs(N[:, 0]) > .55) & (ar < .5)).astype(float)); self._uv(o, 'side', np.stack([(P[:, 2] - z0 - .0) / .2 + .5, np.full(len(P), .5)], 1))
        if name == 'shirt':
            sh = self.head['upperarm.L'][1]; s = self.s; back = N[:, 2] < 0; u = np.where(back, -P[:, 0], P[:, 0]) / s / kits.MW + .5; u = np.clip(u, .003, .997) * .5; v = 1 - (.09 + (sh - P[:, 1]) / s) / kits.MH
            self._face_uv(o, F, u, v, N); self._uv(o, 'sleeve', np.stack([past / 1.2 if not self.long else past / 1.9 * .66 / 1.2, np.full(len(P), .5)], 1))
        else:
            self._attr(o, 'hem', np.where(lg > .5, edge, 1.0)); back = N[F].mean(1)[:, 2] < 0; uu = np.where(back[:, None], .01, np.clip((P[F][:, :, 0] + .25) / .5, .02, .98)); vv = 1 - (self.sizes['waist'] - P[F][:, :, 1]) / .5; o.data.uv_layers.new(name='UV').data.foreach_set('uv', np.stack([uu, vv], -1).astype('f').ravel())
        self.moving.append(dict(name=name, o=o, rest=P, W=W, cloth=c, F=F))

    def _face_uv(self, o, F, u, v, N):
        """Front and back lie next to each other in the picture: every face takes one side only."""
        back = N[F].mean(1)[:, 2] < 0; x = self.rest_x = None; q = o.data.uv_layers.new(name='UV'); P = np.zeros(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', P); X = P.reshape(-1, 3)[:, 0] / self.s
        uu = np.where(back[:, None], np.clip(-X[F] / kits.MW + .5, .003, .997) * .5 + .5, np.clip(X[F] / kits.MW + .5, .003, .997) * .5); q.data.foreach_set('uv', np.stack([uu, v[F]], -1).astype('f').ravel())

    def _skin(self, keep, skin, hair, style, beard):
        full = self.full
        V, s, rng = self.V, self.s, self.rng; m = material('skin_' + self.name, skin_nodes, Subsurface_Weight=.10 if self.near else 0, Subsurface_Scale=.003, Specular_IOR_Level=.36); m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value = (1, .35, .2)
        o, ids = self.piece('skin_' + self.name, ['body'], keep, m, levels=1); p = V[ids]; base_c = np.array(rgb(skin)) * (.80, .70, .66); tone = np.tile(base_c, (len(ids), 1)); H = self.is_('head')[ids]
        el = self.eyes['l'][0]; face = V[:13380][self.main[:13380] == 'head']; nose = face[face[:, 2].argmax()]; top = V[:13380, 1].max(); self.C = np.array([0, el[1] + (top - el[1]) * .32, self.head['head'][2] - .012]); self.top, self.el, self.nose = top, el, nose; q = face[(np.abs(face[:, 0]) < .006) & (face[:, 2] > nose[2] - .055)]; self.chin = q[q[:, 1].argmin()]
        def blush(at, r, c, k): w = np.exp(-(((p - at) / r) ** 2).sum(1))[:, None] * k; tone[:] = tone * (1 - w) + np.array(c) * base_c * w
        for q in (1, -1):
            blush((q * .043, nose[1] + .002, nose[2] - .045), (.024, .02, .04), (1.05, .8, .76), .7); blush(face[(face[:, 0] * q).argmax()], (.014, .035, .03), (1.0, .74, .7), .7); blush((q * el[0], el[1], el[2] + .01), (.02, .013, .03), (.72, .62, .62), .6)
        blush(nose, (.012, .012, .014), (1.05, .76, .7), .7)
        lip = np.linalg.norm(target('expression/units/caucasian/mouth-protusion'), axis=1); lip = clamp(lip / lip.max() * 1.55 - .5)[ids][:, None]; tone = tone * (1 - lip) + base_c * (.92, .52, .5) * lip
        if beard: w = (smooth(self._beard(p), 0, .02) * H)[:, None] * min(.8, .42 * full); tone = tone * (1 - w) + np.array(rgb(beard)) * w
        scalp = (smooth(self._hairline(p), -.02, .1) * H)[:, None] * (.88 if self.near else .97); tone = tone * (1 - scalp) + np.array(rgb(hair)) * scalp
        if self.glove: w = (self.is_('wrist') | np.array([m.startswith('finger') for m in self.main]))[ids]; tone[w] = rgb(self.glove)
        colour(o, 'tone', np.c_[tone, np.ones(len(ids))]); self._attr(o, 'rest', p); every = np.ones(len(V), bool)
        dark = material('lash', Base_Color=(.012, .008, .006, 1), Roughness=.6)
        if self.near: self.piece('teeth', ['helper-upper-teeth', 'helper-lower-teeth'], every, material('teeth', Base_Color=(.7, .66, .58, 1), Roughness=.25), -.0004, 1); self.lashes(dark, rng)
        self.balls = {}; e = material('eye_' + self.name, eye_nodes(rgb('#4a2c18'), rgb('#1c0f08')), Roughness=.05, Coat_Weight=1.0)
        for q in 'lr':
            me = bpy.data.meshes.new('eye'); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=16, radius=1); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(e)
            x = bpy.data.objects.new('eye', me); bpy.context.collection.objects.link(x); self.balls[q] = x
        self._hair(style, hair, beard)

    def _hairline(self, p):
        f, h = (p[..., 2] - self.C[2]) / .1, (p[..., 1] - self.el[1]) / (self.top - self.el[1]); return h - np.interp(f, [-1.2, -.55, -.12, .02, .3, .62, 1.2], [-.62, -.5, -.02, -.1, .3, .52, .56])

    def _beard(self, p):
        """Above 0 on the jaw, chin and upper lip."""
        n, z = self.nose, p[..., 2]; lo = n[1] - .024; x = np.abs(p[..., 0]); mouth = np.hypot(p[..., 0] / 2.4, p[..., 1] - (n[1] - .040)) - .0085
        jaw = np.minimum(lo + .52 * np.maximum(0, x - .030) - p[..., 1], p[..., 1] - (self.chin[1] - .003 + .5 * np.maximum(0, self.chin[2] - z - .055))); return np.minimum(np.minimum(jaw, mouth), z - (self.C[2] + .0))

    def _roots(self, where, n):
        F_ = [[q[0] for q in f] for f in self.F['body']]; F_ = [f for f in F_ if all(self.main[i] == 'head' for i in f) and where(self.V[f]).min() > 0]; T = np.array([t for f in F_ for t in ((f[0], f[1], f[2]), *(((f[0], f[2], f[3]),) if len(f) > 3 else ()))]); A, B, D = (self.V[T[:, i]] for i in range(3))
        a = np.linalg.norm(np.cross(B - A, D - A), axis=1); k = self.rng.choice(len(T), n, p=a / a.sum()); u, v = self.rng.random(n), self.rng.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
        N = self.N[T[k]].mean(1); return A[k] + (B[k] - A[k]) * u[:, None] + (D[k] - A[k]) * v[:, None], N / np.linalg.norm(N, axis=1, keepdims=True)

    def _hair(self, style, col, beard):
        full = self.full
        rng = self.rng; n = {'short': 24000, 'swept': 26000, 'crop': 20000, 'curls': 15000, 'long': 22000}[style]; n = n if self.near else n // 2; thick = 1.0 if self.near else 1.8
        R, N = self._roots(self._hairline, n); keep = self._hairline(R) > rng.random(len(R)) * .07; R, N = R[keep], N[keep]; up = smooth(R[:, 1] - self.el[1], .02, .1); front = smooth(R[:, 2] - self.C[2], 0, .08); mt = hair_material('hair_' + self.name, rgb(col), .3 if style != 'curls' else .45)
        if style == 'curls':
            K = 22; L = .052 + .030 * up; g = R[rng.choice(len(R), 900, replace=False)]; w = np.array([((g - r) ** 2).sum(1).argmin() for r in R]); ph, pit = rng.uniform(0, 6.28, 900)[w], rng.uniform(2.2, 3.6, 900)[w]; rad_ = rng.uniform(.0045, .0085, 900)[w]; gN = np.array([N[((R - q) ** 2).sum(1).argmin()] for q in g])[w]; g = g[w]
            e = np.cross(gN, [0, 1, .2]); e /= np.linalg.norm(e, axis=1, keepdims=True); f = np.cross(gN, e); P = np.zeros((len(R), K, 3)); wob = rng.normal(size=(len(R), 3)) * .0016
            for i in range(K):
                t = i / (K - 1); a = ph + pit * 6.28 * t; r = rad_ * min(1, t * 4); c = R * (1 - min(1, t * 2.5)) + g * min(1, t * 2.5) + gN * (L * t)[:, None]; c[:, 1] -= .010 * t * t; P[:, i] = c + (e * np.cos(a)[:, None] + f * np.sin(a)[:, None]) * r[:, None] + wob * min(1, t * 3)
        else:
            K = 7; crown = self.C + [.012, .09, -.05]; away = R - crown; away -= N * (away * N).sum(1, keepdims=True); away /= np.linalg.norm(away, axis=1, keepdims=True) + 1e-9; q = 420; g = R[rng.choice(len(R), q, replace=False)]; w = ((R[:, None] - g[None]) ** 2).sum(2).argmin(1); gr = rng.normal(size=(q, 3))
            L = {'short': .012 + .030 * up + .006 * front, 'swept': .015 + .040 * up, 'crop': .006 + .012 * up, 'long': .03 + .05 * up}[style] * rng.uniform(.8, 1.15, len(R)); D = away * (1 - .4 * front * up)[:, None] + N * (.35 + .5 * front * up)[:, None] + gr[w] * .22 + np.cross(N, away) * .3; D /= np.linalg.norm(D, axis=1, keepdims=True)
            P = np.zeros((len(R), K, 3)); P[:, 0] = R - N * .001
            for i in range(1, K): D += np.array([0, -.10, .0]) + rng.normal(size=D.shape) * .04; D += N * np.maximum(0, .12 - (D * N).sum(1))[:, None]; D /= np.linalg.norm(D, axis=1, keepdims=True); P[:, i] = P[:, i - 1] + D * (L / (K - 1))[:, None]
            cl = np.zeros((q, K, 3)); np.add.at(cl, w, P); cl /= np.bincount(w, minlength=q)[:, None, None] + 1e-9; t = (np.linspace(0, 1, K) ** 1.3 * .5)[None, :, None]; P = P * (1 - t) + cl[w] * t
        self.hairs.append((strands('hair_' + self.name, P, .00010 * thick, mt), P))
        if beard:
            R, N = self._roots(self._beard, int(9000 * full) if self.near else int(2500 * full)); D = N * .5 + np.array([0, -.8, .1]) + rng.normal(size=R.shape) * .25; D /= np.linalg.norm(D, axis=1, keepdims=True); L = rng.uniform(.002, .0055, len(R)) * full; P = np.stack([R + D * (L * t)[:, None] for t in (0, .35, .7, 1)], 1); self.hairs.append((strands('beard_' + self.name, P, .00008 * thick, hair_material('beard_' + self.name, rgb(beard), .4)), P))
        tree, _ = self.surface(); B = []
        for q in (1, -1):
            c = self.el * [q, 1, 1]
            for _ in range(420 if self.near else 120):
                u = rng.random(); x = c[0] + q * (-.018 + .040 * u); yy = c[1] + .0150 + .0068 * math.sin(math.pi * min(1, .12 + u * .86)) - .0005 * u + rng.normal() * (.0021 * (1 - u * .6)); h = tree.ray_cast([x, yy, .4], [0, 0, -1])
                if h[0] is None: continue
                r0, n0 = np.array(h[0]), np.array(h[1]); n0 = n0 if n0[2] > 0 else -n0; d = unit(np.array([q * (.35 + .8 * u), .75 * (1 - u) - .12, 0]) + n0 * .22 + rng.normal(size=3) * .1); L = rng.uniform(.006, .0095); B.append([r0 + d * L * t - n0 * .0025 * t * t for t in np.linspace(0, 1, 5)])
        B = np.array(B); self.hairs.append((strands('brow_' + self.name, B, .00009 * thick, mt), B))

    # ------------------------------------------------ movement
    def _align(self):
        self.rest_dir = {b: unit(self.tail[b] - self.head[b]) for b in self.names}
        self.curl = {}
        for s in ('L', 'R'):
            w, a, b, m = (self.head[k + s] for k in ('wrist.', 'finger2-1.', 'finger5-1.', 'finger3-1.')); h0 = unit(m - w); p0 = unit(np.cross(a - w, b - w)) * (-1 if w[0] > 0 else 1); p0 = unit(p0 - h0 * (h0 @ p0))          # the way the palm faces
            for f in range(1, 6):
                for j in range(1, 4): b = f'finger{f}-{j}.{s}'; d = unit(self.tail[b] - self.head[b]); self.curl[b] = unit(np.cross(d, p0)) if f > 1 else unit(np.cross(d, unit(self.head['finger3-1.' + s] - self.head['finger1-2.' + s])))

    def frames(self, R, rest, grip=(.35, .35)):
        """Turns from a recording or a pose (part -> 3x3 in the world, against its rest pose) into the matrices of this skeleton, hips at 0,0,0."""
        G, M = {}, {}
        for b in self.names:
            stem, _, s = b.partition('.'); side = {'L': 'Left', 'R': 'Right', '': ''}[s]
            if stem.startswith('finger'):
                g = grip[0 if s == 'L' else 1]; j = int(stem[-1]); f = int(stem[6]); G[b] = G[self.parent[b]] @ turn(self.curl[b], (g * (1 + .10 * f) * (.8 if j == 3 else 1)) if f > 1 else g * .4)
            else:
                q = side + SRC[stem]; Q = R[q]
                if stem in ('spine05',): Q = R['Hips']
                if q in rest and stem != 'foot': Q = Q @ between(self.rest_dir[b], rest[q])
                elif stem == 'wrist': Q = R[side + 'Hand'] @ between(self.rest_dir['lowerarm.' + s], rest[side + 'ForeArm'])
                G[b] = Q
        for b in self.names:
            up = self.parent[b]; p = np.zeros(3) if up is None else M[up][:3, :3] @ self.head[b] + M[up][:3, 3]; M[b] = about(G[b], self.head[b], p)
        return M

    def _lbs(self, stack, P, W):
        k = getattr(self, '_k', {}); key = id(W)
        if key not in k: o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); k[key] = (o, w / w.sum(1, keepdims=True)); self._k = k
        o, w = k[key]; T = (stack[o] * w[:, :, None, None]).sum(1); return np.einsum('nij,nj->ni', T[:, :3, :3], P) + T[:, :3, 3], T[:, :3, :3]

    def place(self, M, at, dt=1 / 24, sim=True, first=False, sub=5, face=None, wind=(0, 0, 0), look=None):
        """at: where the hips are. Moves every piece; the clothes go on from where they were."""
        off = np.asarray(at, float); stack = np.stack([M[b] for b in self.names]); self.M = M; delta = sum((self.morph[k] * v for k, v in (face or {}).items() if v), np.zeros_like(self.V))
        put = lambda o, P: (o.data.vertices.foreach_set('co', ((P + off) @ TURN.T).astype('f').ravel()), o.data.update())
        for o, ids, rest, W in self.pieces:
            P = rest if ids is None else rest + (np.einsum('nk,nkj->nj', ids[1], delta[ids[0]]) if isinstance(ids, tuple) else delta[ids]); put(o, self._lbs(stack, P, W)[0])
        c = self.core; B, T = self._lbs(stack, c['rest'], c['W']); N = np.einsum('nij,nj->ni', T, c['N'])
        for g in self.moving:
            goal = self._lbs(stack, g['rest'], g['W'])[0]; P = g['cloth'].step(goal, B, N, c['margin'][g['name']], dt, sub, wind=wind, first=first) if sim else goal; g['now'] = P; put(g['o'], P)
        H = M['head']; Hb = to_blender(H); Hb = Matrix.Translation(Vector((TURN @ off).tolist())) @ Hb
        for o, _ in self.hairs: o.matrix_world = Hb
        for q, o in self.balls.items():
            ctr, r = self.eyes[q]; E = np.eye(4); E[:3, :3] = r * .985 * (H[:3, :3] if look is None else H[:3, :3] @ look); E[:3, 3] = H[:3, :3] @ ctr + H[:3, 3] + off; o.matrix_world = to_blender(E)

    def lowest(self, M):
        """The lowest point of the whole man: for a dive or a slide."""
        c = self.core; return min(self.low(M), self._lbs(np.stack([M[b] for b in self.names]), c['rest'], c['W'])[0][:, 1].min() - .015)

    def low(self, M):
        """The lowest point of the boots for these matrices."""
        stack = np.stack([M[b] for b in self.names]); q = next(p for p in self.pieces if p[0].name.startswith('boot')); return self._lbs(stack, q[2], q[3])[0][:, 1].min()
