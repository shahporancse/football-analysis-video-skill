---
name: football-analysis-video
description: >-
  Make football (soccer) tactical analysis videos of a real match: a 10 minute 16:9 YouTube video and a 9:16 Short
  up to 3 minutes, sized for the platform (Shorts, Reels, TikTok, Facebook), in English, Bangla or another language.
  Animated cartoon players with names and numbers on a 3D pitch, freeze-frames, stats, shot maps, heat maps and passing
  networks from match data, each goal's mistake and its fix, voice-over and captions, in four looks: stadium (default), flat, cartoon or realistic 3D.
  Use whenever someone wants a match analysis, a football tactic or team style explained on video, a goal breakdown,
  match recap or football Short/Reel, names two teams and asks for a video, shares a link as the style to follow, asks
  for a storyboard page, a thumbnail prompt or the best time to post a football video,
  asks what football video to make next or where viewers stopped watching one, or wants a stat graphic or
  re-render of one, even if they never say "skill" or "tactical".
compatibility: Python 3.10+, Pillow, NumPy and ffmpeg. For the flat look also Node.js 22+ and Chrome. Cartoon 3D also moderngl, realistic 3D also bpy, both from pip. Web search for match facts. kokoro-onnx from pip for the free draft voice. Claude in Chrome, if the user has it, to study other videos. A text-to-speech tool (e.g. ElevenLabs) for the final voice. yt-dlp, on the user's own computer, for YouTube reference videos, `research` and `topics`.
---

# Football analysis video

Turn a real match into videos that explain **why** it was won, not just what happened:

| Format | Size | Length | For | Built from |
|---|---|---|---|---|
| `long` | 1920x1080 | about 10 min | YouTube | `scenes.py` → `LONG` |
| `short` | 1080x1920 | up to 3 min | YouTube Shorts, Instagram, Reels, TikTok, Facebook | `short.py` → `SEGS`, reusing the long video's goal scenes |
| `feed` | 1080x1350 | up to 3 min | Instagram or Facebook feed post in 4:5 | `short.py`, laid out again for the shorter picture |

## Choose the look

| | `stadium` (default) | `flat` |
|---|---|---|
| Looks like | Detailed 3D stadium, cartoon players, top-down tactics board in the Short | Clean flat drawings, like the two Bangla demos |
| You write | `match.json` plus scenes in Python | One `match.json`, no code |
| Best for | Ten-minute videos, player stats, tables, tactics topics | Goal clips and videos up to about 5 minutes, right-to-left and other scripts, square video |
| Also needs | nothing | Node.js 22+ and Chrome |

Use `flat` when the user asks for it, for "the look of the Bangla demos", for Arabic, Urdu, Persian or Hebrew, or for a square video. Bangla works in both looks.
Otherwise use `stadium`. Say which one you chose. For `flat`, read [references/flat-style.md](references/flat-style.md) and follow it wherever it differs from the steps below;
the commands are the same, and `fav.py` sees from the match folder which look it is.

Two more looks are for one goal seen from the grass. **Cartoon 3D** (`toon3d/`) is for one moment in a Short of under a minute: cameras next to the players, "you are the defender", the kits of that match, a real clip that turns into 3D, a home crowd that sings or falls silent, photographers, referee and coach, a goal banner and the real celebration.
Use it when the user asks for it, sends a Reel in that style, or wants a clip-to-3D change. Read [references/toon-3d.md](references/toon-3d.md) and start from `toon3d/example-three-chances/`; facts, script, storyboard page and posting text work as below, but `fav.py` does not run it.
**Realistic 3D** (`real3d/`) shows the same shots with natural people, recorded movement, moving shirts, real grass blades and a full stand under floodlights. It needs about 9 minutes of work for one second of video, so board and test the shots in `toon3d`, ask for an okay, and only then render them here. Use it when the user wants the video to look real. Read [references/real-3d.md](references/real-3d.md).

**When the user names a platform, choose the format yourself**; never ask for dimensions. `--format` takes the platform's name (`youtube`, `shorts`, `instagram`,
`reels`, `tiktok`, `facebook`, `instagram-feed`...). See [references/platforms.md](references/platforms.md) for several platforms at once.

The subject can also be a tactic, a team's style or a player instead of one match: read [references/topics.md](references/topics.md).

English unless the user asks for another language or writes to you in one; then read [references/languages.md](references/languages.md).
With no platform named, make `long` and `short`. The goal scenes are written once and shared, so the Short costs little extra.

The renderers are finished and tested. Don't write a new one: the work for each match is facts, a script, and choreography.

## Where things are

`SKILL` below is this folder. Install once with `pip install -r SKILL/scripts/requirements.txt`; `ffmpeg` must be on the PATH.

```bash
python SKILL/scripts/fav.py new matches/2026-12-20-ars-mun [--style flat]   # match folder from the template
python SKILL/scripts/fav.py reference <link or file> --out <folder>   # frames of a video to learn from
python SKILL/scripts/fav.py research "<team> vs <team>" --out <match>/research --date <day>   # videos about the match, transcripts, previews, free photos
python SKILL/scripts/fav.py topics <channels> --out <folder>          # which videos beat their own channel's usual views
python SKILL/scripts/fav.py data       --match <folder> --file <events file> [--about <line-ups file>]   # real passes and positions, for heat maps and passing networks
python SKILL/scripts/fav.py positions  --picture <frame> --points <points.json> --out <folder>   # metres from one picture of the match
python SKILL/scripts/fav.py check      --match <folder> [--format F]
python SKILL/scripts/fav.py still      --match <folder> [--format F] --part 2 --at 4.5,9
python SKILL/scripts/fav.py page       --match <folder>                # the storyboard as a web page: pictures, voice, sound, camera, animation, captions, characters
python SKILL/scripts/fav.py storyboard --match <folder> [--format F]   # the same as a short PDF
python SKILL/scripts/fav.py motion     --match <folder> [--format F] --part 2 --from 6 --to 10   # close-together frames
python SKILL/scripts/fav.py render     --match <folder> [--format F]
python SKILL/scripts/fav.py qc         --match <folder> [--format F]   # measures the finished MP4
python SKILL/scripts/fav.py package    --match <folder> [--format F]   # thumbnail ideas, image prompts and posting text; render does this by itself
python SKILL/scripts/fav.py thumbnail  --match <folder> [--format F]   # only the thumbnail pictures and prompts
python SKILL/scripts/fav.py voice      --match <folder>                # free draft voice with word timings; --lines prints the text for ElevenLabs
python SKILL/scripts/fav.py script     --match <folder> [--format F]   # the whole voice-over on one page, with what to check
python SKILL/scripts/fav.py openings   --match <folder> [--format F]   # the first lines to choose from
python SKILL/scripts/fav.py retention  --match <folder> [--format F] --file <zip>   # where viewers left, from YouTube Studio
```

In the stadium look, a match folder holds `match.json` (teams, kits, players, goals, stats, narration), `breakdown.py` (goal scenes both videos share),
`scenes.py`, `short.py`, `audio/` and `img/`. Output goes to its `out/`.

`examples/arsenal-3-2-man-united/` is a complete, real match: five goals, a VAR penalty, 21 long sections and an 8-part Short.
Read its `breakdown.py` before writing your first goal scene; it is the quality bar.
`examples/arsenal-2-4-real-madrid-bangla/` is the same for the flat look: four goals in Bangla, wide and vertical.
`examples/melbourne-0-1-auckland-data/` shows a passing network, a heat map and a goal at its recorded positions.

`scripts/` is sorted by step: `find/` (facts, videos, data), `story/` (script, storyboard page), `draw/` (the stadium look), `sound/`, `review/` and `publish/`. Scene files import by plain name, for example `from recipe import eyes`.

## Workflow

**Naming a match is a complete order.** Do all of this without asking in between, and stop only at the two marked places:

facts and at least five other videos → script → scenes with a free draft voice → storyboard page → **the user says okay** → final voice (**ask before spending credits**) → long video and Short → last of all: thumbnail prompts, titles, description and the time to post.

Each step is cheap to redo; the ones after it are not.

### 0. Start from what is known
If there is a `channel.md` next to the match folders, read it: it holds what earlier videos taught. If the user doesn't know what to make, or asks what works right now, use `topics` as in [references/learn.md](references/learn.md) and propose three ideas.
When the user gives a video they like, read [references/reference-video.md](references/reference-video.md), turn it into frame sheets and look at every sheet.
Take its ideas on order, pace, camera and graphics; make the pictures and words our own. No reference: skip this step.

### 1. Establish the facts
**"Make a video about Arsenal vs Man United" is a complete order.** Read [references/research.md](references/research.md) and do all of it without asking: find the match, run `research` for the YouTube videos, transcripts and photos, search the web for reports and stats, compare them, then write the script.
Find line-ups, shirt numbers, **the kit each side actually wore**, how every goal
was built, team and player stats, and **what analysts wrote about the tactics**. Confirm each goal's build-up in two match reports before animating it: a confident animation of a move that
never happened is the worst failure this skill can produce. Put every site used in `sources`, and every number you show in `facts` as `{"claim": "Shots 12-7", "url": "..."}`: `check` then warns about any stat on screen that no fact contains.

### 2. Study at least five videos
Read [references/study.md](references/study.md) and do it for every script: transcripts and pictures of at least five similar videos, and the highlights to check the goals. Put what you saw of each goal into its `checked` field; `check` then compares the drawing with it. Write down how they open, in which order they explain and what is on the screen. Follow their pattern, never their words.

### 3. Find the argument
Read [references/script.md](references/script.md). Decide the one tactical idea that explains the result. Then write the shot plan into `match.json` → `plan`: one line per section on why it is there,
what we see and the camera. Cut any section without a reason. Write five opening lines into `openings`, best first, as in [references/openings.md](references/openings.md): the result, what is surprising about it, one question, then the first tactical picture within 35 seconds. No greeting. Then write the voice-over into `match.json` → `narration`. Tell goals in the five steps of [references/recipe.md](references/recipe.md): why it was on, the mistake through the defender's eyes, the proof in metres, the fix side by side, the question. Every goal in a Short, the best one or two in a long video.
The first goal section starts within 90 seconds. Run `script` and read the whole voice-over in one go for contradictions and claims that go too far, as in [references/review.md](references/review.md).

### 4. Animate
Read [references/scenes.md](references/scenes.md). Fill in `match.json`, then write the scenes.
Time every graphic with `cue(sc, 'words the voice says')` rather than typed seconds, so nothing drifts when the voice changes.
No audio is needed yet: word timings are estimated from the narration. Check single moments with `still` as you go.
For the view through a player's eyes, distances and the two boards side by side, use `scripts/draw/recipe.py` as in [references/recipe.md](references/recipe.md). For a rewind that corrects the mistake, a shot map with xG, or a team changing shape, use the ready sections in [references/analysis.md](references/analysis.md).
If the user has match data, or wants a heat map, a passing network or measured positions, read [references/data.md](references/data.md). Never draw one of them without data.
For section order and lengths, see [references/long-video.md](references/long-video.md) and [references/short-video.md](references/short-video.md).

### 5. Review as an analyst, then the storyboard page
Run `check` until it reports 0 errors, and read its warnings: it also flags offside receivers, passes by a player without the ball and impossible sprints. Record the free draft voice (`voice`) and run `check` again. Look at every scene yourself, first for
anything that looks wrong and then against [references/review.md](references/review.md). Run `motion` on every goal, because stills hide bad movement. Fix only the part that is wrong.
Then read [references/storyboard.md](references/storyboard.md), run `page`, give the user the page and **wait for a yes** before paying for a voice or starting a full render.
Changing a frame now takes seconds; changing it later means a new render.

### 6. Final voice
Read [references/audio.md](references/audio.md). Only after the okay, and after the user has agreed to the credits: test two or three lines, then record scene by scene. Later changes re-record only the scene that changed.

### 7. Render and check the result
Render every format you chose. On 4 CPU cores expect roughly twice the running time of the video or more. An interrupted render resumes where it stopped.
`render` ends with a measurement of the file (`qc` repeats it): fix every ERROR and explain any warning you leave.
Then look at the output itself: a frame every few seconds, and close-together frames around each goal.

### 8. Last: thumbnail, title, description, time to post
Read [references/publishing.md](references/publishing.md) and fill in `thumbnail` and `post` in `match.json`: three thumbnail ideas, three titles, the summary, hashtags, search words and `when`.
`render` then writes `out/post_<format>.md` for every platform without being asked. For each thumbnail idea it makes a 2D reference picture from the video and a ready prompt for Google Nano Banana; the user makes the finished picture there. Don't render 3D thumbnails unless the user asks.

Deliver the MP4s, the reference pictures with their prompts, and `post_<format>.md`, and say on which day and at what time to post, in the user's time zone. The description lists the sources and says that player positions are reconstructed from match reports, or which data they come from.
Add an honest note on anything you could not verify.

### 9. After the upload
Tell the user that after two days or more they can download the audience retention file from YouTube Studio and give it to you. `retention` then names the sections and words where people left:
read [references/learn.md](references/learn.md), suggest the one change that matters most, and note it in `channel.md` for the next video.

## Rules that come from real mistakes

- **Never invent a number, quote or rating.** If a stat can't be sourced, leave it off the screen.
- **Name and shirt number on every player.** Viewers follow names, not dots.
- **Cartoon players.** In `stadium` and `flat`, the drawn ones with a big number: seen from high up, 3D-modelled footballers are harder to read. Close to the grass it is the other way round, which is what `toon3d` and `real3d` are for. The name is printed on the shirt, not on a label over the head: see scenes.md.
- **The picture shows what the voice says, at that moment.** No words on screen that nobody says, and no line that only makes sense after the next one.
- **Show what should have happened.** A mistake without its fix is only a recap. Distances are rebuilt from reports, so always "about" and whole metres.
- **Tactics first, stats as support.** A player stat strip during each goal; the full tables near the end.
- **No club crests, broadcast footage or press photos** unless the user has the rights. For a real clip at the start, see "Which clip" in [references/toon-3d.md](references/toon-3d.md). The engine draws coloured badges and cartoon portraits instead.
- **Something on screen from the first half-second** of every section. An empty pitch reads as a broken video.
