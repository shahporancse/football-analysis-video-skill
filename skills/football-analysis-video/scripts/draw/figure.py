"""The cartoon players: flat shapes on joints, so that knees and elbows bend, feet push off and a turn takes a moment.

A posture is a list of numbers in the order of JOINTS. Angles are in radians: 0 hangs straight down, positive swings the way the player faces.
Lengths are in units of which a standing player has 440.
"""
import functools, math

from PIL import Image, ImageDraw

JOINTS = ('hip_a', 'knee_a', 'hip_b', 'knee_b', 'arm_a', 'elbow_a', 'arm_b', 'elbow_b', 'lean', 'bob', 'rot', 'lift', 'turn')
TALL = 440
LINE = (25, 25, 30)
BOX, WIDE = (-180, 180, -20, 460), (-330, 330, -110, 460)   # what a picture shows, feet at 0,0; the wide one is for a player who falls or dives
NIGHT = (10, 16, 32)


def smooth(s):
    s = min(1.0, max(0.0, s))
    return s * s * (3 - 2 * s)


def posture(pose, u=0.5, speed=5.0, phase=0.0, t=0.0, seed=0, rot=0, lift=0.0, turn=1):
    """`u`: how far through a kick or a jump, 0 to 1. `phase`: of the stride. `t`: seconds, for breathing and waving."""
    bob = 0
    if pose == 'run':
        amp, s, c = min(1, 0.35 + speed / 7), math.sin(phase), math.cos(phase)
        v = [0.8 * amp * s, 0.15 + 1.25 * amp * max(0, c), -0.8 * amp * s, 0.15 + 1.25 * amp * max(0, -c), -0.8 * amp * s, 1.25, 0.8 * amp * s, 1.25, 0.05 + 0.13 * amp]
        bob = 9 * amp * abs(c)
    elif pose == 'kick':
        e = smooth(u)
        v = [-0.15, 0.15, -0.75 + 1.9 * e, 1.3 * (1 - e), 0.9 * e, 0.5, -0.8 * e, 0.5, 0.12 - 0.24 * e]
    elif pose == 'jump':
        v = [0.35, 0.7, -0.35, 1.0, 1.35, 0.6, -1.35, -0.5, -0.12 + 0.34 * smooth(u * 1.6 - 0.3)]
        lift = lift * 4 * u * (1 - u)
    elif pose == 'celebrate':
        v = [0.12, 0.1, -0.12, 0.1, 2.6 + 0.25 * math.sin(t * 9), 0.25, -2.6 + 0.25 * math.sin(t * 9 + 1), -0.25, 0]
        bob = 26 * abs(math.sin(t * 7 + seed))
    else:
        b = math.sin(t * 2.4 + seed)
        v = [0.09, 0.06, -0.09, 0.06, 0.2 + 0.03 * b, 0.22, -0.16, 0.25, 0.015 * b]
        bob = 1.2 * b
    if abs(rot) >= 50:   # a dive or a fall: arms ahead, legs loose
        v = [0.25, 0.35, -0.1, 0.25, 2.7, 0.1, 2.4, 0.1, 0]
    return v + [bob, rot, lift, turn]


def towards(c, k):
    return tuple(int(a + (b - a) * k) for a, b in zip(c, NIGHT)) if k else c


@functools.lru_cache(maxsize=4000)
def number(text, col, edge, size, squash, turned):
    from engine import ANTON, font
    f = font(ANTON, size)
    w, pad = f.getlength(text), max(2, size // 12)
    im = Image.new('RGBA', (int(w) + 4 * pad, int(size * 1.5)), edge + (0,))
    ImageDraw.Draw(im).text((im.width / 2, im.height / 2), text, font=f, fill=col, anchor='mm', stroke_width=pad // 2 + 1, stroke_fill=edge)
    if squash < 1:
        im = im.resize((max(1, int(im.width * squash)), im.height), Image.BILINEAR)
    return im.rotate(turned, resample=Image.BILINEAR, expand=True) if turned else im


@functools.lru_cache(maxsize=6000)
def surname(text, col, size, room, squash, turned):
    """The name as it is printed on the shirt: condensed to fit between the shoulders, long ones a little smaller too."""
    from engine import BCB, font
    f = font(BCB, size)
    w = f.getlength(text)
    if w > room * 1.25:
        f = font(BCB, max(4, int(size * max(0.72, room * 1.25 / w))))
        w = f.getlength(text)
    im = Image.new('RGBA', (int(w) + 4, int(size * 1.4)), col + (0,))
    ImageDraw.Draw(im).text((im.width / 2, im.height / 2), text, font=f, fill=col, anchor='mm')
    im = im.resize((max(1, int(min(w, room) * squash)), im.height), Image.LANCZOS)
    return im.rotate(turned, resample=Image.BICUBIC, expand=True) if turned else im


def draw(player, kit, skin, hair, style, v, height, shift=(0.0, 0.0), night=0.0, fine=3, name=None):
    """RGBA picture of shirt number `player`, `height` pixels tall and the pixel in it where the feet stand. `shift`: the fraction of a pixel left over by the caller."""
    hip_a, knee_a, hip_b, knee_b, arm_a, elbow_a, arm_b, elbow_b, lean, bob, rot, _, turn = v
    x0, x1, y0, y1 = WIDE if abs(rot) > 6 else BOX
    px = height / TALL
    k = px * fine
    side = -1 if turn < 0 else 1
    thin = max(0.84, abs(turn))   # halfway through a turn a body looks narrower
    r0 = math.radians(-rot)
    cr, sr = math.cos(r0), math.sin(r0)
    up = 160 * (1 - 0.62 * abs(math.sin(r0))) + bob
    size = (math.ceil((x1 - x0) * px) + 1, math.ceil((y1 - y0) * px) + 1)
    im = Image.new('RGBA', (size[0] * fine, size[1] * fine), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    C = {q: towards(kit[q], night) for q in ('shirt', 'sleeve', 'shorts', 'socks', 'num')}
    skin, hair, line, boot = (towards(c, night) for c in (skin, hair, LINE, (34, 34, 38)))

    def at(x, y):   # from the hips
        x, y = x * cr - y * sr, x * sr + y * cr
        return (x * side * thin - x0) * k + shift[0] * fine, (y1 - up - y) * k + shift[1] * fine

    def chest(x, y):
        c, s = math.cos(-lean), math.sin(-lean)
        return at(x * c - y * s, x * s + y * c)

    def capsule(p, q, wp, wq, col, edge=True):
        dx, dy = q[0] - p[0], q[1] - p[1]
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        for grow, c in ((2, line), (-2, col)) if edge else ((0, col),):
            a, b = (wp / 2 + grow) * k * thin, (wq / 2 + grow) * k * thin
            d.polygon([(p[0] + nx * a, p[1] + ny * a), (q[0] + nx * b, q[1] + ny * b), (q[0] - nx * b, q[1] - ny * b), (p[0] - nx * a, p[1] - ny * a)], fill=c)
            d.ellipse([p[0] - a, p[1] - a, p[0] + a, p[1] + a], fill=c)
            d.ellipse([q[0] - b, q[1] - b, q[0] + b, q[1] + b], fill=c)

    def arm(shoulder, a, bend):
        a -= lean
        sx, sy = shoulder
        ex, ey = sx + 46 * math.sin(a), sy - 46 * math.cos(a)
        b = a + bend
        hx, hy = ex + 40 * math.sin(b), ey - 40 * math.cos(b)
        gx, gy = hx + 9 * math.sin(b), hy - 9 * math.cos(b)
        capsule(at(hx, hy), at(gx, gy), 24, 24, skin)
        capsule(at(ex, ey), at(hx, hy), 28, 25, C['sleeve'])
        capsule(at(sx, sy), at(ex, ey), 32, 30, C['sleeve'])

    def leg(x, a, bend, shade):
        kx, ky = x + 78 * math.sin(a), -8 - 78 * math.cos(a)
        b = a - bend
        fx, fy = kx + 62 * math.sin(b), ky - 62 * math.cos(b)
        s = b * 0.7
        toe = lambda dx, dy: (fx + dx * math.cos(s) - dy * math.sin(s), fy + dx * math.sin(s) + dy * math.cos(s))
        dark = lambda c: tuple(int(q * shade) for q in c)
        capsule(at(x, -8), at(kx, ky), 42, 36, dark(skin))
        capsule(at(*toe(-5, -8)), at(*toe(20, -10)), 24, 20, boot)
        capsule(at(kx, ky), at(fx, fy), 38, 30, dark(C['socks']))

    def on_chest(x, y):
        c, s = math.cos(-lean), math.sin(-lean)
        return x * c - y * s, x * s + y * c

    edge = max(1, round(4 * k))
    arm(on_chest(-55, 100), arm_b, elbow_b)
    leg(-19, hip_b, knee_b, 0.84)
    leg(19, hip_a, knee_a, 1)
    d.polygon([at(*p) for p in ((-57, 34), (57, 34), (62, -30), (54, -40), (4, -38), (0, -22), (-4, -38), (-54, -40), (-62, -30))], fill=C['shorts'], outline=line, width=edge)
    arm(on_chest(57, 100), arm_a, elbow_a)
    capsule(chest(-3, 112), chest(-1, 134), 26, 26, skin, False)
    d.polygon([chest(*p) for p in ((-56, 128), (56, 128), (72, 114), (62, 16), (-62, 16), (-72, 114))], fill=C['shirt'], outline=line, width=max(1, round(5 * k)))
    if kit['trim']:
        for s in (-1, 1):
            d.line([chest(s * 66, 117), chest(s * 26, 123)], fill=towards(kit['trim'], night), width=max(1, round(8 * k)))
    turned = 2 * round(math.degrees((-lean) * side + r0 * side) / 2)
    pic = number(str(player), C['num'], tuple(int(c * 0.5) for c in C['shirt']), max(4, round((62 if name else 74) * k)), round(thin * 12) / 12, turned)
    prints = [(pic, chest(0, 50 if name else 66))]
    if name:
        prints.append((surname(name, C['num'], max(4, round(35 * k)), round(126 * k), round(thin * 12) / 12, turned), chest(0, 96)))
    for pic, (cx, cy) in prints:
        im.alpha_composite(pic, (max(0, int(cx - pic.width / 2)), max(0, int(cy - pic.height / 2))))
    # head
    ha = -0.4 * lean
    nx, ny = on_chest(0, 122)
    ch, sh = math.cos(ha), math.sin(ha)
    face = lambda x, y: at(nx + (6 + x) * ch - (52 + y) * sh, ny + (6 + x) * sh + (52 + y) * ch)
    spin = math.degrees(ha + r0) * side
    lying = abs(math.sin(math.radians(spin)))

    def oval(x, y, w, h, **kw):
        a, b = w + (h - w) * lying, h + (w - h) * lying
        px_, py_ = face(x, y)
        return [px_ - a * k * thin, py_ - b * k, px_ + a * k * thin, py_ + b * k]
    R = 52
    d.ellipse(oval(0, 0, R, R), fill=skin, outline=line, width=max(1, round(5 * k)))
    if style == 2:
        d.ellipse(oval(-R + 14, -10, 16, 20), fill=hair)
    y, w, h, a, b = ((12, R + 2, R - 6, 180, 360), (16, R, R - 14, 180, 360), (10, R + 4, R, 170, 370))[style]
    d.chord(oval(0, y, w, h), a - spin, b - spin, fill=hair, outline=line if style != 1 else None, width=edge if style != 1 else 0)
    for x in (6, 30):
        d.ellipse(oval(x, -4, 7, 8), fill=towards((255, 255, 255), night))
        d.ellipse(oval(x + 1, -5, 4, 5), fill=towards((20, 20, 20), night))
    d.arc(oval(20, -22, 16, 12), 20 - spin, 160 - spin, fill=towards((120, 40, 40), night), width=edge)
    return im.reduce(fine), (-x0 * px, y1 * px)

