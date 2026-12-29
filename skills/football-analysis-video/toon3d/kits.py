"""Shirts, shorts and socks painted the way the club wore them that season.

A kit is a plain dict, so a new team takes a minute. Positions are metres on the body, 0 = the middle of the chest.
Check every colour against photos of that match before you use it, and note the source next to the kit.
Club crests and sponsors are left out on purpose: the badge is a plain shield in club colours.
"""
import functools, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts')
TW, TH = 1024, 1280          # one side of the shirt; the picture holds front and back next to each other
MW, MH = .56, .64            # and covers this many metres

KITS = {
    # Real Madrid home 2016-17: white, very dark purple trim, three stripes down the sides and three hoops at the cuff.
    'real-madrid-2017': dict(shirt='#f4f4f7', stripes=[], collar='#2b2550', cuff='#f4f4f7', hoops=[(.02, .05), (.08, .11), (.14, .17)], hoop='#241f45', side='#3a3170', num='#26214a',
                             shorts='#f2f2f6', shorts_side='#3a3170', sock='#f4f4f7', bands=[(.05, .09, '#3a3170'), (.12, .14, '#3a3170')], badge=('#e2b33c', '#ffffff')),
    # Barcelona home 2016-17: blue with two wide red stripes, gold letters, red line at the cuff and down the shorts.
    'barcelona-2017': dict(shirt='#1b3f9c', stripes=[(-.079, .07, '#a5143c'), (.079, .07, '#a5143c')], yoke='#a5143c', collar='#1b3f9c', cuff='#a5143c', cuff_w=.045, hoops=[(.1, .115)], hoop='#16337f', num='#f0cb52',
                           shorts='#1a3b93', shorts_edge='#a5143c', sock='#1a3b93', bands=[(.03, .05, '#f0cb52'), (.08, .1, '#a5143c'), (.12, .14, '#f0cb52')], badge=('#a5143c', '#1b3f9c')),
    # Barcelona home 2015-16: the hoops. rows = red bands, in metres below the shoulder.
    'barcelona-2016': dict(shirt='#1d2250', stripes=[], rows=[(.045, .165, '#a5143c'), (.235, .305, '#a5143c'), (.375, .445, '#a5143c'), (.505, .590, '#a5143c')], collar='#f08a1f', cuff='#1d2250', num='#f3d51c',
                           shorts='#a5143c', sock='#1d2250', bands=[(.0, .05, '#a5143c')], badge=('#a5143c', '#1b3f9c')),
    'keeper-green': dict(shirt='#35d23c', stripes=[], collar='#128a2a', cuff='#128a2a', num='#0e2413', shorts='#2fc437', sock='#35d23c', bands=[(.03, .06, '#128a2a')], glove='#f1f1f1', badge=('#e2b33c', '#ffffff')),
    # Chelsea home and Liverpool home 2026-27, as used in the Chelsea 3-0 Liverpool videos.
    'chelsea': dict(shirt='#1440c8', stripes=[], collar='#ffffff', cuff='#ffffff', cuff_w=.04, num='#ffffff', shorts='#1440c8', sock='#f5f5f5', bands=[(.03, .07, '#1440c8')], badge=('#ffffff', '#1440c8')),
    'liverpool': dict(shirt='#c0143c', stripes=[], collar='#ffffff', cuff='#ffffff', cuff_w=.04, num='#ffffff', shorts='#c0143c', sock='#c0143c', bands=[(.03, .06, '#ffffff')], badge=('#ffffff', '#c0143c')),
    'referee-yellow': dict(shirt='#e6e23a', stripes=[], collar='#15161b', cuff='#15161b', num='#15161b', shorts='#15161b', sock='#e6e23a', bands=[(.03, .06, '#15161b')], badge=None),
    # people round the pitch, all with long trousers: Stage.player(..., pants='#23252e')
    'steward': dict(shirt='#ff8a1f', stripes=[(-.10, .035, '#f4f4e8'), (.10, .035, '#f4f4e8')], collar='#23252e', cuff='#ff8a1f', num='#23252e', shorts='#23252e', sock='#23252e', badge=None),
    'barcelona-undershirt': dict(shirt='#2f74cf', stripes=[], collar='#2560b0', cuff='#2560b0', num='#2f74cf', shorts='#1a3b93', shorts_edge='#a5143c', sock='#1a3b93', bands=[(.03, .05, '#f0cb52'), (.08, .1, '#a5143c'), (.12, .14, '#f0cb52')], badge=None),
    'press': dict(shirt='#7fc4ea', stripes=[], collar='#23252e', cuff='#7fc4ea', num='#23252e', shorts='#2b2e3a', sock='#2b2e3a', badge=None),
    'coach': dict(shirt='#1d2030', stripes=[(0, .075, '#eef0f6')], collar='#1d2030', cuff='#1d2030', num='#ffffff', shorts='#1d2030', sock='#1d2030', badge=None),
    'bench': dict(shirt='#3a3170', stripes=[], collar='#f4f4f7', cuff='#3a3170', num='#f4f4f7', shorts='#2b2550', sock='#2b2550', badge=('#e2b33c', '#ffffff')),
}


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#')
        return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(c)


def _px(c, k=1.0):
    return tuple(int(max(0, min(255, v * 255 * k))) for v in rgb(c))


@functools.lru_cache(maxsize=64)
def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def _x(m):
    return TW * (.5 + m / MW)


def _y(m):
    """m = metres below the shoulder joint."""
    return TH * (.09 + m) / MH


def _text(img, s, fnt, cx, top, height, maxw, col, edge=None):
    """Text fitted to a height and a greatest width, both in metres."""
    f = font(fnt, 400)
    b = f.getbbox(s, stroke_width=0)
    lay = Image.new('RGBA', (b[2] - b[0] + 40, b[3] - b[1] + 40), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((20 - b[0], 20 - b[1]), s, font=f, fill=_px(col) + (255,), stroke_width=12 if edge else 0, stroke_fill=_px(edge or col) + (255,))
    h = height / MH * TH * lay.height / (lay.height - 40)
    w = lay.width * (h / lay.height) * (TW / MW) / (TH / MH)
    w = min(w, maxw / MW * TW)
    lay = lay.resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS)
    img.alpha_composite(lay, (int(_x(cx) - w / 2), int(_y(top))))


def _side(k, back, name, num):
    im = Image.new('RGBA', (TW, TH), _px(k['shirt']) + (255,))
    d = ImageDraw.Draw(im)
    for c, w, col in k['stripes']:
        a, b = _x(c - w / 2), _x(c + w / 2)
        d.rectangle([a, 0, b, TH], fill=_px(col) + (255,))
        for i in range(6):       # thin tone lines inside the stripe, as in the woven shirt
            q = a + (b - a) * (i + .5) / 6
            d.line([(q, 0), (q, TH)], fill=_px(col, .9 if i % 2 else 1.08) + (255,), width=4)
        for e in (a, b):
            d.line([(e, 0), (e, TH)], fill=_px(col, .72) + (255,), width=5)
    for a, b, col in k.get('rows', ()):
        d.rectangle([0, _y(a), TW, _y(b)], fill=_px(col) + (255,))
    if k.get('yoke') and back:
        d.rectangle([_x(-.052), 0, _x(.052), _y(.012)], fill=_px(k['yoke']) + (255,))
    if back:
        if name:
            _text(im, name, 'BarlowCondensed-Bold.ttf', 0, .035, .048, .30, k['num'], k.get('edge'))
        if num:
            _text(im, str(num), 'Anton-Regular.ttf', 0, .115, .225, .25, k['num'], k.get('edge'))
    elif k.get('badge'):
        a, b = k['badge']
        x, y, w = _x(.078), _y(.075), 34      # on the player's left, the right of the picture
        for col, r in ((a, w), (b, w - 11)):
            d.polygon([(x - r, y - r * 1.1), (x + r, y - r * 1.1), (x + r, y + r * .35), (x, y + r * 1.35), (x - r, y + r * .35)], fill=_px(col) + (255,))
        d.rectangle([x - 5, y - w * .8, x + 5, y + w * .9], fill=_px(a) + (255,))
        if num and k.get('front_num'):
            _text(im, str(num), 'Anton-Regular.ttf', 0, .13, .075, .1, k['num'], k.get('edge'))
    return im


def shirt(k, name, num):
    out = Image.new('RGBA', (TW * 2, TH))
    out.paste(_side(k, False, name, num), (0, 0))
    out.paste(_side(k, True, name, num), (TW, 0))
    return out.convert('RGB')


def shorts_number(k, num):
    im = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    if num:
        f = font('Anton-Regular.ttf', 200)
        ImageDraw.Draw(im).text((128, 128), str(num), font=f, fill=_px(k['num']) + (255,), anchor='mm')
    return im


def loose(k, name, num, wide=1.04, tall=.80, px=1000):
    """The back of a shirt held up by the shoulders, as a picture with see-through edge: wide x tall metres, for Stage.sheet."""
    k = KITS[k] if isinstance(k, str) else k; w, h = int(wide * px), int(tall * px); S = lambda x, y: (w / 2 + x * px, y * px); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for q in (-1, 1):
        d.polygon([S(q * .21, .015), S(q * .50, .10), S(q * .47, .33), S(q * .25, .27)], fill=_px(k['shirt'], .90) + (255,)); d.polygon([S(q * .455, .087), S(q * .50, .10), S(q * .47, .33), S(q * .425, .317)], fill=_px(k['cuff']) + (255,))
    body = Image.new('L', (w, h), 0); ImageDraw.Draw(body).polygon([S(-.085, 0), S(-.22, .02), S(-.265, .27), S(-.27, .78), S(.27, .78), S(.265, .27), S(.22, .02), S(.085, 0)], fill=255)
    art = _side(k, True, name, num).resize((int(MW * px), int(MH * px)), Image.LANCZOS); pic = Image.new('RGBA', (w, h), _px(k['shirt']) + (255,)); low = art.crop((0, art.height - 40, art.width, art.height - 20)).resize((art.width, h), Image.LANCZOS); x0 = (w - art.width) // 2; pic.paste(low, (x0, 0)); pic.paste(art, (x0, int(.03 * px)))
    im.paste(pic, (0, 0), body); d.ellipse([*S(-.085, -.045), *S(.085, .035)], fill=(0, 0, 0, 0)); d.arc([*S(-.092, -.052), *S(.092, .042)], 0, 180, fill=_px(k.get('yoke', k['collar'])) + (255,), width=16); return im
