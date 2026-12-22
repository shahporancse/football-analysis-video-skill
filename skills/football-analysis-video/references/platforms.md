# Platforms

The user names the platform; you pick the format. Say which one you chose in a few words, and carry on.

| They say | Format | Notes |
|---|---|---|
| YouTube | `long`, 1920x1080 | about 10 minutes |
| YouTube Shorts | `short`, 1080x1920 | 3 minutes at most, or it becomes a normal video. Above 1 minute, a copyright claim on the music blocks it, so use generated music |
| Instagram, Reels | `short` | Under 3 minutes: longer Reels are not recommended to new viewers |
| TikTok | `short` | The same file as Reels |
| Facebook | `short` | New Facebook videos are Reels. For a wide video there, use `long` |
| Instagram feed, Facebook feed, "4:5", "portrait post" | `feed`, 1080x1350 | The same scenes, laid out for the shorter picture |
| "Square", "1:1" | `square`, 1080x1080 | Flat look only. In the stadium look offer `feed`: it does the same job and shows larger on a phone |
| Stories | `short` | 60 seconds per Story, so plan a shorter `SEGS` |
| "All platforms" | `long` + `short` | Shorts, Instagram, TikTok and Facebook take the same 9:16 file. Add `feed` only if asked |

```bash
python SKILL/scripts/fav.py render --match <folder> --format tiktok
```

The files are `out/long.mp4`, `out/short.mp4` and `out/feed.mp4`. Two names with the same format are one render, not two.

`short` and `feed` share `short.py`, so check the storyboard of each one you deliver. In the flat look all formats come from `match.json`, unless there is a `short.json`.

Apps cover the bottom fifth and the right edge of a 9:16 video with their own text and buttons. Captions and the board stay clear of that; the player
stat strip can be partly covered, so never put anything there that the voice doesn't also say.

Platform rules change. These were checked in December 2026; look them up again if an upload is refused.
