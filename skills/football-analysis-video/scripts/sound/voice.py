"""A free draft voice, so the video can be judged with sound before anybody pays for the final one.

Kokoro (open model, Apache 2.0, https://huggingface.co/hexgrad/Kokoro-82M) runs on this computer; the first run downloads about 350 MB.
match.json "say" spells foreign names in IPA, stress mark before the vowel: {"Caicedo": "kaɪsˈeɪdəʊ"}. `lines` prints the same names for ElevenLabs.
"""
import hashlib, json, os, re, shutil, subprocess, urllib.request

MODEL = {'kokoro.onnx': 'https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX-timestamped/resolve/main/onnx/model.onnx',
         'voices.bin': 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin'}
HOME = os.environ.get('FAV_VOICES', os.path.join(os.path.expanduser('~'), '.cache', 'football-analysis-video'))
VOICES = {'en': ('bm_fable', 'en-gb'), 'es': ('em_alex', 'es'), 'fr': ('ff_siwis', 'fr-fr'), 'it': ('im_nicola', 'it'), 'pt': ('pm_alex', 'pt-br'), 'hi': ('hm_omega', 'hi')}
MARK = '.draft-voice.json'   # which recordings in audio/ are drafts, so that a paid one is never overwritten


def names(say):
    """Finds the longest listed name first: "Van Dijk" before "Dijk"."""
    return re.compile(r'(?<!\w)(' + '|'.join(sorted(map(re.escape, say), key=len, reverse=True)) + r')(?!\w)') if say else None


def clean(text):
    return re.sub(r'\s+', ' ', re.sub(r'\[[^\]]*\]', ' ', text)).strip()


def clauses(text):
    """[("Free again", "."), ...]"""
    return [(a.strip(), b.strip()) for a, b in re.findall(r'([^,.!?;:।…]+)([,.!?;:।…]*)', re.sub(r'(?<=\d)[.,](?=\d)', '\u2024', text)) if a.strip()]


def sound(clause, say, phonemize):
    """The clause in phonemes, with the listed names as they are spelled in `say`."""
    find, out = names(say), []
    for i, bit in enumerate(find.split(clause) if find else [clause]):
        bit = bit.replace('\u2024', '.').strip()
        if bit:
            out.append(say[bit] if i % 2 else re.sub(r'\s+', ' ', phonemize(bit)).strip())
    return ' '.join(out)


def spread(words, start, end, weights):
    """Word times inside a clause, by how much there is to say in each."""
    total, t, out = sum(weights) or 1, start, []
    for w, k in zip(words, weights):
        e = t + (end - start) * k / total
        out.append({'text': w, 'type': 'word', 'start': round(t, 3), 'end': round(e, 3)})
        t = e
    return out


def groups(timings):
    """Start and end of every phoneme group between spaces."""
    out, cur = [], None
    for t in timings:
        if t.phoneme.strip() == '' or t.phoneme in ',.!?;:…':
            cur = None
        elif cur is None:
            cur = [t.start, t.end]; out.append(cur)
        else:
            cur[1] = t.end
    return out


def speak(tts, text, say, voice, lang, speed):
    """Audio and word times for one section, sentence by sentence."""
    import numpy as np
    phonemize = lambda s: tts.tokenizer.phonemize(s, lang)
    audio, words, t = [], [], 0.0
    sentence = []
    def flush():
        nonlocal t, sentence
        if not sentence:
            return
        parts = [sound(a, say, phonemize) for a, _ in sentence]
        spoken = ' '.join(p + (b[:1].replace('।', '.') or '') for p, (_, b) in zip(parts, sentence))
        wav, rate, timing = tts.create_timed(spoken, voice, speed, lang, is_phonemes=True, trim=True, sentence_pause=0.0, clause_pause=0.06)
        g, k = groups(timing), 0
        for p, (a, b) in zip(parts, sentence):
            ws, n = a.replace('\u2024', '.').split(), len(p.split())
            mine, k = g[k:k + n], k + n
            if not mine:
                raise SystemExit(f'no sound came out for "{a}"')
            if len(mine) == len(ws):
                rows = [{'text': w, 'type': 'word', 'start': round(x, 3), 'end': round(y, 3)} for w, (x, y) in zip(ws, mine)]
            else:   # the voice runs small words together, or one word is several
                rows = spread(ws, mine[0][0], mine[-1][1], [len(sound(w, say, phonemize)) or 1 for w in ws])
            rows[-1]['text'] += b
            words.extend(dict(r, start=round(r['start'] + t, 3), end=round(r['end'] + t, 3)) for r in rows)
        gap = 0.34 if sentence[-1][1][:1] == '!' else 0.26
        audio.extend([wav, np.zeros(int(rate * gap), np.float32)])
        t += len(wav) / rate + int(rate * gap) / rate
        sentence = []
    for a, b in clauses(clean(text)):
        sentence.append((a, b))
        if re.search(r'[.!?।…]', b):
            flush()
    flush()
    return np.concatenate(audio[:-1]), words


def fetch():
    os.makedirs(HOME, exist_ok=True)
    for name, url in MODEL.items():
        path = os.path.join(HOME, name)
        if not os.path.isfile(path):
            print('downloading', name, 'once ...', flush=True)
            urllib.request.urlretrieve(url, path + '.part')
            os.replace(path + '.part', path)
    return [os.path.join(HOME, n) for n in MODEL]


def ipa(s):
    """With the stress marks in their usual place, before the syllable."""
    return re.sub(r'([^\s\Waeiouyɑɒæɐəɛɜɪɔʊʌøœɯɨʉɤː]+)([ˈˌ])', r'\2\1', s)


def lines(cfg):
    """The text for ElevenLabs v3 or v4, which read IPA between slashes. The captions keep the normal spelling."""
    say, out = cfg.get('say', {}), []
    find = names(say)
    for name, text in cfg['narration'].items():
        out.append((name, find.sub(lambda m: f'/{ipa(say[m[1]])}/', text) if find else text))
    return out


def as_written(words, text, say):
    """The word times that came back for such a text, with the spelling of the narration: names for IPA, no capitals for stress, no directions."""
    bare = lambda s: re.sub(r'\W', '', s).lower()
    want = clean(text).split()
    said = [w for w in words if not re.fullmatch(r'\[.*\]\W*', w['text'])]
    long = {ipa(v): len(k.split()) for k, v in say.items()}
    out, j = [], 0
    for i, w in enumerate(said):
        n, sounds = 1, re.match(r'/(.+)/', w['text'])
        if sounds:
            n = long.get(sounds[1], 1)
        if j + n > len(want) or not sounds and bare(w['text']) != bare(want[j]):
            raise SystemExit(f'the recording says "{w["text"]}" where the narration has "{" ".join(want[j:j + 3])}"')
        out += spread(want[j:j + n], w['start'], w['end'], [len(x) for x in want[j:j + n]])
        j += n
    if j < len(want):
        raise SystemExit(f'the recording stops before "{" ".join(want[j:j + 5])}"')
    return out


def breathe(audio, name, pause):
    """Longer silence between sentences, so that the viewer can follow the picture. Always starts from the untouched take in audio/takes/."""
    import numpy as np
    rate, takes = 44100, os.path.join(audio, 'takes')
    os.makedirs(takes, exist_ok=True)
    def stamp():
        with open(os.path.join(audio, name + '.mp3'), 'rb') as fh:
            return hashlib.md5(fh.read()).hexdigest()
    made = os.path.join(takes, name + '.made')   # says which file came from here; any other one is a new recording
    if not os.path.isfile(made) or open(made).read() != stamp():
        for ext in ('.mp3', '.words.json'):
            shutil.copy(os.path.join(audio, name + ext), takes)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(takes, name + '.mp3'), '-f', 'f32le', '-ar', str(rate), '-ac', '1', '-'], capture_output=True, check=True).stdout
    wav = np.frombuffer(raw, np.float32)
    with open(os.path.join(takes, name + '.words.json'), encoding='utf-8') as fh:
        words = json.load(fh)
    step = rate // 100
    level = np.sqrt((wav[:len(wav) // step * step].reshape(-1, step) ** 2).mean(1))
    quiet = level < 0.06 * np.percentile(level, 95)
    out, last, shift, moved = [], 0, 0.0, []
    for i, w in enumerate(words):
        moved.append(dict(w, start=round(w['start'] + shift, 3), end=round(w['end'] + shift, 3)))
        if i + 1 == len(words) or not re.search(r'[.!?।…]\W*$', w['text']):
            continue
        a, b = int(max(w['start'], w['end'] - 0.45) * 100), int(words[i + 1]['start'] * 100) + 8
        spots = np.flatnonzero(quiet[a:b])
        k = a + (int(spots[len(spots) // 2]) if len(spots) else int(level[a:b].argmin()))   # the middle of the silence, or the softest point
        more = pause - len(spots) / 100
        if more > 0.02:
            cut = k * step + step // 2
            piece = wav[last:cut].copy()
            n = min(rate // 100, len(piece))
            piece[-n:] *= np.linspace(1, 0, n, dtype=np.float32)
            out += [piece, np.zeros(int(more * rate), np.float32)]
            last, shift = cut, shift + int(more * rate) / rate
    out.append(wav[last:])
    wav = np.concatenate(out)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(rate), '-ac', '1', '-i', '-', '-b:a', '192k', os.path.join(audio, name + '.mp3')], input=wav.tobytes(), check=True)
    with open(os.path.join(audio, name + '.words.json'), 'w', encoding='utf-8') as fh:
        json.dump(moved, fh, ensure_ascii=False)
    with open(made, 'w') as fh:
        fh.write(stamp())
    return len(wav) / rate


def run(cfg, audio, voice=None, speed=1.0, only=()):
    try:
        import numpy as np
        from kokoro_onnx import Kokoro
    except ImportError:
        raise SystemExit('The free draft voice needs one package: pip install kokoro-onnx')
    lang = cfg.get('language', 'en')
    if lang not in VOICES:
        raise SystemExit(f'The free voice does not speak "{lang}". It has: {", ".join(VOICES)}. Use captions for the draft, or ElevenLabs.')
    voice, spoken = voice or VOICES[lang][0], VOICES[lang][1]
    os.makedirs(audio, exist_ok=True)
    mark = os.path.join(audio, MARK)
    made = json.load(open(mark, encoding='utf-8')) if os.path.isfile(mark) else {}
    say, tts, total = cfg.get('say', {}), None, 0.0
    for name, text in cfg['narration'].items():
        if only and name not in only:
            continue
        path, key = os.path.join(audio, name + '.mp3'), hashlib.md5(json.dumps([text, say, voice, speed], sort_keys=True).encode()).hexdigest()
        if os.path.isfile(path) and name not in made:
            print(f'{name}: kept, this recording is not a draft')
            continue
        if made.get(name) == key and os.path.isfile(path):
            print(f'{name}: up to date')
            continue
        if tts is None:
            tts = Kokoro(*fetch())
            tts.has_timings = True   # this export names its second output "durations", the package looks for "duration"
        wav, words = speak(tts, text, say, voice, spoken, speed)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', '24000', '-ac', '1', '-i', '-', '-b:a', '160k', path], input=wav.astype(np.float32).tobytes(), check=True)
        with open(path[:-4] + '.words.json', 'w', encoding='utf-8') as fh:
            json.dump(words, fh, ensure_ascii=False)
        made[name] = key
        with open(mark, 'w', encoding='utf-8') as fh:
            json.dump(made, fh)
        total += len(wav) / 24000
        print(f'{name}: {len(wav) / 24000:.1f}s', flush=True)
    print(f'draft voice {voice}: {total / 60:.1f} min recorded in {audio}')
