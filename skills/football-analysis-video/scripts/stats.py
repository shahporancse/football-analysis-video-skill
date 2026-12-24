"""Player-stat strip: the lower third shown while a goal is broken down. Data comes from match.json "strips"."""
import re
from PIL import Image, ImageDraw
from config import CFG, FEED, say
from engine import *
from timeline import ease, fade
from hud import fit, put_text

GOLD = (255, 214, 0)
WHITE = (255, 255, 255)
DARK = (10, 12, 20)

def _team_col(pid):
    return HOME_COL if team_of(pid) == 'home' else AWAY_COL


def counting(value, k):
    """The value on its way up from 0, written as match.json writes it: 2.54 stays 2.54, 89.5% stays 89.5%."""
    m = re.fullmatch(r'(\d+)(\.\d+)?(%?)', value.strip())
    if not m or k >= 1:
        return value
    places = len(m[2]) - 1 if m[2] else 0
    return f'{float(m[1] + (m[2] or "")) * k:.{places}f}{m[3]}'


def strip(img, st, o):
    """Bottom lower-third: number block, name + role, then stat chips that count up."""
    a = fade(st, o, 0.35, 0.3)
    if a <= 0:
        return
    k = ease((st - o['t0']) / 0.45)
    pid = o['pid']
    team, num, name = PLAYERS[pid][0], PLAYERS[pid][1], PLAYERS[pid][2]
    col = _team_col(pid)
    s = 1.18 if VERT else 1.0
    Wp = int((W - 80) if VERT else 1000)
    Hp = int(112 * s)
    out = Image.new('RGBA', (Wp, Hp + 44), (0, 0, 0, 0))
    lay = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, Wp, Hp], radius=16, fill=DARK + (int(238 * a),))
    d.rounded_rectangle([0, 0, int(118 * s), Hp], radius=16, fill=col + (int(255 * a),))
    d.rectangle([int(100 * s), 0, int(118 * s), Hp], fill=col + (int(255 * a),))
    put_text(d, (59 * s, Hp / 2 + 2), str(num), font(ANTON, int(70 * s)), WHITE + (int(255 * a),), 'mm')
    # head sprite
    sp = sprite_hi(pid, 'idle', 0).crop((56, 50, 246, 230))
    sp = sp.resize((int(96 * s), int(91 * s)), Image.LANCZOS)
    m = Image.new('L', sp.size, 0); ImageDraw.Draw(m).ellipse([0, 0, sp.width - 1, sp.height - 1], fill=255)
    bg = Image.new('RGBA', sp.size, (40, 44, 60, 255)); bg.alpha_composite(sp)
    bg.putalpha(Image.eval(m, lambda v: int(v * a)))
    lay.alpha_composite(bg, (int(128 * s), int((Hp - sp.height) / 2)))
    x = int(236 * s)
    n = max(3, len(o['stats']))
    most = Wp - x - 30 * s - 16 - n * 128 * s   # the name leaves room for the numbers
    f1, f2 = fit(ANTON, int(44 * s), name, most), fit(BCB, int(23 * s), o['tag'], most)
    put_text(d, (x, Hp * 0.36), name, f1, WHITE + (int(255 * a),), 'lm')
    put_text(d, (x, Hp * 0.74), o['tag'], f2, GOLD + (int(255 * a),), 'lm')
    nx = x + max(f1.getlength(say(name)), f2.getlength(say(o['tag']))) + 30 * s
    cw = (Wp - nx - 16) / n
    for i, (v, lab) in enumerate(o['stats']):
        kk = ease((st - o['t0'] - 0.35 - 0.25 * i) / 0.5)
        if kk <= 0:
            continue
        cx = nx + cw * i + cw / 2
        d.line([(nx + cw * i, 18 * s), (nx + cw * i, Hp - 18 * s)], fill=(70, 75, 95, int(255 * a)), width=2)
        put_text(d, (cx, Hp * 0.40), counting(str(v), kk), font(ANTON, int(50 * s)), WHITE + (int(255 * a * kk),), 'mm', width=cw - 14)
        put_text(d, (cx, Hp * 0.78), lab, font(BCB, int(20 * s)), (175, 180, 198, int(255 * a * kk)), 'mm', width=cw - 14)
    out.alpha_composite(lay, (0, 44))
    if o.get('extra') and st >= o['t0'] + 1.0:
        kk = ease((st - o['t0'] - 1.0) / 0.4)
        f = font(BCB, int(24 * s))
        tw = f.getlength(say(o['extra'])) + 36
        d2 = ImageDraw.Draw(out)
        d2.rounded_rectangle([int(118 * s) + 8, 4, int(118 * s) + 8 + tw, 38], radius=10, fill=GOLD + (int(240 * a * kk),))
        put_text(d2, (int(118 * s) + 8 + tw / 2, 21), o['extra'], f, DARK + (int(255 * a * kk),), 'mm')
    x0 = 40 - (1 - k) * 60
    y0 = (1160 if FEED else 1470) if VERT else 746
    img.alpha_composite(out, (int(x0), int(y0)))


def add_strip(sc):
    o = CFG.get('strips', {}).get(sc.name)
    if o:
        sc.addh(type='custom', fn=strip, **o)
