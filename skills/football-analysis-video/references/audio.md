# Voice and sound

Two steps: a **free voice for the storyboard**, then a **paid voice for the final**. The user hears everything before it costs money, and a changed sentence costs nothing.

1. `fav.py voice`, `check`, then the [storyboard page](storyboard.md) with that voice. Say that it is a stand-in.
2. The user okays the page: count the characters, check the credit, get a yes for the cost, record with ElevenLabs, render.

## Spend few credits

- **Script and storyboard are locked first.** Every word changed after recording is paid for twice.
- **Test two or three lines** (one calm, one goal, one with the hardest names) before the rest. The user hears them if the voice is new.
- **One scene at a time, one take each** (`generations_count: 1`). Never the whole script in one file: one wrong name would cost all of it.
- **Redo only the clip that is wrong.** Move the old one to `audio/before/`, never delete it; the user may like it better.
- **Names are settled in the free voice.** Put them in `say` (IPA) and hear them there.
- Crowd, music, whistle and kicks are made once and used in every video.
- Write down how many credits each video took, and say the number before asking.

The demos were made with ElevenLabs for all of it: commentator voice, crowd, music and effects. Any other tool works if it gives word timings.

## The free draft voice

```bash
pip install kokoro-onnx
python SKILL/scripts/fav.py voice --match <folder>                  # every section; only changed ones the next time
python SKILL/scripts/fav.py voice --match <folder> --only goal1 --voice am_michael
```

It runs on this computer with the open model Kokoro (Apache 2.0, commercial use allowed), downloads about 350 MB once, and writes the mp3 and the word timings into `audio/`. It never overwrites a recording it didn't make.
English, Spanish, French, Italian, Portuguese and Hindi. Not Bangla: there, use captions for the draft. British voices: `bm_fable` (default, the liveliest), `bm_george` (calmer); American: `am_michael`, `am_fenrir`. It can't shout at a goal, which is what the paid voice is for.

**Names.** It guesses foreign names wrong, so spell every one that isn't plain English in `match.json`, in IPA with the stress mark right before the vowel. Look up how the player says it:

```json
"say": {"Caicedo": "kaɪsˈeɪdəʊ", "Szoboszlai": "sˈɒbəslaɪ", "Van Dijk": "van dˈaɪk"}
```

## The final voice

This is the stadium look; in the flat look the files go in `voice/` and are named in `match.json`.

One file per section, named after the narration key: `audio/goal1.mp3`. Next to it, `audio/goal1.words.json` with word timings in seconds:

```json
[{"text": "Seven", "type": "word", "start": 0.16, "end": 0.40}, {"text": "minutes", "type": "word", "start": 0.48, "end": 0.80}]
```

These drive the captions and every `cue()`. Speech tools that return timestamps give this directly; otherwise transcribe the finished file with word timestamps.

- Use an energetic commentator voice, the same one for the whole channel. For tactics it must do two things: explain calmly in the build-up and lift at the goal. In ElevenLabs, search the voice library with one word ("commentator", "football"); long searches find nothing.
  *Nathaniel - Live Football Commentator* did both in the demos. *Dexter - Dynamic British Presenter* is the calmer choice. Test one goal section before recording all.
- Model: Eleven v4. It reads directions in brackets, `[excited]`, `[calm]`, `[pause]`, and IPA between slashes. `fav.py voice --match <folder> --lines` prints every section with the names of `say` already written like that, and the number of characters, which is about the number of credits.
- Check the remaining credit before starting: running out half-way leaves two halves that don't match.
- Bracketed directions such as `[excited]` are ignored by captions and cues.
- Listen for names. `words.json` must have the normal spelling, because it is shown on screen: after recording, `fav.py voice --match <folder> --names` puts it back and stops if the recording says something else than the script.
- Commentators race, and Eleven v4 has no speed setting. `fav.py voice --match <folder> --pause 0.7` makes the silence between sentences longer, moves the word times with it, and keeps the untouched takes. Run it after `--names`.
- When a final recording replaces a draft, take its name out of `audio/.draft-voice.json`; the storyboard page then shows it as recorded, and `voice` will not overwrite it.

With no voice file, that section renders silent with estimated captions. That is right for storyboards, not for publishing.

## Effects and beds

All optional, all in `audio/`: `crowd`, `music`, `roar`, `whistle`, `kick`, `whoosh` (`.mp3`). Scenes trigger effects with
`sc.sfx.append((time, 'kick', gain_db))`. Crowd and music loop and dip under the voice. The final mix is levelled to -14 LUFS, the level YouTube plays at.

Use only sound you may publish: generated effects, or a library whose licence allows it. Stadium recordings from broadcasts will be claimed.
