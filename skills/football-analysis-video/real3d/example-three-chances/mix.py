"""The sound of the example: voice, crowd, music, kick and swishes. finish.py calls it: python mix.py out.wav 0-2.95 19.25-22.75 ... (film time)"""
import sys, json, subprocess, numpy as np, wave
SR = 48000
def load(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, '<f4').copy()
TOT = 49.8; N = int(TOT * SR)
def bed(a, g):
    a = a / (np.sqrt((a ** 2).mean()) + 1e-9); f = SR
    if len(a) < N + f:      # loop with a soft join
        h = a[:-f].copy(); h[:f] = a[:f] * np.linspace(0, 1, f) + a[-f:] * np.linspace(1, 0, f); a = np.tile(h, N // len(h) + 2)
    return a[:N] * 10 ** (g / 20)
v = load('voice.wav'); v = np.pad(v, (0, max(0, N - len(v))))[:N]; v *= 10 ** (-17 / 20) / np.sqrt((v[np.abs(v) > .01] ** 2).mean())
crowd = bed(load('snd/crowd.mp3'), -33); music = bed(load('snd/music.mp3'), -36)
t = np.arange(N) / SR
lift = np.interp(t, [0, 10.9, 11.2, 15.3, 15.7, 21.0, 21.3, 22.6, 23, 34.0, 35.4, 36.2, 37.9, 42.8, 49], [1, 1, 2, 2, 1, 1, 2, 2, 1.1, 1.3, 2.2, 2.6, 3.4, 1.6, 1])
music *= np.interp(t, [0, .4, 35.2, 35.5, 38.3, 39.0, 48.4, 49.6], [0, 1, 1, .1, .1, 1, 1, 0])
out = v + crowd * lift + music
def fx(n, at, g):
    a = load(f'snd/{n}.mp3'); a = a / np.abs(a).max() * 10 ** (g / 20); i = int(at * SR)
    if i < 0: a = a[-i:]; i = 0
    out[i:i + len(a)] += a[:N - i]
fx('whoosh', .60, -13); fx('whoosh', 1.45, -17); fx('kick', .34, -12)
for a in (2.95, 7.42, 14.05, 15.45, 19.25, 22.8, 27.8, 32.6): fx('whoosh', a - .18, -21)
fx('kick', 36.25, -4); fx('roar', 37.45, -9)
k = np.interp(np.abs(out), [0, .5, 1, 4], [1, 1, .72, .24]); out *= k      # soft ceiling
pcs = [tuple(float(x) for x in p.split('-')) for p in sys.argv[2:]] or [(0, 49.7)]
res = []
for a, b in pcs:
    q = out[int(round(a * SR)):int(round(b * SR))].copy(); f = SR // 100; q[:f] *= np.linspace(0, 1, f); q[-f:] *= np.linspace(1, 0, f); res.append(q)
o = np.concatenate(res); o = o / max(1, np.abs(o).max() / .95)
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((o * 32767).astype('<i2').tobytes()); w.close()
