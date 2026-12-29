# Football Analysis Video Skill for Claude

**Name a match. Claude researches it, writes the script, animates every goal and gives you the finished video.** You also get thumbnail ideas, titles and the text to post.

Players, pitch and graphics are drawn in code, so there is no AI video generation. A film can open on a second or two of a real clip that turns into the drawing, if you have the right to use it.

| Start here | Learn more | For developers |
|---|---|---|
| [Videos](#videos)<br>[Quick start](#quick-start)<br>[Prompts for every video](#2-ask-for-a-video)<br>[What you need](#what-you-need) | [What you get](#what-you-get)<br>[Four looks](#four-looks)<br>[Real match data](#real-match-data)<br>[How it works](#how-it-works) | [The code](#the-code)<br>[Limits](#limits)<br>[Credits and rights](#credits-and-rights) |

## Videos

**Click a picture to watch a short piece with sound.**

### New: Three chances to stop Messi

<table>
<tr>
<td width="260"><a href="demo/three-chances-toon3d.mp4"><img src="demo/three-chances-toon3d.gif" width="240" alt="Three chances to stop Messi"></a></td>
<td>

**Real Madrid 2-3 Barcelona, 23 April 2017**

**It starts with a real clip.** Messi shoots, the picture stops, and he turns into a cartoon in the same pose. Then the story of the goal: you see it through Marcelo's eyes, a commentator calls it, and Messi shows his shirt to a silent Madrid stand.

This piece is 15 seconds of a 53-second Short in the **cartoon 3D look**, with draft voices.

<sub>Real clip, 1.4 seconds: [Barcelona 1-2 Real Madrid, 2 April 2016](https://www.youtube.com/watch?v=O_fisnpZzI4) by Real Madrid on YouTube, marked [CC BY](https://creativecommons.org/licenses/by/3.0/) there; cropped and turned into a drawing. It is an earlier match, not the goal in the story.</sub>

[Code of the film](skills/football-analysis-video/toon3d/example-three-chances) · [Test in the realistic 3D look](demo/three-chances-real3d.mp4)

</td>
</tr>
</table>

### New: real match data

<table>
<tr>
<td width="400"><a href="demo/match-data.mp4"><img src="demo/match-data.gif" width="380" alt="A passing network, a heat map and a goal at its recorded positions"></a></td>
<td>

**Melbourne Victory 0-1 Auckland FC, A-League, 2024-25**

Who passed to whom, where the scorer had the ball, and the goal with every player where he really stood. 42 seconds, with a draft voice.

[How to use it](#real-match-data)

</td>
</tr>
</table>

### Shorts, Reels and TikTok (9:16)

| [![Three goals, whose fault?](demo/three-goals-3d-short.gif)](demo/three-goals-3d-short.mp4) | [![How Chelsea beat the press](demo/chelsea-liverpool-short.gif)](demo/chelsea-liverpool-short.mp4) | [![How Arsenal beat Man United](demo/short-demo.gif)](demo/short-demo.mp4) |
|:-:|:-:|:-:|
| **Three goals, whose fault?**<br>Chelsea 3-0 Liverpool · 1:31 | **How Chelsea beat the press**<br>Chelsea 3-0 Liverpool · 2:55 | **How Arsenal beat Man United**<br>Arsenal 3-2 Man United · 2:57 |
| [![Ronaldo bicycle kick](demo/ronaldo-bicycle-kick.gif)](demo/ronaldo-bicycle-kick.mp4) | [![Four goals in Bangla](demo/bangla-short-demo.gif)](demo/bangla-short-demo.mp4) | |
| **How Ronaldo's bicycle kick works**<br>Juventus 0-3 Real Madrid · 2:49 | **Four goals, in Bangla**<br>Arsenal 2-4 Real Madrid · 0:27 | |

### YouTube (16:9)

| [![Arsenal 3-2 Man United](demo/long-demo.gif)](demo/long-demo.mp4) | [![Chelsea 3-0 Liverpool](demo/chelsea-liverpool-long.gif)](demo/chelsea-liverpool-long.mp4) |
|:-:|:-:|
| **Arsenal 3-2 Man United**<br>Full tactical analysis · 8:41 | **Chelsea 3-0 Liverpool**<br>One goal in the old and the new picture |
| [![Arsenal 2-4 Real Madrid board](demo/arsenal-real-madrid-board.gif)](demo/arsenal-real-madrid-board.mp4) | [![Liverpool 4-2 Bournemouth](demo/liverpool-bournemouth.gif)](demo/liverpool-bournemouth.mp4) |
| **Arsenal 2-4 Real Madrid**<br>On the tactics board · 3:23 | **Liverpool 4-2 Bournemouth**<br>Goal by goal · 3:31 |
| [![Ronaldo header](demo/ronaldo-header.gif)](demo/ronaldo-header.mp4) | [![Bangla wide clip](demo/bangla-long-demo.gif)](demo/bangla-long-demo.mp4) |
| **How long did Ronaldo hang in the air?**<br>Sampdoria 1-2 Juventus · 3:30 | **Arsenal 2-4 Real Madrid, in Bangla**<br>Four goals · 0:27 |

<details>
<summary><b>Which code made which video</b></summary>

| Video | Made with |
|---|---|
| Three chances to stop Messi | This skill, cartoon 3D look. The test clip is in the realistic 3D look |
| Melbourne 0-1 Auckland | This skill, stadium look, with SkillCorner open data. Faces and hair are invented |
| Arsenal 3-2 Man United, Chelsea 3-0 Liverpool (long videos and Shorts) | This skill, stadium look |
| Arsenal 2-4 Real Madrid in Bangla (wide and vertical) | This skill, flat look |
| Three goals, whose fault? | Our earlier browser version of the 3D look; its player bodies are the ones in `toon3d/` |
| Ronaldo's bicycle kick, Ronaldo's header | Our science videos, a separate 3D project |
| Liverpool 4-2 Bournemouth, Arsenal 2-4 Real Madrid on the board | Our first football videos, made before this skill |

</details>

## Quick start

### 1. Install

**In Claude Code**, run these two commands:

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

<details>
<summary>Or use Claude on the web or desktop</summary>

1. Download this repository and make a ZIP of the folder `skills/football-analysis-video`.
2. In Claude, open **Plugins → Add → Upload plugin** and choose the ZIP. In the older layout it is **Customize → Skills → + → Create skill → Upload a skill**.
3. Check that code execution is on under **Settings → Capabilities**.

A full 10-minute render is heavy work; Claude Code is the better place for it.

</details>

### 2. Ask for a video

**One skill makes every kind of football video below.** Only the prompt changes. The match name alone is enough:

```text
Arsenal vs Manchester United
```

For more control, copy a prompt, fill in the `<...>` parts and send it. Click a picture to watch an example with sound. The five full prompts stop at the storyboard page, so nothing is paid for and no full video is rendered before you say okay.

| Video | Size | Length | Prompt |
|---|---|---|---|
| Match analysis | 16:9 | 8:10 to 8:30 | [Match video](#match-video-why-was-it-won) |
| One goal, one mistake | 9:16 | 30 to 45 s | [Who would you blame?](#two-shorts-from-the-same-match-who-would-you-blame) |
| A manager or team style | 16:9 | 8:10 to 8:30 | [Team video](#team-video-what-is-this-manager-doing) |
| One tactic | 9:16 | 25 to 40 s | [Coach idea](#coach-idea-short-one-tactic-one-picture) |
| A famous goal | 9:16 | 50 to 60 s | [Cartoon 3D](#famous-goal-in-cartoon-3d) |
| Other languages, data, square and more | any | any | [More kinds of video](#more-kinds-of-video) |

#### Match video: why was it won?

<a href="demo/long-demo.mp4"><img src="demo/long-demo.gif" width="420" alt="Arsenal 3-2 Man United, full match analysis"></a>

**Example:** Arsenal 3-2 Man United, 50 seconds of an 8:41 video. It was made before this prompt, so the order of the parts differs.

Send it after the final whistle.

```text
<Team A> vs <Team B>, <date>. Make a YouTube video, 8:10 to 8:30 long, for my channel <channel name>.
Put my channel name on the screen and on the boards round the pitch.
Check every goal in the highlights before you draw it. If you can't watch one, tell me.
Find one tactical reason that explains the result, and start the first goal within 60 seconds.
Tell the two most useful goals in five steps: why, mistake, proof, fix, question.
Add one rewind and fix, one shape change and one shot map. Keep cards without the pitch under 20% of the time.
Use the free voice. Show me the storyboard page and wait for my okay.
```

#### Two Shorts from the same match: who would you blame?

<a href="demo/who-would-you-blame-short.mp4"><img src="demo/who-would-you-blame-short.gif" width="200" alt="Who had Caicedo? One goal in five steps"></a>

**Example:** Who had Caicedo? Chelsea 3-0 Liverpool, 32 seconds. All five steps of one goal, ending on the question. Positions are rebuilt from match reports, and who had to mark him is our guess.

Send it in the same chat as the match video.

```text
Make two YouTube Shorts from this match, 30 to 45 seconds each, one goal in each. Choose the two goals that teach the most.
Use the five steps. Show the mistake through the beaten defender's eyes, then what happened next to what was better.
End on a question about who should have stopped it, so that the Short runs back into its first line.
Show me the storyboard page and wait for my okay.
```

#### Team video: what is this manager doing?

**Example:** we have not made a full one yet. One part of it, a team changing shape, is the middle picture here: [rewind, shape change and shot map](demo/analysis.jpg).

```text
Make a YouTube video, 8:10 to 8:30 long, for my channel <channel name>: what has <manager> changed at <team>, and how do you beat it?
Leave out the score. Start with the question, then the idea in its simplest form, the shapes with and without the ball, and three steps with one scene each.
Prove it with two real moments from recent matches, with date and source. Then show how to beat it.
Every number needs a source. Use the free voice. Show me the storyboard page and wait for my okay.
```

#### Coach idea Short: one tactic, one picture

<a href="demo/coach-idea-short.mp4"><img src="demo/coach-idea-short.gif" width="200" alt="The pressing trap, explained with invented teams"></a>

**Example:** The pressing trap, 24 seconds, with invented teams and the free draft voice.

```text
Make a YouTube Short, 25 to 40 seconds: <how a pressing trap works>.
One idea only, with invented teams. Start on the pitch, then show it on the top-down tactics board.
End on a question. Show me the storyboard page and wait for my okay.
```

#### Famous goal in cartoon 3D

<a href="demo/three-chances-toon3d.mp4"><img src="demo/three-chances-toon3d.gif" width="200" alt="Three chances to stop Messi"></a>

**Example:** Three chances to stop Messi, 15 seconds of a longer Short. This one opens on a real clip; the prompt below asks for a 3D picture, which needs no clip rights.

```text
Make a YouTube Short, 50 to 60 seconds, in the cartoon 3D look: <player>'s goal in <Team A> <score> <Team B>, <date>.
Open on a 3D picture, not a real clip. Let me see the goal as <defender>, and show the chances to stop it.
Use the kits of that match and the celebration that really happened. End on a question.
Show me the storyboard page and wait for my okay.
```

#### More kinds of video

| You want | Say | Example |
|---|---|---|
| A long video and a Short | `Arsenal vs Manchester United, 20 December 2026. Make a 10-minute video for YouTube and a Short for TikTok.` | [Long](demo/long-demo.mp4) · [Short](demo/short-demo.mp4) |
| Every goal in a Short | `Make a YouTube Short in English on how Arsenal beat Man United 3-2. Cover every goal with a headline and a top-down tactics board.` | [Arsenal 3-2 Man United](demo/short-demo.mp4) |
| One goal, from the grass | `Make a Short of Messi's last goal in Real Madrid 2-3 Barcelona in the cartoon 3D look. I am Marcelo. Start from my clip.` | [Three chances](demo/three-chances-toon3d.mp4) |
| What should have happened | `Show how the second goal could have been stopped, and a shot map of who deserved to win.` | [Rewind and shot map, picture](demo/analysis.jpg) |
| A tactic, not a match | `Explain how a high press works, for Instagram Reels.` | [The pressing trap](demo/coach-idea-short.mp4) |
| Another language | `Make a short wide clip in Bangla of the four goals after 0-2 in Arsenal 2-4 Real Madrid. Use the flat look. Mark the mistake behind each goal.` | [Bangla, wide](demo/bangla-long-demo.mp4) |
| Real match data | `Use this data file: a passing network for the first half and a heat map of the scorer.` | [Melbourne 0-1 Auckland](demo/match-data.mp4) |
| A few seconds that look real | `Make the shot on goal in the realistic 3D look, 3 seconds. Show me three test pictures first.` | [Realistic 3D test](demo/three-chances-real3d.mp4) |
| Square video | `Make a square video of the winning goal in the flat look.` | None yet |


#### Before, during and after a video

| You want | Say |
|---|---|
| The next idea | `What should my next video be? Look at what works now for @FootballMadeSimple and @TheAthleticFC.` |
| Plan the week | `Plan next week for my channel: two long videos and five Shorts. Look up the fixtures and what works now for @FootballMadeSimple and @StatmanDave. Give me days and times in <city>.` |
| Research only | `Research Arsenal vs Manchester United first: videos, reports, stats and photos. Show me what nobody has explained. No video yet.` |
| A style you like | `Study this video first: <YouTube link>. Use its pacing and layout ideas for our Arsenal vs Spurs analysis.` |
| Change a shot | `Change shot 4: <what is wrong>. Keep the rest. Show me the page again.` |
| Finish the video | `Okay. Tell me how many ElevenLabs credits the final voice takes. After my yes, record it, render everything, and give me the thumbnail prompts, titles, description and time to post in <city>.` |
| Learn from the last one | `Here is the audience retention file from YouTube Studio. Where did viewers leave, and what should I change?` |
| Learn every Monday | `Here are the audience retention files of last week's videos. Name the weakest section of each and the one thing to change next week. Write it in channel.md.` |

#### Size and language

**Name the platform and the size follows.**

| You say | You get |
|---|---|
| YouTube | 1920x1080, about 10 minutes, with chapters |
| YouTube Shorts, Instagram, Reels, TikTok, Facebook | 1080x1920, up to 3 minutes |
| Instagram feed, Facebook feed | 1080x1350 |
| Square | 1080x1080, in the flat look |

**Name the language** and voice, captions and on-screen text follow it. Bangla and most European languages work in every look. For Arabic, Urdu, Hindi, Chinese, Japanese and most others, Claude uses the flat look, which downloads the right font by itself and writes right to left where needed.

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

## What you get

| | |
|---|---|
| **Analysis** | Every goal explained: why the space was there, whose mistake it was, and what he should have done. Freeze-frames, passing lanes, shape changes, shot map and expected goals, with the source named |
| **Picture** | Every player with name and number, in the kit colours they really wore, bending, turning and jumping like players |
| **Storyboard page** | Every shot with pictures, voice, camera and timing, for you to approve before anything slow or paid happens |
| **Checks** | Wrong scores, offside passes, impossible sprints and claims to verify. Each goal is compared with what the highlights show: who scored, off which post, past whom. Then the size, length and sound of the finished file |
| **Ready to post** | Up to three thumbnail ideas with prompts, three titles, description with chapters and sources, hashtags, a pinned comment and the best time to post |
| **After the upload** | Where viewers left, down to the words, and a notebook of what each video taught |

![Three thumbnail ideas](demo/thumbnail.jpg)

*Thumbnails rendered in 3D by the skill itself. The style comes from a look at 36 football analysis videos with 100,000 to 1.3 million views. No thumbnail can promise views.*

## Four looks

Say the name of a look in your prompt. Without one, Claude uses stadium.

| Look | Best for | What it looks like | Say |
|---|---|---|---|
| **Stadium** | Full 10-minute videos, stats and tactics boards | 3D stadium seen from above, cartoon players, shot map, rewind and fix | nothing, it is the default |
| **Cartoon 3D** (new) | One goal told in under a minute | Clean drawn players on the grass, recorded runs and shots, a real clip that turns into 3D, the view through a player's eyes, a crowd that sings or falls silent, goal banner and celebration | "in the cartoon 3D look" |
| **Realistic 3D** (new) | A few seconds that should look real | Natural people, shirts that move, real grass, a full stand at night | "in the realistic 3D look" |
| **Flat** | Goal clips up to about 5 minutes, square video, Arabic, Hindi, Chinese and more | Clean flat drawings | "in the flat look" |

**How long it takes** on 4 processor cores: a 50-second film in cartoon 3D needs about 10 minutes. Realistic 3D needs about 9 minutes for one second of video.

![Six pictures of the cartoon 3D look: the change from a clip, the coach in front of the crowd, the view of a defender, the strike, Messi holding up his shirt, and the yellow card](demo/toon3d.jpg)

*Cartoon 3D*

<details>
<summary><b>See the realistic 3D look and the stadium look</b></summary>

![The realistic 3D look next to an early version of the cartoon one](demo/real3d.jpg)

*Realistic 3D, next to an early version of cartoon 3D*

![One goal in five steps: the free man, the defender's view, the distance, and wrong and right side by side](demo/recipe.jpg)

*Stadium: one goal in five steps*

![Rewind and fix, a shape change, and the shot map with expected goals](demo/analysis.jpg)

*Stadium: rewind and fix, a shape change, and the shot map*

</details>

## Real match data

Without data, Claude rebuilds positions from match reports. With a data file it shows what was measured:

| | |
|---|---|
| **Heat map** | Where a player or a team had the ball, with the number of touches and the share in each third |
| **Passing network** | The eleven at their average positions, with a thicker line for more passes. It stops at the first substitution, so no place mixes two players |
| **Real positions** | A move or a goal replayed from tracking data, or players measured in metres from one picture of the main camera |

![A passing network, one pair lit up, a heat map, and a goal at its recorded positions](demo/match-data.jpg)

| Say | You need |
|---|---|
| `Use this data file: a passing network for the first half and a heat map of the scorer.` | A file from SkillCorner or StatsBomb, or your own count as a small table |
| `Measure where everybody stood in this picture.` | One sharp frame from the main camera |

**There is no free, licensed passing or tracking data for current top-league matches.** [SkillCorner](https://github.com/SkillCorner/opendata) gives away a few A-League matches under the MIT licence. [StatsBomb's open data](https://github.com/statsbomb/open-data) has many older matches, but not for videos that earn money. The skill warns you about that, and never draws a heat map or a network from a guess. More in the [data guide](skills/football-analysis-video/references/data.md).

## How it works

1. **Facts.** Claude finds reports, line-ups, kits and stats, and checks each goal in two match reports and in the highlights.
2. **Other videos.** It studies how at least five similar YouTube videos open and explain.
3. **Script.** It writes its own commentary around one tactical idea.
4. **Storyboard page**, with a free voice. **You say okay or name the shots to change.** Nothing has cost anything yet.
5. **Final voice** with ElevenLabs, after telling you how many credits it takes.
6. **Render and check** the video.
7. **Thumbnail, titles, description and time to post.** You upload.

<details>
<summary><b>Let Claude read transcripts and study reference videos</b></summary>

YouTube refuses transcripts and downloads to cloud servers. On your own computer, or with the Claude in Chrome extension, Claude can read them. Without them it works from the reports and stats, and says so.

To let Claude study a video you like, install the free downloader [yt-dlp](https://github.com/yt-dlp/yt-dlp):

```bash
python -m pip install -U "yt-dlp[default,deno]"
```

ffmpeg puts frames from start to end on sheets, and Claude notes the order, pacing, camera and graphics. It uses those ideas; the drawings, script and facts are always new. If you already have the file, give Claude that instead of a link.
Download only videos you have permission to use; YouTube's terms restrict downloading.

</details>

## The code

```text
skills/football-analysis-video/
├── SKILL.md            the workflow Claude follows
├── references/         guides Claude opens when it needs them
├── scripts/            the stadium look
│   ├── fav.py          the one command for everything below and for the flat look
│   ├── find/           match videos, reports, topics, reference videos, match data, positions
│   ├── story/          opening lines, the script on one page, the storyboard page
│   ├── draw/           pitch, players, camera, graphics, stats, heat maps, passing networks
│   ├── sound/          draft voice, mix
│   ├── review/         facts, goals against the highlights, the finished file
│   └── publish/        thumbnails, titles, description
├── flat-style/         the flat look
├── toon3d/             the cartoon 3D look, with a finished 50-second film
├── real3d/             the realistic 3D look for Blender, with three scenes of the same film
├── assets/             fonts and the starter match
└── examples/           three real matches to learn from
demo/                   the clips and pictures on this page
tests/                  python -m unittest discover tests · node --test tests/flat-style.test.mjs
```

<details>
<summary><b>Run it without Claude</b></summary>

```bash
cd skills/football-analysis-video
python scripts/fav.py --help                                                           # every command
python scripts/fav.py storyboard --match examples/arsenal-3-2-man-united               # PDF of all 21 sections
python scripts/fav.py storyboard --match examples/arsenal-3-2-man-united --format tiktok
python scripts/fav.py page --match examples/arsenal-3-2-man-united                     # the storyboard as a web page
python scripts/fav.py storyboard --match examples/arsenal-2-4-real-madrid-bangla       # the flat look
python scripts/fav.py render --match examples/melbourne-0-1-auckland-data              # heat map, passing network and real positions
python scripts/fav.py new my-match                                                     # start your own, or add --style flat
python scripts/fav.py render --match my-match --format shorts                          # the video, its thumbnail and the text to post
python toon3d/example-three-chances/shots.py sheet out.jpg 0.9 14.6 17.6 36.1          # the cartoon 3D look
python real3d/example-three-chances/film.py 10 0,22,44                                 # three pictures in the realistic 3D look
```

The examples have no voice or sound files, so they render silent.

</details>

## Limits

- **Without a data file, positions are rebuilt** from match reports, and there is no heat map or passing network. For current top-league matches no free file exists.
- **Only in the stadium look:** the five steps, rewind and fix, the shot map, heat maps, passing networks, stats and the tactics boards.
- **The two new 3D looks** don't run through `fav.py` yet. Claude writes their shots in Python, as in the examples.
- **You upload.** Claude gives you the files and the text to paste.

## Credits and rights

Apart from the 1.4-second clip named below, this repo contains no club crests, player photos or match footage. It isn't affiliated with any club or league. Add only images, clips and audio you have the right to publish.

| What | Source and licence |
|---|---|
| Code | [MIT License](LICENSE) |
| Real clip at the start of "Three chances" | [Real Madrid's YouTube channel](https://www.youtube.com/watch?v=O_fisnpZzI4), marked Creative Commons Attribution by the channel. Not covered by the MIT license. That mark is all we checked: league and broadcaster may hold rights too, so check before you use it in a video of your own |
| Match data of Melbourne 0-1 Auckland | [SkillCorner open data](https://github.com/SkillCorner/opendata), MIT, copyright SkillCorner. Licence text next to the data |
| Fonts Anton, Barlow, Hind Siliguri | SIL Open Font License, included next to them |
| Player bodies in `toon3d/` and `real3d/` | [MakeHuman](https://github.com/makehumancommunity/makehuman) base mesh and targets, CC0 |
| Recorded movement | The data used in this project was obtained from [mocap.cs.cmu.edu](http://mocap.cs.cmu.edu). The database was created with funding from NSF EIA-0196217 |
| Downloaded by the flat look, not in this repo | Noto fonts (SIL Open Font License), [HyperFrames](https://www.npmjs.com/package/hyperframes) (Apache 2.0), [GSAP](https://gsap.com/standard-license) (its own free licence) |
| Voices and sounds in the demos | [ElevenLabs](https://try.elevenlabs.io/syfa7uhbvs8u), or the free model Kokoro in "Three chances", "Real match data", "Who had Caicedo?" and "The pressing trap". Not covered by the MIT license |

**Sources of the facts**

- **Three chances:** The Irish Times, Malay Mail, ESPN, football-espana.net, Sky Sports, fcbarcelona.com, GOAL, CBS Sports
- **Bangla clips:** Arseblog News and realmadrid.com
- **Example stats, ratings and quotes:** FootballFanCast, ESPN, FotMob, Sportsdunia, and a Sky Sports interview via Arseblog and beIN Sports
