"""Top-down tactics board for the Short, laid over a freeze-frame. In 9:16 the 3D view makes players tiny; this shows the shape.

It draws the scene's own players, ball and graphics, so nothing has to be choreographed twice. From above, a tag can sit on top of
a player: give that overlay board_at=(x, y) or board_off=(dx, dy) in metres to move it on the board only.
"""
import functools
from PIL import Image, ImageDraw
from config import FEED
from engine import *
from timeline import *

BY, BW, BH = 352, W, 962  # full width, between the goal tracker and the captions
FIT = 0.74 if FEED else 1  # the 4:5 picture is shorter, so the board is drawn smaller
TOP = 108.5               # pitch x at the top edge of the board


@functools.lru_cache(maxsize=8)
def pitch(ya, yb, top=TOP, w=BW, h=BH):
    """The pitch seen from above, attacking goal at the top; `top` is the pitch x at the upper edge, lower it for play in midfield."""
    k = w / (yb - ya)
    im = Image.new('RGBA', (w, h), (18, 74, 48, 255))
    d = ImageDraw.Draw(im)
    P = lambda x, y: ((y - ya) * k, (top - x) * k)
    for i in range(-2, 22, 2):
        a, b = P(i * 5.25 + 5.25, -20), P(i * 5.25, 90)
        d.rectangle([0, a[1], w, b[1]], fill=(21, 82, 54, 255))
    ln = dict(fill=(225, 240, 230, 210), width=4)
    def rect(x0, y0, x1, y1):
        a, b = P(x1, y0), P(x0, y1)
        d.rectangle([a[0], a[1], b[0], b[1]], outline=ln['fill'], width=4)
    rect(0, 0, 105, 68); rect(88.5, 13.85, 105, 54.15); rect(99.5, 24.85, 105, 43.15); rect(0, 13.85, 16.5, 54.15); rect(0, 24.85, 5.5, 43.15)
    a, b = P(107, 30.34), P(105, 37.66); d.rectangle([a[0], a[1], b[0], b[1]], outline=(255, 255, 255, 255), width=5)
    d.line([P(52.5, 0), P(52.5, 68)], **ln)
    c = P(52.5, 34); r = 9.15 * k; d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=ln['fill'], width=4)
    for x, a0 in ((94, 37), (11, 217)):
        c = P(x, 34); d.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], fill=ln['fill'])
        d.arc([c[0] - r, c[1] - r, c[0] + r, c[1] + r], a0, a0 + 106, **ln)
    return im


class FlatCam:
    """Stands in for the 3D camera: metres to board pixels."""
    def __init__(self, ya, yb, x_top, left):
        self.ya, self.yb, self.x_top, self.left, self.k = ya, yb, x_top, left, BW / (yb - ya)

    def project(self, x, y, z=0):
        if self.left:
            return (self.yb - y) * self.k, (x - self.x_top) * self.k - z * 12, 1.0
        return (y - self.ya) * self.k, (self.x_top - x) * self.k - z * 12, 1.0


def disc(lay, d, pid, px, py, r, lit=False):
    """A player from above: number, and the name inside the disc when the names are on the shirts."""
    printed = NAMES == 'shirt'
    tm = TEAM[PLAYERS[pid][0]]
    d.ellipse([px - r, py - r, px + r, py + r], fill=tm['shirt'], outline=(255, 214, 0) if lit else (255, 255, 255), width=6 if lit else 3)
    d.text((px, py + (r * 0.3 if printed else 1)), str(PLAYERS[pid][1]), font=font(ANTON, r * (0.86 if printed else 1.1)), fill=tm['num'], anchor='mm')
    if printed:
        pic = figure.surname(PLAYERS[pid][2], tm['num'], int(r * 0.62), int(r * 1.66), 1, 0)
        put(lay, pic, (int(px - pic.width / 2), int(py - r * 0.36 - pic.height / 2)))


def draw_board(img, sc, R, L, t0, t1, ya, yb, x_top=TOP):
    """Returns True while the board is on screen."""
    if not t0 <= L <= t1:
        return False
    a = fade(L, dict(t0=t0, t1=t1), 0.25, 0.2)
    t = sc.play_t(L); left = x_top < 52.5
    cam = FlatCam(ya, yb, x_top, left); k = cam.k
    lay = (pitch(68 - yb, 68 - ya, 105 - x_top) if left else pitch(ya, yb, x_top)).copy()
    ov = Image.new('RGBA', (int((GX1 - GX0) * GS), int((GY1 - GY0) * GS)), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for o in sc.ov:
        if o['t0'] <= L <= o['t1'] and o['type'] in ('arrow', 'zone', 'ring', 'line', 'circle', 'band', 'measure'):
            R.ground_ov(d, sc, o, L, t)
    if left:
        (x0, y0), (x1, y1), turn = g2t(x_top, ya), g2t(x_top + BH / k, yb), Image.ROTATE_270
    else:
        (x0, y0), (x1, y1), turn = g2t(x_top - BH / k, ya), g2t(x_top, yb), Image.ROTATE_90
    lay.alpha_composite(ov.crop((int(x0), int(y0), int(x1), int(y1))).transpose(turn).resize((BW, BH), Image.BILINEAR))
    d = ImageDraw.Draw(lay)
    hl = {p for q0, q1, p in sc.highlights if q0 <= L <= q1}
    printed = NAMES == 'shirt'      # number and name inside the disc, like on the shirts
    r = (25 if k < 19 else 31) * (1.24 if printed else 1)
    discs = {}
    for pid in sorted(sc.tracks, key=lambda p: p in hl):
        x, y = sc.ppos(pid, t); px, py, _ = cam.project(x, y)
        if not (-r < px < BW + r and -r < py < BH + r):
            continue
        disc(lay, d, pid, px, py, r, pid in hl)
        discs[pid] = (px - r * 0.8, py - r * 0.8, px + r * 0.8, py + r * 0.8)
    # names below the disc, or above it when there is no room; where both are taken the number on the disc is enough
    taken = []
    for pid in sorted(discs, key=lambda p: p not in hl) if not printed else ():
        h = pid in hl
        lb = label_img(pid, 27 if h else 22, h)
        x0, y0, x1, y1 = discs[pid]
        cx = max(lb.width / 2 + 4, min(BW - lb.width / 2 - 4, (x0 + x1) / 2))
        near = taken + [(q, 1.0) for p, q in discs.items() if p != pid]
        left_over = 1.0
        for top in (y1 + r * 0.2 + 5, y0 - r * 0.2 - 5 - lb.height):
            q = (cx - lb.width / 2, top, cx + lb.width / 2, top + lb.height)
            show = left_over * (1.0 if h else room(q, near))
            if show > 0.03:
                put(lay, label_img(pid, 27 if h else 22, h, round(16 * show)), (int(q[0]), int(q[1])))
                taken.append((q, show))
            left_over -= show
            if left_over < 0.03:
                break
    bx, by, _ = sc.ball_pos(t); px, py, _ = cam.project(bx, by)
    if isinstance(px, float) and any(b['k'] == 'hold' and b['t0'] <= t <= b['t1'] for b in sc.ball):
        px, py = px + r * 0.9, py - r * 0.9
    d.ellipse([px - 11, py - 11, px + 11, py + 11], fill=(255, 255, 255), outline=(10, 10, 10), width=4)
    for o in sc.ov:
        if o['t0'] <= L <= o['t1'] and o['type'] in ('tag', 'eye', 'xmark', 'pulse_tag', 'ghost', 'measure'):
            if 'board_at' in o:
                o = dict(o, p=o['board_at'], z=0, pointer=False)
            elif 'board_off' in o:
                x, y = sc.ppos(o['p'], t) if isinstance(o['p'], str) else o['p']
                o = dict(o, p=(x + o['board_off'][0], y + o['board_off'][1]), z=0, pointer=False)
            R.screen_ov(lay, sc, o, L, t, cam)
    d.rectangle([0, 0, BW, 5], fill=(255, 214, 0, 255)); d.rectangle([0, BH - 5, BW, BH], fill=(255, 214, 0, 255))
    if FEED:
        lay = lay.resize((int(BW * FIT), int(BH * FIT)), Image.LANCZOS)
    if a < 1:
        lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    top = BY if FEED else BY + BH
    img.alpha_composite(Image.new('RGBA', (W, H - top), (10, 14, 22, int(255 * a))), (0, top))
    img.alpha_composite(lay, ((W - lay.width) // 2, BY))
    return True
