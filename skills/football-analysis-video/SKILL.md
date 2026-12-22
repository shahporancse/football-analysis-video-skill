---
name: football-analysis-video
description: >-
  Make football (soccer) tactical analysis videos of a real match: a ~10 minute 16:9 YouTube breakdown and a 9:16 Short
  up to 3 minutes, in English, Bangla or another language. Animated cartoon players with names and numbers on a 3D pitch, freeze-frames, arrows, zones,
  player stats, commentator voice-over and captions, all drawn in Python. Use whenever someone wants a match analysis,
  goal breakdown, tactical video, match recap or football Short/Reel, names two teams and a score and asks for a video,
  shares a YouTube link as the style to follow for one, or
  wants a storyboard, stat graphic or re-render of one, even if they never say "skill" or "tactical".
compatibility: Python 3.10+, Pillow, NumPy and ffmpeg. Web search for match facts. A text-to-speech tool (e.g. ElevenLabs) for the voice. yt-dlp, on the user's own computer, for YouTube reference videos.
---

# Football analysis video

Turn a real match into two videos that explain **why** it was won, not just what happened:

| Format | Size | Length | Built from |
|---|---|---|---|
| Long | 1920x1080 | about 10 min | `scenes.py` → `LONG` |
| Short | 1080x1920 | up to 3 min | `short.py` → `SEGS`, reusing the long video's goal scenes |

English unless the user asks for another language or writes to you in one; then read [references/languages.md](references/languages.md).
Make both unless asked for one. The goal scenes are written once and shared, so the Short costs little extra.

The renderer is finished and tested. Don't write a new one: the work for each match is facts, a script, and choreography.

## Where things are

`SKILL` below is this folder. Install once with `pip install -r SKILL/scripts/requirements.txt`; `ffmpeg` must be on the PATH.

```bash
python SKILL/scripts/fav.py new matches/2026-12-20-ars-mun      # match folder from the template
python SKILL/scripts/fav.py reference <link or file> --out <folder>   # frames of a video to learn from
python SKILL/scripts/fav.py check      --match <folder> [--short]
python SKILL/scripts/fav.py still      --match <folder> [--short] --part 2 --at 4.5,9
python SKILL/scripts/fav.py storyboard --match <folder> [--short]
python SKILL/scripts/fav.py render     --match <folder> [--short]
```

A match folder holds `match.json` (teams, kits, players, goals, stats, narration), `breakdown.py` (goal scenes both videos share),
`scenes.py`, `short.py`, `audio/` and `img/`. Output goes to its `out/`.

`examples/arsenal-3-2-man-united/` is a complete, real match: five goals, a VAR penalty, 20 long sections and an 8-part Short.
Read its `breakdown.py` before writing your first goal scene; it is the quality bar.

## Workflow

Work in this order. Each step is cheap to redo; the ones after it are not.

### 0. Study the reference video, if there is one
When the user gives a video they like, read [references/reference-video.md](references/reference-video.md), turn it into frame sheets and look at every sheet.
Take its ideas on order, pace, camera and graphics; make the pictures and words our own. No reference: skip this step.

### 1. Establish the facts
Read [references/research.md](references/research.md). Find line-ups, shirt numbers, **the kit each side actually wore**, how every goal
was built, and team and player stats. Confirm each goal's build-up in two match reports before animating it: a confident animation of a move that
never happened is the worst failure this skill can produce. Put every site used in `sources`.

### 2. Find the argument
Read [references/script.md](references/script.md). Decide the one tactical idea that explains the result, then write the voice-over
around it into `match.json` → `narration`. Every goal gets: the shape, the free man or free space, the mistake, the finish.

### 3. Animate
Read [references/scenes.md](references/scenes.md). Fill in `match.json`, then write the scenes.
Time every graphic with `cue(sc, 'words the voice says')` rather than typed seconds, so nothing drifts when the voice changes.
No audio is needed yet: word timings are estimated from the narration. Check single moments with `still` as you go.
For section order and lengths, see [references/long-video.md](references/long-video.md) and [references/short-video.md](references/short-video.md).

### 4. Review as an analyst, then get approval
Run `check` until it reports 0 errors, then `storyboard` for both formats. Look at every page yourself against
[references/review.md](references/review.md) and fix what is weak. Then send the storyboard PDFs and **wait for a yes** before
paying for a voice or starting a full render. Changing a frame now takes seconds; changing it later means a new render.

### 5. Voice and sound
Read [references/audio.md](references/audio.md). Generate one file per section with word timestamps, then rerun `check` and the storyboard:
real timings differ from the estimate.

### 6. Render and check the result
Render both formats. On 4 CPU cores expect roughly twice the running time of the video or more. An interrupted render resumes where it stopped.
Then watch the output: extract a frame every few seconds with ffmpeg, confirm the length, and confirm there is sound throughout.

Deliver both MP4s with a title, a description that lists the sources, and an honest note on anything you could not verify.

## Rules that come from real mistakes

- **Never invent a number, quote or rating.** If a stat can't be sourced, leave it off the screen.
- **Name and shirt number on every player.** Viewers follow names, not dots.
- **Tactics first, stats as support.** A player stat strip during each goal; the full tables near the end.
- **No club crests, broadcast footage or press photos** unless the user has the rights. The engine draws coloured badges and cartoon portraits instead.
- **Something on screen from the first half-second** of every section. An empty pitch reads as a broken video.
