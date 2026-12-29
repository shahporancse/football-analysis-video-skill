# Real match data: heat maps, passing networks, real positions

Most matches have no free tracking or passing data, and then positions stay rebuilt from reports. When there is a file, use it: the three graphics here show measured facts instead of a reconstruction.

Contents: [What to use](#what-to-use) · [Where data comes from](#where-data-comes-from) · [Files](#files) · [Heat map](#heat-map) · [Passing network](#passing-network) · [A move at its real positions](#a-move-at-its-real-positions) · [Positions from one picture](#positions-from-one-picture) · [Rules](#rules)

## What to use

| The user has | Do |
|---|---|
| A provider's file (SkillCorner, StatsBomb, or a tracking table) | `fav.py data` |
| Nothing, but one player or one phase matters | Count it yourself in the highlights or the full match and write `events.csv` by hand. Say "in the highlights" on the screen when that is all you counted |
| A picture from the main camera | `fav.py positions` gives the metres of everybody in it |
| Nothing at all | No heat map and no network. Never draw one from a report or a guess |

## Where data comes from

Looked up in December 2026. Read the licence again before you publish, and say in the answer which one applies.

| Source | What | May you use it in a video that earns money? |
|---|---|---|
| [SkillCorner open data](https://github.com/SkillCorner/opendata) | Positions of all players ten times a second, passes and runs, for a few A-League matches 2024-25 | Yes, MIT licence. Name SkillCorner |
| [StatsBomb open data](https://github.com/statsbomb/open-data) | Every pass and shot of many older matches, World Cups and Messi's league seasons | Not without their written yes: the agreement is for non-commercial use, and it asks for their logo. `data` and `check` both say so |
| Opta, Wyscout and others | Current league matches | Only with the user's own contract |

There is no free, licensed passing or tracking data for current top-league matches. Don't take it from a website's hidden files.

## Files

```bash
python SKILL/scripts/fav.py data --match <folder> --file <id>_dynamic_events.csv --about <id>_match.json                       # SkillCorner: passes and touches
python SKILL/scripts/fav.py data --match <folder> --about <id>_match.json --frames <id>_tracking_extrapolated.jsonl --from 63:38 --to 63:47   # positions of one move, up to 60 seconds
python SKILL/scripts/fav.py data --match <folder> --file <id>.json                                                          # StatsBomb events
```

The folder needs its `match.json` first: players are matched by shirt number, and new ones are written to `data/players.json` for you to copy over.

- `data/events.csv`: `minute,half,team,player,type,x,y,to,end_x,end_y,ok`. One row for each pass, shot or touch. **Both teams attack towards x = 105, and y = 0 is the attackers' left.**
- `data/track.csv`: `t,player,x,y,z` for one short move, on the pitch of the scenes (home attacks x = 105, y = 68 is the near touchline). `player` is `ball` for the ball.
- `data/source.json`: `name`, `licence`, `note` (printed on every graphic) and `commercial`. `check` warns when it is missing or says no.

`examples/melbourne-0-1-auckland-data/` uses all three in 40 seconds: Melbourne Victory 0-1 Auckland FC, real data, both formats. Read its `breakdown.py`.

## Heat map

```python
from maps import heat_map
heat_map(sc, 0.4, sc.duration, 'a27', note='One of them was the goal')          # a player, or 'home' / 'away'; minutes=(0, 45) for one half
```

It shows touches, not where he ran. A short stay on one side lights up as much as a long one, so give the number of touches with it (it is on the card). Fewer than about 20 touches make a pattern look stronger than it is: say the number, not "always". Under 5 it refuses.

## Passing network

```python
from maps import pass_network
pass_network(sc, 0.4, sc.duration, 'home', focus=[(6.2, 11.0, ('h4', 'h28'), 'THE LEFT SIDE BUILDS')])
```

The eleven at their average positions, a line for each pair with three or more completed passes, thicker for more. It ends at the first substitution by itself, because later the average mixes two men in one place. `focus` lights one player or one pair while the voice talks about it.
An average is not a formation: a winger who changes sides stands in the middle. Look at both halves before you call somebody central.

## A move at its real positions

```python
from matchdata import track
end = track(sc, 1.0)          # everybody and the ball from track.csv, starting one second into the scene
```

Kicks, headers, freezes, eyes and cameras are added as in any other scene. Tracking data knows places, not feet: which foot and which post still come from the highlights. Positions of players outside the TV picture are estimated by the provider; say so when the argument rests on one of them.

## Positions from one picture

```bash
python SKILL/scripts/fav.py positions --picture frame.jpg --points points.json --out <folder>
```

1. Look at a sharp frame from the **main camera**. Close-ups and pictures from behind the goal don't work, and neither does a very wide lens with curved lines.
2. Write down the pixel of at least four marks of the pitch, better six, spread over the picture, and the pixel between the feet of each player. An unknown mark name prints the list of all of them.
3. `positions.jpg` lays the pitch back over the frame. The lines must lie on the painted ones. The command also says by how many metres each mark misses; above 1 m, one of them is wrong.
4. Copy the numbers into the scene. They are good to about a metre near the marks, less far away, so on screen still "about" and whole metres.

The frame is for measuring. It doesn't go into the video unless the user has the right to use it.

## Rules

- **Every graphic names its source.** The note is printed by itself.
- **Say what was counted**: touches, completed passes, which minutes.
- **The picture supports the argument.** A heat map that doesn't answer a question from the voice-over is a break. One or two of these graphics in a video.
- Demo matches can have invented looks (hair, skin) when nobody has checked them; then say so in the description.
