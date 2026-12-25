# Football Analysis Video Skill for Claude

Name a match. Claude does the research, then makes the storyboard, the tactical video, a thumbnail prompt and the text to post with it.

It looks through YouTube videos, match reports and stats, finds the reason the match was won, writes the commentary, animates every goal and renders the MP4.
The players, pitch and graphics are drawn in code, so there is no AI video generation and no broadcast footage.

## Demos and prompts

**Click a preview to watch with sound.** Under each is a prompt for that kind of video. Voice, crowd, music and effects were made with [ElevenLabs](https://try.elevenlabs.io/syfa7uhbvs8u) (referral link).

### 1. YouTube video, in English

[![English long video](demo/long-demo.gif)](demo/long-demo.mp4)

*Arsenal 3-2 Man United. 50 seconds from an 8:41 video.*

```text
Make a full tactical analysis of Arsenal 3-2 Man United for YouTube, in English.
Explain why each goal happened and show the player stats.
```

### 2. YouTube Short, in English

[![English Short](demo/short-demo.gif)](demo/short-demo.mp4)

*Arsenal 3-2 Man United. 46 seconds from a 2:57 Short.*

```text
Make a YouTube Short in English on how Arsenal beat Man United 3-2.
Cover every goal with a headline and a top-down tactics board.
```

### 3. Wide clip of the goals, in Bangla

[![Bangla wide clip](demo/bangla-long-demo.gif)](demo/bangla-long-demo.mp4)

*Arsenal 2-4 Real Madrid. A 27-second clip of four goals, not a full match video.*

```text
Make a short wide clip in Bangla of the four goals after 0-2 in Arsenal 2-4 Real Madrid.
Use the flat look. Bangla voice, captions, player names and numbers. Mark the mistake behind each goal.
```

### 4. Vertical clip for Reels and TikTok, in Bangla

[![Bangla vertical clip](demo/bangla-short-demo.gif)](demo/bangla-short-demo.mp4)

*The same four goals in 9:16.*

```text
Make the same Bangla clip for Instagram Reels and TikTok, in the flat look.
```

## Two looks, one skill

| | Stadium (default) | Flat |
|---|---|---|
| See it in | Demos 1 and 2 | Demos 3 and 4 |
| Style | 3D stadium, cartoon players, top-down tactics board | Clean flat drawings |
| Best for | Full 10-minute videos, player stats, tables | Goal clips, videos up to about 5 minutes, square video |
| Languages | English, Bangla, most European languages | Almost any, including Arabic, Urdu and Hebrew |
| Extra to install | Nothing | Node.js 22+ and Google Chrome |

Say "in the flat look" or "in the stadium look" in your prompt. Without that, Claude uses stadium. Everything else works the same in both: platforms, storyboard, checks, thumbnail and posting text.

## Name the platform, get the right size

| You say | You get |
|---|---|
| YouTube | 1920x1080, about 10 minutes, with chapters |
| YouTube Shorts, Instagram, Reels, TikTok, Facebook | 1080x1920, up to 3 minutes |
| Instagram feed, Facebook feed | 1080x1350 |
| Square | 1080x1080, in the flat look |

## Ready to post, automatically

Every finished video comes with its own package. You don't have to ask for it:

- **Thumbnail prompts**: up to three ideas, each with a 2D reference picture from the video and a ready prompt for Google Nano Banana
- **When to post**: day and time, with the reason
- **Three titles**, built around the tactical idea
- **A description or caption** with chapters, goals and sources, plus hashtags, YouTube tags and a pinned comment
- **The right length and number of hashtags** for YouTube, Shorts, Instagram, TikTok or Facebook

![Three thumbnail ideas](demo/thumbnail.jpg)

*These three were rendered in 3D by the skill itself, which it still does if you ask.*

The style comes from a look at 36 football analysis videos with 100,000 to 1.3 million views: one big face, one moment on the pitch, one to three words. The notes are in the skill, so Claude doesn't have to search again. No thumbnail can promise views.

## One match name is enough

"Make a video about Arsenal vs Man United" starts all of this without another question:

1. Finds the match, and the YouTube videos about it. An older meeting with the same score is left out
2. Studies at least five of them, transcript and pictures: how they open, in which order they explain, what is on the screen
3. Searches match reports, line-ups, team and player stats, and tactical write-ups
4. Finds photos with a free licence, with the credit ready for the description
5. Compares everything, then writes its own script. Sentences that are too close to another video are named

Transcripts need your own computer or your own Chrome (with the Claude in Chrome extension), because YouTube refuses them to cloud servers. Without them Claude works from the reports and stats, and says so.

## Keep viewers, and learn from every video

- **The whole script on one page**, with every number and every "never" or "nobody" listed to check, and a warning when the first goal comes too late
- **Five opening lines** to choose from, printed in the storyboard. They follow the big analysis channels: the result, what is surprising about it, one question, then straight to the tactics
- **What to make next**: "Which videos work for @FootballMadeSimple and @TheAthleticFC right now?" Claude compares each video with what that channel usually gets, and proposes three ideas
- **Where viewers leave**: download the audience retention file from YouTube Studio and give it to Claude. It names the section, the second and the words, such as "3:12, Head-to-head: lost 4.1"
- **A channel notebook**: what each video taught, read again before the next one

## What else you get

- **Tactics, not highlights**: freeze-frames, passing lanes, open space, defensive lines, runs nobody tracked
- **Every goal in five steps**: why the space was there, the mistake through the beaten defender's eyes, the gap in metres, what he should have done side by side, and a question for the comments
- **Rewind and fix**: the goal runs backwards to the mistake, then plays again with the right decision
- **Shot map and expected goals**: every shot on the pitch, and a line showing who had the better chances
- **Shape changes**: a team sliding from one formation to the next, with the ball, without it and after substitutions
- **Every player with name and number on the shirt**, in the kit colours they really wore. No labels floating over the picture; a small arrow marks the player the voice talks about
- **Players that move like players**: bending knees, jumps, turns, shadows on the grass and a ball that rolls. When play stops, the pitch goes darker and the player in question stays bright
- **Player and match stats**, with the source named
- **A storyboard page to approve** before anything slow or paid happens: every shot with pictures, voice line, sound, music mood, camera, animation, captions and timing, plus a character sheet
- **A shot plan first**: why each section is there, before anything is written or drawn
- **Checks** for a wrong score, offside passes, impossible sprints and text that doesn't fit the match, and a check of the finished file for size, length, sound and a black or stuck picture

![One goal in five steps: the free man, the defender's view, the distance, and wrong and right side by side](demo/recipe.jpg)

![Rewind and fix, a shape change, and the shot map with expected goals](demo/analysis.jpg)

## Use it with Claude

### Claude Code

Run these two commands inside Claude Code:

```text
/plugin marketplace add shahporancse/football-analysis-video-skill
/plugin install football-analysis-video@football-analysis
```

Or copy the skill in by hand:

```bash
git clone https://github.com/shahporancse/football-analysis-video-skill.git
mkdir -p ~/.claude/skills
cp -r football-analysis-video-skill/skills/football-analysis-video ~/.claude/skills/
```

### Claude on the web or desktop

1. Download this repository and make a ZIP of the folder `skills/football-analysis-video`.
2. In Claude, open **Plugins → Add → Upload plugin** and choose the ZIP. In the older layout it is **Customize → Skills → + → Create skill → Upload a skill**.
3. Check that code execution is on under **Settings → Capabilities**.

A full 10-minute render is heavy work; Claude Code is the better place for it.

### Then just ask

The match name is enough. Claude finds the videos, reports, stats and photos, and writes the script:

```text
Arsenal vs Manchester United
```

**Say more when you want something special**

```text
Arsenal vs Manchester United, 20 December 2026. Make a 10-minute video for YouTube and a Short for TikTok.
```

```text
Research Arsenal vs Manchester United first: YouTube videos and their transcripts, match reports, stats and photos.
Show me what everybody says, what they disagree on, and what nobody has explained. Then write the script. No video yet.
```

```text
Show how the second goal could have been stopped, and a shot map of who deserved to win.
```

```text
Make a Short about Bangladesh vs India in Bangla: voice, captions and all the text on screen.
```

**Not about one match**

```text
Explain how a high press works, for Instagram Reels.
```

```text
Why does Barcelona's high line keep getting beaten? Use real examples from this season.
```

**Follow a style you like**

```text
Study this video first: <YouTube link>. Use its pacing and layout ideas for our Arsenal vs Spurs analysis.
```

**Before and after the video**

```text
What should my next video be? Look at what works now for @FootballMadeSimple and @TheAthleticFC.
```

```text
Read the whole script once more like an analyst. What is wrong, repeated or not proven?
```

```text
Here is the audience retention file from YouTube Studio. Where did viewers leave, and what should I change?
```

### What happens next

1. Claude collects reports, line-ups, kits, stats and photos, checks each goal in two match reports, and studies at least five similar YouTube videos.
2. It writes its own commentary around one tactical idea.
3. It sends you a storyboard page with a free voice. **You say okay or name the shots to change.** Nothing has cost anything yet.
4. It records the final voice with ElevenLabs, scene by scene, after telling you how many credits it takes.
5. It renders the long video and the Short, and checks them.
6. Last come the thumbnail prompts, titles, description, hashtags, and the day and time to post. You upload.

## Choose the language

Name the language in your prompt. Voice, captions and on-screen text all follow it. Bangla and most European languages work in both looks.
For Arabic, Urdu, Hindi, Chinese, Japanese and most others, Claude uses the flat look, which downloads the right font by itself and writes right to left where needed.

## Learn from a reference video

Give Claude a YouTube link to a video you like, and it studies the style before making yours:

1. [yt-dlp](https://github.com/yt-dlp/yt-dlp), a free downloader, saves the video **on your computer**.
2. ffmpeg takes frames from start to end and puts them on sheets with their times.
3. Claude looks at the sheets and notes the order, pacing, camera and graphics.
4. It uses those ideas in your storyboard. The drawings, script and facts are always new.

```bash
python -m pip install -U "yt-dlp[default,deno]"
```

Run this in Claude Code on your own computer: YouTube usually blocks downloads from cloud servers. If you already have the video file, give Claude that instead of a link.
Download only videos you have permission to use; YouTube's terms restrict downloading.

## What you need

- Python 3.10+ and [ffmpeg](https://ffmpeg.org/download.html)
- `pip install -r skills/football-analysis-video/scripts/requirements.txt`
- For the flat look: [Node.js](https://nodejs.org) 22 or newer and Google Chrome. The first run downloads its fonts and video tools through npm
- For YouTube reference videos (optional): yt-dlp, which needs Python 3.11+
- For the thumbnail: Google Nano Banana (in Gemini), with the prompt Claude gives you. Only if you want Claude to render it in 3D itself: `pip install bpy` ([Blender](https://www.blender.org) as a Python package, for Python 3.13)
- For the free draft voice: `pip install kokoro-onnx`. It runs on your computer in English, Spanish, French, Italian, Portuguese and Hindi
- For the final voice and sound: the ElevenLabs connector in Claude, with credits on your account ([sign up here](https://try.elevenlabs.io/syfa7uhbvs8u), referral link). Another text-to-speech tool works too if it gives word timings. Without one you still get storyboards and silent videos.

## Try it without Claude

```bash
cd skills/football-analysis-video
python scripts/fav.py storyboard --match examples/arsenal-3-2-man-united          # PDF of all 21 sections
python scripts/fav.py storyboard --match examples/arsenal-3-2-man-united --format tiktok
python scripts/fav.py storyboard --match examples/arsenal-2-4-real-madrid-bangla       # the flat look
python scripts/fav.py page --match examples/arsenal-3-2-man-united                # the storyboard as a web page
python scripts/fav.py new my-match                                                # start your own, or add --style flat
python scripts/fav.py render --match my-match --format shorts                       # the video, its thumbnail and the text to post
```

The examples have no voice or sound files, so they render silent.

## What's inside

```text
skills/football-analysis-video/
├── SKILL.md         the workflow Claude follows
├── references/      the two looks, platforms, languages, topics, reference videos, research, publishing, script writing, scene writing, openings, a goal in five steps, rewinds and shot maps, learning from results, audio, review checklist
├── scripts/         the stadium renderer, and fav.py, the one command for both looks
├── flat-style/      the flat renderer
├── assets/          fonts and the starter match
└── examples/        two real matches to learn from, one in each look
demo/                the four clips and pictures above
tests/               node --test tests/flat-style.test.mjs, and python -m unittest discover tests
```

## What it can't do yet

- Heat maps, passing networks and real tracking data. Player positions are rebuilt from match reports, and shot angles are approximate.
- The five steps with the defender's view and the two boards, rewind and fix, the shot map, player stat strips, the top-down tactics board and videos about a tactic instead of a match are only in the stadium look.
- Upload for you. You get the files and the text to paste.

## Rights

The code is under the [MIT License](LICENSE). The Anton, Barlow and Hind Siliguri fonts are under the SIL Open Font License, included next to them.
The flat look downloads Noto fonts (SIL Open Font License), [HyperFrames](https://www.npmjs.com/package/hyperframes) (Apache 2.0) and [GSAP](https://gsap.com/standard-license) (its own free licence). They are not part of this repo.
The demo voice and sounds were generated with [ElevenLabs](https://try.elevenlabs.io/syfa7uhbvs8u) and are not covered by the MIT license.

This repo contains no club crests, player photos or match footage, and isn't affiliated with any club or league. Add only images and audio you have the right to publish.
Match facts for the Bangla clips: Arseblog News and realmadrid.com. Example stats: FootballFanCast, ESPN, FotMob. Ratings: Sportsdunia. Quotes: Sky Sports interview, via Arseblog and beIN Sports.
