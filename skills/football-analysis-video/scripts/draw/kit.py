"""Scene-writing helpers: start a scene from its voice line, time cues to spoken words, idle movement, data panels."""
import functools, json, os, random, subprocess, unicodedata
from PIL import Image, ImageDraw, ImageOps
from config import AUDIO, CFG, PHOTOS, say
from engine import *
from hud import badge, put_text   # noqa: F401  badge is for the scenes that import kit
from stats import add_strip          # noqa: F401  and so is this
from timeline import *

WHITE = (255, 255, 255); GOLD = (255, 214, 0); DARK = (10, 12, 20)


def words(name):
    """Word timings for a voice line: audio/<name>.words.json, or an estimate from match.json "narration" (~2.6 words/s)."""
    p = os.path.join(AUDIO, name + '.words.json')
    if os.path.exists(p):
        with open(p, encoding='utf-8') as fh:
            return json.load(fh)
    out, t = [], 0.1
    for w in CFG.get('narration', {})[name].split():
        if w.startswith('['):
            continue
        d = 0.16 + 0.045 * len(w)
        out.append(dict(text=w, type='word', start=round(t, 3), end=round(t + d, 3)))
        t += d + (0.35 if w[-1] in '.!?।' else 0.15 if w[-1] in ',;:' else 0.03)
    return out


def dur(name):
    """Length of the voice line; falls back to the last word's end while there is no audio yet."""
    p = os.path.join(AUDIO, name + '.mp3')
    if os.path.exists(p):
        out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                             capture_output=True, text=True, check=True).stdout
        return float(out)
    return words(name)[-1]['end'] + 0.2


def cue(sc, phrase, n=1, end=False):
    """Narration time at which the n-th occurrence of `phrase` starts (or ends). Fails loudly if the voice never says it."""
    norm = lambda s: ''.join(c for c in unicodedata.normalize('NFC', s).lower() if c == "'" or unicodedata.category(c)[0] not in 'PSZ')
    want = [norm(w) for w in phrase.split()]
    ws = [w for w in sc.words if not w['text'].startswith('[')]
    said = [norm(w['text']) for w in ws]
    # Whole words first; then beginnings, because many languages attach endings to names.
    for same in (str.__eq__, str.startswith):
        hits = [i for i in range(len(ws) - len(want) + 1) if all(same(a, b) for a, b in zip(said[i:], want))]
        if len(hits) >= n:
            i = hits[n - 1]
            return ws[i + len(want) - 1]['end'] if end else ws[i]['start']
    raise ValueError(f"{sc.name}: the narration never says {phrase!r}")


def mk(name, voice_at=0.5, tail=1.2, title=None, sub=None, col=HOME_COL):
    d = dur(name)
    sc = Scene(name, voice_at + d + tail, name, voice_at)
    sc.vdur = d
    sc.warp = [(-10, -10), (1000, 1000)]
    sc.words = words(name)
    sc.minute_changes = []
    if title:
        sc.addh(type='chip', t0=-voice_at + 0.1, t1=3.6, title=title, sub=sub or '', col=col)
    return sc

def jitter(sc, pid, x, y, t0, t1, amp=0.6, seed=0):
    rng = random.Random(f'{pid}{seed}')
    keys = []
    t = t0
    while t <= t1:
        keys.append((t, x + rng.uniform(-amp, amp), y + rng.uniform(-amp, amp)))
        t += rng.uniform(1.6, 2.6)
    sc.P(pid, *keys)

def idle_team(sc, form, t0, t1, amp=0.5, seed=0):
    for pid, (x, y) in form.items():
        jitter(sc, pid, x, y, t0, t1, amp, seed)


def A(st, t0, t1, fi=0.35, fo=0.35):
    return fade(st, dict(t0=t0, t1=t1), fi, fo) if t0 <= st <= t1 else 0.0


@functools.lru_cache(maxsize=64)
def photo(name, w, h, pid=None, col=HOME_COL, initials=''):
    """Photo from img/<name>.jpg if there is one (cropped to w x h, face-biased), else cartoon/initials card. Returns RGBA with round corners."""
    im = None
    try:
        im = Image.open(PHOTOS + name + '.jpg'); im.load(); im = im.convert('RGB')
    except Exception:
        im = None
    if im is not None:
        sw, sh = im.size
        tr = w / h
        if sw / sh > tr:
            cw = int(sh * tr); x0 = (sw - cw) // 2
            im = im.crop((x0, 0, x0 + cw, sh))
        else:
            ch = int(sw / tr); y0 = int((sh - ch) * 0.15)
            im = im.crop((0, y0, sw, y0 + ch))
        im = im.resize((w, h), Image.LANCZOS)
        # slight broadcast grade + bottom gradient
        im = Image.blend(im, ImageOps.autocontrast(im, cutoff=1), 0.4)
        out = im.convert('RGBA')
    else:
        out = Image.new('RGBA', (w, h), col + (255,))
        d = ImageDraw.Draw(out)
        for i in range(h):
            k = i / h
            d.line([(0, i), (w, i)], fill=tuple(int(c * (1 - 0.55 * k)) for c in col) + (255,))
        for i in range(-h, w, 28):
            d.line([(i, h), (i + h, 0)], fill=(255, 255, 255, 18), width=8)
        if pid:
            sp = sprite_hi(pid, 'idle', 0)
            s = h * 1.05 / sp.height
            sp = sp.resize((int(sp.width * s), int(sp.height * s)), Image.LANCZOS)
            out.alpha_composite(sp, (int(w / 2 - sp.width / 2), int(h * 0.06)))
        else:
            put_text(d, (w / 2, h * 0.45), initials, font(ANTON, h * 0.38), (255, 255, 255, 235), 'mm')
    g = Image.new('L', (1, 256))
    for i in range(256):
        g.putpixel((0, i), int(max(0, i - 150) * 2.3))
    g = g.resize((w, h))
    dark = Image.new('RGBA', (w, h), (6, 8, 14, 255)); dark.putalpha(g)
    out.alpha_composite(dark)
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=22, fill=255)
    out.putalpha(Image.composite(out.getchannel('A'), m, m))
    return out


def paste(img, im, x, y, a=1.0):
    if a <= 0:
        return
    if a < 1:
        im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
    img.alpha_composite(im, (int(x), int(y)))


def panel(w, h, a, col=DARK, outline=None, r=22):
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=col + (int(232 * a),), outline=(outline + (int(220 * a),)) if outline else None, width=4)
    return lay, d


def pill(d, x, y, text, bg, a, size=34, fg=WHITE):
    f = font(ANTON, size)
    w = f.getlength(say(text)) + 34
    d.rounded_rectangle([x, y, x + w, y + size * 1.45], radius=int(size * 0.7), fill=bg + (int(240 * a),))
    put_text(d, (x + w / 2, y + size * 0.74), text, f, fg + (int(255 * a),), 'mm')
    return w


def rescol(r):
    return {'W': (30, 170, 80), 'D': (120, 125, 140), 'L': (200, 30, 30)}[r[0]]


def stadium_bg(sc, t0=-1, t1=60, spin=1):
    sc.show_players = False
    sc.labels = 'none'
    sc.scorebug = False
    sc.ball.append(dict(k='pass', t0=-1, t1=0, a=(52.5, 34), b=(52.5, 34), peak=0))
    sc.cam = [(t0, 52.5, 34, 110, 62, 42, -30 * spin), (t1, 52.5, 34, 96, 52, 42, 30 * spin)]
