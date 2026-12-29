#!/usr/bin/env python3
"""Football analysis video builder.

  fav.py new <folder> [--style stadium|flat]      start a match folder from the template of that look
  fav.py reference <link or file> --out <folder>  sheets of frames from a video to learn from (--every, --from, --to)
  fav.py research "Arsenal vs Man Utd" --out <match>/research   YouTube videos about one match, their transcripts, preview pictures and free photos (--date 2026-12-20, --photos "Name, Name")
  fav.py topics <channel links> --out <folder>    which videos of other channels beat their usual views (--min 2, --last 40, --shorts)
  fav.py data       --match <folder> --file <events> [--about <line-ups>]   real passes into <folder>/data/; with --frames <tracking> --from 63:38 --to 63:47 the positions of one move
  fav.py positions  --picture <frame> --points <points.json> --out <folder>   metres from one picture of the match
  fav.py check      --match <folder>              facts, timings and overlays that would go wrong on screen
  fav.py list       --match <folder> [--format F]    sections with their start times and lengths
  fav.py still      --match <folder> [--format F] --part 3 --at 4.5,9 [--out stills]
  fav.py storyboard --match <folder> [--format F]    PDF: frames of every section with its voice-over text
  fav.py motion     --match <folder> [--format F] --part 3 --from 6 --to 10 [--every 0.2]   one sheet of close-together frames, to judge movement
  fav.py render     --match <folder> [--format F]    finished MP4 (resumes if interrupted), then `package`
  fav.py package    --match <folder> [--format F]    thumbnails, titles, description, hashtags and tags, without rendering again
  fav.py qc         --match <folder> [--format F] [--file video.mp4]   measures the finished MP4: size, length, sound, black or stuck picture
  fav.py page       --match <folder>                 the whole storyboard as a web page: pictures, voice, sound, camera, animation, captions, timing, character sheet
  fav.py thumbnail  --match <folder> [--format F]    only the thumbnail ideas: a 2D reference picture and an image prompt for each, from match.json "thumbnail" or picked automatically
  fav.py chapters   --match <folder>              chapter lines for the YouTube description
  fav.py script     --match <folder> [--format F]    the whole voice-over on one page, with late goals, repeats and the claims to check
  fav.py openings   --match <folder> [--format F]    the first lines to choose from, and what to watch for in each
  fav.py voice      --match <folder>              a free draft voice for every section (--voice bm_george, --only goal1,goal2); --lines prints the text for ElevenLabs
  fav.py retention  --match <folder> [--format F] --file <export.zip>   where viewers left, by section, from YouTube Studio (--length 5:56 if it was cut after the render)

--format is a shape or a platform:
  long   1920x1080  youtube, facebook-video            scenes.py LONG (the default)
  short  1080x1920  shorts, reels, stories, tiktok     short.py SEGS (--short does the same)
  feed   1080x1350  instagram-feed, facebook-feed      short.py SEGS, laid out for 4:5
  square 1080x1080  only in the flat look

Two looks, one set of commands. A match.json with a "scenes" list is in the flat look (Node.js, see flat-style/); any other is in the stadium look.
In the flat look, `still` takes seconds of film and no --part, the storyboard is a JPG, and short.json or feed.json, if present, replaces match.json for that format.
Match commands write to <folder>/out/.
"""
import argparse, glob, hashlib, json, os, shutil, subprocess, sys
import folders  # puts find/, story/, draw/ ... on the path

HERE = os.path.dirname(os.path.abspath(__file__))
CHUNK = 150  # frames per render job
FORMATS = {'long': 'long', 'youtube': 'long', 'facebook-video': 'long',
           'short': 'short', 'shorts': 'short', 'youtube-shorts': 'short', 'reels': 'short', 'instagram': 'short', 'instagram-reels': 'short',
           'facebook': 'short', 'facebook-reels': 'short', 'stories': 'short', 'tiktok': 'short',
           'feed': 'feed', 'instagram-feed': 'feed', 'facebook-feed': 'feed', 'square': 'square'}
FLAT = {'long': ('16:9', ['match']), 'short': ('9:16', ['short', 'match']), 'feed': ('4:5', ['feed', 'short', 'match']), 'square': ('1:1', ['square', 'short', 'match'])}


def mmss(t):
    return f'{int(t // 60)}:{int(t % 60):02d}'


def _still(job):
    from film import Part, sources
    i, at, path, size = job
    img = Part(sources()[i]).image(at).convert('RGB')
    if size:
        img = img.resize(size)
    img.save(path, quality=90)
    return path


def _render(job):
    from film import Part, sources
    from engine import FPS, H, W
    i, a, b, path = job
    if os.path.exists(path):
        return
    part = Part(sources()[i])
    tmp = path + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-threads', '1', tmp], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(part.image(f / FPS - part.va).convert('RGB').tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError(f'ffmpeg failed on {path}')
    os.replace(tmp, path)


def pool(n):
    from multiprocessing import get_context
    return get_context('spawn').Pool(n)


def fingerprint(match):
    """Changes when code or match data changes, so a resumed render never mixes old and new footage."""
    h = hashlib.sha256()
    for root in (HERE, match):
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in ('out', '__pycache__'))
            for f in sorted(files):
                if f.endswith(('.py', '.json', '.jpg', '.png')):
                    with open(os.path.join(dirpath, f), 'rb') as fh:
                        h.update(f.encode() + fh.read())
    return h.hexdigest()[:12]


def node(*argv):
    """Runs the flat look's own renderer."""
    exe = shutil.which('node')
    if not exe:
        sys.exit('The flat look needs Node.js 22 or newer (https://nodejs.org) and Google Chrome.')
    version = subprocess.run([exe, '--version'], capture_output=True, text=True).stdout.strip()
    if int(version.lstrip('v').split('.')[0] or 0) < 22:
        sys.exit(f'The flat look needs Node.js 22 or newer; this is {version}.')
    return subprocess.run([exe, os.path.join(HERE, '..', 'flat-style', 'scripts', 'football.mjs'), *argv]).returncode


def is_flat(match):
    try:
        with open(os.path.join(match, 'match.json'), encoding='utf-8') as fh:
            return isinstance(json.load(fh).get('scenes'), list)
    except FileNotFoundError:
        sys.exit(f'No match.json in {match}. Create a match folder with: fav.py new <folder>')
    except ValueError as e:
        sys.exit(f'{os.path.join(match, "match.json")} is not valid JSON: {e}')


def flat_file(args):
    shape, names = FLAT[args.format]
    return shape, next(f for f in (os.path.join(args.match, n + '.json') for n in names) if os.path.exists(f) or f.endswith('match.json'))


def flat(args, out):
    if args.cmd in ('package', 'script', 'openings', 'retention', 'page'):
        return {'package': flat_package, 'script': cmd_script, 'openings': cmd_openings, 'retention': cmd_retention, 'page': flat_page}[args.cmd](args, out) or 0
    shape, file = flat_file(args)
    more = ['--quality', args.quality] if args.cmd == 'render' else []
    if args.cmd == 'still':
        stills = os.path.abspath(args.out or os.path.join(out, 'stills'))
        os.makedirs(stills, exist_ok=True)
        more = ['--at', args.at, '--stills', stills]
    code = node(args.cmd, file, '--format', shape, '--name', args.format, '--out', out, *more)
    if args.cmd == 'render' and not code:
        save_times(args, out)
        flat_package(args, out)
    if args.cmd == 'check' and code in (0, 2):      # 2: the film is fine but a frame has a problem
        import highlights, openings, readthrough
        film = times(args, out)
        with open(file, encoding='utf-8') as fh:
            seen = highlights.flat(json.load(fh))
        for m in seen + openings.problems(settings(args), openings.spoken(film), args.format) + readthrough.problems(film, args.format == 'long') + copied(args, film):
            print('  warning:', m)
    return code


def flat_package(args, out):
    import package
    ask = argparse.Namespace(**{**vars(args), 'cmd': 'thumbnail'})
    flat(ask, out)
    thumbs = sorted(glob.glob(os.path.join(out, f'thumbnail_{args.format}*.jpg')))
    shape, file = flat_file(args)
    chapters = []
    if args.format == 'long':
        r = subprocess.run([shutil.which('node'), os.path.join(HERE, '..', 'flat-style', 'scripts', 'football.mjs'), 'chapters', file, '--format', shape, '--name', args.format, '--out', out], capture_output=True, text=True, encoding='utf-8')
        chapters = [x for x in r.stdout.splitlines() if x[:2].isdigit()] if not r.returncode else []
    with open(file, encoding='utf-8') as fh:
        package.write(json.load(fh), out, args.called, args.format, chapters, thumbs)
    return 0


def flat_page(args, out):
    """The storyboard page for the flat look: pictures, words, times and beats. Its scenes hold no camera or sounds."""
    import storypage
    from PIL import Image
    folder, made = os.path.join(out, 'page'), []
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(os.path.join(folder, 'img'))
    kinds = [args.format] + (['short'] if args.format == 'long' and any(os.path.isfile(os.path.join(args.match, n + '.json')) for n in FLAT['short'][1] if n != 'match') else [])
    for kind in kinds:
        ask = argparse.Namespace(**{**vars(args), 'format': kind, 'cmd': 'still', 'out': os.path.join(out, 'page_stills')})

        def draw(jobs):
            ask.at = ','.join(str(t) for t, _ in jobs)
            if flat(ask, out):
                sys.exit('the pictures could not be drawn')
            for t, path in jobs:
                with Image.open(os.path.join(ask.out, f'{kind}_{t}.png')) as im:
                    im.convert('RGB').resize(storypage.SIZE[kind], Image.LANCZOS).save(path, quality=90)
        made.append(storypage.flat(times(ask, out), settings(ask), kind, folder, draw))
        shutil.rmtree(ask.out)
    print(storypage.write(settings(args), made[0], made[1] if len(made) > 1 else None, folder, None, None))


def settings(args):
    file = flat_file(args)[1] if is_flat(args.match) else os.path.join(args.match, 'match.json')
    with open(file, encoding='utf-8') as fh:
        return json.load(fh)


def times(args, out):
    """When each section starts and each word is said, in seconds of film."""
    if is_flat(args.match):
        shape, file = flat_file(args)
        r = subprocess.run([shutil.which('node') or sys.exit('The flat look needs Node.js 22 or newer.'), os.path.join(HERE, '..', 'flat-style', 'scripts', 'football.mjs'), 'times', file,
                            '--format', shape, '--name', args.format, '--out', out], capture_output=True, text=True, encoding='utf-8')
        if r.returncode:
            sys.exit(r.stderr or r.stdout)
        return json.loads(r.stdout.splitlines()[-1])
    from film import parts
    import package
    t, sections, words, goals = 0.0, [], [], []
    for p in parts():
        sections.append({'name': p.name, 'title': package.proper(p.chip[0]) if p.chip else 'Intro' if not sections else p.name, 'start': round(t, 2), 'end': round(t + p.frames / 30, 2),
                         'pitch': p.sc.show_players})
        goals += [round(t + p.va + g, 2) for g in p.goals]
        words += [{'t': round(t + p.va + w['start'], 2), 'text': w['text']} for w in p.words if not w['text'].startswith('[')]
        t += p.frames / 30
    return {'total': round(t, 2), 'sections': sections, 'words': words, 'goals': goals}


def save_times(args, out):
    """Kept with the video, so that `retention` months later knows the film as it was uploaded, not as the match folder is by then."""
    with open(os.path.join(out, f'times_{args.format}.json'), 'w', encoding='utf-8') as fh:
        json.dump(times(args, out), fh, ensure_ascii=False)


def copied(args, film):
    """Sentences that are too close to a transcript in research/."""
    import research
    said = ' '.join(w['text'] for w in film['words'])
    return [f'"{ours}" is word for word in {whose}; say it in our own words' for ours, whose in research.borrowed(said, os.path.join(args.match, 'research', 'transcripts'))]


def cmd_script(args, out):
    import readthrough
    os.makedirs(out, exist_ok=True)
    film = times(args, out)
    text = readthrough.page(film, os.path.basename(args.match), args.format == 'long', copied(args, film))
    path = os.path.join(out, f'script_{args.format}.md')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)
    print(text + '\n' + path)


def cmd_openings(args, out):
    import openings
    try:
        said = openings.spoken(times(args, out))
    except (Exception, SystemExit) as e:    # the lines are written before the scenes are, so half-finished scenes are normal here
        said = ''
        print(f'note: the voice-over could not be read yet ({e})')
    openings.report(settings(args), args.format, said)


def cmd_retention(args, out):
    import retention
    kept = os.path.join(out, f'times_{args.format}.json')
    if os.path.exists(kept):
        with open(kept, encoding='utf-8') as fh:
            film = json.load(fh)
    else:
        film = times(args, out)
        print('note: no times from a render in out/, so this uses the match folder as it is now')
    length = None
    if args.length:
        length = sum(float(x) * 60 ** i for i, x in enumerate(reversed(args.length.split(':'))))
        if abs(length - film['total']) > 2:
            print(f"warning: the film was {mmss(film['total'])}, the upload is {mmss(length)}. The sections are stretched to fit, so they are only right if nothing was cut out or added.")
    curve, detail = retention.load(args.file)
    text = retention.write(retention.read(curve, detail, film, length), os.path.basename(args.match))
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f'retention_{args.format}.md')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)
    print(text + '\n' + path)


def cmd_list(args, out):
    from film import parts
    t = 0.0
    for i, p in enumerate(parts()):
        print(f'{i:2d}  {mmss(t):>5}  {p.length:5.1f}s  {p.name:16s} {p.chip[0] if p.chip else ""}')
        t += p.frames / 30
    print(f'total {mmss(t)}')


def cmd_still(args, out):
    folder = args.out or os.path.join(out, 'stills')
    os.makedirs(folder, exist_ok=True)
    jobs = [(args.part, float(t), os.path.join(folder, f'{args.format}_{args.part:02d}_{float(t):05.1f}.jpg'), None)
            for t in args.at.split(',')]
    for j in jobs:
        print(_still(j))


def cmd_motion(args, out):
    """Movement can't be judged from single stills: a slide, a jump or a frozen runner only shows between frames."""
    from PIL import Image, ImageDraw
    from engine import BCB, font
    n = int((args.end - args.start) / args.every + 1e-6) + 1
    if not 2 <= n <= 60:
        sys.exit(f'that is {n} frames; choose --from, --to and --every so that there are 2 to 60')
    size, cols = {'short': (270, 480), 'feed': (300, 375), 'long': (480, 270)}[args.format], 6 if args.format != 'long' else 4
    d = os.path.join(out, 'stills')
    os.makedirs(d, exist_ok=True)
    times = [args.start + k * args.every for k in range(n)]
    with pool(args.jobs) as po:
        shots = po.map(_still, [(args.part, t, os.path.join(d, f'motion_{args.format}{args.part}_{t:.2f}.jpg'), size) for k, t in enumerate(times)])
    sheet = Image.new('RGB', (cols * (size[0] + 6) + 6, -(-n // cols) * (size[1] + 6) + 6), (14, 16, 24))
    for k, (t, shot) in enumerate(zip(times, shots)):
        with Image.open(shot) as im:
            x, y = 6 + k % cols * (size[0] + 6), 6 + k // cols * (size[1] + 6)
            sheet.paste(im, (x, y))
        os.remove(shot)
        ImageDraw.Draw(sheet).text((x + 6, y + size[1] - 6), f'{t:.2f}', font=font(BCB, 26), fill=(255, 214, 0), anchor='ls', stroke_width=3, stroke_fill=(0, 0, 0))
    path = os.path.join(out, f'motion_{args.format}_{args.part:02d}_{args.start:g}-{args.end:g}.jpg')
    sheet.save(path, quality=88)
    print(path)


def cmd_storyboard(args, out):
    import textwrap
    from PIL import Image, ImageDraw
    from config import CFG
    from engine import ANTON, BCB, HOME_COL, font
    from film import parts
    from openings import options
    ps = parts()
    fr = [0.1, 0.3, 0.5, 0.7, 0.9] if args.format != 'long' else [0.12, 0.42, 0.72, 0.93]
    fw, fh, cols = {'short': (300, 533, 5), 'feed': (300, 375, 5), 'long': (800, 450, 2)}[args.format]
    d = os.path.join(out, 'sb_' + args.format)
    os.makedirs(d, exist_ok=True)
    jobs = [(i, -p.va + f * p.length, os.path.join(d, f'{i:02d}_{k}.jpg'), (fw, fh)) for i, p in enumerate(ps) for k, f in enumerate(fr)]
    with pool(args.jobs) as po:
        shots = po.map(_still, jobs, chunksize=len(fr))
    pages, t = [], 0.0
    for i, p in enumerate(ps):
        wide = 95 if args.format != 'long' else 120
        plan = CFG.get('plan', {}).get(p.name)
        lines = (['WHY IT IS HERE:'] + textwrap.wrap(plan['why'], wide) if plan else []) + ['VOICE-OVER:'] + textwrap.wrap(p.text, wide)
        if not i and options(CFG, args.format):
            lines += ['OPENING LINES TO CHOOSE FROM:'] + [x for k, o in enumerate(options(CFG, args.format), 1) for x in textwrap.wrap(f'{k}. {o}', wide)]
        rows = -(-len(fr) // cols)
        pg = Image.new('RGB', (cols * fw + (cols + 1) * 24, 230 + rows * (fh + 24) + 34 * len(lines)), (14, 16, 24))
        dr = ImageDraw.Draw(pg)
        dr.rectangle([0, 0, 14, pg.height], fill=HOME_COL)
        title = p.chip[0] + ('  ·  ' + p.chip[1] if p.chip[1] else '') if p.chip else p.name.upper()
        dr.text((40, 30), f'{i + 1}. {title}', font=font(ANTON, 48), fill=(255, 255, 255))
        dr.text((40, 98), f'{mmss(t)} - {mmss(t + p.length)}   ·   {p.length:.0f}s', font=font(BCB, 30), fill=(255, 214, 0))
        for k in range(len(fr)):
            pg.paste(Image.open(shots[i * len(fr) + k]), (24 + (k % cols) * (fw + 24), 150 + (k // cols) * (fh + 24)))
        y = 160 + rows * (fh + 24)
        for ln in lines:
            dr.text((40, y), ln, font=font(BCB, 28), fill=(255, 214, 0) if ln in ('VOICE-OVER:', 'WHY IT IS HERE:', 'OPENING LINES TO CHOOSE FROM:') else (225, 228, 235)); y += 34
        pages.append(pg); t += p.length
    path = os.path.join(out, f'storyboard_{args.format}.pdf')
    pages[0].save(path, save_all=True, append_images=pages[1:], resolution=100)
    print(path, 'total', mmss(t))


def cmd_page(args, out):
    """The storyboard to approve, as a web page. With short.py in the folder, the Short is on it too."""
    import storypage
    from config import CFG
    from film import parts
    folder = os.path.join(out, 'page')
    if not args.half:
        shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(os.path.join(folder, 'img'), exist_ok=True)

    def draw(jobs):
        with pool(args.jobs) as po:
            po.map(_still, jobs, chunksize=2)
    data = storypage.stadium(args.format, folder, draw)
    src = storypage.sound(parts(), folder, 'sound' + ('_short' if args.half else ''))
    if args.half:   # the Short, made in a process of its own because the shape is set when the engine loads
        with open(os.path.join(out, 'page_half.json'), 'w', encoding='utf-8') as fh:
            json.dump(dict(data=data, src=src), fh)
        return
    short, short_src, half = None, None, os.path.join(out, 'page_half.json')
    if args.format == 'long' and os.path.isfile(os.path.join(args.match, 'short.py')):
        code = subprocess.run([sys.executable, os.path.abspath(__file__), 'page', '--match', args.match, '--format', 'short', '--jobs', str(args.jobs), '--half']).returncode
        if code:
            sys.exit('the Short could not be drawn')
        with open(half, encoding='utf-8') as fh:
            h = json.load(fh)
        os.remove(half)
        short, short_src = h['data'], h['src']
    print(storypage.write(CFG, data, short, folder, src, short_src))


def cmd_render(args, out):
    from film import parts
    import mix
    ps = parts()
    kind = args.format
    seg = os.path.join(out, f'{kind}_{fingerprint(args.match)}')
    os.makedirs(seg, exist_ok=True)
    jobs = [(i, a, min(p.frames, a + CHUNK), os.path.join(seg, f'{i:02d}_{a:05d}.mp4')) for i, p in enumerate(ps) for a in range(0, p.frames, CHUNK)]
    todo = sum(not os.path.exists(j[3]) for j in jobs)
    print(f'{mmss(sum(p.frames for p in ps) / 30)} of video, {todo}/{len(jobs)} chunks to render', flush=True)
    with pool(args.jobs) as po:
        for n, _ in enumerate(po.imap_unordered(_render, jobs), 1):
            if n % 10 == 0 or n == len(jobs):
                print(f'{n}/{len(jobs)}', flush=True)
    lst = os.path.join(seg, 'concat.txt')
    with open(lst, 'w') as fh:
        fh.writelines(f"file '{os.path.basename(j[3])}'\n" for j in jobs)
    video, wav, final = os.path.join(seg, 'video.mp4'), os.path.join(seg, 'mix.wav'), os.path.join(out, f'{kind}.mp4')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', video], check=True)
    audible = mix.build(ps, wav)
    norm = ['-af', 'loudnorm=I=-14:TP=-1.5:LRA=11'] if audible else []
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', video, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', *norm,
                    '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', final], check=True)
    import qc
    bad = qc.report(final, kind, sum(p.frames for p in ps) / 30)
    save_times(args, out)
    cmd_package(args, out)
    return bad


def cmd_qc(args, out):
    import qc
    planned = None
    if not args.file and not is_flat(args.match):
        from film import parts
        planned = sum(p.frames for p in parts()) / 30
    sys.exit(qc.report(args.file or os.path.join(out, args.format + '.mp4'), args.format, planned))


def cmd_thumbnail(args, out):
    """For every idea a 2D reference picture and, next to it, the prompt that turns it into the finished thumbnail."""
    import thumbnail
    made, paths = thumbnail.make(args.format, out), []
    for old in glob.glob(os.path.join(out, f'thumbnail_{args.format}*.jpg')) + glob.glob(os.path.join(out, f'thumbnail_{args.format}*_prompt.txt')):
        os.remove(old)
    for i, (img, prompt) in enumerate(made, 1):
        base = os.path.join(out, f'thumbnail_{args.format}{"" if len(made) == 1 else f"_{i}"}')
        for q in (95, 90, 85, 75):
            img.save(base + '.jpg', quality=q)
            if os.path.getsize(base + '.jpg') < 2_000_000:  # the strictest upload limit
                break
        with open(base + '_prompt.txt', 'w', encoding='utf-8') as fh:
            fh.write(prompt + '\n')
        print(base + '.jpg')
        paths.append(base + '.jpg')
    return paths


def chapter_lines():
    """YouTube wants the first at 0:00, at least three, each 10 seconds or longer."""
    from film import parts
    import package
    t, rows = 0.0, []
    for p in parts():
        title = package.proper(p.chip[0]) if p.chip else 'Intro' if not rows else p.name
        if not rows or t - rows[-1][0] >= 10:
            rows.append((t, title))
        t += p.frames / 30
    if len(rows) > 1 and t - rows[-1][0] < 10:
        rows.pop()
    return [f'{int(a // 60):02d}:{int(a % 60):02d} {b}' for a, b in rows] if len(rows) > 2 else []


def cmd_chapters(args, out):
    print('\n'.join(chapter_lines()) or sys.exit('fewer than three chapters of 10 seconds: leave them out'))


def cmd_package(args, out):
    """Thumbnails and posting text. Runs after every render, so a finished video is ready to post."""
    import package
    from config import CFG
    try:
        thumbs = cmd_thumbnail(args, out)
    except SystemExit as e:   # the video is fine without it: say what is missing and still write the text
        print(f'no thumbnail: {e}')
        thumbs = []
    package.write(CFG, out, args.called, args.format, chapter_lines() if args.format == 'long' else [], thumbs)


def cmd_voice(args, out):
    import voice
    from config import AUDIO, CFG
    if args.lines:
        text = voice.lines(CFG)
        for name, line in text:
            print(f'## {name}\n{line}\n')
        return print(f'{sum(len(line) for _, line in text):,} characters')
    if args.names:
        for name, text in CFG['narration'].items():
            path = os.path.join(AUDIO, name + '.words.json')
            if os.path.isfile(path):
                with open(path, encoding='utf-8') as fh:
                    words = voice.as_written(json.load(fh), text, CFG.get('say', {}))
                with open(path, 'w', encoding='utf-8') as fh:
                    json.dump(words, fh, ensure_ascii=False)
                print(f'{name}: {len(words)} words, {words[-1]["end"]:.1f}s')
        return
    if args.pause:
        done = [(name, voice.breathe(AUDIO, name, args.pause)) for name in CFG['narration'] if os.path.isfile(os.path.join(AUDIO, name + '.words.json'))]
        return print('\n'.join(f'{name}: {s:.1f}s' for name, s in done) + f'\n{sum(s for _, s in done) / 60:.1f} min')
    voice.run(CFG, AUDIO, args.voice, args.speed, [n for n in args.only.split(',') if n])


def cmd_check(args, out):
    import check, openings, readthrough
    film = times(args, out)
    sys.exit(check.run(openings.problems(settings(args), openings.spoken(film), args.format) + readthrough.problems(film, args.format == 'long') + copied(args, film)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    n = sub.add_parser('new'); n.add_argument('folder'); n.add_argument('--style', choices=['stadium', 'flat'], default='stadium')
    r = sub.add_parser('reference')
    r.add_argument('source', help='YouTube link (needs yt-dlp) or a video file')
    r.add_argument('--out', required=True)
    r.add_argument('--every', type=float, help='seconds between frames; default gives about 120 frames')
    r.add_argument('--from', dest='start', type=float, default=0.0, help='seconds')
    r.add_argument('--to', dest='end', type=float, help='seconds')
    s = sub.add_parser('research')
    s.add_argument('teams', help='"Arsenal vs Manchester United"; a score in the middle is fine')
    s.add_argument('--out', required=True, help='usually <match>/research')
    s.add_argument('--date', help='day of the match, 2026-12-20: keeps earlier meetings out')
    s.add_argument('--videos', type=int, default=6, help='how many transcripts to get')
    s.add_argument('--photos', default='', help='people and places to find free photos of, comma-separated')
    d = sub.add_parser('data')
    d.add_argument('--match', required=True)
    d.add_argument('--file', help='SkillCorner dynamic events (.csv) or StatsBomb events (.json)')
    d.add_argument('--about', help="the provider's match file with the line-ups (SkillCorner)")
    d.add_argument('--frames', help='SkillCorner tracking (.jsonl): real positions of a short piece, with --from and --to')
    d.add_argument('--from', dest='start', help='match clock, such as 63:38')
    d.add_argument('--to', dest='end')
    d.add_argument('--half', type=int, choices=[1, 2, 3, 4], help='only needed in stoppage time of the first half')
    q = sub.add_parser('positions')
    q.add_argument('--picture', required=True, help='one frame of the match')
    q.add_argument('--points', required=True, help='JSON with the pixels of pitch points and of the players\' feet; see references/data.md')
    q.add_argument('--out', required=True)
    t = sub.add_parser('topics')
    t.add_argument('source', nargs='+', help='YouTube channel links or @names, or a JSON file with channel, title and views of each video')
    t.add_argument('--out', required=True)
    t.add_argument('--last', type=int, default=40, help='how many of the newest videos to read per channel')
    t.add_argument('--min', type=float, default=2.0, help='show videos with at least this many times the usual views')
    t.add_argument('--shorts', action='store_true', help='the Shorts of the channels in place of the long videos')
    for name in ('check', 'list', 'still', 'motion', 'storyboard', 'render', 'qc', 'thumbnail', 'chapters', 'package', 'script', 'openings', 'retention', 'voice', 'page'):
        p = sub.add_parser(name)
        p.add_argument('--match', required=True)
        p.add_argument('--format', choices=sorted(FORMATS), default='long', metavar='F')
        p.add_argument('--short', dest='format', action='store_const', const='short')
        p.add_argument('--jobs', type=int, default=os.cpu_count())
        if name == 'still':
            p.add_argument('--part', type=int, help='section number from `list`; not used in the flat look')
            p.add_argument('--at', required=True, help='seconds into the section (flat look: into the film), comma-separated')
            p.add_argument('--out')
        if name == 'motion':
            p.add_argument('--part', type=int, required=True, help='section number from `list`')
            p.add_argument('--from', dest='start', type=float, required=True, help='seconds into the section')
            p.add_argument('--to', dest='end', type=float, required=True)
            p.add_argument('--every', type=float, default=0.2)
        if name == 'retention':
            p.add_argument('--file', required=True, help='the audience retention download: the zip, its folder, or All.csv')
            p.add_argument('--length', help='length of the uploaded video, such as 9:58, if it differs from the render')
        if name == 'voice':
            p.add_argument('--voice', help='another Kokoro voice, such as bm_fable or am_michael')
            p.add_argument('--speed', type=float, default=1.0)
            p.add_argument('--only', default='', help='sections to record, comma-separated')
            p.add_argument('--names', action='store_true', help='after recording with --lines: put the normal spelling back into audio/*.words.json')
            p.add_argument('--pause', type=float, help='make the silence between sentences this many seconds, such as 0.6; the untouched takes stay in audio/takes/')
            p.add_argument('--lines', action='store_true', help='print the text for ElevenLabs, names in IPA; records nothing')
        if name == 'page':
            p.add_argument('--half', action='store_true', help=argparse.SUPPRESS)
        if name == 'qc':
            p.add_argument('--file', help='another video file than the one in out/')
        if name == 'render':
            p.add_argument('--quality', choices=['draft', 'looks', 'delivery'], default='looks', help='flat look only')
    args = ap.parse_args()
    if args.cmd == 'reference':
        import reference
        return reference.run(args.source, args.out, args.every, args.start, args.end)
    if args.cmd == 'research':
        import research
        return research.run(args.teams, args.out, args.date, None, args.videos, [n.strip() for n in args.photos.split(',') if n.strip()])
    if args.cmd == 'data':
        import matchdata
        return matchdata.run(os.path.abspath(args.match), args.file, args.about, args.frames, args.start, args.end, args.half)
    if args.cmd == 'positions':
        import positions
        return positions.run(args.picture, args.points, args.out)
    if args.cmd == 'topics':
        import topics
        return topics.run(args.source, args.out, args.last, args.min, args.shorts)
    if args.cmd == 'new':
        if os.path.exists(args.folder):
            sys.exit(f'{args.folder} already exists')
        if args.style == 'flat':
            sys.exit(node('new', args.folder))
        shutil.copytree(os.path.join(HERE, '..', 'assets', 'match-template'), args.folder)
        print(f'Created {args.folder}: edit match.json, then breakdown.py, scenes.py and short.py')
        return
    args.match = os.path.abspath(args.match)
    out = os.path.join(args.match, 'out')
    # Read by config.py and the engine at import time, and inherited by the worker processes.
    os.environ['FAV_MATCH'] = args.match
    args.called, args.format = args.format, FORMATS[args.format]   # the platform decides the text, the shape the picture
    if args.cmd == 'motion' and is_flat(args.match):
        sys.exit('In the flat look, render a draft and use: fav.py reference <the mp4> --out <folder> --every 0.2 --from 6 --to 10')
    if args.cmd != 'qc' and is_flat(args.match):
        sys.exit(flat(args, out))
    if args.format == 'square' and not is_flat(args.match):
        sys.exit('Square is only in the flat look. Use instagram-feed: 4:5 shows larger on a phone.')
    if args.cmd == 'still' and args.part is None:
        sys.exit('--part is missing: the section number that `list` shows')
    os.environ['VERT'] = '0' if args.format == 'long' else '1'
    os.environ['FEED'] = '1' if args.format == 'feed' else '0'
    os.environ.setdefault('VZOOM', '0.56')
    paths = folders.ALL + [args.match]
    sys.path[:0] = paths
    os.environ['PYTHONPATH'] = os.pathsep.join(paths + [os.environ.get('PYTHONPATH', '')]).rstrip(os.pathsep)
    os.makedirs(out, exist_ok=True)
    globals()['cmd_' + args.cmd](args, out)


if __name__ == '__main__':
    main()
