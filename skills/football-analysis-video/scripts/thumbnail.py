"""Thumbnails and covers: the idea marked on the pitch, one big face, one to three words. Made last, when the video is finished.

Each idea becomes two things: a quick 2D reference picture, and a prompt that turns it into the finished thumbnail in an image model such as Google Nano Banana.

match.json (a list makes options 1, 2, 3 to test against each other; one object makes one):
  "thumbnail": {"long": [{"part": 7, "at": 10.5, "lines": ["1 v 2"], "player": "mazraoui", "mood": "worried"}, ...], "short": {...}}
`feed` falls back to `short`. `part` and `at` are the numbers `still` takes. Everything else is optional:
  mood     shocked (default), worried, angry, happy
  rings    players to circle            arrows  [["rice", "tzolis"], [[88, 5], [99, 15]]]
  zone     corners in metres            photo   a cut-out PNG in the match folder instead of the drawn face
  scene    one sentence for the prompt: what the picture says, in plain words
  render   true makes the finished picture here, in 3D with Blender (about a minute each), instead of only the reference
  score    true shows the result        kicker  a small line above the words
Without rings, arrows and zone it reuses what the scene marks at that moment. Without "thumbnail" it picks freeze-frames itself.
"""
import copy, importlib.util, json, math, os, shutil, subprocess, sys
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
from config import CFG, FEED, MATCH_DIR, TOPIC, VERT, say
from engine import *
from engine import _towards
from hud import badge, fit, put_text
from timeline import RED, WHITE, YEL

MOODS = ('shocked', 'worried', 'angry', 'happy')
INK = (18, 20, 28)


# ------------------------------------------------------------------ what to show
def marks_at(sc, st):
    """What the scene itself points at: highlighted players, arrows, zones."""
    on = [o for o in sc.ov if o['t0'] <= st <= o['t1']]
    rings = [p for a, b, p in sc.highlights if a <= st <= b]
    rings += [o['p'] for o in on if o['type'] in ('ring', 'eye') and isinstance(o['p'], str)]
    arrows = [o for o in on if o['type'] == 'arrow']
    zones = [o for o in on if o['type'] == 'zone']
    return list(dict.fromkeys(rings))[:3], arrows[-1:], zones[-1:]


def automatic(parts):
    """Up to three moments the video freezes on or marks, for when match.json has no "thumbnail"."""
    found = []
    for i, p in enumerate(parts):
        sc = p.sc
        if not sc.show_players or getattr(sc, 'diagram', False):
            continue
        times = [(o['t0'] + o['t1']) / 2 for o in sc.hud if o['type'] == 'freeze'] or [o['t0'] + 1.0 for o in sc.ov if o['type'] == 'zone']
        best = None
        for st in times:
            rings, arrows, zones = marks_at(sc, st)
            tags = [o for o in sc.ov if o['type'] in ('tag', 'pulse_tag') and o['t0'] <= st <= o['t1'] and len(o['text'].split()) <= 4]
            for o in tags:   # the face must belong to the player the words are about
                who = o['p'] if isinstance(o['p'], str) else None
                rank = 4 * bool(who) + (len(o['text'].split()) <= 3) + bool(arrows) + bool(rings)
                if (who or rings) and (best is None or rank > best[0]):
                    best = (rank, i, st, o['text'], who or rings[0])
        if best:
            found.append(best)
    found.sort(key=lambda b: -b[0])
    out = []
    for _, i, st, words, pid in found:
        if words not in [' '.join(o['lines']) for o in out]:
            out.append({'part': i, 'at': st, 'lines': split(words), 'player': pid})
    return out[:3]


def split(words):
    ws = words.split()
    return [words] if len(ws) < 3 or len(words) <= 11 else [' '.join(ws[:(len(ws) + 1) // 2]), ' '.join(ws[(len(ws) + 1) // 2:])]


def specs(kind, parts):
    t = CFG.get('thumbnail', {})
    s = t.get(kind) or (t.get('short') if kind == 'feed' else None)
    if not s:
        s = automatic(parts)
        if not s:
            raise SystemExit(f'match.json has no "thumbnail" for {kind} and no scene has a marked freeze-frame to use. See references/publishing.md')
        print(f'note: no "thumbnail" for {kind} in match.json, so these moments were picked automatically. Choose better words if you can.')
    s = s if isinstance(s, list) else [s]
    for o in s:
        n = len(' '.join(o['lines']).split())
        if n > 4:
            print(f'warning: {n} words on a thumbnail; popular ones use one to three')
        if o.get('mood', 'shocked') not in MOODS:
            raise SystemExit(f'thumbnail mood "{o["mood"]}": use one of {", ".join(MOODS)}')
        if o.get('player') and o['player'] not in PLAYERS:
            raise SystemExit(f'thumbnail player "{o["player"]}" is not in match.json')
        if not 0 <= o['part'] < len(parts):
            raise SystemExit(f"thumbnail part {o['part']} does not exist; `list` shows the parts")
    return s


# ------------------------------------------------------------------ the pitch
def aim(points, box):
    """The closest camera that keeps every point inside `box` of the picture."""
    x0, y0, x1, y1 = box
    cx = (min(p[0] for p in points) + max(p[0] for p in points)) / 2
    cy = (min(p[1] for p in points) + max(p[1] for p in points)) / 2
    for dist in range(20, 90):
        tx, ty = cx, cy
        for _ in range(12):
            cam = Camera(tx, ty, dist, dist * 0.62, 36, 0)
            xy = [cam.project(x, y, z)[:2] for x, y in points for z in (0, 2.3)]
            l, r = min(p[0] for p in xy), max(p[0] for p in xy)
            t, b = min(p[1] for p in xy), max(p[1] for p in xy)
            k = cam.scale_at(cx, cy)
            tx += ((l + r) / 2 - (x0 + x1) / 2) / k
            ty += ((t + b) / 2 - (y0 + y1) / 2) / (k * 0.55)
        if l >= x0 - 4 and r <= x1 + 4 and t >= y0 - 4 and b <= y1 + 4:
            break
    cam._ty, cam._d = ty, dist
    return cam


def moment(p, s):
    """The scene at that second and what to mark in it."""
    st, sc = s['at'], copy.copy(p.sc)
    t = sc.play_t(st)
    P = lambda q: tuple(sc.ppos(q, t)) if isinstance(q, str) else tuple(q)
    rings, arrows, zones = marks_at(p.sc, st)
    if 'rings' in s:
        rings = s['rings']
    if s.get('player') in sc.tracks:
        rings = [s['player']] + [q for q in rings if q != s['player']]
        if 'arrows' not in s:   # an arrow on the far side belongs to another idea
            arrows = [a for a in arrows if all(math.dist(P(q), P(s['player'])) < 25 for q in ([a['a'], a['b']] if 'a' in a else a['pts'][::8]))]
    big = dict(t0=st - 60, t1=st + 60, grow=0.1, w=0.8, head=2.0, glow=False)
    if 'arrows' in s:
        ends = [(P(a), P(b)) for a, b in s['arrows']]
        arrows = []
        for a, b in ends:   # start and stop short of the players, so the arrow doesn't run through them
            n = math.dist(a, b) or 1
            cut = min(1.8 / n, 0.3)
            arrows.append(dict(type='arrow', a=[a[0] + (b[0] - a[0]) * cut, a[1] + (b[1] - a[1]) * cut], b=[b[0] - (b[0] - a[0]) * cut, b[1] - (b[1] - a[1]) * cut]))
    if not s.get('zone'):   # the scene's own zone only when nothing else is marked
        zones = zones if 'zone' not in s and not rings else []
    if 'zone' in s:
        zones = [dict(type='zone', poly=s['zone'])] if s['zone'] else []
    return sc, t, P, rings, arrows, zones, big


def pitch(p, s, box):
    from film import renderer
    st = s['at']
    sc, t, P, rings, arrows, zones, big = moment(p, s)
    star = s.get('player')
    sc.ov = [{**z, 'fill': 120, 'col': RED, 'pulse': False, **{k: big[k] for k in ('t0', 't1')}} for z in zones]
    sc.ov += [dict(type='ring', p=q, r=1.9, fill=215, col=RED if q == star else YEL, t0=big['t0'], t1=big['t1']) for q in rings]
    sc.ov += [{**a, **big, 'col': WHITE, 'dashed': False} for a in arrows]
    sc.hud, sc.dim, sc.labels, sc.highlights = [], [], 'none', []
    ends = [P(a[k]) for a in arrows for k in ('a', 'b') if k in a] + [tuple(q) for a in arrows for q in (a.get('pts') or [])[::8]]
    points = [P(q) for q in rings] + ends + ([tuple(q) for q in zones[0]['poly']] if zones else [])
    cam = aim(points or [sc.ball_pos(t)[:2]], box)
    sc.camera = lambda _st: cam
    img, _, _ = renderer().frame(sc, st)
    img = ImageEnhance.Color(img.convert('RGB')).enhance(1.35)
    return ImageEnhance.Contrast(ImageEnhance.Brightness(img).enhance(1.12)).enhance(1.08).convert('RGBA')


# ------------------------------------------------------------------ the face
def curvy(pts, n=8):
    """A closed smooth curve through the points."""
    out, m = [], len(pts)
    for i in range(m):
        p0, p1, p2, p3 = (pts[(i + k) % m] for k in (-1, 0, 1, 2))
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out


def bust(pid, height, mood):
    """Head and shoulders in the player's own kit, drawn large, with a white edge."""
    tkey, num, _, sk, hr, style = PLAYERS[pid]
    k, skin, hair = TEAM[tkey], SKINS[sk], HAIRS[hr]
    shade, dark = _towards(skin, (90, 30, 20), 0.22), _towards(skin, (30, 10, 10), 0.6)
    im = Image.new('RGBA', (1000, 1040), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = 13
    # shirt: sleeves, body, collar, number
    d.polygon([(330, 690), (170, 740), (75, 830), (30, 1060), (970, 1060), (925, 830), (830, 740), (670, 690)], fill=k['sleeve'], outline=INK, width=w)
    d.polygon([(345, 690), (215, 745), (235, 1060), (765, 1060), (785, 745), (655, 690)], fill=k['shirt'], outline=INK, width=8)
    if k['trim']:
        for a, b in (((335, 704), (165, 760)), ((665, 704), (835, 760))):
            d.line([a, b], fill=k['trim'], width=20)
    d.polygon([(395, 560), (605, 560), (625, 700), (500, 780), (375, 700)], fill=shade, outline=INK, width=w)
    d.line([(365, 695), (500, 800), (635, 695)], fill=k['trim'] or k['sleeve'], width=26, joint='curve')
    put_text(d, (500, 945), str(num), font(ANTON, 230), k['num'], 'mm', 6, _towards(k['shirt'], (0, 0, 0), 0.5))
    # head
    for x in (262, 738):
        d.ellipse([x - 42, 330, x + 42, 450], fill=shade, outline=INK, width=w)
    jaw = [(500 + 228 * math.copysign(abs(math.cos(a)) ** 0.82, math.cos(a)), 375 + (262 if math.sin(a) > 0 else 250) * math.copysign(abs(math.sin(a)) ** 0.9, math.sin(a)))
           for a in (math.tau * i / 90 for i in range(90))]
    d.polygon(jaw, fill=skin, outline=INK, width=w)
    cheek = Image.new('L', im.size, 0)
    ImageDraw.Draw(cheek).polygon(jaw, fill=255)
    cut = Image.new('L', im.size, 255)
    ImageDraw.Draw(cut).ellipse([210, 60, 665, 650], fill=0)
    side = Image.new('RGBA', im.size, shade + (255,))
    side.putalpha(ImageChops.multiply(cheek, cut).filter(ImageFilter.MinFilter(9)))
    im.alpha_composite(side)
    d = ImageDraw.Draw(im)
    # hair
    if style == 1:      # cropped close
        d.polygon(curvy([(272, 345), (278, 225), (350, 138), (500, 110), (650, 138), (722, 225), (728, 345), (690, 250), (600, 208), (500, 200), (400, 208), (310, 250)]), fill=hair, outline=INK, width=9)
    elif style == 2:    # long
        for x in (232, 768):
            d.rounded_rectangle([x - 48, 200, x + 48, 560], radius=44, fill=hair, outline=INK, width=w)
        d.polygon(curvy([(235, 360), (235, 210), (330, 100), (500, 62), (670, 100), (765, 210), (765, 360), (690, 265), (560, 200), (420, 235), (310, 290)]), fill=hair, outline=INK, width=w)
    else:
        d.polygon(curvy([(258, 352), (240, 225), (292, 125), (380, 92), (430, 45), (520, 72), (610, 48), (690, 118), (754, 215), (742, 352), (712, 268), (610, 222), (500, 214), (395, 236), (300, 262)]), fill=hair, outline=INK, width=w)
    # eyes and brows
    big = {'shocked': 62, 'worried': 50, 'angry': 40, 'happy': 46}[mood]
    for s_, x in ((-1, 402), (1, 598)):
        d.ellipse([x - 58, 380 - big, x + 58, 380 + big], fill=(255, 255, 255), outline=INK, width=9)
        d.ellipse([x - 40, 358, x + 6, 404], fill=(24, 22, 26))      # looking at the pitch, to the left
        d.ellipse([x - 32, 364, x - 18, 378], fill=(255, 255, 255))
        inner, outer = {'shocked': (272, 284), 'worried': (268, 318), 'angry': (352, 290), 'happy': (302, 306)}[mood]
        if mood == 'angry':
            d.polygon([(x - s_ * 66, 330), (x + s_ * 66, 300), (x + s_ * 66, 338), (x - s_ * 66, 376)], fill=skin)
        d.line([(x - s_ * 62, inner), (x, (inner + outer) / 2 - 12), (x + s_ * 72, outer)], fill=_towards(hair, (0, 0, 0), 0.35), width=30, joint='curve')
    d.line([(498, 400), (474, 470), (512, 478)], fill=dark, width=11, joint='curve')
    # mouth
    if mood == 'shocked':
        d.ellipse([432, 505, 568, 622], fill=(70, 12, 18), outline=INK, width=10)
        d.chord([452, 512, 548, 556], 180, 360, fill=(255, 255, 255))
        d.chord([456, 572, 544, 640], 180, 360, fill=(214, 86, 92))
    elif mood == 'angry':
        d.rounded_rectangle([402, 520, 598, 592], radius=28, fill=(255, 255, 255), outline=INK, width=10)
        for x in range(436, 590, 33):
            d.line([(x, 524), (x, 588)], fill=(150, 150, 160), width=5)
        d.line([(404, 556), (596, 556)], fill=(150, 150, 160), width=5)
    elif mood == 'happy':
        d.chord([385, 420, 615, 625], 15, 165, fill=(255, 255, 255), outline=INK, width=10)
    else:
        d.arc([410, 540, 590, 660], 200, 340, fill=INK, width=15)
        d.polygon([(700, 190), (724, 246), (700, 268), (676, 246)], fill=(130, 215, 255), outline=INK, width=6)   # sweat
    return edged(im.resize((height * 1000 // 1040, height), Image.LANCZOS))


def edged(im):
    """White edge and a soft shadow: lifts the face off the pitch at any size."""
    pad = 26
    a = Image.new('L', (im.width + 2 * pad, im.height + pad), 0)
    a.paste(im.getchannel('A'), (pad, pad))
    half = a.resize((a.width // 2, a.height // 2))
    edge = half.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1)).resize(a.size, Image.BILINEAR)
    out = Image.new('RGBA', a.size, (0, 0, 0, 255))
    out.putalpha(half.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(9)).resize(a.size, Image.BILINEAR).point(lambda v: int(v * 0.6)))
    white = Image.new('RGBA', a.size, (255, 255, 255, 255))
    white.putalpha(edge)
    out.alpha_composite(white)
    out.alpha_composite(im, (pad, pad))
    return out


def face(s, height):
    if s.get('photo'):
        path = os.path.join(MATCH_DIR, s['photo'])
        if not os.path.isfile(path):
            raise SystemExit(f'thumbnail photo {s["photo"]} is not in the match folder')
        im = Image.open(path).convert('RGBA')
        if im.getchannel('A').getextrema()[0] == 255:
            raise SystemExit(f'{s["photo"]} has no transparent background; cut the person out first and save it as PNG')
        im = im.crop(im.getbbox())
        return edged(im.resize((int(im.width * height / im.height), height), Image.LANCZOS))
    return bust(s['player'], height, s.get('mood', 'shocked')) if s.get('player') else None


# ------------------------------------------------------------------ the words
def label(lines, width, size):
    """Slanted boxes: white on dark, and the last line black on yellow."""
    fonts = [fit(ANTON, size, line, width - 90) for line in lines]
    rows = []
    for i, (line, f) in enumerate(zip(lines, fonts)):
        last = i == len(lines) - 1
        l, t, r, b = f.getbbox(say(line))
        pad = int(f.size * 0.17)
        box = Image.new('RGBA', (r - l + 2 * pad + 40, b - t + 2 * pad), (0, 0, 0, 0))
        d = ImageDraw.Draw(box)
        d.polygon([(26, 0), (box.width, 0), (box.width - 26, box.height), (0, box.height)], fill=(255, 218, 0) if last else INK)
        d.text((pad + 20 - l, pad - t), say(line), font=f, fill=INK if last else (255, 255, 255))
        rows.append(box)
    out = Image.new('RGBA', (max(b.width for b in rows) + 30, sum(b.height for b in rows) + 30), (0, 0, 0, 0))
    y = 0
    for i, b in enumerate(rows):
        out.alpha_composite(b, ((out.width - b.width) // 2 if VERT else 0, y))
        y += b.height
    shadow = Image.new('RGBA', out.size, (0, 0, 0, 255))
    shadow.putalpha(out.getchannel('A').filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.55)))
    base = Image.new('RGBA', out.size, (0, 0, 0, 0))
    base.alpha_composite(shadow.crop((0, 0, out.width - 10, out.height - 10)), (10, 10))
    base.alpha_composite(out)
    return base.rotate(2.2, resample=Image.BICUBIC, expand=True)


# ------------------------------------------------------------------ the 3D picture
def blender():
    """How to run thumbnail3d.py here, or None: the bpy package first, then an installed Blender."""
    if importlib.util.find_spec('bpy'):
        return [sys.executable]
    exe = os.environ.get('BLENDER') or shutil.which('blender')
    return [exe, '-b', '--factory-startup', '-P'] if exe else None


def draw3d(p, s, run, job):
    """The same idea with 3D players in a 3D stadium."""
    sc, t, P, rings, arrows, zones, _ = moment(p, s)
    star, n = s.get('player'), len(s['lines'])
    def look(pid):
        team, num, name, skin, hair, style = PLAYERS[pid]
        k = TEAM[team]
        return dict(name=pid, number=num, skin=SKINS[skin], hair=HAIRS[hair], style=style, **{q: k[q] for q in ('shirt', 'sleeve', 'shorts', 'socks', 'num', 'trim')})
    people = []
    for pid in sc.tracks:
        (x, y), (x1, y1) = P(pid), sc.ppos(pid, t + 0.25)
        fast = math.dist((x, y), (x1, y1)) > 0.25
        # half turned to the camera, so that faces and numbers can be seen
        turn = math.atan2(y1 - y, x1 - x) if fast else 0
        turn = 0.75 * math.cos(turn) if fast else (0.45 if PLAYERS[pid][0].startswith('home') else -0.45)
        people.append(dict(look(pid), x=x, y=y, turn=turn, pose='run' if fast else 'stand', star=pid == star))
    lines = []
    for a in arrows:
        pts = [tuple(q) for q in a['pts']] if a.get('pts') else [P(a['a']), P(a['b'])]
        lines.append(dict(pts=pts, col=WHITE))
    points = [P(q) for q in rings] + [q for a in lines for q in (a['pts'][0], a['pts'][-1])] + ([tuple(q) for q in zones[0]['poly']] if zones else [])
    if VERT:
        mid = 700 if FEED else 1010
        tall = 230 + 150 * (n - 1)
        box, text = (150, 260 if FEED else 520, W - 150, mid - tall - 40), (110, mid - tall, W - 110, mid)
        hero = dict(x=W * 0.5, y_top=mid + 50, height=(H - mid - 40) * 1.02)
    else:
        tall = 300 if n == 1 else 450
        box, text = (110, 215, 1000 if s.get('mood', 'shocked') == 'shocked' else 1130, H - tall - 120), (70, H - tall - 80, 1040, H - 80)
        hero = dict(x=1530, y_top=70, height=1010)
    col = team_col(PLAYERS[star][0]) if star else HOME_COL
    path = os.path.abspath(job)
    spec = dict(out=path + '.png', size=[W, H], font=os.path.abspath(font(ANTON, 20).path), home=HOME_COL, away=AWAY_COL, players=people, lines=[say(q) for q in s['lines']],
                rings=[dict(x=P(q)[0], y=P(q)[1], col=RED if q == star else YEL) for q in rings], arrows=lines, zones=[dict(poly=z['poly'], col=RED) for z in zones],
                points=points or [sc.ball_pos(t)[:2]], box=box, text_box=text, ball=sc.ball_pos(t)[:2], rim=_towards(col, (255, 255, 255), 0.35),
                hero=dict(look(star), mood=s.get('mood', 'shocked'), **hero) if star else None, samples=s.get('samples', 24))
    for k in ('tilt', 'yaw', 'player_scale'):
        if k in s:
            spec[k] = s[k]
    with open(path + '.json', 'w', encoding='utf-8') as fh:
        json.dump(spec, fh)
    done = subprocess.run(run + [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'thumbnail3d.py')] + (['--'] if len(run) > 1 else []) + [path + '.json'], capture_output=True, text=True)
    if not os.path.isfile(spec['out']):
        raise SystemExit('the 3D thumbnail failed:\n' + (done.stderr or done.stdout)[-1500:])
    with Image.open(spec['out']) as im:
        img = im.convert('RGB').resize((W, H), Image.LANCZOS)
    os.remove(spec['out']); os.remove(path + '.json')
    # light spills over from bright things, as in a real camera
    small = img.resize((W // 4, H // 4), Image.BILINEAR)
    glow = small.point(lambda v: max(0, v - 225) * 6).filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR)
    img = ImageChops.screen(img, glow.point(lambda v: int(v * 0.35)))
    return ImageEnhance.Contrast(ImageEnhance.Color(img).enhance(1.12)).enhance(1.06).convert('RGBA')


def draw(p, s):
    words = label(s['lines'], 940 if VERT else 1120, 250 if len(s['lines']) == 1 else 190)
    if VERT:   # profile grids cut a 9:16 cover to its middle 3:4, so everything that matters stays inside it
        mid = (640 if FEED else 1000) + 40 * (len(s['lines']) - 1)
        img = pitch(p, s, (130, 210 if FEED else 440, W - 130, mid - words.height // 2 - 60))
    else:
        img = pitch(p, s, (110, 190, 1130, H - words.height - 70))
    col = team_col(PLAYERS[s['player']][0]) if s.get('player') else HOME_COL
    panel = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(panel)
    edge = [(0, mid + 60), (W, mid - 40), (W, H), (0, H)] if VERT else [(1500, 0), (W, 0), (W, H), (1330, H)]
    d.polygon(edge, fill=col)
    for i in range(1, 9):   # rays, so the colour doesn't look flat
        ox, oy = (W / 2, mid + 420) if VERT else (1640, 520)
        a = math.tau * i / 8
        d.polygon([(ox, oy), (ox + 2200 * math.cos(a), oy + 2200 * math.sin(a)), (ox + 2200 * math.cos(a + 0.36), oy + 2200 * math.sin(a + 0.36))], fill=_towards(col, (255, 255, 255), 0.16))
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).polygon(edge, fill=255)
    panel.putalpha(mask)
    img.alpha_composite(panel)
    ImageDraw.Draw(img).line(edge[:2] if VERT else [edge[0], edge[3]], fill=(255, 255, 255), width=16)
    f = face(s, (H - mid - 110) if VERT else 960)
    if f:
        img.alpha_composite(f, ((W - f.width) // 2, H - f.height) if VERT else (min(1560 - f.width // 2, W - f.width + 90), H - f.height))
    if VERT:
        x, y = (W - words.width) // 2, mid - words.height // 2 - 20
    else:
        x, y = 50, H - words.height - 24
    img.alpha_composite(words, (x, y))
    d = ImageDraw.Draw(img)
    if s.get('kicker'):
        put_text(d, (W / 2 if VERT else 70, y - 34), s['kicker'], fit(BCB, 64, s['kicker'], 900), (255, 255, 255), 'mm' if VERT else 'lm', 6)
    if s.get('score') and not TOPIC:      # no badges: an image model turns them into club crests
        clubs(img, s)
    return img.convert('RGB')


def clubs(img, s):
    """The two club badges, or the result with "score": true."""
    d = ImageDraw.Draw(img)
    r, cy = 66, (110 if FEED else 330) if VERT else 100
    cx = (W / 2 - 80) if VERT else 110
    if s.get('score'):
        cx = W / 2 - 170 if VERT else 110
        d.rounded_rectangle([cx, cy - 58, cx + 340, cy + 58], radius=20, fill=INK)
        put_text(d, (cx + 170, cy), '{} - {}'.format(*CFG['score']), font(ANTON, 88), (255, 255, 255), 'mm')
        badge(d, cx + 340, cy, r, 'away')
    else:
        badge(d, cx + 124, cy, r, 'away')
    badge(d, cx, cy, r, 'home')


FEELING = {'shocked': 'eyes wide open, eyebrows up, mouth open in disbelief', 'worried': 'brows drawn together, eyes turned to the side towards the action, lips pressed, a bead of sweat on the temple',
           'angry': 'brows low, teeth clenched, eyes fixed on the action', 'happy': 'a confident half smile, chin up, eyes on the action'}
SKIN = ('light', 'light tan', 'tan', 'brown', 'dark brown', 'light')
HAIR = ('short', 'cropped very close to the head', 'long, down to the neck')
COLOUR = {'white': (250, 250, 250), 'black': (20, 20, 24), 'grey': (130, 130, 135), 'red': (215, 25, 35), 'deep red': (165, 18, 45), 'royal blue': (20, 60, 185), 'navy': (18, 26, 70), 'sky blue': (110, 180, 230),
          'green': (20, 130, 60), 'yellow': (245, 215, 30), 'orange': (240, 120, 30), 'purple': (100, 50, 170), 'pink': (240, 120, 170), 'claret': (110, 20, 50)}


def called(c):
    return min(COLOUR, key=lambda k: math.dist(COLOUR[k], c[:3])) + ' (#%02x%02x%02x)' % tuple(c[:3])


def prompt(s, kind):
    """What to paste into the image model together with the reference picture. The big player is described by kit, number and build, never by name: a picture of a real person's face needs that person's permission."""
    team, num, _, skin, hair, style = PLAYERS[s['player']] if s.get('player') else (None,) * 6
    shape = {'short': '9:16 vertical', 'feed': '4:5 vertical', 'square': '1:1 square'}.get(kind, '16:9 horizontal')
    words, rings, arrows = s['lines'], s.get('rings', []), s.get('arrows', [])
    out = [f'Create a premium YouTube thumbnail for a football tactics video, {shape}.',
           'Image 1 is my layout sketch. Take from it only the composition: where the big player, the pitch, the small players, the marks and the words are. Do not copy its drawing style; everything must look like a polished 3D render with real materials and stadium light.']
    if s.get('scene'):
        out.append(f'The idea of the picture: {s["scene"]}')
    if team:
        k = TEAM[team]
        strip = ' and trim in ' + called(k['trim']) if k['trim'] else ''
        out.append(f'Main subject, {"in the lower half" if VERT else "at the right edge"}, chest up and nearly as tall as {"that half" if VERT else "the picture"}: an invented footballer who does not look like any real person, in a stylised, slightly exaggerated 3D look with detailed skin and fabric. '
                   f'{SKIN[skin].capitalize()} skin, {HAIR[style]} hair, athletic build, {called(k["shirt"])} shirt{strip}, number "{num}" in {called(k["num"])} on the chest. '
                   f'Expression: {FEELING[s.get("mood", "shocked")]}. He looks {"up at" if VERT else "to the left, at"} the action. A clean bright rim light separates him from the background.')
    sides = {q.split('_')[0] for q in ([PLAYERS[p][0] for p in rings] + ([team] if team else []))} or {'home', 'away'}
    small = ' and '.join(f'{called(TEAM[q]["shirt"])} shirts' for q in sorted(sides, reverse=True))
    marks = [f'a glowing {"red" if p == s.get("player") else "yellow"} ring on the grass under number {PLAYERS[p][1]} in the {called(TEAM[PLAYERS[p][0]]["shirt"]).split(" (")[0]} shirt' for p in dict.fromkeys(([s['player']] if s.get('player') and rings else []) + rings)]
    if arrows:
        marks.append(f'{"one thick white arrow" if len(arrows) == 1 else f"{len(arrows)} thick white arrows"} lying on the grass, exactly where the sketch has {"it" if len(arrows) == 1 else "them"}')
    if s.get('zone'):
        marks.append('one glowing red area on the grass, where the sketch has it')
    out.append(f'Behind him: a real-size football pitch at night seen from high in the stand, striped green grass, white lines, small 3D players in {small} at the same places as in the sketch, a full stand out of focus, floodlight haze.'
               + (' Marks: ' + '; '.join(marks) + '.' if marks else ''))
    look = ' on the first line in white on a near-black box, and '.join(f'"{w}"' for w in words) if len(words) == 2 else ' / '.join(f'"{w}"' for w in words)
    out.append(f'Text: {look} in near-black (#12141c) on a bright yellow box (#ffda00), {"in the middle" if VERT else "bottom left"}, very large, heavy condensed sans-serif capitals like Anton, tilted up by about two degrees. Spell it exactly like this. No other text.')
    out.append(f'Camera and light: 35 mm lens look, {"the subject in the lower half" if VERT else "shallow depth of field behind the subject"}, high contrast, saturated greens, deep shadows, nothing blown out. It must be clear at the size of a postage stamp, so keep few objects and strong shapes'
               + ('.' if VERT else ', and keep the bottom right corner free of anything important, because the video length covers it.'))
    out.append('No club crests, no sponsor names, no logos, no watermark, no broadcast graphics.')
    return '\n\n'.join(out)


def make(kind, out='.'):
    """[(picture, prompt)] for one shape. The picture is the 2D reference; with "render": true it is the finished one, made in Blender."""
    from film import parts
    ps, run = parts(), blender()
    todo = specs(kind, ps)
    if not run and any(s.get('render') for s in todo):
        print('note: Blender is not here, so these are only the reference pictures. To render them: pip install bpy (Python 3.13), or install Blender from blender.org')
    made = []
    for i, s in enumerate(todo):
        if run and s.get('render') and not s.get('photo'):
            img = draw3d(ps[s['part']], s, run, os.path.join(out, f'.thumbnail3d_{kind}_{i}'))
            if not TOPIC:
                clubs(img, s)
            made.append((img.convert('RGB'), prompt(s, kind)))
        else:
            made.append((draw(ps[s['part']], s), prompt(s, kind)))
    return made
