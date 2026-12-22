# Learning from a reference video

When the user shares a video they like, study it before planning. It shows what they mean by "good" better than any description.

## Get the frames

```bash
python -m pip install -U "yt-dlp[default,deno]"      # once; needs Python 3.11+
python SKILL/scripts/fav.py reference "https://www.youtube.com/watch?v=..." --out references/video-1
```

yt-dlp downloads the video, then ffmpeg samples it from start to end into sheets of 16 frames, each stamped with its time.
`summary.txt` holds the length, the cut times and the average shot length.

**Run this on the user's own computer.** YouTube usually blocks cloud servers with "confirm you're not a bot". In a cloud session, ask for one of these
instead of trying to get around the block: run the command locally and share the sheets, or upload the video file, which works in place of the link.

Only download what the user has the right to; YouTube's terms restrict downloading. Keep the files out of the match folder and out of git.

## Look at it

Open every sheet in order. Then look closer at the best moments, using the downloaded file:

```bash
python SKILL/scripts/fav.py reference references/video-1/source.mp4 --out references/video-1/goal --from 95 --to 110 --every 0.5
```

Write down, with times:

| Look for | Question |
|---|---|
| Opening | What is on screen in the first 3 seconds? When does the argument arrive? |
| Order | Which sections, in what order, how long each? |
| Pitch view | How close is the camera? Side, behind the goal, or top-down? |
| Drawing | How are runs, passes, space and lines shown? How many at once? |
| Freezes | Where does play stop, for how long, and what appears then? |
| Text | Headline size and position, words per screen, caption style |
| Pace | Average shot length; where does it slow down? |
| Data | Which stats, in what form, at what point? |

Frames carry no sound, so say nothing about the voice or music unless the user describes it.

## Use it

Give the user a short list: what works in the reference, what we will do in our video, what we will leave. Then carry those choices into the
script, the scenes and the storyboard.

Take the **ideas**: order, pacing, camera distance, how a freeze is explained. Make everything on screen our own. Don't copy its script,
logo, characters or footage, and don't trust its facts; the match still goes through [research.md](research.md).
