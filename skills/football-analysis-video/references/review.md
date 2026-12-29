# Review

## The voice-over first, in one go

```bash
python SKILL/scripts/fav.py script --match <folder>
```

It writes the whole text in the order the viewer hears it, to `out/script_<format>.md`. Read it from top to bottom before any picture, and again after the voice is recorded.
Sections are written one at a time, so the mistakes that are left sit between them:

- **Contradictions.** "The back line held firm" in one section, "it was nearly all United" in the next. One of them is wrong.
- **Words that leave no exception**: every, never, nobody, best, most. The page lists each one. Find the exception, or soften the line.
- **Numbers.** Every one against its source, and against the screen at that moment.
- **Something shown but never said, or said twice.** An assist on the stats card that the goal section doesn't mention; the same substitutions in two places.
- **Does the end answer the opening?** The verdict should say the argument again, with what the numbers added to it.

It also names a first goal that comes too late, card sections in a row, repeated sentences and a voice that is too fast or slow.

# Storyboard

Look at every frame as an analyst who has to defend it on air.

**First, without this list:** go through the pages and write down everything that looks wrong, in plain words. Only then use the questions below.
Starting from a checklist makes you see what it asks about and miss the rest.

**Is it true?**
- Is the ball where the report says it was? Right passer, right side of the pitch, right corner of the goal?
- Does `check` still say that nobody has watched a goal, or that a part of it is a guess? Watch it now, or say "we think". See [study.md](study.md).
- Do the score and minute in the corner match this moment? Do goal numbers run 1, 2, 3 in order?
- Is every number in `match.json` traceable to a source, and does the voice say the same number the screen shows?

**Does it teach?**
- With the sound off, can you say what went wrong for the defence, and what they should have done?
- Does the fix change one thing, and could a player really have done it in that time?
- Does each freeze-frame mark one idea? Two rings, one arrow and one tag is plenty.
- Is the key player highlighted before the voice reaches the action?

**Does it read on a phone?**
- Are the players big enough? In a Short, if they are tiny, move the camera closer and pan.
- Can you read the name on the shirt of every player the voice names? If not, bring the camera closer for that moment.
- Is anything covering anything: a tag over a face, a callout over the captions, the stat strip over the ball?
- Is the whole unit in frame when the voice talks about a back four?
- Can you tell the two kits, and the two goalkeepers, apart at a glance?

**Is anything empty?**
- No section opens on a bare pitch. No quote or card disappears before its replacement arrives.

## Look at the movement

A storyboard can't show a player sliding, a ball that jumps or a run that stops dead. For every goal and every rewind, look at frames close together:

```bash
python SKILL/scripts/fav.py motion --match <folder> --part 6 --from 14 --to 18 --every 0.2
```

Follow one thing at a time across the sheet: the ball, then the scorer, then the nearest defender. Does the ball leave a foot and arrive at one? Does anyone jump, freeze or run through someone?

## Fix the part that is wrong

| What you see | Change this | Not this |
|---|---|---|
| Wrong passer, side or scorer | The research, then the goal scene | The caption |
| The point isn't clear | The voice-over and the freeze-frame | More arrows |
| Players in the wrong place, odd runs | The tracks in that one scene | The other goals |
| Too small, cut off, covered | The camera, or the graphic's place | The choreography |
| Drags or rushes | The words, or the section's length | The speed of the whole video |
| Graphic too early or late | Its `cue` | A typed number of seconds |
| No sound, wrong size, cut short | Render or mix again | The scenes |

Leave approved sections alone when you fix another one. If the same fix has failed twice, the diagnosis is wrong: stop, look one step earlier in the table, or show the user and ask.

## The finished file

`render` ends with a measurement, and `qc` repeats it on any file: size, length against the sections, loudness, silent stretches, black or stuck picture.

```bash
python SKILL/scripts/fav.py qc --match <folder> --format shorts [--file other.mp4]
```

Fix every ERROR before delivering, and explain any warning you leave. Passing says the file is sound, not that the football is right: also take a frame every few seconds from the MP4 and look at them, and use
`fav.py reference <the mp4> --out <folder> --from 60 --to 64 --every 0.2` for the movement.
