# Thumbnail and posting text

Nobody should have to ask for these. Fill in `"thumbnail"` and `"post"` in `match.json` together with the script; `render` then makes everything by itself:

- `out/thumbnail_<format>_1.jpg`, `_2`, `_3`
- `out/post_<format>.md`: titles, description with chapters, goals and sources, hashtags, tags and a pinned comment, per platform, ready to copy

`fav.py package --match <folder> --format youtube` makes them again without rendering. Whatever is missing is filled in from the match facts and the moments the
scenes mark, so there is always a package, but yours will be better: the draft doesn't know the argument. Look at every thumbnail before you deliver.

## What works on YouTube

From 36 football analysis videos with 100,000 to 1.3 million views, looked at in December 2026 (Football Made Simple, Premier League, Top Corner, The Athletic, Tifo and others).
Use this instead of searching again. Look afresh only when the user asks, or when results drop.

**Thumbnails**
- One big face at the right edge, as tall as the picture, with a feeling on it. It covers about a third.
- Behind it a real moment on the pitch with thick marks: circles under players, one white arrow, one coloured zone. One idea, not three.
- One to three words, often a verdict: BROKEN, NEW ROLE, FIX THIS FIRST, PRESSING TRAP, THIS IS RARE. Many of the biggest have no words at all.
- Very few show the score. It gives the ending away and takes the space.
- Strong, clean colour. No small text: most people see it on a phone, two centimetres wide.

**Titles**
- 19 of 36 start with *How* or *Why*. Half are between 41 and 56 characters; the middle one is 50.
- 21 name a club, a player or a manager. Only 2 give the score.
- 9 put one word in capitals ("How Carrick Has TRANSFORMED Man Utd"). One word, never the sentence.
- They make a claim that the video then proves: "Why Nobody Can Stop Arteta's NEW Tactics".

These are habits of successful videos, not a promise of views. *How* and *Why* are just as common among the same channels' ordinary videos (158 videos of four channels, December 2026),
so the word alone does nothing: the subject and the claim do. What gets far above a channel's usual views right now: `topics`, see [learn.md](learn.md).

## Thumbnail

In the stadium look the thumbnails are **3D**: Blender builds the pitch, the stands, all the players where they stand in the scene, the marks, the words and one big face.
It needs `pip install bpy` (Blender as a Python package; each version of it fits one Python version, now 3.13) or an installed Blender, found on the PATH or through `BLENDER=/path/to/blender`.
Install it before the first thumbnail. Without it you get the flat drawing and a note that says so: don't deliver that without telling the user. One picture takes about a minute on 4 cores, so work out the idea with a small `"samples": 6` first.
The flat look has its own 2D thumbnails.

```json
"thumbnail": {
  "long": [
    {"part": 7, "at": 10.6, "lines": ["1 v 2"], "player": "mazraoui", "mood": "worried", "rings": ["tzolis", "hincapie"], "arrows": [["odegaard", "tzolis"]]},
    {"part": 8, "at": 5, "lines": ["NOBODY", "LOOKED"], "player": "mazraoui", "mood": "shocked", "rings": ["hincapie"], "arrows": []}
  ],
  "short": {"part": 2, "at": 10.6, "lines": ["1 v 2"], "player": "mazraoui", "mood": "worried"}
}
```

Make three for YouTube, each with a **different idea**, not the same one in other words. `short` is the 9:16 cover, `feed` the 4:5 one; `feed` uses `short` if it isn't there.

| Key | |
|---|---|
| `part`, `at` | The numbers you use for `still`. Pick the moment where the idea is visible |
| `lines` | One to three words, on one or two lines; the last line is yellow |
| `player` | The one the words are about, not always the scorer. Circled in red |
| `mood` | `shocked`, `worried`, `angry` or `happy`. The one who made the mistake is worried, the one who used it is happy |
| `rings`, `arrows`, `zone` | Players to circle; from-to pairs of players or `[x, y]` in metres; corners of an area. Left out, the scene's own marks are used. The camera moves in on them by itself |
| `photo` | A cut-out PNG in the match folder, in place of the drawn face; makes the thumbnail flat. Only if the user has the rights |
| `tilt`, `yaw`, `player_scale` | 3D camera, only if the automatic view hides something: degrees down, degrees sideways, size of the players on the pitch |
| `flat` | `true` draws this one in 2D |
| `score`, `kicker` | `true` shows the result; a small line above the words (flat drawing only). Leave both out unless asked |

In the flat look there is no `part`: `at` is seconds of film, players are written `home.9`, and the film's own marks are used.

- The words say what the title doesn't. Title "Why Man United Keep Getting Beaten The Same Way" with "1 v 2".
- Never promise something the video doesn't show, and don't invent a quote.
- Shrink it to 200 pixels wide and look. If the idea isn't clear at once, use fewer words and fewer marks.
- The engine draws coloured badges, not club crests, and cartoon faces, not photos.

## Posting text

```json
"post": {
  "titles": ["Best one first", "A second angle", "Arsenal 3-2 Man United: ..."],
  "summary": "Two sentences. Both teams and the idea in the first 150 characters: that is the part search shows.",
  "question": "Who was your man of the match?",
  "hashtags": ["Arsenal", "ManUnited", "TacticalAnalysis", "PremierLeague"],
  "search": ["arsenal vs man united tactical analysis", "arteta tactics"],
  "credits": "Voice and sound: ElevenLabs.",
  "tiktok": {"titles": ["Other words for one platform"]}
}
```

- **Titles:** three, 40 to 60 characters. *How* or *Why*, a name people search for, and the argument. One of them has the score, for people who look the match up.
- **Search:** what a fan would type. They become YouTube tags. YouTube says tags play a minimal role, mostly for misspelled names, so don't spend time on them.
- **Hashtags:** most important first, because each platform gets its own number of them. None that don't fit the video.
- `names`: `["Arsenal", "Man United"]`, if the teams should be written differently from `match.json`.
- `words`: the headings in the description in another language: `{"chapters": "...", "goals": "...", "sources": "...", "note": "..."}`. English and Bangla are built in.
- Same language as the video. In other languages than English the automatic titles are only the score, so always write your own.

| | Title or first line | Body | Hashtags used |
|---|---|---|---|
| YouTube | 100 characters at most; phones cut at about 60 | 5,000 at most; the first 150 show in search | 3 |
| YouTube Shorts | Same limits; aim for 40-60 | One line and the sources | 3 |
| Instagram, Reels | First 125 characters show before "more" | 2,200 at most | 5, its limit |
| TikTok | First 80-100 characters show | 4,000 at most; the words people search first | 5 |
| Facebook | 40-80 characters | One line and a question | 3 |

`check` warns about titles that are too long, a thumbnail that repeats the title, and a summary that names no team.

## Tell the user

- YouTube can test up to three titles and thumbnails against each other (Studio on a computer, "A/B testing"). The one people watch longest wins. Not for Shorts.
- A custom thumbnail needs a verified channel.
- YouTube wants a label on altered or synthetic content that looks real, and other platforms have rules for AI voices. They decide in the upload screen.
- If the channel avoids spoilers, use a title without the score.

You prepare the package; the user uploads it. Don't post to any account unless they ask you to.

Limits were checked in December 2026. Look them up again if an upload is refused.
