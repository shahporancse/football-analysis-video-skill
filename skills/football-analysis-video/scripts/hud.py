"""Screen-space broadcast graphics."""
import math, functools, re
from PIL import Image, ImageDraw
from config import CFG, FEED, HOME, AWAY, TOPIC, say
from engine import *
from engine import _rgb
from timeline import ease, lerp, fade, rounded_panel

@functools.lru_cache(maxsize=4096)
def shrink(f, text, width):
    """The same font, smaller if `text` would be wider than `width`."""
    while f.size > 12 and f.getlength(text) > width:
        f = f.font_variant(size=f.size - 1)
    return f

def put_text(d, xy, s, f, fill, anchor='la', stroke=0, sf=(0, 0, 0), width=None):
    """Text in the match's language. It gets smaller rather than run past `width`, or past the edge of what it is drawn on."""
    s, w = say(s), d.im.size[0]
    room = {'l': w - xy[0], 'r': xy[0], 'm': 2 * min(xy[0], w - xy[0])}.get(anchor[0], w) - 6 - stroke
    if room > 40:   # less than that is a graphic on its way in or out
        f = shrink(f, s, int(min(room, width or room)))
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)

def fit(name, size, text, width):
    """The font at `size`, or smaller if the text would be wider than `width`."""
    text = say(text)
    while size > 12 and font(name, size).getlength(text) > width:
        size -= 1
    return font(name, size)

def badge(d, cx, cy, r, team):
    col = HOME_COL if team.startswith('home') else AWAY_COL
    ring = (255, 255, 255) if team.startswith('home') or sum(AWAY_TRIM) < 150 else AWAY_TRIM
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=ring, width=max(2, r // 10))
    put_text(d, (cx, cy + 1), (HOME if team == 'home' else AWAY)['code'], font(ANTON, r * 0.8), (255, 255, 255), 'mm')

def scorebug(img, sc, st):
    score = sc.score
    for t_, s_ in sc.score_changes:
        if st >= t_:
            score = s_
    minute = sc.minute
    for t_, m_ in getattr(sc, 'minute_changes', []):
        if st >= t_:
            minute = m_
    lay = Image.new('RGBA', (520, 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, 420, 58], radius=10, fill=(12, 14, 22, 235))
    d.rounded_rectangle([0, 0, 110, 58], radius=10, fill=HOME_COL)
    d.rectangle([90, 0, 110, 58], fill=HOME_COL)
    put_text(d, (55, 29), HOME['code'], font(ANTON, 34), (255, 255, 255), 'mm')
    put_text(d, (160, 29), f'{score[0]} - {score[1]}', font(ANTON, 38), (255, 255, 255), 'mm')
    d.rectangle([210, 0, 320, 58], fill=AWAY_COL)
    d.rectangle([210, 52, 320, 58], fill=AWAY_TRIM)
    put_text(d, (265, 29), AWAY['code'], font(ANTON, 34), (255, 255, 255), 'mm')
    put_text(d, (370, 29), minute, fit(BCB, 34, minute, 88), (255, 214, 0), 'mm')
    img.alpha_composite(lay, (40, 34))

@functools.lru_cache(maxsize=1)
def channel_tag():
    lay = Image.new('RGBA', (420, 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, 400, 48], radius=8, fill=(12, 14, 22, 200))
    d.rectangle([0, 0, 10, 48], fill=HOME_COL)
    put_text(d, (24, 24), CFG['channel']['name'], fit(BCB, 30, CFG['channel']['name'], 266), (255, 255, 255), 'lm')
    put_text(d, (300, 24), CFG['channel']['episode'], fit(BCB, 26, CFG['channel']['episode'], 90), (255, 214, 0), 'lm')
    return lay

def section_chip(img, st, o):
    a = fade(st, o, 0.4, 0.4)
    slide = (1 - ease((st - o['t0']) / 0.5)) * -60
    most = W - (100 if VERT else 1000)   # between the scorebug and the channel tag
    f1 = fit(ANTON, 44, o['title'], most); f2 = fit(BCB, 30, o.get('sub', ''), most)
    w1 = f1.getlength(say(o['title'])); w2 = f2.getlength(say(o.get('sub', '')))
    w = int(max(w1, w2) + 80)
    lay = Image.new('RGBA', (w, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, w, 64], radius=10, fill=o.get('col', HOME_COL) + (int(240 * a),))
    put_text(d, (w / 2, 34), o['title'], f1, (255, 255, 255, int(255 * a)), 'mm')
    if o.get('sub'):
        d.rounded_rectangle([20, 64, w - 20, 108], radius=8, fill=(12, 14, 22, int(225 * a)))
        put_text(d, (w / 2, 86), o['sub'], f2, (255, 255, 255, int(255 * a)), 'mm')
    img.alpha_composite(lay, (int(W / 2 - w / 2), int((130 if VERT else 30) + slide)))

def freeze_badge(img, st, o, label='PAUSED'):
    a = fade(st, o, 0.2, 0.2)
    lay = Image.new('RGBA', (300, 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    blink = 0.6 + 0.4 * (math.sin(st * 6) > 0)
    d.rounded_rectangle([0, 0, 280, 56], radius=10, fill=(12, 14, 22, int(225 * a)))
    if label == 'PAUSED':
        d.rectangle([22, 14, 32, 42], fill=(255, 214, 0, int(255 * a * blink)))
        d.rectangle([40, 14, 50, 42], fill=(255, 214, 0, int(255 * a * blink)))
    else:
        d.polygon([(22, 14), (22, 42), (44, 28)], fill=(255, 214, 0, int(255 * a)))
        d.polygon([(40, 14), (40, 42), (62, 28)], fill=(255, 214, 0, int(255 * a)))
    put_text(d, (76, 28), label, font(BCB, 34), (255, 255, 255, int(255 * a)), 'lm')
    img.alpha_composite(lay, (W - 340, 372 if VERT else 100))  # below the headline and goal tracker in 9:16

def goal_banner(img, st, o):
    dt = st - o['t0']
    a = fade(st, o, 0.15, 0.4)
    sc_ = 0.6 + 0.4 * ease(dt / 0.35) + (0.08 * math.sin(dt * 10) * math.exp(-dt * 3))
    team = o['team']
    col = HOME_COL if team.startswith('home') else AWAY_COL
    lay = Image.new('RGBA', (900, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.polygon([(60, 20), (880, 20), (840, 170), (20, 170)], fill=col + (int(240 * a),))
    if team == 'away':
        d.polygon([(20, 160), (840, 160), (838, 170), (20, 170)], fill=AWAY_TRIM + (int(240 * a),))
    put_text(d, (450, 96), 'GOAL!', font(ANTON, 130), (255, 255, 255, int(255 * a)), 'mm', 4, (0, 0, 0, int(120 * a)))
    d.polygon([(100, 176), (800, 176), (780, 246), (120, 246)], fill=(12, 14, 22, int(235 * a)))
    put_text(d, (450, 212), o['text'], font(BCB, 48), (255, 214, 0, int(255 * a)), 'mm', width=630)
    lay = lay.resize((int(900 * sc_), int(300 * sc_)), Image.BILINEAR)
    img.alpha_composite(lay, (int(W / 2 - lay.width / 2), int(H * (0.42 if FEED else 0.30 if VERT else 0.36) - lay.height / 2)))

def flash(img, st, t0):
    dt = st - t0
    if 0 <= dt < 0.35:
        img.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(200 * (1 - dt / 0.35)))))

def var_panel(img, st, o):
    a = fade(st, o, 0.3, 0.3)
    lay = Image.new('RGBA', (760, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, 760, 250], radius=16, fill=(10, 12, 40, int(235 * a)), outline=(80, 160, 255, int(255 * a)), width=4)
    put_text(d, (40, 40), 'VAR CHECK', font(ANTON, 64), (255, 255, 255, int(255 * a)), 'lm')
    put_text(d, (40, 100), o['text'], font(BCB, 36), (150, 200, 255, int(255 * a)), 'lm', width=680)
    prog = min(1, (st - o['t0']) / max(0.1, o['decide'] - o['t0']))
    d.rounded_rectangle([40, 150, 720, 172], radius=11, fill=(40, 50, 90, int(255 * a)))
    d.rounded_rectangle([40, 150, 40 + 680 * prog, 172], radius=11, fill=(80, 160, 255, int(255 * a)))
    if st >= o['decide']:
        k = ease((st - o['decide']) / 0.25)
        d.rounded_rectangle([40, 186, 720, 240], radius=10, fill=(30, 200, 90, int(255 * a * k)))
        put_text(d, (380, 213), o.get('decision', 'DECISION: PENALTY'), font(ANTON, 40), (255, 255, 255, int(255 * a * k)), 'mm', width=650)
    else:
        dots = '.' * (int(st * 3) % 4)
        put_text(d, (40, 213), 'CHECKING' + dots, font(BCB, 36), (255, 255, 255, int(200 * a)), 'lm')
    img.alpha_composite(lay, (int(W / 2 - 380), int(H * 0.30)))

def sub_panel(img, st, o):
    a = fade(st, o, 0.35, 0.35)
    slide = (1 - ease((st - o['t0']) / 0.45)) * 500
    team = o['team']
    col = HOME_COL if team.startswith('home') else AWAY_COL
    n = max(len(o['on']), len(o.get('off', [])))
    h = 90 + 52 * n
    lay = Image.new('RGBA', (560, h + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, 540, h], radius=14, fill=(12, 14, 22, int(235 * a)))
    d.rounded_rectangle([0, 0, 540, 64], radius=14, fill=col + (int(250 * a),))
    put_text(d, (24, 32), 'SUBSTITUTION' + ('S' if len(o['on']) > 1 else '') + ('  ·  ' + (HOME if team == 'home' else AWAY).get('short', TEAM[team]['name'])), font(ANTON, 34), (255, 255, 255, int(255 * a)), 'lm', width=492)
    for i, pid in enumerate(o['on']):
        y = 92 + i * 52
        d.polygon([(28, y + 8), (44, y - 8), (60, y + 8)], fill=(60, 220, 110, int(255 * a)))
        put_text(d, (76, y), f"{PLAYERS[pid][1]}  {PLAYERS[pid][2]}", font(BCB, 36), (255, 255, 255, int(255 * a)), 'lm', width=204 if o.get('off') else 440)
    for i, pid in enumerate(o.get('off', [])):
        y = 92 + i * 52
        d.polygon([(290, y - 8), (306, y + 8), (322, y - 8)], fill=(255, 80, 80, int(255 * a)))
        put_text(d, (338, y), f"{PLAYERS[pid][1]}  {PLAYERS[pid][2]}", font(BCB, 36), (200, 200, 210, int(255 * a)), 'lm', width=190)
    img.alpha_composite(lay, (int(W - 580 + slide), 430 if VERT else 180))   # below the headline and goal tracker in 9:16

def formation_panel(img, st, o):
    a = fade(st, o, 0.35, 0.35)
    team = o['team']
    col = HOME_COL if team.startswith('home') else AWAY_COL
    lay = Image.new('RGBA', (640, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, 620, 130], radius=14, fill=(12, 14, 22, int(230 * a)))
    d.rounded_rectangle([0, 0, 16, 130], radius=6, fill=col + (int(255 * a),))
    badge(d, 70, 65, 40, team)
    put_text(d, (130, 42), o['name'], font(ANTON, 40), (255, 255, 255, int(255 * a)), 'lm', width=470)
    put_text(d, (130, 92), o['text'], font(BCB, 34), (255, 214, 0, int(255 * a)), 'lm', width=470)
    x = 40 if o.get('side', 'L') == 'L' else W - 660
    img.alpha_composite(lay, (x, 430 if VERT else 120))

def stats_panel(img, st, o):
    a = fade(st, o, 0.5, 0.5)
    rows = o['rows']  # (label, a_val, b_val, a_num, b_num, t_show)
    Wp, Hp = 1100, 120 + 112 * len(rows)
    lay = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, Wp, Hp], radius=20, fill=(10, 12, 20, int(235 * a)))
    badge(d, 70, 60, 36, 'home'); badge(d, Wp - 70, 60, 36, 'away')
    put_text(d, (Wp / 2, 60), 'MATCH STATS', font(ANTON, 52), (255, 255, 255, int(255 * a)), 'mm')
    for i, (lab, av, bv, an, bn, ts, hl) in enumerate(rows):
        y = 140 + i * 112
        k = ease((st - ts) / 0.8)
        if k <= 0:
            continue
        glow = hl is not None and hl[0] <= st <= hl[1]
        if glow:
            d.rounded_rectangle([20, y - 18, Wp - 20, y + 86], radius=12, fill=(255, 214, 0, int(50 * a)), outline=(255, 214, 0, int(255 * a)), width=3)
        put_text(d, (Wp / 2, y + 6), lab, font(BCB, 34), (200, 205, 220, int(255 * a * k)), 'mm')
        bw = (Wp - 380) / 2
        la, lb = (bw * v / max(an, bn, 1e-6) * k for v in (an, bn))   # the longer bar is full; 0-0 has none
        d.rounded_rectangle([Wp / 2 - 10 - la, y + 40, Wp / 2 - 10, y + 66], radius=8, fill=HOME_UI + (int(255 * a),))
        d.rounded_rectangle([Wp / 2 + 10, y + 40, Wp / 2 + 10 + lb, y + 66], radius=8, fill=AWAY_UI + (int(255 * a),))
        def fmt(v, n):
            if isinstance(v, str):
                return v
            return f'{v * k:.2f}' if isinstance(v, float) else f'{int(round(v * k))}'
        put_text(d, (40, y + 53), fmt(av, an), font(ANTON, 52), (255, 255, 255, int(255 * a * k)), 'lm')
        put_text(d, (Wp - 40, y + 53), fmt(bv, bn), font(ANTON, 52), (255, 255, 255, int(255 * a * k)), 'rm')
    img.alpha_composite(lay, (int(W / 2 - Wp / 2), int(H / 2 - Hp / 2 - 40)))

def callout(img, st, o):
    a = fade(st, o, 0.3, 0.3)
    slide = (1 - ease((st - o['t0']) / 0.4)) * 40
    f = fit(ANTON, o.get('size', 46), o['text'], W - 160)
    tw = f.getlength(say(o['text']))
    w = int(tw + 60)
    lay = Image.new('RGBA', (w, 90), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    bg = o.get('bg', (255, 214, 0)); fg = o.get('fg', (10, 10, 10))
    d.polygon([(14, 0), (w, 0), (w - 14, 76), (0, 76)], fill=bg + (int(245 * a),))
    put_text(d, (w / 2, 38), o['text'], f, fg + (int(255 * a),), 'mm')
    x = o.get('x', W / 2) - w / 2
    img.alpha_composite(lay, (int(x), int(o.get('y', 760) + slide)))

def title_card(img, st, o):
    """intro score card"""
    a = fade(st, o, 0.6, 0.5)
    k = ease((st - o['t0']) / 0.9)
    lay = Image.new('RGBA', (1400, 460), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 60, 1400, 360], radius=26, fill=(10, 12, 20, int(225 * a)))
    badge(d, 170, 210, int(95 * k + 1), 'home'); badge(d, 1230, 210, int(95 * k + 1), 'away')
    put_text(d, (700, 150), f"{HOME['name']}  vs  {AWAY['name']}", fit(BCB, 54, f"{HOME['name']}  vs  {AWAY['name']}", 820), (255, 255, 255, int(255 * a)), 'mm')
    put_text(d, (700, 250), '{}  -  {}'.format(*CFG['score']), font(ANTON, 150), (255, 255, 255, int(255 * a)), 'mm')
    d.rounded_rectangle([250, 380, 1150, 440], radius=12, fill=HOME_COL + (int(235 * a),))
    put_text(d, (700, 410), CFG['occasion'], fit(BCB, 32, CFG['occasion'], 870), (255, 255, 255, int(255 * a)), 'mm')
    img.alpha_composite(lay, (int(W / 2 - 700), int(H * 0.40 - 230 + (1 - k) * 40)))

def kinetic(img, st, o):
    """big kinetic lines; o['lines']: list of (t, text, color)"""
    a_all = fade(st, o, 0.3, 0.4)
    y = o.get('y', 380)
    for i, (t0, txt, col) in enumerate(o['lines']):
        if st < t0:
            continue
        k = ease((st - t0) / 0.35)
        f = font(ANTON, o.get('size', 96))
        lay = Image.new('RGBA', (W - 80, 140), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        put_text(d, (lay.width / 2, 70), txt, f, col + (int(255 * a_all * k),), 'mm', 5, (0, 0, 0, int(200 * a_all * k)))
        img.alpha_composite(lay, (int(40 + (1 - k) * 120), int(y + i * 120)))

def table_panel(img, st, o):
    a = fade(st, o, 0.5, 0.5)
    rows = [(p, n, note, _rgb(c) if c else None) for p, n, note, c in o['rows']]
    Wp, Hp = 980, 140 + 84 * len(rows)
    lay = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, Wp, Hp], radius=20, fill=(10, 12, 20, int(235 * a)))
    put_text(d, (40, 64), o.get('title', 'LEAGUE TABLE'), font(ANTON, 50), (255, 255, 255, int(255 * a)), 'lm', width=500)
    put_text(d, (Wp - 40, 64), o.get('note', ''), font(BCB, 30), (180, 185, 200, int(255 * a)), 'rm', width=380)
    for i, (pos, name, note, col) in enumerate(rows):
        ts = o['t0'] + 0.4 + i * 0.25 if i < 2 else o['t0'] + o.get('bottom_at', 3.5) + (i - 2) * 0.25
        k = ease((st - ts) / 0.4)
        if k <= 0:
            continue
        y = 130 + i * 84
        if col:
            d.rounded_rectangle([24, y, Wp - 24, y + 70], radius=10, fill=col + (int(200 * a * k),))
        put_text(d, (70, y + 35), pos, font(ANTON, 40), (255, 255, 255, int(255 * a * k)), 'mm')
        put_text(d, (130, y + 35), name, font(BCB, 42), (255, 255, 255, int(255 * a * k)), 'lm', width=430 if note else 800)
        if note:
            put_text(d, (Wp - 50, y + 35), note, font(BCB, 34), (255, 255, 255, int(255 * a * k)), 'rm', width=350)
    img.alpha_composite(lay, (int(W / 2 - Wp / 2), int(H / 2 - Hp / 2 - 60)))

def endcard(img, st, o):
    a = fade(st, o, 0.5, 0.01)
    k = ease((st - o['t0']) / 0.6)
    img.alpha_composite(Image.new('RGBA', (W, H), (8, 10, 18, int(200 * a))))
    d = ImageDraw.Draw(img)
    put_text(d, (W / 2, 150), 'WHO WAS YOUR MAN OF THE MATCH?', font(ANTON, 76), (255, 255, 255, int(255 * a)), 'mm', 4, (0, 0, 0))
    cands = o['cands']
    n = len(cands)
    step = min(400, (W - 40) / n)
    for i, (pid, sub) in enumerate(cands):
        ki = ease((st - o['t0'] - 0.25 * i) / 0.5)
        if ki <= 0:
            continue
        cx = W / 2 + (i - (n - 1) / 2) * step
        cy = 480 + (1 - ki) * 60
        team = team_of(pid)
        col = HOME_COL if team.startswith('home') else AWAY_COL
        card = Image.new('RGBA', (340, 470), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([0, 0, 339, 469], radius=20, fill=col + (235,), outline=(255, 214, 0), width=4)
        sp = sprite(pid, 'celebrate', 0, False, 300)
        card.alpha_composite(sp, (int(170 - sp.width / 2), 20))
        cd.rounded_rectangle([14, 340, 325, 455], radius=14, fill=(12, 14, 22, 240))
        put_text(cd, (170, 375), f'{PLAYERS[pid][1]}  {PLAYERS[pid][2]}', font(ANTON, 40), (255, 255, 255), 'mm', width=290)
        put_text(cd, (170, 425), sub, font(BCB, 30), (255, 214, 0), 'mm', width=290)
        if step < 360:
            card = card.resize((int(340 * step / 360), int(470 * step / 360)), Image.LANCZOS)
        img.alpha_composite(card, (int(cx - card.width / 2), int(cy - card.height / 2)))
    # subscribe button
    if st >= o['sub_at']:
        ks = ease((st - o['sub_at']) / 0.35)
        press = 1 - 0.08 * math.exp(-((st - o['sub_at'] - 1.0) * 6) ** 2)
        bw, bh = int(460 * press), int(100 * press)
        bx, by = W / 2 - bw / 2, 770
        done = st > o['sub_at'] + 1.0
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=50, fill=((90, 90, 100) if done else (230, 20, 30)) + (int(255 * ks),))
        put_text(d, (W / 2, by + bh / 2), 'SUBSCRIBED' if done else 'SUBSCRIBE', font(ANTON, 52), (255, 255, 255, int(255 * ks)), 'mm')
        # cursor
        cx_, cy_ = W / 2 + 140 + (1 - ease((st - o['sub_at']) / 0.9)) * 300, by + 70 + (1 - ease((st - o['sub_at']) / 0.9)) * 120
        d.polygon([(cx_, cy_), (cx_, cy_ + 46), (cx_ + 12, cy_ + 34), (cx_ + 22, cy_ + 54), (cx_ + 30, cy_ + 50), (cx_ + 20, cy_ + 30), (cx_ + 36, cy_ + 30)], fill=(255, 255, 255), outline=(0, 0, 0), width=2)

# ------------------------------------------------------------ subtitles
def build_caption_groups(words, offset):
    groups, cur = [], []
    for w in words:
        if w['text'].startswith('['):
            continue
        cur.append(w)
        txt = w['text']
        if len(cur) >= (3 if VERT else 5) or txt.endswith(('.', '!', '?', ',', '।')) and len(cur) >= 3 or txt.endswith(('.', '!', '?', '।')):
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    out = []
    for i, g in enumerate(groups):
        t0 = g[0]['start'] + offset
        t1 = (groups[i + 1][0]['start'] + offset) if i + 1 < len(groups) else g[-1]['start'] + offset + 1.0
        t1 = min(t1, g[-1]['start'] + offset + 1.2)
        out.append((t0, t1, [(w['text'], w['start'] + offset) for w in g]))
    return out

def subtitles(img, st, groups):
    for t0, t1, ws in groups:
        if t0 <= st <= t1:
            f = font(ANTON, 76 if VERT else 58)
            words = [w.upper().replace('...', '') for w, _ in ws]
            space = f.getlength(' ')
            widths = [f.getlength(w) for w in words]
            total = sum(widths) + space * (len(words) - 1)
            x = W / 2 - total / 2
            y = (1150 if FEED else int(H * 0.73)) if VERT else 985
            d = ImageDraw.Draw(img)
            k = ease((st - t0) / 0.12)
            for (w, ws_), wd, txt in zip(ws, widths, words):
                active = ws_ <= st
                col = (255, 214, 0) if active and st - ws_ < 0.45 else (255, 255, 255)
                d.text((x, y - 4 * (1 - k)), txt, font=f, fill=col + (int(255 * k),), anchor='ls', stroke_width=6, stroke_fill=(0, 0, 0, int(255 * k)))
                x += wd + space
            break

def draw_hud(img, sc, st, groups, skip=()):
    for o in sc.hud:
        if not (o['t0'] <= st <= o['t1']) or o['type'] in skip:
            continue
        typ = o['type']
        if typ == 'freeze':
            freeze_badge(img, st, o, 'PAUSED')
        elif typ == 'slowmo':
            freeze_badge(img, st, o, 'SLOW-MO')
        elif typ == 'goal':
            goal_banner(img, st, o)
        elif typ == 'var':
            var_panel(img, st, o)
        elif typ == 'sub':
            sub_panel(img, st, o)
        elif typ == 'formation':
            formation_panel(img, st, o)
        elif typ == 'stats':
            stats_panel(img, st, o)
        elif typ == 'callout':
            callout(img, st, o)
        elif typ == 'title':
            title_card(img, st, o)
        elif typ == 'kinetic':
            kinetic(img, st, o)
        elif typ == 'table':
            table_panel(img, st, o)
        elif typ == 'endcard':
            endcard(img, st, o)
        elif typ == 'chip':
            section_chip(img, st, o)
        elif typ == 'custom':
            o['fn'](img, st, o)
    if not TOPIC and getattr(sc, 'scorebug', True):
        scorebug(img, sc, st)
    img.alpha_composite(channel_tag(), (W - 440, 34))
    for t0 in sc.flashes:
        flash(img, st, t0)
    if groups:
        subtitles(img, st, groups)
