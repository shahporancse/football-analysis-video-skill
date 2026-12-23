"""Where viewers leave, by section: the audience retention export from YouTube Studio laid over the film we made.

Studio gives 100 points per video, each one hundredth of its length, so a moment is known to within a few seconds, not to the frame.
"""
import csv, io, os, re, statistics, zipfile


def _files(path):
    """The CSV files of the export: a zip, the unzipped folder, or one of the files."""
    if os.path.isdir(path):
        found = {f: open(os.path.join(path, f), 'rb').read() for f in sorted(os.listdir(path)) if f.lower().endswith('.csv')}
    elif zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            found = {os.path.basename(n): z.read(n) for n in z.namelist() if n.lower().endswith('.csv')}
    else:
        with open(path, 'rb') as fh:
            found = {os.path.basename(path): fh.read()}
    return {k: list(csv.reader(io.StringIO(v.decode('utf-8-sig', 'replace')))) for k, v in found.items()}


def _number(s):
    """98.5, "98,5", 98.5 % and 1,234 all occur, depending on the language of the account."""
    s = re.sub(r'[%\s\u00a0\u202f]', '', s)
    s = s.replace(',', '') if '.' in s or re.fullmatch(r'\d{1,3}(,\d{3})+', s) else s.replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return None


def _table(rows, columns):
    """position -> values, for a file with exactly this many columns of numbers. Goes by shape: the headings are translated."""
    out = {}
    for r in rows[1:]:
        v = [_number(c) for c in r]
        if len(v) == columns and None not in v:
            out[v[0]] = v[1:]
    return out if len(out) >= 20 else {}


def load(path):
    files = _files(path)
    order = sorted(files, key=lambda f: f != 'All.csv')
    curve = next((t for f in order for t in [_table(files[f], 2)] if t), None) or next((t for f in order for t in [_table(files[f], 3)] if t), None)
    if not curve:
        raise SystemExit(f'{path} has no audience retention in it. In YouTube Studio: the video > Analytics > Advanced mode > report "Audience retention" > download > CSV.')
    pos = sorted(curve)
    if pos[-1] > 100:
        raise SystemExit('the first column should be the position in the video in percent, from 0 to 99')
    detail = next((t for f in files for t in [_table(files[f], 4)] if t), {})
    return [curve[p][0] for p in pos], [detail.get(p) for p in pos]


def clock(t):
    return f'{int(t // 60)}:{int(t % 60):02d}'


def read(curve, detail, times, length=None):
    """Everything the report says, as data."""
    total, n = length or times['total'], len(curve)
    step, scale = total / n, total / times['total']
    sections = [{**s, 'start': s['start'] * scale, 'end': s['end'] * scale} for s in times['sections']]

    def at(t):      # each point stands for the middle of its window
        x = min(max(t / step - 0.5, 0), n - 1)
        i = min(int(x), n - 2)
        return curve[i] + (curve[i + 1] - curve[i]) * (x - i)

    def where(t):
        return next((s for s in sections if s['start'] <= t < s['end']), sections[-1])

    early = 30 if total > 180 else 5
    end = min(sections[-1]['start'], total - 10) if len(sections) > 1 else total - 10    # the end card always empties the room
    rows = []
    for s in sections:
        a, b, long = at(s['start']), at(s['end']), s['end'] - s['start']
        rows.append({**s, 'in': a, 'out': b, 'per_minute': (a - b) / long * 60, 'short': long < 2 * step})
    falls = [0.0] + [curve[i - 1] - curve[i] for i in range(1, n)]
    middle = [i for i in range(1, n) if early <= i * step < end]
    normal = statistics.median(falls[i] for i in middle) if middle else 0
    drops = []
    for i in middle:    # sudden means against the minute around it; a section that bleeds slowly shows in the table
        around = statistics.median(falls[j] for j in range(max(1, i - 6), min(n, i + 7)) if j != i)
        if falls[i] < max(1.0, 2.5 * around):
            continue
        if drops and drops[-1]['last'] == i - 1:
            drops[-1].update(last=i, lost=drops[-1]['lost'] + falls[i])
        else:
            drops.append({'first': i, 'last': i, 'lost': falls[i]})
    for d in drops:
        a, b = d['first'] * step, (d['last'] + 1) * step
        d.update(start=a, end=b, section=where((a + b) / 2), said=' '.join(w['text'] for w in times['words'] if a - 2 <= w['t'] * scale <= b))
        seen = [x for x in detail[d['first'] - 1:d['last'] + 1] if x and x[2]]
        if seen:        # started, stopped, seen
            left = 100 * sum(x[1] for x in seen) / seen[0][2]
            d['why'] = 'left' if left >= 0.5 * 100 * d['lost'] / max(curve[d['first'] - 1], 1) else 'skipped'
    return {'total': total, 'step': step, 'early': early, 'still': at(early), 'first': curve[0], 'rows': rows, 'normal': normal * 60 / step, 'end_card': end,
            'drops': sorted(drops, key=lambda d: -d['lost'])[:5],
            'again': [(i * step, where((i + 0.5) * step), -falls[i]) for i in middle if falls[i] <= -1.0][:5],
            'viewers': detail[0][2] if detail and detail[0] else None}


def write(r, title):
    out = [f'# Where viewers leave: {title}', '',
           f"**{r['still']:.0f}% are still watching after {r['early']} seconds.** " + ('YouTube calls this the intro. ' if r['early'] == 30 else '')
           + 'Compare it with your own last videos, not with a rule from the internet.', '',
           '| Starts | Section | Watching at start | At the end | Lost per minute |', '|---|---|---|---|---|']
    judged = [s for s in r['rows'] if not s['short'] and s['start'] >= r['early'] and s['start'] < r['end_card']]
    worst = sorted(judged, key=lambda s: -s['per_minute'])[:2]
    for s in r['rows']:
        mark = ' **<- loses people fastest**' if s in worst[:1] and s['per_minute'] > 1.3 * max(r['normal'], 0.1) else ''
        rate = 'too short to say' if s['short'] else f"gained {-s['per_minute']:.1f}" if s['per_minute'] < 0 else f"{s['per_minute']:.1f}{mark}"
        out.append(f"| {clock(s['start'])} | {s['title']} | {s['in']:.0f}% | {s['out']:.0f}% | {rate} |")
    out += ['', f"A normal minute of this video loses {r['normal']:.1f}. The opening and the end card always lose more than the rest, so they aren't compared with it.", '', '## Sudden drops', '']
    for d in r['drops']:
        why = {'left': ' Most of them closed the video.', 'skipped': ' Most of them jumped ahead: they wanted what comes next.'}.get(d.get('why'), '')
        out.append(f"- **{clock(d['start'])} to {clock(d['end'])}, {d['section']['title']}**: lost {d['lost']:.1f}.{why}" + (f' The voice said: "{d["said"]}"' if d['said'] else ''))
    if not r['drops']:
        out.append('None. People leave evenly, so no single moment is to blame.')
    if r['again']:
        out += ['', '## Watched again, or jumped to', ''] + [f"- {clock(t)}, {s['title']}: up {x:.1f}" for t, s, x in r['again']]
    out += ['', f"Each point covers {r['step']:.1f} seconds, so a drop can sit about {max(1, round(1.5 * r['step']))} s to either side."]
    if r['viewers'] is not None and r['viewers'] < 300:
        out.append(f"Only about {r['viewers']:.0f} views so far: treat this as a hint and look again later.")
    return '\n'.join(out) + '\n'
