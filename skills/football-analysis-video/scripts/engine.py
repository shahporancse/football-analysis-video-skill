"""Tactical analysis animation engine: perspective pitch, stadium, cartoon players, ball, overlays."""
import math, random, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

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
SPR_H = 420  # supersampled sprite height (player ~1.85 m)

def _rot(pts, ang, cx, cy):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]

def _limb(d, x0, y0, length, width, ang, col, outline=(25, 25, 30), cap=True):
    # ang 0 = straight down
    dx, dy = math.sin(ang) * length, math.cos(ang) * length
    x1, y1 = x0 + dx, y0 + dy
    nx, ny = math.cos(ang) * width / 2, -math.sin(ang) * width / 2
    poly = [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]
    d.polygon(poly, fill=col, outline=outline, width=4)
    r = width / 2
    d.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=col, outline=outline, width=4)
    d.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=col)
    return x1, y1

@functools.lru_cache(maxsize=4096)
def sprite_hi(pid, pose, frame, flip=False):
    """Return RGBA supersampled sprite (width 300, height 480) facing right-ish (3/4 view)."""
    tkey, num, name, sk, hr, hstyle = PLAYERS[pid]
    k = TEAM[tkey]
    skin, hair = SKINS[sk], HAIRS[hr]
    Wd, Hd = 300, 480
    im = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ol = (25, 25, 30)
    cx = Wd / 2
    foot_y = 460
    hip_y = 300
    sh_y = 175
    ph = frame / 8.0 * 2 * math.pi
    if pose == 'run':
        la, ra = 0.55 * math.sin(ph), -0.55 * math.sin(ph)
        aa, ab = -0.7 * math.sin(ph), 0.7 * math.sin(ph)
        bob = -6 * abs(math.cos(ph))
        lean = 0.10
    elif pose == 'jump' or pose == 'celebrate':
        la, ra = 0.12, -0.12
        aa, ab = 2.8, -2.8
        bob = 0
        lean = 0
    elif pose == 'kick':
        la, ra = -0.2, 0.95
        aa, ab = -0.6, 0.8
        bob = 0
        lean = -0.05
    else:  # idle
        la, ra = 0.08, -0.08
        aa, ab = 0.18, -0.18
        bob = 0
        lean = 0
    # back arm
    _limb(d, cx - 30, sh_y + 18 + bob, 95, 30, ab, k['sleeve'])
    # legs (back leg darker)
    sock_dark = tuple(int(c * 0.8) for c in k['socks'])
    for ang, col in ((ra, sock_dark), (la, k['socks'])):
        kx, ky = cx + (12 if col == k['socks'] else -12), hip_y + bob
        x1, y1 = _limb(d, kx, ky, 80, 40, ang, skin)
        x2, y2 = _limb(d, x1, y1, 78, 36, ang * 0.6, col)
        # boot
        bx = x2 + 14
        d.rounded_rectangle([x2 - 18, y2 - 4, bx + 18, y2 + 20], radius=9, fill=(30, 30, 30), outline=ol, width=4)
    # shorts
    d.rounded_rectangle([cx - 52, hip_y - 40 + bob, cx + 52, hip_y + 38 + bob], radius=16, fill=k['shorts'], outline=ol, width=4)
    # torso
    tor = [(cx - 58, sh_y + bob), (cx + 58, sh_y + bob), (cx + 50, hip_y - 20 + bob), (cx - 50, hip_y - 20 + bob)]
    tor = _rot(tor, lean, cx, hip_y)
    d.polygon(tor, fill=k['shirt'], outline=ol, width=5)
    if k['trim']:  # shoulder stripe
        for sx in (-1, 1):
            d.line(_rot([(cx + sx * 54, sh_y + 5 + bob), (cx + sx * 22, sh_y + 5 + bob)], lean, cx, hip_y), fill=k['trim'], width=9)
    numpos = (cx, sh_y + 22 + bob)
    # front arm
    _limb(d, cx + 34, sh_y + 18 + bob, 95, 30, aa, k['sleeve'])
    # neck + head
    hx, hy = cx + 6, sh_y - 52 + bob
    d.rectangle([cx - 12, sh_y - 22 + bob, cx + 16, sh_y + 6 + bob], fill=skin)
    R = 52
    d.ellipse([hx - R, hy - R, hx + R, hy + R], fill=skin, outline=ol, width=5)
    # hair styles
    if hstyle == 0:
        d.chord([hx - R - 2, hy - R - 6, hx + R + 2, hy + R - 18], 180, 360, fill=hair, outline=ol, width=4)
    elif hstyle == 1:
        d.chord([hx - R, hy - R - 2, hx + R, hy + R - 30], 180, 360, fill=hair)
    else:
        d.chord([hx - R - 4, hy - R - 10, hx + R + 4, hy + R - 10], 170, 370, fill=hair, outline=ol, width=4)
        d.ellipse([hx + R - 30, hy - 10, hx + R + 2, hy + 30], fill=hair)
    # face: eyes + smile
    for ex in (hx + 6, hx + 30):
        d.ellipse([ex - 7, hy - 4, ex + 7, hy + 12], fill=(255, 255, 255))
        d.ellipse([ex - 3, hy, ex + 5, hy + 10], fill=(20, 20, 20))
    d.arc([hx + 4, hy + 10, hx + 36, hy + 34], 20, 160, fill=(120, 40, 40), width=4)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        d = ImageDraw.Draw(im)
    f = font(ANTON, 74)
    txt = str(num)
    tw = d.textlength(txt, font=f)
    nx = Wd - numpos[0] if flip else numpos[0]
    d.text((nx - tw / 2, numpos[1]), txt, font=f, fill=k['num'], stroke_width=3, stroke_fill=tuple(int(c * 0.5) for c in k['shirt']))
    return im

@functools.lru_cache(maxsize=20000)
def sprite(pid, pose, frame, flip, hpx, rot=0):
    im = sprite_hi(pid, pose, frame, flip)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    scale = hpx / 440.0
    w2, h2 = max(2, int(im.width * scale)), max(2, int(im.height * scale))
    return im.resize((w2, h2), Image.LANCZOS)

@functools.lru_cache(maxsize=4096)
def label_img(pid, size, hl):
    tkey, num, name, *_ = PLAYERS[pid]
    k = TEAM[tkey]
    fn = font(BCB, size)
    fnum = font(ANTON, size * 0.95)
    pad = size * 0.35
    nw = fnum.getlength(str(num)) + pad * 2
    tw = fn.getlength(name) + pad * 2
    h = int(size * 1.35)
    w = int(nw + tw)
    sc = 3
    im = Image.new('RGBA', (w * sc + 12, h * sc + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bg = (255, 214, 0, 245) if hl else (12, 14, 20, 215)
    fg = (10, 10, 10) if hl else (255, 255, 255)
    d.rounded_rectangle([6, 6, w * sc + 6, h * sc + 6], radius=h * sc // 2, fill=bg)
    d.rounded_rectangle([6, 6, int(nw * sc) + 6, h * sc + 6], radius=h * sc // 2, fill=k['tag'] + (255,))
    im = im.resize((w + 4, h + 4), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.text((2 + pad, 2 + h / 2), str(num), font=fnum, fill=(255, 255, 255), anchor='lm')
    d.text((2 + nw + pad * 0.8, 2 + h / 2 + 1), name, font=fn, fill=fg, anchor='lm')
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
    canvas.alpha_composite(out, (int(x0), int(y0)))

# ---------------------------------------------------------------- textures
GX0, GX1, GY0, GY1, GS = -22.0, 127.0, -8.0, 76.0, 14  # ground texture extents (m) and px/m

def g2t(x, y):
    return ((x - GX0) * GS, (y - GY0) * GS)

def build_ground():
    w, h = int((GX1 - GX0) * GS), int((GY1 - GY0) * GS)
    rng = np.random.default_rng(3)
    base = np.zeros((h, w, 3), np.float32)
    xs = (np.arange(w) / GS + GX0)
    ys = (np.arange(h) / GS + GY0)
    X, Y = np.meshgrid(xs, ys)
    stripe = (np.floor((X) / 5.25) % 2 == 0)
    g1 = np.array([46, 128, 52], np.float32); g2 = np.array([58, 146, 62], np.float32)
    base[:] = g1
    base[stripe] = g2
    noise = rng.normal(0, 6, (h // 8 + 1, w // 8 + 1)).astype(np.float32)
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
    d = ImageDraw.Draw(img)
    lw = 3
    L = (245, 245, 240, 255)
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
    # blur slightly so lines aren't hard aliased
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

def draw_ground(img, A, cam, ty, dist, overlay=None):
    gw, gh = A.ground.size
    ycut = min(GY1, ty + dist * (0.8 if VERT else 0.55))
    tex = A.ground
    if overlay is not None:
        tex = A.ground.copy(); tex.alpha_composite(overlay)
    if ycut < GY1:
        tex = tex.crop((0, 0, gw, int((ycut - GY0) * GS)))
    th = tex.height
    yb = GY0 + th / GS
    x0, x1 = GX0, GX1
    tx = cam.target[0]
    while x1 > tx + 5 and min(cam.project(x1, yb)[2], cam.project(x1, GY0)[2]) < 1.0:
        x1 -= 3
    while x0 < tx - 5 and min(cam.project(x0, yb)[2], cam.project(x0, GY0)[2]) < 1.0:
        x0 += 3
    px0, px1 = int((x0 - GX0) * GS), int((x1 - GX0) * GS)
    if px0 > 0 or px1 < gw:
        tex = tex.crop((px0, 0, px1, th))
        x0, x1 = GX0 + px0 / GS, GX0 + px1 / GS
    tw = tex.width
    warp_plane(img, tex, [(0, 0), (tw, 0), (tw, th), (0, th)], [(x0, GY0, 0), (x1, GY0, 0), (x1, yb, 0), (x0, yb, 0)], cam)

def build_vignette():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    a = np.clip((r - 0.75) / 0.75, 0, 1) ** 1.6 * 150
    im = np.zeros((H, W, 4), np.uint8)
    im[..., 3] = a.astype(np.uint8)
    return Image.fromarray(im)

class Assets:
    def __init__(self):
        self.ground = build_ground()
        self.crowd = [build_crowd(i) for i in range(3)]
        self.boards = build_boards(130)
        self.boards_end = build_boards(80)
        self.sky = build_sky()
        self.vignette = build_vignette()

# ---------------------------------------------------------------- drawing the world
def draw_floodlights(img, cam, t):
    d = ImageDraw.Draw(img)
    for x in (-10, 30, 75, 115):
        sx, sy, z = cam.project(x, -40, 36)
        if -100 < sx < W + 100 and sy > -50:
            for rr, a in ((60, 25), (30, 60), (12, 200)):
                d.ellipse([sx - rr, sy - rr * 0.6, sx + rr, sy + rr * 0.6], fill=(255, 250, 220, a))

def draw_goal(d, cam, gx, ripple=0.0, toward=1):
    """gx 0 or 105. toward=-1 net extends to negative x."""
    depth = 2.0
    ys = (30.34, 37.66)
    hgt = 2.44
    bx = gx - depth * toward
    netc = (235, 235, 235, 120)
    # back net grid
    def P(x, y, z):
        sx, sy, _ = cam.project(x, y, z); return (sx, sy)
    for i in range(9):
        y = ys[0] + (ys[1] - ys[0]) * i / 8
        bulge = ripple * math.sin(math.pi * i / 8) * 0.9
        d.line([P(gx, y, hgt), P(bx - bulge * toward, y, hgt * 0.6), P(bx - bulge * toward, y, 0)], fill=netc, width=1)
    for j in range(6):
        z = hgt * j / 5
        pts = []
        for i in range(9):
            y = ys[0] + (ys[1] - ys[0]) * i / 8
            bulge = ripple * math.sin(math.pi * i / 8) * 0.9
            xx = gx + (bx - bulge * toward - gx) * (1 if z <= hgt * 0.6 else (hgt - z) / (hgt * 0.4))
            pts.append(P(xx, y, z))
        d.line(pts, fill=netc, width=1)
    for y in ys:
        d.line([P(gx, y, hgt), P(bx, y, hgt * 0.6), P(bx, y, 0)], fill=netc, width=1)
    w = max(2, int(cam.scale_at(gx, 34) * 0.12))
    d.line([P(gx, ys[0], 0), P(gx, ys[0], hgt), P(gx, ys[1], hgt), P(gx, ys[1], 0)], fill=(250, 250, 250, 255), width=w, joint='curve')

def draw_ball(img, cam, x, y, z, trail, k=1.0):
    d = ImageDraw.Draw(img)
    # trail
    if len(trail) > 1:
        pts = [cam.project(*p)[:2] for p in trail]
        n = len(pts)
        for i in range(1, n):
            a = int(200 * i / n)
            w = max(1, int(5 * i / n))
            d.line([pts[i - 1], pts[i]], fill=(255, 230, 120, a), width=w)
    sx, sy, zc = cam.project(x, y, 0)
    r = max(3.0, cam.F * 0.22 * k ** 0.7 / zc)
    d.ellipse([sx - r * 1.1, sy - r * 0.45, sx + r * 1.1, sy + r * 0.45], fill=(0, 0, 0, 90))
    bx, by, _ = cam.project(x, y, z + 0.11)
    d.ellipse([bx - r, by - r, bx + r, by + r], fill=(250, 250, 250, 255), outline=(40, 40, 40, 255), width=max(1, int(r / 4)))
    if r > 4:
        q = r * 0.38
        d.ellipse([bx - q, by - q, bx + q, by + q], fill=(30, 30, 30, 255))
        d.ellipse([bx - r * 0.6, by - r * 0.7, bx - r * 0.1, by - r * 0.25], fill=(255, 255, 255, 200))
