"""The whole voice-over on one page, the way a viewer hears it, with what to look at twice. For `fav.py script` and `check`.

Sections are written one at a time, so the mistakes that are left are between them: a first goal that comes too late, two sections
that say the same thing, a claim that a later number contradicts. None of that shows in a single scene.
"""
import re
from openings import NUMBERS, plain, words

LATE = 90        # seconds before the first goal section starts; the most watched breakdowns are at a goal within about a minute
CARDS = 2        # sections in a row without a pitch
FAST, SLOW = 3.4, 1.7   # words a second
MORE = 'ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand percent'.split()
SURE = set('every everyone everything always never nobody none nothing only most best worst completely entire record '
           'সব সবাই সবসময় কখনো কখনও কেউ একমাত্র সবচেয়ে সেরা প্রতিটি পুরো'.split())
SURE = {plain(w) for w in SURE}


def clock(t):
    return f'{int(t // 60)}:{int(t % 60):02d}'


def split(film):
    """[(section, its words)]"""
    out = [(s, []) for s in film['sections']]
    for w in film['words']:
        home = [i for i, (s, _) in enumerate(out) if s['start'] <= w['t'] + 0.01]
        if home:
            out[home[-1]][1].append(w)
    return out


def sentences(text):
    return [s.strip() for s in re.findall(r'[^.!?।]+(?:[.!?।]+|$)', text) if s.strip()]


def problems(film, long=True):
    out, parts = [], split(film)
    goals = film.get('goals') or []
    if long and goals and film['total'] > 240:
        first = next((s for s, _ in reversed(parts) if s['start'] <= goals[0]), None)
        if first and first['start'] > LATE:
            out.append(f"the first goal section starts at {clock(first['start'])}, after {len([1 for s, _ in parts if s['start'] < first['start']])} other sections; "
                       'viewers came for the goals, so move context, history or players behind it')
    run = []
    for s, _ in parts + [({'pitch': True}, [])]:
        if not s.get('pitch', True):
            run.append(s)
            continue
        if long and len(run) > CARDS:
            out.append(f"{len(run)} sections in a row without the pitch, {clock(run[0]['start'])} to {clock(run[-1]['end'])} ({', '.join(r['name'] for r in run)}): put a pitch scene between them")
        run = []
    for s, ws in parts:
        if len(ws) > 7:
            pace = len(ws) / max(1, ws[-1]['t'] - ws[0]['t'])
            if pace > FAST or pace < SLOW:
                out.append(f"{s['name']}: {pace:.1f} words a second; about 2.6 is easy to follow")
    seen = {}
    for s, ws in parts:
        said = words(' '.join(w['text'] for w in ws))
        for i in range(len(said) - 4):
            five = ' '.join(said[i:i + 5])
            if seen.setdefault(five, s['name']) != s['name']:
                out.append(f"{seen[five]} and {s['name']} both say \"{five}\"")
                break
    return out


def claims(text):
    """Sentences with a number, or a word that leaves no exception: each one has to be true of the whole match."""
    number = lambda w: any(c.isdigit() for c in w) or w in NUMBERS or w in MORE
    out = []
    for s in sentences(text):
        ws = words(s)
        sure = [w for w in ws if w in SURE]
        if sure or any(number(w) for w in ws):
            out.append((s, sure))
    return out


def page(film, name, long=True, more=()):
    parts = split(film)
    n = len(film['words'])
    out = [f'# {name}: the voice-over', '', f"{clock(film['total'])}, {n} words. Read it aloud once from top to bottom before looking at the notes.", '']
    if film.get('goals'):
        out += ['Goals at ' + ', '.join(clock(g) for g in film['goals']), '']
    for i, (s, ws) in enumerate(parts, 1):
        out += [f"## {i}. {s['title']}  ({clock(s['start'])} to {clock(s['end'])}, {s['name']})", '', ' '.join(w['text'] for w in ws) or '(no voice)', '']
    notes = problems(film, long) + list(more)
    out += ['## Look at twice', ''] + [f'- {x}' for x in notes or ['nothing found by the program; that says nothing about whether it is true']] + ['']
    out += ['## Claims to check', '', 'Against the sources, and against each other: does a later section say the opposite? After ← is a word that leaves no exception.', '']
    for s, ws in parts:
        for text, sure in claims(' '.join(w['text'] for w in ws)):
            out.append(f"- [ ] {s['name']}: {text}" + (f"  ← {', '.join(dict.fromkeys(sure))}" if sure else ''))
    return '\n'.join(out) + '\n'
