# Football Analysis Video Skill for Claude

Name a match. Claude does the research, writes the script, animates every goal and gives you a finished video with the thumbnail prompt and the text to post.

It looks through YouTube videos, match reports and stats, and finds the reason the match was won. The players, pitch and graphics are drawn in code, so there is no AI video generation and no broadcast footage.

**Contents:** [Videos made with it](#videos-made-with-it) · [Install](#install) · [Ask for a video](#ask-for-a-video) · [Four looks](#four-looks) · [What you get](#what-you-get) · [How it works](#how-it-works) · [What you need](#what-you-need) · [Try it without Claude](#try-it-without-claude) · [What's inside](#whats-inside) · [Limits](#what-it-cant-do-yet) · [Rights](#rights)

## Videos made with it

**Click a picture to watch with sound.** Each clip is a short piece of the real video.

### YouTube Shorts, Reels and TikTok (9:16)

| | | |
|:-:|:-:|:-:|
| [![Three chances](demo/three-chances-toon3d.gif)](demo/three-chances-toon3d.mp4) | [![Three goals, whose fault?](demo/three-goals-3d-short.gif)](demo/three-goals-3d-short.mp4) | [![Ronaldo bicycle kick](demo/ronaldo-bicycle-kick.gif)](demo/ronaldo-bicycle-kick.mp4) |
| **Three chances to stop Messi**<br>Real Madrid 2-3 Barcelona, 2017<br>Cartoon 3D look, 15 of 50 seconds, draft voices | **Three goals, whose fault?**<br>Chelsea 3-0 Liverpool<br>1:31, you are the defender | **How Ronaldo's bicycle kick works**<br>Juventus 0-3 Real Madrid, 2018<br>2:49, science of one goal |
| [![Chelsea Liverpool Short](demo/chelsea-liverpool-short.gif)](demo/chelsea-liverpool-short.mp4) | [![English Short](demo/short-demo.gif)](demo/short-demo.mp4) | [![Bangla vertical clip](demo/bangla-short-demo.gif)](demo/bangla-short-demo.mp4) |
| **How Chelsea beat the press**<br>Chelsea 3-0 Liverpool<br>Stadium look, 2:55 | **How Arsenal beat Man United**<br>Arsenal 3-2 Man United<br>Stadium look, 2:57 | **Four goals, in Bangla**<br>Arsenal 2-4 Real Madrid<br>Flat look, 27 seconds |

### YouTube (16:9)

| | |
|:-:|:-:|
| [![Arsenal 3-2 Man United](demo/long-demo.gif)](demo/long-demo.mp4) | [![Chelsea 3-0 Liverpool](demo/chelsea-liverpool-long.gif)](demo/chelsea-liverpool-long.mp4) |
| **Arsenal 3-2 Man United**, full tactical analysis<br>Stadium look, 8:41 | **Chelsea 3-0 Liverpool**, one goal in the old and the new picture<br>Stadium look |
| [![Ronaldo header](demo/ronaldo-header.gif)](demo/ronaldo-header.mp4) | [![Liverpool 4-2 Bournemouth](demo/liverpool-bournemouth.gif)](demo/liverpool-bournemouth.mp4) |
| **How long did Ronaldo hang in the air?**<br>Sampdoria 1-2 Juventus, 2019, 3:30 | **Liverpool 4-2 Bournemouth**, goal by goal<br>3:31 |
| [![Arsenal 2-4 Real Madrid board](demo/arsenal-real-madrid-board.gif)](demo/arsenal-real-madrid-board.mp4) | [![Bangla wide clip](demo/bangla-long-demo.gif)](demo/bangla-long-demo.mp4) |
| **Arsenal 2-4 Real Madrid**, on the tactics board<br>3:23 | **The same match, in Bangla**<br>Flat look, 27 seconds |

<details>
<summary>Which code made which video</summary>

| Video | Made with |
|---|---|
| Arsenal 3-2 Man United (long, 6-minute version and Short), Chelsea 3-0 Liverpool (long and Short) | this skill, stadium look |
| Arsenal 2-4 Real Madrid in Bangla (wide and vertical) | this skill, flat look |
| Three chances to stop Messi | this skill, cartoon 3D look, the whole film: [`toon3d/example-three-chances`](skills/football-analysis-video/toon3d/example-three-chances). [Test scenes in the realistic 3D look](demo/three-chances-real3d.mp4): [`real3d/example-three-chances`](skills/football-analysis-video/real3d/example-three-chances) |
| Three goals, whose fault? | our earlier browser version of the 3D look; its player bodies are the ones in `toon3d/` |
| Ronaldo's bicycle kick, Ronaldo's header | our science videos, a separate 3D project |
| Liverpool 4-2 Bournemouth, Arsenal 2-4 Real Madrid on the board | our first football videos, made before this skill |

</details>

## Install

**Claude Code.** Run these two commands inside it:

```text
/plugin marketplace add shahporancse/football-analysis-video-skill
/plugin install football-analysis-video@football-analysis
```

<details>
<summary>Or copy the skill in by hand</summary>

```bash
git clone https://github.com/shahporancse/football-analysis-video-skill.git
mkdir -p ~/.claude/skills
cp -r football-analysis-video-skill/skills/football-analysis-video ~/.claude/skills/
```

</details>

**Claude on the web or desktop**

1. Download this repository and make a ZIP of the folder `skills/football-analysis-video`.
2. In Claude, open **Plugins → Add → Upload plugin** and choose the ZIP. In the older layout it is **Customize → Skills → + → Create skill → Upload a skill**.
3. Check that code execution is on under **Settings → Capabilities**.

A full 10-minute render is heavy work; Claude Code is the better place for it.

## Ask for a video

The match name is enough:

```text
Arsenal vs Manchester United
```

| You want | Say |
|---|---|
| A long video and a Short | `Arsenal vs Manchester United, 20 December 2026. Make a 10-minute video for YouTube and a Short for TikTok.` |
| One goal, from the grass | `Make a Short of Messi's last goal in Real Madrid 2-3 Barcelona in the realistic 3D look. I am Marcelo. Start from my clip.` |
| Every goal in a Short | `Make a YouTube Short in English on how Arsenal beat Man United 3-2. Cover every goal with a headline and a top-down tactics board.` |
| Another language | `Make a short wide clip in Bangla of the four goals after 0-2 in Arsenal 2-4 Real Madrid. Use the flat look. Mark the mistake behind each goal.` |
| Research only | `Research Arsenal vs Manchester United first: videos, reports, stats and photos. Show me what nobody has explained. No video yet.` |
| What should have happened | `Show how the second goal could have been stopped, and a shot map of who deserved to win.` |
| A tactic, not a match | `Explain how a high press works, for Instagram Reels.` |
| A style you like | `Study this video first: <YouTube link>. Use its pacing and layout ideas for our Arsenal vs Spurs analysis.` |
| The next idea | `What should my next video be? Look at what works now for @FootballMadeSimple and @TheAthleticFC.` |
| Learn from the last one | `Here is the audience retention file from YouTube Studio. Where did viewers leave, and what should I change?` |

**Name the platform and the size follows**

| You say | You get |
|---|---|
| YouTube | 1920x1080, about 10 minutes, with chapters |
| YouTube Shorts, Instagram, Reels, TikTok, Facebook | 1080x1920, up to 3 minutes |
| Instagram feed, Facebook feed | 1080x1350 |
| Square | 1080x1080, in the flat look |

**Name the language** and voice, captions and on-screen text follow it. Bangla and most European languages work in every look. For Arabic, Urdu, Hindi, Chinese, Japanese and most others, Claude uses the flat look, which downloads the right font by itself and writes right to left where needed.

## Four looks

| | Stadium (default) | Realistic 3D (new) | Cartoon 3D (new) | Flat |
|---|---|---|---|---|
| Style | 3D stadium, cartoon players, tactics board | Natural people, recorded runs and shots, shirts that move, real grass, a full stand at night | Clean drawn look, cameras on the grass, recorded runs and shots, the kits of that match | Clean flat drawings |
| Best for | Full 10-minute videos, stats, tables | The final version of a short scene that should look real | One goal told in under a minute | Goal clips up to about 5 minutes, square video |
| Special | Shot map, rewind and fix, five steps of a goal | About 9 minutes of work for one second of video | Change from a real clip into 3D, view through a player's eyes, a drawn flash at the strike, about 10 minutes of work for a 50-second film | Right-to-left scripts, fonts for almost any language |
| Extra to install | Nothing | Blender as a Python package (bpy), SciPy and OpenCV, through pip | moderngl and OpenCV, through pip | Node.js 22+ and Google Chrome |

Say "in the flat look", "in the cartoon 3D look" or "in the realistic 3D look" in your prompt. Without that, Claude uses stadium.

**Cartoon 3D:** the change from a clip, the run, the view of a defender, the empty ring, the strike and the question at the end.

![Six pictures of the cartoon 3D look](demo/toon3d.jpg)

**Realistic 3D:** the same moments before and after.

![The realistic 3D look next to an early version of the cartoon one](demo/real3d.jpg)

## What you get

**The analysis**

- **Tactics, not highlights**: freeze-frames, passing lanes, open space, defensive lines, runs nobody tracked
- **Every goal in five steps**: why the space was there, the mistake through the beaten defender's eyes, the gap in metres, what he should have done side by side, and a question for the comments
- **Rewind and fix**: the goal runs backwards to the mistake, then plays again with the right decision
- **Shot map and expected goals**, shape changes, player and match stats, with the source named

**The picture**

- **Every player with name and number on the shirt**, in the kit colours they really wore. A small arrow marks the player the voice talks about
- **Players that move like players**: bending knees, jumps, turns, shadows and a ball that rolls. When play stops, the pitch goes darker and the player in question stays bright

**Before you publish**

- **A storyboard page to approve** before anything slow or paid happens: every shot with pictures, voice, sound, camera, captions and timing
- **The whole script on one page**, with every number and every "never" or "nobody" listed to check, and five opening lines to choose from
- **Checks** for a wrong score, offside passes, impossible sprints, text that doesn't fit the match, and the size, length and sound of the finished file

**Ready to post**, with every video and without asking

- Up to three **thumbnail ideas**, each with a reference picture and a ready prompt for Google Nano Banana
- **Three titles**, a **description** with chapters, goals and sources, hashtags, YouTube tags and a pinned comment
- **When to post**: day and time, with the reason

**After the upload**

- **Where viewers left**: the section, the second and the words, such as "3:12, Head-to-head: lost 4.1"
- **A channel notebook**: what each video taught, read again before the next one

![One goal in five steps: the free man, the defender's view, the distance, and wrong and right side by side](demo/recipe.jpg)

![Rewind and fix, a shape change, and the shot map with expected goals](demo/analysis.jpg)

![Three thumbnail ideas](demo/thumbnail.jpg)

*These three thumbnails were rendered in 3D by the skill itself, which it still does if you ask. The style comes from a look at 36 football analysis videos with 100,000 to 1.3 million views. No thumbnail can promise views.*

## How it works

1. **Facts.** Claude finds the match, the reports, line-ups, kits, stats and free photos, and checks each goal in two match reports.
2. **Other videos.** It studies at least five similar YouTube videos: how they open, in which order they explain, what is on the screen.
3. **Script.** It writes its own commentary around one tactical idea. Sentences too close to another video are named.
4. **Storyboard page**, with a free voice. **You say okay or name the shots to change.** Nothing has cost anything yet.
5. **Final voice** with ElevenLabs, scene by scene, after telling you how many credits it takes.
6. **Render and check** the long video and the Short.
7. **Thumbnail prompts, titles, description, hashtags, and the time to post.** You upload.

<details>
<summary>Transcripts and reference videos need your own computer</summary>

YouTube refuses transcripts and downloads to cloud servers. On your own computer, or with the Claude in Chrome extension, Claude can read them. Without them it works from the reports and stats, and says so.

To let Claude study a video you like, install the free downloader [yt-dlp](https://github.com/yt-dlp/yt-dlp):

```bash
python -m pip install -U "yt-dlp[default,deno]"
```

ffmpeg puts frames from start to end on sheets, and Claude notes the order, pacing, camera and graphics. It uses those ideas; the drawings, script and facts are always new. If you already have the file, give Claude that instead of a link.
Download only videos you have permission to use; YouTube's terms restrict downloading.

</details>

## What you need

| For | Install |
|---|---|
| Everything | Python 3.10+, [ffmpeg](https://ffmpeg.org/download.html), `pip install -r skills/football-analysis-video/scripts/requirements.txt` |
| Cartoon 3D look | `pip install -r skills/football-analysis-video/scripts/requirements-toon3d.txt`. Linux or Windows; no graphics card needed |
| Realistic 3D look | `pip install -r skills/football-analysis-video/scripts/requirements-real3d.txt`, with Python 3.13. No graphics card needed, but it takes time |
| Flat look | [Node.js](https://nodejs.org) 22+ and Google Chrome. The first run downloads its fonts and video tools through npm |
| Free draft voice | `pip install kokoro-onnx`: English, Spanish, French, Italian, Portuguese and Hindi |
| Final voice and sound | The ElevenLabs connector in Claude, with credits on your account ([sign up here](https://try.elevenlabs.io/syfa7uhbvs8u), referral link). Another text-to-speech tool works if it gives word timings |
| Thumbnail | Google Nano Banana (in Gemini), with the prompt Claude gives you. Or `pip install bpy` ([Blender](https://www.blender.org) as a Python package, for Python 3.13) to render it in 3D |
| YouTube reference videos | yt-dlp, which needs Python 3.11+ |

Without a voice tool you still get storyboards and silent videos.

## Try it without Claude

```bash
cd skills/football-analysis-video
python scripts/fav.py storyboard --match examples/arsenal-3-2-man-united               # PDF of all 21 sections
python scripts/fav.py storyboard --match examples/arsenal-3-2-man-united --format tiktok
python scripts/fav.py storyboard --match examples/arsenal-2-4-real-madrid-bangla       # the flat look
python scripts/fav.py page --match examples/arsenal-3-2-man-united                     # the storyboard as a web page
python scripts/fav.py new my-match                                                     # start your own, or add --style flat
python scripts/fav.py render --match my-match --format shorts                          # the video, its thumbnail and the text to post
python toon3d/example-three-chances/shots.py sheet out.jpg 0.9 14.6 17.6 36.1          # the cartoon 3D look
python real3d/example-three-chances/film.py 10 0,22,44                                 # three pictures in the realistic 3D look
```

The examples have no voice or sound files, so they render silent.

## What's inside

```text
skills/football-analysis-video/
├── SKILL.md         the workflow Claude follows
├── references/      looks, platforms, languages, research, script, scenes, openings, audio, publishing, review
├── scripts/         the stadium renderer, and fav.py, the one command for the stadium and flat looks
├── flat-style/      the flat renderer
├── toon3d/          the cartoon 3D renderer, with a finished example
├── real3d/          the realistic 3D renderer for Blender, with three shots of the same example
├── assets/          fonts and the starter match
└── examples/        two real matches to learn from
demo/                the clips and pictures above
tests/               node --test tests/flat-style.test.mjs, and python -m unittest discover tests
```

## What it can't do yet

- Heat maps, passing networks and real tracking data. Player positions are rebuilt from match reports, and shot angles are approximate.
- The five steps, the two boards, rewind and fix, the shot map, stat strips, the tactics board and videos about a tactic are only in the stadium look.
- `fav.py` doesn't run the two 3D looks from the grass yet. Claude writes its shots as Python functions, as in the example.
- Upload for you. You get the files and the text to paste.

## Rights

The code is under the [MIT License](LICENSE). The Anton, Barlow and Hind Siliguri fonts are under the SIL Open Font License, included next to them.
The bodies in `toon3d/` and `real3d/` are made from the [MakeHuman](https://github.com/makehumancommunity/makehuman) base mesh and targets, released as CC0.
The recorded movement in `real3d/`, also used by `toon3d/`: the data used in this project was obtained from [mocap.cs.cmu.edu](http://mocap.cs.cmu.edu). The database was created with funding from NSF EIA-0196217.
The flat look downloads Noto fonts (SIL Open Font License), [HyperFrames](https://www.npmjs.com/package/hyperframes) (Apache 2.0) and [GSAP](https://gsap.com/standard-license) (its own free licence). They are not part of this repo.
Voices and sounds in the demos were generated with [ElevenLabs](https://try.elevenlabs.io/syfa7uhbvs8u) or, in "Three chances", with the free model Kokoro. They are not covered by the MIT license.

This repo contains no club crests, player photos or match footage, and isn't affiliated with any club or league. Add only images, clips and audio you have the right to publish.
Match facts for the Bangla clips: Arseblog News and realmadrid.com. Example stats: FootballFanCast, ESPN, FotMob. Ratings: Sportsdunia. Quotes: Sky Sports interview, via Arseblog and beIN Sports.
Facts for "Three chances": The Irish Times, Malay Mail, ESPN, football-espana.net, Sky Sports, fcbarcelona.com. Player positions are our reconstruction.
