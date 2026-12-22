"""Turn a reference video into timestamped contact sheets that Claude can look at."""
import json, os, re, subprocess, sys

COLS, SHEET = 4, 16  # frames per row and per sheet
INSTALL = 'python -m pip install -U "yt-dlp[default,deno]"'


def stamp(t):
    return f'{int(t // 60)}:{t % 60:04.1f}'


def download(url, folder):
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        sys.exit(f'yt-dlp is not installed. Run: {INSTALL}')
    cmd = [sys.executable, '-m', 'yt_dlp', '--no-playlist', '--js-runtimes', 'node', '-S', 'res:720,vcodec:h264', '--merge-output-format', 'mp4',
           '--write-info-json', '--force-overwrites', '-o', os.path.join(folder, 'source.%(ext)s'), '--', url]
    if subprocess.run(cmd).returncode:
        sys.exit('\nThe download failed. If the message above says "confirm you\'re not a bot" or 403, this machine is probably a cloud server that YouTube blocks:\n'
                 f'run this on your own computer instead. Otherwise update yt-dlp first: {INSTALL}\n'
                 'You can also pass a video file you already have in place of the link.')
    found = [f for f in os.listdir(folder) if f.startswith('source.') and f.endswith(('.mp4', '.mkv', '.webm'))]
    if not found:
        sys.exit('The download finished without a video file.')
    return os.path.join(folder, found[0])


def probe(path):
    p = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height:format=duration', '-of', 'json', path],
                       capture_output=True, text=True)
    if p.returncode or not json.loads(p.stdout).get('streams'):
        sys.exit(f'{path} is not a video ffmpeg can read. {p.stderr.strip()}')
    d = json.loads(p.stdout)
    return d['streams'][0]['width'], d['streams'][0]['height'], float(d['format']['duration'])


def cuts(path):
    """Times of hard cuts, measured on a small copy of the picture."""
    p = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-an', '-vf', "scale=320:-2,select='gt(scene,0.3)',showinfo", '-f', 'null', '-'],
                       capture_output=True, text=True)
    return [float(x) for x in re.findall(r'pts_time:([\d.]+)', p.stderr)]


def sheets(path, folder, start, end, every, vertical):
    from PIL import Image, ImageDraw, ImageFont
    fw, fh = (270, 480) if vertical else (480, 270)
    raw = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(start), '-t', str(end - start), '-i', path, '-an', '-vf',
                            f'fps=1/{every}:round=up:start_time=0,scale={fw}:{fh}:force_original_aspect_ratio=decrease,pad={fw}:{fh}:-1:-1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                           stdout=subprocess.PIPE)
    fnt = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts', 'BarlowCondensed-Bold.ttf'), 28)
    out, page, n = [], None, 0

    def save():
        rows = -(-((n - 1) % SHEET + 1) // COLS)
        name = os.path.join(folder, f'sheet_{len(out) + 1:02d}_{stamp(start + (n - 1) // SHEET * SHEET * every).replace(":", "m")}s.jpg')
        page.crop((0, 0, page.width, rows * (fh + 8))).save(name, quality=85)
        out.append(name)

    while len(buf := raw.stdout.read(fw * fh * 3)) == fw * fh * 3:
        k = n % SHEET
        if k == 0:
            page = Image.new('RGB', (COLS * (fw + 8), SHEET // COLS * (fh + 8)), (14, 16, 24))
        x, y = k % COLS * (fw + 8), k // COLS * (fh + 8)
        page.paste(Image.frombytes('RGB', (fw, fh), buf), (x, y))
        d = ImageDraw.Draw(page)
        label = stamp(start + n * every)
        d.rectangle([x, y, x + d.textlength(label, font=fnt) + 14, y + 34], fill=(0, 0, 0))
        d.text((x + 7, y + 1), label, font=fnt, fill=(255, 214, 0))
        n += 1
        if n % SHEET == 0:
            save()
    if n % SHEET:
        save()
    if raw.wait() or not n:
        sys.exit('ffmpeg could not read frames from that part of the video.')
    return out, n


def run(source, folder, every=None, start=0.0, end=None):
    is_url = source.startswith(('http://', 'https://'))
    if not is_url and not os.path.isfile(source):
        sys.exit(f'{source} is neither a link nor a file')
    os.makedirs(folder, exist_ok=True)
    path = download(source, folder) if is_url else source
    w, h, dur = probe(path)
    end = min(end or dur, dur)
    if not 0 <= start < end:
        sys.exit(f'--from must be before --to and inside the video ({stamp(dur)})')
    every = every or max(0.5, round((end - start) / 120, 1))
    if every <= 0:
        sys.exit('--every must be above 0')
    files, n = sheets(path, folder, start, end, every, h > w)
    c = [t for t in cuts(path) if start <= t <= end]
    info = {}
    if is_url and os.path.exists(os.path.join(folder, 'source.info.json')):
        with open(os.path.join(folder, 'source.info.json'), encoding='utf-8') as fh:
            info = json.load(fh)
    lines = [f"title:    {info.get('title', os.path.basename(source))}", f"channel:  {info.get('channel', '-')}", f'source:   {source}',
             f'picture:  {w}x{h}, {stamp(dur)} long', f'frames:   {n}, one every {every}s from {stamp(start)} to {stamp(end)}',
             f'cuts:     {len(c)}, average shot {(end - start) / (len(c) + 1):.1f}s', 'cut times: ' + ' '.join(stamp(t) for t in c)]
    lines += [f"chapter:  {stamp(x['start_time'])} {x['title']}" for x in info.get('chapters') or []]
    with open(os.path.join(folder, 'summary.txt'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')
    print('\n'.join(lines), *files, sep='\n')
    if is_url:
        print(f'video kept at {path}: pass it instead of the link to look closer with --from, --to and --every')
