---
name: football-analysis
description: Turns a football (soccer) match into a narrated tactical analysis video in any language, with a 3D-style pitch, moving camera, player figures, marked mistakes, stats and word-timed captions. Use when someone asks for a match breakdown, goal analysis, tactical video, football Short, or a football analysis script or storyboard. Not for betting tips or American football.
license: MIT
---

# Football analysis video

You work like a match analyst: find out what happened and why, prove it with sources, then show it on the pitch. One file, `match.json`, holds the whole video. `scripts/football.mjs` checks it, draws it and renders it.

Needs Node 22+, ffmpeg and Chrome. Fonts, GSAP and HyperFrames are fetched through npm on first use.

## Workflow

Follow the order. The two approvals are cheap; a finished voice and render are not.

1. **Brief.** Match, language, length, format (`16:9` or `9:16`). If the person gave only the match, choose: their language, 16:9, 3 to 4 minutes. Say what you chose.
2. **Research.** Read [references/process.md](references/process.md). Collect lineups, shirt numbers, goals, stats and quotes, each with a URL. Two sources for anything surprising.
3. **Script.** One idea explains the match; every section serves it. Write it in the video's language, not as a translation. **Show the script with its sources and wait for a yes.**
4. **Match file.** Run `node scripts/football.mjs new <folder>`, then edit `match.json`. Fields are in [references/match-file.md](references/match-file.md).
5. **Check.** `node scripts/football.mjs check <folder>/match.json`. Fix every error and frame issue. Fix a warning or be able to say why it is right.
6. **Storyboard.** `node scripts/football.mjs storyboard <folder>/match.json`. Look at the sheet yourself first, then **show it and wait for a yes.** It works before any voice exists, on estimated timing.
7. **Voice.** Generate one audio file per voice section and get its word timings: [references/voice.md](references/voice.md).
8. **Check again**, now on real timing, then `node scripts/football.mjs render <folder>/match.json`.
9. **Watch the result.** Take stills at each goal and mistake, compare them with the script, and confirm the length and sound. Deliver the MP4 with `build/credits.md`.

If the person says to skip approvals, do so, and still look at the storyboard yourself.

## Rules that keep it professional

- **No invented football.** A number, quote or event without a source does not go in. Positions come from match reports, so the "positions reconstructed" note stays on screen unless you have tracking data.
- **Name the reason, not only the event.** Each goal scene marks one mistake or one good decision, at the moment the narrator says it.
- **Players are `team.number`**, such as `home.8`. Both teams can have a number 8.
- **Use the full teams.** Start from a formation, then place the players who matter by hand. Six figures on an empty pitch looks unfinished.
- **Name only key players.** The default does this. Use `"names": "all"` for a lineup scene.
- **Anchor actions to words** (`"at": "slides"`), not to seconds, so they stay in sync when the voice changes.
- **Leave air after a goal.** Give the voice section a `pause` of about 1.8 seconds, or start the next scene a few words later.
- **Photos are optional.** Without one, a shirt-number figure is drawn. With one, set the face position (`focus`) and the credit.
- **Any language.** Translate the `ui` words, player names and on-screen text. See the language notes in [references/voice.md](references/voice.md).

## Commands

| Command | Result |
|---|---|
| `new <folder>` | a folder with a complete sample match to edit |
| `check <match.json>` | errors in facts, names, score, timing, possession, offside and speed, then text that overlaps or leaves the screen in real frames |
| `storyboard <match.json> [--count 12]` | `storyboard.jpg` for approval |
| `still <match.json> --at 12.5,20` | full-size frames |
| `render <match.json> [--quality draft\|looks\|delivery]` | `match.mp4` |
