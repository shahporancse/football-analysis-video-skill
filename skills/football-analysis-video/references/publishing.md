# Thumbnail and posting text

One package per platform the user named. Put the text in `out/post.md`, a heading per platform, ready to copy.

## Thumbnail

```json
"thumbnail": {
  "long":  {"part": 7, "at": 11.5, "lines": ["1 v 2", "ALL NIGHT"], "kicker": "HOW ARSENAL BROKE UNITED", "player": "white"},
  "short": {"part": 2, "at": 11.5, "lines": ["1 v 2", "ALL NIGHT"], "player": "white"}
}
```

`fav.py thumbnail --match <folder> --format youtube` writes `out/thumbnail_long.jpg` (16:9). `shorts`, `reels`, `tiktok` and `facebook` give the 9:16 cover, `instagram-feed` the 4:5 one.

- **Words:** two to four, big. They say what the title doesn't. Title "How Arsenal beat Man United" with "1 v 2 ALL NIGHT", not the same line twice.
- **Picture:** pick the freeze-frame where the idea is visible: the open space, the free man. `part` and `at` are the numbers you use for `still`. In the flat look there is only `at`, and players are written `home.9`.
- **Player:** the one the argument is about, not always the scorer.
- The engine draws coloured badges, not club crests, and cartoon players, not photos. Use the user's own crest or photo only if they have the rights.
- Never promise something the video doesn't show, and don't invent a quote or an expression.
- Shrink it to 200 pixels wide and look. If the words aren't readable at once, use fewer.

A 9:16 cover is cut to its middle 3:4 on profile grids; the layout already keeps everything inside that.

## Text for each platform

| | Title or first line | Body | Hashtags |
|---|---|---|---|
| YouTube | Up to 100 characters; aim for 60-70 | Two-line summary, chapters, sources, music and voice credit. Limit 5,000 characters; the first 150 show in search | 2-3 |
| YouTube Shorts | Same limits; aim for 40-60 | One line, sources, and "full breakdown on the channel" | 2-3 |
| Instagram, Reels | First 125 characters show before "more" | Two short lines and a question. Limit 2,200 | 3-5; Instagram allows 5 |
| TikTok | First 80-100 characters show | Put the words people search first: teams, score, tactic. Limit 4,000 | 3-5 |
| Facebook | 40-80 characters | One line and a question | 0-3 |

- **Title:** the teams, plus the argument. "Why United's full-backs were 1 v 2 all night | Arsenal 3-2 Man United". Give the user three to choose from.
- **Score in the title?** Fine for an analysis. If the channel avoids spoilers, leave it out of the title and the thumbnail.
- **Chapters:** `fav.py chapters` prints them from the finished timing. Tidy the wording: names need capitals. Run it again after the voice is in.
- **Hashtags:** the two teams, the competition, one for the subject (`#TacticalAnalysis`). None that don't fit the video.
- **Pinned comment:** the closing question of the video, so the replies have somewhere to go.
- **Alt text** for Instagram and Facebook: one sentence saying what the cover shows.
- Same language as the video. Write each platform's text for that platform; don't paste one everywhere.
- Player positions are reconstructed from match reports: say so in the description.
- Some platforms ask you to label AI-made voices or images. Tell the user, and let them decide in the upload screen.

You prepare the package; the user uploads it. Don't post to any account unless they ask you to.

Limits were checked in December 2026. Look them up again if an upload is refused.
