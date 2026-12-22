#!/usr/bin/env python3
"""Football analysis video builder.

  fav.py new <folder> [--style stadium|flat]      start a match folder from the template of that look
  fav.py reference <link or file> --out <folder>  sheets of frames from a video to learn from (--every, --from, --to)
  fav.py check      --match <folder>              facts, timings and overlays that would go wrong on screen
  fav.py list       --match <folder> [--format F]    sections with their start times and lengths
  fav.py still      --match <folder> [--format F] --part 3 --at 4.5,9 [--out stills]
  fav.py storyboard --match <folder> [--format F]    PDF: frames of every section with its voice-over text
  fav.py motion     --match <folder> [--format F] --part 3 --from 6 --to 10 [--every 0.2]   one sheet of close-together frames, to judge movement
  fav.py render     --match <folder> [--format F]    finished MP4 (resumes if interrupted), then `package`
  fav.py package    --match <folder> [--format F]    thumbnails, titles, description, hashtags and tags, without rendering again
  fav.py qc         --match <folder> [--format F] [--file video.mp4]   measures the finished MP4: size, length, sound, black or stuck picture
  fav.py thumbnail  --match <folder> [--format F]    only the thumbnails or covers, from match.json "thumbnail" or picked automatically
  fav.py chapters   --match <folder>              chapter lines for the YouTube description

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


def flat(args, out):
    if args.cmd == 'package':
        return flat_package(args, out)
    shape, names = FLAT[args.format]
    file = next(f for f in (os.path.join(args.match, n + '.json') for n in names) if os.path.exists(f) or f.endswith('match.json'))
    more = ['--quality', args.quality] if args.cmd == 'render' else []
    if args.cmd == 'still':
        stills = os.path.abspath(args.out or os.path.join(out, 'stills'))
        os.makedirs(stills, exist_ok=True)
        more = ['--at', args.at, '--stills', stills]
    code = node(args.cmd, file, '--format', shape, '--name', args.format, '--out', out, *more)
    if args.cmd == 'render' and not code:
        flat_package(args, out)
    return code


def flat_package(args, out):
    import package
    ask = argparse.Namespace(**{**vars(args), 'cmd': 'thumbnail'})
    flat(ask, out)
    thumbs = sorted(glob.glob(os.path.join(out, f'thumbnail_{args.format}*.jpg')))
    shape, names = FLAT[args.format]
    file = next(f for f in (os.path.join(args.match, n + '.json') for n in names) if os.path.exists(f))
    chapters = []
    if args.format == 'long':
        r = subprocess.run([shutil.which('node'), os.path.join(HERE, '..', 'flat-style', 'scripts', 'football.mjs'), 'chapters', file, '--format', shape, '--name', args.format, '--out', out], capture_output=True, text=True, encoding='utf-8')
        chapters = [x for x in r.stdout.splitlines() if x[:2].isdigit()] if not r.returncode else []
    with open(file, encoding='utf-8') as fh:
        package.write(json.load(fh), out, args.called, args.format, chapters, thumbs)
    return 0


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
        shots = po.map(_still, [(args.part, t, os.path.join(d, f'motion_{args.format}{args.part}_{k:02d}.jpg'), size) for k, t in enumerate(times)])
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
            dr.text((40, y), ln, font=font(BCB, 28), fill=(255, 214, 0) if ln in ('VOICE-OVER:', 'WHY IT IS HERE:') else (225, 228, 235)); y += 34
        pages.append(pg); t += p.length
    path = os.path.join(out, f'storyboard_{args.format}.pdf')
    pages[0].save(path, save_all=True, append_images=pages[1:], resolution=100)
    print(path, 'total', mmss(t))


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
    import thumbnail
    imgs, paths = thumbnail.make(args.format), []
    for old in glob.glob(os.path.join(out, f'thumbnail_{args.format}*.jpg')):
        os.remove(old)
    for i, img in enumerate(imgs, 1):
        path = os.path.join(out, f'thumbnail_{args.format}{"" if len(imgs) == 1 else f"_{i}"}.jpg')
        for q in (95, 90, 85, 75):
            img.save(path, quality=q)
            if os.path.getsize(path) < 2_000_000:  # the strictest upload limit
                break
        print(path)
        paths.append(path)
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


def cmd_check(args, out):
    import check
    sys.exit(check.run())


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
    for name in ('check', 'list', 'still', 'motion', 'storyboard', 'render', 'qc', 'thumbnail', 'chapters', 'package'):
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
        if name == 'qc':
            p.add_argument('--file', help='another video file than the one in out/')
        if name == 'render':
            p.add_argument('--quality', choices=['draft', 'looks', 'delivery'], default='looks', help='flat look only')
    args = ap.parse_args()
    if args.cmd == 'reference':
        import reference
        return reference.run(args.source, args.out, args.every, args.start, args.end)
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
    paths = [HERE, args.match]
    sys.path[:0] = paths
    os.environ['PYTHONPATH'] = os.pathsep.join(paths + [os.environ.get('PYTHONPATH', '')]).rstrip(os.pathsep)
    os.makedirs(out, exist_ok=True)
    globals()['cmd_' + args.cmd](args, out)


if __name__ == '__main__':
    main()
