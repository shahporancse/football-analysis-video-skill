"""Two pictures drawn from real match data: where a player or team had the ball, and who passed to whom. See references/data.md.

    heat_map(sc, 0.4, sc.duration, 'h6', note='...')            a player, or a whole team with 'home' or 'away'
    pass_network(sc, 0.4, sc.duration, 'home', focus=[(t0, t1, 'h6', 'EVERYTHING GOES THROUGH HIM')])

Both read data/events.csv, attack to the right (16:9) or upwards (9:16), and print where the data comes from.
"""
import functools, math
import numpy as np
from PIL import Image, ImageDraw
from config import AWAY, FEED, HOME, VERT
from engine import *
from hud import fit, put_text
from kit import DARK, GOLD, WHITE, A
from matchdata import before_first_change, events, network, source, touches
from timeline import ease

SOFT = (170, 178, 194)
NIGHT, LINE = (13, 20, 34), (120, 134, 160)
# dark to light, so that it also reads without colour
HEAT = [(0.0, (13, 20, 34, 0)), (0.12, (84, 22, 92, 150)), (0.35, (180, 40, 82, 225)), (0.62, (242, 112, 44, 245)), (0.85, (252, 196, 60, 255)), (1.0, (255, 250, 214, 255))]
SPREAD = 4.5      # metres: how far one touch glows


class Pitch:
    """Metres to pixels: x is the way to goal, y = 0 the attackers' left."""
    def __init__(self, x, y, w, h, up):
        self.x, self.y, self.w, self.h, self.up = x, y, w, h, up
        self.k = min(w / 68, h / 105) if up else min(w / 105, h / 68)

    def __call__(self, x, y):
        return (self.x + y * self.k, self.y + (105 - x) * self.k) if self.up else (self.x + x * self.k, self.y + y * self.k)


@functools.lru_cache(maxsize=4)
def _grass(w, h, k, up):
    im = Image.new('RGBA', (w * 2, h * 2), NIGHT + (255,))
    d, p = ImageDraw.Draw(im), Pitch(0, 0, w * 2, h * 2, up)
    ln = dict(outline=LINE + (190,), width=4)

    def rect(x0, y0, x1, y1):
        (ax, ay), (bx, by) = p(x0, y0), p(x1, y1)
        d.rectangle([min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)], **ln)
    rect(0.3, 0.3, 104.7, 67.7)
    for a, b in ((0, 16.5), (88.5, 105)):
        rect(a, 13.85, b, 54.15)
    for a, b in ((0, 5.5), (99.5, 105)):
        rect(a, 24.85, b, 43.15)
    d.line([p(52.5, 0), p(52.5, 68)], fill=ln['outline'], width=4)
    ring = [p(52.5 + 9.15 * math.cos(a / 30 * math.pi), 34 + 9.15 * math.sin(a / 30 * math.pi)) for a in range(61)]
    d.line(ring, fill=ln['outline'], width=4)
    for x, s in ((11, 1), (94, -1)):
        d.line([p(x + s * 9.15 * math.cos(a / 100), 34 + 9.15 * math.sin(a / 100)) for a in range(-92, 93, 4)], fill=ln['outline'], width=4)
    return im.resize((w, h), Image.LANCZOS)


def _frame():
    """(pitch, box of the column next to it, bottom of the card)."""
    if VERT:
        h = 712 if FEED else 940
        w = int(h * 68 / 105)
        return Pitch(34, 366, w, h, True), (34 + w + 26, 366, W - 34, 366 + h)
    w = 1080
    return Pitch(50, 196, w, int(w * 68 / 105), False), (50 + w + 40, 196, W - 50, 196 + int(w * 68 / 105))


@functools.lru_cache(maxsize=8)
def glow(points, w, h, up):
    """The heat of a list of places as a picture: 1 is this player's own busiest spot."""
    p, s = Pitch(0, 0, w, h, up), 3
    gy, gx = np.mgrid[0:h // s, 0:w // s].astype('f4') * s
    heat, r = np.zeros(gx.shape, 'f4'), SPREAD * p.k
    for x, y in points:
        px, py = p(x, y)
        heat += np.exp(-((gx - px) ** 2 + (gy - py) ** 2) / (2 * r * r))
    heat /= max(1e-6, float(heat.max()))
    out = np.stack([np.interp(heat, [a for a, _ in HEAT], [c[i] for _, c in HEAT]) for i in range(4)], -1).astype('u1')
    return Image.fromarray(out, 'RGBA').resize((w, h), Image.BICUBIC)


def _stage(sc, t0, t1):
    sc.show_players, sc.labels = False, 'none'
    if not sc.ball:
        sc.kick(-1, 0, (52.5, 34), (52.5, 34))
    if not sc.cam:
        sc.cam = [(-1, 52.5, 34, 96, 52, 42, -20), (60, 52.5, 34, 90, 48, 42, 20)]
    sc.dim.append((t0 - 0.4, t1 + 0.4, 185))


def _colour(who):
    return HOME_UI if (who if who in ('home', 'away') else team_of(who)) == 'home' else AWAY_UI


def _minutes(span, rows):
    last = max((r['minute'] for r in rows), default=90)
    return f"MINUTES {int(max(0, span[0])) + 1}-{math.ceil(min(span[1], last))}" if span else 'WHOLE MATCH'


def _write(d, box, y, text, size, col=WHITE, name=ANTON, gap=1.24):
    """One or more lines in the column; returns where the next one starts."""
    for line in text if isinstance(text, list) else [text]:
        put_text(d, (box[0], y), line, fit(name, size, line, box[2] - box[0]), tuple(col) + (255,), 'la', 0)
        y += size * gap
    return y


def _wrap(text, f, width):
    out = ['']
    for w in text.split():
        if out[-1] and f.getlength(out[-1] + ' ' + w) > width:
            out.append('')
        out[-1] = (out[-1] + ' ' + w).strip()
    return out


def _way(d, p):
    """Which way they attack: under the pitch in 16:9, along its side in 9:16 there is no room, so at its foot."""
    x, y = (p.x + 14, p.y + p.h - 44) if p.up else (p.x + 16, p.y + p.k * 68 - 44)
    put_text(d, (x, y), 'ATTACK UP' if p.up else 'ATTACK >', font(BCB, 28), SOFT + (255,), 'la', 3)


def _card(img, a, paint):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    paint(lay, ImageDraw.Draw(lay))
    if a < 1:
        lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    img.alpha_composite(lay)


def _base(lay, d, p, box):
    d.rounded_rectangle([p.x - 14, p.y - 14, box[2] + 14, box[3] + 14], radius=20, fill=DARK + (244,))
    lay.alpha_composite(_grass(int(p.w), int(p.h) if p.up else int(p.k * 68), p.k, p.up), (int(p.x), int(p.y)))


def heat_map(sc, t0, t1, who, minutes=None, title=None, note=None, grow=1.8):
    """Where a player ('h6') or a team ('home', 'away') had the ball. minutes=(0, 45) shows a part of the match; note is the one thing to see."""
    rows, team = events(), who in ('home', 'away')
    pts = tuple(touches(who, minutes, rows))
    if len(pts) < 5:
        raise ValueError(f'heat_map: only {len(pts)} touches for {who}. Too few to draw; say the number instead')
    p, box = _frame()
    name = (HOME if who == 'home' else AWAY)['short'] if team else PLAYERS[who][2]
    thirds = [sum(a <= x < b for x, _ in pts) / len(pts) for a, b in ((-9, 35), (35, 70), (70, 999))]
    from_where = source().get('note', '')
    _stage(sc, t0, t1)

    def draw(img, st, o):
        k = ease((st - t0) / grow)

        def paint(lay, d):
            _base(lay, d, p, box)
            seen = glow(pts, int(p.w), int(p.h) if p.up else int(p.k * 68), p.up)
            lay.alpha_composite(Image.composite(seen, Image.new('RGBA', seen.size, (0, 0, 0, 0)), seen.getchannel('A').point(lambda v: int(v * k))), (int(p.x), int(p.y)))
            _way(d, p)
            y = _write(d, box, box[1] + 4, name, 62 if VERT else 72, _colour(who))
            y = _write(d, box, y, title or ('WHERE THEY HAD THE BALL' if team else 'WHERE HE HAD THE BALL'), 34, WHITE, BCB)
            y = _write(d, box, y, _minutes(minutes, rows), 28, SOFT, BCB) + 26
            put_text(d, (box[0], y), f'{round(len(pts) * k)}', font(ANTON, 104), GOLD + (255,), 'la')
            y = _write(d, box, y + 128, 'TOUCHES', 32, WHITE, BCB) + 24
            for label, v in (('FINAL THIRD', thirds[2]), ('MIDDLE', thirds[1]), ('OWN THIRD', thirds[0])):
                put_text(d, (box[0], y), label, font(BCB, 30), WHITE + (255,), 'la')
                put_text(d, (box[2], y), f'{v:.0%}', font(ANTON, 32), WHITE + (255,), 'ra')
                d.rounded_rectangle([box[0], y + 42, box[2], y + 54], radius=6, fill=(255, 255, 255, 34))
                d.rounded_rectangle([box[0], y + 42, box[0] + max(12, (box[2] - box[0]) * v * k), y + 54], radius=6, fill=_colour(who) + (255,))
                y += 80
            if note:
                for line in _wrap(note, font(BCB, 34), box[2] - box[0])[:4]:
                    y = _write(d, box, y + 2, line, 34, GOLD, BCB, 1.12)
            put_text(d, (box[2], box[3] - 4), from_where, fit(BCB, 24, from_where, box[2] - box[0]), SOFT + (255,), 'rd')
        _card(img, A(st, t0, t1), paint)

    sc.addh(type='custom', t0=t0, t1=t1, fn=draw)
    return len(pts)


def _apart(places, least, rounds=60):
    """Moves discs that lie on top of each other apart, as little as needed."""
    q = {k: list(v) for k, v in places.items()}
    for _ in range(rounds):
        moved = False
        for a in q:
            for b in q:
                if a >= b:
                    continue
                dx, dy = q[b][0] - q[a][0], q[b][1] - q[a][1]
                gap = math.hypot(dx, dy) or 1e-3
                if gap < least:
                    s = (least - gap) / 2 / gap
                    q[a][0] -= dx * s; q[a][1] -= dy * s; q[b][0] += dx * s; q[b][1] += dy * s
                    moved = True
        if not moved:
            break
    return q


def _free(q, spot, size, half):
    """Where the name goes: under the disc, or above it when another disc is in the way below."""
    (x, y), r = spot[q], size[q]

    def hidden(y0, y1):
        return sum(max(0, min(y1, b + size[o]) - max(y0, b - size[o])) for o, (a, b) in spot.items() if o != q and abs(a - x) < half + size[o])
    return (y + r + 3, 'ma') if hidden(y + r, y + r + 30) <= hidden(y - r - 30, y - r) else (y - r - 5, 'md')


def pass_network(sc, t0, t1, team, minutes=None, least=3, focus=(), title='WHO PASSED TO WHOM', grow=2.6):
    """The eleven at their average positions, joined by a line for every pair with at least `least` completed passes: thicker means more.

    minutes  defaults to kick-off until the first substitution, because after that the average mixes two players
    focus    [(from, to, player or (player, player), text), ...] in scene time: lights one man or one pair while the voice talks about it
    """
    rows = events()
    minutes = minutes or before_first_change(team, rows)
    at, pairs = network(team, minutes, rows)
    at = dict(sorted(at.items(), key=lambda k: -k[1][2])[:11])
    strong = {k: n for k, n in pairs.items() if n >= least and k[0] in at and k[1] in at}
    if len(at) < 7 or not strong:
        raise ValueError(f'pass_network: {sum(pairs.values())} passes between {len(at)} players in {minutes}. Too few to draw')
    p, box = _frame()
    big, most = max(strong.values()), max(v[2] for v in at.values())
    size = {q: (17 + 17 * math.sqrt(v[2] / most)) * (0.92 if VERT else 1) for q, v in at.items()}
    spot = _apart({q: p(v[0], v[1]) for q, v in at.items()}, 62 if VERT else 74)
    col, order = _colour(team), sorted(strong, key=strong.get)
    top = sorted(pairs, key=lambda k: -pairs[k])[:3 if FEED else 5 if VERT else 4]
    from_where, side = source().get('note', ''), HOME if team == 'home' else AWAY
    _stage(sc, t0, t1)

    def draw(img, st, o):
        k = (st - t0) / grow
        lit = next(((who if isinstance(who, tuple) else (who,), txt) for a, b, who, txt in focus if a <= st <= b), None)

        def on(pair):
            return lit is None or (set(pair) == set(lit[0]) if len(lit[0]) == 2 else lit[0][0] in pair)

        def paint(lay, d):
            _base(lay, d, p, box)
            for i, pair in enumerate(order):
                b = ease((k - 0.25 - 0.6 * i / len(order)) / 0.15)
                if b <= 0:
                    continue
                (x0, y0), (x1, y1), v = spot[pair[0]], spot[pair[1]], strong[pair] / big
                c = tuple(int(NIGHT[j] + ((GOLD if lit and on(pair) else (225, 232, 245))[j] - NIGHT[j]) * ((0.25 + 0.75 * v) if on(pair) else 0.12)) for j in range(3))
                d.line([(x0, y0), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], fill=c + (255,), width=max(2, round(2 + 13 * v)))
            joined = {q for pair in strong if on(pair) for q in pair} if lit else set(at)
            for q in at:
                b = ease(k / 0.25)
                (x, y), r, dull = spot[q], size[q] * b, q not in joined
                tm = TEAM[PLAYERS[q][0]]
                shade = lambda c: tuple(int(NIGHT[j] + (c[j] - NIGHT[j]) * (0.3 if dull else 1)) for j in range(3)) + (255,)
                d.ellipse([x - r, y - r, x + r, y + r], fill=shade(tm['shirt']), outline=shade(GOLD if lit and q in lit[0] else WHITE), width=5 if lit and q in lit[0] else 3)
                d.text((x, y + 1), str(PLAYERS[q][1]), font=font(ANTON, r * 1.0), fill=shade(tm['num']), anchor='mm')
            for q in at:      # names after all the discs, so that none is hidden
                (x, y), r, dull = spot[q], size[q], q not in joined
                shade = lambda c: tuple(int(NIGHT[j] + (c[j] - NIGHT[j]) * (0.3 if dull else 1)) for j in range(3)) + (255,)
                f = fit(BCB, 25 if VERT else 27, PLAYERS[q][2], 150)
                half = f.getlength(PLAYERS[q][2]) / 2
                cx, (cy, anchor) = min(max(x, p.x + half + 6), p.x + p.w - half - 6), _free(q, spot, size, half)
                put_text(d, (cx, cy), PLAYERS[q][2], f, shade(WHITE), anchor, 4)
            _way(d, p)
            y = _write(d, box, box[1] + 4, side['short'], 58 if VERT else 68, col)
            y = _write(d, box, y, title, 34, WHITE, BCB)
            y = _write(d, box, y, _minutes(minutes, rows), 28, SOFT, BCB) + 26
            if lit and lit[1]:
                for line in _wrap(lit[1], font(ANTON, 40), box[2] - box[0])[:4]:
                    y = _write(d, box, y, line, 40, GOLD)
                n = pairs.get(tuple(sorted(lit[0])), 0) if len(lit[0]) == 2 else at[lit[0][0]][2]
                put_text(d, (box[0], y + 10), str(n), font(ANTON, 100), WHITE + (255,), 'la')
                _write(d, box, y + 134, 'PASSES BETWEEN THEM' if len(lit[0]) == 2 else 'PASSES GIVEN AND RECEIVED', 30, SOFT, BCB)
            else:
                y = _write(d, box, y, 'MOST PASSES BETWEEN', 30, SOFT, BCB) + 6
                for i, pair in enumerate(top):
                    if k > 0.9 + 0.12 * i:
                        put_text(d, (box[0], y), str(pairs[pair]), font(ANTON, 48), GOLD + (255,), 'la')
                        for j, q in enumerate(sorted(pair, key=lambda q: -at.get(q, (0, 0, 0))[2])):
                            put_text(d, (box[0] + 72, y + 2 + 29 * j), PLAYERS[q][2], fit(BCB, 29, PLAYERS[q][2], box[2] - box[0] - 72), WHITE + (255,), 'la')
                    y += 84
            foot = f'LINES: {least} PASSES OR MORE'
            put_text(d, (box[0], box[3] - 34), foot, fit(BCB, 24, foot, box[2] - box[0]), SOFT + (255,), 'ld')
            put_text(d, (box[0], box[3] - 4), from_where, fit(BCB, 24, from_where, box[2] - box[0]), SOFT + (255,), 'ld')
        _card(img, A(st, t0, t1), paint)

    sc.addh(type='custom', t0=t0, t1=t1, fn=draw)
    return at, pairs
