"""Real positions from one picture of the match: name a few points of the pitch and click the players' feet, and get metres back.

    fav.py positions --picture frame.jpg --points points.json --out folder

points.json: {"pitch": {"right box near corner": [1204, 640], ...}, "players": {"h6": [710, 588], ...}}
`left` and `right` are the ends as the picture shows them, `far` is the touchline at the top. The answer uses the pitch of the scenes: x 0-105 from left to right, y 0-68 from far to near.
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw


def landmarks():
    out = {'centre spot': (52.5, 34), 'halfway far': (52.5, 0), 'halfway near': (52.5, 68), 'circle far': (52.5, 24.85), 'circle near': (52.5, 43.15),
           'circle left': (43.35, 34), 'circle right': (61.65, 34)}
    arc = math.sqrt(9.15 ** 2 - 5.5 ** 2)
    for end, at in (('left', lambda d: d), ('right', lambda d: 105 - d)):
        out[f'{end} spot'] = (at(11), 34)
        out[f'{end} arc top'] = (at(20.15), 34)
        for side, s in (('far', -1), ('near', 1)):
            out[f'{end} corner {side}'] = (at(0), 34 + s * 34)
            out[f'{end} box {side} corner'] = (at(16.5), 34 + s * 20.15)            # where the side of the box meets its front
            out[f'{end} box {side} goal line'] = (at(0), 34 + s * 20.15)
            out[f'{end} six-yard {side} corner'] = (at(5.5), 34 + s * 9.15)
            out[f'{end} six-yard {side} goal line'] = (at(0), 34 + s * 9.15)
            out[f'{end} post {side}'] = (at(0), 34 + s * 3.66)                      # foot of the post
            out[f'{end} arc {side}'] = (at(16.5), 34 + s * arc)
    return out


LINES = [[(0, 0), (105, 0), (105, 68), (0, 68), (0, 0)], [(52.5, 0), (52.5, 68)]]
for _a, _b, _c in ((0, 16.5, 5.5), (105, 88.5, 99.5)):
    LINES += [[(_a, 13.85), (_b, 13.85), (_b, 54.15), (_a, 54.15)], [(_a, 24.85), (_c, 24.85), (_c, 43.15), (_a, 43.15)]]
LINES.append([(52.5 + 9.15 * math.cos(i / 24 * math.pi), 34 + 9.15 * math.sin(i / 24 * math.pi)) for i in range(49)])


def flat(src, dst):
    """The 3x3 matrix that takes flat points src to dst (at least four), by least squares on scaled numbers."""
    src, dst = np.asarray(src, float), np.asarray(dst, float)

    def scale(p):
        c, s = p.mean(0), math.sqrt(2) / max(1e-9, np.linalg.norm(p - p.mean(0), axis=1).mean())
        return np.array([[s, 0, -s * c[0]], [0, s, -s * c[1]], [0, 0, 1]])
    A, B = scale(src), scale(dst)
    p, q = through(A, src), through(B, dst)
    rows = []
    for (x, y), (u, v) in zip(p, q):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    M = np.linalg.inv(B) @ np.linalg.svd(np.array(rows))[2][-1].reshape(3, 3) @ A
    return M / M[2, 2]


def through(M, p):
    q = np.hstack([np.asarray(p, float), np.ones((len(p), 1))]) @ M.T
    return q[:, :2] / q[:, 2:]


def solve(pitch):
    """pitch = {name: (pixel x, y)}. Returns (matrix pixels -> metres, {name: miss in metres when the point is left out})."""
    known = landmarks()
    wrong = [n for n in pitch if n not in known]
    if wrong:
        raise ValueError(f'no such point: {", ".join(wrong)}. Known: {", ".join(known)}')
    if len(pitch) < 4:
        raise ValueError('at least four points of the pitch are needed, and a fifth to check them')
    names = list(pitch)
    px, m = np.array([pitch[n] for n in names], float), np.array([known[n] for n in names], float)
    for i in range(len(names)):       # points on one line say nothing about the other direction
        if np.linalg.matrix_rank(np.delete(m, i, 0) - np.delete(m, i, 0).mean(0), tol=1.0) < 2:
            raise ValueError('nearly all points lie on one line. Add points on another line')
    miss = {}
    if len(names) > 4:
        for i, n in enumerate(names):
            M = flat(np.delete(px, i, 0), np.delete(m, i, 0))
            miss[n] = float(np.linalg.norm(through(M, px[i:i + 1])[0] - m[i]))
    return flat(px, m), miss


def locate(pitch, players):
    M, miss = solve(pitch)
    at = through(M, list(players.values())) if players else np.zeros((0, 2))
    return {k: (round(float(x), 1), round(float(y), 1)) for k, (x, y) in zip(players, at)}, miss, M


def run(picture, points, folder):
    with open(points, encoding='utf-8') as fh:
        d = json.load(fh)
    try:
        at, miss, M = locate(d['pitch'], d.get('players', {}))
    except ValueError as e:
        sys.exit(str(e))
    os.makedirs(folder, exist_ok=True)
    im = Image.open(picture).convert('RGB')
    dr, back, r = ImageDraw.Draw(im), np.linalg.inv(M), max(4, im.width // 240)
    seen = lambda p: (np.append(p, 1) @ back.T)[2] * (np.append((52.5, 34) if not at else next(iter(at.values())), 1) @ back.T)[2] > 0
    for line in LINES:
        pts = [(a[0] + (b[0] - a[0]) * i / 40, a[1] + (b[1] - a[1]) * i / 40) for a, b in zip(line, line[1:]) for i in range(41 if len(line) < 9 else 2)]
        for a, b in zip(pts, pts[1:]):
            if seen(a) and seen(b):
                (x0, y0), (x1, y1) = through(back, [a, b])
                if max(abs(x0), abs(y0), abs(x1), abs(y1)) < 4 * im.width:
                    dr.line([(x0, y0), (x1, y1)], fill=(255, 214, 0), width=max(2, r // 2))
    for x, y in d['pitch'].values():
        dr.ellipse([x - r, y - r, x + r, y + r], outline=(255, 40, 40), width=3)
    for k, (x, y) in d.get('players', {}).items():
        dr.ellipse([x - r, y - r / 2, x + r, y + r / 2], outline=(60, 230, 255), width=3)
        dr.text((x + r + 3, y - r), f'{k} {at[k][0]:.0f},{at[k][1]:.0f}', fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    check = os.path.join(folder, 'positions.jpg')
    im.save(check, quality=92)
    with open(os.path.join(folder, 'positions.json'), 'w', encoding='utf-8') as fh:
        json.dump({'players': at, 'miss_metres': {k: round(v, 2) for k, v in miss.items()}}, fh, indent=1)
    for k, (x, y) in at.items():
        print(f"    '{k}': ({x}, {y})," + ('' if -2 <= x <= 107 and -2 <= y <= 70 else '   # outside the pitch: is that pixel his foot?'))
    if not miss:
        print('\nOnly four points: nothing checks them. Add a fifth.')
    else:
        n, worst = max(miss.items(), key=lambda k: k[1])
        print(f'\nLeft out one by one, the points come back within {sum(miss.values()) / len(miss):.1f} m on average. Worst: {n}, {worst:.1f} m.' + (' One of the points is wrong, or they are too close together.' if worst > 3 else ''))
    print(f'Look at {check}: the yellow lines must lie on the white ones.')
