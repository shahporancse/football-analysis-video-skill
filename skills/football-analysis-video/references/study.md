# Study at least five videos before the script

Do this for every script, before the first line is written, without being asked. A script written from match reports alone gets the facts right and still sounds wrong: it starts in the wrong place, explains things in the wrong order and puts words on the screen that nobody says.
Five videos show how people who do this every week tell the same kind of story.

## Which five

- Two or three about **this match** (or this tactic, team or player), from different channels. Views matter less than a clear argument.
- Two from big channels about **another match of the same kind**: a surprise win, a pressing plan, a red card. Football Made Simple, The Athletic FC, Tifo and similar.
- For a Short, two of the five are Shorts.
- Extra: the extended highlights on a club or league channel. They don't count as one of the five; they are there to check facts.

`research` lists what exists, with views and dates. Leave out AI-made copies and videos without a voice.

## How

**With the user's Chrome connected** (the Claude in Chrome tools; ask once whether you may use it, and tell them the videos will appear in their YouTube history):

1. Open the video in a new tab of your own and mute it.
2. Open the description, then "Show transcript", and read all of it with its times.
3. Take a picture at about 0:03, 0:10, 0:20, 0:35, the first tactical point, one goal, one statistic and the end. Jump there, let it play for a second, pause, then take the picture.
4. Close the tab when all are done. Only look: no likes, no comments, no downloads. If the person closes the tab, stop, and finish another way.

**Without it:** transcripts that the user downloads with the command in `research.md` or pastes, preview pictures from `research`, and written transcripts on the web. Say how many you could really watch. Fewer than five is allowed only when you say so.

## What to write down

In `<match>/research/study.md`, for each video: channel, link, length, views, and

| Question | Why |
|---|---|
| The first sentence, in a few words | Result, situation or question? |
| When does the question come, and what is it? | The whole video answers it |
| When is the first tactical picture on the screen? | Usually 16 to 35 seconds in |
| Order of the parts | By time, or by idea? |
| How is a goal explained: seconds, steps, freezes? | Our goals need the same patience |
| What is on the picture while the voice speaks? | How many marks at once, which words, how the camera moves |
| How does it end? | Question, next video |
| What do they say that we did not know? | Check it in a report or the highlights |

Then three lines: what nearly all of them do (do it too), what only the best one does (try it), and what none of them explains (that is our argument).

**Learn the pattern, not the words.** No sentence, drawing or joke is copied; `check` warns about sentences that are in a transcript.

## Check the facts against the highlights

Look at the goals in the highlights before anything is animated: the side of the corner, which foot, who passed to whom, the goalkeeper's shirt, hair that stands out. Reports leave such things out, and viewers who saw the match notice at once.

Then fill in `checked` for each goal in `match.json` (in the flat look: in the scene that shows the goal):

```json
"checked": {"scorer": "palmer", "into": "left", "post": "left", "beaten": ["kerkez"], "with": [["vandijk", "rogers"]],
            "seen": "https://youtu.be/... 7:53", "guess": []}
```

| Field | What to look for |
|---|---|
| `scorer` | Who touched it last |
| `into` | `left`, `middle` or `right` half of the goal, **as the attackers see it** |
| `post` | `left`, `right` or `bar`, only if it hit one first |
| `beaten` | The defenders who lost him, or `"none"` |
| `with` | Who stood next to whom, when that matters for the explanation |
| `seen` | The video and the moment where you looked |
| `guess` | The fields the highlights don't show clearly. They become "we think" in the voice-over |

`check` compares this with the drawn goal: the last man on the ball, the post, the side, the marker next to his man, whose eyes the viewer looks through and whom the fix moves. If you couldn't watch the highlights, leave `checked` empty and tell the user: the warning is then the truth.

## What the first round showed (December 2026)

- Nearly every one gives the result or the situation in the first sentence, then what is surprising, then one question. See [openings.md](openings.md).
- About 210 spoken words a minute on the fast channels, 150 to 170 on the calm ones.
- Two or three parts, each with a name, more than a list of events. The red card and the goals come where they prove something.
- The board is quiet: one lit player or area at a time, one word on it at most ("SPACE"). Nothing on screen that the voice doesn't say.
- Numbers come in pairs that disagree (less of the ball, better chances), never as a list.
- They end with what comes next for the teams, a question and one line about subscribing.
