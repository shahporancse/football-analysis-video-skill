"""Real match data in one simple form: who touched the ball where, who passed to whom, and where everybody stood.

    data/events.csv   minute,half,team,player,type,x,y,to,end_x,end_y,ok     one row per pass, shot or other touch
    data/track.csv    t,player,x,y,z                                          one row per player and moment of a short piece of play
    data/source.json  name, licence, note, commercial                         where it comes from; shown on every graphic

In events.csv both teams attack towards x = 105 and y = 0 is the attackers' left. track.csv uses the pitch of the scenes (home attack x = 105).
`fav.py data` writes these files from a provider's file. Your own count of a match works too: write events.csv by hand. See references/data.md.
"""
import csv, functools, json, os, re, sys

EVENTS = ['minute', 'half', 'team', 'player', 'type', 'x', 'y', 'to', 'end_x', 'end_y', 'ok']
TRACK = ['t', 'player', 'x', 'y', 'z']
KNOWN = {
    'skillcorner': dict(name='SkillCorner open data', licence='MIT', note='DATA: SKILLCORNER OPEN DATA', commercial=True),
    'statsbomb': dict(name='StatsBomb open data', licence='StatsBomb public data user agreement', note='DATA: STATSBOMB', commercial=False),
}


# ------------------------------------------------------------------ reading
def path(match, name):
    return os.path.join(match, 'data', name)


@functools.lru_cache(maxsize=4)
def _events(file, changed):
    with open(file, encoding='utf-8-sig', newline='') as fh:
        rows = list(csv.DictReader(fh))
    missing = {'minute', 'team', 'player', 'x', 'y'} - set(rows[0] if rows else ())
    if missing:
        sys.exit(f'{file}: no column {", ".join(sorted(missing))}')
    num = lambda v: float(v) if v not in (None, '') else None
    return [dict(minute=float(r['minute']), half=int(float(r.get('half') or (1 if float(r['minute']) < 45 else 2))), team=r['team'], player=r['player'], type=r.get('type') or 'touch',
                 x=num(r['x']), y=num(r['y']), to=r.get('to') or None, end_x=num(r.get('end_x')), end_y=num(r.get('end_y')), ok=str(r.get('ok') or '1').lower() in ('1', 'true', 'yes')) for r in rows]


def events(match=None):
    if match is None:
        from config import MATCH_DIR as match
    file = path(match, 'events.csv')
    if not os.path.isfile(file):
        sys.exit(f'No {file}. Make it with `fav.py data`, or write it by hand: {",".join(EVENTS)}')
    return _events(file, os.path.getmtime(file))


def source(match=None):
    if match is None:
        from config import MATCH_DIR as match
    try:
        with open(path(match, 'source.json'), encoding='utf-8') as fh:
            return json.load(fh)
    except FileNotFoundError:
        return {}


def between(rows, minutes):
    return [r for r in rows if minutes is None or minutes[0] <= r['minute'] < minutes[1]]


def before_first_change(team, rows):
    """Average positions only mean something while the same eleven are on: (0, minute of the first substitution or red card)."""
    return 0.0, min([r['minute'] for r in rows if r['team'] == team and r['type'] in ('sub', 'red')], default=999.0)


def touches(who, minutes=None, rows=None):
    """[(x, y)]: every time this player ('h6') or team ('home') had the ball, counted once: the place where he passed, shot or lost it."""
    return [(r['x'], r['y']) for r in between(events() if rows is None else rows, minutes) if who in (r['player'], r['team']) and r['type'] not in ('sub', 'red') and r['x'] is not None]


def network(team, minutes=None, rows=None):
    """({player: (x, y, passes made and received)}, {(a, b): completed passes between the two, both ways})."""
    rows, at, pairs = between(events() if rows is None else rows, minutes), {}, {}
    for r in rows:
        if r['team'] != team or r['type'] != 'pass' or not r['ok'] or not r['to'] or r['to'] == r['player']:
            continue
        at.setdefault(r['player'], []).append((r['x'], r['y']))
        if r['end_x'] is not None:
            at.setdefault(r['to'], []).append((r['end_x'], r['end_y']))
        k = tuple(sorted((r['player'], r['to'])))
        pairs[k] = pairs.get(k, 0) + 1
    return {p: (sum(x for x, _ in q) / len(q), sum(y for _, y in q) / len(q), len(q)) for p, q in at.items()}, pairs


def track(sc, t0=0.0, match=None, step=0.2):
    """Puts the recorded piece of play into a scene: every player and the ball where they really were. t0 = match time in the scene when it starts. Returns its end."""
    if match is None:
        from config import MATCH_DIR as match
    with open(path(match, 'track.csv'), encoding='utf-8-sig', newline='') as fh:
        rows = list(csv.DictReader(fh))
    by = {}
    for r in rows:
        by.setdefault(r['player'], []).append((float(r['t']), float(r['x']), float(r['y']), float(r.get('z') or 0)))
    end = max(k[-1][0] for k in by.values())
    for pid, keys in by.items():
        keys.sort()
        thin = [k for i, k in enumerate(keys) if not i or i == len(keys) - 1 or int(k[0] / step + 1e-6) != int(keys[i - 1][0] / step + 1e-6)]
        if pid != 'ball':
            sc.P(pid, *[(t0 + t, x, y) for t, x, y, _ in thin])
            continue
        for a, b in zip(thin, thin[1:]):
            sc.ball.append(dict(k='pass', t0=t0 + a[0], t1=t0 + b[0], a=a[1:3], b=b[1:3], peak=0, za=a[3], zb=b[3], even=True))
    return t0 + end


# ------------------------------------------------------------------ importing
def clock(s):
    """'63:39.5' or '01:03:39.5' -> minutes."""
    v = 0.0
    for part in str(s).split(':'):
        v = v * 60 + float(part)
    return v / 60


class Names:
    """Finds a provider's player in match.json by team and shirt number, and keeps the ones who aren't there yet."""
    def __init__(self, cfg):
        self.ids = {(p['team'], int(p['number'])): pid for pid, p in cfg.get('players', {}).items()}
        self.new = {}

    def __call__(self, team, number, name, gk=False):
        k = (team, int(number))
        if k not in self.ids:
            pid = f'{team[0]}{int(number)}'
            self.ids[k] = pid
            self.new[pid] = dict(team=team, number=int(number), name=name.upper(), **({'gk': True} if gk else {}))
        return self.ids[k]


def skillcorner(file, about, names):
    """dynamic_events.csv with the match.json next to it."""
    kx, ky = 105 / about['pitch_length'], 68 / about['pitch_width']
    side = {about['home_team']['id']: 'home', about['away_team']['id']: 'away'}
    pid = {p['id']: names(side[p['team_id']], p['number'], p.get('short_name') and p['short_name'].split('. ')[-1] or p['last_name'], p['player_role']['acronym'] == 'GK')
           for p in about['players'] if p.get('start_time')}
    place = lambda x, y: (round(52.5 + float(x) * kx, 1), round(34 - float(y) * ky, 1)) if x not in ('', None) else ('', '')
    out = []
    with open(file, encoding='utf-8', newline='') as fh:
        for r in csv.DictReader(fh):
            if r['event_type'] != 'player_possession' or int(r['player_id']) not in pid:
                continue
            kind = {'pass': 'pass', 'shot': 'shot'}.get(r['end_type'], 'touch')
            to = pid.get(int(r['player_targeted_id'])) if kind == 'pass' and r['player_targeted_id'] else None
            ok = kind != 'pass' or r['pass_outcome'] == 'successful'
            out.append([round(clock(r['time_end']), 2), r['period'], side[int(r['team_id'])], pid[int(r['player_id'])], kind, *place(r['x_end'], r['y_end']), to or '',
                        *(place(r['player_targeted_x_reception'], r['player_targeted_y_reception']) if to and ok else ('', '')), int(ok)])
    for p in about['players']:
        if p.get('start_time') and clock(p['start_time']) > 0:
            m = round(clock(p['start_time']), 2)
            out.append([m, 1 if m < 45 else 2, side[p['team_id']], pid[p['id']], 'sub', *[''] * 5, 1])
    return sorted(out, key=lambda r: (int(r[1]), r[0]))


def statsbomb(data, home, names):
    """One match of StatsBomb's events, already read from JSON. Only use it if their agreement covers what you do."""
    out, pid = [], {}
    side = lambda e: 'home' if e['team']['name'] == home else 'away'
    for e in data:
        for p in e.get('tactics', {}).get('lineup', []):
            pid[p['player']['id']] = names(side(e), p['jersey_number'], p['player']['name'].split()[-1], p['position']['name'] == 'Goalkeeper')
    who = lambda p: pid.get(p['id']) or re.sub(r'\W', '', p['name'].split()[-1]).lower()
    place = lambda q: (round(q[0] * 105 / 120, 1), round(q[1] * 68 / 80, 1)) if q else ('', '')
    kinds = {'Pass': 'pass', 'Shot': 'shot', 'Substitution': 'sub', 'Dribble': 'touch', 'Clearance': 'touch', 'Interception': 'touch'}
    for e in data:
        kind = kinds.get(e['type']['name'])
        if not kind or e.get('period', 1) > 4:
            continue
        p = e.get('pass', {})
        ok = kind != 'pass' or 'outcome' not in p
        to = who(p['recipient']) if p.get('recipient') and ok else ''
        out.append([round(e['minute'] + e['second'] / 60, 2), e['period'], side(e), who(e['player']), kind, *place(e.get('location')), to, *(place(p.get('end_location')) if to else ('', '')), int(ok)])
    return out


def tracking(file, about, names, start, end, half=None):
    """A piece of SkillCorner's tracking (one JSON object a line), turned so that home attack x = 105. start and end are match clock, '63:38'."""
    a, b = clock(start) * 60, clock(end) * 60
    if not 0 < b - a <= 60:
        sys.exit('--from and --to need a piece of up to 60 seconds, such as --from 63:38 --to 63:47')
    side = {about['home_team']['id']: 'home', about['away_team']['id']: 'away'}
    pid = {p['id']: names(side[p['team_id']], p['number'], p.get('short_name') and p['short_name'].split('. ')[-1] or p['last_name'], p['player_role']['acronym'] == 'GK')
           for p in about['players'] if p.get('start_time')}
    half = half or (1 if a < 45 * 60 else 2)
    turn = {'left_to_right': 1, 'right_to_left': -1}[about['home_team_side'][half - 1]]
    kx, ky = 105 / about['pitch_length'], 68 / about['pitch_width']
    place = lambda q: (round(52.5 + turn * q['x'] * kx, 2), round(34 - turn * q['y'] * ky, 2))
    out, guessed = [], 0
    with open(file, encoding='utf-8') as fh:
        for line in fh:
            if '"timestamp": null' in line[:60]:
                continue
            f = json.loads(line)
            if f['period'] != half:
                continue
            t = clock(f['timestamp']) * 60 - a
            if t < -1e-6 or t > b - a + 1e-6:
                continue
            for q in f['player_data']:
                if q['player_id'] in pid:
                    out.append([round(t, 2), pid[q['player_id']], *place(q), 0])
                    guessed += not q['is_detected']
            if f['ball_data'].get('x') is not None:
                out.append([round(t, 2), 'ball', *place(f['ball_data']), round(max(0, f['ball_data']['z'] or 0), 2)])
    if not out:
        sys.exit(f'nothing was recorded between {start} and {end}')
    return out, guessed / max(1, sum(r[1] != 'ball' for r in out))


def save(file, head, rows):
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(file, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(head)
        w.writerows(rows)
    print(f'{file}: {len(rows)} rows')


def report(match, cfg):
    """What the data says, in numbers, to write the script from."""
    rows, name = events(match), lambda p: cfg.get('players', {}).get(p, {}).get('name', p)
    for team in ('home', 'away'):
        span = before_first_change(team, rows)
        at, pairs = network(team, span, rows)
        if not at:
            continue
        till = f'until minute {span[1]:.0f}, the first change' if span[1] < 999 else 'whole match'
        print(f'\n{cfg[team]["name"]} ({till})')
        for (a, b), n in sorted(pairs.items(), key=lambda k: -k[1])[:5]:
            print(f'  {n:3d} passes  {name(a)} and {name(b)}')
        most = sorted(at, key=lambda p: -at[p][2])[:3]
        print('  most involved: ' + ', '.join(f'{name(p)} {at[p][2]}' for p in most))


def run(match, file, about=None, frames=None, start=None, end=None, half=None):
    with open(os.path.join(match, 'match.json'), encoding='utf-8') as fh:
        cfg = json.load(fh)
    names, kind = Names(cfg), None
    if about:
        with open(about, encoding='utf-8') as fh:
            about = json.load(fh)
    if file:
        if file.endswith('.json'):
            with open(file, encoding='utf-8') as fh:
                data = json.load(fh)
            teams = list(dict.fromkeys(e['team']['name'] for e in data))
            home = next((t for t in teams if t.lower() in cfg['home']['name'].lower() or cfg['home']['name'].lower() in t.lower()), None) or sys.exit(f'Which of {teams} is at home? Use that name in match.json -> home -> name')
            kind, rows = 'statsbomb', statsbomb(data, home, names)
        else:
            with open(file, encoding='utf-8') as fh:
                head = fh.readline()
            if 'player_possession' not in head and 'event_type' not in head:
                sys.exit('I can read SkillCorner dynamic events (.csv with --about match.json) and StatsBomb events (.json). For anything else write data/events.csv: ' + ','.join(EVENTS))
            kind, rows = 'skillcorner', skillcorner(file, about or sys.exit("--about is missing: the provider's match file with the line-ups"), names)
        save(path(match, 'events.csv'), EVENTS, rows)
    if frames:
        kind = kind or 'skillcorner'
        rows, guessed = tracking(frames, about or sys.exit("--about is missing: the provider's match file with the line-ups"), names, start or sys.exit('--from is missing'), end or sys.exit('--to is missing'), half)
        save(path(match, 'track.csv'), TRACK, rows)
        print(f'{guessed:.0%} of the player positions are the provider\'s estimate, because the camera did not show those players.')
    if kind and not source(match):
        with open(path(match, 'source.json'), 'w', encoding='utf-8') as fh:
            json.dump(KNOWN[kind], fh, indent=2)
    if kind and not KNOWN[kind]['commercial']:
        print('\nSTOP AND READ: StatsBomb\'s agreement allows this open data for study only, not for anything that earns money, and asks for their logo. Do not use it in a monetised video without their permission.')
    if names.new:
        with open(path(match, 'players.json'), 'w', encoding='utf-8') as fh:
            json.dump(names.new, fh, ensure_ascii=False, indent=2)
        print(f'{len(names.new)} players are not in match.json. Copy them from {path(match, "players.json")} into "players" and check the names.')
        cfg['players'] = {**names.new, **cfg.get('players', {})}
    if os.path.isfile(path(match, 'events.csv')):
        report(match, cfg)
