"""The first two seconds: a real clip of Messi stops, and the stopped picture becomes our drawing. Then the film starts.

clip.json says which clip (link, licence, the moment, which part of the picture). The video itself is not in this repository: put it next to this
file as clip.mp4. Without it the film starts as before, with one of our own pictures made to look like television.
"""
from film import *
import cv2
HERE = os.path.dirname(os.path.abspath(__file__)); FILE = os.path.join(HERE, 'clip.mp4'); ON = os.path.isfile(FILE)
CLIP = json.load(open(os.path.join(HERE, 'clip.json'), encoding='utf-8'))
RUN = CLIP['to'] - CLIP['from']; HOLD, TURN, MOVE = .16, .62, .56          # the clip, the stop, the change, the camera's way back
PRE = round((RUN + HOLD + TURN + MOVE) * FPS) / FPS if ON else 0.0         # seconds before the film's own time 0
K16, R16 = 'barcelona-2016', 'real-madrid-2017'
MEN = dict(MES=mk(K16, 'MESSI', 10, skin=F1, hair='#3a271b', beard='#8f5630', puff=.02, height=1.70, long=True, boot='#d7e21f') if ON else None,
           RAM=mk(R16, 'RAMOS', 4, skin=F2, hair='#3a271b', beard='#4a3222', height=1.84, long=True, boot='#f4f6f8') if ON else None, MOD=mk(R16, 'MODRIC', 19, skin=F3, hair='#b98a4e', puff=.03, height=1.72, long=True, boot='#ff7a9c') if ON else None,
           CAR=mk(R16, 'CARVAJAL', 15, skin=F1, hair='#3a271b', beard='#5a3b26', height=1.73, long=True, boot='#ff7a3c') if ON else None)
AT = np.array([47.2, -3.20]); EAST = rad(90)
SHOT = P(lean=6, twist=6, roll=3, hp=8, Lsw=8, Lab=15, Lkn=38, Lan=18, Rsw=6, Rab=-19, Rkn=20, Ran=8, Laa=42, Las=10, Lel=46, Raa=44, Ras=14, Rel=52)          # just after the chip
SLID = P(lean=40, roll=-14, hp=20, Lsw=70, Lkn=112, Rsw=6, Rab=20, Rkn=104, Laa=40, Raa=30, Las=20, Lel=40, Rel=40); WIDE = P(lean=8, Lab=20, Rab=22, Lkn=22, Rkn=22, Laa=24, Raa=24, Lel=30, Rel=30)


def lens(k=0.0):
    """The camera of the frozen picture, far away with a long lens. k = 1: close behind him with a wide one; he stays the same size, the ground opens up."""
    d = math.exp(lerp(math.log(38), math.log(4.6), k)); h = lerp(2.12, 3.1, k); c = np.array([AT[0], lerp(.76, 1.02, k), AT[1] + CLIP.get('side', 0) * (1 - k)])
    return Cam((AT[0] - d, lerp(.95, 1.25, k), c[2]), c, 2 * math.degrees(math.atan(h / 2 / d)), near=max(.1, .5 * (d - 4.6)))


def people():
    return [(MEN['MES'], *AT, EAST, SHOT), (MEN['MOD'], 48.4, -3.50, rad(72), SLID), (MEN['RAM'], 49.4, -1.55, rad(-90), WIDE), (MEN['CAR'], 49.0, -5.35, rad(-70), WIDE)]


def ours(k, t): return S.shoot(lens(k), people(), ball=(50.6, 2.25, -2.1), t=t, focus=tuple(AT), lod=80 if k < .5 else 11, turf=(AT[0], AT[1], 13, 1.8 + 6 * k), cheer=.5, jump=.2)[:2]
def real(u): u = min(u, RUN - .02); return C.read_clip(FILE, CLIP['from'] + u, W, H, float(np.interp(u, *zip(*CLIP['x']))))          # x: the upright picture follows Messi
@functools.lru_cache(maxsize=1)
def stop(): return real(RUN), *ours(0, 0)


def whip(im, k):
    """Smeared sideways, for the jump from one place to another. k = 0 to 1."""
    n = int(k * W * .35) | 1; return Image.fromarray(cv2.blur(np.asarray(im.convert('RGB')), (n, 1))).convert('RGBA') if n > 3 else im


def credit(im, a):
    if a > 0: L.put(im, L.label(CLIP['credit'], L.BC, 38, '#ffffff', ew=4), W / 2, H - 110, a)
    return im


def picture(u):
    """u = seconds since the very first picture."""
    if u < RUN + HOLD: im = Image.fromarray(real(u) if u < RUN - .02 else stop()[0]); z = 1 + .03 * ss(RUN, RUN + HOLD, u)
    elif u < RUN + HOLD + TURN: a, b, m = stop(); return credit(Image.fromarray(C.change(a, L.grade(b), m, (u - RUN - HOLD) / TURN)).convert('RGBA'), 1 - ss(.0, .3, u - RUN - HOLD))
    else: q = u - RUN - HOLD - TURN; return whip(Image.fromarray(L.grade(ours(ss(0, MOVE, q), 0)[0])).convert('RGBA'), ss(MOVE - .13, MOVE, q))
    return credit(im.convert('RGBA'), 1)
