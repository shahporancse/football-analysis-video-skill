# Tactical Short: up to 3 minutes, 9:16

A Short is the full tactical story, not a highlights reel. Every goal keeps its cause, consequence and finish.

| Part | Seconds | Content |
|---|---|---|
| Hook | 5-10 | The surprise in under eight words, then the score card. See [openings.md](openings.md) |
| Each goal | 20-38 | The five steps in [recipe.md](recipe.md): why, mistake, proof, fix, hook. With four or more goals, tell the best two or three this way and the others in 15-20 s |
| The pattern | 20 | If one weakness explains several goals |
| Outro | 5-20 | Two or three stats if they add something, then the question who should have closed the space. It is the last thing said, and it leads back into the first line |

A shot map, a shape change or a rewind can be a Short of its own (30-45 s), or replace a goal in a long one: see [analysis.md](analysis.md).

With one or two goals, aim for 60-90 seconds. YouTube stops treating a video as a Short above 180 seconds, so with five or more goals cut the least instructive goal down first.

## How it differs from the long video

- **Fixed headline.** Each segment carries one line at the top for its whole length: the lesson, not the scorer. "NOBODY PRESSES RICE" beats "TZOLIS 7'".
- **Tactics board on freeze-frames.** In 9:16 a wide 3D shot makes players tiny. `boards=[(t0, t1, y_left, y_right, x_top)]` swaps the frozen moment for a top-down board
  using the same players and arrows. Show y from about -4 to 72 for a whole block, 45-60 m for one side. `x_top` is the pitch x at the upper edge: 108.5 for the right-hand goal, -3.5 for the left-hand one, about 72 for play in midfield.
- **Its own camera** where the ball and the block don't fit together: pass `cam=[...]` and pan between them.
- **Large captions**, three words at a time, already handled.
- Phone apps cover the bottom fifth and the right edge (see [platforms.md](platforms.md)). Nothing important goes there.

## Building it

```python
SEGS = [
    dict(scene=B.intro, name='short_hook', va=0.4, end=4.2, kind='hook', draw=hook),
    full(B.goal1, 0, ("GOAL 1  ·  23'", 'THE FREE MAN OUTSIDE', HOME_COL), cam=None, boards=[(3.0, 9.0, -4, 72)]),
    ...
]
```

`full(scene, goal_index, headline)` reuses a scene at normal speed with its own voice. To retime a scene to a separate, faster voice line, write the segment as a dict with
`anchors` (see the top of `scripts/draw/vertical.py`). `draw(img, s)` adds the hook and outro cards: `big_line`, `score_card`, `stat_card`, `players_card`, `table_card`, `follow_cta`.
