"""What works for other football channels, measured against each channel's own usual views.

A million views is a normal day for a big channel and a sensation for a small one. So every video is compared with the
median of its own channel, and the ones far above it are worth learning from.
"""
import json, os, re, statistics, subprocess, sys, time, urllib.request

SETTLED = 7     # days: before that a video is still collecting its views


def shorts_views(html):
    """{video id: views} from a channel's Shorts page. yt-dlp lists Shorts without views; the page says them in words: "3.4 thousand views"."""
    size, out = {'': 1, 'thousand': 1e3, 'million': 1e6, 'billion': 1e9}, {}
    m = re.search(r'var ytInitialData = (\{.*?\});</script>', html, re.S)
    todo = [json.loads(m[1])] if m else []
    while todo:
        x = todo.pop()
        if isinstance(x, dict) and 'shortsLockupViewModel' in x:
            x = x['shortsLockupViewModel']
            v = re.search(r', (?:([\d.,]+)(?: (thousand|million|billion))?|No) views?(?:\W|$)(?!.* views?(?:\W|$))', x.get('accessibilityText') or '')
            if v:
                out[str(x.get('entityId')).replace('shorts-shelf-item-', '')] = round(float(v[1].replace(',', '')) * size[v[2] or '']) if v[1] else 0
        elif isinstance(x, (dict, list)):
            todo += x.values() if isinstance(x, dict) else x
    return out


def fetch(link, last, shorts):
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        from reference import INSTALL
        sys.exit(f'yt-dlp is not installed. Run: {INSTALL}')
    if link.startswith('@'):
        link = 'https://www.youtube.com/' + link
    if not re.match(r'https?://', link):
        sys.exit(f'{link} is neither a channel link, an @name nor a JSON file')
    link = re.sub(r'/(videos|shorts|featured|streams)/?$', '', link.split('?')[0].rstrip('/')) + ('/shorts' if shorts else '/videos')
    p = subprocess.run([sys.executable, '-m', 'yt_dlp', '--flat-playlist', '--playlist-end', str(last), '--extractor-args', 'youtubetab:approximate_date', '-J', '--', link],
                       capture_output=True, text=True, encoding='utf-8')
    if p.returncode:
        print(f'warning: could not read {link}: {(p.stderr.strip().splitlines() or ["no answer"])[-1]}')
        return []
    d = json.loads(p.stdout)
    if shorts and not any(e.get('view_count') for e in d.get('entries') or [] if e):
        try:
            with urllib.request.urlopen(urllib.request.Request(link + '?hl=en', headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'en-US'}), timeout=40) as r:
                views = shorts_views(r.read().decode('utf-8', 'replace'))
        except OSError as e:
            views = {}
            print(f'warning: no views for {link}: {e}')
        for e in d.get('entries') or []:
            if e and e.get('id') in views:
                e['view_count'] = views[e['id']]
    return [{'channel': d.get('channel') or link, 'title': e.get('title'), 'views': e.get('view_count'), 'seconds': e.get('duration'), 'time': e.get('timestamp'), 'url': e.get('url')}
            for e in d.get('entries') or [] if e and e.get('live_status') not in ('is_live', 'is_upcoming')]


def rank(videos, now=None, least=5):
    """Every video with its multiple of the channel's median, best first, and the channels that have too few videos."""
    now, by, out, thin = now or time.time(), {}, [], []
    for v in videos:
        if v.get('views') and v.get('title'):
            by.setdefault(v['channel'], []).append({**v, 'age': (now - v['time']) / 86400 if v.get('time') else None})
    for channel, rows in by.items():
        settled = [v['views'] for v in rows if v['age'] is None or v['age'] >= SETTLED]
        if len(settled) < least:
            thin.append(channel)
            continue
        usual = statistics.median(settled)
        out += [{**v, 'usual': usual, 'times': v['views'] / usual} for v in rows]
    return sorted(out, key=lambda v: -v['times']), thin


def short(n):
    return f'{n / 1e6:.1f}M' if n >= 1e6 else f'{n / 1e3:.0f}k' if n >= 1e4 else f'{n / 1e3:.1f}k' if n >= 1e3 else f'{n:.0f}'


def write(ranked, thin, least):
    hits = [v for v in ranked if v['times'] >= least]
    rest = [v for v in ranked if v['times'] < least]
    clean = lambda s: str(s).replace('|', '/').replace('[', '(').replace(']', ')')
    out = ['# What works for other channels', '', 'Views against what the same channel usually gets. Titles and channels are other people\'s work: take the idea, not the words.', '',
           '| Times usual | Views | Age | Length | Video | Channel |', '|---|---|---|---|---|---|']
    for v in hits[:30]:
        age = '' if v['age'] is None else f"{v['age']:.0f} days" + (' (still growing)' if v['age'] < SETTLED else '')
        name = f"[{clean(v['title'])}]({v['url']})" if v.get('url') else clean(v['title'])
        length = f"{int(v['seconds'] // 60)}:{int(v['seconds'] % 60):02d}" if v.get('seconds') else ''
        out.append(f"| {v['times']:.1f}x | {short(v['views'])} | {age} | {length} | {name} | {clean(v['channel'])} |")
    if not ranked:
        out.append('\nYouTube gave no view counts for enough videos, so nothing can be compared. This does not mean that nothing worked. Try again later, or pass a JSON file.')
    elif not hits:
        out.append(f'\nNothing reached {least:g} times the usual views. Add channels, or lower --min.')
    channels = {v['channel']: v['usual'] for v in ranked}
    out += ['', '## The channels', ''] + [f'- {clean(c)}: usually {short(u)}, {sum(v["channel"] == c for v in ranked)} videos, {sum(v["channel"] == c for v in hits)} far above it' for c, u in channels.items()]
    if len(hits) >= 5 and len(rest) >= 5:
        share = lambda rows, test: f'{100 * sum(bool(test(v)) for v in rows) / len(rows):.0f}%'
        tests = [('Title starts with How or Why', lambda v: re.match(r'(how|why)\b', v['title'], re.I)), ('Title has a score', lambda v: re.search(r'(?<![\d-])\d\s?[-–]\s?\d(?![\d-])', v['title'])),
                 ('Title asks a question', lambda v: '?' in v['title']), ('Longer than 10 minutes', lambda v: (v.get('seconds') or 0) > 600)]
        out += ['', '## Hits against the rest', '', f'| | {len(hits)} hits | {len(rest)} others |', '|---|---|---|'] + [f'| {n} | {share(hits, t)} | {share(rest, t)} |' for n, t in tests]
        out += ['', 'Where the two columns are close, that habit is not what made the difference.']
    if thin:
        out += ['', 'Left out, too few videos to know what is usual: ' + ', '.join(map(clean, thin))]
    return '\n'.join(out) + '\n'


def run(sources, folder, last=40, least=2.0, shorts=False):
    videos = []
    for s in sources:
        if s.endswith('.json'):
            with open(s, encoding='utf-8') as fh:
                videos += json.load(fh)
        else:
            videos += fetch(s, last, shorts)
    if not videos:
        sys.exit('No videos found. If YouTube refused, run this on your own computer, or pass a JSON file: [{"channel": "...", "title": "...", "views": 120000}]')
    ranked, thin = rank(videos)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, 'videos.json'), 'w', encoding='utf-8') as fh:
        json.dump(videos, fh, ensure_ascii=False, indent=1)
    text, path = write(ranked, thin, least), os.path.join(folder, 'topics.md')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)
    print(text + '\n' + path)
