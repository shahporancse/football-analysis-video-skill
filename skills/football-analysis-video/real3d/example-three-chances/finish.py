"""Puts words, the score and the clip-to-3D change on the rendered pictures and makes the film, in full size and small for a phone.

    python finish.py out.mp4 [1 5 10]

The voice (voice.wav, made from toon3d/example-three-chances/voice.json) and the folder snd/ are not in the repo: without them the film is silent.
"""
import sys, os, json, subprocess, glob
import numpy as np, cv2
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); TOON = os.path.join(HERE, '..', '..', 'toon3d'); sys.path.insert(0, TOON)
import look2d as L, clip3d as C
W, H, FPS = 1080, 1920, 24
RAW = os.path.join(HERE, 'raw'); V = json.load(open(os.path.join(TOON, 'example-three-chances', 'voice.json'))); FZ, C0, C1 = .50, .78, 1.42
START, LONG = {1: 0.0, 5: 17.5, 10: 34.62}, {1: 2.95, 5: 4.5, 10: 2.88}; YEL, WHT, RED = '#ffd21f', '#ffffff', '#ff4d5e'


def word(txt, n=1, after=0):
    w = [w[1] for r in V for w in r['words'] if w[1] >= after and w[0].strip('.,!?').lower() == txt.lower()]; return w[n - 1]


def raw(s, i):
    n = len(glob.glob(f'{RAW}/{s:02d}_*.png')); a = np.asarray(Image.open(f'{RAW}/{s:02d}_{min(i, n - 1):04d}.png').convert('RGB')); a = cv2.resize(a, (W, H), interpolation=cv2.INTER_LANCZOS4); b = cv2.GaussianBlur(a, (0, 0), 1.6); return cv2.addWeighted(a, 1.45, b, -.45, 0)


def film(a, i, lift=1.42):
    """Soft glow, darker corners, fine grain."""
    f = a.astype('f4') / 255; f = 1 - (1 - f) ** lift; a = (f * 255).astype('u1'); a = L.grade(a, glow=.42, vig=.30); g = np.random.default_rng(i).normal(0, 3.2, (H // 2, W // 2, 1)).astype('f4'); return np.clip(a + cv2.resize(g, (W, H))[..., None], 0, 255).astype('u1')


def big(im, s, t, t0, y, col, size, t1=99):
    if t0 <= t < t1: L.put(im, L.label(s, L.ANTON, size, col, ew=int(size * .06)), W / 2, y, min(1, (t1 - t) / .12), L.pop(t, t0))


def cross(im, t, t0, y=470, size=320):
    if t < t0: return
    lay = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); m = int(size * .2); u1, u2 = min(1, (t - t0) / .09), min(1, max(0, (t - t0 - .09) / .09)); w = int(size * .13)
    for col, ww in (((10, 12, 24, 255), w + 22), ((229, 48, 74, 255), w)):
        d.line([m, m, m + (size - 2 * m) * u1, m + (size - 2 * m) * u1], fill=col, width=ww)
        if u2: d.line([size - m, m, size - m - (size - 2 * m) * u2, m + (size - 2 * m) * u2], fill=col, width=ww)
    L.put(im, lay, W / 2, y)


def picture(s, i):
    u = i / FPS; t = START[s] + u
    if s == 1 and u < C1:
        k = round(FZ * FPS)
        if u < C0: a = C.tv(raw(1, min(i, k)), min(u, FZ))
        else:
            m = cv2.resize(np.asarray(Image.open(f'{RAW}/mask.png').convert('RGBA'))[..., 3], (W, H)); a = C.change(C.tv(raw(1, k), FZ), film(raw(1, k), i, 1.18), m, (u - C0) / (C1 - C0))
    else: a = film(raw(s, i), i, 1.42 if s == 10 else 1.18)
    im = Image.fromarray(a).convert('RGBA')
    if s == 5: miss = word('miss') + .12; cross(im, t, miss) if t < miss + .65 else None
    if s == 10 and u > 2.05: big(im, '2-3', t, START[10] + 2.05, 520, YEL, 270)
    if s != 1: goal = s == 10 and u > 2.0; L.strip(im, 'RMA', '2-3' if goal else '2-2', 'FCB', '90+2', ('#f4f4f7', '#a5143c')); L.chances(im, 'xxx' if goal else 'xx.' if s == 10 else 'xoo' if t > word('miss') + .12 else '.oo', t)
    for j, r in enumerate(V):
        if r['start'] >= START[s] - .1 and r['start'] - .05 <= t < r['end'] + .3 and not any(q['start'] - .05 <= t for q in V[j + 1:]): L.captions(im, r['words'], t, 455 if s == 10 and u < .97 else 1500, who='COMMENTATOR' if r['who'] == 'c' else None)
    return im.convert('RGB')


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); S = [int(x) for x in sys.argv[2:]] or [1, 5, 10]; wav = out[:-4] + '.wav'; sound = os.path.exists(os.path.join(HERE, 'voice.wav'))
    if sound: subprocess.run([sys.executable, 'mix.py', wav] + [f'{START[s]}-{START[s] + round(LONG[s] * FPS) / FPS}' for s in S], check=True, cwd=HERE)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', *(['-i', wav] if sound else []), '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for s in S:
        for i in range(round(LONG[s] * FPS)): p.stdin.write(np.asarray(picture(s, i)).tobytes())
    p.stdin.close(); p.wait(); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', out, '-vf', 'scale=720:-2', '-c:v', 'libx264', '-profile:v', 'main', '-crf', '24', '-preset', 'slow', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out[:-4] + '-phone.mp4'])
