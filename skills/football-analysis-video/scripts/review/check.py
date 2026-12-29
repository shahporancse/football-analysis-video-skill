"""Catches the mistakes that only show up on screen: wrong score, wrong players, cut-off or late graphics, clashing kits."""
import json, math, os, re, unicodedata
import analysis
import highlights
import matchdata
import recipe
from config import AUDIO, CFG, MATCH_DIR, TOPIC, VERT
from engine import ANTON, PLAYERS, TEAM, font, team_of
from film import parts


def unwritable():
    """Characters in match.json that the font has no shape for: they would show as empty boxes."""
    f = font(ANTON, 40)
    box = bytes(f.getmask('\U0010fffe'))
    texts = [json.dumps(CFG.get(k, ''), ensure_ascii=False) for k in ('home', 'away', 'players', 'narration', 'labels')]
    return sorted(c for c in set(''.join(texts)) if c.isalpha() and bytes(f.getmask(c)) == box)


def numbers(text):
    """Numbers written in digits, in any script: "১২" and "12" are the same."""
    plain = ''.join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in str(text))
    return {n.replace(',', '.') for n in re.findall(r'\d+(?:[.,]\d+)?', plain)}


def unsourced(ps):
    """Numbers shown as a stat that no entry in "facts" contains. Only runs when match.json has "facts"."""
    out, known = [], set()
    for f in CFG['facts']:
        if not f.get('claim') or not f.get('url'):
            out.append(f'fact {f.get("claim") or f} needs both "claim" and "url"')
        known |= numbers(f.get('claim', ''))
    shown = [(f'strip "{k}"', v) for k, s in CFG.get('strips', {}).items() for v, _ in s['stats']]
    shown += [(f'stats table in "{p.name}"', v) for p in ps for o in p.sc.hud if o['type'] == 'stats' for r in o['rows'] for v in r[1:3]]
    for where, v in shown:
        if numbers(v) - known:
            out.append(f'{where}: {v} is in none of the facts')
    return out


def shots_problems():
    """The shot map against the result: every goal needs a shot, and a wrong player or side shows up as a dot at the wrong end."""
    out, shots = [], CFG.get('shots', [])
    if not shots:
        return out
    for s in shots:
        who = f"shot {s.get('minute')} {s.get('player')}"
        missing = [k for k in ('minute', 'team', 'player', 'xg', 'result') if k not in s]
        if missing or not ('at' in s or 'yards' in s):
            out.append(f"{who}: needs {', '.join(missing) or 'yards or at'}")
        elif s['player'] not in PLAYERS or team_of(s['player']) != s['team']:
            out.append(f"{who}: no such player in the {s['team']} side")
        elif s['result'] not in ('goal', 'saved', 'off', 'blocked') or not 0 <= s['xg'] <= 1:
            out.append(f"{who}: result must be goal, saved, off or blocked, and xg between 0 and 1")
    if not out:
        for i, t in enumerate(('home', 'away')):
            mine = [s for s in shots if s['team'] == t]
            minutes = lambda rows: sorted(str(r['minute']).rstrip("'") for r in rows)
            scored, goals = minutes(s for s in mine if s['result'] == 'goal'), minutes(g for g in CFG['goals'] if g['team'] == t and not g.get('own'))
            if scored != goals:
                out.append(f"shots: {t} goals at {', '.join(scored) or 'none'}, but the goals list says {', '.join(goals) or 'none'} (mark an own goal with \"own\": true)")
            if 'xg' in CFG and abs(analysis.xg_total(t) - CFG['xg'][i]) > 0.1:
                out.append(f"shots: the {t} xG adds up to {analysis.xg_total(t):.2f}, not {CFG['xg'][i]}: a shot is missing or from another provider, or a second shot from the same attack needs \"rebound\": true")
    return out


def data_problems():
    """Real match data needs a name on screen and a licence that allows the video."""
    if not os.path.isdir(os.path.join(MATCH_DIR, 'data')):
        return []
    src, out = matchdata.source(MATCH_DIR), []
    if not src.get('name') or not src.get('licence'):
        out.append('data/source.json does not say where the data comes from and under which licence: {"name": "...", "licence": "...", "note": "DATA: ...", "commercial": true}')
    elif not src.get('commercial'):
        out.append(f"the data ({src['name']}) may not be used in a video that earns money: get permission, use other data, or keep this video private")
    if os.path.isfile(matchdata.path(MATCH_DIR, 'events.csv')):
        strangers = sorted({r['player'] for r in matchdata.events(MATCH_DIR)} - set(PLAYERS))
        if strangers:
            out.append(f"data/events.csv has players who are not in match.json: {', '.join(strangers[:12])}")
    return out


def football(sc):
    """Things that can't happen in a real match: a pass by someone without the ball, an offside receiver, a 13 m/s sprint."""
    out, kicks = [], [b for b in sc.ball if b['k'] == 'pass']
    seen = lambda t: any(abs(sc.play_t(i / 10) - t) < 0.1 for i in range(int(-sc.voice_at * 10), int((sc.duration - sc.voice_at) * 10)))
    for b in kicks:
        if not seen(b['t0']):
            continue
        a, to, t = b['a'], b['b'], b['t0']
        if isinstance(a, str):
            before = sc.ball_pos(t - 0.05)
            if t > min(x['t0'] for x in sc.ball) + 0.05 and math.dist(before[:2], sc.ppos(a, t)) > 4:
                out.append(f'{a} plays the ball at match time {t:.1f}s but it is {math.dist(before[:2], sc.ppos(a, t)):.0f} m away')
        if isinstance(a, str) and isinstance(to, str) and team_of(a) == team_of(to):
            for goal in (0, 105):
                keepers = [p for p in sc.tracks if PLAYERS[p][0].endswith('gk') and team_of(p) != team_of(a)]
                if not keepers or abs(sc.ppos(keepers[0], t)[0] - goal) > 40:
                    continue
                depth = lambda x: abs(x - goal)
                line = sorted(depth(sc.ppos(p, t)[0]) for p in sc.tracks if team_of(p) != team_of(a))
                me, ball = depth(sc.ppos(to, t)[0]), depth(sc.ppos(a, t)[0])
                if len(line) > 1 and me < 52 and me < line[1] - 0.7 and me < ball - 0.7:
                    out.append(f'{to} is {min(line[1], ball) - me:.1f} m offside when {a} passes at match time {t:.1f}s (fine from a corner, throw-in or goal kick)')
    for p in [] if getattr(sc, 'diagram', False) else sc.tracks:  # a formation graphic slides, nobody sprints
        fast = []
        for i in range(int(sc.play_t(sc.duration - sc.voice_at) * 4)):
            steps = [math.dist(sc.ppos(p, i / 4 + k / 20), sc.ppos(p, i / 4 + (k + 1) / 20)) for k in range(10)]
            if max(steps) < 1.5:  # a bigger step is a deliberate cut
                fast.append((sum(steps) * 2, i / 4))
        v, t = max(fast, default=(0, 0))
        if v > 12:
            out.append(f'{p} runs at {v:.0f} m/s at match time {t:.1f}s; the fastest players reach about 10')
    return out


def run(more=()):
    errors, warnings = [], list(more)
    goals = CFG['goals']
    tally = [sum(g['team'] == t for g in goals) for t in ('home', 'away')]
    if TOPIC and goals:
        errors.append('there are goals but no "score": add the score, or leave both out for an explainer')
    elif not TOPIC and tally != CFG['score']:
        errors.append(f"score is {CFG['score']} but the goals list adds up to {tally}")
    if [g['at'] for g in goals] != sorted(g['at'] for g in goals):
        errors.append('goals are not in time order')
    if math.dist(TEAM['home']['shirt'], TEAM['away']['shirt']) < 90:
        errors.append('the two shirt colours are too close to tell apart; check which kit the away side really wore')
    missing = unwritable()
    if missing:
        errors.append(f"the font cannot write {' '.join(missing[:12])}: set \"font\" in match.json, see references/languages.md")
    if not CFG.get('sources') and not CFG.get('facts'):
        errors.append('match.json has no "sources": every stat on screen needs one')
    for t in ('home', 'away'):
        if math.dist(TEAM[t]['shirt'], (52, 137, 57)) < 70:
            warnings.append(f'the {t} shirt is close to the grass; add light shorts, sleeves or a trim so the players stand out')
        if math.dist(TEAM[t]['shirt'], TEAM[t]['num']) < 120:
            errors.append(f'the {t} shirt numbers do not stand out from the shirt')
    seen = {}
    for pid, (key, num, *_ ) in PLAYERS.items():
        if (team_of(pid), num) in seen:
            errors.append(f'{pid} and {seen[team_of(pid), num]} share number {num}')
        seen[team_of(pid), num] = pid

    if CFG['home']['name'] != 'HOME CITY':
        for f in sorted(os.listdir(MATCH_DIR)):
            if f.endswith(('.py', '.json')):
                with open(os.path.join(MATCH_DIR, f), encoding='utf-8') as fh:
                    text = fh.read().upper()
                left = [w for w in ('PLACEHOLDER', 'HOME CITY', 'AWAY TOWN') if w in text]
                if left:
                    errors.append(f"{f} still has template text: {', '.join(left)}")
    if 'facts' in CFG:
        warnings += list(dict.fromkeys(unsourced(parts())))
    errors += shots_problems()
    warnings += data_problems()
    if CFG['home']['name'] != 'HOME CITY':
        warnings += highlights.problems(goals, [p.sc for p in parts()], team_of)
    import package
    t = CFG.get('thumbnail', {}).get('short' if VERT else 'long')
    if not t:
        warnings.append('no "thumbnail" in match.json: the moments and words will be picked automatically')
    warnings += package.problems(package.facts(CFG), [' '.join(o['lines']) for o in (t if isinstance(t, list) else [t]) if o])
    plan = CFG.get('plan', {})
    if plan:
        built = {p.name: p.length for p in parts()}
        for name, length in built.items():
            if not plan.get(name, {}).get('why'):
                warnings.append(f'{name}: "plan" does not say why this section is in the video; add the reason or cut it')
            elif plan[name].get('seconds') and not 0.6 < length / plan[name]['seconds'] < 1.6:
                warnings.append(f"{name}: planned at {plan[name]['seconds']}s, now {length:.0f}s")
        if not VERT:
            warnings += [f'{name} is in the plan but not in the video' for name, p in plan.items() if name not in built and not p.get('short')]
    total, score, checked, silent, guessed = 0.0, [0, 0], set(), [], []
    for i, p in enumerate(parts()):
        sc, where = p.sc, f'part {i} ({p.name})'
        total += p.length
        last = sc.duration - sc.voice_at
        if not os.path.exists(os.path.join(AUDIO, p.name + '.words.json')):
            guessed.append(p.name)
        elif not os.path.exists(os.path.join(AUDIO, p.name + '.mp3')):
            silent.append(p.name)
        named = set(sc.tracks) | {h[2] for h in sc.highlights} | {x[2] for x in sc.poses}
        for o in sc.ov + sc.hud:
            named |= {v for k in ('p', 'a', 'b', 'pid') for v in [o.get(k)] if isinstance(v, str)}
            for k in ('pts', 'poly', 'on', 'off'):
                named |= {v for v in o.get(k) or [] if isinstance(v, str)}
            if o['t0'] >= last:
                errors.append(f"{where}: a {o['type']} starts at {o['t0']:.1f}s but the section ends at {last:.1f}s")
            if o['t1'] <= o['t0']:
                errors.append(f"{where}: a {o['type']} ends before it starts ({o['t0']:.1f}s)")
        for pid in sorted(named - set(PLAYERS)):
            errors.append(f'{where}: unknown player "{pid}"')
        for pid in sorted(named & set(PLAYERS) - set(sc.tracks)):
            if any(o.get('type') in ('ring', 'tag', 'pulse_tag', 'eye', 'xmark', 'circle') and o.get('p') == pid for o in sc.ov):
                errors.append(f'{where}: a graphic points at {pid}, who is not on the pitch in this section')
        for side in ('home', 'away'):
            ids = [pid for pid in sc.tracks if pid in PLAYERS and team_of(pid) == side]
            on = max((sum(-2 < x < 107 and -1 < y < 69 for x, y in (sc.ppos(pid, sc.play_t(s / 2)) for pid in ids)) for s in range(int(last * 2) + 1)), default=0)
            if on > 11 and not getattr(sc, 'diagram', False):
                errors.append(f'{where}: {on} {side} players on the pitch')
        if sc.name not in checked:
            checked.add(sc.name)
            warnings += [f'{where}: {m}' for m in football(sc) + recipe.problems(sc)]
        for t, new in sc.score_changes:
            if sum(new) != sum(sc.score) + 1:
                errors.append(f'{where}: score jumps from {sc.score} to {new}')
            if list(new) < score:
                errors.append(f'{where}: score {new} comes after {score}')
            score = list(new)
    if not TOPIC and score != [0, 0] and score != CFG['score']:
        errors.append(f"the goals shown end at {score}, the match ended {CFG['score']}")
    if goals and plan and not any(recipe.phrases(p.name) for p in parts() if p.goals):
        warnings.append('no goal is told in the five steps (why, mistake, proof, fix, hook): see references/recipe.md')
    if VERT and goals:
        last = ' '.join(p.text for p in parts()).rstrip(' "\'”’')
        if last and last[-1] not in '?？؟':
            warnings.append('the Short does not end on a question: ask who should have closed the space, so that people answer and the video runs back into its first line')
    if VERT and total > 180:
        errors.append(f'Short is {total:.0f}s; YouTube only treats up to 180s as a Short')
    if not VERT and not 480 <= total <= 720:
        warnings.append(f'long video is {total / 60:.1f} min; the target is about 10')
    if guessed:
        warnings.append(f"no word timings yet, so these are estimates: {', '.join(dict.fromkeys(guessed))}")
    if silent:
        warnings.append(f"no voice file, so these will be silent: {', '.join(dict.fromkeys(silent))}")
    for w in warnings:
        print('warning:', w)
    for e in errors:
        print('ERROR:', e)
    print(f'{len(errors)} errors, {len(warnings)} warnings, {total / 60:.1f} min')
    return 1 if errors else 0
