"""Voice, crowd, music, kicks and swishes for the example.

    python mix.py out.wav [0-7.4 13.7-17.5]        all of it, or only these pieces of film time (a real clip in front has times below 0: -2.7-7.4)

Needs voice.wav (see voice.py) and a folder snd/ with crowd, music, kick, roar and whoosh as .mp3; run it in their folder. The sound files are not in the repo.
For YouTube, bring the result to -14 LUFS: ffmpeg -i out.wav -af loudnorm=I=-14:TP=-1.2 final.wav
"""
import sys, json, os, re, subprocess, numpy as np, wave
SR = 48000
PRE = 0.0
if os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clip.mp4')): from opening import PRE, RUN, HOLD, TURN, MOVE, CLIP          # a real clip runs first
def load(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, '<f4').copy()
TOT = 49.8 + PRE; N = int(TOT * SR)
def bed(a, g):
    a = a / (np.sqrt((a ** 2).mean()) + 1e-9); f = SR
    if len(a) < N + f:      # loop with a soft join
        h = a[:-f].copy(); h[:f] = a[:f] * np.linspace(0, 1, f) + a[-f:] * np.linspace(1, 0, f); a = np.tile(h, N // len(h) + 2)
    return a[:N] * 10 ** (g / 20)
v = np.concatenate([np.zeros(int(PRE * SR), 'f4'), load('voice.wav')]); v = np.pad(v, (0, max(0, N - len(v))))[:N]; v *= 10 ** (-17 / 20) / np.sqrt((v[np.abs(v) > .01] ** 2).mean())
crowd = bed(load('snd/crowd.mp3'), -33); music = bed(load('snd/music.mp3'), -36)
t = np.arange(N) / SR - PRE
lift = np.interp(t, [0, 10.9, 11.2, 15.3, 15.7, 21.0, 21.3, 22.6, 23, 34.0, 35.4, 36.2, 37.9, 38.6, 39.8, 42.8, 49], [1, 1, 2, 2, 1, 1, 2, 2, 1.1, 1.3, 2.2, 2.6, 3.4, 2.6, .55, .7, 1])          # after the goal the home stand falls silent
music *= np.interp(t, [0, .4, 35.2, 35.5, 38.3, 39.0, 48.4, 49.6], [0, 1, 1, .1, .1, 1, 1, 0])
out = v + crowd * lift + music
def fx(n, at, g):
    a = load(f'snd/{n}.mp3'); a = a / np.abs(a).max() * 10 ** (g / 20); i = int((at + PRE) * SR)
    if i < 0: a = a[-i:]; i = 0
    out[i:i + len(a)] += a[:N - i]
if PRE: crowd_up = np.interp(t, [-PRE, -PRE + RUN * .5, -PRE + RUN, -.3, 0], [.5, 1.5, 2.2, .8, 0]); out += crowd * crowd_up; fx('kick', -PRE + CLIP['kick'], -7); fx('whoosh', -PRE + RUN + HOLD - .02, -11); fx('whoosh', -.30, -11); fx('whoosh', 1.50, -17)
else: fx('whoosh', .56, -13); fx('whoosh', 1.50, -17); fx('kick', .20, -13)
for a in (2.95, 7.42, 8.17, 9.15, 15.42, 17.95, 19.25, 22.78, 27.8, 32.62, 38.3, 39.36, 41.62, 42.68, 46.62): fx('whoosh', a - .18, -22)
for a in (20.84, 27.40): fx('kick', a, -20)          # a cross lands
fx('kick', 23.35, -13); fx('kick', 34.60, -9)          # Roberto's pass, Alba's pass
fx('kick', 36.23, -4); fx('roar', 37.30, -8)
k = np.interp(np.abs(out), [0, .5, 1, 4], [1, 1, .72, .24]); out *= k      # soft ceiling
pcs = [tuple(float(x) + PRE for x in re.fullmatch(r'(-?[\d.]+)-([\d.]+)', p).groups()) for p in sys.argv[2:]] or [(0, TOT - .1)]
res = []
for a, b in pcs:
    q = out[int(round(a * SR)):int(round(b * SR))].copy(); f = SR // 100; q[:f] *= np.linspace(0, 1, f); q[-f:] *= np.linspace(1, 0, f); res.append(q)
o = np.concatenate(res); o = o / max(1, np.abs(o).max() / .95)
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((o * 32767).astype('<i2').tobytes()); w.close()
