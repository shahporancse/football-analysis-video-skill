"""Thumbnail or cover: a real tactical moment from the video, a few big words, one player and the score.

match.json:
  "thumbnail": {"long": {"part": 7, "at": 8.5, "lines": ["1 v 2", "ALL NIGHT"], "player": "white"}, "short": {...}}
`feed` falls back to `short`. `part` and `at` are the numbers `still` takes; `player` and `kicker` (small top line) are optional.
"""
from PIL import Image, ImageDraw, ImageFilter
from config import CFG, FEED, TOPIC, VERT
from engine import *
from hud import badge, fit, put_text


def spec(kind):
    t = CFG.get('thumbnail', {})
    s = t.get(kind) or (t.get('short') if kind == 'feed' else None)
    if not s:
        raise SystemExit(f'match.json has no "thumbnail" for {kind}. Add {{"part": ..., "at": ..., "lines": ["TWO TO", "FOUR WORDS"]}}; see references/publishing.md')
    if len(' '.join(s['lines']).split()) > 6:
        print('warning: more than six words; nobody reads them at thumbnail size')
    return s


def shade(size, box, alpha):
    """A soft dark area behind the words."""
    small = Image.new('L', (size[0] // 8, size[1] // 8), 0)
    ImageDraw.Draw(small).rectangle([v // 8 for v in box], fill=alpha)
    out = Image.new('RGBA', size, (6, 9, 18, 255))
    out.putalpha(small.filter(ImageFilter.GaussianBlur(24)).resize(size, Image.BILINEAR))
    return out


def figure(pid, height):
    """The player, waist up, with a white outline."""
    im = sprite_hi(pid, 'idle', 0)
    im = im.crop(im.getbbox())
    im = im.crop((0, 0, im.width, int(im.height * 0.62)))
    scale = height / im.height
    im = im.resize((int(im.width * height / im.height), height), Image.BICUBIC)
    r = max(3, round(scale * 2.4)) | 1  # the sprite is small: rounding off the pixel steps makes it look drawn at this size
    for _ in range(3):
        im = Image.merge('RGBA', [c.filter(ImageFilter.MedianFilter(r)) for c in im.split()])
    im.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(1.2)))
    pad = 14
    base = Image.new('L', (im.width + 2 * pad, height + pad), 0)
    base.paste(im.getchannel('A'), (pad, pad))
    edge = base.resize((base.width // 2, base.height // 2)).filter(ImageFilter.MaxFilter(11)).resize(base.size, Image.BILINEAR)
    out = Image.new('RGBA', base.size, (255, 255, 255, 255))
    out.putalpha(edge)
    out.alpha_composite(im, (pad, pad))
    return out


def make(kind):
    from film import Part, renderer, sources
    s = spec(kind)
    src = sources()
    if not 0 <= s['part'] < len(src):
        raise SystemExit(f"thumbnail part {s['part']} does not exist; `list` shows the parts")
    p = Part(src[s['part']])
    img, _, _ = renderer().frame(p.sc, s['at'])
    lines, pid = s['lines'], s.get('player')
    if pid and pid not in PLAYERS:
        raise SystemExit(f'thumbnail player "{pid}" is not in match.json')
    if VERT:   # profile grids cut a 9:16 cover to its middle 3:4, so everything stays inside it
        x, width, top = W / 2, W - 120, 150 if FEED else 330
        img.alpha_composite(shade((W, H), (0, top - 90, W, top + 260 * len(lines) + 40), 225))
        anchor, size = 'mm', 290
    else:
        x, width, top = 70, 1060 if pid else 1500, 150
        img.alpha_composite(shade((W, H), (-200, -200, 1150, H + 200), 235))
        anchor, size = 'lm', 280
    fonts = [fit(ANTON, size, line, width) for line in lines]
    if pid:
        floor = 165 if FEED else 375   # the score sits below this
        room = H - floor - int(top + sum(f.size * 1.24 for f in fonts)) - 20
        if VERT and room < 200:
            raise SystemExit('no room for the player under that many lines; use two lines or drop the player')
        f = figure(pid, min(room, 760) if VERT else int(H * 0.82))
        img.alpha_composite(f, (int(W / 2 - f.width / 2), H - f.height - floor) if VERT else (W - f.width - 60, H - f.height))
    d = ImageDraw.Draw(img)
    kicker = s.get('kicker', '')
    if kicker:
        put_text(d, (x, top - 60), kicker, fit(BCB, 72, kicker, width), (255, 255, 255), anchor, 5)
    y = top
    for i, line in enumerate(lines):
        f = fonts[i]
        y += f.size * 0.62
        put_text(d, (x, y), line, f, (255, 214, 0) if i == len(lines) - 1 else (255, 255, 255), anchor, 12)
        y += f.size * 0.62
    if not TOPIC:
        a, b = CFG['score']
        cy = H - 130 if not VERT else (H - 95 if FEED else H - 305)
        cx = 420 if not VERT else W / 2
        d.rounded_rectangle([cx - 330, cy - 82, cx + 330, cy + 82], radius=24, fill=(10, 12, 20), outline=(255, 255, 255), width=5)
        badge(d, cx - 235, cy, 68, 'home'); badge(d, cx + 235, cy, 68, 'away')
        put_text(d, (cx, cy), f'{a} - {b}', font(ANTON, 116), (255, 255, 255), 'mm')
    return img.convert('RGB')
