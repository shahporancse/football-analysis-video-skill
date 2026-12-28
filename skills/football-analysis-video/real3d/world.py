"""The ground on a match night: grass, lines, goals, a full bowl of people, boards, floodlights. Same pitch coordinates as the players."""
import math
import numpy as np
from player import *           # noqa: F401,F403
from PIL import ImageDraw, ImageFont

HX, HZ = 52.5, 34.0
B_ = lambda x, y, z: Vector((float(x), float(-z), float(y)))


def lines_picture(k=48):
    W, H = int(112 * k), int(76 * k); im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); X, Y, w = lambda x: (x + 56) * k, lambda z: (z + 38) * k, .12 * k
    box = lambda a, b, c, e: [d.line([X(p[0]), Y(p[1]), X(q[0]), Y(q[1])], fill=255, width=int(w)) for p, q in (((a, b), (c, b)), ((c, b), (c, e)), ((c, e), (a, e)), ((a, e), (a, b)))]
    box(-HX, -HZ, HX, HZ); d.line([X(0), Y(-HZ), X(0), Y(HZ)], fill=255, width=int(w)); ring = lambda x, z, r, a=0, b=360: d.arc([X(x - r), Y(z - r), X(x + r), Y(z + r)], a, b, fill=255, width=int(w)); ring(0, 0, 9.21); dot = lambda x, z: d.ellipse([X(x - .12), Y(z - .12), X(x + .12), Y(z + .12)], fill=255); dot(0, 0)
    for s in (1, -1):
        box(s * HX, -20.16, s * (HX - 16.5), 20.16) if s > 0 else box(-HX, -20.16, -HX + 16.5, 20.16); box(s * HX, -9.16, s * (HX - 5.5), 9.16) if s > 0 else box(-HX, -9.16, -HX + 5.5, 9.16); dot(s * (HX - 11), 0)
        ring(s * (HX - 11), 0, 9.21, *((127, 233) if s > 0 else (-53, 53)))
    return im


def world_pos(n, l):
    g = n.new('ShaderNodeNewGeometry'); s = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'], s.inputs[0]); return g.outputs['Position'], s.outputs['X'], s.outputs['Y'], s.outputs['Z']


def M_(n, l, op, a, b=None, c=None):
    x = node(n, 'Math', operation=op)
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): x.inputs[i].default_value = v
        else: l.new(v, x.inputs[i])
    return x.outputs[0]


def grass_colour(n, l, lines, blade):
    """The same colour for every blade and for the flat ground further away: mown stripes, uneven patches, white lines."""
    P, x, y, z = world_pos(n, l); stripe = M_(n, l, 'LESS_THAN', M_(n, l, 'PINGPONG', M_(n, l, 'ADD', x, 200 + 2.75 * 0), 5.5), 2.75)
    big = node(n, 'TexNoise', Scale=.35, Detail=5); l.new(P, big.inputs['Vector']); fine = node(n, 'TexNoise', Scale=9, Detail=4); l.new(P, fine.inputs['Vector'])
    c = mix_rgb(n, l, (.030, .098, .014), (.054, .150, .024), stripe); c = mix_rgb(n, l, c, (.085, .150, .030), M_(n, l, 'MULTIPLY', M_(n, l, 'SUBTRACT', big.outputs[0], .42), 1.1)); c = mix_rgb(n, l, c, (.018, .055, .008), M_(n, l, 'MULTIPLY', M_(n, l, 'SUBTRACT', fine.outputs[0], .40), 1.3))
    if blade: r = n.new('ShaderNodeAttribute'); r.attribute_name = 'tip'; c = mix_rgb(n, l, (.012, .030, .006), c, r.outputs['Fac']); v = n.new('ShaderNodeAttribute'); v.attribute_name = 'tone'; h = node(n, 'HueSaturation'); l.new(c, h.inputs['Color']); l.new(v.outputs['Fac'], h.inputs['Value']); c = h.outputs[0]
    t = n.new('ShaderNodeTexImage'); t.image, t.extension = lines, 'EXTEND'; u = n.new('ShaderNodeCombineXYZ'); l.new(M_(n, l, 'DIVIDE', M_(n, l, 'ADD', x, 56), 112), u.inputs[0]); l.new(M_(n, l, 'DIVIDE', M_(n, l, 'ADD', y, 38), 76), u.inputs[1]); l.new(u.outputs[0], t.inputs[0])
    if not blade: h = node(n, 'HueSaturation', Value=.40, Saturation=1.06); l.new(c, h.inputs['Color']); c = h.outputs[0]          # blades shade each other, flat ground does not
    paint = M_(n, l, 'MULTIPLY', t.outputs[0], M_(n, l, 'ADD', M_(n, l, 'MULTIPLY', fine.outputs[0], .5), .55)); c = mix_rgb(n, l, c, (.72, .74, .70), paint)
    lp = n.new('ShaderNodeLightPath'); h = node(n, 'HueSaturation', Saturation=.42, Value=.9); l.new(c, h.inputs['Color']); return mix_rgb(n, l, h.outputs[0], c, lp.outputs['Is Camera Ray'])          # light thrown back by the grass is less green, or faces look ill


def haze(m, far=420, col=(.030, .040, .064)):
    """Night air: things far away get paler and bluer."""
    n, l = m.node_tree.nodes, m.node_tree.links; out = next(x for x in n if x.type == 'OUTPUT_MATERIAL'); s = out.inputs[0].links[0].from_socket; c = n.new('ShaderNodeCameraData'); e = n.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1)
    f = M_(n, l, 'SUBTRACT', 1.0, M_(n, l, 'EXPONENT', M_(n, l, 'DIVIDE', c.outputs['View Distance'], -far))); x = n.new('ShaderNodeMixShader'); l.new(f, x.inputs[0]); l.new(s, x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], out.inputs[0]); m.cycles.emission_sampling = 'NONE'; return m


def far_light(name, colour_, dim=1.0):
    """For everything beyond the pitch: its light is worked out in the shader, so it costs one ray and never flickers."""
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); out = n.new('ShaderNodeOutputMaterial'); e = n.new('ShaderNodeEmission'); g = n.new('ShaderNodeNewGeometry'); s = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'], s.inputs[0]); c = n.new('ShaderNodeCombineXYZ'); l.new(M_(n, l, 'MULTIPLY', s.outputs['X'], -1.0), c.inputs[0]); l.new(M_(n, l, 'MULTIPLY', s.outputs['Y'], -1.0), c.inputs[1])
    v = node(n, 'VectorMath', operation='NORMALIZE'); l.new(c.outputs[0], v.inputs[0]); d = node(n, 'VectorMath', operation='DOT_PRODUCT'); l.new(v.outputs[0], d.inputs[0]); l.new(g.outputs['Normal'], d.inputs[1]); u = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Normal'], u.inputs[0])
    k = M_(n, l, 'ADD', M_(n, l, 'MULTIPLY', M_(n, l, 'MAXIMUM', M_(n, l, 'ADD', M_(n, l, 'MULTIPLY', d.outputs['Value'], .62), M_(n, l, 'MULTIPLY', u.outputs['Z'], .60)), 0.0), .46 * dim), .045 * dim)
    big = node(n, 'TexNoise', Scale=.05, Detail=2); l.new(g.outputs['Position'], big.inputs['Vector']); k = M_(n, l, 'MULTIPLY', k, M_(n, l, 'ADD', .45, big.outputs[0])); col = colour_(n, l) if callable(colour_) else (*colour_, 1)
    l.new(col, e.inputs[0]) if callable(colour_) else setattr(e.inputs[0], 'default_value', col); l.new(k, e.inputs[1]); l.new(e.outputs[0], out.inputs[0]); m.cycles.emission_sampling = 'NONE'; return haze(m)


def plain(name, V, F, mat, uv=None, smooth_=False):
    o = mesh(name, np.asarray(V, float), F, mat, None, 0)
    if not smooth_: o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons))
    if uv is not None: ix = np.zeros(len(o.data.loops), 'i'); o.data.loops.foreach_get('vertex_index', ix); o.data.uv_layers.new(name='UV').data.foreach_set('uv', np.asarray(uv, 'f')[ix].ravel())
    return o


def instances(name, spots, ways, child):
    """child once at every spot, turned to face its way (radians). Costs almost no memory."""
    n = len(spots); c, s = np.cos(ways), np.sin(ways); e = .01; fw, rt = np.stack([s, 0 * s, c], 1), np.stack([c, 0 * c, -s], 1); V = np.concatenate([spots + rt * e * a + fw * e * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); F = np.stack([np.arange(n) + n * k for k in (3, 2, 1, 0)], 1)
    o = mesh(name, V, F.tolist(), child.data.materials[0], None, 0); o.instance_type = 'FACES'; o.show_instancer_for_render = False; child.parent = o; return o


class Ground:
    def __init__(self, boards=('TACTICAL BREAKDOWN', 'MATCH ANALYSIS', 'WHO WOULD YOU BLAME?', 'SUBSCRIBE'), home=('#eceaf0', '#e4e2ea', '#d9d7e2'), others=('#23263a', '#3c3560', '#2d2f36', '#54506a', '#7a7480', '#8c3a3a', '#33465c', '#6b5a48'), seat='#26355f', people=1.0):
        rng = self.rng = np.random.default_rng(5); self.lines = picture('lines', Image.merge('RGB', [lines_picture()] * 3), True)
        flat = material('turf', None, Roughness=.95, Specular_IOR_Level=.1); n, l = flat.node_tree.nodes, flat.node_tree.links; b = n['Principled BSDF']; l.new(grass_colour(n, l, self.lines, False), b.inputs['Base Color']); P, *_ = world_pos(n, l); q = node(n, 'TexNoise', Scale=75, Detail=4); l.new(P, q.inputs['Vector']); u = node(n, 'Bump', Strength=.75, Distance=.03); l.new(q.outputs[0], u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal'])
        plain('pitch', [(-62, 0, -44), (62, 0, -44), (62, 0, 44), (-62, 0, 44)], [(0, 1, 2, 3)], flat)
        self._blades(); self._bowl(boards, seat); self._crowd(home, others, people); self._goals(); self._ball(); self._light()

    # ---------------------------------------------------- grass
    def _blades(self, n=5200):
        rng = self.rng; m = material('blade', None, Roughness=.55, Specular_IOR_Level=.25); N, l = m.node_tree.nodes, m.node_tree.links; l.new(grass_colour(N, l, self.lines, True), N['Principled BSDF'].inputs['Base Color'])
        p = rng.random((n, 2)) - .5; h = rng.uniform(.020, .036, n); a = rng.uniform(0, 6.283, n); lean = rng.normal(size=(n, 2)) * .010; w = rng.uniform(.0014, .0024, n); dx, dz = np.cos(a) * w, np.sin(a) * w; z = np.zeros(n)
        V = np.concatenate([np.stack([p[:, 0] - dx, z, p[:, 1] - dz], 1), np.stack([p[:, 0] + dx, z, p[:, 1] + dz], 1), np.stack([p[:, 0] + lean[:, 0] * .4 + dx * .7, h * .6, p[:, 1] + lean[:, 1] * .4 + dz * .7], 1), np.stack([p[:, 0] + lean[:, 0] * .4 - dx * .7, h * .6, p[:, 1] + lean[:, 1] * .4 - dz * .7], 1), np.stack([p[:, 0] + lean[:, 0], h, p[:, 1] + lean[:, 1]], 1)]); i = np.arange(n)
        F = np.stack([i, i + n, i + 2 * n, i + 3 * n], 1).tolist() + np.stack([i + 3 * n, i + 2 * n, i + 4 * n], 1).tolist(); o = mesh('blades', V, F, m, None, 0); t = rng.uniform(.75, 1.3, n)
        for k, v in (('tip', np.repeat([.25, .25, .8, .8, 1.0], n)), ('tone', np.tile(t, 5))): o.data.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', v.astype('f'))
        self.patch, self.patches = o, None

    def grass_at(self, x, z, r=9):
        """Real blades in a circle round this place, the flat ground beyond."""
        if self.patches and np.hypot(self.at[0] - x, self.at[1] - z) < .5 and self.r == r: return
        if self.patches: self.patch.parent = None; bpy.data.objects.remove(self.patches)
        self.at, self.r = (x, z), r; X, Z = np.meshgrid(np.arange(math.floor(x - r), x + r + 1), np.arange(math.floor(z - r), z + r + 1)); q = np.stack([X.ravel(), 0 * X.ravel(), Z.ravel()], 1).astype(float); d = np.hypot(q[:, 0] - x, q[:, 2] - z); q = q[d < r]; self.patches = instances('lawn', q, np.random.default_rng(1).integers(0, 4, len(q)) * math.pi / 2, self.patch)

    # ---------------------------------------------------- stands
    def _ringpts(self, o, n=12):
        P = []
        for cx, cz, a0 in ((HX - 2, HZ - 2, 0), (-HX + 2, HZ - 2, 90), (-HX + 2, -HZ + 2, 180), (HX - 2, -HZ + 2, 270)):
            for i in range(n + 1): a = math.radians(a0 + 90 * i / n); P.append((cx + math.cos(a) * (o + 2), cz + math.sin(a) * (o + 2), math.cos(a), math.sin(a)))
        return np.array(P + P[:1])

    def _sweep(self, name, prof, mat, scale=(1, 1)):
        V, F, U = [], [], []; k = len(prof)
        for j in range(k):
            R = self._ringpts(prof[j][0]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(R[:, :2], axis=0).T))]
            for r, q in zip(R, s): V.append((r[0], prof[j][1], r[1])); U.append((q * scale[0], (j / max(1, k - 1)) * scale[1]))
        n = len(V) // k
        for j in range(k - 1):
            for i in range(n - 1): F.append((j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i))
        return plain(name, V, F, mat, U)

    def _bowl(self, boards, seat):
        grey = far_light('concrete', (.13, .14, .17)); dark = far_light('dark', (.03, .035, .05)); seats = far_light('seats', rgb(seat)); glow = haze(material('strip', Emission_Color=(.9, .95, 1, 1), Emission_Strength=.8)); lamp = material('lamps', Emission_Color=(.95, .98, 1, 1), Emission_Strength=26)
        F = ImageFont.truetype(os.path.join(kits.FONTS, 'Anton-Regular.ttf'), 88); cols = [('#0f1d4d', '#ffffff'), ('#f2b800', '#10132a'), ('#0c1430', '#e8ecf6'), ('#e9ebf2', '#16275c')]; ws = [int(F.getlength(b)) + 170 for b in boards]; im = Image.new('RGB', (sum(ws), 128)); d = ImageDraw.Draw(im); x = 0
        for i, (b, w) in enumerate(zip(boards, ws)): d.rectangle([x, 0, x + w, 128], fill=cols[i % 4][0]); d.text((x + w / 2, 64), b, font=F, fill=cols[i % 4][1], anchor='mm'); x += w
        pic = picture('boards', im)
        def led(n, l, b): t = n.new('ShaderNodeTexImage'); t.image = pic; l.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .85; b.inputs['Base Color'].default_value = (.01, .01, .01, 1)
        L = haze(material('led', led, Roughness=.3)); per = im.width / 128 * .95; self._boards(L, per)
        self._sweep('back', [(4.45, 0), (4.45, .95)], dark); self._sweep('front', [(8.2, 0), (8.2, 1.9)], grey); self.rows = []; tiers = [((8.2, 1.9), (24, 12.6)), ((20.6, 16.1), (33, 26.6)), ((29.4, 29.8), (40, 40.4)), ((36.6, 43.2), (46, 53.6))]
        for i, ((a, y0), (b, y1)) in enumerate(tiers):
            m = int(round((b - a) / .82)); st = []
            for j in range(m): o, y = a + (b - a) * j / m, y0 + (y1 - y0) * j / m; o2, y2 = a + (b - a) * (j + 1) / m, y0 + (y1 - y0) * (j + 1) / m; st += [(o, y), (o2, y), (o2, y2)]; self.rows.append((o + .42, y, i))
            self._sweep(f'steps{i}', st, seats)
            if i < 3: a2, y2 = tiers[i + 1][0]; self._sweep(f'lip{i}', [(b, y1), (b, y2 - 2.0), (a2, y2 - 2.2), (a2, y2)], grey); self._sweep(f'glow{i}', [(a2 - .03, y2 - 1.15), (a2 - .03, y2 - .9)], glow)
        self._sweep('roof', [(46, 53.6), (46, 60), (17, 63.5), (17, 64.6), (46, 62)], dark); R = self._ringpts(16.8, 10); V, Fs = [], []
        seg = np.hypot(*np.diff(R[:, :2], axis=0).T); L_ = np.r_[0, np.cumsum(seg)]
        for q in np.arange(0, L_[-1], 2.6):
            x, z = np.interp(q, L_, R[:, 0]), np.interp(q, L_, R[:, 1]); dx, dz = np.interp(q, L_, R[:, 2]), np.interp(q, L_, R[:, 3]); t = np.array([-dz, 0, dx]); dn = np.array([-dx * .45, -.9, -dz * .45]); u = np.cross(t, dn); k = len(V); c = np.array([x, 63.0, z])
            V += [c + t * a * .62 + u * b * .42 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; Fs.append((k, k + 1, k + 2, k + 3))
        q = self.rng.choice(len(self.rows), 260); g = []          # phones and cameras here and there
        for i in q: o, y, _ = self.rows[i]; P_ = self._ringpts(o, 14); a = self.rng.random() * (len(P_) - 1); j = int(a); x, z = P_[j, :2] * (1 - a + j) + P_[j + 1, :2] * (a - j); g.append((x, y + self.rng.uniform(.9, 1.5), z))
        g = np.array(g); e = .035; Vp = np.concatenate([g + [a, b, c] for a, b, c in ((-e, -e, 0), (e, -e, 0), (e, e, 0), (-e, e, 0), (0, -e, -e), (0, -e, e), (0, e, e), (0, e, -e))]); n_ = len(g); plain('phones', Vp, [[i + n_ * (k + 4 * h) for k in range(4)] for i in range(n_) for h in (0, 1)], material('phones', Emission_Color=(.85, .92, 1, 1), Emission_Strength=7)); bpy.data.materials['phones'].cycles.emission_sampling = 'NONE'
        plain('lampheads', V, Fs, lamp); lamp.cycles.emission_sampling = 'NONE'

    def _boards(self, mat, per):
        """Boards along the four sides, readable from the pitch."""
        V, F, U = [], [], []
        for (x0, z0), (x1, z1) in (((-HX - 1, -HZ - 4.4), (HX + 1, -HZ - 4.4)), ((HX + 4.4, -HZ - 1), (HX + 4.4, HZ + 1)), ((HX + 1, HZ + 4.4), (-HX - 1, HZ + 4.4)), ((-HX - 4.4, HZ + 1), (-HX - 4.4, -HZ - 1))):
            k = len(V); q = math.hypot(x1 - x0, z1 - z0) / per; V += [(x0, .03, z0), (x1, .03, z1), (x1, .98, z1), (x0, .98, z0)]; U += [(0, 0), (q, 0), (q, 1), (0, 1)]; F.append((k, k + 1, k + 2, k + 3))
        plain('boards', V, F, mat, U)

    def _crowd(self, home, others, people):
        rng = self.rng; base = Human({'macrodetails/caucasian-male-young': 1.0, 'macrodetails/universal-male-young-averagemuscle-averageweight': 1.0}, 1.74); V = base.V; y = V[:, 1]; leg = base.is_('upperleg', 'lowerleg', 'foot') | (y < 1.0) & base.is_('root'); hand = base.is_('wrist') | np.array([m.startswith('finger') for m in base.main]); head = base.is_('head', 'neck01'); hair = head & ((y > base.eyes['l'][0][1] + .045) | (V[:, 2] < base.head['head'][2] - .02) & (y > base.head['head'][1] - .02))
        kind = np.where(hair, 3, np.where(head | hand, 2, np.where(leg, 1, 0))); ids = np.arange(13380); F = [[q[0] for q in f] for f in base.F['body']]; rx, rz = (lambda a: turn((1, 0, 0), a)), (lambda a: turn((0, 0, 1), a))
        cols = [rgb(c) for c in home] * 4 + [rgb(c) for c in others]
        def cloth_(n, l):
            k = n.new('ShaderNodeAttribute'); k.attribute_name = 'kind'; r = n.new('ShaderNodeObjectInfo'); q = n.new('ShaderNodeValToRGB'); q.color_ramp.interpolation = 'CONSTANT'; e = q.color_ramp.elements
            while len(e) < len(cols): e.new(.5)
            for i, (x, c) in enumerate(zip(e, cols)): x.position, x.color = i / len(cols), (*c, 1)
            l.new(r.outputs['Random'], q.inputs[0]); w = node(n, 'TexWhiteNoise', noise_dimensions='1D'); l.new(r.outputs['Random'], w.inputs['W']); sk = mix_rgb(n, l, (.50, .29, .19), (.20, .10, .06), M_(n, l, 'POWER', w.outputs[0], 3.0)); tr = mix_rgb(n, l, (.025, .03, .05), (.10, .11, .15), w.outputs[0]); hr = mix_rgb(n, l, (.015, .010, .008), (.16, .09, .05), M_(n, l, 'POWER', w.outputs[0], 4.0))
            c = q.outputs[0]
            for i, v in ((.5, tr), (1.5, sk), (2.5, hr)): c = mix_rgb(n, l, c, v, M_(n, l, 'GREATER_THAN', k.outputs['Fac'], i))
            return c
        m = far_light('people', cloth_); S = []
        for o, y0, tier in self.rows:
            R = self._ringpts(o, 14); s = np.r_[0, np.cumsum(np.hypot(*np.diff(R[:, :2], axis=0).T))]; q = np.arange(.3, s[-1], .54); q = q[(q % 15.0) > 1.1]; q = q[rng.random(len(q)) < .97 * people] + rng.normal(0, .04, 1); x, z = np.interp(q, s, R[:, 0]), np.interp(q, s, R[:, 1]); w = np.arctan2(-np.interp(q, s, R[:, 2]), -np.interp(q, s, R[:, 3])); S.append(np.stack([x, np.full(len(q), y0), z, w + rng.normal(0, .18, len(q))], 1))
        S = np.concatenate(S); self.fans = len(S); which = rng.choice(9, len(S), p=[.17, .15, .15, .12, .11, .10, .08, .07, .05]); base.pieces = []
        for v in range(9):
            sit = v < 5; a = {}; g = np.random.default_rng(v); L = {b: np.eye(3) for b in base.names}; L['spine04'] = rx(g.uniform(.05, .3) if sit else g.uniform(-.05, .15)); L['head'] = turn((0, 1, 0), g.uniform(-.5, .5)) @ rx(g.uniform(-.1, .2))
            for sd, q in (('L', 1), ('R', -1)):
                if sit: L['upperleg.' + sd] = rx(-1.45) @ rz(-q * .05); L['lowerleg.' + sd] = rx(1.45)
                up = {5: .0, 6: 2.4, 7: 2.0 if sd == 'L' else .1, 8: 1.7}.get(v, .0); L['upperarm.' + sd] = rz(-q * (.62 - up)) @ rx(-(.5 if sit else .15) - g.uniform(0, .3)); L['lowerarm.' + sd] = rx(-(1.3 if sit or v == 8 else .3))
            M = {}
            for b in base.names: up = M[base.parent[b]] if base.parent[b] else np.eye(4); M[b] = up @ about(L[b], base.head[b], base.head[b])
            st = np.stack([M[b] for b in base.names]); T = np.einsum('vb,bij->vij', base.W[ids], st); P = np.einsum('nij,nj->ni', T[:, :3, :3], V[ids] + base.N[ids] * np.where(kind[ids] < 2, .022, np.where(kind[ids] == 3, .02, 0))[:, None]) + T[:, :3, 3]; P[:, 1] -= .42 if sit else 0; P[:, 2] += .12 if sit else 0
            o = mesh(f'fan{v}', P, F, m, None, 0); at_ = o.data.attributes.new('kind', 'FLOAT', 'POINT'); at_.data.foreach_set('value', kind[ids].astype('f')); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .07; q = S[which == v]; instances(f'fans{v}', q[:, :3], q[:, 3], o)

    # ---------------------------------------------------- goals, ball, light
    def _goals(self):
        white = material('post', Base_Color=(.85, .86, .88, 1), Roughness=.28, Coat_Weight=.4); cord = material('cord', Base_Color=(.8, .82, .85, 1), Roughness=.7); self.nets = {}
        def bar(a, b, r):
            c = bpy.data.curves.new('bar', 'CURVE'); c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = '3D', r, 5, True; s = c.splines.new('POLY'); s.points.add(1)
            for p, q in zip(s.points, (a, b)): p.co = (*B_(*q), 1)
            o = bpy.data.objects.new('bar', c); bpy.context.collection.objects.link(o); c.materials.append(white)
        for s in (1, -1):
            X, g = HX * s, 3.72; bar((X, 0, -g), (X, 2.5, -g), .06); bar((X, 0, g), (X, 2.5, g), .06); bar((X, 2.5, -g), (X, 2.5, g), .06); bar((X + 2.3 * s, 0, -g), (X + 2.0 * s, 2.35, -g), .025); bar((X + 2.3 * s, 0, g), (X + 2.0 * s, 2.35, g), .025)
            c = bpy.data.curves.new('net', 'CURVE'); c.dimensions, c.bevel_depth, c.bevel_resolution = '3D', .0032, 0; Q = []
            def sheet(o, u, v, nu, nv, sag):
                o, u, v = (np.array(q, float) for q in (o, u, v)); f = lambda i, j: o + u * i + v * j + np.array([0, -sag * math.sin(math.pi * i) * math.sin(math.pi * min(1, j)), 0])
                for a in np.linspace(0, 1, nu + 1): Q.append([f(a, j) for j in np.linspace(0, 1, nv + 1)])
                for b in np.linspace(0, 1, nv + 1): Q.append([f(i, b) for i in np.linspace(0, 1, nu + 1)])
            sheet((X + 2.3 * s, 0, -g), (0, 0, 2 * g), (-.3 * s, 2.35, 0), 62, 20, .0); sheet((X, 2.46, -g), (0, 0, 2 * g), (2.0 * s, -.11, 0), 62, 17, .10)
            for z in (-g, g): sheet((X, 0, z), (2.3 * s, 0, 0), (-.0 * s, 2.44, 0), 19, 20, 0)
            for q in Q:
                p = c.splines.new('POLY'); p.points.add(len(q) - 1); p.points.foreach_set('co', np.array([(*B_(*w), 1) for w in q], 'f').ravel())
            o = bpy.data.objects.new('net', c); bpy.context.collection.objects.link(o); c.materials.append(cord); self.nets[s] = (c, [np.array(q) for q in Q])

    def push_net(self, s, at, much):
        """The ball in the net: it bulges round this place."""
        c, Q = self.nets[s]
        for p, q in zip(c.splines, Q): w = np.exp(-((q - at) ** 2).sum(1) / .42) * much; r = q + np.array([s * 1.0, .06, 0]) * w[:, None]; p.points.foreach_set('co', np.concatenate([r @ TURN.T, np.ones((len(q), 1))], 1).astype('f').ravel())

    def _ball(self):
        w, h = 1024, 512; y, x = np.mgrid[0:h, 0:w]; th, ph = (y + .5) / h * math.pi, (x + .5) / w * 2 * math.pi; d = np.stack([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)], -1); g = (1 + 5 ** .5) / 2; I = np.array([v for a in (-1, 1) for b in (-g, g) for v in ((0, a, b), (a, b, 0), (b, 0, a))], float); I /= np.linalg.norm(I[0])
        q = d @ I.T; o = np.sort(q, -1); near = I[q.argmax(-1)]; an = np.arccos(np.clip(o[..., -1], -1, 1)); e = np.cross(near, [.3, .9, .2]); e /= np.linalg.norm(e, axis=-1, keepdims=True); f = np.cross(near, e); az = np.arctan2((d * e).sum(-1), (d * f).sum(-1)); sw = .20 + .10 * np.abs(((az / (2 * math.pi) * 5) % 1) - .5) * 2
        im = np.full((h, w, 3), 236, 'u1'); im[(an < sw + .028)] = (228, 92, 30); im[an < sw + .006] = (46, 34, 92); im[an < sw - .035] = (38, 44, 104); seam = (o[..., -1] - o[..., -2]) < .012; pic = picture('ballpic', Image.fromarray(im)); hp = picture('seams', Image.fromarray(np.where(seam, 0, 255).astype('u1')).convert('RGB'), True)
        def build(n, l, b): t = n.new('ShaderNodeTexImage'); t.image = pic; l.new(t.outputs[0], b.inputs['Base Color']); s = n.new('ShaderNodeTexImage'); s.image = hp; u = node(n, 'Bump', Strength=.8, Distance=.002); l.new(s.outputs[0], u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal'])
        me = bpy.data.meshes.new('ball'); b = bmesh.new(); b.loops.layers.uv.new('UV'); bmesh.ops.create_uvsphere(b, u_segments=48, v_segments=32, radius=.11, calc_uvs=True); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(material('ball', build, Roughness=.32, Coat_Weight=.15)); self.ball = bpy.data.objects.new('ball', me); bpy.context.collection.objects.link(self.ball)

    def ball_at(self, p, R=None):
        M = np.eye(4); M[:3, 3] = p; M[:3, :3] = np.eye(3) if R is None else R; self.ball.matrix_world = to_blender(M)

    def _light(self):
        sc = bpy.context.scene; w = bpy.data.worlds.new('night'); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (.050, .062, .095, 1); b.inputs[1].default_value = 1.0; self.lamps = []
        for x, z, e in ((-34, 50, 1.35), (34, 50, 1.15), (-34, -50, .85), (34, -50, .85), (68, 0, .45), (-68, 0, .45)):
            d = bpy.data.lights.new('flood', 'AREA'); d.shape, d.size, d.size_y, d.energy, d.color = 'RECTANGLE', 26 if z else 5, 3.5 if z else 26, 43000 * e, (.96, .98, 1.0); d.spread = math.radians(120); o = bpy.data.objects.new('flood', d); bpy.context.collection.objects.link(o); o.location = B_(x, 60, z); o.rotation_euler = (B_(x * .3, 0, z * .12) - o.location).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; self.lamps.append(o)


    def fill_light(self):
        """A soft lamp beside the camera for close pictures, off at first."""
        d = bpy.data.lights.new('fill', 'AREA'); d.shape, d.size, d.energy, d.color = 'DISK', 2.2, 0, (1.0, .97, .93); self.fill = bpy.data.objects.new('fill', d); bpy.context.collection.objects.link(self.fill); self.fill.visible_camera = False

    def fill_at(self, eye, at, power):
        eye, at = np.asarray(eye, float), np.asarray(at, float); d = at - eye; d /= np.linalg.norm(d); p = eye + np.array([-d[2], 0, d[0]]) * 1.3 + [0, 1.5, 0]; o = self.fill; o.data.energy = power; o.hide_render = power <= 0; o.location = B_(*p); o.rotation_euler = (B_(*at) - o.location).to_track_quat('-Z', 'Y').to_euler()


def camera(eye, at, fov, focus=None, stop=2.0, roll=0.0, keep=[None]):
    sc = bpy.context.scene
    if keep[0] is None or keep[0].name not in bpy.data.objects: keep[0] = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(keep[0]); sc.camera = keep[0]
    c = keep[0]; e, a = B_(*eye), B_(*at); c.location = e; q = (a - e).to_track_quat('-Z', 'Y'); c.rotation_euler = (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, 'Z')).to_euler(); d = c.data; d.sensor_fit, d.angle, d.clip_start, d.clip_end = 'VERTICAL', math.radians(fov), .05, 600
    if focus is not None: d.dof.use_dof, d.dof.focus_distance, d.dof.aperture_fstop = True, float(np.linalg.norm(np.asarray(focus, float) - np.asarray(eye, float))), stop
    return c


def quality(W=720, H=1280, spp=12):
    sc = bpy.context.scene; r, c = sc.render, sc.cycles; r.engine = 'CYCLES'; c.device = 'CPU'; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100; c.samples, c.use_denoising, c.denoising_quality, c.denoising_prefilter = spp, True, 'BALANCED', 'FAST'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 2, 1, 1, 0, 2; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.use_auto_tile = False; r.use_persistent_data = True; c.adaptive_threshold = .03; sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.look = 'None'; sc.view_settings.exposure = .18; r.image_settings.file_format = 'PNG'
