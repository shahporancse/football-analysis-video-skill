# The first lines

Most people decide in the first half-minute; YouTube measures exactly that and calls it the intro. So write the opening on its own, before the rest of the script.
Write **five**, each of a different kind, put them in `match.json` with the best first, and make that one the start of the voice-over.

```json
"openings": {
  "long": ["Look at Mazraoui. He is watching the ball. Hincapié is already behind him.", "...", "...", "...", "..."],
  "short": ["Mazraoui never looked behind him.", "...", "..."]
}
```

The storyboard prints them on its first page, so the user can pick another one before anything is recorded. `fav.py openings --match <folder>` lists them with the mistakes that can be seen for certain;
`check` does the same. They are lines for the voice, so numbers are written as words. One plain list instead of `long` and `short` serves every format.

## Kinds that suit football

| Kind | How it goes | Works when |
|---|---|---|
| The weakness | Name the space or the player left alone, then who used it | One cause explains several goals. The usual first choice |
| The frozen moment | "Look at the right-back." Then what he hasn't seen | There is one mistake you can show in the first second |
| The numbers that disagree | The better chances, and still a defeat | The stat is sourced and really does surprise |
| The wrong explanation | What everyone said afterwards, then what the pictures show | You can prove it within half a minute |
| The question | What a fan asked during the match: "Why was nobody marking him?" | The video answers it, out loud |
| The change | One substitution or switch of shape, and what it did | The match turned on it |
| What to watch for | "Watch the number eight whenever the ball goes wide" | A tactic or team style with no single result |

## Rules

- **Start with the reason, not the result.** Whoever clicked has often seen the score. "Arsenal three, Manchester United two" tells them nothing new; put the score on screen instead.
- Keep the promise of the title and thumbnail in the first sentence. If the title says "how they broke the defence", the first words are about that defence.
- Name a team or player in the first sentence or two, and show him at the same moment.
- Eight to twelve seconds in a long video, under eight words in a Short.
- No hello, no "in this video", no channel name, no subscribe. Ask for that at the end.
- One idea. If the line needs "and also", you have two openings.
- Nothing you can't show or source. No "nobody noticed" unless it is true.
- In another language write it new; don't translate the English line.

Then get on with it: the second sentence already explains or shows something. Context, table and head-to-head come after the first real tactical point has been made, or they get shorter.

There is no score for an opening. A sentence can't predict views; what viewers really did can be read afterwards, see [learn.md](learn.md).
The voice of the example match was recorded before this page was written and starts with the result. `check` says so, and its `openings` show better ones.
