"""Vertical Short (9:16) built from the long video's scenes.

A segment is a dict:
  scene    scene function from the long video
  name     voice line (defaults to the scene's own)
  va, end  seconds before the voice starts / after it starts
  anchors  [(short_time, scene_time), ...] piecewise-linear retiming; leave out for 1:1
  gaps     [(voice_time, seconds)] silences cut into the voice
  goal     index into match.json "goals", or None: lights the tracker under the headline
  headline (small line, big line, colour): fixed at the top for the whole segment; keep the big line under ~24 characters.
           Add a 4th item to delay it, or pass fn(s) returning the tuple to change it part-way
  boards   [(t0, t1, y_left, y_right, x_top)]: top-down tactics board over the freeze-frame, in scene time.
           x_top ~108.5 puts the right-hand goal at the top, ~-3.5 the left-hand one
  cam      camera keys that replace the 16:9 ones
  draw     fn(img, s): extra full-screen graphics (hook, outro)
  kind     'hook' | 'outro': drops the scene's own graphics
"""
import bisect, math
from PIL import Image, ImageDraw
from config import AWAY, CFG, FEED, HOME, TOPIC
from engine import *
from board import draw_board
from hud import badge, draw_hud, fit, put_text, subtitles
from kit import words
from timeline import ease, fade

GOALS = CFG['goals']


def full(scene, goal, headline, cam=None, boards=()):
    """The scene's whole breakdown, with its own voice, at normal speed."""
    sc = scene()
    return dict(scene=scene, name=sc.name, va=sc.voice_at, end=sc.duration - sc.voice_at, goal=goal, headline=headline, cam=cam, boards=boards)


def anchors(seg):
    return seg.get('anchors') or [(-seg['va'], -seg['va']), (seg['end'], seg['end'])]


def shift_words(words, gaps):
    out = []
    for w in words:
        d = sum(g for t, g in gaps if w['start'] >= t)
        out.append(dict(w, start=w['start'] + d, end=w['end'] + d))
    return out


def mapL(seg, s):
    an = anchors(seg)
    xs = [a[0] for a in an]
    i = bisect.bisect_right(xs, s) - 1  # last anchor with x <= s (so duplicate x = hard cut to the later one)
    if i < 0:
        return an[0][1] + (s - an[0][0])
    if i >= len(an) - 1:
        return an[-1][1] + (s - an[-1][0])
    (x0, y0), (x1, y1) = an[i], an[i + 1]
    if x1 - x0 < 1e-6:
        return y1
    return y0 + (y1 - y0) * (s - x0) / (x1 - x0)


def inv(seg, L):
    """first short time s where mapL crosses long time L (or None)"""
    an = anchors(seg)
    lo = -seg['va']
    for i in range(len(an) - 1):
        (x0, y0), (x1, y1) = an[i], an[i + 1]
        if x1 - x0 > 1e-6 and y0 <= L <= y1:
            s = x0 + (L - y0) * (x1 - x0) / (y1 - y0)
            if lo <= s <= seg['end']:
                return s
    return None


def build(seg):
    sc = seg['scene']()
    sc.hud = [o for o in sc.hud if o['type'] not in ('chip',)]
    if seg.get('kind') == 'hook':
        sc.hud = []
        sc.dim = [(-10, 100, 80)]
    if seg.get('kind') == 'outro':
        sc.hud = []
        sc.dim = [(-10, 100, 150)]
    for o in sc.hud:  # lift 16:9 callout positions into the vertical safe area
        if o['type'] == 'callout':
            o['y'] = 420 if o.get('y', 760) < 400 else 960 if FEED else 1180
            o['size'] = min(o.get('size', 46), 50)
    sc.vwords = shift_words(words(seg['name']), seg.get('gaps', []))
    if seg.get('cam'):
        sc.cam = seg['cam']
    return sc


# ------------------------------------------------------------------ short-only graphics
def big_line(img, s, t0, t1, text, y, size, col, slide=1):
    if not (t0 <= s <= t1):
        return
    a = fade(s, dict(t0=t0, t1=t1), 0.25, 0.3)
    k = ease((s - t0) / 0.3)
    sc_ = 1.25 - 0.25 * k
    f = fit(ANTON, size, text, W - 80)   # its resting size; it lands a little bigger
    f = f.font_variant(size=int(f.size * sc_))
    lay = Image.new('RGBA', (W, int(size * 1.8)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    put_text(d, (W / 2, lay.height / 2), text, f, col + (int(255 * a),), 'mm', 6, (0, 0, 0, int(220 * a)))
    img.alpha_composite(lay, (0, int(y - lay.height / 2)))


def score_card(img, s, t0, t1, y=700):
    if not (t0 <= s <= t1):
        return
    a = fade(s, dict(t0=t0, t1=t1), 0.4, 0.3)
    k = ease((s - t0) / 0.6)
    lay = Image.new('RGBA', (980, 470), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, 980, 400], radius=28, fill=(10, 12, 20, int(230 * a)), outline=(255, 214, 0, int(200 * a)), width=4)
    badge(d, 150, 190, int(95 * k + 1), 'home'); badge(d, 830, 190, int(95 * k + 1), 'away')
    put_text(d, (490, 70), 'FULL TIME', font(BCB, 44), (255, 214, 0, int(255 * a)), 'mm')
    put_text(d, (490, 195), '{} - {}'.format(*CFG['score']), font(ANTON, 170), (255, 255, 255, int(255 * a)), 'mm', 4, (0, 0, 0, int(150 * a)))
    put_text(d, (490, 330), f"{HOME['name']}  vs  {AWAY['name']}", fit(BCB, 48, f"{HOME['name']}  vs  {AWAY['name']}", 920), (255, 255, 255, int(255 * a)), 'mm')
    d.rounded_rectangle([110, 410, 870, 466], radius=12, fill=HOME_COL + (int(235 * a),))
    put_text(d, (490, 438), CFG['occasion_short'], fit(BCB, 34, CFG['occasion_short'], 720), (255, 255, 255, int(255 * a)), 'mm')
    img.alpha_composite(lay, (int(W / 2 - 490), int(y + (1 - k) * 60)))


def spots(minutes, x0, x1, full_time, gap=38):
    """Where the goals sit on the line: at their minute, pushed apart when two are close, and never past the ends."""
    n = len(minutes)
    gap = min(gap, (x1 - x0) / max(1, n - 1))
    xs = [x0 + (x1 - x0) * min(m, full_time) / full_time for m in minutes]
    for i in range(1, n):
        xs[i] = max(xs[i], xs[i - 1] + gap)
    for i in reversed(range(n)):
        xs[i] = min(xs[i], x1 - gap * (n - 1 - i))
    return xs


def goal_tracker(img, idx, scored, s, a=1.0):
    """timeline strip of the goals under the chip; current goal pulses"""
    x0, x1, y = 90, W - 90, 290
    extra = CFG.get('extra_time') or any(g['at'] > 90 and '90+' not in g['minute'] for g in GOALS)   # 90+8' is not extra time
    full_time = 120 if extra else 95 if any(g['at'] > 90 for g in GOALS) else 90
    at = spots([g['at'] for g in GOALS], x0, x1, full_time)
    lay = Image.new('RGBA', (W, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([40, 8, W - 40, 112], radius=18, fill=(10, 12, 20, int(190 * a)))
    d.line([(x0, 48), (x1, 48)], fill=(255, 255, 255, int(110 * a)), width=4)
    hx = x0 + (x1 - x0) * 45 / full_time
    d.line([(hx, 34), (hx, 62)], fill=(255, 255, 255, int(150 * a)), width=3)
    here = at[idx] if idx < len(GOALS) else -999
    if abs(here - hx) > 80:
        put_text(d, (hx, 90), 'HT', font(BCB, 26), (200, 200, 210, int(255 * a)), 'mm')
    if abs(here - x0) > 60:
        put_text(d, (x0, 90), "0'", font(BCB, 24), (160, 165, 180, int(255 * a)), 'mm')
    if abs(here - x1) > 90:
        put_text(d, (x1, 90), f"{full_time if full_time != 95 else '90+'}'", font(BCB, 24), (160, 165, 180, int(255 * a)), 'mm')
    for i, g in enumerate(GOALS):
        m, team = g['minute'], g['team']
        gx = at[i]
        col = HOME_UI if team.startswith('home') else AWAY_UI
        done = i < idx or (i == idx and scored)
        r = 15
        if i == idx:
            r = 15 + 4 * (0.5 + 0.5 * math.sin(s * 7))
            d.ellipse([gx - r - 7, 48 - r - 7, gx + r + 7, 48 + r + 7], outline=col + (int(200 * a),), width=3)
        if done:
            d.ellipse([gx - r, 48 - r, gx + r, 48 + r], fill=col + (int(255 * a),), outline=(255, 255, 255, int(255 * a)), width=3)
        else:
            d.ellipse([gx - r, 48 - r, gx + r, 48 + r], fill=(40, 44, 60, int(255 * a)), outline=(200, 200, 210, int(200 * a)), width=3)
        if i == idx:
            put_text(d, (min(max(gx, 80), W - 100), 90), m, font(ANTON, 30), (255, 255, 255, int(255 * a)), 'mm')
    img.alpha_composite(lay, (0, y - 48))


def wipe(img, s, s0):
    dt = s - s0
    if 0 <= dt < 0.36:
        k = ease(dt / 0.36)
        d = ImageDraw.Draw(img)
        x = -700 + k * (W + 2600)
        d.polygon([(x - 1700, 0), (x, 0), (x - 600, H), (x - 2300, H)], fill=HOME_COL + (255,))
        d.polygon([(x, 0), (x + 90, 0), (x - 510, H), (x - 600, H)], fill=(255, 214, 0, 255))


def stat_card(img, s, t0, t1, rows, verdict=None, y=520):
    """rows: (label, home text, away text, home value, away value, show at, (highlight from, to)); verdict: (time, text)"""
    if not (t0 <= s <= t1):
        return
    a = fade(s, dict(t0=t0, t1=t1), 0.4, 0.3)
    Wp, Hp = 960, 500
    lay = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, Wp, Hp], radius=24, fill=(10, 12, 20, int(235 * a)))
    badge(d, 80, 70, 42, 'home'); badge(d, Wp - 80, 70, 42, 'away')
    put_text(d, (Wp / 2, 70), 'MATCH STATS', font(ANTON, 60), (255, 255, 255, int(255 * a)), 'mm')
    for i, (lab, av, bv, an, bn, ts, hl) in enumerate(rows):
        yy = 170 + i * 130
        k = ease((s - ts) / 0.7)
        if k <= 0:
            continue
        glow = hl is not None and hl[0] <= s <= hl[1]
        if glow:
            d.rounded_rectangle([20, yy - 34, Wp - 20, yy + 88], radius=16, fill=(255, 214, 0, int(40 * a)), outline=(255, 214, 0, int(200 * a)), width=3)
        put_text(d, (Wp / 2, yy), lab, font(BCB, 38), (230, 230, 240, int(255 * a * k)), 'mm')
        tot = max(1e-6, an + bn)
        bw = Wp - 300
        bx = 150
        wa = bw * an / tot * k
        d.rounded_rectangle([bx, yy + 40, bx + bw, yy + 72], radius=10, fill=(50, 54, 70, int(255 * a)))
        d.rounded_rectangle([bx, yy + 40, bx + wa, yy + 72], radius=10, fill=HOME_UI + (int(255 * a),))
        d.rounded_rectangle([bx + bw - bw * bn / tot * k, yy + 40, bx + bw, yy + 72], radius=10, fill=AWAY_UI + (int(255 * a),))
        put_text(d, (75, yy + 56), str(av), font(ANTON, 54), (255, 255, 255, int(255 * a * k)), 'mm')
        put_text(d, (Wp - 75, yy + 56), str(bv), font(ANTON, 54), (255, 214, 0, int(255 * a * k)), 'mm')
    if verdict and s >= verdict[0]:
        k = ease((s - verdict[0]) / 0.4)
        d.rounded_rectangle([60, 424, Wp - 60, 480], radius=12, fill=(219, 30, 30, int(240 * a * k)))
        put_text(d, (Wp / 2, 452), verdict[1], font(ANTON, 38), (255, 255, 255, int(255 * a * k)), 'mm', width=Wp - 160)
    img.alpha_composite(lay, (int(W / 2 - Wp / 2), y))


def players_card(img, s, t0, t1, rows, y=470):
    """rows: (player id, stat line, show at)"""
    if not (t0 <= s <= t1):
        return
    a = fade(s, dict(t0=t0, t1=t1), 0.3, 0.3)
    Wp, Hp = 960, 130 + 190 * len(rows)
    lay = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, Wp, Hp], radius=24, fill=(10, 12, 20, int(235 * a)))
    put_text(d, (Wp / 2, 66), 'PLAYER STATS', font(ANTON, 60), (255, 255, 255, int(255 * a)), 'mm')
    for i, (pid, line, ts) in enumerate(rows):
        k = ease((s - ts) / 0.4)
        if k <= 0:
            continue
        yy = 130 + i * 190
        team, num, name = PLAYERS[pid][:3]
        col = HOME_COL if team.startswith('home') else AWAY_COL
        d.rounded_rectangle([30, yy, Wp - 30, yy + 170], radius=18, fill=(30, 34, 50, int(255 * a * k)))
        d.rounded_rectangle([30, yy, 190, yy + 170], radius=18, fill=col + (int(255 * a * k),))
        put_text(d, (110, yy + 87), str(num), font(ANTON, 100), (255, 255, 255, int(255 * a * k)), 'mm')
        put_text(d, (225, yy + 55), name, font(ANTON, 66), (255, 255, 255, int(255 * a * k)), 'lm', width=Wp - 275)
        put_text(d, (225, yy + 125), line, font(BCB, 40), (255, 214, 0, int(255 * a * k)), 'lm', width=Wp - 275)
    img.alpha_composite(lay, (int(W / 2 - Wp / 2), y))


def table_card(img, s, t0, t1, rows, title, note_right, y=560):
    """rows: (position, name, points, note, colour or None, show at)"""
    if not (t0 <= s <= t1):
        return
    a = fade(s, dict(t0=t0, t1=t1), 0.4, 0.3)
    Wp, Hp = 960, 520
    lay = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, Wp, Hp], radius=24, fill=(10, 12, 20, int(235 * a)))
    put_text(d, (40, 64), title, font(ANTON, 56), (255, 255, 255, int(255 * a)), 'lm', width=540)
    put_text(d, (Wp - 40, 64), note_right, font(BCB, 34), (180, 185, 200, int(255 * a)), 'rm', width=320)
    for i, (pos, nm, pts, note, col, ts) in enumerate(rows):
        k = ease((s - ts) / 0.4)
        if k <= 0:
            continue
        yy = 150 + i * 92
        if col:
            d.rounded_rectangle([20, yy - 38, Wp - 20, yy + 38 + (34 if note else 0)], radius=14, fill=col + (int(200 * a * k),))
        put_text(d, (70, yy), pos, font(ANTON, 50), (255, 255, 255, int(255 * a * k)), 'mm')
        put_text(d, (130, yy), nm, font(ANTON, 50), (255, 255, 255, int(255 * a * k)), 'lm', width=590)
        put_text(d, (Wp - 50, yy), pts, font(ANTON, 50), (255, 255, 255, int(255 * a * k)), 'rm')
        if note:
            put_text(d, (130, yy + 48), note, font(BCB, 30), (255, 255, 255, int(235 * a * k)), 'lm')
    img.alpha_composite(lay, (int(W / 2 - Wp / 2), y))


def follow_cta(img, s, t0, t1):
    if not (t0 <= s <= t1):
        return
    a = fade(s, dict(t0=t0, t1=t1), 0.3, 0.05)
    big_line(img, s, t0, t1, 'FULL TACTICAL BREAKDOWN', 620, 84, (255, 255, 255))
    big_line(img, s, t0 + 0.4, t1, 'ON THE CHANNEL', 730, 84, (255, 214, 0))
    k = ease((s - t0 - 0.8) / 0.4)
    if k <= 0:
        return
    pulse = 1 + 0.05 * math.sin((s - t0) * 8)
    bw, bh = int(520 * pulse * k), int(120 * pulse * k)
    if bw < 10:
        return
    lay = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, bw, bh], radius=bh // 2, fill=(219, 0, 7, int(250 * a)))
    put_text(d, (bw / 2, bh / 2), 'FOLLOW', font(ANTON, 70 * pulse * k), (255, 255, 255, int(255 * a)), 'mm')
    img.alpha_composite(lay, (int(W / 2 - bw / 2), int(900 - bh / 2)))


def headline(img, s, seg):
    h = seg.get('headline')
    h = h(s) if callable(h) else h
    if not h:
        return
    small, big, col = h[:3]
    t0 = h[3] if len(h) > 3 else -seg['va']
    if s < t0:
        return
    k = ease((s - t0) / 0.35)
    lay = Image.new('RGBA', (W, 142), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([40, 0, W - 40, 138], radius=16, fill=(10, 12, 20, 232))
    d.rounded_rectangle([40, 0, 56, 138], radius=6, fill=col + (255,))
    put_text(d, (78, 26), small, font(BCB, 34), (255, 214, 0, 255), 'lm', width=W - 150)
    put_text(d, (78, 88), big, font(ANTON, 78), (255, 255, 255, 255), 'lm', width=W - 150)
    img.alpha_composite(lay, (int(-(1 - k) * 120), 100))


def frame(seg, sc, R, groups, s):
    L = mapL(seg, s)
    img, cam, t = R.frame(sc, L)
    on_board = any([draw_board(img, sc, R, L, *b) for b in seg.get('boards') or ()])
    draw_hud(img, sc, L, None, skip=('freeze', 'slowmo') if on_board else ())
    if seg.get('goal') is not None and not TOPIC:
        gst = [t_ for t_, _ in sc.score_changes]
        scored = bool(gst) and L >= gst[-1]
        goal_tracker(img, seg['goal'], scored, s)
    if seg.get('draw'):
        seg['draw'](img, s)
    headline(img, s, seg)
    subtitles(img, s, groups)
    wipe(img, s, -seg['va'])
    return img


def seg_frames(seg):
    return int(round((seg['va'] + seg['end']) * FPS))
