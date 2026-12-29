"""The first lines of a video: the options in match.json "openings", and what to watch for in each.

  "openings": {"long": ["The best one first", "...", "..."], "short": ["..."]}      or one list for every format

No score is given on purpose: a number would suggest that views can be predicted from a sentence. These are only the
mistakes that can be seen for certain. See references/openings.md for how to write them.
"""
import re, unicodedata

PACE = 2.6      # words a second, as in references/script.md
GREETING = ('welcome back', 'welcome to', 'hello', 'hi guys', 'hey guys', 'what\'s up', 'in this video', 'in today\'s video', 'today we', 'before we start', 'before we get',
            'subscribe', 'my name is', 'স্বাগত', 'আসসালামু', 'নমস্কার', 'হ্যালো', 'আজকের ভিডিও', 'এই ভিডিওতে', 'সাবস্ক্রাইব')
TURN = (' how ', ' why ', ' কীভাবে ', ' কেন ')      # words that open a question
NUMBERS = set('nil zero one two three four five six seven eight nine শূন্য এক দুই তিন চার পাঁচ ছয় সাত আট নয়'.split())


def plain(s):
    """One spelling for comparing: composed or not, capitals, curly quotes and [tags] for the voice make no difference."""
    return ' '.join(unicodedata.normalize('NFD', re.sub(r'\[[^\]]*\]', ' ', s)).replace('\u2019', "'").lower().split())


def words(s):
    """Letters and the marks that belong to them: Bangla vowels are marks."""
    return ''.join(c if c == "'" or unicodedata.category(c)[0] in 'LMN' else ' ' for c in plain(s)).split()


NUMBERS = {plain(n) for n in NUMBERS}


def options(cfg, kind):
    o = cfg.get('openings') or []
    if isinstance(o, dict):
        o = o.get(kind) or (o.get('short') if kind in ('feed', 'square') else None) or []
    return [o] if isinstance(o, str) else list(o)


def names(cfg):
    """Everything that says which match this is: each team and player, by any word of the name with four letters or more."""
    teams = cfg.get('teams', cfg)
    sides = [[teams[k].get('name', ''), teams[k].get('short', '')] for k in ('home', 'away') if k in teams]
    players = cfg.get('players', {})
    people = [p.get('name', '') for p in (players.values() if isinstance(players, dict) else players)]
    people += [p.get('name', '') for k in ('home', 'away') if isinstance(teams.get(k), dict) for p in teams[k].get('players', [])]
    cut = lambda full: {w for n in full for w in words(n) if len(w) > 3}
    return [cut(s) for s in sides], cut(people)


def notes(text, cfg, line=True):
    """`line`: one opening line. Otherwise the first seconds of the voice-over, where the length says nothing."""
    out, said = [], words(text)
    begin, begin_long = ' '.join(said[:14]), f' {" ".join(said[:75])} '
    hit = next((g for g in GREETING if f' {plain(g)}' in ' ' + begin), None)
    if hit:
        out.append(f'"{hit}" says nothing about the match; start with the match')
    first = re.split(r'[.!?।]', plain(text).strip())[0]
    sides, people = names(cfg)
    has = lambda group, t: any(n in t for n in group)
    if cfg.get('score') or cfg.get('result'):
        both = len(sides) == 2 and all(has(s, first) for s in sides)
        if re.search(r'\d\s*[-–]\s*\d', first) or both and sum(w in NUMBERS or w.isdigit() for w in words(first)) > 1:
            # the result may come first, as on most of the big channels, but only as the way to a question
            if not line and not re.search(r'[?\u061f]', ' '.join(plain(text).split()[:75])) and not any(f' {plain(w)} ' in begin_long for w in TURN):
                out.append('it gives the result and then no question: say what is surprising about it, and ask how it happened')
    if (people or any(sides)) and not has(people.union(*sides), ' '.join(said[:20])):
        out.append('no team or player is named' + (' in the first 20 words' if len(said) > 20 else ''))
    seconds = len(said) / PACE
    if line and seconds > 12:
        out.append(f'takes about {seconds:.0f} seconds to say; keep it under 12')
    return out


def problems(cfg, spoken, kind):
    """For `check`. `spoken` is what the voice says in the first seconds of the film."""
    out, o = [], options(cfg, kind)
    if not o:
        out.append('no "openings" in match.json: write five first lines and choose, see references/openings.md')
    elif len(o) < 3:
        out.append(f'only {len(o)} opening line(s) to choose from; write five, of different kinds')
    if spoken:
        if o and words(o[0])[:5] != words(spoken)[:5]:
            out.append(f'the voice-over does not start with the first of the "openings"; it says: {" ".join(spoken.split()[:9])}...')
        out += [f'the opening: {n}' for n in notes(spoken, cfg, False)]
    return out


def spoken(times, seconds=22):
    """The words of the first seconds, up to the end of the sentence they stop in."""
    out = []
    for w in times['words']:
        if w['t'] > seconds and out and re.search(r'[.!?।]$', out[-1]):
            break
        if w['t'] > seconds + 6:
            break
        out.append(w['text'])
    return ' '.join(out)


def report(cfg, kind, said):
    o = options(cfg, kind)
    for i, text in enumerate(o, 1):
        print(f'{i}. {text}\n   about {max(1, round(len(words(text)) / PACE))} s')
        for n in notes(text, cfg):
            print('   note:', n)
    if not o:
        print('No "openings" in match.json yet. Write five, of different kinds: see references/openings.md')
    if said:
        print(f'\nThe voice-over now starts: {said}')
        for n in notes(said, cfg, False):
            print('   note:', n)
