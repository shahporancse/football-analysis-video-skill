"""The five steps of a goal: why, mistake, proof, fix, hook. See references/recipe.md.

    b = steps(sc)                                       when each step starts, from the words in match.json -> plan -> recipe
    m = pace(sc, (b.mistake, b.proof, 0.25))            slow the match down, or stop it (0); m() gives match time
    eyes(sc, 'vandijk', b.mistake, b.proof, 'caicedo')  the picture as the beaten defender sees it
    sc.add(type='measure', a='vandijk', b='caicedo', t0=..., t1=..., col=RED)      a distance in whole metres
    side_by_side(sc, b.fix, end, {'kerkez': (90, 36)}, area=(84, 106, 20, 52))     what happened next to what should have
"""
import math
from types import SimpleNamespace
from PIL import Image, ImageDraw
import board
from config import CFG, FEED, VERT
from engine import *
from hud import fit, put_text
from kit import DARK, GOLD, WHITE, A, cue
from timeline import GREEN, RED, ease, lerp, metres, put, text_tag

STEPS = ('why', 'mistake', 'proof', 'fix', 'hook')
SPRINT = 7.0      # metres a second a defender can cover when he has to react


def phrases(name):
    """{step: the spoken words it starts with} for a section, in order."""
    given = CFG.get('plan', {}).get(name, {}).get('recipe', {})
    return {k: given[k] for k in STEPS if given.get(k)}


def steps(sc):
    """Scene times of the steps: b.why, b.mistake, b.proof, b.fix, b.hook. Raises an error if the voice never says the words."""
    return SimpleNamespace(**{k: cue(sc, w) for k, w in phrases(sc.name).items()})


def pace(sc, *spans):
    """spans: (from, to, speed) in scene time, in order; 0 stops the match, 0.25 is slow motion. Returns scene time -> match time."""
    pts, t, m = [(-10.0, -10.0)], -10.0, -10.0
    for a, b, v in spans:
        m += a - t
        pts += [(a, m), (b, m + (b - a) * v)]
        t, m = b, m + (b - a) * v
        sc.addh(type='slowmo' if v else 'freeze', t0=a, t1=b)
    sc.warp = pts + [(1000.0, m + 1000.0 - t)]
    return sc.play_t


def eyes(sc, pid, t0, t1, look='ball', fov=62, height=2.0, aim=1.1, label=True):
    """The picture as this player sees it, from t0 to t1. He is not in it himself; `look` is a player, the ball or a point (x, y)."""
    sc.eyes.append(dict(t0=t0, t1=t1, p=pid, look=look, fov=fov, h=height, aim=aim))
    sc.sfx.append((t0 - 0.1, 'whoosh', -8))
    if label:
        text = CFG.get('labels', {}).get('eyes', 'YOU ARE {}').format(PLAYERS[pid][2])

        def draw(img, st, o):
            a = A(st, t0, t1, 0.2, 0.2)
            f = font(ANTON, 50 if VERT else 46)
            w = int(f.getlength(text)) + 60
            lay = Image.new('RGBA', (w, 84), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            d.rounded_rectangle([0, 0, w - 1, 83], radius=14, fill=(HOME_COL if team_of(pid) == 'home' else AWAY_COL) + (int(240 * a),), outline=WHITE + (int(255 * a),), width=3)
            put_text(d, (w / 2, 42), text, f, WHITE + (int(255 * a),), 'mm')
            img.alpha_composite(lay, (40, 372) if VERT else (40, 120))
        sc.addh(type='custom', t0=t0, t1=t1, fn=draw, text=text)


HEAD = 66       # the strip with the words under each panel


def layout(area):
    """Size of the pitch in a panel and where the two panels go: next to each other, or one above the other when a wide, shallow area has to fit into a tall picture."""
    x0, x1, y0, y1 = area
    ratio = (x1 - x0) / (y1 - y0)       # depth against width: the goal is at the top of a panel
    x, top, wide, high = (20, 352, W - 40, (1020 if FEED else 1190) - 352) if VERT else (60, 150, W - 120, 750)
    stacked = VERT and ratio < 0.6
    w, h = (wide, (high - 20) // 2 - HEAD) if stacked else ((wide - 24) // 2, high - HEAD)
    w, h = min(w, int(h / ratio)), min(h, int(w * ratio))
    if stacked:
        return w, h, ((x + (wide - w) // 2, top), (x + (wide - w) // 2, top + h + HEAD + 20))
    y = top + (high - h - HEAD) // 2
    return w, h, ((W // 2 - 12 - w, y), (W // 2 + 12, y))


def room_for(x, y, half, discs, r, w, h):
    """Higher when a label at (x, y) covers fewer players and stays inside the panel."""
    out = max(0, half - x) + max(0, x + half - w) + max(0, 24 - y) + max(0, y + 24 - h)
    return -out / 20 - sum(abs(x - a) < half + r * 0.8 and abs(y - b) < 22 + r * 0.8 for a, b in discs)


def side_by_side(sc, t0, t1, fix, area, right=None, at=None, pair=None, gap=None, within=2.0, words=('WHAT HAPPENED', 'BETTER')):
    """The moment of the mistake twice, seen from above: as it was, and with one or two players in the right place.

    fix     {player: (x, y)}: where he should have been. Change as little as possible
    area    (x0, x1, y0, y1): the part of the pitch both panels show, in metres. The goal nearest to it is at the top
    right   scene time when the second panel appears; by default a third of the way
    at      match time of the moment; by default what the scene shows at t0
    pair    (defender, attacker): their distance is measured in both panels, so the proof and the fix use the same ruler
    gap     [(x, y), ...]: the open space, red on the left and green on the right
    within  seconds the player had for it; `check` complains when nobody could run that far
    """
    right = t0 + (t1 - t0) / 3 if right is None else right
    x0, x1, y0, y1 = area
    left_goal = x0 + x1 < 105
    w, h, places = layout(area)
    sc.fixes = getattr(sc, 'fixes', []) + [dict(t0=t0, t1=t1, right=right, at=at, fix=fix, within=within, area=area, pair=pair)]
    sc.sfx.append((right, 'whoosh', -10))

    def panel(better, st):
        t = sc.play_t(t0 + 0.05) if at is None else at
        if left_goal:
            lay, k = board.pitch(68 - y1, 68 - y0, 105 - x0, w, h).copy(), w / (y1 - y0)
            P = lambda x, y: ((y1 - y) * k, (x - x0) * k)
        else:
            lay, k = board.pitch(y0, y1, x1, w, h).copy(), w / (y1 - y0)
            P = lambda x, y: ((y - y0) * k, (x1 - x) * k)
        go = ease((st - right - 0.5) / 0.8) if better else 0
        spot = {p: sc.ppos(p, t) for p in sc.tracks}
        new = {p: (lerp(spot[p][0], q[0], go), lerp(spot[p][1], q[1], go)) for p, q in fix.items()} if better else {}
        col = (GREEN if better else RED)[:3]
        over = Image.new('RGBA', lay.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(over)
        if gap:
            d.polygon([P(*q) for q in gap], fill=col + (95,), outline=col + (230,), width=4)
        r = min(34, max(22, k * 1.25))
        for p, q in new.items():        # from where he stood to where he should stand
            a, b = P(*spot[p]), P(*q)
            if math.dist(a, b) > r:
                d.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r], outline=WHITE + (150,), width=3)
                d.line([a, b], fill=GREEN[:3] + (230,), width=7)
        now = lambda p: new.get(p, spot[p])
        if pair:
            d.line([P(*now(pair[0])), P(*now(pair[1]))], fill=col + (255,), width=6)
        lay.alpha_composite(over)
        d = ImageDraw.Draw(lay)
        for p in sorted(spot, key=lambda q: (q in fix) + (q in (pair or ()))):
            px, py = P(*now(p))
            if -r < px < w + r and -r < py < h + r:
                board.disc(lay, d, p, px, py, r, p in fix or p in (pair or ()))
        bx, by = P(*sc.ball_pos(t)[:2])
        d.ellipse([bx - 11, by - 11, bx + 11, by + 11], fill=WHITE, outline=(10, 10, 10), width=4)
        if pair:
            a, b = P(*now(pair[0])), P(*now(pair[1]))
            text = metres(math.dist(now(pair[0]), now(pair[1])))
            L, half = math.dist(a, b) or 1, font(BCB, 32).getlength(text) / 2 + 14
            nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L          # beside the line and clear of both players
            off = r + 8 + abs(nx) * half + abs(ny) * 22
            side = max((1, -1), key=lambda q: room_for((a[0] + b[0]) / 2 + nx * off * q, (a[1] + b[1]) / 2 + ny * off * q, half, [P(*now(p)) for p in spot], r, w, h))
            text_tag(lay, (a[0] + b[0]) / 2 + nx * off * side, (a[1] + b[1]) / 2 + ny * off * side, text, col, (10, 10, 10) if better else (255, 255, 255), 32, 1, 'mm', False)
        out = Image.new('RGBA', (w, h + HEAD), ((24, 140, 70) if better else (200, 30, 30)) + (255,))
        out.paste(lay, (0, 0))
        d = ImageDraw.Draw(out)
        d.rectangle([0, 0, w - 1, h + HEAD - 1], outline=col + (255,), width=6)
        cy, head = h + HEAD // 2, words[better]
        f = fit(ANTON, 42, head, w - 100)
        x = (w - f.getlength(head) - 56) / 2
        mark = [(x, cy), (x + 13, cy + 13), (x + 38, cy - 15)] if better else [(x + 4, cy - 14), (x + 32, cy + 14)]
        d.line(mark, fill=WHITE, width=8, joint='curve')
        if not better:
            d.line([(x + 4, cy + 14), (x + 32, cy - 14)], fill=WHITE, width=8)
        put_text(d, (x + 56, cy), head, f, WHITE + (255,), 'lm')
        return out

    def draw(img, st, o):
        a = A(st, t0, t1, 0.25, 0.25)
        img.alpha_composite(Image.new('RGBA', (W, H), DARK + (int(215 * a),)))
        for better, (x, y) in enumerate(places):
            k = a * (ease((st - right) / 0.35) if better else 1)
            if k > 0.01:
                lay = panel(better, st)
                if k < 1:
                    lay.putalpha(lay.getchannel('A').point(lambda v: int(v * k)))
                img.alpha_composite(lay, (int(x), int(y)))
    sc.addh(type='custom', t0=t0, t1=t1, fn=draw, text=' / '.join(words))


NUMBERS = 'one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split()


def said_metres(sc):
    """[(scene time, number), ...] for every "five metres" in an English voice-over."""
    ws = [(''.join(c for c in w['text'].lower() if c.isalnum()), w['start']) for w in sc.words]
    return [(t, NUMBERS.index(a) + 1 if a in NUMBERS else int(a)) for (a, t), (b, _) in zip(ws, ws[1:]) if b in ('metres', 'meters', 'metre', 'meter') and (a in NUMBERS or a.isdecimal())]


def problems(sc):
    """What the recipe promises and the section doesn't do."""
    out, told = [], phrases(sc.name)
    if told:
        missing = [k for k in STEPS[:4] if k not in told]
        if missing:
            out.append(f'the recipe has no {", ".join(missing)}: add the words it starts with, or leave the recipe out')
        at = {}
        for k, w in told.items():
            try:
                at[k] = cue(sc, w)
            except ValueError:
                out.append(f'the voice never says "{w}", where the recipe step "{k}" starts')
        if list(at.values()) != sorted(at.values()):
            out.append('the recipe steps are not in the order ' + ', '.join(STEPS))
        shown = lambda k: [o for o in sc.ov if o['type'] in ('measure', 'zone') and at[k] - 1 < o['t1'] and o['t0'] < at[k] + 6]
        if 'mistake' in at and not any(sc.rate(at['mistake'] + d) < 0.6 for d in (0.3, 1, 2)):
            out.append('the mistake runs at full speed: slow it down with pace()')
        if 'proof' in at and not shown('proof'):
            out.append('the proof shows no distance and no space: add a "measure" or a "zone"')
        if 'fix' in at and not getattr(sc, 'fixes', []) and not hasattr(sc, 't_alt'):
            out.append('the fix is only said, not shown: use side_by_side() or rewind()')
    for t, n in said_metres(sc):
        rows = [round(math.dist(*(sc.ppos(q, sc.play_t(t)) if isinstance(q, str) else q for q in (o['a'], o['b'])))) for o in sc.ov if o['type'] == 'measure' and o['t0'] <= t + 0.5 and t <= o['t1']]
        if rows and n not in rows:
            out.append(f'the voice says {n} metres while the picture says {" and ".join(map(str, rows))}')
    for f in getattr(sc, 'fixes', []):
        t = sc.play_t(f['t0'] + 0.05) if f['at'] is None else f['at']
        for p, q in f['fix'].items():
            far = math.dist(sc.ppos(p, t), q)
            if far > SPRINT * f['within']:
                out.append(f"the fix moves {p} {far:.0f} m in {f['within']:.0f} s, which nobody can run: choose a nearer place or a nearer player")
        if len(f['fix']) > 2:
            out.append(f"the fix moves {len(f['fix'])} players: one, or two at most, or the viewer can't see what changed")
    return out
