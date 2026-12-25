# Long video: about 10 minutes, 16:9

| # | Section | Seconds | Shows |
|---|---|---|---|
| 1 | Intro | 20 | The opening line and its picture, then the argument in big lines. See [openings.md](openings.md) |
| 2 | Line-ups and shapes | 30 | Players ringed line by line; the shape without the ball |
| 3 | Players to watch | 20 | Optional: three cards. Only names that matter in the next goal |
| 4 | One section per goal | 25-35 each | Cause, consequence, finish, with a player stat strip. The one or two best lessons in five steps: [recipe.md](recipe.md) |
| 5 | The pattern | 25-35 | Straight after the first goal it explains |
| 6 | Rewind and fix | 25 | Optional, after the goal with the clearest mistake: see [analysis.md](analysis.md) |
| 7 | Context; head-to-head and stadium | 30 each | Between two goals, once the match has made the viewer care: what was at stake, form, record, venue |
| 8 | The managers | 25 | At half-time, or before the change one of them makes |
| 9 | The other chances | 25 | Posts, saves and blocks placed on the pitch |
| 10 | Match stats, or the shot map | 30-50 | Bars with the row being discussed highlighted, or every shot with the xG line. Not both with different xG figures |
| 11 | Player stats | 40 | Cards, then the full table for both sides |
| 12 | Shapes and substitutions | 25-40 | How each side changed, the team sliding from shape to shape |
| 13 | Ratings, then quotes | 25 each | Named sources; two to four real lines |
| 14 | What must change | 30 | Three fixes, each drawn on the pitch |
| 15 | Verdict and end card | 25 | Table, question for the comments, subscribe |

## The order matters more than the parts

- **The first goal section starts within 90 seconds.** People clicked for the match. Head-to-head, form and managers in front of it are where they leave; the same sections are welcome between goals.
- **Never more than two sections in a row without the pitch.** Put a goal, a shape change or the chances between the cards.
- **Time runs forwards** until the numbers start. After the stats, don't go back to the last half hour as if it were still being played.
- **The numbers must meet the argument.** If the side that lost had the better chances, say so and explain it; leaving it as an extra fact makes the video contradict itself.

`check` measures the first two, and `script` prints the whole voice-over in this order so that you can judge the others.

Tactics should fill at least half the running time. For a 1-0, give the goal two sections (the build-up, then the defending) and add
one on a phase of play that never produced a goal. For a 5-4, shorten the context rather than the goals. Don't pad: a tight eight minutes beats a slow ten.

The example match has working code for every one of these sections in `scenes.py` and `breakdown.py`, plus two spare ones it does not use (`s09` match stats, `s10` closing the game out). Copy the section and replace the data.
