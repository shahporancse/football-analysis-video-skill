"""From a real match clip into our 3D, and back.

How it goes: the clip runs, freezes on one picture, the players turn into 3D first, then a ring of grass-coloured brush strokes
grows from them to the edge of the picture and leaves the 3D pitch behind it. The 3D scene stands still in the same pose, and the camera starts to move.

    cam = match_camera(pixels, pitch_points, W, H)          # the same camera as the frozen picture, from 5 or more points on the pitch lines
    frame = change(still, img3d, mask, u)                   # u from 0 (all clip) to 1 (all 3D)

It works on plain pictures, so any renderer can use it. Only use a clip you have the right to publish.
"""
import math, subprocess
import numpy as np
import cv2


def read_clip(file, t, W, H, x=.5):
    """One picture of a video at time t, filled to W x H. x = which part of a wide picture to keep, 0 left .. 1 right."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, t):.3f}', '-i', file, '-frames:v', '1', '-vf',
                          f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:(iw-{W})*{x}:(ih-{H})/2", '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    if len(raw) != W * H * 3:
        raise ValueError(f'no picture at {t:.2f} s in {file}')
    return np.frombuffer(raw, 'u1').reshape(H, W, 3).copy()


def match_camera(px, world, W, H, guess=((0, 14, 60), (0, 0, 0), 25)):
    """Finds the camera of a picture. px = [(x, y)] in pixels, world = [(x, y, z)] in metres for the same points: line corners, the centre spot, a goal post.
    Five points or more, spread out. Returns (Cam, average miss in pixels). A miss above about 6 pixels means one of the points is wrong."""
    from stage import Cam
    px, world = np.array(px, float), np.array(world, float)
    if len(px) < 5 or len(px) != len(world):
        raise ValueError('give at least five points, with one place on the pitch for each')

    def pic(v):
        c = Cam(v[:3], v[:3] + np.array([math.sin(v[3]) * math.cos(v[4]), math.sin(v[4]), -math.cos(v[3]) * math.cos(v[4])]), math.degrees(math.exp(v[5])), v[6])
        q = (c.matrix(W / H) @ np.hstack([world, np.ones((len(world), 1))]).T).T
        w = np.maximum(q[:, 3], 1e-3)
        return c, np.stack([(q[:, 0] / w * .5 + .5) * W, (.5 - q[:, 1] / w * .5) * H], 1)
    e, a, f = (np.array(guess[0], float), np.array(guess[1], float), guess[2])
    best = None
    for dx in (-25, 0, 25):
        for hy in (.6, 1, 1.8):
            for zf in (.5, 1, 2):
                eye = e * [1, hy, 1] + [dx, 0, 0]; d = a + world.mean(0) * .8 - eye; d /= np.linalg.norm(d)
                v = np.array([*eye, math.atan2(d[0], -d[2]), math.asin(d[1]), math.log(math.radians(f * zf)), 0.0]); lam = 1e-2
                scale = np.array([5, 5, 5, .1, .1, .2, 2.0])
                r = (pic(v)[1] - px).ravel()
                for _ in range(80):
                    J = np.stack([((pic(v + np.eye(7)[i] * scale[i] * 1e-4)[1] - px).ravel() - r) / (scale[i] * 1e-4) for i in range(7)], 1)
                    A = J.T @ J
                    step = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -J.T @ r)
                    nr = (pic(v + step)[1] - px).ravel()
                    if nr @ nr < r @ r:
                        done = (r @ r - nr @ nr) < 1e-7 * (r @ r); v, r, lam = v + step, nr, lam * .4
                        if done:
                            break
                    else:
                        lam *= 5
                        if lam > 1e9:
                            break
                miss = float(np.hypot(*r.reshape(-1, 2).T).mean())
                if best is None or miss < best[1]:
                    best = (pic(v)[0], miss)
    return best


_strokes = {}


def _field(W, H, seed, lean):
    """Long thin brush strokes, leaning like cut grass: for each pixel how early it goes (0..1) and which stroke it belongs to."""
    k = (W, H, seed, lean)
    if k not in _strokes:
        rng = np.random.default_rng(seed)
        w, h = W // 2, H // 2
        n, L = rng.random((h, w)).astype('f4'), int(h * .085)
        ker = np.zeros((L, L), 'f4')
        c, a = L / 2, math.radians(lean)
        cv2.line(ker, (int(c - math.sin(a) * c), int(c + math.cos(a) * c)), (int(c + math.sin(a) * c), int(c - math.cos(a) * c)), 1.0, 1)
        n = cv2.GaussianBlur(n, (0, 0), 1.4)
        f = cv2.filter2D(n, -1, ker / ker.sum(), borderType=cv2.BORDER_REFLECT)
        r = f.ravel().argsort().argsort().reshape(h, w).astype('f4') / (w * h)      # even spread from 0 to 1
        _strokes[k] = cv2.resize(r, (W, H), interpolation=cv2.INTER_LINEAR)
    return _strokes[k]


def change(still, img3d, mask, u, seed=2, lean=24, cols=((232, 214, 128), (150, 190, 84), (34, 74, 34))):
    """One picture of the change. still = the frozen clip, img3d = our 3D from the same camera, mask = where our players are (0..255)."""
    H, W = still.shape[:2]
    if u <= 0:
        return still.copy()
    if u >= 1:
        return img3d.copy()
    F = _field(W, H, seed, lean)
    ss = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
    m = mask.astype('f4') / 255
    # distance from the players, in picture widths
    s = 4
    small = cv2.resize((m > .3).astype('u1'), (W // s, H // s), interpolation=cv2.INTER_AREA)
    if small.any():
        ys, xs = np.nonzero(small)
        cx, cy = xs.mean() * s, ys.mean() * s
        rx, ry = max(W * .16, (np.percentile(xs, 97) - np.percentile(xs, 3)) * s * .62), max(H * .10, (np.percentile(ys, 97) - np.percentile(ys, 3)) * s * .62)
    else:
        cx, cy, rx, ry = W / 2, H / 2, W * .3, H * .3
    y, x = np.mgrid[0:H, 0:W].astype('f4')
    d = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)           # 1 = an oval round the players
    far = float(max(d[0, 0], d[0, -1], d[-1, 0], d[-1, -1]))
    out = still.astype('f4')
    # 1. the players themselves change, stroke by stroke
    a = ss(0, .18, u + (.5 - F) * .16) * m
    new = img3d.astype('f4')
    out += (new - out) * a[..., None]
    # 2. the ring opens. Strokes at its edge are torn: each goes at its own moment
    R = .55 + (far + 1.0) * float(ss(.16, 1.0, np.float32(u))) ** 1.25
    edge = d + (F - .5) * .9
    b = np.clip((R - edge) / .035, 0, 1) * (u > .16)
    out += (new - out) * np.maximum(b, a)[..., None]
    # 3. bright strokes run along the edge
    rim = np.exp(-((edge - max(R, 1.0 if u < .3 else 0)) / .16) ** 2) * ss(.02, .12, np.float32(u))
    G = _field(W, H, seed + 7, lean)
    for i, (c, lo) in enumerate(zip(cols, (.90, .80, .72))):
        hit = np.clip((G - lo) / .02, 0, 1) * np.clip((lo + .075 - G) / .02, 0, 1) * np.clip(rim * 1.6 - .25, 0, 1) * (1 - m * .8)
        out += (np.array(c, 'f4') - out) * hit[..., None] * .92
    return np.clip(out, 0, 255).astype('u1')


def tv(img, t=0, seed=0):
    """Makes one of our own pictures look like a television picture. Only to test the change while there is no real clip."""
    h, w = img.shape[:2]
    q = cv2.resize(cv2.resize(img, (w * 9 // 20, h * 9 // 20), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_LINEAR).astype('f4')
    q = cv2.GaussianBlur(q, (0, 0), 1.6)
    n = np.random.default_rng(seed + int(t * 100)).normal(0, 5, (h // 2, w // 2, 1)).astype('f4')
    q += cv2.resize(n, (w, h))[..., None]
    return np.clip(q * 1.03 + 6, 0, 255).astype('u1')
