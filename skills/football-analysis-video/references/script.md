# Tactical script

## Find the argument first

Answer these in one sentence each before writing the voice-over:

- What shape did each side take with and without the ball?
- Which space kept opening, and who was supposed to close it?
- Do two or more goals share the same cause? That repeated cause is the video's story.
- What did the losing manager need to change?

The headline should be something the scoreline does not say. "United's full-backs were left one against two all night" is an argument.
"Arsenal won a thriller" is not.

## Write five openings

Before anything else, write five first lines of different kinds and choose one: [openings.md](openings.md). The rest of the script has to deliver what that line promises.

## Plan the sections before writing them

Write one entry per section into `match.json` → `plan`, before any voice-over or animation. A weak section is free to cut here and costs an hour later.

```json
"plan": {
  "goal1": {"seconds": 25, "why": "The cause: nobody presses the passer", "see": "Holder free, full-back steps in, winger alone", "camera": "Team shape, then closer to the finish"}
}
```

- `why` is what the viewer knows afterwards that they didn't before. If two sections have the same `why`, keep one. If you can't write it, cut the section.
- `see` is one picture. If it needs "and then", it is two sections or two freeze-frames.
- Mark a section that is only in the Short with `"short": true`.
- Ask the user before going on only if the answer changes the video: which match, whose side the story takes, what length. Otherwise choose, and say what you chose.

`check` compares the plan with the video: a section without a reason, a planned one that is missing, a length far from the plan. The storyboard prints each `why` above the voice-over, so the user approves the reasons as well as the pictures.
When the video moves away from the plan, change the plan on purpose; don't rewrite it to match whatever came out.

## Shape of a goal section

**Every goal in a Short, and the one or two best lessons in a long video, follow the five steps in [recipe.md](recipe.md):** why, mistake, proof, fix, hook. That takes 28 to 38 seconds and 60 to 80 words.
The other goals of a long video take 20 to 30 seconds and 45 to 65 words:

1. **Set the scene** in a few words: minute, who has the ball, where.
2. **Freeze on the cause.** Name the player who is free and why. "Nobody presses him."
3. **Show the consequence.** Which defender is dragged out, which run isn't tracked.
4. **Let it finish.** Short, louder sentence as the ball goes in. The score.

Example:

> Seven minutes in, and it starts with Declan Rice. United sit in two banks of four. Compact, but nobody presses the passer.
> So he picks out the long diagonal. The full-back is drawn to the ball, and nobody tracks the run. One-nil!

## Writing for the voice

- Short sentences. Present tense. Say the player's name just before he acts, so the eye finds him.
- Write numbers as words ("four-two-three-one", "one-nil"); voices misread digits.
- Every graphic needs spoken words to attach to. If the voice never mentions the space, don't draw it.
- Pace is about 2.6 words a second: 1,300-1,500 words for ten minutes, 380-450 for a full Short.
- Describe what the shot was worth as it was: a goal from a 0.05 xG chance is a fine finish, not a "big chance". A claim about the whole match has to survive the shot map.
- Credit opinion ("rated nine and a half by ...") and never put words in a manager's mouth.
