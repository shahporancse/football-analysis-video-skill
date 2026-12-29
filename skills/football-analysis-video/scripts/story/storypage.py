"""The storyboard as a web page: every shot with pictures, voice line, sound, camera, movement, captions and timing, and a character sheet.

`fav.py page --match <folder>` writes out/page/ (index.html, img/, sound.mp3): the page to approve before a voice is paid for or a video is rendered.
Everything is read from the scenes themselves, so the page and the finished video can't disagree. match.json can add:
  "board":  {"goal1": [["Seventeen minutes", "The keeper goes long over the press"], ["Palestra runs", "..."]]}   where a shot starts (words from the voice) and what it shows
  "plan":   {"goal1": {"why": "...", "mood": "how the music should feel"}}
  "board_note": "what is new since the last version"        "guesses": ["what no source tells us"]
Sections without "board" are cut at the ends of sentences into shots of 4 to 9 seconds.
"""
import html, json, math, os, re, subprocess
import highlights

E = html.escape
SIZE = {'long': (960, 540), 'short': (450, 800), 'feed': (480, 600), 'square': (560, 560)}
SOUND = {'kick': 'ball kick', 'whistle': 'referee whistle', 'roar': 'crowd roar', 'whoosh': 'whoosh', 'crowd': 'crowd', 'music': 'music'}


def clock(t):
    return f'{int(t // 60)}:{t % 60:04.1f}'


def title(s):
    import package
    return package.proper(s)


# ------------------------------------------------------------------ where one shot ends and the next begins
def sentences(words):
    """Start time and text of each sentence; long ones are split at commas."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        n = cur[-1]['end'] - cur[0]['start']
        if w['text'].endswith(('.', '!', '?', '।', '…')) or w['text'].endswith((',', ';', ':')) and n > 4.5:
            out.append(cur); cur = []
    return out + ([cur] if cur else [])


def automatic(words, start, end):
    """Shots of 4 to 9 seconds that begin where something new is said."""
    cuts = [start]
    for s in sentences(words)[1:]:
        t = s[0]['start'] - 0.12
        if t - cuts[-1] >= 4 and (end - t >= 2.5) and (s[-1]['end'] - cuts[-1] > 7.5 or t - cuts[-1] >= 5.5):
            cuts.append(t)
    return [(t, None) for t in cuts]


def split(name, words, start, end, board):
    import unicodedata
    given = board.get(name)
    if not given:
        return automatic(words, start, end)
    norm = lambda s: ''.join(c for c in s.lower() if unicodedata.category(c)[0] in 'LMN')
    said, out, i = [norm(w['text']) for w in words], [], 0
    for phrase, shows in given:
        want = [norm(w) for w in phrase.split()]
        hit = next((k for k in range(i, len(said) - len(want) + 1) if said[k:k + len(want)] == want), None)
        if hit is None:
            print(f'note: "board" of {name}: the voice does not say "{phrase}" here, so that shot is left out')
            continue
        out.append((start if not out else words[hit]['start'] - 0.12, shows)); i = hit + 1
    return out or automatic(words, start, end)


# ------------------------------------------------------------------ reading a scene
COLOURS = {'red': (255, 60, 60), 'yellow': (255, 214, 0), 'green': (60, 240, 120), 'blue': (0, 200, 255), 'white': (255, 255, 255), 'orange': (255, 150, 40)}


def colour(c):
    return min(COLOURS, key=lambda k: math.dist(COLOURS[k], c[:3]))


def who(p):
    from engine import PLAYERS
    return title(PLAYERS[p][2]) if isinstance(p, str) else None


def spot(sc, p, t):
    """A player's name, the player standing there, the goal, or open grass."""
    if isinstance(p, str):
        return who(p)
    near = min(sc.tracks, key=lambda q: math.dist(sc.ppos(q, t), p[:2]), default=None)
    if near and math.dist(sc.ppos(near, t), p[:2]) < 2:
        return who(near)
    if (p[0] >= 103.5 or p[0] <= 1.5) and 29 < p[1] < 39:
        return 'the goal'
    return 'open space'


def camera(sc, a, b):
    """How wide, how high, and what moves, from the camera itself."""
    if not sc.show_players:
        return 'The stadium turns slowly behind the card.'
    v = next((v for v in sc.eyes if v['t0'] < b - 0.1 and v['t1'] > a + 0.1), None)
    if v:
        what = 'the ball' if v['look'] == 'ball' else who(v['look']) if isinstance(v['look'], str) else 'the open space'
        return f"Through the eyes of {who(v['p'])}, {v['h']:.0f} m above the grass, looking at {what}. A cut in and a cut out, with half a step forward."
    from engine import W
    def look(t):
        c = sc.camera(t)
        d = math.dist(c.pos, c.target)
        return c.target[0], 68 - c.target[1], W / c.F * d, math.degrees(math.asin(c.pos[2] / d)), c.pos[0] - c.target[0]
    p, q = look(a), look(b)
    size = lambda w: 'Close shot' if w < 27 else 'Medium shot' if w < 42 else 'Wide shot' if w < 62 else 'Very wide shot'
    high = 'from low in the stand' if p[3] < 26 else 'from the stand' if p[3] < 37 else 'from high in the stand'
    out, k = [f'{size(p[2])} {high}, {p[2]:.0f} m of pitch across.'], q[2] / p[2]
    moves = []
    if k < 0.9:
        moves.append(f'push in to {q[2]:.0f} m')
    elif k > 1.12:
        moves.append(f'pull out to {q[2]:.0f} m')
    if abs(q[0] - p[0]) > 3:
        moves.append(f'pan {"right" if q[0] > p[0] else "left"} {abs(q[0] - p[0]):.0f} m')
    if abs(q[1] - p[1]) > 5:
        moves.append('tilt down towards us' if q[1] > p[1] else 'tilt up to the far side')
    if abs(q[4] - p[4]) > 5 and len(moves) < 2:
        moves.append('swing round a little')
    out.append((' and '.join(moves)).capitalize() + f', smooth, over {b - a:.0f} s.' if moves else 'Holds still.')
    return ' '.join(out)


def moves(sc, a, b, film):
    """Ball, runs, poses and marks between two scene times. `film` turns scene time into the clock of the video."""
    notes, inside = [], lambda t: a <= t < b
    if not sc.show_players:
        return []
    ta, tb = sc.play_t(a + 0.05), sc.play_t(b - 0.05)
    at = lambda t: film(scene_time(sc, t))
    for f in [o for o in sc.hud if o['type'] == 'freeze' and o['t1'] > a and o['t0'] < b]:
        notes.append(f'The match freezes from {film(max(a, f["t0"]))} to {film(min(b, f["t1"]))}; marks and words keep moving.')
    passes = []
    for s in sorted(sc.ball, key=lambda s: s['t0']):
        if s['k'] == 'pass' and ta <= s['t0'] < tb and s['a'] != s['b']:
            x, y = spot(sc, s['a'], s['t0']), spot(sc, s['b'], s['t1'])
            if x == y or x == 'open space' and y == 'open space':
                continue
            air = f', up to {s["peak"]:.0f} m high' if s['peak'] > 0.8 else ', along the grass'
            passes.append(f'{at(s["t0"])} {x} to {y}{air}')
    if passes:
        notes.append('Ball: ' + '; '.join(passes) + '.')
    else:
        held = next((s for s in reversed(sorted(sc.ball, key=lambda s: s['t0'])) if s['t0'] <= ta), None)
        if held and held['k'] == 'hold':
            notes.append(f'Ball: at {who(held["pid"])}\'s feet.')
    runs = []
    for pid, tr in sc.tracks.items():
        pts = [tr.pos(ta + (tb - ta) * i / 24) for i in range(25)]
        steps = [math.dist(p, q) for p, q in zip(pts, pts[1:])]
        if tb - ta < 0.3 or max(steps) / ((tb - ta) / 24) > 11:   # a cut, not a run
            continue
        far, side = math.dist(pts[0], pts[-1]), pts[-1][0] - pts[0][0]
        if far > 3:
            way = ('to the right' if side > 0 else 'to the left') if abs(side) > 0.6 * far else ('towards us' if pts[-1][1] > pts[0][1] else 'away from us')
            runs.append((far, f'{who(pid)} {far:.0f} m {way}'))
    runs.sort(reverse=True)
    if len(runs) > 9:
        notes.append(f'Both teams move; the longest runs: {", ".join(r for _, r in runs[:4])}.')
    elif runs:
        notes.append('Runs: ' + ', '.join(r for _, r in runs[:5]) + '. The others shift a step at a time.')
    elif sc.tracks:
        notes.append('Players hold their places and shift on their feet; nobody stands frozen.')
    did = {}
    for t0, t1, pid, pose, rot, _ in sc.poses:
        if ta <= t0 < tb or t0 < ta < t1 - 0.3 and pose == 'celebrate':
            word = 'goes down' if abs(rot) >= 60 else {'jump': 'jumps', 'celebrate': 'celebrates', 'kick': None}.get(pose, pose)
            if word and pid in sc.tracks:
                did.setdefault(word, []).append(who(pid))
    notes += [f'{", ".join(dict.fromkeys(ps))} {w if len(set(ps)) == 1 else {"jumps": "jump", "celebrates": "celebrate", "goes down": "go down"}.get(w, w)}.' for w, ps in did.items()]
    marks = []
    for o in sorted(sc.ov, key=lambda o: o['t0']):
        if not (inside(o['t0']) or o['t0'] < 0 and a <= 0):
            continue
        c, t = colour(o.get('col', (255, 214, 0))), o['type']
        p = who(o['p']) if isinstance(o.get('p'), str) else 'the space'
        if t in ('ring', 'circle'):
            marks.append(f'{c} {t} on {p}')
        elif t == 'arrow':
            now = sc.play_t(o['t0'])
            x, y = spot(sc, o['a'] if 'a' in o else o['pts'][0], now), spot(sc, o['b'] if 'b' in o else o['pts'][-1], now)
            marks.append(f'{"dashed " if o.get("dashed") else ""}{c} arrow, {x} to {y}' if x != y else f'{"dashed " if o.get("dashed") else ""}{c} arrow')
        elif t == 'line':
            marks.append(f'{c} line joining {" and ".join(x for x in map(who, o["pts"]) if x) or "the line"}')
        elif t in ('zone', 'band'):
            marks.append(f'{c} area on the grass')
        elif t == 'measure':
            x, y = (who(o[k]) or 'the space' for k in ('a', 'b'))
            marks.append(f'{c} line with the distance between {x} and {y}, in whole metres')
        elif t == 'eye':
            marks.append(f'dotted eye line from {p} to the ball')
        elif t == 'xmark':
            marks.append(f'red cross at {p}')
        elif t == 'ghost':
            marks.append(f'faded copy of {p} where he stood before')
    for f in getattr(sc, 'fixes', []):
        if inside(f['t0']):
            marks.append(f"two boards from above next to each other: what happened, then the better picture with {' and '.join(who(p) for p in f['fix'])} in the right place")
    lit = [who(p) for t0, t1, p in sc.highlights if inside(t0) or t0 < 0 and a <= 0]
    if lit:
        marks.append('small yellow arrow over ' + ', '.join(dict.fromkeys(lit)))
    if marks:
        s = '; '.join(dict.fromkeys(marks))
        notes.append('Marks: ' + s + '.')
    return notes


def scene_time(sc, t):
    """The first scene time at which the match clock shows t."""
    w = sc.warp
    for (x0, y0), (x1, y1) in zip(w, w[1:]):
        if y0 <= t <= y1 and y1 > y0:
            return x0 + (t - y0) * (x1 - x0) / (y1 - y0)
    return t


def screen_text(sc, a, b):
    """Words that appear on the picture, besides the captions."""
    from config import AWAY, CFG, HOME
    from engine import PLAYERS
    out = []
    for o in sorted(sc.hud + [o for o in sc.ov if 'text' in o], key=lambda o: o['t0']):
        t, new = o['type'], a <= o['t0'] < b or o['t0'] < 0 and a <= 0
        if t == 'kinetic':
            out += [x for t0, x, _ in o['lines'] if a <= t0 < b]
        elif t == 'stats':
            out += [f'{r[0]}  {r[1]} : {r[2]}' for r in o['rows'] if a <= r[5] < b]
        elif not new:
            continue
        elif t in ('tag', 'pulse_tag', 'callout', 'goal'):
            out.append(o['text'] + (f' (above {who(o["p"])})' if isinstance(o.get('p'), str) else ''))
        elif t == 'chip':
            out.append(o['title'] + (f' / {o["sub"]}' if o['sub'] else ''))
        elif t == 'formation':
            out.append(f'{o["name"]}  {o["text"]}')
        elif t == 'title':
            out.append(f'{HOME["name"]} {CFG["score"][0]} - {CFG["score"][1]} {AWAY["name"]}' if 'score' in CFG else str(CFG.get('title', '')))
        elif t == 'table':
            out.append(o['title'])
        elif t == 'sub':
            out.append('SUBSTITUTION  on: ' + ', '.join(PLAYERS[p][2] for p in o['on']) + '  off: ' + ', '.join(PLAYERS[p][2] for p in o['off']))
        elif t == 'custom' and o.get('stats'):
            out.append(f'{PLAYERS[o["pid"]][2]}, {o["tag"]}: ' + ', '.join(f'{v} {n}' for v, n in o['stats']))
        elif t == 'custom' and o.get('text'):
            out.append(o['text'])
        elif t == 'endcard':
            out.append('LIKE AND SUBSCRIBE CARD')
    return [re.sub(r'\s+', ' ', x) for x in dict.fromkeys(out)]


# ------------------------------------------------------------------ collecting
def sheet(folder, name, pics):
    """Many pictures under each other in one file: a page of 250 files is slow to publish and to load. Returns {picture: (file, how far down in per cent)}."""
    from PIL import Image
    ims = [Image.open(os.path.join(folder, p)) for p in pics]
    w, h = ims[0].size
    out = Image.new('RGBA' if name.endswith('.webp') else 'RGB', (w, h * len(ims)))
    for i, im in enumerate(ims):
        out.paste(im, (0, i * h)); im.close()
    out.save(os.path.join(folder, name), quality=84)
    for p in pics:
        os.remove(os.path.join(folder, p))
    return {p: (name, round(100 * i / max(1, len(pics) - 1), 3)) for i, p in enumerate(pics)}


def picture(at, shape, alt, across=1):
    """One picture out of a sheet; `across` shows only the first part of its width."""
    return f'<div role=img aria-label="{E(alt)}" style="background:url({at[0]}) 0 {at[1]}%/{across}00% auto no-repeat;aspect-ratio:{shape}"></div>'


def recorded(name):
    """How the voice of a section stands: recorded, a free draft, or not there yet."""
    from config import AUDIO
    import voice
    if not os.path.isfile(os.path.join(AUDIO, name + '.mp3')):
        return 'none'
    try:
        with open(os.path.join(AUDIO, voice.MARK), encoding='utf-8') as fh:
            draft = json.load(fh)
    except FileNotFoundError:
        draft = {}
    return 'draft' if name in draft else 'final'


def pack(scenes, folder, kind):
    for i, s in enumerate(scenes, 1):
        pics = [p for q in s['shots'] for p in q['pics']]
        where = sheet(folder, f'img/{kind}_scene{i:02d}.jpg', [p['src'] for p in pics])
        for p in pics:
            p['at_sheet'] = where[p['src']]


def stadium(kind, folder, draw):
    """The whole video as scenes and shots. `draw` takes [(part, seconds, path, size)] and makes the pictures."""
    import vertical
    from config import CFG, VERT
    from film import parts
    ps, scenes, jobs, t, n = parts(), [], [], 0.0, 0
    for i, p in enumerate(ps):
        start, end = -p.va, p.length - p.va
        cuts = split(p.name, p.words, start, end, CFG.get('board', {}))
        L = (lambda s, p=p: vertical.mapL(p.seg, s)) if VERT else (lambda s: s)
        film = lambda s, t=t, p=p: clock(max(0, t + p.va + ((vertical.inv(p.seg, s) or 0) if VERT else s)))
        plan = CFG.get('plan', {}).get(p.name, {})
        goal = any(x == 'roar' for _, x, _ in p.sfx)
        scene = dict(name=p.name, title=title(p.chip[1] if VERT and p.chip else p.chip[0]) if p.chip else 'Opening', start=t, end=t + p.length, why=plan.get('why', ''),
                     mood=plan.get('mood') or ('Tension, then a lift with the crowd' if goal else 'Calm and steady, under the voice'), voice=recorded(p.name), shots=[])
        for k, (a, shows) in enumerate(cuts):
            b = cuts[k + 1][0] if k + 1 < len(cuts) else end
            n += 1
            first = a + min(0.8 if not k else 0.45, (b - a) / 2)
            when = [a + 0.62 * (b - a)] if b - a < 3.4 or VERT else [first, b - 0.4]
            pics = []
            for j, s in enumerate(when):
                name = f'{kind}_{n:02d}{"ab"[j] if len(when) > 1 else ""}.jpg'
                jobs.append((i, s, os.path.join(folder, 'img', name), SIZE[kind])); pics.append(dict(src='img/' + name, at=clock(t + p.va + s)))
            sounds = [(s, SOUND.get(x, x)) for s, x, _ in p.sfx if a <= s < b] + ([(start, 'whoosh into the scene')] if not k and i else [])
            text = screen_text(p.sc, L(a), L(b))
            if VERT:       # what the Short's own drawing functions write
                text += [x for at, x in p.seg.get('texts', []) if a <= at < b]
            if VERT and p.chip and not k:
                text.insert(0, f'{p.chip[0]} / {p.chip[1]}')
            scene['shots'].append(dict(n=n, a=t + p.va + a, b=t + p.va + b, shows=shows or '', line=' '.join(w['text'] for w in p.words if a <= w['start'] < b), pics=pics,
                                       camera=camera(p.sc, L(a) + 0.08, L(b) - 0.08), moves=moves(p.sc, L(a), L(b), film), text=text,
                                       sounds=[f'{clock(max(0, t + p.va + s))} {x}' for s, x in sorted(sounds)],
                                       captions=[(clock(t + p.va + c0), ' '.join(w for w, _ in ws)) for c0, _, ws in p.captions if a <= c0 < b]))
        scenes.append(scene)
        t += p.frames / 30
    draw(jobs)
    pack(scenes, folder, kind)
    return dict(kind=kind, total=t, scenes=scenes, people=people(ps, folder) if kind == 'long' or not os.path.exists(os.path.join(folder, 'img', 'players.webp')) else [], marks=used(ps))


def people(ps, folder):
    """The character sheet: everybody on the pitch in four poses, the most important first."""
    from PIL import Image
    from engine import HAIRS, PLAYERS, SKINS, TEAM, sprite_hi
    hexa = lambda c: '#%02x%02x%02x' % tuple(c[:3])
    seen, weight = {}, {}
    for p in ps:
        for pid in p.sc.tracks:
            seen.setdefault(pid, []).append(p.name)
        for _, _, pid in p.sc.highlights:
            weight[pid] = weight.get(pid, 0) + 1
        for o in p.sc.ov:
            if isinstance(o.get('p'), str):
                weight[o['p']] = weight.get(o['p'], 0) + 1
    out = []
    for pid in sorted(seen, key=lambda q: -weight.get(q, 0)):
        team, num, name, sk, hr, style = PLAYERS[pid]
        row = Image.new('RGBA', (4 * 150, 250), (0, 0, 0, 0))
        for i, (pose, frame) in enumerate((('idle', 0), ('run', 0), ('run', 6), ('kick', 0))):
            im = sprite_hi(pid, pose, frame).resize((150, 240), Image.LANCZOS)
            row.alpha_composite(im, (i * 150, 5))
        path = f'img/player_{pid}.webp'
        row.save(os.path.join(folder, path), quality=86)
        k = TEAM[team]
        out.append(dict(id=pid, name=title(name), number=num, team=team, skin=hexa(SKINS[sk]), hair=hexa(HAIRS[hr]), style=('short', 'cropped close', 'long, to the neck')[style], src=path,
                        kit={q: hexa(k[q]) for q in ('shirt', 'shorts', 'socks', 'num')}, scenes=len(set(seen[pid])), weight=weight.get(pid, 0)))
    where = sheet(folder, 'img/players.webp', [p['src'] for p in out])
    for p in out:
        p['src'] = where[p['src']]
    return out


def used(ps):
    return sorted({(o['type'], colour(o.get('col', (255, 214, 0))), bool(o.get('dashed'))) for p in ps for o in p.sc.ov if o['type'] in MEANING})


MEANING = {'circle': 'space round a free player', 'ring': 'the player to look at', 'arrow': 'a pass, a run or who marks whom', 'line': 'players who work together', 'zone': 'open space', 'band': 'the gap between two lines',
           'eye': 'what the player sees', 'xmark': 'the mistake', 'ghost': 'where he was before', 'measure': 'about how far apart two players are', 'tag': 'one to four words above a player', 'pulse_tag': 'the same, beating slowly: the most important word'}


def flat(film, cfg, kind, folder, draw):
    """The same page for the flat look: shots from the spoken words, notes from the beats of the match file."""
    scenes, jobs, n = [], [], 0
    beats = {s.get('id') or str(i): s.get('beats', []) for i, s in enumerate(cfg.get('scenes', []))}
    lists = list(beats.values())
    for i, s in enumerate(film['sections']):
        words = [dict(text=w['text'], start=w['t'], end=w['t'] + 0.3) for w in film['words'] if s['start'] <= w['t'] < s['end']]
        cuts, shots = split(s['name'], words, s['start'], s['end'], cfg.get('board', {})), []
        do = [' '.join(str(v) for v in b.values() if isinstance(v, str)) for b in (lists[i] if i < len(lists) else [])]
        for k, (a, shows) in enumerate(cuts):
            b = cuts[k + 1][0] if k + 1 < len(cuts) else s['end']
            n += 1
            name = f'img/{kind}_{n:02d}.jpg'
            jobs.append((round(a + 0.62 * (b - a), 2), os.path.join(folder, name)))
            shots.append(dict(n=n, a=a, b=b, shows=shows or '', line=' '.join(w['text'] for w in words if a <= w['start'] < b), pics=[dict(src=name, at=clock(a + 0.62 * (b - a)))], camera='',
                              moves=['Beats of this scene, in order: ' + '; '.join(do) + '.'] if do and not k else [], text=[], sounds=[], captions=[]))
        plan = cfg.get('plan', {}).get(s['name'], {})
        scenes.append(dict(name=s['name'], title=s['title'], start=s['start'], end=s['end'], why=plan.get('why', ''), mood=plan.get('mood', 'Calm and steady, under the voice'), voice='', shots=shots))
    draw(jobs)
    pack(scenes, folder, kind)
    return dict(kind=kind, total=film['total'], scenes=scenes, people=[], marks=[])


def sound(parts, folder, name):
    """What the page plays: the real mix, with whatever voice there is today."""
    import mix
    wav = os.path.join(folder, name + '.wav')
    if not mix.build(parts, wav):
        os.remove(wav)
        return None
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', wav, '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', '44100', '-b:a', '112k', os.path.join(folder, name + '.mp3')], check=True)
    os.remove(wav)
    return name + '.mp3'


# ------------------------------------------------------------------ the page
CSS = """
:root{color-scheme:dark;--a:#14472f;--b:#103c27;--deep:#0a2417;--ink:#f3f6ee;--soft:#c3d3c4;--line:#ffffff30;--mark:#ffd600}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:64px;scroll-behavior:smooth}
body{margin:0;background:var(--deep);color:var(--ink);font:16px/1.55 Barlow,"Hind Siliguri",system-ui,sans-serif;overflow-x:clip}
h1,h2,h3{font-family:Anton,"Hind Siliguri",Impact,sans-serif;font-weight:400;line-height:1.1;margin:0;text-wrap:balance}
h1{font-size:clamp(34px,6vw,60px)}h2{font-size:clamp(28px,4vw,42px)}h3{font:600 20px/1.3 Barlow,"Hind Siliguri",sans-serif}
p{margin:8px 0;max-width:68ch}[role=img]{border-radius:6px}a{color:var(--mark)}
.band{padding:clamp(28px,4vw,56px) max(4vw,16px)}.in{max-width:1240px;margin:auto}
.top{background:var(--deep)}.stars{display:grid;grid-template-columns:repeat(auto-fill,minmax(136px,1fr));gap:20px 14px;margin-top:28px}.stars [role=img]{width:96px}.stars b{display:block}.stars span{color:var(--soft);font-size:15px;line-height:1.35;display:block}
.js .part:not(.open){display:none}.next{padding:28px max(4vw,16px);background:var(--deep)}.next a{display:inline-flex;align-items:center;min-height:44px;padding:8px 18px;border-radius:6px;background:var(--mark);color:#141414;font-weight:600;text-decoration:none}
.scroll{overflow-x:auto;display:flex;gap:4px;position:sticky;top:0;z-index:5;background:var(--deep);padding:8px max(4vw,16px);border-bottom:1px solid var(--line)}
.scroll a{flex:none;color:var(--ink);text-decoration:none;padding:9px 12px;border-radius:6px;font-weight:500}.scroll a:hover,.scroll a:focus-visible,.scroll a.on{background:var(--a)}
.scene:nth-of-type(odd){background:var(--a)}.scene:nth-of-type(even){background:var(--b)}
.head{display:grid;gap:4px 32px;margin-bottom:20px}.head .t{color:var(--mark);font-weight:600;font-variant-numeric:tabular-nums}
.shot{display:grid;gap:18px 32px;padding:30px 0;border-top:2px solid var(--line)}.shot h3{font-size:24px}
.pics{display:grid;gap:8px;align-content:start}.pics figure{margin:0;position:relative}.pics figcaption{position:absolute;left:8px;bottom:8px;background:#0009;padding:1px 8px;border-radius:4px;font-size:14px;font-variant-numeric:tabular-nums}
.say{display:grid;gap:16px 48px;align-items:start;align-content:start}.say dl{margin-top:0}.head{display:grid;gap:4px 32px;margin-bottom:12px}.head .t{color:var(--mark);font-weight:600;font-variant-numeric:tabular-nums}
@media(min-width:860px){.pics{grid-template-columns:repeat(2,minmax(0,1fr))}.say{grid-template-columns:minmax(0,5fr) minmax(0,7fr)}.head{grid-template-columns:auto minmax(0,1fr);align-items:end}.tall .shot{grid-template-columns:300px minmax(0,1fr)}.tall .pics,.tall .say{grid-template-columns:minmax(0,1fr)}}
.tall .pics{max-width:300px}
.no{font-weight:600;color:var(--mark);font-variant-numeric:tabular-nums}
blockquote{margin:10px 0 12px;font-size:19px;line-height:1.45;max-width:56ch}
dl{display:grid;grid-template-columns:104px minmax(0,1fr);gap:8px 14px;margin:14px 0 0}dt{color:var(--soft)}dd{margin:0}
@media(max-width:480px){dl{grid-template-columns:1fr;gap:0}dt{margin-top:9px;font-size:14px}}
.cap{display:flex;flex-wrap:wrap;gap:6px}.cap span{background:#0005;border-radius:4px;padding:2px 8px;font-size:15px}.cap i{font-style:normal;color:var(--soft);font-size:13px;margin-right:6px;font-variant-numeric:tabular-nums}
.txt span{display:inline-block;background:var(--deep);border-radius:4px;padding:2px 9px;margin:0 6px 6px 0;font-weight:600}
button{font:600 16px Barlow,"Hind Siliguri",sans-serif;min-height:44px;padding:8px 18px;border:0;border-radius:6px;background:var(--mark);color:#141414;cursor:pointer}
button.q{background:none;color:var(--ink);box-shadow:inset 0 0 0 2px var(--line)}button.on{background:#fff;color:#141414}button:focus-visible,a:focus-visible{outline:3px solid #fff;outline-offset:2px}
.tag{display:inline-block;border-radius:4px;padding:2px 10px;font-weight:600;background:var(--mark);color:#141414;margin:4px 8px 4px 0}
.cast{display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(min(100%,330px),1fr))}.cast article{background:var(--a);border-radius:10px;padding:14px 16px 16px;border-top:8px solid var(--kit)}
.cast h3 b{font:400 26px Anton,sans-serif;margin-right:10px}.sw{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:15px;margin-top:8px}.sw i{display:inline-block;width:16px;height:16px;border-radius:3px;box-shadow:0 0 0 1px #fff6;vertical-align:-3px;margin-right:6px}
.two{display:grid;gap:20px 48px}@media(min-width:860px){.two{grid-template-columns:repeat(2,minmax(0,1fr))}}.two ul,.two ol{padding-left:20px;margin:8px 0}li{margin:5px 0}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""
JS = """
{const parts=[...document.querySelectorAll('.part')],links=[...document.querySelectorAll('.scroll a')];document.documentElement.classList.add('js');
const go=move=>{const at=document.getElementById(location.hash.slice(1)),part=at?.closest('.part')||parts[0];parts.forEach(p=>p.classList.toggle('open',p===part));
links.forEach(l=>{const on=l.hash==='#'+part.id;l.classList.toggle('on',on);on?l.setAttribute('aria-current','page'):l.removeAttribute('aria-current');if(on&&move)l.parentNode.scrollLeft=l.offsetLeft-60});
if(move&&at)(at===part?document.querySelector('.scroll'):at).scrollIntoView({behavior:'instant'})};
addEventListener('hashchange',()=>go(true));go(!!location.hash);
document.addEventListener('click',e=>{const l=e.target.closest('a[href^="#"]');if(l&&l.hash===location.hash){e.preventDefault();go(true)}});
let on=null,until=0;const tracks={},say=(b,p)=>{b.classList.toggle('on',p);b.textContent=p?'Stop':b.dataset.t};
const stop=()=>{for(const k in tracks)tracks[k].pause();if(on)say(on,false);on=null};
document.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;
if(!b.dataset.src)return;if(on===b)return stop();stop();on=b;say(b,true);
const a=tracks[b.dataset.src]??=Object.assign(new Audio(b.dataset.src),{preload:'auto'});until=+b.dataset.b;
a.ontimeupdate=()=>{if(on===b&&a.currentTime>=until)stop()};a.onended=stop;
try{if(a.readyState<1)await new Promise((r,x)=>{a.onloadedmetadata=r;a.onerror=x;a.load()});a.currentTime=+b.dataset.a;await a.play()}catch{if(on===b)stop()}})}
"""


def play(src, a, b, words, quiet=True):
    return f'<button{" class=q" if quiet else ""} data-src="{src}" data-a="{a:.2f}" data-b="{b:.2f}" data-t="{E(words)}">{E(words)}</button>' if src else ''


def groups(scenes, about=125):
    """Parts of about two minutes: a long film on one endless page is not read to the end."""
    n = max(1, round((scenes[-1]['end'] - scenes[0]['start']) / about))
    share, out = scenes[-1]['end'] / n, [[]]
    for s in scenes:
        if out[-1] and len(out) < n and s['start'] >= share * len(out) - 14:
            out.append([])
        out[-1].append(s)
    return out


def shots(data, scenes, src, mark=''):
    out = []
    for s in scenes:
        i = data['scenes'].index(s) + 1
        state = {'draft': '<span class=tag>Free draft voice, not recorded yet</span>', 'none': '<span class=tag>No voice yet</span>'}.get(s['voice'], '')
        out.append(f'<section class="band scene{" tall" if data["kind"] in ("short", "feed") else ""}" id="{mark}scene{i}"><div class=in><div class=head><h2>{E(s["title"])}</h2><div class=t>{clock(s["start"])} to {clock(s["end"])}</div></div>'
                   f'<p>{E(s["why"])}</p><p><b>Music:</b> {E(s["mood"])}</p>{state}')
        for q in s['shots']:
            row = lambda k, v: f'<dt>{k}</dt><dd>{v}</dd>' if v else ''
            pics = ''.join(f'<figure>{picture(p["at_sheet"], "%d/%d" % SIZE[data["kind"]], f"Shot {mark.upper()}{q['n']} at {p['at']}")}<figcaption>{p["at"]}</figcaption></figure>' for p in q['pics'])
            out.append(f'<article class=shot id="{mark}shot{q["n"]}"><div class=pics>{pics}</div><div class=say><div><div class=no>Shot {mark.upper()}{q["n"]}, {clock(q["a"])} to {clock(q["b"])} ({q["b"] - q["a"]:.1f} s)</div>'
                       + (f'<h3>{E(q["shows"])}</h3>' if q['shows'] else '') + (f'<blockquote>“{E(q["line"])}”</blockquote>' if q['line'] else '<blockquote>No words here.</blockquote>')
                       + play(src, q['a'], q['b'], 'Play this shot') + '</div><dl>' + row('Camera', E(q['camera'])) + row('Animation', '<br>'.join(E(m) for m in q['moves']))
                       + row('On screen', '<span class=txt>' + ''.join(f'<span>{E(x)}</span>' for x in q['text']) + '</span>' if q['text'] else '')
                       + row('Sound', E(', '.join(q['sounds'])) or 'Voice, quiet crowd and music')
                       + row('Captions', '<span class=cap>' + ''.join(f'<span><i>{c}</i>{E(w)}</span>' for c, w in q['captions']) + '</span>' if q['captions'] else '') + '</dl></div></article>')
        out.append('</div></section>')
    return ''.join(out)


def cast(data, cfg):
    if not data['people']:
        return ''
    from engine import AWAY, HOME
    main = [p for p in data['people'] if p['weight'] >= 3][:8] or data['people'][:4]
    def card(p):
        k, side = p['kit'], HOME if p['team'].startswith('home') else AWAY
        role = cfg.get('roles', {}).get(p['id'], '')
        sw = ''.join(f'<span><i style="background:{c}"></i>{n} {c}</span>' for n, c in (('Shirt', k['shirt']), ('Shorts', k['shorts']), ('Socks', k['socks']), ('Number', k['num']), ('Skin', p['skin']), ('Hair', p['hair'])))
        return (f'<article style="--kit:{k["shirt"]}">{picture(p["src"], "600/250", p["name"] + " standing, running and kicking")}<h3><b>{p["number"]}</b>{E(p["name"])}</h3>'
                f'<div>{E(title(side["name"]))}{", goalkeeper" if p["team"].endswith("gk") else ""}. {E(role)}</div><div class=sw>{sw}</div><div class=sw>Hair {p["style"]}. In {p["scenes"]} scene{"s" if p["scenes"] != 1 else ""}.</div></article>')
    rest = [p for p in data['people'] if p not in main]
    return ('<section class=band><div class=in><h2>Character sheet</h2><p>Every player is one drawing, used in every scene, so nobody changes from shot to shot. The number, the kit colours, the skin and the hair never change. '
            'Boots are black. Faces are calm; feelings show in the body, not in the face.</p><h3>Main characters</h3><div class=cast>' + ''.join(map(card, main)) + '</div>'
            + (f'<h3 style="margin-top:28px">Everybody else</h3><div class=cast>{"".join(map(card, rest))}</div>' if rest else '') + '</div></section>')


def write(cfg, film, short, folder, src, short_src):
    """index.html from the collected shots."""
    stadium_look = 'home' in cfg
    if stadium_look:
        from engine import AWAY_COL, FPS, HOME_COL
        colours = [f'rgb{HOME_COL}', f'rgb{AWAY_COL}']
    else:
        FPS, colours = 30, [cfg.get('teams', {}).get(k, {}).get('color', '#444') for k in ('home', 'away')]
    count = lambda d: sum(len(s['shots']) for s in d['scenes'])
    teams, score = cfg.get('teams', cfg), cfg.get('score') or cfg.get('result')
    names = [title(teams[k]['name']) for k in ('home', 'away')] if 'home' in teams else []
    name = f'{names[0]} {score[0]}-{score[1]} {names[1]}' if names and score else cfg.get('title', 'Video')
    chapters = groups(film['scenes'])
    called = [f'{i}. {E(g[0]["title"])}' + (f' to {E(g[-1]["title"])}' if len(g) > 1 else '') for i, g in enumerate(chapters, 1)]
    order = [(f'part{i}', c) for i, c in enumerate(called, 1)] + ([('short', 'The Short')] if short else []) + ([('characters', 'Characters')] if film['people'] else []) + [('rules', 'Look, sound, sources' if stadium_look else 'Order and sources')]
    links = ''.join(f'<a href="#{k}">{c}</a>' for k, c in order)
    after = {k: f'<div class=next><div class=in><a href="#{order[i + 1][0]}">Next: {order[i + 1][1]}</a></div></div>' if i + 1 < len(order) else '' for i, (k, _) in enumerate(order)}
    part = lambda key, inside: f'<div class=part id={key}>{inside}{after[key]}</div>'
    stars = ''.join(f'<div>{picture(p["src"], "150/250", p["name"], 4)}<b>{p["number"]} {E(p["name"])}</b><span>{E(cfg.get("roles", {}).get(p["id"], ""))}</span></div>' for p in film['people'][:8])
    draft = [s['title'] for s in film['scenes'] if s['voice'] in ('draft', 'none')]
    ask = 'Say okay, or name the shot numbers to change. ' + (f'No voice is paid for until you say okay ({", ".join(draft)}).' if draft else 'Changing a spoken line means recording that one scene again.')
    marks = ''.join(f'<li><b>{"Dashed " if d else ""}{c}{" "}{dict(tag="label", pulse_tag="beating label", xmark="cross", eye="eye line", ghost="faded player", measure="distance").get(t, t)}:</b> {MEANING[t]}</li>' for t, c, d in film['marks'])
    size = {'long': '1920 x 1080', 'short': '1080 x 1920', 'feed': '1080 x 1350', 'square': '1080 x 1080'}
    guesses = ''.join(f'<li>{E(g)}</li>' for g in cfg.get('guesses', []) + highlights.facts(highlights.listing(cfg)))
    links_ = cfg.get('sources') or []
    look = f"""<div><h3>Picture</h3><ul><li>{size[film['kind']]}{" and " + size[short['kind']] + " for the Short" if short else ""}, {FPS} frames a second.</li><li>A real-size pitch, 105 x 68 m, under floodlights. The grass is striped every 5 m.</li><li>Players are drawn a little larger than life in wide shots, so that they can always be found.</li>
<li>One idea at a time. A mark comes in when the voice says it (a third of a second) and leaves when the next idea starts.</li><li>Runs are 4 to 8 m a second, passes 15 to 20, shots 25 and more.</li><li>A new scene starts with a quick wipe. Inside a scene the camera moves slowly and never shakes.</li></ul>
<h3>Words</h3><ul><li>Titles and captions: Anton, capitals. Labels: Barlow Condensed Bold.</li><li>Captions sit low in the middle, five words at most, and the spoken word lights up yellow (#ffd600).</li><li>Team colours: <b style="background:{colours[0]};padding:0 8px;border-radius:4px">home</b> <b style="background:{colours[1]};padding:0 8px;border-radius:4px">away</b>.</li></ul></div>
<div><h3>Marks</h3><ul>{marks}</ul><h3>Sound</h3><ul><li>One voice. It is always the loudest.</li><li>One music track, quiet under the whole film. The mood line of each scene says how it should feel.</li><li>The crowd is always there, very low, and rises at chances and goals.</li><li>Ball kicks, whistle and roar are on the exact frame. The finished sound is -14 LUFS, the level YouTube plays at.</li></ul></div>
""" if stadium_look else ''
    rules = f"""<section class=band><div class=in><h2>{'Look and sound, the same in every shot' if stadium_look else 'Order of work and sources'}</h2><div class=two>
{look}<div><h3>Order of work</h3><ol><li>Study at least five other videos on the same subject</li><li>Script</li><li>This page, until you say okay</li><li>Two or three test lines, then the voice, one scene at a time</li><li>Long video and Short</li><li>Thumbnail, title, description and the time to post</li></ol></div>
<div><h3>Where the facts come from</h3><ul>{''.join(f'<li>{E(re.sub(r" [(]https?://[^)]*[)]", "", str(x)))}</li>' for x in links_ + highlights.confirmed(cfg))}</ul>{'<h3>Our guesses</h3><ul>' + guesses + '</ul>' if guesses else ''}</div></div></div></section>"""
    page = f"""<!DOCTYPE html>
<html lang="{cfg.get('language', 'en')}"><head><meta charset=utf-8><title>{E(name)} storyboard</title>
<meta name="claude:search" content="Storyboard of a football analysis video: every shot with pictures, voice line, camera, animation, sound, captions and timing, plus a character sheet of the players. A dark green page like a football pitch, with buttons to play the sound of each shot.">
<meta name=viewport content="width=device-width,initial-scale=1"><link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Anton&family=Barlow:wght@400;500;600&family=Hind+Siliguri:wght@400;600&display=swap"><style>{CSS}</style></head><body>
<header class="band top"><div class=in><h1>{E(name)}: storyboard</h1><p>{len(film['scenes'])} scenes, {count(film)} shots, {clock(film['total'])[:-2]}{f". The Short: {count(short)} shots, {clock(short['total'])[:-2]}" if short else ''}. The pictures are real frames of the video.</p>
{f"<p>{E(cfg['board_note'])}</p>" if cfg.get('board_note') else ''}<p><b>What I need from you:</b> {E(ask)}</p>{play(src, 0, film['total'], 'Play the whole sound', False)}<div class=stars>{stars}</div></div></header>
<nav class=scroll aria-label="Parts">{links}</nav><main>{''.join(part(f'part{i}', shots(film, g, src)) for i, g in enumerate(chapters, 1))}
{part('short', '<section class=band><div class=in><h2>The Short</h2><p>The same scenes, upright, for phones.</p>' + play(short_src, 0, short['total'], 'Play the Short', False) + '</div></section>' + shots(short, short['scenes'], short_src, 's')) if short else ''}{part('characters', cast(film, cfg)) if film['people'] else ''}{part('rules', rules)}</main>
<footer class=band style="background:var(--deep)"><div class=in><h2>What I need from you</h2><p>{E(ask)}</p></div></footer>
<script>{JS}</script></body></html>"""
    path = os.path.join(folder, 'index.html')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(page)
    return path
