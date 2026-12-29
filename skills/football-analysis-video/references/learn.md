# Learn from real results

Two commands, before the first match video and after every upload.

## What to make: `topics`

```bash
python SKILL/scripts/fav.py topics @FootballMadeSimple @TheAthleticFC --out research/topics
```

It reads the newest videos of each channel (titles and views, no downloads) and compares every video with what **that channel** usually gets. A small channel's video with ten times its usual views teaches more than a big channel's ordinary million.
Needs `yt-dlp`, as in [reference-video.md](reference-video.md). If YouTube refuses in a cloud session, don't work around it: let the user run the same line on their own computer, or type a JSON list with `channel`, `title` and `views`.

- Choose three to six channels, some about the user's size, that make the same kind of video. `--shorts` looks at their Shorts, `--last` and `--min` change how many and how far above usual. YouTube gives the views of Shorts rounded ("12 thousand"), so close calls there mean nothing.
- Read the hits next to each other. What do they share: a manager, a club in trouble, a tactic with a name, a question fans were asking that week?
- "Hits against the rest" shows which habits really differ. If a habit is as common among the ordinary videos, it isn't the reason. A handful of videos is a hint, not proof.
- Then propose **three videos** to the user: a working title, the idea in one sentence, why it could work now, and which hit points to it. Our own angle and words; never the same title.
- A video under a week old is still growing. The ages YouTube gives are rough.

## Where viewers leave: `retention`

The user downloads this from their own channel, two days or more after the upload; YouTube asks for at least 100 views and a video of 60 seconds or longer:

1. YouTube Studio on a computer, open the video, **Analytics**, then **Advanced mode**
2. Report **Audience retention**, the download arrow, **Comma-separated values (.csv)**
3. Give Claude the zip

```bash
python SKILL/scripts/fav.py retention --match <folder> --format youtube --file "Audience retention ....zip"
```

`render` keeps the times of every section and word in `out/times_<format>.json`, so the report names our own sections and quotes what the voice said at each drop. It is written to `out/retention_<format>.md`.
If the upload was cut shorter or got an intro, add `--length 9:58`; the sections are then approximate. A Short is measured the same way with `--format shorts`.

| What it shows | What to change next time |
|---|---|
| Many gone after 30 seconds | The opening, see [openings.md](openings.md). Also ask whether the title promised something else |
| Context, head-to-head or managers lose people fastest | Shorten them, or move them after the first goal |
| A section of cards or tables | Fewer rows, more pitch; let the voice talk about one row |
| A drop where people **jumped ahead** | They want what comes next. Bring it forward |
| A drop where people **closed the video** | Something was finished or confusing there. Look at the frames and the words at that second |
| People go back to a moment | It was good, or too fast to follow. Good for a Short, or slow it down |
| Even loss everywhere | No single moment is to blame; tighten the whole video |

Say which **one** thing you would change, with the time and the words, and what you are unsure about. The numbers say where, never why. Don't redo a finished video because of one curve.

## Keep what you learned

Next to the match folders, keep `channel.md`: one line per video with the date, the share still watching after 30 seconds, the weakest section and what will be tried next.
Read it before planning a new video, and compare a video with the channel's own last ones. After four or five videos a pattern is worth more than any rule in this folder.

```markdown
- 2026-12-20 Arsenal v Man United: <n>% after 30 s. Weakest: head-to-head. Next: first goal before the head-to-head.
```

This file holds the user's private numbers: keep it out of public repositories.
