# The flat look

Clean, flat drawings with the whole video in one data file. It needs no scene code. Its renderer is separate (Node.js and Chrome), but the commands are the same `fav.py` ones.

`examples/arsenal-2-4-real-madrid-bangla/` made the two Bangla demos. Read its `match.json` first, then [the field reference](../flat-style/references/match-file.md).

## What it needs

Node.js 22 or newer, Google Chrome or Chromium, and ffmpeg. Set `CHROME_PATH` if Chrome isn't found. The first run downloads fonts, GSAP and HyperFrames through npm, so it needs the internet.
Usage reports from HyperFrames are switched off.
A render prints nothing until it ends and takes about three to four times the length of the video on 4 CPU cores. `--quality draft` is for a quick look, not for posting.

## What changes in the workflow

Facts, script, approval, thumbnail and posting text are as in SKILL.md. The rest:

```bash
python SKILL/scripts/fav.py new <folder> --style flat
python SKILL/scripts/fav.py still --match <folder> --at 12.5,20      # seconds of film, no --part
```

- **Facts** go in `facts`, each with the claim and its URL. A stat, quote or numbered card that doesn't match its fact stops the build.
- **Voice** goes in `voice`, one entry per section, with its files in `voice/`. Word timings have the same shape as in [audio.md](audio.md).
- **Another format:** the same `match.json` works for every platform. If the vertical version needs other cameras or a shorter script, save it as `short.json` (or `feed.json`) next to it.
- **Storyboard** is one JPG. It works before there is a voice.
- `out/build_<format>/credits.md` lists the photo credits and every fact with its link, ready for the description.
- `check` plays the film and reports text that overlaps, leaves the screen or is too small, and a ball or marked player out of shot. Fix every one.

- **Shot plan:** write it as described in [script.md](script.md), but in a separate `plan.md`; `check` doesn't read it here.
- **After rendering**, run `fav.py qc` yourself; it works on both looks.

It has no rewind and fix, shot map, top-down tactics board, player stat strip, league table or topic mode. Use the stadium look for those.

## Planning a goal scene

1. **Set the picture.** Formations for both teams first, then place the five or six players who matter. Six figures on an empty pitch looks unfinished.
2. **Show the problem before the ball moves:** a `zone` for the space, a `link` for the last line, or a `mark` on the free player.
3. **Play the move.** Tie each pass and run to the spoken word that describes it (`"at": "slides"`), so it stays in time when the voice changes.
4. **Mark the mistake** as it happens, one mark at a time. Describe the action ("nobody pressed the passer"), never insult the player.
5. **Finish.** `shot`, `goal` as it ends, then about 1.8 seconds of `pause`.

Camera: `view` 70 to 80 for team shape, 38 to 50 for a duel, one or two moves per scene. In 9:16 keep it on the ball.
Players are written `team.number`, such as `home.8`. Only key players are named by default; use `"names": "all"` for a line-up scene.

## Languages

Set `language` and translate the script, names, on-screen text and the three `ui` words. The right Noto font is downloaded for the letters used, including Bangla, Hindi, Arabic, Hebrew, Thai, Tamil, Chinese, Japanese and Korean.

- **Right to left** (Arabic, Persian, Urdu, Hebrew): captions and cards turn around by themselves; the score keeps the home side on the left.
- **No spaces** (Japanese, Chinese, Thai): `at` can be any part of the sentence.
- **Endings on names:** `at` also matches the start or middle of a spoken word. Add `nth` when it comes more than once.
- **The same match in a second language:** copy the folder, translate the text, make the new voice, change the `at` words. Positions and facts stay.
