"""The twelve shots of the example, one function each. Film time in seconds comes from the words in voice.json.

    python shots.py sheet out.jpg 0.2 1.05 14.2        a sheet with the pictures at these moments
    python shots.py film out.mp4 [from to]             the video, with voice.wav if it is here (voice.py makes it, mix.py adds the crowd)
"""
import subprocess, tempfile
from film import *
V = json.load(open(os.path.join(FOLDER, 'voice.json')))
ST = [0, 2.95, 7.42, 13.68, 17.5, 22.0, 24.5, 27.0, 31.85, 34.62, 37.5, 41.85, 48.7]
RED, YEL, WHT, BLU = '#ff4d5e', '#ffd21f', '#ffffff', '#5cc8ff'
SKIP_FREEZE = 2.80
P3 = lambda n, T: path(K[n], T)


def word(txt, n=1, after=0):
    """Film time at which this word is spoken."""
    k = 0
    for r in V:
        for w in r['words']:
            if w[1] >= after and w[0].strip('.,!?').lower() == txt.lower():
                k += 1
                if k == n:
                    return w[1]
    raise KeyError(txt)


def lerp3(a, b, u):
    return np.array(a, float) * (1 - u) + np.array(b, float) * u


def big(im, s, t, t0, y=520, col=YEL, size=190, sub=None, t1=99):
    if t0 <= t < t1:
        a = min(1, (t1 - t) / .12)
        L.put(im, L.label(s, L.ANTON, size, col, ew=int(size * .06)), W / 2, y, a, L.pop(t, t0))
        if sub and t > t0 + .12:
            L.put(im, L.label(sub, L.BC, 58, WHT, ew=6), W / 2, y + size * .78, a)


def tag(im, cam, p, s, col=WHT, a=1.0, size=52, up=2.15):
    """A name over a head: only for the man the voice is talking about."""
    q = cam.project((p[0], up, p[1]), W, H)
    if q and 60 < q[0] < W - 60 and 120 < q[1] < H - 200:
        L.put(im, L.label(s, L.ANTON, size, col, ew=6), q[0], q[1] - 34, a)


def cross(im, t, t0, y=760, size=420):
    if t < t0:
        return
    lay = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); m = int(size * .2)
    u1, u2 = min(1, (t - t0) / .09), min(1, max(0, (t - t0 - .09) / .09)); w = int(size * .13)
    for col, ww in (((10, 12, 24, 255), w + 22), ((229, 48, 74, 255), w)):
        d.line([m, m, m + (size - 2 * m) * u1, m + (size - 2 * m) * u1], fill=col, width=ww)
        if u2:
            d.line([size - m, m, size - m - (size - 2 * m) * u2, m + (size - 2 * m) * u2], fill=col, width=ww)
    L.put(im, lay, W / 2, y)


# ---------------------------------------------------------------- the twelve shots: t = film time, returns the RGB picture
TVCAM = lambda T: Cam((-14 + .3 * (T - 2.8), 13, 62), (*np.array([P3('ROB', T)[0] + .45, .62]), P3('ROB', T)[1] + .5), 5.8, near=25)


def s1(t):
    fz, c0, c1 = .50, .78, 1.42
    T = min(SKIP_FREEZE, SKIP_FREEZE - fz + t)
    def scene(cam, **k):
        return S.shoot(cam, everyone(T), ball=tuple(ball(T)), spin=roll(T), t=t, focus=(*P3('ROB', T),), lod=80 if t < 2 else 14, **k)
    if t < c0:
        return C.tv(scene(TVCAM(T), tv=True)[0], min(t, fz))
    if t < c1:
        still = C.tv(scene(TVCAM(T), tv=True)[0], fz)
        im, m, _ = scene(TVCAM(T))
        return C.change(still, L.grade(im), m, (t - c0) / (c1 - c0))
    # the picture stands still while the camera drops from the stand to the grass and swings round
    u = ss(c1, 3.0, t); a, b = TVCAM(T), Cam((-19.5, 1.5, 20.2), (*np.array([-9.0, 1.15]), 13.6), 50)
    at = lerp3(a.at, b.at, u); da, db = a.eye - a.at, b.eye - b.at
    r = math.exp(lerp(math.log(np.linalg.norm(da)), math.log(np.linalg.norm(db)), ss(0, .55, u) ** .8))
    f = lambda d: (math.atan2(d[0], d[2]), math.asin(d[1] / np.linalg.norm(d)))
    (y0, e0), (y1, e1) = f(da), f(db); y, e = lerp(y0, y1, u), lerp(e0, e1, ss(0, .8, u))
    eye = at + r * np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    size = lerp(math.tan(rad(a.fov / 2)) * np.linalg.norm(da), math.tan(rad(b.fov / 2)) * np.linalg.norm(db), u)
    return L.grade(scene(Cam(eye, at, math.degrees(2 * math.atan(size / r)), near=max(.15, eye[2] - 37)))[0])


def s2(t):
    T = SKIP_FREEZE; u = t - ST[1]
    k = ss(0, 4.2, u)
    m = P3('MES', T)
    w = [word('three', 1), word('three', 2)]
    c0, c1 = Cam((-19.5, 1.5, 20.2), (-9.0, 1.15, 13.6), 50), Cam((-20.5, 5.2, 24.5), (4, .2, 1), 46)
    cam = Cam(lerp3(c0.eye, c1.eye, k), lerp3(c0.at, c1.at, k), lerp(50, 46, k))
    im = S.shoot(cam, everyone(T), ball=tuple(ball(T)), t=t, dim=.75 * ss(.1, .7, u), spot=(m[0], m[1], 3.2), focus=(-12, 15), marks=[ring(*m, 1.5, YEL, ss(.3, .8, u))])[0]
    im = Image.fromarray(L.grade(im)).convert('RGBA')
    tag(im, cam, m, 'MESSI', YEL, ss(.4, .8, u))
    x = word('missed')
    for i in range(3):      # three big lights, crossed out one after another
        a = w[0] + i * .16
        if t >= a:
            q = Image.new('RGBA', (250, 250), (0, 0, 0, 0)); d = ImageDraw.Draw(q); miss = t >= x + i * .22
            d.ellipse([12, 12, 238, 238], fill=(229, 48, 74, 245) if miss else (20, 28, 62, 240), outline=(255, 255, 255, 255), width=10)
            if miss:
                d.line([82, 82, 168, 168], fill='white', width=24); d.line([168, 82, 82, 168], fill='white', width=24)
            else:
                d.text((125, 122), str(i + 1), font=L.font(L.ANTON, 130), fill='white', anchor='mm')
            L.put(im, q, W / 2 + (i - 1) * 280, 500, k=L.pop(t, x + i * .22) if miss else L.pop(t, a))
    return im


def hud(im, t, state, clock="90+2", score='2-2'):
    L.strip(im, 'RMA', score, 'FCB', clock, ('#f4f4f7', '#a5143c')); L.chances(im, state, t)
    return im


def s3(t):
    u = t - ST[2]; T = lerp(-.0, 1.9, min(1, u / 6.3)) if u > 3.4 else .0
    T = max(0, (u - 2.9) * .62)
    k = ss(0, 3.4, u)
    p = P3('ROB', T)
    if u < 3.45:       # the whole ground from above
        cam = Cam((lerp(-62, -52, k), lerp(34, 27, k), lerp(46, 40, k)), (-6, 0, 4), 48)
        im = S.shoot(cam, everyone(T), ball=tuple(ball(T)), t=t, jump=.12, focus=(-8, 6))[0]
        im = Image.fromarray(L.grade(im)).convert('RGBA')
        if t > word('ten'):
            big(im, '10 v 11', t, word('ten'), 560, RED, 210, 'RAMOS SENT OFF, 77 MIN')
    else:              # low beside Roberto as he carries the ball out
        q = u - 3.45
        cam = Cam((p[0] + 4.6 - .5 * q, .75, p[1] + 3.4), (p[0] + .7, 1.0, p[1]), 46)
        im = S.shoot(cam, everyone(T), ball=tuple(ball(T)), spin=roll(T), t=t, jump=.35, grass=8, focus=tuple(p))[0]
        im = Image.fromarray(L.grade(L.smear(im, 0, 0))).convert('RGBA')
    return hud(im, t, 'ooo')


def s4(t):
    u = t - ST[3]; pull = word('pull') - ST[3]; over = word('over') - ST[3]
    T = 2.95 + .20 * min(u, pull + .45)
    p, (yaw, _) = P3('ROB', T), head('ROB', T); f = np.array([math.sin(yaw), math.cos(yaw)]); right = np.array([-f[1], f[0]])
    me = p - f * lerp(1.75, .92, ss(.2, pull + .1, u)) + right * .30
    g = ss(pull - .25, pull + .15, u)
    ph = travelled(K['ROB'], T) / 2.7
    mine = mix(run(ph + .55, .8), GRAB, g); mine['hyw'] = 0; mine['hp'] = 0
    if g > 0:      # his hand really holds the shirt
        side = p - f * .15 + right * .09
        held, _ = reach(T_['MAR'].rig, me[0], me[1], yaw - .10, mine, (side[0], 1.17, side[1]), 'R', T_['MAR'].scale)
        mine = mix(mine, held, g)
    pp = [q for q in everyone(T, skip=('MAR',))] + [(T_['MAR'], me[0], me[1], yaw - .10, mine)]
    T_['MAR'].rig.solve(me[0], me[1], yaw - .10, mine, T_['MAR'].scale)
    hd = T_['MAR'].rig.world['Head'][0]
    eye = np.array([hd[0], 0, hd[2]]) + np.array([f[0] * .10, 1.70 + .015 * math.sin(u * 9), f[1] * .10])
    cam = Cam(eye, (p[0] + f[0] * .25, 1.02, p[1] + f[1] * .25), 66 - 7 * ss(pull + .3, 4, u), roll=1.2 * math.sin(u * 4.5), near=.12)
    im = S.shoot(cam, pp, ball=tuple(ball(T)), spin=roll(T), t=t, hide_head=T_['MAR'], focus=tuple(p), dim=.55 * ss(pull + .1, pull + .5, u), spot=(p[0], p[1], 2.6))[0]
    im = Image.fromarray(L.grade(im)).convert('RGBA')
    big(im, 'CHANCE 1', t, ST[3] + .05, 385, YEL, 150, 'YOU ARE MARCELO', ST[3] + pull - .1)
    big(im, 'FOUL', t, ST[3] + pull + .15, 385, WHT, 150, 'ATTACK OVER')
    return hud(im, t, '.oo')


def s5(t):
    u = t - ST[4]; T = 2.45 + .52 * u if u < 1.9 else 2.45 + .99 + (u - 1.9) * .85
    p, m = P3('ROB', T), P3('MAR', T)
    k = ss(0, 3.8, u)
    if u < 2.1:
        c = (P3('ROB', 3.0) + P3('MAR', 3.0)) / 2
        cam = Cam((c[0] + 2.4 + .6 * k, .34, c[1] + 4.2), (c[0] + .3 + .5 * (p[0] - c[0]), .95, c[1]), 48, roll=-2)
    else:
        q = u - 2.1
        cam = Cam((p[0] + 5.4, 1.1, p[1] - 1.7), (p[0] + .2, 1.1, p[1] + .15), 44, roll=1)
    im = S.shoot(cam, everyone(T), ball=tuple(ball(T)), spin=roll(T), t=t, grass=8, jump=.3, focus=tuple((p + m) / 2))[0]
    im = Image.fromarray(L.grade(im)).convert('RGBA')
    cross(im, t, word('miss') + .12) if t < word('miss') + 1.0 else None
    return hud(im, t, 'xoo' if t > word('miss') + .12 else '.oo')


def s6(t):
    u = t - ST[5]; T = 5.75 + u * .56
    a, b = P3('ROB', T), P3('GOM', T)
    q = lerp(0, 1, ss(.9, 1.9, u)); at = a * (1 - q) + b * q
    cam = Cam((lerp(a[0] - 7.5, b[0] - 9, q), lerp(3.4, 4.6, q), lerp(a[1] + 6.5, b[1] + 11, q)), (at[0] + 3, .7, at[1] - 1.2), 42)
    s = foot('ROB', 6.35); e = foot('GOM', 7.15); go = ss(6.35, 7.1, T)
    im = S.shoot(cam, everyone(T), ball=tuple(ball(T)), spin=roll(T), t=t, focus=tuple(at), marks=[beam((s[0], s[2]), (e[0], e[2]), YEL, .9, .22, go), ring(*b, 1.1, YEL, ss(1.0, 1.4, u))] if T > 6.35 else [])[0]
    im = Image.fromarray(L.grade(im)).convert('RGBA')
    big(im, 'CHANCE 2', t, ST[5] + .05, 470, YEL, 170, 'STOP THE PASS', ST[5] + 1.5)
    tag(im, cam, b, 'GOMES', WHT, ss(1.2, 1.5, u))
    return hud(im, t, 'x.o')


def s7(t):
    u = t - ST[6]; T = 7.45 + .20 * u; b = P3('GOM', T)
    a = rad(lerp(205, 160, ss(0, 2.5, u)))
    cam = Cam((b[0] + 6.6 * math.sin(a), 2.5, b[1] - 6.6 * math.cos(a)), (b[0] + .2, 1.0, b[1]), 44)
    r = lerp(.6, 3.0, ss(.15, 1.0, u))
    im = S.shoot(cam, everyone(T), ball=tuple(ball(T)), spin=roll(T), t=t, dim=.62 * ss(0, .5, u), spot=(b[0], b[1], 3.4), focus=tuple(b), marks=[ring(*b, r, RED, .95, .12)])[0]
    im = Image.fromarray(L.grade(im)).convert('RGBA')
    big(im, 'NOBODY', t, word('nobody'), 470, RED, 190)
    c = word('tackles') + .2
    return hud(im, t, 'xxo' if t > c else 'x.o')


def s8(t):
    u = t - ST[7]; T = 7.9 + u * .39
    a = P3('ALB', T); m = P3('MES', T); k = ss(0, 4.6, u)
    cam = Cam((lerp(6, 14, k), lerp(24, 20, k), lerp(20, 14, k)), (lerp(27, 32, k), 0, lerp(-10, -9, k)), 50)
    w = word('white'); on = ss(w - .1, w + .3, t)
    mk_ = [ring(*P3(n, T), 1.15, WHT, .9 * on) for n in ('NAC', 'CAR', 'KOV', 'KRO')] + [ring(*a, 1.25, YEL, .95)]
    q = [path(K['ALB'], 8.0 + i * .25) for i in range(12)]
    n = (u / 1.8) * 11
    mk_ += [beam(tuple(q[i]), tuple(q[i + 1]), YEL, .8, .20, min(1, max(0, n - i))) for i in range(11) if n > i]
    mk_ += [beam(tuple(P3(n_, T)), tuple(path(K[n_], T + 1.5)), WHT, .55 * on, .14, on) for n_ in ('NAC', 'KOV', 'CAR')]
    im = S.shoot(cam, everyone(T), ball=tuple(ball(T)), spin=roll(T), t=t, focus=(30, -9), marks=mk_)[0]
    im = Image.fromarray(L.grade(im)).convert('RGBA')
    big(im, 'CHANCE 3', t, ST[7] + .05, 470, YEL, 170, 'WATCH THE MAN BEHIND', ST[7] + 1.7)
    tag(im, cam, a, 'ALBA', YEL)
    return hud(im, t, 'xx.')


def s9(t):
    u = t - ST[8]; T = 9.75 + max(0, u - .55) * .72; m = P3('MES', T)
    if u < 1.58:
        T = 9.75 + u * .32; m = P3('MES', T); y, _ = head('MES', T); d = np.array([math.sin(y), math.cos(y)])
        cam = Cam((m[0] + d[0] * lerp(5.6, 4.0, u / 1.6), .62, m[1] + d[1] * 4 + 1.5), (m[0], 1.06, m[1]), 40)
        im = S.shoot(cam, everyone(T), ball=tuple(ball(T)), t=t, dim=.7, spot=(m[0], m[1], 2.4), grass=8, focus=tuple(m), marks=[ring(*m, 1.0, YEL, .9)])[0]
        im = Image.fromarray(L.grade(im)).convert('RGBA'); 
        return hud(im, t, 'xx.')
    T = 10.28 + (u - 1.58) * .62; b = ball(T); a = P3('ALB', T); m = P3('MES', T)
    c = lerp3((a[0] - .5, 0, a[1] + 1.5), (m[0] + 1.5, 0, m[1] - 5), ss(10.45, 11.2, T))
    cam = Cam((c[0] + 6.5, 1.5, c[2] - 6.5), (c[0], .8, c[2] + .8), 46)
    s0, e0 = foot('ALB', 10.45), foot('MES', 11.27)
    im = S.shoot(cam, everyone(T), ball=tuple(b), spin=roll(T), t=t, focus=(c[0], c[2]), grass=7, marks=[beam((s0[0], s0[2]), (e0[0], e0[2]), RED, .9, .20, ss(10.45, 11.2, T))])[0]
    return hud(Image.fromarray(L.grade(im)).convert('RGBA'), t, 'xx.')


def s10(t):
    u = t - ST[9]; hit = .62
    T = 11.02 + u * .40 if u < hit else 11.27 + (u - hit) * .47
    m = P3('MES', T)
    if u < hit:
        cam = Cam((m[0] + 2.5, .30, m[1] - 2.3), (m[0] + .25, .98, m[1] + .1), 50, roll=3)
        im = S.shoot(cam, everyone(T), ball=tuple(ball(T)), spin=roll(T), t=t, dim=.72, spot=(m[0], m[1], 3), grass=7, focus=tuple(m))[0]
        im = Image.fromarray(L.grade(im)).convert('RGBA')
    elif u < hit + .20:       # the hit: his outline in club colours, three pictures long each
        T = 11.29; cam = Cam((m[0] + 2.5, .30, m[1] - 2.3), (m[0] + .25, .98, m[1] + .1), 50 - 30 * (u - hit), roll=3)
        me = [q for q in everyone(T) if q[0] is T_['MES']]
        _, k, _ = S.shoot(cam, me, ball=tuple(foot('MES', 11.27)), lod=30)
        i = int((u - hit) / .067); bg, fg = [('#ffd21f', '#101a4a'), ('#a5143c', '#ffffff'), ('#1b3f9c', '#ffd21f')][min(i, 2)]
        y, x = np.mgrid[0:H, 0:W].astype('f4'); b = cam.project(foot('MES', 11.27), W, H)
        an = np.arctan2(y - b[1], x - b[0]); r = np.hypot(x - b[0], y - b[1])
        rng = np.random.default_rng(i); st = np.zeros_like(r); 
        for q in rng.uniform(-math.pi, math.pi, 46):
            dd = np.abs((an - q + math.pi) % (2 * math.pi) - math.pi); st = np.maximum(st, np.clip((rng.uniform(.012, .035) * np.clip((r - rng.uniform(170, 420)) / 700, 0, 1) - dd) * 260, 0, 1))
        A, Bc = np.array(L._px(bg), 'f4'), np.array(L._px(fg), 'f4')
        im = A + (Bc - A) * st[..., None]; k = (k.astype('f4') / 255)[..., None]
        im = im + (np.array((12, 14, 30), 'f4') - im) * np.maximum(k, 0)
        im[r < 74] = Bc; im = Image.fromarray(im.astype('u1')).convert('RGBA'); return im
    else:                     # behind the ball all the way in
        b = ball(T); d = GOAL - foot('MES', 11.27); d /= np.linalg.norm(d)
        q = ss(11.36, 12.0, T); back = lerp(3.4, 2.0, q)
        cam = Cam((b[0] - d[0] * back, b[1] + lerp(.55, .30, q), b[2] - d[2] * back + .35), (b[0] + d[0] * 4, lerp(1.0, .75, q), b[2] + d[2] * 4 + .15), 62)
        im = S.shoot(cam, everyone(T, skip=('MES',)), ball=tuple(b), spin=roll(T), t=t, jump=ss(12.0, 12.3, T), focus=(b[0], b[2]), net=((GOAL[0] + 2.1, .6, GOAL[2]), .5 * ss(12.2, 12.4, T)))[0]
        im = Image.fromarray(L.grade(im, flash=.55 * (1 - ss(hit + .2, hit + .42, u)))).convert('RGBA')
        big(im, '2-3', t, ST[9] + 2.05, 500, YEL, 260)
    return hud(im, t, 'xxx' if T > 12.1 else 'xx.', score='2-3' if T > 12.1 else '2-2')


def s11(t):
    u = t - ST[10]; p = np.array([43.0, -24.0]); y = rad(118)
    pose = dict(JOY); pose['Laa'] += 6 * math.sin(u * 5); pose['Raa'] += 6 * math.sin(u * 5 + 1)
    a = rad(lerp(100, 138, ss(0, 4.4, u)))
    cam = Cam((p[0] + 4.4 * math.sin(a), .72, p[1] + 4.4 * math.cos(a)), (p[0], 1.32, p[1]), 44)
    im = S.shoot(cam, [(T_['MES'], *p, y, pose)], t=t, jump=.25, grass=8, focus=tuple(p))[0]
    im = Image.fromarray(L.grade(im)).convert('RGBA')
    big(im, '500', t, word('five'), 430, YEL, 260, 'GOALS FOR BARCELONA', word('last', 1, ST[10]) - .14)
    big(im, 'LAST KICK', t, word('last', 1, ST[10]), 430, WHT, 170)
    return im


_cache = {}


def s12(t):
    u = t - ST[11]
    q = word('which')
    if t < q:
        v = max(0, u); T = 2.62 + .13 * v
        m, p = P3('MAR', T), P3('ROB', T); c = (m + p) / 2
        cam = Cam((c[0] - 3.4, 1.35, c[1] + 3.0 - .2 * v), (c[0] + .3, 1.05, c[1]), 42)
        im = S.shoot(cam, everyone(T), ball=tuple(ball(T)), t=t, dim=.6, spot=(c[0], c[1], 2.8), focus=tuple(c))[0]
        im = np.asarray(Image.fromarray(L.grade(im)).convert('L').convert('RGB')).astype('f4') * .55 + L.grade(im) * .45
        im = Image.fromarray(im.astype('u1')).convert('RGBA')
        big(im, '"MAKE THE FOUL"', t, word('make'), 470, YEL, 140, 'MARCELO, AFTER THE MATCH')
        return im
    if 'p' not in _cache:       # the three chances, one above the other
        f = lambda im, y: im.convert('RGB').crop((0, y, W, y + 640))
        _cache['p'] = [f(Image.fromarray(L.grade(S.shoot(Cam((-9.6, .9, 20.0), (-12.0, .9, 15.3), 74), everyone(2.95), ball=tuple(ball(2.95)))[0])), 640),
                       f(Image.fromarray(L.grade(S.shoot(Cam((14.6, 2.4, -14.2), (20.2, .9, -9.2), 72), everyone(7.7), ball=tuple(ball(7.7)))[0])), 640),
                       f(Image.fromarray(L.grade(S.shoot(Cam((40.5, 1.3, -6.8), (35.6, .95, -2.6), 72), everyone(10.7), ball=tuple(ball(10.7)))[0])), 640)]
    im = Image.new('RGBA', (W, H), (8, 11, 24, 255)); n = [word(x_, 1, q) for x_ in ('one', 'two', 'three')]
    for i, pic in enumerate(_cache['p']):
        x = int((1 - ss(q + i * .09, q + .3 + i * .09, t)) * W * (1 if i % 2 else -1)); now = n[i] <= t < (n[i + 1] if i < 2 else 99)
        a = np.asarray(pic).astype('f4') * (1.06 if now else .62); im.paste(Image.fromarray(np.clip(a, 0, 255).astype('u1')), (x, i * 640 + 4))
        L.put(im, L.label(str(i + 1), L.ANTON, 250, YEL if now else WHT, ew=14), W * .84 + x, i * 640 + 320, k=1.12 if now else 1)
        L.put(im, L.label(['MARCELO: FOUL ROBERTO', 'SOMEONE: TACKLE GOMES', 'ANYONE: WATCH MESSI'][i], L.BC, 60, WHT, ew=6), W * .36 + x, i * 640 + 90)
    return im


SHOTS = [s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12]
CAPY = {3: 1500}       # shots whose words sit elsewhere: here they would cover the hand


def frame(t, caps=True):
    i = next(k for k in range(12) if t < ST[k + 1])
    im = SHOTS[i](t)
    if not isinstance(im, Image.Image):
        im = Image.fromarray(im).convert('RGBA')
    if caps and not (i == 11 and t > word('which') - .05):
        for r in V:
            if r['start'] - .05 <= t < r['end'] + .3 and not any(q['start'] - .05 <= t for q in V[V.index(r) + 1:]):
                L.captions(im, r['words'], t, CAPY.get(i, 1370), who='COMMENTATOR' if r['who'] == 'c' else None)
    return im.convert('RGB')


def sheet(out, ts):
    n = min(8, len(ts)); rows = -(-len(ts) // n); w = 2000 // n; h = w * 16 // 9
    o = Image.new('RGB', (w * n, h * rows))
    for i, t in enumerate(ts):
        o.paste(frame(t).resize((w, h), Image.LANCZOS), (i % n * w, i // n * h))
    o.save(out)


def film(out, a=0.0, b=ST[-1], jobs=None):
    """Draws the pictures with a few programs side by side, then joins them."""
    n, jobs = round((b - a) * FPS), jobs or max(1, (os.cpu_count() or 2) // 2)
    with tempfile.TemporaryDirectory() as d:
        ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), 'part', d, str(a), str(n), str(k), str(jobs)]) for k in range(jobs)]
        if any([p.wait() for p in ps]):
            raise SystemExit('a picture could not be drawn; see above')
        v = os.path.join(FOLDER, 'voice.wav')
        sound = ['-ss', str(a), '-t', str(b - a), '-i', v, '-c:a', 'aac', '-b:a', '192k'] if os.path.exists(v) else []
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{d}/%05d.jpg', *sound, '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)


if __name__ == '__main__':
    what, out, more = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3:]]
    if what == 'sheet':
        sheet(out, more)
    elif what == 'film':
        film(out, *more[:2])
    elif what == 'part':        # used by film()
        a, n, k, jobs = more[0], int(more[1]), int(more[2]), int(more[3])
        for i in range(k, n, jobs):
            frame(a + i / FPS + 1e-4).save(f'{out}/{i:05d}.jpg', quality=95)
    else:
        raise SystemExit(__doc__)
