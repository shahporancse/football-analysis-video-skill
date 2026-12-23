"""Voice, effects, crowd and music for one video. Missing effect files are skipped with a warning; missing voices stay silent."""
import os, subprocess
import numpy as np
from config import AUDIO, VERT
from engine import FPS

SR = 48000


def db(x):
    return 10 ** (x / 20)


def rms(clip):
    return np.sqrt((clip ** 2).mean()) + 1e-9


def load(name, missing):
    path = os.path.join(AUDIO, name + '.mp3')
    if not os.path.exists(path):
        missing.append(name)
        return None
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def build(parts, out):
    starts, t = [], 0.0
    for p in parts:
        starts.append(t)
        t += p.frames / FPS
    total = t
    N = int(total * SR) + SR
    voice = np.zeros((N, 2), np.float32)
    fx = np.zeros((N, 2), np.float32)

    def put(buf, clip, at, gain):
        if clip is None:
            return
        i = int(at * SR)
        if i < 0:
            clip = clip[-i:]; i = 0
        j = min(N, i + len(clip))
        if j > i:
            buf[i:j] += clip[:j - i] * gain

    missing = []
    names = {'whoosh'} | {n for p in parts for _, n, _ in p.sfx} | ({'roar', 'whistle'} if VERT else set())
    sfx = {n: load(n, missing) for n in sorted(names)}
    spans = []
    for k, p in enumerate(parts):
        s0 = starts[k] + p.va
        v = load(p.name, missing)
        if v is not None and len(v) and rms(v) > 1e-5:   # turning up an empty recording would only make noise
            v *= db(-16 if VERT else -17) / rms(v)
            stop = int((p.length - p.va - sum(g for _, g in p.gaps)) * SR)   # a hook may stop in the middle of the recording
            if len(v) > stop:
                v = v[:stop]
                v[-SR // 20:] *= np.linspace(1, 0, SR // 20, dtype=np.float32)[:, None]
            pos = shift = 0.0
            for cut, gap in sorted(p.gaps) + [(len(v) / SR, 0)]:
                put(voice, v[int(pos * SR):int(cut * SR)], s0 + pos + shift, 1.0)
                spans.append((s0 + pos + shift, s0 + cut + shift))
                pos = cut; shift += gap
        if k > 0:
            put(fx, sfx['whoosh'], starts[k] - (0.15 if VERT else 0.25), db(-10 if VERT else -12))
        for st, name, g in p.sfx:
            put(fx, sfx[name], s0 + st, db(g - (5 if VERT else 6)))
        if p.kind == 'hook':
            put(fx, sfx['roar'], starts[k], db(-12)); put(fx, sfx['whistle'], starts[k] + 0.2, db(-8))
        if p.kind == 'outro':
            put(fx, sfx['whistle'], starts[k] + 0.1, db(-6))

    def bed(name, fade_s, level):
        out_ = np.zeros((N, 2), np.float32)
        clip = load(name, missing)
        if clip is None or len(clip) < SR // 2:
            return out_
        clip *= db(-16) / rms(clip) * db(level)
        xf = min(int(fade_s * SR), len(clip) // 3)
        ramp = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
        clip[:xf] *= ramp; clip[-xf:] *= ramp[::-1]
        pos = 0
        while pos < N:
            j = min(N, pos + len(clip))
            out_[pos:j] += clip[:j - pos]
            pos += len(clip) - xf
        return out_

    crowd = bed('crowd', 1, -13 if VERT else -14)
    music = bed('music', 2, -15 if VERT else -17)
    # duck the beds under the voice, smoothed over 0.4 s
    env = np.zeros(N, np.float32)
    for a, b in spans:
        env[int(a * SR):int(b * SR)] = 1
    n = int(0.4 * SR / 100)
    env = np.repeat(np.clip(np.convolve(env[::100], np.ones(n) / n, mode='same'), 0, 1), 100)[:N]
    env = np.pad(env, (0, N - len(env))).astype(np.float32)[:, None]
    mix = voice + fx + crowd * (1 - 0.45 * env) + music * (1 - (0.4 if VERT else 0.35) * env)
    fi, fo, end = int((0.3 if VERT else 1.0) * SR), int((1.5 if VERT else 2.5) * SR), int(total * SR)
    mix = mix[:end]
    mix[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
    mix[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    peak = np.abs(mix).max()
    if peak > 0.97:
        mix *= 0.97 / peak
    if missing:
        print('WARNING, no audio file for:', ', '.join(missing))
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', out],
                   input=mix.astype(np.float32).tobytes(), check=True)
    return bool(peak > 0)
