# match.json in the flat look

`fav.py new <folder> --style flat` gives you a complete working example. Paths are relative to the match file.

## Top level

| Field | Meaning |
|---|---|
| `title`, `language`, `format` | `language` is a code such as `en`, `bn`, `es`, `ar`, `pt-BR`. `format` is `16:9`, `9:16`, `4:5` or `1:1`; `fav.py --format` replaces it |
| `thumbnail` | `{"long": [{"at": 13, "lines": ["1 v 1"], "player": "away.10", "mood": "worried"}], "short": {...}}`; `at` is seconds of film, a list makes options to test. Left out: picked from the film's marks |
| `openings` | First lines to choose from, best first, as in `references/openings.md` of the skill: a list, or `{"long": [...], "short": [...]}` |
| `post` | Titles, summary, question, hashtags and search phrases, as in `references/publishing.md` of the skill |
| `digits` | `latin` (default) or `native` for scores and minutes in the language's own digits |
| `result`, `info` | `[home, away]`, and a line for the score card |
| `ui` | `goal`, `fulltime`, `reconstructed`. Required for every language except English |
| `boards` | text on the advertising boards, such as the channel name |
| `lead`, `gap`, `tail` | seconds before the voice, between sections and after it |
| `fullTime` | length of the timeline, 90 by default. Use 120 for extra time |
| `colors` | optional `accent`, `mistake`, `good`, `info`, `panel`, `grass`, `grass2` |
| `captions` | `false` turns them off |

## teams

```json
"home": {
  "name": "Rivertown", "short": "RIV", "color": "#1d4ed8", "keeper": "#f59e0b",
  "shorts": "#ffffff", "socks": "#1d4ed8", "sleeve": "#ffffff", "numberColor": "#ffffff",
  "players": [ { "n": 1, "name": "Adler" }, { "n": 10, "name": "Ivers",
    "photo": { "src": "photos/ivers.jpg", "focus": [0.5, 0.2], "zoom": 1.8, "credit": "Author, licence, link" } } ]
}
```

- The first 11 players start: goalkeeper first, then the formation from the back, each line from the team's **right to left**. For 4-2-3-1: GK, RB, RCB, LCB, LB, two midfielders, RW, AM, LW, ST. Substitutes follow.
- `focus` is the centre of the face, from 0 to 1 across and down the photo. `zoom` above 1 crops closer.
- `skin` and `hair` colours of a figure are optional and neutral by default.

## facts

`{ "id": "shots", "claim": "Shots: Rivertown 14, Lakeside 9", "url": "https://..." }`

Every stats row, quote and numbered player card names its `fact`. The numbers shown must appear in the claim.

## voice

`{ "id": "goal", "text": "...", "audio": "voice/goal.mp3", "words": "voice/goal.words.json", "pause": 1.8 }`

Sections play in order. Without `audio` and `words`, timing is estimated. `pause` replaces `gap` after that section.

## Time

Any `at` inside a scene can be:

- `2.5`: seconds from the start of the scene
- `"slides"`: when that word is spoken in the scene's voice section
- `{ "word": "ball", "nth": 2, "plus": -0.2 }`: the second "ball", 0.2 s early
- `{ "beat": "through", "plus": 0.1 }`: after the beat with that `id` ends (`"edge": "start"` for its start)

## scenes

Common fields: `id`, `type`, `voice`, and `from` (a time in the voice section, for the second and later scenes of the same section). A scene lasts until the next one begins. `"cut": "hard"` removes the wipe.

| Type | Fields |
|---|---|
| `title` | `lines: [{ text, at, accent, size }]`, optional `photo`, `cta: { text, at }` |
| `score` | uses `result`, `info`, team names |
| `stats` | `title`, `source`, `rows: [{ label, home, away, unit, fact, at }]` |
| `players` | `title`, `cards: [{ who, text, fact, at }]`, two to five |
| `quote` | `text`, `by`, `fact`, optional `photo` |
| `play` | below |

## play scenes

The pitch is 105 x 68 metres. `[0, 0]` is the far left corner; `y` grows towards the camera. The left goal is at `[0, 34]`, the right goal at `[105, 34]`, the penalty spots at `x` 11 and 94.

```json
{ "id": "winner", "type": "play", "voice": "goal", "minute": "63'", "title": "The line steps up",
  "attack": "right", "score": [1, 1], "ball": "home.6", "camera": { "on": "ball", "view": 62 },
  "setup": {
    "home": { "shape": "4-2-3-1", "line": 42, "depth": 32, "width": 50, "at": { "9": [69, 38] } },
    "away": { "shape": "4-4-2", "line": 27, "depth": 22, "width": 44 } },
  "beats": [] }
```

- `attack` is the direction the **home** team plays: `right` or `left`.
- `line` is how far the last line stands from its own goal, `depth` the distance from there to the front line, `width` how wide the block is, `shift` moves it up or down. `at` places single players; `players` picks another eleven after substitutions.
- `score` is the score before the scene. `names`: `key` (default), `all` or `none`; `show` adds names.
- Players without their own run shift with the ball.

### beats

| `do` | Fields |
|---|---|
| `pass` | `from`, `to` (player or `[x, y]`), `dur`, `height` in metres for a lofted ball, `tone`, `keep` (seconds the line stays), `setPiece: true` for corners and throw-ins |
| `shot` | `from`, `to` (just past the line, such as `[105.8, 31]`), `z` height at the goal, `header: true`, `dur` |
| `goal` | `who`, `score` after it, `own: true` for an own goal, `dur` |
| `move` | `who`, `to` as `[x, y]` or a path `[[x, y], ...]`, `dur`, `trail: true` for a dashed run |
| `shape` | `team`, `shape`, `line`, `depth`, `width`, `dur`: the whole team shifts |
| `mark` | `who` or `spot: [x, y]`, `text`, `tone`, `dur` |
| `zone` | `rect: [x0, y0, x1, y1]`, `text`, `tone`, `dur` |
| `line` | `x`, or `from` and `to`; `text`, `tone`, `dur` |
| `link` | `who: [players]`: a line that follows them, such as the back four |
| `camera` | `on` (`ball`, `pitch`, a player or `[x, y]`), `view` metres across, `tilt`, `yaw` |
| `freeze` | `dur`: drains the colour to stress a moment |

`tone` is `mistake`, `good`, `info` or `key`.

## audio

```json
"audio": { "music": { "file": "sound/bed.mp3", "volume": 0.13 }, "ambience": { "file": "sound/crowd.mp3" },
  "sfx": { "goal": "sound/roar.mp3", "transition": "sound/whoosh.mp3", "kick": "sound/kick.mp3", "mark": "sound/pop.mp3" } }
```

Every entry is optional. Effects are placed on the matching beats for you. Music and ambience repeat until the video ends. The final mix is levelled to -14 LUFS.
