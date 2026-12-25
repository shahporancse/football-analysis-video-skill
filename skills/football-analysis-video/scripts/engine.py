"""Tactical analysis animation engine: perspective pitch, stadium, cartoon players, ball, overlays."""
import math, random, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

import figure
from config import CFG, FEED, FONT, FONT_DIR, HOME, AWAY, VERT
W, H = (1080, 1350 if FEED else 1920) if VERT else (1920, 1080)
FPS = 30

@functools.lru_cache(maxsize=None)
def font(name, size):
    if FONT:  # wider than Anton, so set a little smaller
        return ImageFont.truetype(FONT, max(1, int(size * (0.8 if name == ANTON else 0.9))))
    return ImageFont.truetype(FONT_DIR + name, max(1, int(size)))

ANTON = 'Anton-Regular.ttf'
BCB = 'BarlowCondensed-Bold.ttf'
BCS = 'BarlowCondensed-SemiBold.ttf'
BB = 'Barlow-Bold.ttf'
BM = 'Barlow-Medium.ttf'

# ---------------------------------------------------------------- teams / players
def _rgb(v):
    if isinstance(v, str):
        v = v.lstrip('#')
        return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(v)

def _kit(team, kit, keeper=False):
    k = team[kit]
    shirt = _rgb(k['shirt'])
    return dict(shirt=shirt, sleeve=_rgb(k.get('sleeve', shirt)), shorts=_rgb(k.get('shorts', shirt)), socks=_rgb(k.get('socks', shirt)),
                num=_rgb(k.get('number', '#ffffff')), tag=_backing(team['kit']), trim=_rgb(k['trim']) if 'trim' in k else None, name=team['name'])

def _lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

def _towards(c, target, k):
    return tuple(int(a + (b - a) * k) for a, b in zip(c, target))

def _backing(kit):
    """The team's colour behind white text: the shirt, or for a light shirt its accent, darkened until white reads on it."""
    c = _rgb(kit['shirt'])
    if _lum(c) > 150:
        c = _rgb(kit.get('accent', kit['shirt']))
    while _lum(c) > 150:
        c = _towards(c, (20, 24, 40), 0.2)
    return c

def _on_dark(kit):
    """The team's colour for bars and dots on dark cards, lightened until it stands out."""
    c = _rgb(kit.get('ui', kit['shirt']))
    while _lum(c) < 60:
        c = _towards(c, (255, 255, 255), 0.15)
    return c

HOME_COL, AWAY_COL = _backing(HOME['kit']), _backing(AWAY['kit'])
HOME_UI, AWAY_UI = _on_dark(HOME['kit']), _on_dark(AWAY['kit'])
AWAY_TRIM = _rgb(AWAY['kit'].get('trim', AWAY['kit'].get('accent', AWAY['kit']['shirt'])))
TEAM = {'home': _kit(HOME, 'kit'), 'away': _kit(AWAY, 'kit'), 'home_gk': _kit(HOME, 'gk'), 'away_gk': _kit(AWAY, 'gk')}
SKINS = [(241, 200, 170), (224, 172, 130), (198, 140, 100), (150, 98, 64), (110, 70, 45), (236, 188, 150)]
HAIRS = [(40, 28, 20), (20, 16, 14), (90, 60, 30), (160, 120, 70), (30, 22, 18), (200, 170, 110)]

# id: (team, number, display surname, skin idx, hair idx, hair style), read from match.json
PLAYERS = {pid: (p['team'] + ('_gk' if p.get('gk') else ''), p['number'], p['name'], *p.get('look', (0, 0, 0)))
           for pid, p in CFG['players'].items()}

def team_of(pid):
    """'home' or 'away'"""
    return PLAYERS[pid][0].split('_')[0]

def team_col(side):
    return HOME_COL if side.startswith('home') else AWAY_COL

# ---------------------------------------------------------------- cartoon sprite
NAMES = CFG.get('names', 'shirt')   # 'shirt': printed above the number; 'above': on a small label over the head

def figure_of(pid, v, height, shift=(0.0, 0.0), night=0.0, fine=3):
    tkey, num, name, sk, hr, style = PLAYERS[pid]
    return figure.draw(num, TEAM[tkey], SKINS[sk], HAIRS[hr], style, v, height, shift, night, fine, name if NAMES == 'shirt' else None)

@functools.lru_cache(maxsize=4096)
def sprite_hi(pid, pose, frame, flip=False):
    """A still picture of a player, 300x480, for cards and lists. `frame`: 0 to 7, the stride of a run."""
    v = figure.posture(pose, 0.8 if pose == 'kick' else 0.5, 6.0, frame / 8 * 2 * math.pi + 0.7, 0.2, 0, turn=-1 if flip else 1)
    return figure_of(pid, v, figure.TALL, fine=2)[0].crop((30, 0, 330, 480))

@functools.lru_cache(maxsize=20000)
def sprite(pid, pose, frame, flip, hpx, rot=0):
    im = sprite_hi(pid, pose, frame, flip)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    scale = hpx / 440.0
    w2, h2 = max(2, int(im.width * scale)), max(2, int(im.height * scale))
    return im.resize((w2, h2), Image.LANCZOS)

@functools.lru_cache(maxsize=4096)
def label_img(pid, size, hl, alpha=16):
    """The surname on a pill in the team's colour, yellow for the player who is being talked about. The number is on the shirt. `alpha`: 0 to 16."""
    tkey, num, name, *_ = PLAYERS[pid]
    f = font(BCB, size)
    pad = size * 0.36
    most = size * 5.4
    if f.getlength(name) > most:     # a long surname is set a little smaller instead of reaching over the next player
        f = font(BCB, max(size * 0.78, size * most / f.getlength(name)))
    w, h, sc = int(f.getlength(name) + 2 * pad), int(size * 1.22), 3
    im = Image.new('RGBA', (w * sc, h * sc), (0, 0, 0, 0))
    col = (255, 214, 0) if hl else TEAM[tkey]['tag']
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * sc - 1, h * sc - 1], radius=h * sc * 0.32, fill=col + (250 if hl else 225,))
    im = im.resize((w, h), Image.LANCZOS)
    ImageDraw.Draw(im).text((w / 2, h / 2 + size * 0.03), name, font=f, fill=(10, 10, 10) if hl else (255, 255, 255), anchor='mm')
    if alpha < 16:
        im.putalpha(im.getchannel('A').point(lambda v: v * alpha // 16))
    return im

# ---------------------------------------------------------------- camera
class Camera:
    def __init__(self, tx, ty, dist, height, fov, yaw=0.0):
        # tx, ty in choreography coords (y: 0 far touchline, 68 near touchline)
        wy = 68 - ty
        self.target = np.array([tx, wy, 0.0])
        self.pos = np.array([tx + yaw, wy - dist, height])
        f = self.target - self.pos
        f /= np.linalg.norm(f)
        up = np.array([0, 0, 1.0])
        r = np.cross(f, up); r /= np.linalg.norm(r)
        u = np.cross(r, f)
        self.f, self.r, self.u = f, r, u
        self.F = ((1920 * 0.62 if VERT else W) / 2) / math.tan(math.radians(fov) / 2)

    @classmethod
    def eyes(cls, x, y, z, tx, ty, tz, fov):
        """A camera standing on the pitch at (x, y), z metres up, that looks at (tx, ty, tz) in any direction."""
        c = cls(tx, ty, y - ty, 1, fov, x - tx if abs(x - tx) > 0.01 else 0.01)
        c.pos, c.target = np.array([x, 68 - y, z]), np.array([tx, 68 - ty, tz])
        c.f = (c.target - c.pos) / np.linalg.norm(c.target - c.pos)
        c.r = np.cross(c.f, [0, 0, 1.0]); c.r /= np.linalg.norm(c.r)
        c.u = np.cross(c.r, c.f)
        c.low, c._ty, c._d = True, 76.0, 100.0
        return c

    low = False

    def project(self, x, y, z=0.0):
        p = np.array([x, 68 - y, z]) - self.pos
        zc = p @ self.f
        xc, yc = p @ self.r, p @ self.u
        if zc < 0.1:
            zc = 0.1
        return W / 2 + self.F * xc / zc, H / 2 - self.F * yc / zc, zc

    def project_many(self, pts):
        pts = np.asarray(pts, float)
        p = np.stack([pts[:, 0], 68 - pts[:, 1], pts[:, 2]], 1) - self.pos
        zc = p @ self.f
        zc = np.maximum(zc, 0.1)
        return np.stack([W / 2 + self.F * (p @ self.r) / zc, H / 2 - self.F * (p @ self.u) / zc], 1), zc

    def scale_at(self, x, y):
        return self.F / self.project(x, y)[2]

def homography(src, dst):
    """coeffs mapping dst(screen) -> src(texture) for PIL PERSPECTIVE."""
    A, b = [], []
    for (sx, sy), (dx, dy) in zip(src, dst):
        A.append([dx, dy, 1, 0, 0, 0, -sx * dx, -sx * dy]); b.append(sx)
        A.append([0, 0, 0, dx, dy, 1, -sy * dx, -sy * dy]); b.append(sy)
    return np.linalg.solve(np.array(A, float), np.array(b, float))

def warp_plane(canvas, tex, tex_pts, world_pts, cam, clip=None):
    """Draw RGBA texture lying on a plane into canvas. tex_pts: 4 texture px; world_pts: 4 (x,y,z)."""
    scr, zc = cam.project_many(world_pts)
    if (zc <= 0.2).any():
        if cam.low:
            warp_near(canvas, tex, tex_pts, world_pts, cam)
        return
    x0, y0 = np.floor(scr.min(0)).astype(int)
    x1, y1 = np.ceil(scr.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, W), min(y1, H)
    if clip is not None:
        y0 = max(y0, clip[0]); y1 = min(y1, clip[1])
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    dst = [(sx - x0, sy - y0) for sx, sy in scr]
    co = homography(tex_pts, dst)
    out = tex.transform((x1 - x0, y1 - y0), Image.PERSPECTIVE, tuple(co), resample=Image.BILINEAR)
    if tex.mode == 'RGB':       # nothing to see through: only the shape of the plane counts
        mask = Image.new('L', out.size, 0)
        ImageDraw.Draw(mask).polygon(dst, fill=255)
        canvas.paste(out, (int(x0), int(y0)), None if mask.getextrema()[0] else mask)
        return
    canvas.alpha_composite(out.convert('RGBA'), (int(x0), int(y0)))

def warp_near(canvas, tex, tex_pts, world_pts, cam):
    """The same for a camera on the pitch: the plane goes on behind it, so only the part in front is drawn. The plane is taken from three of its corners."""
    see = lambda p: np.array([W / 2 * (p @ cam.f) + cam.F * (p @ cam.r), H / 2 * (p @ cam.f) - cam.F * (p @ cam.u), p @ cam.f])
    w = [np.array([x, 68 - y, z], float) - cam.pos for x, y, z in world_pts]
    q = [w[0], w[1], w[1] + w[3] - w[0], w[3]]      # flat and with straight sides
    cut = []
    for a, b in zip(q, q[1:] + q[:1]):
        za, zb = a @ cam.f - 0.3, b @ cam.f - 0.3
        if za >= 0:
            cut.append(a)
        if (za >= 0) != (zb >= 0):
            cut.append(a + (b - a) * za / (za - zb))
    if len(cut) < 3:
        return
    shape = [tuple(np.clip(see(p)[:2] / see(p)[2], -1e5, 1e5)) for p in cut]
    (u0, v0), (u1, v1), _, (u3, v3) = tex_pts
    t = np.array([[u0, v0, 1], [u1, v1, 1], [u3, v3, 1]], float).T
    back = t @ np.linalg.inv(np.array([see(q[0]), see(q[1]), see(q[3])]).T)     # from the screen to the picture
    back /= back[2] @ (W / 2, H / 2, 1) or 1
    k = back[2, 2]
    if abs(k) < 1e-9:
        return
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).polygon(shape, fill=255)
    box = mask.getbbox()
    if not box:
        return
    out = tex.convert('RGBA').transform((W, H), Image.PERSPECTIVE, tuple((back / k).ravel()[:8]), resample=Image.BILINEAR)
    canvas.paste(out, (0, 0), ImageChops.multiply(mask, out.getchannel('A')))


# ---------------------------------------------------------------- textures
GX0, GX1, GY0, GY1, GS = -22.0, 127.0, -8.0, 76.0, 14  # ground extents (m) and px/m of the marks drawn on it
FINE = 28   # px/m of the grass and the white lines

def g2t(x, y):
    return ((x - GX0) * GS, (y - GY0) * GS)

def build_ground(res=FINE):
    w, h = int((GX1 - GX0) * res), int((GY1 - GY0) * res)
    rng = np.random.default_rng(3)
    base = np.zeros((h, w, 3), np.float32)
    xs = (np.arange(w) / res + GX0)
    ys = (np.arange(h) / res + GY0)
    X, Y = np.meshgrid(xs, ys)
    stripe = (np.floor((X) / 5.25) % 2 == 0)
    g1 = np.array([46, 128, 52], np.float32); g2 = np.array([58, 146, 62], np.float32)
    base[:] = g1
    base[stripe] = g2
    noise = rng.normal(0, 6, (h * 14 // (res * 8) + 1, w * 14 // (res * 8) + 1)).astype(np.float32)
    noise = np.asarray(Image.fromarray(noise).resize((w, h), Image.BICUBIC))
    fine = rng.normal(0, 2.5, (h, w)).astype(np.float32)
    base += (noise + fine)[..., None] * np.array([0.5, 1.0, 0.5], np.float32)
    # outside pitch run-off slightly darker
    outside = (X < -2) | (X > 107) | (Y < -2) | (Y > 70)
    base[outside] *= 0.82
    # wear near goalmouths
    for gx in (5, 100):
        dd = np.sqrt((X - gx) ** 2 + (Y - 34) ** 2)
        base -= (np.clip(1 - dd / 9, 0, 1) * 14)[..., None] * np.array([0.2, 1, 0.3])
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert('RGBA')
    # the lines are drawn at twice the size, so that the curves are smooth
    lines = Image.new('L', (w * 2, h * 2), 0)
    d = ImageDraw.Draw(lines)
    lw = round(res * 0.3)
    L = 255
    g2t = lambda x, y: ((x - GX0) * res * 2, (y - GY0) * res * 2)
    def ln(a, b):
        d.line([g2t(*a), g2t(*b)], fill=L, width=lw)
    ln((0, 0), (105, 0)); ln((105, 0), (105, 68)); ln((105, 68), (0, 68)); ln((0, 68), (0, 0))
    ln((52.5, 0), (52.5, 68))
    def circ(cx, cy, r, a0=0, a1=360):
        x0, y0 = g2t(cx - r, cy - r); x1, y1 = g2t(cx + r, cy + r)
        d.arc([x0, y0, x1, y1], a0, a1, fill=L, width=lw)
    circ(52.5, 34, 9.15)
    for cx, sgn in ((0, 1), (105, -1)):
        bx = cx + sgn * 16.5
        ln((cx, 34 - 20.16), (bx, 34 - 20.16)); ln((bx, 34 - 20.16), (bx, 34 + 20.16)); ln((bx, 34 + 20.16), (cx, 34 + 20.16))
        sx = cx + sgn * 5.5
        ln((cx, 34 - 9.16), (sx, 34 - 9.16)); ln((sx, 34 - 9.16), (sx, 34 + 9.16)); ln((sx, 34 + 9.16), (cx, 34 + 9.16))
        px = cx + sgn * 11
        x0, y0 = g2t(px - 0.2, 33.8); x1, y1 = g2t(px + 0.2, 34.2)
        d.ellipse([x0, y0, x1, y1], fill=L)
        if sgn == 1:
            circ(px, 34, 9.15, -53, 53)
        else:
            circ(px, 34, 9.15, 127, 233)
    x0, y0 = g2t(52.3, 33.8); x1, y1 = g2t(52.7, 34.2)
    d.ellipse([x0, y0, x1, y1], fill=L)
    for cx, cy in ((0, 0), (105, 0), (0, 68), (105, 68)):
        circ(cx, cy, 1, 0, 360)
    img.paste((245, 245, 240, 255), (0, 0), lines.reduce(2))
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    return img

def build_crowd(variant, home_frac=0.86, wpx=2400, hpx=520):
    rng = random.Random(100 + variant)
    im = Image.new('RGBA', (wpx, hpx), (24, 22, 30, 255))
    d = ImageDraw.Draw(im)
    # concrete tiers
    tiers = [(0, 0.46), (0.52, 1.0)]  # fraction of height (top tier, lower tier) top=0
    d.rectangle([0, 0, wpx, hpx], fill=(30, 28, 36))
    # roof / top
    row_h = 9
    for (a, b) in tiers:
        ya, yb = int(a * hpx) + 16, int(b * hpx)
        for y in range(ya, yb, row_h):
            shade = 26 + int(18 * (y - ya) / max(1, yb - ya))
            d.rectangle([0, y, wpx, y + row_h - 2], fill=(shade, shade - 4, shade + 6))
            x = rng.randint(0, 5)
            while x < wpx:
                away = x > wpx * 0.78 and x < wpx * 0.93 and a > 0.4
                if rng.random() < 0.06:
                    x += 7; continue
                if away:
                    col = rng.choice([TEAM['away']['shirt'], (20, 20, 24), (230, 230, 230), TEAM['away']['shirt']])
                else:
                    col = rng.choice([TEAM['home']['shirt']] * 5 + [(240, 240, 240)] * 2 + [(30, 30, 40), (60, 70, 120)])
                jitter = rng.randint(-1, 1) if variant else 0
                lum = rng.uniform(0.7, 1.05)
                col = tuple(int(c * lum) for c in col)
                d.rectangle([x, y + 3 + jitter, x + 4, y + 8 + jitter], fill=col)
                sk = rng.choice(SKINS)
                d.ellipse([x, y - 1 + jitter, x + 4, y + 3 + jitter], fill=tuple(int(c * 0.8) for c in sk))
                x += rng.randint(5, 7)
    # fascia band between tiers with LED text
    fy0, fy1 = int(0.46 * hpx) + 2, int(0.52 * hpx)
    d.rectangle([0, fy0, wpx, fy1], fill=_towards(HOME_COL, (0, 0, 0), 0.3))
    f = font(BCB, (fy1 - fy0) * 0.9)
    x = 20
    while x < wpx:
        d.text((x, (fy0 + fy1) / 2), CFG['channel']['fascia'], font=f, fill=(255, 240, 240), anchor='lm')
        x += max(560, f.getlength(CFG['channel']['fascia']) + 20)
    # roof edge
    d.rectangle([0, 0, wpx, 14], fill=(12, 12, 16))
    # lighting gradient (brighter lower)
    arr = np.asarray(im).astype(np.float32)
    g = np.linspace(0.65, 1.1, hpx)[:, None, None]
    arr[..., :3] *= g
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

def build_boards(length_m, px_per_m=24, hpx=26):
    w = int(length_m * px_per_m)
    im = Image.new('RGBA', (w, hpx), (10, 10, 14, 255))
    d = ImageDraw.Draw(im)
    msgs = [(t, _rgb(c)) for t, c in CFG['channel']['boards']]
    seg = 380
    f = font(BCB, hpx * 0.8)
    i = 0
    for x in range(0, w, seg):
        txt, col = msgs[i % len(msgs)]
        d.rectangle([x, 0, x + seg - 4, hpx], fill=col)
        fg = (20, 20, 20) if col == (250, 200, 0) else (255, 255, 255)
        d.text((x + seg / 2, hpx / 2), txt, font=f, fill=fg, anchor='mm')
        i += 1
    return im

def build_sky():
    arr = np.zeros((H, W, 3), np.float32)
    top = np.array([8, 10, 22], np.float32); bot = np.array([40, 46, 70], np.float32)
    t = np.linspace(0, 1, H)[:, None, None]
    arr[:] = top * (1 - t) + bot * t
    arr[int(H * 0.85):] = (38, 105, 43)   # what shows below the near touchline in a tall picture is grass, not sky
    return Image.fromarray(arr.astype(np.uint8)).convert('RGBA')

def draw_ground(img, A, cam, ty, dist):
    ycut = min(GY1, ty + dist * (0.8 if VERT else 0.55))
    x0, x1 = GX0, GX1
    if cam.low:
        ycut = GY1
    tx = cam.target[0]
    while not cam.low and x1 > tx + 5 and min(cam.project(x1, ycut)[2], cam.project(x1, GY0)[2]) < 1.0:
        x1 -= 3
    while not cam.low and x0 < tx - 5 and min(cam.project(x0, ycut)[2], cam.project(x0, GY0)[2]) < 1.0:
        x0 += 3
    # from far away the half-size picture is enough: cleaner lines and quicker
    k = 1 if cam.F / cam.project(cam.target[0], ty)[2] > FINE * 0.8 else 2
    res = FINE / k
    a, b, c, d = (x0 - GX0) * res, (x1 - GX0) * res, 0, (ycut - GY0) * res
    warp_plane(img, A.ground if k == 1 else A.ground_far, [(a, c), (b, c), (b, d), (a, d)], [(x0, GY0, 0), (x1, GY0, 0), (x1, ycut, 0), (x0, ycut, 0)], cam)


class Marks:
    """Takes the drawing calls for the marks on the grass, in the pixels of g2t, and draws them on the screen in perspective: sharp at any distance."""
    def __init__(self):
        self.shapes = []

    def _add(self, pts, col):
        if len(pts) > 2 and col:
            self.shapes.append((np.array([(x / GS + GX0, y / GS + GY0, 0) for x, y in pts], float), tuple(col) + (255,) * (4 - len(col))))

    def line(self, pts, fill=None, width=1, joint=None):
        p = np.asarray(pts, float).reshape(-1, 2)
        p = p[np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 0.01]] if len(p) > 1 else p
        if len(p) < 2:
            return
        closed = len(p) > 3 and np.allclose(p[0], p[-1])
        if closed:
            before, after = np.r_[p[-2:-1], p[:-1]], np.r_[p[1:], p[1:2]]
        else:
            before, after = np.r_[p[:1], p[:-1]], np.r_[p[1:], p[-1:]]
        t = after - before
        n = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-6)[:, None] * width / 2
        self._add([*(p + n), *(p - n)[::-1]], fill)

    def polygon(self, pts, fill=None, outline=None, width=1):
        self._add(pts, fill)
        if outline:
            pts = [tuple(q) for q in pts]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                self.line([a, b], outline, width)

    def ellipse(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = box
        a = np.linspace(0, 2 * math.pi, 73)
        ring = lambda less: np.stack([(x0 + x1) / 2 + ((x1 - x0) / 2 - less) * np.cos(a), (y0 + y1) / 2 + ((y1 - y0) / 2 - less) * np.sin(a)], 1)
        if x1 - x0 > 0.1:
            self._add(ring(0), fill)
            if outline:
                self._add([*ring(0), *ring(min(width, (x1 - x0) / 2))[::-1]], outline)

    def show(self, img, cam):
        out = []
        for p, col in self.shapes:
            q = np.stack([p[:, 0], 68 - p[:, 1], p[:, 2]], 1) - cam.pos
            z = q @ cam.f
            if (z < 0.6).any():     # cut off what lies behind the camera
                r, zr = [], []
                for i in range(len(q)):
                    j = (i + 1) % len(q)
                    if z[i] >= 0.6:
                        r.append(q[i])
                    if (z[i] >= 0.6) != (z[j] >= 0.6):
                        r.append(q[i] + (q[j] - q[i]) * (0.6 - z[i]) / (z[j] - z[i]))
                if len(r) < 3:
                    continue
                q = np.array(r); z = q @ cam.f
            out.append((np.stack([W / 2 + cam.F * (q @ cam.r) / z, H / 2 - cam.F * (q @ cam.u) / z], 1), col))
        if not out:
            return
        everything = np.concatenate([p for p, _ in out])
        x0, y0 = np.maximum(np.floor(everything.min(0)) - 2, 0).astype(int)
        x1, y1 = np.minimum(np.ceil(everything.max(0)) + 2, (W, H)).astype(int)
        if x1 - x0 < 2 or y1 - y0 < 2:
            return
        lay = Image.new('RGBA', (int(x1 - x0) * 2, int(y1 - y0) * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for p, col in out:
            d.polygon([tuple(q) for q in ((p - (x0, y0)) * 2).tolist()], fill=col)
        img.alpha_composite(lay.reduce(2), (int(x0), int(y0)))


def build_vignette():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    a = np.clip((r - 0.75) / 0.75, 0, 1) ** 1.6 * 150
    im = np.zeros((H, W, 4), np.uint8)
    im[..., 3] = a.astype(np.uint8)
    return Image.fromarray(im)

class Assets:
    def __init__(self):
        warp = lambda im: im.convert('RGBA').convert('RGBa')     # what `transform` works in; otherwise it converts the whole picture for every frame
        self.ground = build_ground().convert('RGB')
        self.ground_far = self.ground.reduce(2)
        self.crowd = [warp(build_crowd(i)) for i in range(3)]
        self.boards = warp(build_boards(130))
        self.boards_end = warp(build_boards(80))
        self.sky = build_sky()
        self.vignette = build_vignette()

# ---------------------------------------------------------------- drawing the world
def draw_floodlights(img, cam, t):
    d = ImageDraw.Draw(img)
    for x in (-10, 30, 75, 115):
        sx, sy, z = cam.project(x, -40, 36)
        if not cam.low and -100 < sx < W + 100 and sy > -50:
            for rr, a in ((60, 25), (30, 60), (12, 200)):
                d.ellipse([sx - rr, sy - rr * 0.6, sx + rr, sy + rr * 0.6], fill=(255, 250, 220, a))

def draw_goal(d, cam, gx, ripple=0.0, toward=1, night=0.0):
    """gx 0 or 105. toward=-1 net extends to negative x."""
    a, b, top, back = 30.34, 37.66, 2.44, 1.46
    if not -400 < cam.project(gx, 34)[0] < W + 400 or cam.low and cam.project(gx, 34)[2] < 1:
        return
    net = figure.towards((240, 240, 240), night) + (105,)
    n, k = 22, 11
    u = np.linspace(0, 1, n + 1)[:, None] * np.ones(k + 1)
    s = np.ones(n + 1)[:, None] * np.linspace(0, 1, k + 1)
    deep = 2 * np.minimum(1, s / 0.4) + ripple * np.sin(math.pi * u) * np.sin(math.pi * np.minimum(1, s * 1.15)) * 1.1
    z = np.where(s < 0.4, top - (top - back) * s / 0.4, back * (1 - (s - 0.4) / 0.6))
    grid, zc = cam.project_many(np.stack([(gx - toward * deep).ravel(), (a + (b - a) * u).ravel(), z.ravel()], 1))
    if (zc < 0.6).any():
        return
    grid = grid.reshape(n + 1, k + 1, 2)
    P = lambda *q: cam.project(*q)[:2]
    for row in [*grid, *grid.transpose(1, 0, 2)]:
        d.line([tuple(q) for q in row.tolist()], fill=net, width=1)
    for y in (a, b):    # the two sides
        for j in range(6):
            h = top * j / 5; far = 2 if h <= back else 2 * (top - h) / (top - back)
            d.line([P(gx, y, h), P(gx - toward * far, y, h)], fill=net, width=1)
            x = gx - toward * 0.4 * j
            d.line([P(x, y, 0), P(x, y, top - (top - back) * j / 5)], fill=net, width=1)
    w = max(2, int(cam.scale_at(gx, 34) * 0.13))
    col = figure.towards((250, 250, 250), night)
    frame = [P(gx, a, 0), P(gx, a, top), P(gx, b, top), P(gx, b, 0)]
    d.line(frame, fill=col, width=w, joint='curve')
    for x, y in frame:
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col)

_g = (1 + 5 ** 0.5) / 2
SPOTS = np.array([(0, a, b * _g) for a in (-1, 1) for b in (-1, 1)] + [(a, b * _g, 0) for a in (-1, 1) for b in (-1, 1)] + [(b * _g, 0, a) for a in (-1, 1) for b in (-1, 1)]) / math.hypot(1, _g)

def ball_size(cam, x, y, k=1.0):
    return max(3.5, cam.F * 0.21 * k ** 0.7 / cam.project(x, y)[2])

def draw_ball(img, cam, x, y, z, trail, k=1.0):
    """`trail`: earlier places, oldest first."""
    if len(trail) > 1:
        r = ball_size(cam, x, y, k)
        p = np.array([cam.project(a, b, c + 0.11)[:2] for a, b, c in trail])
        t = np.gradient(p, axis=0)
        n = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-6)[:, None] * (r * 0.8 * np.linspace(0, 1, len(p)))[:, None]
        x0, y0 = np.maximum(p.min(0) - r - 1, 0).astype(int); x1, y1 = np.minimum(p.max(0) + r + 1, (W, H)).astype(int)
        if x1 - x0 > 1 and y1 - y0 > 1:
            lay = Image.new('RGBA', (int(x1 - x0), int(y1 - y0)), (255, 230, 120, 0))
            d = ImageDraw.Draw(lay)
            for i in range(1, len(p)):
                d.polygon([tuple(q) for q in (np.array([p[i - 1] + n[i - 1], p[i] + n[i], p[i] - n[i], p[i - 1] - n[i - 1]]) - (x0, y0)).tolist()], fill=(255, 230, 120, 165 * i // len(p)))
            img.alpha_composite(lay, (int(x0), int(y0)))
    r = ball_size(cam, x, y, k)
    bx, by, _ = cam.project(x, y, z + 0.11)
    if not (-50 < bx < W + 50 and -50 < by < H + 50):
        return
    S, R = 4, r * 4
    side = 2 * math.ceil(r + 2)
    im = Image.new('RGBA', (side * S, side * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = (side / 2 + bx % 1) * S, (side / 2 + by % 1) * S
    oval = lambda a, b, q: [a - q, b - q, a + q, b + q]
    d.ellipse(oval(*c, R * 1.1), fill=(32, 34, 42))
    d.ellipse(oval(*c, R), fill=(250, 250, 250))
    a, b = x * 2.6, -y * 2.6     # it rolls the way it moves
    m = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]) @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    for sx, sy, sz in SPOTS @ m.T:
        if sz > 0.12:
            turn, far = math.atan2(sy, sx), math.hypot(sx, sy)
            pts = [(math.cos(q) * 0.3 * sz, math.sin(q) * 0.3) for q in np.linspace(0, 2 * math.pi, 7)[:-1]]
            d.polygon([(c[0] + R * ((far + u) * math.cos(turn) - v * math.sin(turn)) * 0.97, c[1] - R * ((far + u) * math.sin(turn) + v * math.cos(turn)) * 0.97) for u, v in pts], fill=(28, 28, 34))
    img.alpha_composite(im.reduce(S), (max(0, int(bx // 1) - side // 2), max(0, int(by // 1) - side // 2))) if bx > side / 2 and by > side / 2 else None
