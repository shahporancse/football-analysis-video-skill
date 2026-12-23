"""Three analysis pieces for any scene: shot map with xG timeline, shape changes, and "rewind and fix". See references/analysis.md."""
import functools, math
from PIL import Image, ImageDraw
from config import AWAY, CFG, FEED, HOME, VERT
from engine import *
from hud import fit, put_text
from kit import DARK, GOLD, WHITE, A, mk
from timeline import CYAN, ease, lerp

YARD = 0.9144
SIDE = {'home': HOME_UI, 'away': AWAY_UI}


# ------------------------------------------------------------------ shots
def shots():
    """match.json "shots" -> dicts with x, y in metres and the minute as a number, in time order.

    Position: "at": [x, y] if you know it; otherwise "yards" from goal plus "side" -1 (attacker's left) to 1 (his right), 0 = in front.
    Home shoots at x = 105 and away at x = 0, whichever ends they really played.
    """
    out, clash = [], {}
    for s in CFG.get('shots', []):
        first, _, extra = str(s['minute']).replace("'", '').partition('+')
        t = float(first) + min(float(extra or 0), 9) / 10
        right = s['team'] == 'home'
        if 'at' in s:
            x, y = s['at']
        else:
            side = s.get('side', 0)
            n = clash[s['team'], s['yards'], side] = clash.get((s['team'], s['yards'], side), 0) + 1
            a = math.radians(38 * side + 9 * (n // 2) * (-1) ** n)   # two shots from one spot are spread a little
            d = s['yards'] * YARD
            x, y = d * math.cos(a), d * math.sin(a)
            x, y = (105 - x, 34 + y) if right else (x, 34 - y)
        out.append(dict(s, x=x, y=y, t=t))
    return sorted(out, key=lambda s: s['t'])


def xg_climb(team, minute=999):
    """[(minute, total after this shot, result), ...] for one side."""
    """Expected goals so far. Shots marked "rebound" belong to the attack of the shot before: together they can only be one goal."""
    out, total, missed = [], 0, 1
    for s in shots():
        if s['team'] == team and s['t'] <= minute:
            if not s.get('rebound'):
                total, missed = total + 1 - missed, 1
            missed *= 1 - s['xg']
            out.append((s['t'], total + 1 - missed, s['result']))
    return out


def xg_total(team, minute=999):
    return ([0] + [v for _, v, _ in xg_climb(team, minute)])[-1]


END, CUT = 42.0, 7.0   # metres shown at each end; metres left out along each touchline


@functools.lru_cache(maxsize=4)
def _two_ends(w, h):
    """The last 42 m at each end, side by side: every shot is there, and the empty midfield is not."""
    im = Image.new('RGBA', (w * 2, h * 2), (18, 74, 48, 255))
    d = ImageDraw.Draw(im)
    k = w * 2 / (2 * END)
    for i in range(0, 16, 2):
        d.rectangle([i * 5.25 * k, 0, (i + 1) * 5.25 * k, h * 2], fill=(21, 82, 54, 255))
    ln = (225, 240, 230, 200)
    def rect(x0, y0, x1, y1):
        d.rectangle([x0 * k, (y0 - CUT) * k, x1 * k, (y1 - CUT) * k], outline=ln, width=5)
    right = 2 * END
    rect(0.2, -5, right - 0.2, 73)
    for x0, x1 in ((0, 16.5), (right - 16.5, right)):
        rect(x0, 13.85, x1, 54.15)
    for x0, x1 in ((0, 5.5), (right - 5.5, right)):
        rect(x0, 24.85, x1, 43.15)
    r = 9.15 * k
    for x, a0 in ((11, -53), (right - 11, 127)):
        d.arc([x * k - r, (34 - CUT) * k - r, x * k + r, (34 - CUT) * k + r], a0, a0 + 106, fill=ln, width=5)
        d.ellipse([x * k - 5, (34 - CUT) * k - 5, x * k + 5, (34 - CUT) * k + 5], fill=ln)
    d.rectangle([w - 7, 0, w + 7, h * 2], fill=DARK)
    d.rectangle([0, (30.34 - CUT) * k, 12, (37.66 - CUT) * k], fill=WHITE); d.rectangle([w * 2 - 12, (30.34 - CUT) * k, w * 2, (37.66 - CUT) * k], fill=WHITE)
    return im.resize((w, h), Image.LANCZOS)


def _dot(d, x, y, r, s, a):
    c = SIDE[s['team']]
    al = int(255 * a)
    if s['result'] == 'goal':
        d.ellipse([x - r - 5, y - r - 5, x + r + 5, y + r + 5], fill=GOLD + (al,))
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (al,), outline=WHITE + (al,), width=3)
    elif s['result'] == 'saved':
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (int(210 * a),), outline=WHITE + (al,), width=3)
    else:
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (int(60 * a),), outline=c + (al,), width=4)


def _minute(clock, st):
    if st <= clock[0][0]:
        return clock[0][1]
    for (a, m0), (b, m1) in zip(clock, clock[1:]):
        if a <= st <= b:
            return lerp(m0, m1, (st - a) / max(1e-6, b - a))
    return clock[-1][1]


def shot_map(sc, t0, t1, clock, focus=(), note=None, marks=()):
    """Shots appear on the pitch, minute by minute, while each side's expected-goals line climbs next to them.

    clock  [(scene time, match minute), ...]: tie it to the voice with cue(); hold a minute by giving it twice
    focus  [(from, to, index in shots(), text), ...]: names one shot; text is optional
    marks  [(match minute, 'RED CARD', colour), ...]: a line across the timeline once that minute is reached
    note   source line; defaults to match.json "shots_source"
    """
    data = shots()
    given = CFG.get('xg')   # the source's own totals: adding rounded shots up can be a few hundredths out
    scale = {t: given[i] / (xg_total(t) or 1) if given else 1 for i, t in enumerate(('home', 'away'))}
    note = note or CFG.get('shots_source', '')
    last = 120 if CFG.get('extra_time') or any(s['t'] > 90 and '90+' not in str(s['minute']) for s in data) else 90
    end = max([float(last)] + [s['t'] for s in data]) + 1
    top = max(xg_total('home'), xg_total('away'), 1) * 1.12
    if VERT:
        pw = 1000 if not FEED else 760
        px, py, ph = (W - pw) // 2, 362, int(pw * 54 / 84)
        gx, gy, gw, gh = 40, py + ph + 14, W - 80, 292 if not FEED else 226
    else:
        pw, ph = 1090, 700
        px, py = 50, 200
        gx, gy, gw, gh = 1170, 200, 700, 700
    sc.show_players = False
    sc.labels = 'none'
    if not sc.ball:
        sc.kick(-1, 0, (52.5, 34), (52.5, 34))
    if not sc.cam:
        sc.cam = [(-1, 52.5, 34, 96, 52, 42, -20), (60, 52.5, 34, 90, 48, 42, 20)]
    sc.dim.append((t0 - 0.4, t1 + 0.4, 170))

    appears = [next((i / 20 for i in range(int(t0 * 20), int(t1 * 20) + 1) if _minute(clock, i / 20) >= s['t']), t1) for s in data]

    def draw(img, st, o):
        a = A(st, t0, t1)
        now = _minute(clock, st)
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        # pitch
        d.rounded_rectangle([px - 10, py - 10, px + pw + 10, py + ph + 10], radius=16, fill=DARK + (240,))
        lay.alpha_composite(_two_ends(pw, ph), (px, py))
        k = pw / (2 * END)
        at = lambda s: (px + (min(s['x'], END - 1) if s['team'] == 'away' else max(END + 1, s['x'] - 105 + 2 * END)) * k, py + min(max(s['y'] - CUT, 1.5), 52.5) * k)
        for team, x, anchor, arrow in (('home', px + pw - 18, 'rm', '{} >'), ('away', px + 18, 'lm', '< {}')):
            put_text(d, (x, py + 30), arrow.format((HOME if team == 'home' else AWAY)['short']), font(ANTON, 36), SIDE[team] + (255,), anchor, 3)
        put_text(d, (px + pw / 2, py + 34), f"{int(min(now, last))}'", font(ANTON, 56), GOLD + (255,), 'mm', 5)
        lit = [(i, txt[0] if txt else '') for a0, a1, i, *txt in focus if a0 <= st <= a1]
        for i, s in enumerate(data):
            if s['t'] > now:
                continue
            born = ease((st - appears[i]) / 0.7)   # it lands big, then shows its true size
            r = (7 + 36 * math.sqrt(s['xg']) * pw / 1090) * (1.7 - 0.7 * born)
            _dot(d, *at(s), r, s, 0.35 if lit and i not in [j for j, _ in lit] else 1)
        # expected-goals timeline
        d.rounded_rectangle([gx, gy, gx + gw, gy + gh], radius=16, fill=DARK + (240,))
        head = 44 if VERT else 60
        put_text(d, (gx + 24, gy + head * 0.62), 'EXPECTED GOALS (xG)', font(ANTON, head * 0.62), WHITE + (255,), 'lm')
        x0, x1, y0, y1 = gx + 24, gx + gw - (150 if not VERT else 130), gy + gh - (36 if VERT else 50), gy + head + (12 if VERT else 24)
        X = lambda m: x0 + (x1 - x0) * m / end
        Y = lambda v: y0 + (y1 - y0) * v / top
        for v in range(1, int(top) + 1):
            d.line([(x0, Y(v)), (x1, Y(v))], fill=(255, 255, 255, 40), width=2)
            put_text(d, (x0 + 4, Y(v) - 4), str(v), font(BCB, 22), (170, 176, 190, 255), 'lb')
        d.line([(x0, y0), (x1, y0)], fill=(255, 255, 255, 120), width=3)
        d.line([(X(45), y0), (X(45), y1)], fill=(255, 255, 255, 60), width=2)
        for m in (0, 45, 90, 120)[:4 if last > 90 else 3]:
            put_text(d, (X(m), y0 + 18), f"{m}'", font(BCB, 24), (170, 176, 190, 255), 'mm')
        for m, txt, col in marks:
            if now >= m:
                d.line([(X(m), y0), (X(m), y1)], fill=tuple(col[:3]) + (255,), width=5)
                put_text(d, (X(m) - 10, y1 + 16), txt, font(ANTON, 30 if VERT else 34), tuple(col[:3]) + (255,), 'rm', 3)
        ends = {}
        for team in ('home', 'away'):
            v, pts, balls = 0.0, [(X(0), Y(0))], []
            for m, after, result in xg_climb(team, now):
                pts += [(X(m), Y(v)), (X(m), Y(after))]
                v = after
                if result == 'goal':
                    balls.append(pts[-1])
            pts.append((X(min(now, end)), Y(v)))
            d.line(pts, fill=SIDE[team] + (255,), width=6 if VERT else 8, joint='curve')
            for bx, by in balls:
                d.ellipse([bx - 11, by - 11, bx + 11, by + 11], fill=GOLD + (255,), outline=(10, 10, 10, 255), width=3)
            ends[team] = [Y(v), v * scale[team]]
        size = 44 if VERT else 58
        hi, lo = sorted(ends, key=lambda t: ends[t][0])
        if ends[lo][0] - ends[hi][0] < size:   # keep the two totals apart
            mid = min((ends[lo][0] + ends[hi][0]) / 2, y0 - size / 2)
            ends[hi][0], ends[lo][0] = mid - size / 2, mid + size / 2
        for team, (y, v) in ends.items():
            put_text(d, (x1 + 14, y), f'{v:.2f}', font(ANTON, size), SIDE[team] + (255,), 'lm')
        # legend and source
        ly = py + ph - 26
        lx = px + 26
        for res, txt in (('goal', 'GOAL'), ('saved', 'SAVED'), ('off', 'MISSED OR BLOCKED')):
            _dot(d, lx, ly, 10, dict(team='home', result=res), 1)
            f = font(BCB, 26)
            put_text(d, (lx + 20, ly), txt, f, WHITE + (255,), 'lm', 3)
            lx += 60 + f.getlength(txt)
        if note:
            x, y = (gx + gw - 20, gy + 27) if VERT else (px + pw - 14, ly)   # beside the legend, or in the timeline's title row
            put_text(d, (x, y), note, fit(BCB, 26, note, 660 if VERT else x - 26 - lx), (215, 222, 235, 255), 'rm', 3)
        for i, txt in lit:
            s = data[i]
            name = PLAYERS[s['player']][2]
            line = f"{name}  {str(s['minute']).rstrip("'")}'  ·  {s['xg']:.2f} xG"
            f1, f2 = font(ANTON, 40), font(BCB, 32)
            bw = max(f1.getlength(line), f2.getlength(txt)) + 44
            bh = 108 if txt else 66
            sx, sy = at(s)
            bx = min(max(sx - bw / 2, px + 8), px + pw - bw - 8)
            by = sy - bh - 52 if sy - bh - 52 > py + 62 else sy + 52
            d.line([(sx, sy), (min(max(sx, bx + 20), bx + bw - 20), by + (bh if by < sy else 0))], fill=GOLD + (255,), width=4)
            d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=12, fill=(10, 12, 20, 245), outline=GOLD + (255,), width=3)
            put_text(d, (bx + bw / 2, by + 34), line, f1, WHITE + (255,), 'mm')
            if txt:
                put_text(d, (bx + bw / 2, by + 80), txt, f2, GOLD + (255,), 'mm')
        if a < 1:
            lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
        img.alpha_composite(lay)

    sc.addh(type='custom', t0=t0, t1=t1, fn=draw)


# ------------------------------------------------------------------ shapes
def formation(shape, ids, team, line=26, depth=34, width=50, shift=0):
    """{player: (x, y)} for a shape such as '4-2-3-1'. `ids`: the goalkeeper, then each line from the back, right to left as the team sees it.

    line   metres from its own goal to the last line; depth  from there to the front line; width  of the widest line
    """
    rows = [int(n) for n in shape.split('-')]
    if len(ids) != 1 + sum(rows):
        raise ValueError(f'{shape} needs {1 + sum(rows)} players, got {len(ids)}')
    spots = [(min(14, max(4, line * 0.22)), 34)]
    for r, n in enumerate(rows):
        x = line + (depth * r / (len(rows) - 1) if len(rows) > 1 else 0)
        w = width * {1: 0, 2: 0.36, 3: 0.72 if r == 0 else 0.92}.get(n, 1)
        for i in range(n):
            off = (0.5 - i / (n - 1)) * w if n > 1 else 0
            wide = 2.5 if n > 3 and i in (0, n - 1) else 0
            spots.append((x + wide, min(65, max(3, 34 + off + shift))))
    # Home attacks x = 105, so its right-hand side is the near touchline (large y); away is the mirror image.
    return {p: (x, y) if team == 'home' else (105 - x, 68 - y) for p, (x, y) in zip(ids, spots)}


OFF = (-3, -40, 34)   # nobody is drawn beyond x = -30


def shape_change(sc, team, steps, until, against=None):
    """One team slides from shape to shape, with its lines drawn, a label, and arrows on the players who moved most.

    steps  [dict(t=, shape='4-4-2', ids=[...], label='WITHOUT THE BALL', note='', line=, depth=, width=, arrows=[...]), ...]
           t is when the slide starts; `label` and `note` are shown until the next step. ids may change after substitutions.
           arrows: whose move to draw; by default the three who moved furthest
    against  {player: (x, y)} for the other side, kept in the background (optional)
    """
    if against:
        for i, (p, (x, y)) in enumerate(against.items()):
            sc.P(p, (-3, x, y), (until + 5, x, y))
    sc.diagram = True
    col = CYAN if team == 'home' else GOLD + (255,)
    spots = [formation(s['shape'], s['ids'], team, **{k: s[k] for k in ('line', 'depth', 'width', 'shift') if k in s}) for s in steps]
    keys = {}
    for i, (s, form) in enumerate(zip(steps, spots)):
        t = s['t']
        for p, xy in form.items():
            ks = keys.setdefault(p, [])
            if not ks:   # first time on the pitch: standing there from the start, or coming on from the side
                ks.append((-3, *xy) if i == 0 else OFF)
                if i:
                    ks += [(t - 0.02, *OFF[1:]), (t, xy[0], 72.5)]
            else:
                ks.append((t, *ks[-1][1:]))
            ks.append((t + 1.5, *xy))
        for p in keys:
            if p not in form and keys[p][-1][1:] != OFF[1:]:   # he goes off
                x = keys[p][-1][1]
                keys[p] += [(t, *keys[p][-1][1:]), (t + 1.3, x, 72.5), (t + 1.32, *OFF[1:])]
    for p, ks in keys.items():
        sc.P(p, *dict((round(k[0], 3), k) for k in ks).values())
    for i, (s, form) in enumerate(zip(steps, spots)):
        t, stop = s['t'], steps[i + 1]['t'] if i + 1 < len(steps) else until
        k = 1
        for n in [int(v) for v in s['shape'].split('-')]:
            row = s['ids'][k:k + n]
            k += n
            if n > 1:
                sc.add(type='line', t0=t + (1.4 if i else 0.3), t1=stop, pts=row, col=col, grow=0.6)
        if i:
            old = spots[i - 1]
            far = sorted((p for p in form if p in old and math.dist(form[p], old[p]) > 7), key=lambda p: -math.dist(form[p], old[p]))[:3]
            far = s.get('arrows', far)
            for p in far:
                sc.add(type='arrow', t0=t, t1=min(stop, t + 2.6), a=old[p], b=form[p], col=WHITE + (255,), dashed=True, grow=0.9)
            for p in far + [p for p in form if p not in old]:
                sc.highlights.append((t, min(stop, t + 4), p))

    def draw(img, st, o):
        i = max([j for j, s in enumerate(steps) if st >= s['t']] or [0])
        s = steps[i]
        k = ease((st - s['t']) / 0.35) if i else 1
        a = A(st, o['t0'], o['t1'])
        c, name = SIDE[team], (HOME if team == 'home' else AWAY)['name']
        note = '' if VERT else s.get('note', '')
        w, h = (W - 80, 98) if VERT else (610, 184 if note else 128)
        lay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        ink = lambda col, q=1: col + (int(255 * a * q),)
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=16, fill=DARK + (int(236 * a),))
        d.rounded_rectangle([0, 0, 14, h - 1], radius=6, fill=ink(c))
        if VERT:
            put_text(d, (w - 24, 50), s['label'], fit(BCB, 40, s['label'], 400), ink(GOLD), 'rm')
        else:
            put_text(d, (36, 32), f"{name}  ·  {s['label']}", fit(BCB, 36, f"{name}  ·  {s['label']}", w - 60), ink(GOLD), 'lm')
        px, py = 36, 50 if VERT else 88
        first = max(0, i - 1) if VERT else 0
        for j in range(first, i + 1):   # the shapes so far, the current one bright
            f = font(ANTON, 60 if j == i else 36)
            d_col = ink(WHITE, k) if j == i else ink((130, 136, 152))
            put_text(d, (px, py), steps[j]['shape'], f, d_col, 'lm')
            px += f.getlength(steps[j]['shape']) + 20
            if j < i:
                d.polygon([(px, py - 10), (px + 14, py), (px, py + 10)], fill=ink((130, 136, 152)))
                px += 34
        if note:
            put_text(d, (36, 154), note, fit(BCB, 34, note, w - 60), ink(WHITE, k), 'lm')
        img.alpha_composite(lay, (40, 246) if VERT else (W - 650 if team == 'away' else 50, 878 - h))   # behind its own goal, where nobody stands

    sc.addh(type='custom', t0=-0.3, t1=until, fn=draw)


# ------------------------------------------------------------------ rewind and fix
ALT = 100.0   # the corrected version of the move lives this many seconds later in match time


class Fix:
    """What should have happened. Same calls as a scene, in the goal's own match times."""
    def __init__(self, sc, at):
        self.sc, self.at, self.moved = sc, at, {}

    def P(self, pid, *keys):
        """New run for a player from the moment of the mistake; he starts where he really was."""
        self.moved[pid] = sorted(keys)

    def kick(self, t0, t1, a, b, peak=0.0, za=0.0, zb=0.0):
        self.sc.kick(t0 + ALT, t1 + ALT, a, b, peak, za, zb)

    def hold(self, t0, t1, pid):
        self.sc.hold(t0 + ALT, t1 + ALT, pid)

    def pose(self, t0, t1, pid, pose, rot=0, lift=0.0):
        self.sc.pose(t0 + ALT, t1 + ALT, pid, pose, rot, lift)


def rewind(name, goal, play, at, until, times, fix, end, speed=0.8, title='REWIND AND FIX', sub='', cam=None, tail=1.5, ghosts=None):
    """Shows a goal again, runs it backwards to the mistake, then plays it with the mistake corrected.

    goal    the scene function of the goal; its players, ball and dives are reused, so nothing is animated twice
    play    match time where the replay starts;  at  the moment of the mistake;  until  just after the ball is in
    times   scene times or fn(sc) giving them, for (replay starts, rewind starts, mistake explained, corrected version starts)
    fix     fn(f): the corrected runs and ball, with f.P, f.kick, f.hold and f.pose in the goal's match times
    end     match time where the corrected version stops
    ghosts  players whose real position stays visible as a shadow; by default the first one given to f.P
    Returns the scene with sc.t_back, sc.t_stop, sc.t_alt and sc.t_end in scene time, for your own arrows and tags.
    """
    src = goal()
    sc = mk(name, tail=tail, title=title, sub=sub)
    t_play, t_back, t_stop, t_alt = times(sc) if callable(times) else times
    stop = sc.duration - sc.voice_at
    sc.score, sc.minute = src.score, src.minute
    sc.ripple = {x: t for x, t in src.ripple.items() if t <= until + 0.5}
    sc.ball = [dict(b) for b in src.ball]
    sc.poses = [p for p in src.poses if p[0] < until + 5]
    f = Fix(sc, at)
    for b in src.ball:   # the ball does the same thing as before until the mistake
        if b['t0'] < at:
            sc.ball.append(dict(b, t0=b['t0'] + ALT, t1=min(b['t1'], at if b['k'] == 'hold' else b['t1']) + ALT))
    fix(f)
    sc.poses += [(a + ALT, min(b, at) + ALT, *rest) for a, b, *rest in src.poses if a < at]
    start = min(play, at) - 0.5
    grid = [start + i * 0.1 for i in range(int((max(until, end) + 1 - start) / 0.1) + 1)]
    for pid, tr in src.tracks.items():
        real = [(t, *tr.pos(t)) for t in grid]
        if pid in f.moved:
            alt = [(t, *tr.pos(t)) for t in grid if t <= at] + [k for k in f.moved[pid] if k[0] > at]
        else:
            alt = real
        sc.P(pid, *real, *[(t + ALT, x, y) for t, x, y in alt])
        if pid in (ghosts if ghosts is not None else list(f.moved)[:1]):
            sc.add(type='ghost', t0=t_alt + 0.3, t1=stop, p=pid, back=ALT)
        if pid in f.moved:
            sc.highlights.append((t_stop, stop, pid))
    # match time against scene time: replay, freeze on the goal, backwards, hold on the mistake, corrected version, hold
    run = (until - play) / speed
    t_goal = min(t_play + run, t_back - 0.3)
    back = min(1.6, (t_stop - t_back) * 0.9)
    t_end = min(t_alt + (end - at) / speed, stop - 0.6)
    sc.warp = [(-10, play), (t_play, play), (t_goal, until), (t_back, until), (t_back + back, at), (t_alt, at), (t_alt + 0.001, at + ALT), (t_end, end + ALT), (1000, end + ALT)]
    sc.cam = cam or [(t, *c[1:]) for t, c in zip((-0.5, stop), (src.cam[-3], src.cam[-1]))]
    sc.t_back, sc.t_stop, sc.t_alt, sc.t_end = t_back, t_back + back, t_alt, t_end
    sc.sfx += [(t_back - 0.1, 'whoosh', -4), (t_alt, 'whoosh', -8)]

    def draw(img, st, o):
        d = ImageDraw.Draw(img)
        if t_back <= st <= t_back + back:   # tape lines
            for i in range(6):
                y = int((st * 1900 + i * H / 6) % H)
                img.alpha_composite(Image.new('RGBA', (W, 10), (255, 255, 255, 70)), (0, min(y, H - 10)))
        what = 'WHAT HAPPENED' if st < t_back else 'REWIND' if st < t_back + back else 'THE MISTAKE' if st < t_alt else 'WHAT SHOULD HAVE HAPPENED'
        c = (200, 30, 30) if st < t_alt else (24, 140, 70)
        fnt = font(ANTON, 46)
        w = fnt.getlength(what) + (110 if what == 'REWIND' else 56)
        x, y = (W / 2 - w / 2, 372) if VERT else (40, 120)
        lay = Image.new('RGBA', (int(w) + 4, 84), (0, 0, 0, 0))
        dd = ImageDraw.Draw(lay)
        dd.rounded_rectangle([0, 0, w, 76], radius=14, fill=c + (242,), outline=WHITE + (255,), width=3)
        if what == 'REWIND':
            for q in (24, 48):
                dd.polygon([(q + 22, 20), (q, 38), (q + 22, 56)], fill=WHITE + (255,))
        put_text(dd, (w - 28, 39), what, fnt, WHITE + (255,), 'rm')
        img.alpha_composite(lay, (int(x), y))
        if st >= t_alt:   # a green frame for as long as the picture is not what really happened
            g = int(255 * min(1, (st - t_alt) / 0.3))
            d.rectangle([0, 0, W - 1, H - 1], outline=(60, 240, 120, g), width=12)

    sc.addh(type='custom', t0=-0.4, t1=stop, fn=draw)
    return sc
