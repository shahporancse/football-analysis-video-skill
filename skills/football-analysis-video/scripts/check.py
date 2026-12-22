"""Catches the mistakes that only show up on screen: wrong score, wrong players, cut-off or late graphics, clashing kits."""
import json, math, os
from config import AUDIO, CFG, MATCH_DIR, VERT
from engine import ANTON, PLAYERS, TEAM, font, team_of
from film import parts


def unwritable():
    """Characters in match.json that the font has no shape for: they would show as empty boxes."""
    f = font(ANTON, 40)
    box = bytes(f.getmask('\U0010fffe'))
    texts = [json.dumps(CFG.get(k, ''), ensure_ascii=False) for k in ('home', 'away', 'players', 'narration', 'labels')]
    return sorted(c for c in set(''.join(texts)) if c.isalpha() and bytes(f.getmask(c)) == box)


def run():
    errors, warnings = [], []
    goals = CFG['goals']
    tally = [sum(g['team'] == t for g in goals) for t in ('home', 'away')]
    if tally != CFG['score']:
        errors.append(f"score is {CFG['score']} but the goals list adds up to {tally}")
    if [g['at'] for g in goals] != sorted(g['at'] for g in goals):
        errors.append('goals are not in time order')
    if math.dist(TEAM['home']['shirt'], TEAM['away']['shirt']) < 90:
        errors.append('the two shirt colours are too close to tell apart; check which kit the away side really wore')
    missing = unwritable()
    if missing:
        errors.append(f"the font cannot write {' '.join(missing[:12])}: set \"font\" in match.json, see references/languages.md")
    if not CFG.get('sources'):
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
    total, score = 0.0, [0, 0]
    for i, p in enumerate(parts()):
        sc, where = p.sc, f'part {i} ({p.name})'
        total += p.length
        last = sc.duration - sc.voice_at
        if not os.path.exists(os.path.join(AUDIO, p.name + '.words.json')):
            warnings.append(f'{where}: no word timings yet, using an estimate')
        elif not os.path.exists(os.path.join(AUDIO, p.name + '.mp3')):
            warnings.append(f'{where}: no voice file, this section will be silent')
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
            on = [pid for pid in sc.tracks if pid in PLAYERS and team_of(pid) == side]
            if len(on) > 11:
                errors.append(f'{where}: {len(on)} {side} players on the pitch')
        for t, new in sc.score_changes:
            if sum(new) != sum(sc.score) + 1:
                errors.append(f'{where}: score jumps from {sc.score} to {new}')
            if list(new) < score:
                errors.append(f'{where}: score {new} comes after {score}')
            score = list(new)
    if score != [0, 0] and score != CFG['score']:
        errors.append(f"the goals shown end at {score}, the match ended {CFG['score']}")
    if VERT and total > 180:
        errors.append(f'Short is {total:.0f}s; YouTube only treats up to 180s as a Short')
    if not VERT and not 480 <= total <= 720:
        warnings.append(f'long video is {total / 60:.1f} min; the target is about 10')
    for w in warnings:
        print('warning:', w)
    for e in errors:
        print('ERROR:', e)
    print(f'{len(errors)} errors, {len(warnings)} warnings, {total / 60:.1f} min')
    return 1 if errors else 0
