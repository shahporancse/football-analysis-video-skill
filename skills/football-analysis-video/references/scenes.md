# Writing scenes

Contents: [Scene basics](#scene-basics) · [Time](#time) · [Players and ball](#players-and-ball) · [Camera](#camera) · [Graphics on the pitch](#graphics-on-the-pitch) · [Graphics on the screen](#graphics-on-the-screen) · [match.json](#matchjson) · [A goal, step by step](#a-goal-step-by-step)

## Scene basics

```python
from kit import *

def goal1():
    sc = mk('goal1', voice_at=0.5, tail=2.2, title="GOAL 1  ·  23'", sub='WINGER  ·  THE FREE MAN')
    ...
    return sc
```

`mk` reads the voice line of that name, sets the length to `voice_at + voice + tail`, and adds the title chip. Leave a `tail` of about 2 s after a goal for the celebration.

**Pitch in metres:** x 0-105, y 0-68. y = 0 is the far touchline and y = 68 the near one. Goals span y 30.3-37.7. Penalty areas reach x 16.5 and 88.5, y 13.8-54.2.
Pick one direction for the home side (usually towards x = 105) and keep it for the whole video, even though the teams changed ends: viewers lose the thread otherwise.

## Time

All times are narration seconds; 0 is when the voice starts.

- `cue(sc, 'nobody presses')` returns when those words begin; `n=2` for the second time they are said; `end=True` for when they finish. It raises an error if the voice never says them.
- **Freeze-frame:** `sc.warp` maps scene time to match time as `(scene, match)` points. This holds match time at 3.7 from 3.7 s to 9.6 s, then carries on:
  `sc.warp = [(-10, -10), (3.7, 3.7), (9.6, 3.7), (1000, 1000 - 5.9)]`. A gentler slope gives slow motion.
- Player tracks, the ball, poses and `sc.ripple` use **match time**. The camera, graphics, sounds, score changes and flashes use **scene time**. After a freeze of `f` seconds, scene = match + f. Mixing these up is the most common bug: the ball crosses the line but the banner comes six seconds later.

## Players and ball

| Call | Does |
|---|---|
| `sc.P('rice', (t, x, y), ...)` | Track through these points, smoothly. Two keys under 0.05 s apart make a cut |
| `idle_team(sc, {pid: (x, y)}, t0, t1, amp=0.5, seed=0)` | Everyone shuffles around a position. Good for shapes and backgrounds |
| `sc.move(pid, (t, x, y), ...)` | Add keys to an existing track |
| `sc.pose(t0, t1, pid, 'kick')` | `kick`, `jump`, `celebrate`, `idle`; then rotation in degrees (70 = a dive) and lift in metres |

The run, the turn of the body, bending knees and elbows, the lean at speed and the shadows come from the track by themselves. Give a kick about 0.5 s, with the ball leaving in the second half of it. A `jump` with a lift needs about 0.7 s; a longer one stays in the air, which is right for a wall during a freeze.
| `sc.hold(t0, t1, pid)` | Ball at his feet |
| `sc.kick(t0, t1, a, b, peak, za, zb)` | Pass or shot between players or points; `peak` is the height of the arc, `za`/`zb` the height at each end |
| `sc.ripple[105] = t` | Net bulges on the goal at that x |

Speeds: a jog is 3-4 m/s, a sprint 8, a driven pass 15-20, a shot 25+. Off-ball defenders should keep moving; frozen ones look broken.
A shot that scores: `kick` to just past the line (x 105.4), then a second short `kick` to drop the ball in the net.

## Camera

`sc.cam` is a list of `(scene time, target x, target y, distance, height, field of view, sideways offset)`, eased between keys.

| Shot | distance, height, fov |
|---|---|
| Whole stadium | 110, 62, 42 |
| Team shape | 62-66, 42-46, 46 |
| Attacking third | 46-54, 26-38, 38-42 |
| Finish | 32-40, 14-21, 36 |

Aim at the space being discussed rather than at the ball.

## Graphics on the pitch

`sc.add(type=..., t0=, t1=, col=, ...)`. Points can be `(x, y)` or a player id, which then follows him. Colours: `YEL` ball and key player, `CYAN` runs and space, `RED` mistakes, `GREEN` freedom. Keep those meanings fixed.

| type | Needs | Use for |
|---|---|---|
| `arrow` | `a`, `b`, optional `bend`, `dashed`, `grow` (or `pts=curve(a, b, bend)`) | Solid = ball, dashed = run |
| `zone` | `poly`, `pulse=True` | Open space |
| `circle` | `p`, `r` | Time and room around a player |
| `ring` | `p` | "Watch him" |
| `line` | `pts` (list of players) | A back four, a midfield bank |
| `band` | `a`, `b` (two lists of players) | The gap between two lines |
| `tag`, `pulse_tag` | `p`, `text`, `z` height, `bg`, `fg` | A short label, 2-4 words |
| `measure` | `a`, `b`, optional `at` (0-1, where the label stands) | How far apart two players are, in whole metres: "ABOUT 5 M" |
| `eye` | `p` | Ball-watching: draws his line of sight |
| `xmark` | `p` | Not done, not tracked |

`sc.highlights.append((t0, t1, pid))` puts a small yellow arrow over the head of the player the voice talks about, and keeps that player bright when a freeze darkens the rest. Players named in an arrow, ring, circle or line stay bright too.

**Names are on the shirts**, above the number, and no text floats over the players: labels over the heads get in the way, most of all at a crowded corner. So highlight the one player the voice names, and use the short name fans use (`VAN DIJK`, not `VIRGIL VAN DIJK`). `"names": "above"` in `match.json` brings the labels over the heads back; they then make room for each other, and `sc.labels = {ids}` limits them.

On the Short's top-down board, add `board_at=(x, y)` or `board_off=(dx, dy)` to a tag that would cover a player.

## Graphics on the screen

`sc.addh(type=..., t0=, t1=, ...)`: `freeze`, `slowmo`, `goal` (`team`, `text`), `callout` (`text`, `y`, `bg`), `kinetic` (`lines=[(t, text, colour)]`), `sub` (`team`, `on`, `off`),
`formation` (`team`, `name`, `text`, `side`), `stats` (`rows`), `table` (`rows`), `var` (`text`, `decide`), `title`, `endcard` (`cands`, `sub_at`), and `custom` with `fn(img, st, o)` for anything else.
The five steps of a goal, the view through a player's eyes and the two boards side by side: [recipe.md](recipe.md). Ready-made sections for a rewind, a shot map and shape changes: [analysis.md](analysis.md).
For custom cards use the helpers in `kit.py`: `A` (fade), `panel`, `paste`, `pill`, `photo` (falls back to a cartoon portrait), `badge`, `put_text`.
Text gets smaller by itself rather than run off its panel, and `put_text(..., width=300)` keeps it inside a column. If it gets hard to read, use fewer words.

Also: `sc.score`, `sc.minute`, `sc.score_changes.append((t, (1, 0)))`, `sc.minute_changes = [(t, "49'")]`, `sc.flashes`, `sc.crowd_excite`, `sc.dim` (darken behind cards),
`sc.sfx.append((t, 'kick', gain_db))`, `sc.show_players = False`, `sc.labels = 'none'`.

The captions sit at the bottom (y 940-1000) and the stat strip at y 746-900: keep callouts out of both.

## match.json

- `players`: id → `team`, `number`, `name`, `gk`, and `look` = `[skin, hair colour, hair style]`. Look at photos of the player from this season; a wrong skin colour is a bad mistake, and the numbers don't run from light to dark.
  Skin: 0 light, 1 light tan, 2 tan, 3 brown, 4 dark brown, **5 light**. Hair: 0 dark brown, 1 black, 2 brown, 3 light brown, 4 near black, 5 blond. Style: 0 short, 1 cropped close, 2 long.
- `kit`: `shirt`, `sleeve`, `shorts`, `socks`, `number`, optional `trim` (shoulder stripe), `accent` (used behind white text when the shirt is white or
  yellow, so give the club's darker colour), `ui` (overrides the shade used for bars on dark cards). Crowd and boards follow the shirts automatically.
- `strips`: scene name → the player stat strip: `t0`, `t1`, `pid`, `tag`, up to three `stats`, optional `extra`. Call `add_strip(sc)` in the scene.
- `player_size`: how big the players are drawn, 1.0 by default. They are already drawn larger than life in wide shots so they stay visible on a phone; try 1.15 for bigger, 0.85 for more space in a crowded box.
- `openings`: first lines to choose from, see [openings.md](openings.md).
- `goals`: in order, with `at` in minutes for the Short's tracker (`"own": true` for an own goal, credited to the `team` that gets it). The tracker runs to 120 when a goal came in extra time; set `"extra_time": true` if there was extra time without a goal. `sources`: every site used. `facts`: `{claim, url}` for the numbers shown; `check` compares them with the strips and stats tables. `narration`: the voice-over by section. `plan`: why each section is there, see [script.md](script.md), and with which words the steps of a goal start (`recipe`), see [recipe.md](recipe.md). `shots`, `xg`, `shots_source`: the shot map, see [analysis.md](analysis.md).

## A goal, step by step

1. Write the chain from your research: Rice (45, 37) → diagonal → Tzolis (83, 10) → Gabriel heads back → Tzolis shoots, far corner.
2. Place the defending block first; its shape is the point. Then the attackers.
3. Key the ball, then make the receivers arrive with it, not before.
4. Freeze on the moment of the mistake, draw one idea, release. For a goal in five steps: [recipe.md](recipe.md).
5. Finish: shot, ripple, flash, crowd, score change, banner, all at the same instant (`goal` in scene time).
6. `still` at the freeze, at the pass and at the goal. Check them against the match report.
