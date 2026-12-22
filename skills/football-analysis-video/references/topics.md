# Football topics that aren't one match

A tactic ("how the high press works"), a team's style, a player's role, a season trend. Use the stadium look, with the same voice and review steps.

## Setting it up

- In `match.json`, leave out `score` and `goals`. The scorebug and goal tracker disappear, and `check` stops asking for goals.
- `home` is the side being explained. `away` is the opponent, which can be generic: a name like "OPPONENT", neutral kit, and position names for players.
- Delete the `table` and `strips` unless the topic uses them. Open with `kinetic` lines instead of the `title` score card; in a Short, don't use `score_card`.

## Finding the argument

Answer one question a viewer would ask: "Why do teams still get caught by this?" Then:

| Part | Job |
|---|---|
| Hook | The question, over a moving picture of the problem |
| The idea | The shape or movement in its simplest form, with few players highlighted |
| How it works | Two to four steps, one scene each. Freeze where the decision is made |
| Real examples | One to three moments from real matches, researched like any goal, with date and source |
| How to beat it | The counter-move, drawn on the same picture |
| Close | The answer in one sentence, then a question for the comments |

Two to four minutes suits one idea; ten minutes needs real matches as evidence. `check` will mention the ten-minute target; ignore that here.

## Keeping it honest

- An invented example must look invented: generic names, and the voice says "imagine" or "say". Never put a real player in a move that didn't happen.
- A claim about a team's style ("they press highest in the league") needs a source and a season, like any stat.

## What the renderer can't do yet

Data charts such as heat maps, shot maps and passing networks; set-piece routines with more than one ball; real player tracking; training-ground layouts.
For those, explain the idea with players, zones and arrows, or tell the user it isn't covered.
