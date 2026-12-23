# The storyboard page

One web page that shows the whole video before anything is paid for or rendered: the long video and the Short, every shot. The user says okay or names shot numbers. Make it for every video, whatever the subject, without being asked.

```bash
python SKILL/scripts/fav.py page --match <folder>
```

It writes `out/page/`: `index.html`, one file of pictures per scene, and the sound. With a `short.py` in the folder the Short is on it too. Everything is read from the scenes themselves, so the page and the finished video can't disagree. For each shot it shows:

| | From |
|---|---|
| One or two real frames | the scene |
| The spoken line, with a button that plays only this shot | `narration`, `audio/` |
| Camera: how wide, how high, what moves | `sc.cam` |
| Animation: ball, runs, poses, freezes, marks | the scene |
| Words on screen, sounds, captions with their times | the scene |
| What the shot shows, in one sentence | `board`, by you |
| Music mood | `plan` → `mood`, by you |

After the shots come the character sheet (every player in four poses with number, kit colours, skin and hair), the meaning of the marks, sizes, sound rules, sources and guesses. Long films are split into parts of about two minutes.

## What you write in match.json

```json
"plan":    {"goal1": {"why": "Goal 1: the free man again", "mood": "Builds from the long ball, jumps with the header"}},
"board":   {"goal1": [["Seventeen minutes", "The keeper has the ball. The other team presses high."], ["Palestra runs", "He gets behind the winger and wins the corner."]]},
"roles":   {"caicedo": "The free man. He is the story."},
"guesses": ["Where everybody stands between the big moments."],
"board_note": "What is new since the last version."
```

In `board`, the first text is where the shot starts: the exact words of the voice. The second says what we see, in plain words a non-expert understands. Without `board` the shots are cut at the ends of sentences, and the page has no such lines; write them.
A shot is 3 to 9 seconds. Start a new one where the place, the action or the thing to look at changes.

## Steps

1. Record the free draft voice first (`voice`), so that times and buttons are real.
2. Run `page`. Look at every picture yourself: is the player we talk about in it, is a face or a name covered, does the text say what the voice says?
3. Open it at desktop and phone width, and press one button.
4. Give it to the user as a private web page (an Artifact, with its files beside it) or, where that isn't possible, as a zip.
5. Say in the message what is new, what is still a guess, and which scenes a paid voice will cost credits for. **Then wait for okay.** Nothing paid and no full render before it.
6. Changes: fix the scene or the line, run `page` again, update the same page.

`storyboard` still makes the PDF, for people who want to print it.

In the flat look the scenes don't hold a camera or sounds, so the page has pictures, words, times and the beats of the match file.
