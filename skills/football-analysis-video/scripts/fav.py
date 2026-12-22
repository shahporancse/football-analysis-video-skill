#!/usr/bin/env python3
"""Football analysis video builder.

  fav.py new <folder>                             start a match folder from the template
  fav.py reference <link or file> --out <folder>  sheets of frames from a video to learn from (--every, --from, --to)
  fav.py check      --match <folder>              facts, timings and overlays that would go wrong on screen
  fav.py list       --match <folder> [--short]    sections with their start times and lengths
  fav.py still      --match <folder> [--short] --part 3 --at 4.5,9 [--out stills]
  fav.py storyboard --match <folder> [--short]    PDF: frames of every section with its voice-over text
  fav.py render     --match <folder> [--short]    finished MP4 (resumes if interrupted)

--short switches from the 16:9 long video (scenes.py LONG) to the 9:16 Short (short.py SEGS).
Match commands write to <folder>/out/.
"""
import argparse, hashlib, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHUNK = 150  # frames per render job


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
    jobs = [(args.part, float(t), os.path.join(folder, f'{"short" if args.short else "long"}_{args.part:02d}_{float(t):05.1f}.jpg'), None)
            for t in args.at.split(',')]
    for j in jobs:
        print(_still(j))


def cmd_storyboard(args, out):
    import textwrap
    from PIL import Image, ImageDraw
    from engine import ANTON, BCB, HOME_COL, font
    from film import parts
    ps = parts()
    fr = [0.1, 0.3, 0.5, 0.7, 0.9] if args.short else [0.12, 0.42, 0.72, 0.93]
    fw, fh, cols = (300, 533, 5) if args.short else (800, 450, 2)
    d = os.path.join(out, 'sb_short' if args.short else 'sb_long')
    os.makedirs(d, exist_ok=True)
    jobs = [(i, -p.va + f * p.length, os.path.join(d, f'{i:02d}_{k}.jpg'), (fw, fh)) for i, p in enumerate(ps) for k, f in enumerate(fr)]
    with pool(args.jobs) as po:
        shots = po.map(_still, jobs, chunksize=len(fr))
    pages, t = [], 0.0
    for i, p in enumerate(ps):
        lines = textwrap.wrap(p.text, 95 if args.short else 120)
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
        for ln in ['VOICE-OVER:'] + lines:
            dr.text((40, y), ln, font=font(BCB, 28), fill=(255, 214, 0) if ln == 'VOICE-OVER:' else (225, 228, 235)); y += 34
        pages.append(pg); t += p.length
    path = os.path.join(out, f'storyboard_{"short" if args.short else "long"}.pdf')
    pages[0].save(path, save_all=True, append_images=pages[1:], resolution=100)
    print(path, 'total', mmss(t))


def cmd_render(args, out):
    from film import parts
    import mix
    ps = parts()
    kind = 'short' if args.short else 'long'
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
    print(final)


def cmd_check(args, out):
    import check
    sys.exit(check.run())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    n = sub.add_parser('new'); n.add_argument('folder')
    r = sub.add_parser('reference')
    r.add_argument('source', help='YouTube link (needs yt-dlp) or a video file')
    r.add_argument('--out', required=True)
    r.add_argument('--every', type=float, help='seconds between frames; default gives about 120 frames')
    r.add_argument('--from', dest='start', type=float, default=0.0, help='seconds')
    r.add_argument('--to', dest='end', type=float, help='seconds')
    for name in ('check', 'list', 'still', 'storyboard', 'render'):
        p = sub.add_parser(name)
        p.add_argument('--match', required=True)
        p.add_argument('--short', action='store_true')
        p.add_argument('--jobs', type=int, default=os.cpu_count())
        if name == 'still':
            p.add_argument('--part', type=int, required=True)
            p.add_argument('--at', required=True, help='narration seconds, comma-separated')
            p.add_argument('--out')
    args = ap.parse_args()
    if args.cmd == 'reference':
        import reference
        return reference.run(args.source, args.out, args.every, args.start, args.end)
    if args.cmd == 'new':
        if os.path.exists(args.folder):
            sys.exit(f'{args.folder} already exists')
        shutil.copytree(os.path.join(HERE, '..', 'assets', 'match-template'), args.folder)
        print(f'Created {args.folder}: edit match.json, then breakdown.py, scenes.py and short.py')
        return
    args.match = os.path.abspath(args.match)
    # Read by config.py and the engine at import time, and inherited by the worker processes.
    os.environ['FAV_MATCH'] = args.match
    os.environ['VERT'] = '1' if args.short else '0'
    os.environ.setdefault('VZOOM', '0.56')
    paths = [HERE, args.match]
    sys.path[:0] = paths
    os.environ['PYTHONPATH'] = os.pathsep.join(paths + [os.environ.get('PYTHONPATH', '')]).rstrip(os.pathsep)
    out = os.path.join(args.match, 'out')
    os.makedirs(out, exist_ok=True)
    globals()['cmd_' + args.cmd](args, out)


if __name__ == '__main__':
    main()
