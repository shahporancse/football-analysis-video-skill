# Football Analysis Video Skill for Claude

Tell Claude a match. Get a tactical breakdown video: about 10 minutes for YouTube, plus a vertical Short.

Claude researches the match, finds the tactical reason it was won, writes the commentary, animates every goal and renders the MP4s.
The players, pitch and graphics are all drawn in Python, so there is no AI video generation and no broadcast footage.

## Demo

Both were made with this skill from a real match. **Click a preview to open the video with sound.** Under each is a prompt that asks Claude for that kind of video.

The commentator voice, crowd, music and sound effects were all made with [ElevenLabs](https://elevenlabs.io).

### 1. Long video for YouTube, 16:9

Language: **English**

[![Long video demo](demo/long-demo.gif)](demo/long-demo.mp4)

```text
Make a full tactical analysis video of Arsenal 3-2 Man United, 20 December 2026.
Long version for YouTube, in English. Explain why each goal happened and show the player stats.
Show me the storyboard before you render.
```

### 2. Tactical Short, 9:16

Language: **English**

[![Short demo](demo/short-demo.gif)](demo/short-demo.mp4)

```text
Make a vertical Short in English, under 3 minutes, on how Arsenal beat Man United 3-2.
Cover every goal with a headline and a top-down tactics board.
Show me the storyboard before you render.
```

## What you get

- **Both formats from one set of scenes**: 1920x1080 and 1080x1920
- **Tactics, not highlights**: freeze-frames, passing lanes, open space, defensive lines, runs nobody tracked
- **Every player with name and number**, in the kit colours they really wore
- **Player and match stats**, with the source named
- **A storyboard to approve** before anything slow or paid happens
- **Captions timed to the voice**, crowd and effects mixed to YouTube's loudness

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

Use the two prompts above with your own match, or for example:

```text
Make a tactical analysis video of last night's Liverpool vs Chelsea match. Long version and a Short.
```

```text
Make only a Short about why Barcelona's high line kept getting beaten yesterday.
```

```text
Make a Short about Bangladesh vs India in Bangla: voice, captions and all the text on screen.
```

```text
Study this video first: <YouTube link>. Use its pacing and layout ideas for our Arsenal vs Spurs analysis.
```

### What happens next

1. Claude looks up the line-ups, kits, goals and stats, and checks each goal in two match reports.
2. It writes the commentary around one tactical idea.
3. It sends you a storyboard PDF. **You say okay or ask for changes.**
4. It adds the voice, renders both videos and checks them.

## Choose the language

Name the language in your prompt. The demos above are in English. Bangla works out of the box, with its own font included, and so do most European languages.
Other scripts need a font file added to the match folder. Right-to-left scripts such as Arabic are not supported yet.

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
- For YouTube reference videos (optional): yt-dlp, which needs Python 3.11+
- For the voice and sound: the [ElevenLabs](https://elevenlabs.io) connector in Claude, with credits on your account. Another text-to-speech tool works too if it gives word timings. Without one you still get storyboards and silent videos.

## Try it without Claude

```bash
cd skills/football-analysis-video
python scripts/fav.py storyboard --match examples/arsenal-3-2-man-united          # PDF of all 20 sections
python scripts/fav.py storyboard --match examples/arsenal-3-2-man-united --short
python scripts/fav.py new my-match                                                # start your own
python scripts/fav.py render --match my-match --short
```

The example has no voice or sound files, so it renders silent.

## What's inside

```text
skills/football-analysis-video/
├── SKILL.md         the workflow Claude follows
├── references/      languages, reference videos, research, script writing, scene writing, audio, review checklist
├── scripts/         the renderer (fav.py is the command)
├── assets/          fonts and the starter match
└── examples/        a complete real match to learn from
demo/                the two clips above
```

## Rights

The code is under the [MIT License](LICENSE). The Anton, Barlow and Hind Siliguri fonts are under the SIL Open Font License, included next to them.
The demo voice and sounds were generated with [ElevenLabs](https://elevenlabs.io) and are not covered by the MIT license.

This repo contains no club crests, player photos or match footage, and isn't affiliated with any club or league. Add only images and audio you have the right to publish.
Example stats: FootballFanCast, ESPN, FotMob. Ratings: Sportsdunia. Quotes: Sky Sports interview, via Arseblog and beIN Sports.
