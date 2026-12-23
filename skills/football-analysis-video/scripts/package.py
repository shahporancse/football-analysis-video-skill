"""Everything needed to post a finished video: thumbnails, titles, description or caption, hashtags, tags and a pinned comment.

`render` runs this by itself. The words come from match.json:
  "post": {
    "titles": ["best first", "second", "third"],
    "summary": "Two sentences. The first 150 characters show in search, so they name both teams and the idea.",
    "question": "The closing question, also used as the pinned comment",
    "hashtags": ["Arsenal", "ManUnited", "TacticalAnalysis"],
    "search": ["arsenal vs man united tactical analysis", "what people type to find this"],
    "credits": "Voice and sound: ElevenLabs",
    "names": ["Arsenal", "Man United"],                      optional: how the teams are written
    "when": {"long": "Friday 25 December, 12:00 in Toronto (17:00 in London), because ...", "short": "..."},   day, time, time zone and reason
    "tiktok": {"titles": [...], "summary": "..."}            optional: other words for one platform
  }
Anything missing is filled in from the match facts, and marked as a draft.
"""
import os, unicodedata

# What `--format` was called decides who gets a text; a shape alone means every platform that takes it.
PLATFORMS = {'long': ['youtube'], 'youtube': ['youtube'], 'facebook-video': ['facebook'], 'short': ['shorts', 'instagram', 'tiktok', 'facebook'],
             'youtube-shorts': ['shorts'], 'shorts': ['shorts'], 'reels': ['instagram'], 'instagram-reels': ['instagram'], 'instagram': ['instagram'], 'stories': ['instagram'],
             'tiktok': ['tiktok'], 'facebook': ['facebook'], 'facebook-reels': ['facebook'], 'feed': ['instagram', 'facebook'], 'square': ['instagram', 'facebook'],
             'instagram-feed': ['instagram'], 'facebook-feed': ['facebook']}
NAMES = {'youtube': 'YouTube', 'shorts': 'YouTube Shorts', 'instagram': 'Instagram', 'tiktok': 'TikTok', 'facebook': 'Facebook'}
HASHTAGS = {'youtube': 3, 'shorts': 3, 'instagram': 5, 'tiktok': 5, 'facebook': 3}
BODY = {'youtube': 5000, 'shorts': 5000, 'instagram': 2200, 'tiktok': 4000, 'facebook': 5000}
WORDS = {'en': {'chapters': 'Chapters', 'goals': 'Goals', 'sources': 'Sources', 'note': 'Player positions are rebuilt from match reports, not tracking data.'},
         'bn': {'chapters': 'অধ্যায়', 'goals': 'গোল', 'sources': 'সূত্র', 'note': 'ম্যাচ রিপোর্ট থেকে সাজানো অবস্থান, ট্র্যাকিং ডেটা নয়।'}}

# Buffer's study of 1.8 million YouTube videos (2026), in the viewers' own time zone; see references/publishing.md
WHEN = {'long': 'Within a day of the match if you can, and before either team plays again. Best hours in general: Sunday 9 to 10 in the morning, then Friday at noon, in the time zone of most viewers. '
                'Your own channel knows better: YouTube Studio, Audience, "When your viewers are on YouTube".',
        'short': 'Best hours in general: Friday 16:00 to 19:00, then Saturday, in the time zone of most viewers. A few hours after the long video, with a link to it.'}


def proper(s):
    """ARSENAL -> Arsenal, but PSG, VAR and mixed case stay as they are."""
    return ' '.join(w if w != w.upper() or w in ('PSG', 'VAR', 'XG', 'RB', 'FC', 'AC', 'AS', 'TV') or not w[:1].isalpha() else w[0] + w[1:].lower() for w in s.split())


def facts(cfg):
    """The same few facts from either look's match.json."""
    teams = cfg.get('teams', cfg)
    post = cfg.get('post', {})
    home, away = post.get('names') or [proper(teams[k]['name']) for k in ('home', 'away')]
    goals = [(g['minute'], proper(g['name']), home if g['team'] == 'home' else away) for g in cfg.get('goals', [])]
    if not goals and 'scenes' in cfg:
        for s in cfg['scenes']:
            for b in s.get('beats', []):
                if b.get('do') == 'goal' and s.get('minute'):
                    side, n = b['who'].split('.')
                    name = next((p['name'] for p in teams[side]['players'] if str(p['n']) == n), n)
                    goals.append((s['minute'], name, home if side == 'home' else away))
    fs = cfg.get('facts', [])
    links = [f['url'] for f in (fs.values() if isinstance(fs, dict) else fs) if f.get('url')]
    return {'home': home, 'away': away, 'score': cfg.get('score') or cfg.get('result'), 'goals': goals, 'post': post, 'language': cfg.get('language', 'en'),
            'sources': cfg.get('sources') or list(dict.fromkeys(links)), 'occasion': cfg.get('occasion') or cfg.get('info') or '', 'title': cfg.get('title')}


def draft_titles(f):
    if not f['score']:
        return [f['title']] if f['title'] else []
    (h, a), hn, an = f['score'], f['home'], f['away']
    line = f'{hn} {h}-{a} {an}'
    if f['language'] != 'en':   # no ready sentences in other languages: Claude writes those
        return [t for t in (f['title'], line) if t]
    if h == a:
        return [f'Why Nobody Won: {line} Explained', f'The Tactical Battle Behind {hn} v {an}', f'{line}: Tactical Analysis']
    win, lose = (hn, an) if h > a else (an, hn)
    return [f'How {win} Beat {lose}: The Tactics Explained', f'Why {lose} Lost To {win}', f'{line}: Every Goal Explained']


def tags(f, limit=480):
    """YouTube tags: small help with search and spelling. Comma-separated, 500 characters at most."""
    hn, an = f['home'], f['away']
    out = list(f['post'].get('search', []))
    if f['score']:
        out += [f'{hn} vs {an}', f"{hn} {f['score'][0]}-{f['score'][1]} {an}", hn, an]
    out += [g[1] for g in f['goals']]
    if f['language'] == 'en':
        out += [f'{hn} {an} tactical analysis'] * bool(f['score']) + [proper(f['occasion'].split('·')[0].split('•')[0].strip()), 'football tactics', 'tactical analysis', 'football analysis']
    seen, kept, size = set(), [], 0
    for t in out:
        t = ' '.join(str(t).replace(',', ' ').split())
        cost = len(t) + 1 + 2 * (' ' in t)     # YouTube counts quotes around tags with spaces
        if t and t.lower() not in seen and size + cost <= limit:
            seen.add(t.lower()); kept.append(t); size += cost
    return kept


def hashtags(f, n):
    # Keep every letter and the marks that belong to it: Bangla and Hindi vowels are marks, not letters.
    squeeze = lambda s: '#' + ''.join(c for c in (s.title() if s == s.lower() else s) if c == '_' or unicodedata.category(c)[0] in 'LMN')
    given = f['post'].get('hashtags') or ([f['home'], f['away']] if f['score'] else []) + ['TacticalAnalysis', 'Football']
    return list(dict.fromkeys(squeeze(h.lstrip('#')) for h in given))[:n]


def problems(f, covers=()):
    """Things that would be refused, cut off or ignored."""
    out, p = [], f['post']
    for k in ('titles', 'summary', 'question'):
        if not p.get(k):
            out.append(f'"post" has no {k}: a plain draft is used. Write your own, see references/publishing.md')
    for t in p.get('titles', []):
        if len(t) > 100:
            out.append(f'title is {len(t)} characters, YouTube allows 100: {t}')
        elif len(t) > 70:
            out.append(f'title is {len(t)} characters; phones cut it at about 60: {t}')
        if any(c in t for c in '<>'):
            out.append(f'a title can\'t contain < or >: {t}')
        for words in covers:
            if words.lower() in t.lower():
                out.append(f'"{words}" is on the thumbnail and in the title; let them say two different things')
    if p.get('summary') and f['score'] and not any(w.lower() in p['summary'][:150].lower() for n in (f['home'], f['away']) for w in [n.split()[-1]]):
        out.append('the first 150 characters of the summary name neither team; that is the part search shows')
    return out


def text(platform, f, chapters=()):
    own = {**f, 'post': {**f['post'], **f['post'].get(platform, {})}}
    p, w = own['post'], {**WORDS['en'], **WORDS.get(f['language'], {}), **f['post'].get('words', {})}
    titles = p.get('titles') or draft_titles(own)
    line = f"{f['home']} {f['score'][0]}-{f['score'][1]} {f['away']}" if f['score'] else ''
    summary = p.get('summary') or ' '.join(x for x in (line and line + ': the tactics behind the result.' if f['language'] == 'en' else line, f['occasion'] if f['language'] != 'en' else proper(f['occasion'])) if x)
    marks = ' '.join(hashtags(own, HASHTAGS[platform]))
    long = platform in ('youtube', 'shorts')
    body = [summary]
    if p.get('question'):
        body.append(p['question'])
    if platform == 'youtube' and chapters:
        body.append(w['chapters'] + '\n' + '\n'.join(chapters))
    if platform == 'youtube' and f['score'] and len(f['goals']) == sum(f['score']):   # a clip of some goals gets no list
        body.append(w['goals'] + '\n' + '\n'.join(f'{m} {n} ({t})' for m, n, t in f['goals']))
    if f['sources'] and long:
        body.append(w['sources'] + '\n' + '\n'.join(f'- {s}' for s in f['sources']))
    body.append(w['note'] + (' ' + p['credits'] if p.get('credits') else ''))
    body.append(marks)
    body = '\n\n'.join(body)
    if len(body) > BODY[platform]:
        print(f'warning: the {NAMES[platform]} text is {len(body)} characters, the limit is {BODY[platform]}')
    out = [f'# {NAMES[platform]}']
    if long:
        out += ['## Title', *(f'{i}. {t}' for i, t in enumerate(titles, 1)), '## Description', '```text', body.replace('<', '').replace('>', ''), '```']
        out += ['## Tags', '```text', ', '.join(tags(own)), '```']
    else:
        out += ['## Caption', '```text', (titles[0] + '\n\n' if titles else '') + body, '```']
    if p.get('question'):
        out += ['## Pinned comment' if platform != 'instagram' else '## First comment', p['question']]
    return ('\n\n'.join(out) + '\n').replace('```text\n\n', '```text\n').replace('\n\n```\n', '\n```\n').rstrip()


def write(cfg, out, called, kind, chapters, thumbs):
    f = facts(cfg)
    t = cfg.get('thumbnail', {}).get(kind) or []
    covers = [' '.join(o['lines']) for o in (t if isinstance(t, list) else [t]) if o]
    for m in problems(f, covers):
        print('note:', m)
    parts = [text(p, f, chapters) for p in PLATFORMS.get(called, PLATFORMS[kind])]
    if thumbs:
        rows = ['# Thumbnail']
        for i, x in enumerate(thumbs, 1):
            rows.append(f'## {i}. {os.path.basename(x)}')
            note = os.path.splitext(x)[0] + '_prompt.txt'
            if os.path.isfile(note):
                with open(note, encoding='utf-8') as fh:
                    rows.append('```text\n' + fh.read().strip() + '\n```')
        if any('```' in r for r in rows):
            rows.insert(1, 'Open Google Nano Banana (in Gemini or AI Studio), add the picture, paste its prompt. Ask for one change at a time: "Keep everything the same, but ...". The picture alone is only a layout sketch.')
        if kind == 'long' and len(thumbs) > 1:
            rows.append('YouTube can test up to three titles and thumbnails against each other: Studio on a computer, "A/B testing". Not for Shorts.')
        parts.append('\n\n'.join(rows))
    parts.append('# When to post\n\n' + (f['post'].get('when') or {}).get(kind, WHEN['long' if kind == 'long' else 'short']))
    path = os.path.join(out, f'post_{kind}.md')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write('\n\n'.join(parts) + '\n')
    print(path)
    return path
