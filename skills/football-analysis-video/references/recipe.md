# One goal in five steps

How to tell a goal so that the viewer learns something from it. Put together in December 2026 from four Shorts by tactics channels that explain one moment at a time. Use it for every goal in a Short, and for the one or two most instructive goals in a long video.

| Step | The viewer learns | On the picture | Seconds |
|---|---|---|---|
| 1. **Why** | Where the free man or the free space was, before anything happens | The whole shape from above, a ring or circle on the free player | 5-8 |
| 2. **Mistake** | What the beaten defender saw, and what he missed | Slow motion through his eyes | 4-6 |
| 3. **Proof** | How big the gap was | Play stopped, the distance in metres or the open space in red | 3-5 |
| | *The goal, at full speed* | *Finish, banner, score* | 3-4 |
| 4. **Fix** | What should have happened | Two boards side by side: what happened, and better | 5-8 |
| 5. **Hook** | A reason to answer | A question about who had to do it. In a Short the last words of the whole video | 2-4 |

Step 4 is the one that teaches. A goal without it is a recap: if time is short, cut words from the others.

## Words first

Write the voice-over in this order, then say in `match.json` with which words each step starts:

```json
"plan": {
  "goal1": {"why": "The free man at the corner", "seconds": 31, "recipe": {
    "why": "Seventeen minutes", "mistake": "Now you are Van Dijk", "proof": "The nearest red shirt", "fix": "Same corner", "hook": "So who should"}}
}
```

> Seventeen minutes. Corner to Chelsea. Caicedo waits at the edge of the box, and nobody stands with him. | Now you are Van Dijk. Look at the space around him. | The nearest red shirt is about five metres away. | Here comes the ball. Header! One-nil! | Same corner, one change. A red shirt stands next to him before the kick, and he can't run free. | So who should have picked him up?

- In step 2 talk to the viewer: "you are", "you look at the ball". Two short sentences.
- One mistake for each goal. If two defenders were wrong, take the one who could have stopped it earlier.
- The last question leads back into the first line, because a Short starts again by itself: end on "So who should have picked him up?" and begin with "Seventeen minutes. Corner to Chelsea."
- In a long video the question can lead into the next section instead.

## Then the scene

```python
from recipe import eyes, pace, side_by_side, steps

def goal1():
    sc = mk('goal1', tail=1.0)
    b = steps(sc)                                        # b.why, b.mistake, b.proof, b.fix, b.hook: scene times from the words above
    ball = cue(sc, 'Header') - 1.2                       # when the corner is struck
    m = pace(sc, (b.mistake, b.proof, 0.25), (b.proof, ball, 0))      # slow motion, then stopped; m(scene time) gives match time
    ...                                                  # players, ball and finish as in scenes.md
    sc.add(type='circle', t0=cue(sc, 'Caicedo'), t1=b.mistake, p='caicedo', r=3.2, col=GREEN)
    eyes(sc, 'vandijk', b.mistake, b.proof, 'caicedo')   # the picture as he sees it, looking at a player, 'ball' or a point
    sc.add(type='measure', t0=b.proof, t1=ball, a='macallister', b='caicedo', col=RED)
    side_by_side(sc, b.fix, sc.duration - sc.voice_at, {'macallister': (90.9, 35.3)}, area=(83, 107, 24, 47),
                 right=cue(sc, 'A red shirt'), at=m(ball), pair=('macallister', 'caicedo'))
    return sc
```

- **Why.** In 9:16 use a board: `full(goal1, 0, headline, boards=[(-0.4, b.mistake, 12, 62, 108)])`. In 16:9 the team-shape camera from [scenes.md](scenes.md).
- **`eyes`** cuts to the player's own view, with "YOU ARE VAN DIJK" in the corner. He is not in the picture himself. It shows best what stands 5 to 25 m away; somebody closer than a metre is left out. Five seconds are enough: look at one frame at the start and one at the end, because a player can walk into the view. `"labels": {"eyes": "তুমি {}"}` changes the words for another language.
- **`measure`** draws the line and writes "ABOUT 5 M", worked out from where the players stand in the scene. It follows them, so stop the match for it.
- **Space** as a `zone`: red while nobody closes it, green in the fix. Give the same corners to `side_by_side(gap=[...])`. The circle round the free man stays green, as everywhere.
- **`side_by_side`** shows the same moment twice. `fix` moves one player, two at most, and `at` is the last moment when he could still have done it. Choose the smallest `area` that holds the point: 20 to 25 m wide in 9:16.
- When the corrected move has to be seen running, use `rewind` from [analysis.md](analysis.md) instead, once in a video.

## What is true and what is our opinion

- Distances come from positions rebuilt out of reports and highlights. That is why the screen says "about" and never shows decimals; the voice says "about" too. Say in the description that positions are reconstructed.
- Look at the highlights before you choose the beaten defender. If they don't show who had to mark whom, name nobody in the voice ("a red shirt") and tell the user it is a guess.
- The fix is an opinion about a real person. Talk about the place, not the man: "he stands too deep", never "he is useless". The question at the end asks who had to close the space; it doesn't call anyone guilty.

## What `check` finds

A step that is missing or in the wrong order, words the voice never says, a mistake at full speed, a proof without a distance or a space, a fix that is only spoken, a fix nobody could run in time (about 7 m a second), "five metres" in the voice next to "ABOUT 7 M" on the picture, and a Short that doesn't end on a question.
