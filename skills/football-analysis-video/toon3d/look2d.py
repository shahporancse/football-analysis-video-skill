"""What lies on top of the 3D picture: film look, captions, headline, match strip and the three-chances counter."""
import functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
from kits import font, _px

ANTON, BC = 'Anton-Regular.ttf', 'BarlowCondensed-Bold.ttf'
_v = {}


def grade(im, glow=.55, vig=.34, flash=0.0, seed=0):
    """Soft glow round bright things, darker corners, a little contrast."""
    h, w = im.shape[:2]
    f = im.astype('f4')
    s = cv2.resize(im, (w // 4, h // 4), interpolation=cv2.INTER_AREA).astype('f4')
    b = np.clip(s - 205, 0, 50) * 2.2
    b = cv2.GaussianBlur(b, (0, 0), 7) + .6 * cv2.GaussianBlur(b, (0, 0), 24)
    f += cv2.resize(b, (w, h)) * glow
    if (w, h) not in _v:
        y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j].astype('f4')
        _v[w, h] = np.clip((x * x * .8 + y * y) - .25, 0, 2)[..., None]
    f *= 1 - vig * _v[w, h] * .5
    f = f / 255
    f = np.clip(f, 0, 1.2); f = f + .10 * (f - .5) * (1 - np.abs(2 * f - 1))
    if flash:
        f = f + (1 - f) * flash
    return (np.clip(f, 0, 1) * 255).astype('u1')


def smear(im, dx, dy):
    """Streaks for a fast camera: dx, dy in pixels."""
    n = int(max(abs(dx), abs(dy)))
    if n < 3:
        return im
    k = np.zeros((n | 1, n | 1), 'f4'); c = (n | 1) // 2
    cv2.line(k, (int(c - dx / 2), int(c - dy / 2)), (int(c + dx / 2), int(c + dy / 2)), 1, 1)
    return cv2.filter2D(im, -1, k / k.sum())


@functools.lru_cache(maxsize=400)
def label(s, name, size, col, edge='#0b0f1e', ew=0, shadow=True):
    """A word as a picture with outline and soft shadow."""
    f = font(name, size)
    b = f.getbbox(s, stroke_width=ew)
    p = size // 3
    w, h = b[2] - b[0] + 2 * p, b[3] - b[1] + 2 * p
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if shadow:
        ImageDraw.Draw(lay).text((p - b[0], p - b[1] + size * .05), s, font=f, fill=(4, 6, 14, 190), stroke_width=ew, stroke_fill=(4, 6, 14, 190))
        lay = lay.filter(ImageFilter.GaussianBlur(size * .05))
    ImageDraw.Draw(lay).text((p - b[0], p - b[1]), s, font=f, fill=_px(col) + (255,), stroke_width=ew, stroke_fill=_px(edge) + (255,))
    return lay


def put(im, lay, cx, cy, a=1.0, k=1.0):
    if a <= .01:
        return
    if abs(k - 1) > .01:
        lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))), Image.LANCZOS)
    if a < 1:
        lay = lay.copy(); lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    im.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2))) if cx - lay.width / 2 >= 0 and cy - lay.height / 2 >= 0 else im.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)


def pop(t, t0, d=.16):
    """Size of something that jumps in at t0: 0 before, a little too big, then 1."""
    u = (t - t0) / d
    return 0 if u <= 0 else 1 if u >= 1 else .6 + .4 * u + .22 * np.sin(u * np.pi)


def captions(im, words, t, y=1330, who=None, size=74, maxw=860):
    """words = [(text, start, end)]. Three or four words at a time, the one being said in yellow. who = a small name above, for the commentator."""
    W = im.width
    groups, g = [], []
    for w in words:
        g.append(w)
        if len(g) >= 4 or w[0][-1] in '.!?,:':
            groups.append(g); g = []
    if g:
        groups.append(g)
    for i, g in enumerate(groups):
        end = groups[i + 1][0][1] if i + 1 < len(groups) else g[-1][2] + .35
        if g[0][1] - .03 <= t < end:
            f = font(BC, size); sp = f.getlength(' ')
            ws = [f.getlength(w[0].upper()) for w in g]; tot = sum(ws) + sp * (len(g) - 1); k = min(1, maxw / tot)
            x = W / 2 - tot * k / 2
            for w, l in zip(g, ws):
                if t >= w[1] - .03:
                    on = w[1] - .03 <= t < w[2] + .05
                    put(im, label(w[0].upper(), BC, size, '#ffd21f' if on else '#ffffff', ew=6), x + l * k / 2, y, k=k * (1.05 if on else 1))
                x += (l + sp) * k
            if who:
                put(im, label(who, BC, 34, '#7fd6ff', ew=3), W / 2, y - 66)
            return


def strip(im, home, score, away, clock, cols, a=1.0, x=60, y=190):
    """Small match strip, top left."""
    d = Image.new('RGBA', (470, 74), (0, 0, 0, 0)); q = ImageDraw.Draw(d)
    q.rounded_rectangle([0, 0, 469, 73], 10, fill=(11, 15, 30, 225))
    for bx, s, c in ((0, home, cols[0]), (222, away, cols[1])):
        q.rectangle([bx + (10 if bx == 0 else 0), 10, bx + 18 + (0 if bx == 0 else -10), 63], fill=_px(c) + (255,))
    f = font(ANTON, 40)
    q.text((62, 37), home, font=f, fill=(255, 255, 255, 255), anchor='mm'); q.text((163, 37), score, font=f, fill=(255, 210, 31, 255), anchor='mm'); q.text((272, 37), away, font=f, fill=(255, 255, 255, 255), anchor='mm')
    q.text((398, 37), clock, font=font(BC, 40), fill=(205, 214, 235, 255), anchor='mm')
    put(im, d, x + 235, y + 37, a)


def chances(im, state, t=9, y=227, x=1020):
    """Three round lights, top right. state = 'x' missed, 'o' still open, '.' now."""
    for i, s in enumerate(state):
        cx = x - (len(state) - 1 - i) * 78 - 34
        lay = Image.new('RGBA', (88, 88), (0, 0, 0, 0)); q = ImageDraw.Draw(lay)
        c = {'x': '#e5304a', 'o': '#1a2342', '.': '#ffd21f'}[s]
        q.ellipse([8, 8, 80, 80], fill=_px(c) + (240,), outline=(255, 255, 255, 255), width=4)
        if s == 'x':
            q.line([30, 30, 58, 58], fill=(255, 255, 255, 255), width=8); q.line([58, 30, 30, 58], fill=(255, 255, 255, 255), width=8)
        else:
            q.text((44, 43), str(i + 1), font=font(ANTON, 42), fill=(255, 255, 255, 255) if s == 'o' else (16, 19, 42, 255), anchor='mm')
        put(im, lay, cx, y, k=1.0 if s != '.' else 1.06 + .06 * np.sin(t * 7))


def banner(word, name, under, clock, score, face, c1, c2, w=940, h=176):
    """The bar that television shows after a goal, in our own design: head, scorer, who passed, minute and score."""
    im = Image.new('RGBA', (w, h + 40), (0, 0, 0, 0)); q = ImageDraw.Draw(im); y = 40
    q.rounded_rectangle([0, y, w - 1, y + h - 1], 18, fill=(11, 15, 30, 240)); q.rounded_rectangle([0, y, 210, y + h - 1], 18, fill=_px(c2) + (255,)); q.rectangle([180, y, 214, y + h - 1], fill=_px(c1) + (255,)); q.rectangle([0, y + h - 9, w - 1, y + h - 1], fill=(255, 210, 31, 255))
    f = face.resize((h + 38, h + 38), Image.LANCZOS); k = Image.new('RGBA', im.size, (0, 0, 0, 0)); k.paste(f, (-2, y + h - 9 - f.height), f); k.paste((0, 0, 0, 0), (212, 0, w, h + 40)); im.alpha_composite(k)
    q.text((244, y + 58), word, font=font(ANTON, 66), fill=(255, 210, 31, 255), anchor='lm'); x = 244 + font(ANTON, 66).getlength(word) + 22; q.text((x, y + 58), name, font=font(ANTON, 66), fill=(255, 255, 255, 255), anchor='lm')
    q.text((244, y + 126), under, font=font(BC, 44), fill=(174, 185, 214, 255), anchor='lm'); q.text((w - 30, y + 58), clock, font=font(ANTON, 58), fill=(255, 255, 255, 255), anchor='rm'); q.text((w - 30, y + 126), score, font=font(BC, 46), fill=(255, 210, 31, 255), anchor='rm'); return im


def slide(im, lay, t, at):
    """Puts a banner on the picture between at[0] and at[1] seconds, height at[2]: it comes in from the left and fades away."""
    if at[0] <= t < at[1]:
        u = min(1, (t - at[0]) / .22); u = 1 - (1 - u) ** 3; a = min(1, (at[1] - t) / .14); x = im.width / 2 - (1 - u) * im.width
        lay = lay if a >= 1 else Image.fromarray((np.asarray(lay) * np.array([1, 1, 1, a])).astype('u1')); im.paste(lay, (int(x - lay.width / 2), int(at[2] - lay.height / 2)), lay)
