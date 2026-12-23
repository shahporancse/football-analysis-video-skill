# Thumbnail, posting text and time to post

The last step, when the video is finished: the thumbnail shows a moment that is really in it.

Nobody should have to ask for these. Fill in `"thumbnail"` and `"post"` in `match.json` together with the script; `render` then makes everything by itself:

- `out/thumbnail_<format>_1.jpg`, `_2`, `_3`: a 2D reference picture for each idea
- `out/thumbnail_<format>_1_prompt.txt`, ...: the prompt that turns it into the finished thumbnail
- `out/post_<format>.md`: titles, description with chapters, goals and sources, hashtags, tags, a pinned comment, the prompts and when to post, per platform, ready to copy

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

The skill doesn't make the finished picture. It makes two things for each idea, in seconds: a **2D reference picture** (the pitch at that moment, the marks, one big face, the words) and a **prompt for Google Nano Banana** (the image model in Gemini). The user adds the picture to the chat, pastes the prompt and gets the polished version.
Read each prompt before you deliver it and improve what is particular to this match. What makes it work, from Google's own guides (cloud.google.com/blog "ultimate prompting guide for Nano Banana", deepmind.google "Gemini image prompt guide"):

- It says what the reference is for, and what not to copy from it: "take only the composition, not the drawing style".
- Subject, action, place, composition, light and style, in whole sentences. Materials, lens and light are named.
- The words of the thumbnail stand in quotation marks, with place, letter style and colour, and "No other text".
- Colours as HEX. The shape as "16:9 horizontal" or "9:16 vertical".
- It asks for what should be there; "no" only for clean exclusions such as logos and watermarks.
- **An invented player, not a real one**: kit colour, number, hair and build, never the name. A made-up photo of a real person needs that person's permission, and image models often refuse it. No crests and no sponsors.

Tell the user: ask for three or four versions, then change one thing at a time ("Keep everything the same, but make the arrow thicker"), and check the spelling and the number on the shirt.

`"scene"` is the one line you should always write: what the picture says, in plain words. `"render": true` makes a finished 3D picture here with Blender instead (`pip install bpy`, about a minute each); only when the user asks for it.
In the flat look there is a reference picture but no automatic prompt: write it yourself in the same order.

```json
"thumbnail": {
  "long": [
    {"part": 7, "at": 10.6, "lines": ["1 v 2"], "player": "mazraoui", "mood": "worried", "rings": ["tzolis", "hincapie"], "arrows": [["odegaard", "tzolis"]],
     "scene": "one full-back has to stop two attackers and gets no help."},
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
| `scene` | One sentence for the prompt: what the picture says |
| `render` | `true`: a finished 3D picture from Blender instead of only the reference |
| `photo` | A cut-out PNG in the match folder, in place of the drawn face. Only if the user has the rights |
| `tilt`, `yaw`, `player_scale` | With `render`: 3D camera, only if the automatic view hides something: degrees down, degrees sideways, size of the players on the pitch |
| `score`, `kicker` | `true` shows the result; a small line above the words. Leave both out unless asked |

In the flat look there is no `part`: `at` is seconds of film, players are written `home.9`, and the film's own marks are used.

- The words say what the title doesn't. Title "Why Man United Keep Getting Beaten The Same Way" with "1 v 2".
- Never promise something the video doesn't show, and don't invent a quote.
- Shrink the reference to 200 pixels wide and look. If the idea isn't clear at once, use fewer words and fewer marks.
- The engine draws coloured badges, not club crests, and cartoon faces, not photos.

## Posting text

```json
"post": {
  "when": {"long": "Friday 25 December, 12:00 in Toronto (17:00 in London), because ...", "short": "..."},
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

## When to post

Always give a day and a time in the user's time zone, with the reason, in `post.when`: `{"long": "Friday 25 December, 12:00 in Toronto (17:00 in London), because ...", "short": "..."}`.

1. **The match comes first.** Within a day of it, while people are searching. An older match: before either team plays again, because then the next match is the topic. Look up both next fixtures.
2. **Then the hour.** Buffer's study of 1.8 million videos (buffer.com/resources/best-time-to-post-on-youtube, 2026): long videos do best on Sunday at 9 and 10 in the morning, then Friday at noon; Wednesday and Thursday afternoons are weakest. Shorts do best on Friday from 16:00 to 19:00; Saturday and Thursday are good days too. All in the viewers' local time.
3. **Then their own numbers.** YouTube Studio, Audience, "When your viewers are on YouTube" beats any study, once the channel has viewers.
4. The Short goes up a few hours after the long video, with a link to it.

Say honestly that the hour matters far less than the title, the thumbnail and whether people keep watching, and when a holiday makes the study a weak guide.

## Tell the user

- YouTube can test up to three titles and thumbnails against each other (Studio on a computer, "A/B testing"). The one people watch longest wins. Not for Shorts.
- A custom thumbnail needs a verified channel.
- YouTube wants a label on altered or synthetic content that looks real, and other platforms have rules for AI voices. They decide in the upload screen.
- If the channel avoids spoilers, use a title without the score.

You prepare the package; the user uploads it. Don't post to any account unless they ask you to.

Limits were checked in December 2026. Look them up again if an upload is refused.
