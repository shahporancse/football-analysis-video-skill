# Voice and sound

The demos were made with ElevenLabs for all of it: commentator voice, crowd, music and effects. With its connector in Claude, use it by default;
any other tool works if it gives word timings. Paid credits are the user's, so say what you are about to generate and get a yes first.

## Voice

This is the stadium look; in the flat look the files go in `voice/` and are named in `match.json`.

One file per section, named after the narration key: `audio/goal1.mp3`. Next to it, `audio/goal1.words.json` with word timings in seconds:

```json
[{"text": "Seven", "type": "word", "start": 0.16, "end": 0.40}, {"text": "minutes", "type": "word", "start": 0.48, "end": 0.80}]
```

These drive the captions and every `cue()`. Speech tools that return timestamps give this directly; otherwise transcribe the finished file with word timestamps.

- Use an energetic commentator voice, the same one for the whole channel.
- One take per line. Check the remaining credit before starting: running out half-way leaves two halves that don't match.
- Bracketed directions such as `[excited]` are ignored by captions and cues.
- Listen for names. Respell a mispronounced one in the text sent to the voice, but correct the spelling in `words.json`, because it is shown on screen.

With no voice file, that section renders silent with estimated captions. That is right for storyboards, not for publishing.

## Effects and beds

All optional, all in `audio/`: `crowd`, `music`, `roar`, `whistle`, `kick`, `whoosh` (`.mp3`). Scenes trigger effects with
`sc.sfx.append((time, 'kick', gain_db))`. Crowd and music loop and dip under the voice. The final mix is levelled to -14 LUFS, the level YouTube plays at.

Use only sound you may publish: generated effects, or a library whose licence allows it. Stadium recordings from broadcasts will be claimed.
