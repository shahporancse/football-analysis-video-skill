"""Three chances to stop Messi, drawn: 38 pictures in 50 seconds. Every picture is a function of film time t.

    python shots.py sheet out.jpg 1.0 2.5 ...      some moments next to each other
    python shots.py part 0 4 frames                every fourth picture of the film, as JPG. Start 0, 1, 2 and 3 side by side
"""
import cv2, functools
from film import *
import opening as O
HERE = os.path.dirname(os.path.abspath(__file__)); V = json.load(open(os.path.join(HERE, 'voice.json')))
RED, YEL, WHT, BLU = '#ff4d5e', '#ffd21f', '#ffffff', '#5cc8ff'
END = 49.8


def word(txt, n=1, after=0):
    """Film time at which this word is spoken."""
    w = [w[1] for r in V for w in r['words'] if w[1] >= after and w[0].strip('.,!?').lower() == txt.lower()]; return w[n - 1]


def lerp3(a, b, u): return np.array(a, float) * (1 - u) + np.array(b, float) * u
def big(im, s, t, t0, y=520, col=YEL, size=190, sub=None, t1=99):
    if t0 <= t < t1:
        a = min(1, (t1 - t) / .10); L.put(im, L.label(s, L.ANTON, size, col, ew=int(size * .06)), W / 2, y, a, L.pop(t, t0))
        if sub and t > t0 + .10: L.put(im, L.label(sub, L.BC, 62, WHT, ew=6), W / 2, y + size * .5 + 66, a)


def at_point(im, cam, p, s, col=WHT, a=1.0, size=52, up=2.15, dy=-34):
    q = cam.project((p[0], up, p[1]), W, H)
    if q and 40 < q[0] < W - 40 and 120 < q[1] < H - 100: L.put(im, L.label(s, L.ANTON, size, col, ew=6), q[0], q[1] + dy, a)


def x_mark(size, u):
    lay = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); m = int(size * .2); u1, u2 = min(1, u / .09), min(1, max(0, (u - .09) / .09)); w = int(size * .13)
    for col, ww in (((10, 12, 24, 255), w + max(4, size // 18)), ((229, 48, 74, 255), w)):
        d.line([m, m, m + (size - 2 * m) * u1, m + (size - 2 * m) * u1], fill=col, width=ww)
        if u2: d.line([size - m, m, size - m - (size - 2 * m) * u2, m + (size - 2 * m) * u2], fill=col, width=ww)
    return lay


def hud(im, t, state, score='2-2'): L.strip(im, 'RMA', score, 'FCB', '90+2', ('#f4f4f7', '#a5143c')); L.chances(im, state, t); return im
def rgba(a, **k): return Image.fromarray(L.grade(a, **k)).convert('RGBA')
def scene(cam, people, t, after=False, look_at=(44, -3), **k):
    """S.shoot with everything round the pitch. Before the goal the home crowd sings and waves; after it, nobody does."""
    A, B_ = crew(cam, t, look_at, shock=after); k['props'] = list(k.get('props', ())) + B_
    for n, v in (dict(cheer=0.0, stun=.62, flags=0.0, jump=0.0) if after else dict(cheer=.42, stun=0.0, flags=1.0, jump=.35)).items(): k.setdefault(n, v)
    if after: k['jump'] = 0.0
    return S.shoot(cam, list(people) + A, t=t, **k)


def draw(cam, T, t, people=None, skip=(), more={}, b=None, **k):
    """The match at time T through this camera."""
    k.setdefault('focus', (cam.at[0], cam.at[2])); q = ball(T) if b is None else b; k.setdefault('after', T > HIT + .60); return scene(cam, everyone(T, skip, more) if people is None else people, t, ball=tuple(q), spin=spin(T), look_at=(q[0], q[2]), **k)[0]


# ------------------------------------------------ 1: the clip becomes 3D
FZ, C0, C1, T1 = .50, .74, 1.36, 2.80
def tvcam(T):
    p, m = P3('ROB', T), P3('MAR', T); c = np.array([(p[0] + m[0]) / 2, .86, (p[1] + m[1]) / 2]); a, e = rad(34), rad(12.5); return Cam(c + 30 * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]), c, 6.6, near=15)


@functools.lru_cache(maxsize=2)
def still(): c = tvcam(T1); k = dict(lod=80, turf=(c.at[0], c.at[2], 13, 1.8)); return C.tv(draw(c, T1, .5, tv=True, lod=80), FZ), *S.shoot(c, everyone(T1), ball=tuple(ball(T1)), spin=spin(T1), t=.5, focus=(c.at[0], c.at[2]), **k)[:2]


def p_clip(u, t):
    if O.ON: T = T1 - .55 * (1 - u / C1); c = tvcam(T); return O.whip(rgba(draw(c, T, t, lod=80, turf=(c.at[0], c.at[2], 13, 1.8))), 1 - ss(0, .13, u))          # the real clip came before
    if u < C0:
        T = min(T1, T1 - FZ + u); return Image.fromarray(C.tv(draw(tvcam(T), T, t, tv=True, lod=80), min(u, FZ))).convert('RGBA')
    a, b, m = still(); return Image.fromarray(C.change(a, L.grade(b), m, (u - C0) / (C1 - C0))).convert('RGBA') if u < C1 else None


BEHIND = Cam((-18.2, .85, 16.5), (-12.9, 1.10, 14.45), 42)
def p_drop(u, t):          # the picture stands still while the camera comes down behind them
    k = ss(0, 1.45, u); a, b = tvcam(T1), BEHIND; at = lerp3(a.at, b.at, k); da, db = a.eye - a.at, b.eye - b.at; r = math.exp(lerp(math.log(np.linalg.norm(da)), math.log(np.linalg.norm(db)), ss(0, .55, k) ** .8)); f = lambda d: (math.atan2(d[0], d[2]), math.asin(d[1] / np.linalg.norm(d))); (y0, e0), (y1, e1) = f(da), f(db); y, e = lerp(y0, y1, k), lerp(e0, e1, ss(0, .8, k))
    eye = at + r * np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)]); size = lerp(math.tan(rad(a.fov / 2)) * np.linalg.norm(da), math.tan(rad(b.fov / 2)) * np.linalg.norm(db), k)
    c = Cam(eye, at, math.degrees(2 * math.atan(size / r)), near=max(.10, min(15, r - 12))); far = k < .45; return rgba(draw(c, T1, t, lod=80, turf=(c.at[0], c.at[2], 13, 1.8 + 6 * k) if far else None, grass=0 if far else 9))


# ------------------------------------------------ 2: three chances
SPOTS = [(2.8, 'ROB'), (7.6, 'GOM'), (10.9, 'MES')]
def three(t, u, cam, lit, out=()):
    pts = [P3(n, q) for q, n in SPOTS]; mk = [ring(*p, 2.4, RED if out and t >= out[i] else YEL, .95 * ss(lit[i], lit[i] + .2, t), .30) for i, p in enumerate(pts) if t > lit[i]]; im = rgba(draw(cam, 2.8, t, dim=.55 * ss(lit[0], lit[0] + .4, t), jump=.1, marks=mk, focus=(6, 3)))
    for i, p in enumerate(pts):
        q = cam.project((p[0], .2, p[1]), W, H)
        if t >= lit[i] and not (out and t >= out[i]): L.put(im, L.label(str(i + 1), L.ANTON, 150, YEL, ew=10), q[0], q[1] - 120, 1, L.pop(t, lit[i]))
        if out and t >= out[i]: L.put(im, x_mark(230, t - out[i]), q[0], q[1] - 120)
    return im


def over(k): return Cam((lerp(-54, -50, k), lerp(27, 26, k), lerp(16, 15, k)), (4, 0, 5.4), 46)
def p_pitch(u, t): c = Cam(lerp3((-34, 7, 22), (-54, 27, 16), ss(0, 1.5, u)), lerp3((-8, .8, 11), (4, 0, 5.4), ss(0, 1.4, u)), 46); return rgba(draw(c, 2.8, t, jump=.1, focus=(-6, 6)))
def p_three(u, t): a = word('stop') - .22; return three(t, u, over(.3 * u), (a, a + .28, a + .56))
def p_out(u, t): a = word('missed') + .05; return three(t, u, over(.45 + .2 * u), (0, 0, 0), (a, a + .34, a + .68))


# ------------------------------------------------ 3: stoppage time
@functools.lru_cache(maxsize=2)
def board():
    b = Image.new('RGB', (1200, 640), (10, 14, 32)); d = ImageDraw.Draw(b); f = L.font
    d.rectangle([0, 0, 1199, 639], outline=(70, 82, 120), width=16); d.rectangle([60, 70, 90, 330], fill=(244, 244, 247)); d.rectangle([1110, 70, 1140, 330], fill=(165, 20, 60))
    d.text((240, 200), 'RMA', font=f(L.ANTON, 150), fill='white', anchor='mm'); d.text((960, 200), 'FCB', font=f(L.ANTON, 150), fill='white', anchor='mm'); d.text((600, 196), '2-2', font=f(L.ANTON, 230), fill=(255, 210, 31), anchor='mm')
    d.text((600, 480), '90+2', font=f(L.ANTON, 190), fill=(255, 77, 94), anchor='mm'); a = np.asarray(b).copy(); a[::6] = (a[::6] * .72).astype('u1'); a[:, ::6] = (a[:, ::6] * .82).astype('u1'); return a


def p_score(u, t):
    k = ss(0, 1.8, u); c = Cam((lerp(20, 14, k), 5.5, lerp(6, 4, k)), (-52, 21, 0), lerp(46, 40, k), roll=lerp(-4, 0, k)); im = draw(c, 0, t, jump=.35, focus=(10, 4)); B_ = board(); w, h, x0, y0 = 19, 10.2, -56, 25
    q = np.array([c.project((x0, y0 + sy * h / 2, sx * w / 2), W, H)[:2] for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))], 'f4'); M_ = cv2.getPerspectiveTransform(np.array([(0, 0), (1200, 0), (1200, 640), (0, 640)], 'f4'), q); m = cv2.warpPerspective(np.full(B_.shape[:2], 255, 'u1'), M_, (W, H), flags=cv2.INTER_AREA); z = cv2.warpPerspective(B_, M_, (W, H), flags=cv2.INTER_AREA)
    im = (im * (1 - m[..., None] / 255.) + z * (m[..., None] / 255.)).astype('u1'); return rgba(im, glow=.8)


GAP = (24.0, 3.5)
def p_coach(u, t):          # the home coach, shouting for one more defender
    c = Cam((-8.6 - .5 * u, 1.05, -31.9 - .3 * u), (-12.4, 1.42, -36.0), 48, roll=-2); return rgba(draw(c, 0, t, b=(20, .11, 0), skip=('REF',), focus=(-11.5, -35.6), grass=9))
def p_ten(u, t):
    k = ss(0, 1.7, u); c = Cam((lerp(-26, -20, k), 44, lerp(6, 4, k)), (lerp(12, 14, k), 0, 1), 52); on = ss(0, .3, u); mk = [ring(*P3(n, 0), 2.0, WHT, .9 * on, .24) for n in ('MAR', 'MOD', 'KRO', 'KOV', 'NAC', 'CAR', 'NAV')]; s = word('ten') - .1
    im = rgba(draw(c, 0, t, focus=(12, 0), marks=mk + ([ring(*GAP, 2.6, RED, .95, .30)] if t > s else []))); big(im, '10 v 11', t, s, 1130, RED, 210, 'RAMOS SENT OFF')
    if t > s: q = c.project((GAP[0], .1, GAP[1]), W, H); L.put(im, x_mark(100, t - s), q[0], q[1])
    return hud(im, t, 'ooo')


def p_start(u, t): T = .02 + .46 * u; p = P3('ROB', T); return hud(rgba(draw(Cam((p[0] + 4.4 - .3 * u, .62, p[1] + 1.7), (p[0] + .2, 1.02, p[1] + .05), 40, roll=-2), T, t, grass=9, jump=.3)), t, 'ooo')
def p_carry(u, t): T = .62 + .52 * u; p = P3('ROB', T); y, _ = heading('ROB', T); f = np.array([math.sin(y), math.cos(y)]); r = np.array([-f[1], f[0]]); e = p - f * 3.3 + r * .7; return hud(rgba(draw(Cam((e[0], .55, e[1]), (p[0] + f[0], 1.0, p[1] + f[1]), 50, roll=3), T, t, grass=9, jump=.3)), t, 'ooo')
def p_modric(u, t): T = 1.20 + .62 * u; p = P3('ROB', T); return hud(rgba(draw(Cam((-19.4 + .35 * u, .42, 19.4), (lerp(p[0], -22.6, .10 - .10 * ss(.5, 1.1, u)) + .5 * ss(.6, 1.36, u), .98, 16.9), 47, roll=2), T, t, grass=9, jump=.4)), t, 'ooo')


# ------------------------------------------------ 4: through Marcelo's eyes
GRAB = P(lean=24, twist=10, hp=4, Lsw=34, Lkn=40, Rsw=-26, Rkn=46, Ran=26, Ras=86, Raa=8, Rel=10, Rat=-10, Las=-10, Laa=40, Lel=60)
def eyes(T, t, near_, g, fov, dim=0, free=0):
    p, (yaw, _) = P3('ROB', T), heading('ROB', T); f = np.array([math.sin(yaw), math.cos(yaw)]); right = np.array([-f[1], f[0]]); me = p - f * near_ - right * .30; mar = T_['MAR']; ph = phase('ROB', T) + .4
    mine = dict(GRAB); mine['hyw'] = mine['hp'] = 0; side = p - f * lerp(.42, .15, g) - right * lerp(.02, .06, g); held, _ = reach(mar.rig, me[0], me[1], yaw + .10, mine, (side[0], lerp(1.30, 1.17, g) + .02 * math.sin(ph * 12.5) * (1 - g), side[1]), 'R', mar.scale); mine = mix(mine, held, .96)
    mar.rig.solve(me[0], me[1], yaw + .10, mine, mar.scale); hd = mar.rig.world['Head'][0]; bob = .022 * math.sin(ph * 12.566)
    cam = Cam((hd[0] + f[0] * .10, 1.68 + bob, hd[2] + f[1] * .10), (p[0] + f[0] * .25, 1.05, p[1] + f[1] * .25), fov, roll=1.6 * math.sin(ph * 6.283), near=.12)
    return scene(cam, everyone(T, skip=('MAR',)) + [(mar, me[0], me[1], yaw + .10, mine)], t, ball=tuple(ball(T)), spin=spin(T), hide_head=mar, focus=tuple(p), dim=dim, spot=(p[0], p[1], 2.6))[0]


def p_eyes(u, t): im = rgba(eyes(2.45 + .42 * u, t, lerp(1.75, 1.15, ss(0, 1.6, u)), 0, 62)); big(im, 'CHANCE 1', t, word('chance') - .1, 420, YEL, 170, 'YOU ARE MARCELO'); return hud(im, t, '.oo')
def p_shirt(u, t): s = word('shirt') - 17.0; im = rgba(eyes(3.12 + .14 * u, t, lerp(1.10, .92, ss(0, .5, u)), ss(.12, s, u), 56)); return hud(im, t, '.oo')
def p_whatif(u, t):
    T = 3.02; p, (yaw, _) = P3('ROB', T), heading('ROB', T); f = np.array([math.sin(yaw), math.cos(yaw)]); right = np.array([-f[1], f[0]]); mar = T_['MAR']; me = p - f * .86 - right * .10
    mine = {**GRAB, 'lean': 10, 'Rsw': -10, 'Lsw': 22}; hold = p - f * .16 - right * .02; mine, _ = reach(mar.rig, me[0], me[1], yaw, mine, (hold[0], 1.20, hold[1]), 'R', mar.scale); stop = P(lean=-10, twist=-14, hp=-8, Lsw=26, Lkn=24, Rsw=-6, Rkn=34, Laa=70, Las=30, Lel=40, Raa=74, Ras=20, Rel=40)
    k = .5 * ss(0, 1.1, u); c = Cam((p[0] + .3 + 2.6 - k, 1.0, p[1] + 3.5), (p[0] - .30, 1.36, p[1] - .05), 46, roll=-2); a = scene(c, [(T_['ROB'], p[0], p[1], yaw, stop), (mar, me[0], me[1], yaw, mine)], ball=(p[0] + f[0] * 2.4, .11, p[1] + f[1] * 2.4), t=t, dim=.75, spot=(p[0] - .3, p[1], 2.2), grass=9, focus=tuple(p))[0]
    a = L.grade(a); g = cv2.cvtColor(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); im = Image.fromarray((a * .55 + g * .45).astype('u1')).convert('RGBA'); s = word('attack') - .15
    big(im, 'WHAT IF', t, 0, 400, WHT, 120, None, s); big(im, 'FOUL', t, s, 420, YEL, 210, 'ATTACK OVER'); card = Image.new('RGBA', (190, 260), (0, 0, 0, 0)); ImageDraw.Draw(card).rounded_rectangle([20, 14, 170, 246], 16, fill=(255, 210, 31, 255), outline=(20, 18, 10, 255), width=7); L.put(im, card.rotate(-9, Image.BICUBIC), 850, 640, 1, L.pop(t, word('over') - .1)) if t > word('over') - .1 else None; return hud(im, t, '.oo')


# ------------------------------------------------ 5: he holds back
def p_front(u, t): T = 2.62 + .50 * u; c = (P3('ROB', T) + P3('MAR', T)) / 2; return hud(rgba(draw(Cam((c[0] + 4.0, .85, c[1] + 1.1), (c[0], 1.02, c[1] + .05), 38, roll=-2), T, t, grass=9, jump=.2)), t, '.oo')
def p_away(u, t):
    T = 3.05 + .75 * u; p, m = P3('ROB', T), P3('MAR', T); im = rgba(draw(Cam((m[0] - 1.9, 1.60, m[1] + .66), (p[0], 1.05, p[1] + .1), 48, roll=1), T, t, grass=9, jump=.2)); g = word('gone') + .05
    if t >= g: L.put(im, x_mark(330, t - g), W / 2, 450)
    return hud(im, t, 'xoo' if t > g else '.oo')
def p_past(u, t): T = 3.75 + .62 * u; p = P3('ROB', T); return hud(rgba(draw(Cam((p[0] + 4.6, .62, p[1] - 1.7), (p[0] + .1, 1.02, p[1] + .1), 37, roll=2), T, t, grass=9, jump=.6)), t, 'xoo')


# ------------------------------------------------ 6, 7: Gomes
def p_line(u, t):
    T = 5.98 + .36 * u; a, b = P3('ROB', T), P3('GOM', T); s, e = foot('ROB', 6.35), foot('GOM', 7.15); c = Cam((lerp(-9, -6.5, u), 12, 11), (14.8, .2, .1), 49); go = ss(.45, 1.0, u); im = rgba(draw(c, T, t, focus=(14, -1), marks=[beam((s[0], s[2]), (e[0], e[2]), YEL, .9, .24, go), ring(*b, 1.2, YEL, ss(.7, 1.0, u)), ring(*a, 1.0, WHT, .8)]))
    big(im, 'CHANCE 2', t, word('chance', 2) - .05, 440, YEL, 190, 'STOP THE PASS'); at_point(im, c, b, 'GOMES', YEL, ss(.8, 1.0, u)); return hud(im, t, 'x.o')
def p_roll(u, t): T = 6.60 + .48 * u; b = P3('GOM', 7.1); s = np.array([12.2, 5.4]); d = (s - b) / np.linalg.norm(s - b); return hud(rgba(draw(Cam((b[0] - d[0] * 3.3 + 1.0, .58, b[1] - d[1] * 3.3 - .4), (b[0] + d[0] * 1.6, .78, b[1] + d[1] * 1.6), 50, roll=-2), T, t, grass=9, jump=.2, lod=30)), t, 'x.o')
def p_wait(u, t): T = 7.42 + .22 * u; b = P3('GOM', T); return hud(rgba(draw(Cam((b[0] + 3.7 - .25 * u, .52, b[1] + 1.5), (b[0] + .1, 1.08, b[1]), 40, roll=2), T, t, grass=9)), t, 'x.o')
def p_nobody(u, t):
    T = 7.70 + .16 * u; b = P3('GOM', T); r = lerp(.8, 4.3, ss(.1, 1.0, u)); c = Cam((b[0] - 11, 9.4, b[1] + 6.5), (b[0] + 1.6, 0, b[1] + 1.2), 44); im = rgba(draw(c, T, t, dim=.45, spot=(b[0], b[1], r), focus=tuple(b), marks=[ring(*b, r, RED, .95, .16)])); s = word('nobody') - .05; big(im, 'NOBODY', t, s, 430, RED, 210); x = word('him') + .05
    if t >= x: L.put(im, x_mark(330, t - x), W / 2, 690)
    return hud(im, t, 'xxo' if t > x else 'x.o')


# ------------------------------------------------ 8: Alba, and the white shirts drop
def p_alba(u, t):
    T = 8.75 + .52 * u; a = P3('ALB', T); im = rgba(draw(Cam((a[0] + 4.3, .55, a[1] + 1.5), (a[0] + .2, 1.0, a[1]), 41, roll=-3), T, t, grass=9, jump=.35)); big(im, 'CHANCE 3', t, word('chance', 3) - .05, 430, YEL, 190, 'WATCH THE MAN BEHIND', word('runs') + .1); return hud(im, t, 'xx.')
DEF = ('NAC', 'CAR', 'KOV', 'KRO')
def p_backs(u, t): T = 9.20 + .55 * u; n, k = P3('NAC', T), P3('KOV', T); c = Cam((n[0] + 4.6, .95, n[1] - 1.5), (lerp(n[0], k[0], .5), 1.06, lerp(n[1], k[1], .42)), 50, roll=-2); return hud(rgba(draw(c, T, t, grass=9, skip=('MES', 'SUA'), jump=.2)), t, 'xx.')
def p_gap(u, t):
    T = 10.05 + .22 * u; c = Cam((lerp(24, 26, u / 1.5), 17, 3.5), (39.0, 0, -4.2), 46); on = ss(.25, .6, u); m = P3('MES', T); im = rgba(draw(c, T, t, focus=(38, -5), dim=.35 * on, spot=(35.8, -3.2, 4.0), marks=[ring(*P3(n, T), 1.0, WHT, .85) for n in DEF] + [ring(37.2, -3.3, 2.9, YEL, .95 * on, .18)]))
    if on: at_point(im, c, (37.2, -3.3), 'EMPTY', YEL, on, 74, up=.1, dy=-20)
    return hud(im, t, 'xx.')


# ------------------------------------------------ 9: who is watching Messi
def p_messi(u, t): T = 10.02 + .30 * u; m = P3('MES', T); y, _ = heading('MES', T); d = np.array([math.sin(y), math.cos(y)]); k = lerp(5.4, 3.9, ss(0, 1.5, u)); e = m + d * k + np.array([0, .9]); im = rgba(draw(Cam((e[0], .60, e[1]), (m[0], 1.06, m[1]), 36), T, t, dim=.8, spot=(m[0], m[1], 2.3), grass=9, skip=DEF + ('SUA',), marks=[ring(*m, 1.0, YEL, .9)])); return hud(im, t, 'xx.')
def p_cross(u, t): h = .50; T = 10.18 + .54 * u if u < h else 10.45 + .30 * (u - h); a = P3('ALB', min(T, 10.45)); b = ball(T); k = ss(h, 1.28, u); c = Cam((a[0] - 3.4, .46, a[1] + 4.6), lerp3((a[0] + .1, .86, a[1] + .1), (b[0] + .3, .5, b[2] + .2), .75 * k), 47, roll=3); return hud(rgba(draw(c, T, t, grass=9, jump=.5, skip=('CAR',))), t, 'xx.')

def p_pull(u, t): T = 10.47 + .44 * u; b = ball(T); a = P3('ALB', 10.5); return hud(rgba(draw(Cam((38.25, .34, -8.0), (lerp(a[0], b[0], .5) - .1, .72, -20.0), 40, roll=-3), T, t, grass=9, jump=.6, skip=('CAR', 'SUA', 'NAC', 'KRO', 'KOV', 'MES'))), t, 'xx.')


# ------------------------------------------------ 10: the goal
H10 = .80
def p_kick(u, t): k = min(1, u / H10); T = HIT - .115 + .115 * k; c = Cam((SPOT[0] + 2.95 - .25 * k, .24, SPOT[2] - .75), (SPOT[0] - .1, .84, SPOT[2] + .24), 42, roll=2); return hud(rgba(draw(c, T, t, skip=('SUA', 'NAC'), dim=.28, spot=(SPOT[0], SPOT[2], 3.2), grass=9)), t, 'xx.')
def p_flash(u, t):          # his outline in club colours, two frames each
    i = int(u * 30 + .01) // 2; c = Cam((SPOT[0] + 2.7, .24, SPOT[2] - .75), (SPOT[0] - .1, .84, SPOT[2] + .24), 42 - 3 * i, roll=2); me = [one('MES', HIT + .012)]; k = S.shoot(c, me, ball=tuple(SPOT), lod=30)[1]; bg, fg = [('#ffd21f', '#101a4a'), ('#a5143c', '#ffffff')][min(i, 1)]
    y, x = np.mgrid[0:H, 0:W].astype('f4'); b = c.project(SPOT, W, H); an = np.arctan2(y - b[1], x - b[0]); r = np.hypot(x - b[0], y - b[1]); rng = np.random.default_rng(i); st = np.zeros_like(r)
    for q in rng.uniform(-math.pi, math.pi, 46): dd = np.abs((an - q + math.pi) % (2 * math.pi) - math.pi); st = np.maximum(st, np.clip((rng.uniform(.012, .035) * np.clip((r - rng.uniform(170, 420)) / 700, 0, 1) - dd) * 260, 0, 1))
    A, F_ = np.array(L._px(bg), 'f4'), np.array(L._px(fg), 'f4'); im = A + (F_ - A) * st[..., None]; k = (k.astype('f4') / 255)[..., None]; im = im + (np.array((12, 14, 30), 'f4') - im) * k; im[r < 105] = F_; return Image.fromarray(im.astype('u1')).convert('RGBA')
def p_flight(u, t):
    T = HIT + .03 + u * .60; b = ball(T); d = GOAL - SPOT; d /= np.linalg.norm(d); q = ss(HIT + .1, HIT + .7, T); back = lerp(3.0, 2.1, q); x = b[0] - d[0] * back; s = 47.2; x = x if x < s else s + 1.9 * (1 - math.exp(-(x - s) / 1.9)); w = ss(HIT + .45, HIT + .80, T)
    c = Cam((x, b[1] * (1 - w) + .35 * w + lerp(.55, .30, q), (b[2] - d[2] * back + .35) * (1 - w) - 3.32 * w), np.array([b[0] + d[0] * 4, lerp(1.0, .8, q), b[2] + d[2] * 4 + .15]) * (1 - w) + np.array([54.5, .82, -2.62]) * w, 56 - 12 * w); im = draw(c, T, t, skip=('MES',), jump=.3, focus=(b[0], b[2])); return hud(rgba(im, flash=.6 * (1 - ss(0, .22, u))), t, 'xx.')
def p_net(u, t): T = HIT + .66 + .42 * u; c = Cam((56.1 - .2 * u, .92, -2.45 - .1 * u), (50.5, 1.02, -3.0), 54, roll=-2); im = draw(c, T, t, jump=.2, net=((GOAL[0] + 1.7, .4, GOAL[2]), .5 * ss(HIT + .72, HIT + .86, T) - .28 * ss(HIT + .95, HIT + 1.5, T))); im = rgba(im); s = 37.60; big(im, '2-3', t, s, 470, YEL, 290); return hud(im, t, 'xxx', '2-3')


# ------------------------------------------------ 11: 500
CORNER, OUT = np.array([49.2, -27.0]), rad(152)          # where he stops, and the way he faces: the home stand
def runs(ph, arms=0.0, up=.92):
    """A runner with his arms out in joy (arms = how much)."""
    R, h = M.cycle('run', ph); J = M.pose(JOY); q = [IX[k] for k in IX if 'Arm' in k or 'Hand' in k]; R = R.copy(); R[q] = M.blend(R, J, up * arms)[q]; R[IX['Head']] = M.blend(R, J, arms)[IX['Head']]; return R, h
def mates(u, near_):
    """The others come running after him. near_ = how far behind him the first one is."""
    f = np.array([math.sin(OUT), math.cos(OUT)]); r = np.array([-f[1], f[0]]); L_ = []
    for i, (n, b, x, v) in enumerate((('ALB', 0, -1.25, 1.0), ('SUA', 1.1, 1.35, .7), ('ROB', 2.6, -.35, 1.0), ('GOM', 3.6, 2.3, .4))):
        q = near_ - f * b + r * x; R, h = runs(u * 1.4 + i * .31, .55 + .45 * v if i % 2 else .8 * v); L_.append((T_[n], float(q[0]), float(q[1]), 0, dict(turns=M.turned(R, OUT + .06 * x), air=h)))
    return L_
def face(n, size=300):
    """A small picture of one player's head on nothing, for the banner."""
    c = Cam((.34, 1.66 * T_[n].scale / 1.0, 1.05), (.0, 1.60 * T_[n].scale, 0), 25); a, m, _ = S.shoot(c, [(T_[n], 0, 0, .1, P())], lod=30); p = np.dstack([L.grade(a), m]); return Image.fromarray(p[H // 2 - W // 2:H // 2 + W // 2]).resize((size, size), Image.LANCZOS)
@functools.lru_cache(maxsize=1)
def goal_card(): return L.banner('GOAL', 'MESSI', 'ASSIST  JORDI ALBA', "90+2", 'RMA 2-3 FCB', face('MES'), '#a5143c', '#1b3f9c')
def p_joy(u, t):
    f = np.array([math.sin(OUT), math.cos(OUT)]); p = CORNER - f * (7.4 - 4.6 * u); R, h = runs(u * 1.35, 1.0); c = Cam((p[0] + f[0] * 3.9 + 1.1, .56, p[1] + f[1] * 3.9 + .55), (p[0] + .1, 1.16, p[1]), 47, roll=-2)
    im = rgba(scene(c, [(T_['MES'], *p, 0, dict(turns=M.turned(R, OUT), air=h))] + mates(u, p - f * (3.4 - .9 * u)), t, after=True, grass=9, focus=tuple(p))[0]); L.slide(im, goal_card(), t, GOALCARD); return im
GOALCARD = (38.36, 40.56, 250)
@functools.lru_cache(maxsize=1)
def his_shirt(): return S.sheet(kits.loose('barcelona-2017', 'MESSI', 10))
SHOW = P(lean=-3, hp=-4, Lab=8, Rab=8, Lsw=5, Rsw=-5, Lkn=6, Rkn=6, Laa=70, Raa=70, Las=62, Ras=62, Lel=50, Rel=50)
def shows(p, yaw, t, k=1.0):
    """Messi without his shirt, holding it up with the name to the crowd -> (person, prop)."""
    me = T_['MSH']; f = np.array([math.sin(yaw), math.cos(yaw)]); r = np.array([f[1], -f[0]]); y = lerp(1.02, 1.40, k) + .008 * math.sin(t * 5); w = .215; o = p + f * .40; pose = dict(SHOW)
    for s_, side in ((1, 'L'), (-1, 'R')): pose, _ = reach(me.rig, p[0], p[1], yaw, pose, (o[0] + r[0] * w * s_, y, o[1] + r[1] * w * s_), side, me.scale)
    a, b = np.meshgrid(np.linspace(-.52, .52, 25), np.linspace(0, .80, 25)); q = np.abs(a); arm = np.clip(q - .22, 0, 1); x = np.sign(a) * (np.minimum(q, .22) + arm * .52); dy = b + arm * .86 + .035 * np.clip(1 - (a / .2) ** 2, 0, 1) * np.exp(-b * 4)
    d = .022 * np.sin(a * 17 + 1.3 * np.sin(t * 2.2)) * np.clip(b * 2.2, .15, 1) + .035 * b * math.sin(t * 2.6) - .05 * arm
    P_ = np.stack([o[0] + r[0] * x + f[0] * (d + .03), y + .025 - dy, o[1] + r[1] * x + f[1] * (d + .03)], -1); return (me, float(p[0]), float(p[1]), yaw, pose), ('sheet', his_shirt(), P_)
def p_500(u, t):
    me, cloth = shows(CORNER, OUT, t, .35 + .65 * ss(0, .38, u)); a = OUT + rad(lerp(-20, 8, ss(0, 2.0, u))); d = lerp(3.5, 2.85, ss(0, 1.2, u)); c = Cam((CORNER[0] + d * math.sin(a), .92, CORNER[1] + d * math.cos(a)), (CORNER[0], 1.40, CORNER[1]), 46); f = np.array([math.sin(OUT), math.cos(OUT)])
    im = rgba(scene(c, [me] + mates(1.0 + u, CORNER - f * (3.6 - 1.0 * min(u, 1.2))), t, after=True, props=[cloth], grass=9, focus=tuple(CORNER))[0]); big(im, '500', t, t - u + .05, 480, YEL, 210, 'GOALS FOR BARCELONA'); L.slide(im, goal_card(), t, GOALCARD); return im
def p_booked(u, t):          # the referee books him for it, and the home stand has gone quiet
    me, cloth = shows(CORNER, OUT, t); f = np.array([math.sin(OUT), math.cos(OUT)]); r = np.array([f[1], -f[0]]); q = CORNER + f * .70 + r * 1.55; a = OUT + rad(lerp(16, 24, ss(0, 1.1, u))); d = 4.7 - .3 * u; m = (CORNER + q) / 2 + r * -.12
    c = Cam((m[0] + d * math.sin(a), .85, m[1] + d * math.cos(a)), (m[0], 1.62, m[1]), 46, roll=-2); ref = (T_['REF'], *map(float, q), math.atan2(*(CORNER - q)) + .55, {**CARD, 'Raa': lerp(70, 168, ss(0, .26, u))}); im = rgba(scene(c, [me, ref] + mates(2.4, CORNER - f * 2.4)[1:], t, after=True, props=[cloth, *card_of(ref)], grass=9, focus=tuple(m))[0]); s = word('last', 2) - .08; big(im, 'LAST KICK', t, s, 420, WHT, 190, 'OF THE MATCH'); return im
CARD = P(lean=-2, Lab=6, Rab=6, Raa=168, Ras=14, Rel=8, Laa=14, Las=10, Lel=20)
def card_of(q, yaw=OUT + .35):          # the yellow card in the referee's raised hand: he was booked for taking the shirt off
    q[0].rig.solve(q[1], q[2], q[3], q[4], q[0].scale); h = q[0].rig.world['RightHand'][0]; return [('box', box(h + [0, .13, 0], yaw, (.09, .13, .008)), (1.75, 1.40, .22))]
def p_last(u, t): c = Cam((SPOT[0] - 4.4 - .4 * u, 1.7, SPOT[2] + 2.6), (SPOT[0] + 4.0, .75, SPOT[2] - .9), 48); im = rgba(draw(c, HIT + .10 + .10 * u, t, jump=.2, focus=(SPOT[0], SPOT[2]))); s = word('last', 2) - .08; big(im, 'LAST KICK', t, s, 420, WHT, 190, 'OF THE MATCH'); return im


# ------------------------------------------------ 12: Marcelo, and the question
SAD = P(lean=16, hp=30, Lab=9, Rab=9, Lsw=6, Rsw=4, Lkn=10, Rkn=10, Laa=30, Raa=30, Las=-6, Ras=-6, Lel=74, Rel=74, Lat=-26, Rat=-26)
def p_sad(u, t): p = np.array([33.0, 7.0]); y = rad(-70); a = rad(lerp(-44, -56, ss(0, 1.6, u))); c = Cam((p[0] + 3.1 * math.sin(a), .95, p[1] + 3.1 * math.cos(a)), (p[0], 1.22, p[1]), 40); im = rgba(scene(c, [(T_['MAR'], *p, y, SAD), one('KRO', 11.9)], t, after=True, dim=.6, spot=(*p, 2.4), grass=9, focus=tuple(p))[0]); return im
def p_again(u, t):
    T = 2.72 + .10 * u; c0 = (P3('ROB', T) + P3('MAR', T)) / 2; c = Cam((c0[0] + 3.6, .9, c0[1] + 3.4 - .2 * u), (c0[0] + .1, 1.30, c0[1]), 42); a = L.grade(draw(c, T, t, dim=.5, spot=(c0[0], c0[1], 2.6), grass=9)); g = cv2.cvtColor(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); im = Image.fromarray((a * .5 + g * .5).astype('u1')).convert('RGBA')
    big(im, 'ONE FOUL', t, word('one', 3) - .05, 420, YEL, 200, 'MARCELO, AFTER THE MATCH'); return im
@functools.lru_cache(maxsize=1)
def cards():
    f = lambda c, T, **k: rgba(draw(c, T, 1, lod=30, **k)).convert('RGB').crop((0, 640, W, 1280)); a, b, m = (P3('ROB', 2.95) + P3('MAR', 2.95)) / 2, P3('GOM', 7.7), P3('MES', 10.75)
    return [f(Cam((a[0] + 3.7, .9, a[1] + 1.2), (a[0] - .1, 1.14, a[1] + .35), 88), 2.95), f(Cam((b[0] + 3.6, 1.0, b[1] + 2.0), (b[0] - .6, 1.16, b[1]), 90), 7.7), f(Cam((m[0] + 3.4, .9, m[1] - 1.4), (m[0], 1.06, m[1] + .5), 82), 10.75, skip=DEF + ('SUA',))]
def p_cards(u, t):
    im = Image.new('RGBA', (W, H), (8, 11, 24, 255)); q = word('so', 2); n = [word(x, k, q) for x, k in (('one', 1), ('two', 1), ('three', 1))]
    for i, pic in enumerate(cards()):
        x = int((1 - ss(i * .10, .32 + i * .10, u)) * W * (1 if i % 2 else -1)); now = n[i] <= t < (n[i + 1] if i < 2 else 99); a = np.asarray(pic).astype('f4') * (1.08 if now else .60); im.paste(Image.fromarray(np.clip(a, 0, 255).astype('u1')), (x, i * 640 + 4)); L.put(im, L.label(str(i + 1), L.ANTON, 270, YEL if now else WHT, ew=14), W * .84 + x, i * 640 + 330, k=1.14 if now else 1); L.put(im, L.label(['MARCELO: FOUL ROBERTO', 'SOMEONE: TACKLE GOMES', 'ANYONE: WATCH MESSI'][i], L.BC, 66, YEL if now else WHT, ew=6), W * .40 + x, i * 640 + 90)
    return im


CUTS = [(0, p_clip), (C1, p_drop), (2.95, p_pitch), (4.60, p_three), (5.92, p_out), (7.42, p_score), (8.17, p_coach), (9.15, p_ten), (10.90, p_start), (12.36, p_carry), (14.06, p_modric), (15.42, p_eyes), (17.0, p_shirt), (17.95, p_whatif), (19.25, p_front), (20.30, p_away), (21.12, p_past), (22.78, p_line), (23.98, p_roll), (25.28, p_wait), (26.36, p_nobody),
        (27.80, p_alba), (29.80, p_backs), (31.10, p_gap), (32.62, p_messi), (34.16, p_cross), (34.68, p_pull), (35.44, p_kick), (35.44 + H10, p_flash), (35.44 + H10 + .134, p_flight), (37.40, p_net), (38.30, p_joy), (39.26, p_500), (40.60, p_last), (41.62, p_booked), (42.68, p_sad), (44.20, p_again), (46.62, p_cards)]
CAPY = {p_kick: 470, p_net: 1560, p_clip: 1640, p_drop: 1640, p_shirt: 1500, p_eyes: 1560, p_three: 1600, p_out: 1600, p_pitch: 1600}


def frame(t, caps=True):
    if t < 0: return O.picture(t + O.PRE).convert('RGB')
    i = max(k for k in range(len(CUTS)) if t >= CUTS[k][0] - 1e-6); s, f = CUTS[i]; im = f(t - s, t)
    if caps and f not in (p_cards, p_flash):
        for j, r in enumerate(V):
            if r['start'] - .05 <= t < r['end'] + .3 and not any(q['start'] - .05 <= t for q in V[j + 1:]): L.captions(im, r['words'], t, CAPY.get(f, 1500), who='COMMENTATOR' if r['who'] == 'c' else None)
    return im.convert('RGB')


def sheet(out, ts, n=8):
    n = min(n, len(ts)); w = 2000 // n; h = w * 16 // 9; o = Image.new('RGB', (w * n, h * -(-len(ts) // n)))
    for i, t in enumerate(ts): o.paste(frame(t).resize((w, h), Image.LANCZOS), (i % n * w, i // n * h))
    o.save(out, quality=90)


if __name__ == '__main__':
    if sys.argv[1] == 'sheet': sheet(sys.argv[2], [float(x) for x in sys.argv[3:]])
    else:
        k, n, d = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; os.makedirs(d, exist_ok=True)
        for i in range(k, round((END + O.PRE) * FPS), n):          # with a real clip the pictures start O.PRE seconds before film time 0
            if not os.path.exists(f'{d}/{i:05d}.jpg'): frame(i / FPS - O.PRE + 1e-4).save(f'{d}/{i:05d}.jpg', quality=96, subsampling=0)
