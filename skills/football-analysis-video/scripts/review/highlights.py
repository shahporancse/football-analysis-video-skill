"""Is every goal drawn the way it was scored? The four things a written match report gets wrong or leaves out, confirmed in the highlights.

match.json, for each goal in "goals" (in the flat look: in the scene that shows it):

    "checked": {
      "scorer": "palmer",                  who touched it last
      "into": "left",                      which side of the goal it went in, as the attackers see it: left, middle, right
      "post": "left",                      only if it hit a post first (or "bar")
      "beaten": ["kerkez"],                the defenders who lost him, or "none"
      "with": [["vandijk", "rogers"]],     optional: who stood next to whom
      "seen": "https://youtu.be/... 7:53", the video and the moment where you looked
      "guess": ["beaten"]                  whatever the highlights don't show clearly
    }

`check` names what is missing, says what is still a guess, and compares the rest with the drawn goal.
"""
import math

NEED = {'scorer': 'the scorer', 'into': 'which side of the goal', 'beaten': 'the beaten defender', 'seen': 'where in the highlights you saw it'}
SIDES = ('left', 'middle', 'right')


def listed(v):
    return [] if v in (None, '', 'none', ['none']) else [v] if isinstance(v, str) else list(v)


def facts(goals):
    """goals = [(what it is called, its "checked" or None)]. What nobody has looked up yet, and what is still a guess."""
    out, blank = [], []
    for name, c in goals:
        c = {k: v for k, v in (c or {}).items() if v not in ('', [], None)}
        missing = [w for k, w in NEED.items() if k not in c]
        if len(missing) == len(NEED):
            blank.append(name)
        elif missing:
            out.append(f'{name}: not confirmed in the highlights: {", ".join(missing)}')
        if c.get('into') and c['into'] not in SIDES:
            out.append(f'{name}: "into" must be left, middle or right, as the attackers see it')
        if c.get('post') and c['post'] not in ('left', 'right', 'bar'):
            out.append(f'{name}: "post" must be left, right or bar, or be left out')
        if c.get('guess'):
            out.append(f'{name}: still a guess: {", ".join(listed(c["guess"]))}. Look again, or tell the user and list it in "guesses"')
    if blank:
        out.insert(0, f'{", ".join(blank)}: nobody has watched the goal yet. Confirm the shooter, the side or post and the beaten defender in the highlights and fill in "checked", see references/study.md')
    return out


def side(y, end):
    """Metres from the middle of the goal towards the attackers' right (+) or left (-)."""
    return (y - 34) * (1 if end > 52 else -1)


def word(v):
    return 'left' if v < -0.9 else 'right' if v > 0.9 else 'middle'


def drawn(sc, at):
    """What the animation shows for the goal at scene time `at`: dict(end, into, post, shooter, off = metres between him and the ball)."""
    t = sc.play_t(at)
    kicks = sorted((b for b in sc.ball if b['k'] == 'pass' and not b.get('even') and b['t0'] <= t + 0.6), key=lambda b: b['t0'])
    point = lambda p, when: sc.ppos(p, when) if isinstance(p, str) else tuple(p[:2])
    line = lambda p: min(abs(p[0]), abs(p[0] - 105)) < 2.2 or p[0] < 0 or p[0] > 105
    ends = [(b, point(b['b'], b['t1'])) for b in kicks]
    into = [(b, p) for b, p in ends if line(p) and abs(p[1] - 34) < 3.66]
    if not into:
        return None
    # the ball's first arrival in the goal after its last touch by a player; what follows is the ball lying in the net
    last = len(into) - 1
    while last and into[last - 1][1] == point(into[last][0]['a'], into[last][0]['t0']):
        last -= 1
    shot, p = into[last]
    end = 105 if p[0] > 52 else 0
    start = point(shot['a'], shot['t0'])
    who = shot['a'] if isinstance(shot['a'], str) else None
    near = sorted((math.dist(sc.ppos(q, shot['t0']), start), q) for q in sc.tracks)
    posts = [q for b, q in ends if b['t1'] <= shot['t0'] + 0.05 and b['t1'] > shot['t0'] - 6 and abs(q[0] - end) < 1.5 and 3.0 < abs(q[1] - 34) < 4.4]
    return dict(end=end, into=side(p[1], end), post=word(side(posts[-1][1], end)) if posts else None, shooter=who or (near[0][1] if near else None), near=dict((q, d) for d, q in near), t=shot['t0'])


def compare(name, c, sc, at, team_of, own=False):
    """Where the drawing and the confirmed facts differ."""
    c, out, d = c or {}, [], drawn(sc, at)
    beaten = listed(c.get('beaten'))
    if d:
        if c.get('into') in SIDES and word(d['into']) != c['into'] and not (c['into'] == 'middle' or word(d['into']) == 'middle') or c.get('into') == 'middle' and abs(d['into']) > 2.2:
            out.append(f'{name}: it went in on the {c["into"]}, but the ball is drawn {abs(d["into"]):.1f} m to the {"right" if d["into"] > 0 else "left"} of the middle (as the attackers see it)')
        if c.get('post') in ('left', 'right') and d['post'] != c['post']:
            out.append(f'{name}: it hit the {c["post"]} post, but the drawing ' + (f'shows the {d["post"]} post' if d['post'] else 'shows no post'))
        if not c.get('post') and c.get('seen') and d['post']:
            out.append(f'{name}: the drawing hits the {d["post"]} post, but "checked" names none')
        s = c.get('scorer')
        if s and s in d['near'] and d['shooter'] != s and d['near'][s] > 2.5:
            out.append(f'{name}: {s} scored, but {d["shooter"]} plays the last ball in the drawing and {s} is {d["near"][s]:.0f} m away')
    s = c.get('scorer')
    if s and s not in sc.tracks:
        out.append(f'{name}: the scorer {s} is not in the scene')
    for p in beaten:
        if p not in sc.tracks:
            out.append(f'{name}: {p} lost the scorer, but is not in the scene')
        elif s in sc.tracks and (team_of(p) == team_of(s)) != own:
            out.append(f'{name}: {p} cannot be the beaten defender: same team as {s}')
    if beaten:
        seen = {e['p'] for e in sc.eyes}
        if seen - set(beaten):
            out.append(f'{name}: the view through the eyes of {", ".join(sorted(seen - set(beaten)))}, but {", ".join(beaten)} lost the scorer')
        fixed = {p for f in getattr(sc, 'fixes', []) for p in f['fix']}
        if fixed and not fixed & set(beaten):
            out.append(f'{name}: the fix moves {", ".join(sorted(fixed))}, not {", ".join(beaten)}, who lost the scorer')
    t = sc.play_t(at)
    for a, b in c.get('with') or []:
        absent = [p for p in (a, b) if p not in sc.tracks]
        if absent:
            out.append(f'{name}: {a} and {b} stood together, but {" and ".join(absent)} is not in the scene')
            continue
        gap = min(math.dist(sc.ppos(a, t - k / 4), sc.ppos(b, t - k / 4)) for k in range(32))
        if gap > 3:
            out.append(f'{name}: {a} and {b} stood together, but the drawing never brings them closer than {gap:.0f} m')
    return out


def called(i, g):
    return f"goal {i + 1} ({g.get('name', '')} {g.get('minute', '')})".replace(' )', ')')


def problems(goals, scenes, team_of):
    """Stadium look. goals from match.json, scenes = [Scene]; each goal is compared in every scene that shows it."""
    out, done = facts([(called(i, g), g.get('checked')) for i, g in enumerate(goals)]), set()
    for sc in scenes:
        for at, score in sc.score_changes:
            i = sum(score) - 1
            if (sc.name, i) in done or not 0 <= i < len(goals):
                continue
            done.add((sc.name, i))
            out += compare(called(i, goals[i]), goals[i].get('checked'), sc, at, team_of, goals[i].get('own', False))
    return list(dict.fromkeys(out))


def listing(cfg):
    """[(name, "checked")] for every goal of a match.json, in either look."""
    if isinstance(cfg.get('scenes'), list):
        return [(f"goal in \"{s.get('id')}\" ({s.get('minute', '')})", s.get('checked')) for s in cfg['scenes'] if any(b.get('do') == 'goal' for b in s.get('beats', []))]
    return [(called(i, g), g.get('checked')) for i, g in enumerate(cfg.get('goals', []))]


def confirmed(cfg):
    """One line for the storyboard page for every goal that was looked up."""
    return [f"{name}: watched in the highlights ({c['seen']})" for name, c in listing(cfg) if c and c.get('seen')]


def flat(cfg):
    """Flat look: "checked" sits in the scene with the goal, players are written like "away.10"."""
    out = []
    for s in cfg.get('scenes', []):
        for b in s.get('beats', []):
            if b.get('do') != 'goal':
                continue
            name, c = f"goal in \"{s.get('id')}\" ({s.get('minute', '')})", s.get('checked') or {}
            if c.get('scorer') and b.get('who') and c['scorer'] != b['who']:
                out.append(f'{name}: {c["scorer"]} scored, but the goal is drawn for {b["who"]}')
            shots = [q for q in s['beats'] if q.get('do') == 'shot' and isinstance(q.get('to'), list)]
            if shots and c.get('into') in ('left', 'right'):
                x, y = shots[-1]['to'][:2]
                v = side(y, 105 if x > 52 else 0)
                if word(v) not in ('middle', c['into']):
                    out.append(f'{name}: it went in on the {c["into"]}, but the shot is drawn to the {word(v)} (as the attackers see it)')
    return facts(listing(cfg)) + out
