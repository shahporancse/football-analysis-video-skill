# The first lines

Most people decide in the first half-minute; YouTube measures exactly that and calls it the intro. So write the opening on its own, before the rest of the script.
Write **five**, each of a different kind, put them in `match.json` with the best first, and make that one the start of the voice-over.

```json
"openings": {
  "long": ["Arsenal beat Manchester United three-two. But United had the better chances.", "...", "...", "...", "..."],
  "short": ["Mazraoui never looked behind him.", "...", "..."]
}
```

The storyboard prints them on its first page, so the user can pick another one before anything is recorded. `fav.py openings --match <folder>` lists them with the mistakes that can be seen for certain;
`check` does the same. They are lines for the voice, so numbers are written as words. One plain list instead of `long` and `short` serves every format.

## The pattern to follow

Studied in December 2026, on the video itself and its transcript: The Athletic FC, Football Made Simple, Zekko Football, TalkFootball Tyrone, Tactics Exposed, Harvey Gration. Look at new ones before every script ([study.md](study.md)); channels change.
Nearly all of them do the same five things, in this order:

1. **The result or the situation, in the first sentence.** Somebody who has not seen the match must know at once what this is about. The score is on the screen at the same moment.
2. **What everybody says or remembers,** in one sentence.
3. **What does not fit.** A number or a fact that makes the easy explanation look too small.
4. **One question,** the one the whole video answers.
5. **"Let's look."** The first tactical picture is on the screen within 16 to 35 seconds.

> Chelsea beat Liverpool three-nil. Most people will remember the red card. But before half-time, against eleven men, Chelsea already had thirteen shots. So how did they keep getting through Liverpool's press? It starts with this man, Moisés Caicedo.

The picture shows exactly what is being said: the celebration, the red card, the number, the press, the man. No word stands on the screen that the voice does not say, and the first sentence never needs the second to be understood.
A line like "Look at him. He is free. Nobody goes." sounds dramatic to the writer and means nothing to a viewer who does not know yet which match, which team or what is supposed to happen.

## Kinds that suit football

What goes into steps 2 to 4 can be of different kinds; the five options should not all be the same one.

| Kind | How it goes | Works when |
|---|---|---|
| The weakness | Name the space or the player left alone, then who used it | One cause explains several goals. Say the match first |
| The frozen moment | "Look at the right-back." Then what he hasn't seen | A Short that shows one mistake; in a long video only after the match is named |
| The numbers that disagree | The better chances, and still a defeat | The stat is sourced and really does surprise |
| The wrong explanation | What everyone said afterwards, then what the pictures show | You can prove it within half a minute |
| The question | What a fan asked during the match: "Why was nobody marking him?" | The video answers it, out loud |
| The change | One substitution or switch of shape, and what it did | The match turned on it |
| What to watch for | "Watch the number eight whenever the ball goes wide" | A tactic or team style with no single result |

## Rules

- **Start so that a stranger understands.** Which match, who won. Then at once why that is not the whole story: a result alone tells people who watched nothing new.
- Keep the promise of the title and thumbnail in the first sentence. If the title says "how they broke the defence", the first words are about that defence.
- Name a team or player in the first sentence or two, and show him at the same moment.
- The first line takes up to twelve seconds, the whole opening up to thirty-five. In a Short the question comes within twelve seconds.
- No hello, no "in this video", no channel name, no subscribe. Ask for that at the end.
- One idea. If the line needs "and also", you have two openings.
- Nothing you can't show or source. No "nobody noticed" unless it is true.
- In another language write it new; don't translate the English line.

Then get on with it: the second sentence already explains or shows something. Context, table and head-to-head come after the first real tactical point has been made, or they get shorter.

There is no score for an opening. A sentence can't predict views; what viewers really did can be read afterwards, see [learn.md](learn.md).
