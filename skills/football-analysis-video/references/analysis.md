# Rewind and fix, shot map, shape changes

Three ready sections in `scripts/draw/analysis.py`, for the stadium look. The flat look has its own `shape` beat; the other two are only here.
Working code for all three: `x1`, `x2` and `x3` in `examples/arsenal-3-2-man-united/scenes.py`.

Use one because it answers a question the video has raised, not because it exists. One rewind per video is a lesson; four are a habit. To show the right position without playing the move again, use the two boards in [recipe.md](recipe.md): they take five seconds and suit every goal.

## Rewind and fix

The goal plays, the picture runs backwards to the mistake, and the move plays again with the mistake corrected.

```python
from analysis import rewind

def fix1():
    def fix(f):                                    # times are the goal scene's own match times
        f.P('fullback', (6.4, 94.6, 25.6), (8.3, 98.2, 30.2))      # what he should have done
        f.hold(4.4, 6.2, 'winger')                                  # the ball, from the mistake onwards
        f.kick(6.2, 8.4, 'winger', (98.6, 30.6), 3.8, 0, 2.0)
        f.kick(8.4, 9.9, (98.6, 30.6), (80, 14), 3.0, 2.0, 0)
        f.pose(8.2, 8.6, 'fullback', 'jump', 0, 0.45)
    sc = rewind('fix1', goal1, play=5.2, at=4.4, until=9.6, end=9.7, speed=1.0, fix=fix,
                times=lambda sc: (0, cue(sc, 'go back'), cue(sc, 'here is the moment'), cue(sc, 'he sees')))
    sc.add(type='eye', t0=sc.t_stop, t1=sc.t_alt, p='fullback')    # explain the mistake while the picture is held
    return sc
```

- `play`, `at`, `until`, `end` are match times: replay starts, the mistake, ball in the net, corrected version ends. Read them off the goal scene.
- Change as little as possible. One defender does one thing differently; everyone else runs as they did, except an attacker who would now collide with him.
- The fix must be something a player could do in that time. `check` flags a sprint nobody can run. "He should have saved it" is not a fix.
- The green frame and "WHAT SHOULD HAVE HAPPENED" stay on screen by themselves: nobody may take it for what really happened. Say it in the voice too.
- It is an opinion about a real person. Talk about the position, not the man: "he never checks behind him", not "a terrible defender".
- In 9:16, use a board from the mistake until the corrected version (`sc.t_stop` to `sc.t_alt`), then the 3D view.

## Shot map and expected goals

Type the shots into `match.json` by hand from **one** provider and name it. ESPN's match page lists minute, player, distance and xG. Don't scrape or copy a provider's data in bulk; FotMob's terms forbid it.

```json
"xg": [1.09, 2.54],
"shots_source": "Shots, distances and xG: ESPN. Angles are approximate.",
"shots": [
  {"minute": "7'", "team": "home", "player": "h11", "yards": 20, "side": -0.3, "xg": 0.03, "result": "goal"}
]
```

- `side`: -1 is the shooter's far left, 0 straight in front, 1 far right. If you know the exact spot, give `"at": [x, y]` in metres, with home shooting at x = 105 and away at x = 0. When angles come from reports, say so in `shots_source`.
- `result`: `goal`, `saved`, `off`, `blocked`. A shot against the post is `off`. A penalty is 12 yards, side 0. An own goal is not a shot: mark it `"own": true` in `goals`.
- `"rebound": true` on a second shot from the same attack (a tap-in after the post). Both together can only be one goal, so providers count them as one chance and their total is lower than the sum of the dots.
- `xg` is the provider's own total for each side. Rounded shots can add up a few hundredths out. `check` complains if the difference is bigger, or if the goals don't match the score.
- Every other xG figure in the video must come from the same provider. Two totals for one match look like a mistake.

```python
from analysis import shot_map
shot_map(sc, 0, sc.duration, clock=[(cue(sc, 'Follow'), 0), (cue(sc, 'the penalty'), 45.4), (cue(sc, 'By the end'), 91)],
         focus=[(t0, t1, 15, 'PENALTY')])
```

`clock` ties the match minute to the voice; give the same minute twice to pause there. `marks=[(60, 'RED CARD', RED)]` draws a line at the minute that changed the match. `focus` names one shot by its place in the list, counted from 0 in time order.
xG says how good the chances were, not who deserved what. Three goals from 1.09 is good finishing, good luck, or both.

## Shape changes

One team slides from shape to shape: with the ball, without it, after substitutions.

```python
from analysis import shape_change
shape_change(sc, 'away', [
    dict(t=0, shape='4-2-3-1', ids=first, label='WITH THE BALL', note='THE TEN BEHIND THE STRIKER'),
    dict(t=cue(sc, 'Lose the ball'), shape='4-4-2', ids=without, label='WITHOUT THE BALL', line=20, depth=26, width=44),
], until=sc.duration)
```

- `ids`: the goalkeeper, then each line from the back, **from the team's own right to its left**. After a substitution, list the new eleven; he walks on and the other man walks off.
- `line` is how far the last line stands from its own goal, `depth` from there to the front man, `width` of the widest line, all in metres. A team without the ball is lower, shorter and narrower.
- Arrows show the three who moved furthest. Use `arrows=[...]` to point at the man the voice is about, or `[]` for none.
- Take the shapes from write-ups and say when the line-ups disagree. Don't draw an arrow for a move no source describes.
- In 9:16: `full(shapes, None, headline, boards=[(-1, 60, -3, 71, 108.5)])` for the side defending x = 105, or `x_top=-3.5` for the other. The shapes sit under the headline, so leave the goal tracker out (`None`).
