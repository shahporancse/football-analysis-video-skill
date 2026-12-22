"""Looks at a finished video file: is it the right size and length, is there sound all the way, does the picture ever go black or stick?

Measures only what can be measured. Whether the football makes sense still needs eyes: see references/review.md.
"""
import json, os, re, subprocess, sys

SIZES = {'long': (1920, 1080), 'short': (1080, 1920), 'feed': (1080, 1350), 'square': (1080, 1080)}
FROZEN = 8.0    # seconds without any change; our freeze-frames always have a moving camera, caption or arrow
QUIET = 2.5     # seconds of silence


def inspect(path):
    """Facts about the file, or a ValueError with the reason it can't be read."""
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,codec_name,width,height,pix_fmt,avg_frame_rate:format=duration', '-of', 'json', path],
                       capture_output=True, text=True)
    if r.returncode:
        raise ValueError(r.stderr.strip() or 'ffprobe cannot read it')
    d = json.loads(r.stdout)
    video = next((s for s in d['streams'] if s['codec_type'] == 'video'), None)
    if not video or 'duration' not in d['format']:
        raise ValueError('there is no video in it')
    a, b = map(int, video['avg_frame_rate'].split('/'))
    return dict(size=(video['width'], video['height']), codec=video['codec_name'], pix=video['pix_fmt'], fps=a / b if b else 0,
                length=float(d['format']['duration']), audio=any(s['codec_type'] == 'audio' for s in d['streams']))


def scan(path, audio):
    """One pass through the whole file: (black spans, frozen spans, silent spans, loudness, true peak, decoding errors)."""
    graph = f'[0:v]scale=480:-2,blackdetect=d=0.4:pic_th=0.98,freezedetect=n=-65dB:d={FROZEN}[v]'
    maps = ['-map', '[v]']
    if audio:
        graph += f';[0:a]silencedetect=n=-50dB:d={QUIET},ebur128=peak=true[a]'
        maps += ['-map', '[a]']
    log = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-filter_complex', graph, *maps, '-f', 'null', '-'], capture_output=True, text=True)
    text = log.stderr
    num = r'(-?[\d.]+)'
    spans = lambda start, end: list(zip([float(x) for x in re.findall(start + num, text)], [float(x) for x in re.findall(end + num, text)] + [None]))
    summary = text[text.rfind('Summary:'):] if 'Summary:' in text else ''
    pick = lambda label: next((float(x) for x in re.findall(label + r'\s*' + num, summary)), None)
    broken = log.returncode != 0 or bool(re.search(r'Invalid data|error while decoding|corrupt', text, re.I))
    return spans('black_start:', 'black_end:'), spans('freeze_start: ', 'freeze_end: '), spans('silence_start: ', 'silence_end: '), pick('I:'), pick('Peak:'), broken


def report(path, shape, planned=None):
    """Prints the findings; returns 1 if anything must be fixed before posting."""
    at = lambda t: 'the end' if t is None else f'{int(t // 60)}:{t % 60:04.1f}'
    try:
        f = inspect(path)
    except (ValueError, OSError) as e:
        print('ERROR:', e if path in str(e) else f'{path}: {e}')
        return 1
    errors, warnings = [], []
    if f['size'] != SIZES[shape]:
        errors.append(f"the picture is {f['size'][0]}x{f['size'][1]}; {shape} should be {SIZES[shape][0]}x{SIZES[shape][1]}")
    if planned and abs(f['length'] - planned) > 0.5:
        errors.append(f"it runs {f['length']:.1f}s but the sections add up to {planned:.1f}s: part of it is missing, or it is an old render")
    if shape != 'long' and f['length'] > 180:
        errors.append(f"it runs {f['length']:.0f}s; Shorts stop at 180")
    if (f['codec'], f['pix']) != ('h264', 'yuv420p'):
        warnings.append(f"it is {f['codec']} {f['pix']}; h264 yuv420p plays everywhere")
    black, frozen, silent, loud, peak, broken = scan(path, f['audio'])
    if broken:
        errors.append('it does not play through to the end: render again')
    errors += [f'black picture from {at(a)} to {at(b)}' for a, b in black]
    warnings += [f'the picture does not change at all from {at(a)} to {at(b)}' for a, b in frozen]
    if not f['audio']:
        errors.append('there is no sound')
    elif loud is None or loud < -50:
        errors.append('the sound is silence')
    else:
        warnings += [f'silence from {at(a)} to {at(b)}' for a, b in silent]
        if not -16 <= loud <= -12:
            warnings.append(f'loudness is {loud:.1f} LUFS; the platforms expect about -14')
        if peak is not None and peak > -0.5:
            warnings.append(f'the loudest moment peaks at {peak:.1f} dB and may crackle; keep it under -1')
    print(f"{path}: {f['size'][0]}x{f['size'][1]}, {f['fps']:.0f} fps, {at(f['length'])}, " + (f'{loud:.1f} LUFS' if f['audio'] and loud is not None else 'no sound'))
    for w in warnings:
        print('warning:', w)
    for e in errors:
        print('ERROR:', e)
    print(f'{len(errors)} errors, {len(warnings)} warnings')
    return 1 if errors else 0
