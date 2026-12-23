"""From two team names to a folder of material: the YouTube videos about that match, their transcripts, preview frames and photos that may be used.

It collects; it does not decide what is true. Line-ups, stats and match reports come from a web search, see references/research.md.
"""
import datetime as dt, html, io, json, os, re, subprocess, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from reference import INSTALL
from topics import short

AGENT = 'football-analysis-video-skill/1.0 (one-off photo search)'
GENERIC = set('united city town real club athletic atletico sporting saint county rovers wanderers hotspur albion football and the'.split())
NICK = {'manchester united': ['man utd', 'man united', 'mufc', 'man u'], 'manchester city': ['man city', 'mcfc'], 'tottenham hotspur': ['spurs'], 'tottenham': ['spurs'],
        'paris saint-germain': ['psg'], 'wolverhampton wanderers': ['wolves'], 'barcelona': ['barca'], 'internazionale': ['inter'], 'real madrid': ['madrid'],
        'atletico madrid': ['atleti'], 'borussia dortmund': ['bvb'], 'bayern munich': ['bayern'], 'nottingham forest': ['forest'], 'brighton and hove albion': ['brighton']}
TACTICS = ('tactic', 'analysis', 'analys', 'breakdown', 'how ', 'why ', 'explained', 'masterclass', 'pressing', 'shape')
FREE = re.compile(r'^(cc0|public domain|pd|cc by(-sa)? \d)', re.I)     # may be used in a monetised video; NC and ND may not
AFTER = 30      # days after the match that still count as being about it


def plain(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s or '').lower() if not unicodedata.combining(c))


def teams(match):
    """'Arsenal vs Man Utd', 'Arsenal 3-2 Man Utd' and 'Arsenal - Man Utd' -> the two names."""
    t = [x.strip() for x in re.split(r'\s+(?:vs?\.?|[-–]|\d+\s*[-–:]\s*\d+)\s+', match.strip(), maxsplit=1, flags=re.I)]
    if len(t) != 2 or not all(t):
        sys.exit(f'"{match}" does not name two teams. Write it as "Arsenal vs Manchester United".')
    return t


def called(team):
    """Every way a title may name the team."""
    t = plain(team)
    full = next((k for k, v in NICK.items() if t == k or t in v), t)
    own = [w for w in re.findall(r'\w+', full) if len(w) > 3 and w not in GENERIC]
    if full.startswith('manchester'):    # both clubs share the word
        own = []
    return {t, full, *NICK.get(full, []), *own}


def about(video, sides):
    text = plain(f"{video.get('title')} {video.get('description')}")
    return all(any(re.search(rf'(?<!\w){re.escape(n)}(?!\w)', text) for n in side) for side in sides)


def day(video):
    return dt.date.fromtimestamp(video['timestamp']) if video.get('timestamp') else None


def choose(videos, sides, date=None, today=None):
    """Only this match, best first: tactics before the rest, then by views. The same two teams, even with the same score, met before."""
    today = today or dt.date.today()
    seen, mine = set(), []
    for v in videos:
        if v.get('id') and v['id'] not in seen and about(v, sides):
            seen.add(v['id'])
            mine.append(v)
    if date:
        lo, hi = date - dt.timedelta(days=1), date + dt.timedelta(days=AFTER)
    else:
        lo, hi = today - dt.timedelta(days=AFTER), today
    kept = [v for v in mine if day(v) and lo <= day(v) <= hi]
    old = len(mine) - len(kept)
    if not kept and not date:
        kept, old = mine, 0
    rank = lambda v: (not any(w in plain(v['title']) for w in TACTICS), -(v.get('view_count') or 0))
    return sorted(kept, key=rank), old


# ------------------------------------------------------------------ YouTube
def ytdlp(*argv, wait=120):
    return subprocess.run([sys.executable, '-m', 'yt_dlp', '--js-runtimes', 'node', *argv], capture_output=True, text=True, encoding='utf-8', timeout=wait)


def search(match, score=None, each=15):
    out = []
    for words in ('tactical analysis', 'highlights goals', 'how they won explained'):
        q = f'{match} {score or ""} {words}'.replace('  ', ' ')
        p = ytdlp('--flat-playlist', '--extractor-args', 'youtubetab:approximate_date', '-j', '--', f'ytsearch{each}:{q}')
        rows = [json.loads(x) for x in p.stdout.splitlines() if x.startswith('{')]
        if not rows:
            print(f'warning: YouTube gave no results for "{q}": {(p.stderr.strip().splitlines() or ["no answer"])[-1]}')
        out += rows
    return out


def spoken(raw):
    """YouTube's caption file -> [(seconds, text)], a new line about every half minute."""
    out = []
    for e in json.loads(raw).get('events', []):
        text = ''.join(s.get('utf8', '') for s in e.get('segs') or []).replace('\n', ' ')
        if not text.strip():
            continue
        t = e.get('tStartMs', 0) / 1000
        if not out or t - out[-1][0] > 30:
            out.append([t, ''])
        out[-1][1] = ' '.join((out[-1][1] + ' ' + text).split())
    return [tuple(x) for x in out]


def clock(t):
    return f'{int(t // 60)}:{int(t % 60):02d}'


def transcripts(videos, folder, most):
    """Returns (videos with text, reason it stopped)."""
    os.makedirs(folder, exist_ok=True)
    got = []
    for v in videos[:most]:
        path = os.path.join(folder, v['id'] + '.txt')
        if os.path.exists(path):
            got.append(v)
            continue
        p = ytdlp('--skip-download', '--write-subs', '--write-auto-subs', '--sub-langs', 'en,en-GB,en-US,en-orig,.*-orig', '--sub-format', 'json3',
                  '-o', os.path.join(folder, 'tmp.%(ext)s'), '--', f"https://www.youtube.com/watch?v={v['id']}")
        files = sorted((f for f in os.listdir(folder) if f.startswith('tmp.') and f.endswith('.json3')), key=lambda f: ('orig' in f, len(f)))
        lines = []
        if files:
            with open(os.path.join(folder, files[0]), encoding='utf-8') as fh:
                lines = spoken(fh.read())
        for f in files:
            os.remove(os.path.join(folder, f))
        if lines:
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(f"{v['title']}\n{v.get('channel')}\nhttps://www.youtube.com/watch?v={v['id']}\n\n" + '\n'.join(f'[{clock(t)}] {x}' for t, x in lines) + '\n')
            got.append(v)
        elif re.search(r'not a bot|HTTP Error 429|HTTP Error 403', p.stderr):   # asking again for the next video would only make it worse
            return got, 'blocked'
        time.sleep(1.5)
    return got, ''


def fetch(url, tries=3):
    """Waits and asks again when a site says it is busy, for as long as the site asks."""
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': AGENT}), timeout=20) as r:
                body = r.read()
                if b'too-busy' not in body[:200]:
                    return body
                pause = 6 * 2 ** k
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                return None
            asked = e.headers.get('Retry-After') or ''
            pause = int(asked) if asked.isdigit() else 6 * 2 ** k
            if pause > 30:   # it wants to be left alone: carry on without
                return None
        except OSError:
            return None
        if k + 1 < tries:
            time.sleep(pause)
    return None


def frames(videos, path):
    """Three preview pictures of each video in one sheet: enough to see which kit each side wore."""
    from PIL import Image, ImageDraw
    from PIL import ImageFont
    fnt = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts', 'BarlowCondensed-Bold.ttf'), 26)
    rows = []
    for v in videos:
        pics = [fetch(f"https://i.ytimg.com/vi/{v['id']}/{n}.jpg", 1) for n in ('hqdefault', 'hq1', 'hq2', 'hq3')]
        if any(pics):
            rows.append((v, pics))
    if not rows:
        return None
    sheet = Image.new('RGB', (4 * 400, len(rows) * 262), (14, 16, 24))
    d = ImageDraw.Draw(sheet)
    for r, (v, pics) in enumerate(rows):
        for c, b in enumerate(pics):
            if b:
                im = Image.open(io.BytesIO(b)).convert('RGB')
                cut = (im.height - im.width * 9 / 16) / 2     # 4:3 previews carry black bars
                sheet.paste(im.crop((0, int(cut), im.width, int(im.height - cut))).resize((396, 223)), (c * 400 + 2, r * 262 + 36))
        d.text((8, r * 262 + 3), ''.join(c for c in f"{v.get('channel')}: {v['title']}" if ord(c) < 0x2600)[:140], font=fnt, fill=(255, 214, 0))
    sheet.save(path, quality=88)
    return path


# ------------------------------------------------------------------ photos
def text(s):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', str(s or ''))).split())


def candidates(answer, name, least=700):
    """Free, large enough and with the name in the title or description, newest first."""
    out, want = [], [w for w in plain(name).split() if len(w) > 2]
    for p in (answer.get('query') or {}).get('pages', {}).values():
        i = (p.get('imageinfo') or [{}])[0]
        m = {k: text(v.get('value') if isinstance(v, dict) else v) for k, v in (i.get('extmetadata') or {}).items()}
        said = plain(p['title'] + ' ' + m.get('ImageDescription', ''))
        if i.get('mime') != 'image/jpeg' or min(i.get('width', 0), i.get('height', 0)) < least or not FREE.match(m.get('LicenseShortName', '')) or not all(w in said for w in want):
            continue
        year = re.search(r'(19|20)\d\d', m.get('DateTimeOriginal', '') or m.get('DateTime', ''))
        out.append(dict(name=name, title=p['title'][5:], url=i.get('thumburl') or i['url'], full=i['url'], page=i.get('descriptionurl'), author=m.get('Artist') or 'unknown author',
                        licence=m['LicenseShortName'], year=int(year[0]) if year else 0))
    return sorted(out, key=lambda c: -c['year'])


def photos(names, folder, each=4):
    os.makedirs(folder, exist_ok=True)
    kept, missing, refused = [], [], False
    for name in names:
        q = urllib.parse.urlencode(dict(action='query', generator='search', gsrnamespace=6, gsrlimit=30, gsrsearch=f'"{name}"', prop='imageinfo',
                                        iiprop='url|extmetadata|size|mime', iiurlwidth=1280, format='json'))
        raw = fetch('https://commons.wikimedia.org/w/api.php?' + q)
        if not raw:   # it is busy: the next name would only wait as long again
            missing += [(n, 'Wikimedia did not answer; run this again later') for n in names[names.index(name):]]
            break
        found = 0
        for c in candidates(json.loads(raw), name)[:each]:
            found += 1
            kept.append(c)
            body = None if refused else fetch(c['url'], 2) or fetch(c['full'], 2)
            refused = not body   # the links are still useful, so the photo stays on the list
            if body:
                from PIL import Image
                im = Image.open(io.BytesIO(body)).convert('RGB')
                im.thumbnail((1600, 1600))
                c['file'] = f"{re.sub(r'[^A-Za-z0-9]+', '_', ''.join(x for x in unicodedata.normalize('NFD', name) if not unicodedata.combining(x)))}_{found}.jpg"
                im.save(os.path.join(folder, c['file']), quality=90)
                time.sleep(1)
        if not found:
            missing.append((name, 'no free photo found'))
    return kept, missing


# ------------------------------------------------------------------ the page
def page(match, videos, old, got, stop, sheet, kept, missing, command):
    clean = lambda s: str(s or '').replace('|', '/').replace('[', '(').replace(']', ')')
    texts = {v['id'] for v in got}
    out = [f'# {match}: material', '', "Other people's work, collected to learn from and to check facts against. Write our own script.", '', '## Videos', '']
    if videos:
        out += ['| Transcript | Video | Channel | Views | Length | Date |', '|---|---|---|---|---|---|']
        out += [f"| {'yes' if v['id'] in texts else 'no'} | [{clean(v['title'])}](https://www.youtube.com/watch?v={v['id']}) | {clean(v.get('channel'))} | {short(v.get('view_count') or 0)} | {clock(v.get('duration') or 0)} | {day(v) or ''} |" for v in videos]
        said = [v for v in videos if len(v.get('description') or '') > 60][:12]
        out += ['', '### What they write under the video', ''] * bool(said) + [f"- {clean(v.get('channel'))}: {clean(' '.join(v['description'].split())[:400])}" for v in said]
    else:
        out.append('None found.')
    if old:
        out += ['', f'{old} more were left out because their date does not fit this match.']
    if stop:
        out += ['', '**YouTube refuses transcripts to this machine**, which is normal in the cloud. Either run the same command on your own computer:', '', '```bash', command, '```', '',
                'or open a video, choose "Show transcript", and save the text as a .txt file in `transcripts/`.']
    if sheet:
        out += ['', f'`{os.path.basename(sheet)}` shows preview pictures of these videos: use it to see the kits. They are not ours to put in a video.']
    if kept or missing:
        out += ['', '## Photos that may be used', '', 'Look at each one: right person, right club, recent? Copy the chosen one to `img/<Name>.jpg` and its credit to `post` → `credits` in match.json.', '']
        out += [f"- {'`photos/' + c['file'] + '`' if c.get('file') else 'not downloaded, open the page and save it'} ({c['year'] or 'year unknown'}). Credit: {c['name']}: {c['author']}, {c['licence']}, {c['page']}" for c in kept]
        out += [f'- {n}: {why}. The cartoon portrait is used instead.' for n, why in missing]
    out += ['', '## What they say, side by side', '', 'Fill this in from the transcripts, the reports and the stats. A claim goes in the script only when the last column has a source that is not a YouTube video.', '',
            '| Claim | Which videos say it | Which disagree | Report or stat that settles it |', '|---|---|---|---|', '| | | | |']
    return '\n'.join(out) + '\n'


def run(match, folder, date=None, score=None, most=6, names=()):
    a, b = teams(match)
    if not score:
        m = re.search(r'\s(\d+\s*[-–:]\s*\d+)\s', match)
        score = m[1] if m else None
    if date:
        try:
            date = dt.date.fromisoformat(date)
        except ValueError:
            sys.exit(f'--date {date}: write it as 2026-12-20')
    os.makedirs(folder, exist_ok=True)
    videos, old, got, stop, sheet = [], 0, [], '', None
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        print(f'warning: yt-dlp is not installed, so no videos. Run: {INSTALL}')
    else:
        videos, old = choose(search(f'{a} vs {b}', score), [called(a), called(b)], date)
        if not date and videos:
            days = sorted(d for d in map(day, videos) if d)
            print(f'note: no --date, so this kept videos from {days[0]} to {days[-1]}. Check that they are about one match.' if days else 'note: the videos have no dates; check that they are about one match.')
        got, stop = transcripts(videos, os.path.join(folder, 'transcripts'), most)
        tactics = [v for v in videos if any(w in plain(v['title']) for w in TACTICS)]
        match_film = [v for v in videos if v not in tactics and 'highlight' in plain(v['title'])]
        sheet = frames(match_film[:2] + tactics[:most], os.path.join(folder, 'previews.jpg'))
        with open(os.path.join(folder, 'videos.json'), 'w', encoding='utf-8') as fh:
            json.dump([{k: v.get(k) for k in ('id', 'title', 'channel', 'view_count', 'duration', 'upload_date', 'description')} for v in videos], fh, ensure_ascii=False, indent=1)
    kept, missing = photos(names, os.path.join(folder, 'photos')) if names else ([], [])
    command = f'python SKILL/scripts/fav.py research "{match}" --out {os.path.basename(os.path.abspath(folder))}' + (f' --date {date}' if date else '')
    path = os.path.join(folder, 'research.md')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(page(match, videos, old, got, stop, sheet, kept, missing, command))
    print(f'{len(videos)} videos about this match, {len(got)} transcripts, {len(kept)} photos ({sum(bool(c.get("file")) for c in kept)} downloaded)' + ('. YouTube refuses transcripts to this machine; see research.md' if stop else ''))
    print(path)


def borrowed(said, folder, run_of=8):
    """Runs of eight or more words that our voice-over shares with a transcript: [(our words, whose)]."""
    from openings import words
    if not os.path.isdir(folder):
        return []
    ours, out = words(said), []
    for f in sorted(os.listdir(folder)):
        if not f.endswith('.txt'):
            continue
        with open(os.path.join(folder, f), encoding='utf-8', errors='replace') as fh:
            theirs = words(re.sub(r'\d+:\d\d(:\d\d)?', ' ', fh.read().replace('[', ' ').replace(']', ' ')))
        have = {tuple(theirs[i:i + run_of]) for i in range(len(theirs) - run_of + 1)}
        i = 0
        while i <= len(ours) - run_of:
            if tuple(ours[i:i + run_of]) in have:
                j = i
                while j <= len(ours) - run_of and tuple(ours[j:j + run_of]) in have:
                    j += 1
                out.append((' '.join(ours[i:j + run_of - 1]), f))
                i = j + run_of - 1
            else:
                i += 1
    return out
