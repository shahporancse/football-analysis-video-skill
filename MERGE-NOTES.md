# Notes for the merge

This branch adds a second skill and two demos beside the existing one. It changes no existing file. Delete this note after merging.

| Added | What it is |
|---|---|
| `skills/football-analysis/` | Node skill: one `match.json` per match, drawn on canvas and rendered with HyperFrames |
| `examples/arsenal-real-madrid-bn/` | `match.json` (16:9) and `short.json` (9:16) for four goals of Arsenal 2-4 Real Madrid |
| `demo/bangla-long-demo.*`, `demo/bangla-short-demo.*` | the two demos, 0:27 each, same Bangla voice |
| `tests/match.test.mjs` | `node --test tests/match.test.mjs` |

## What it has that may be worth keeping in a merge

- **Any language:** fonts chosen from the characters used, right-to-left captions, native digits, word wrapping for languages without spaces (`scripts/lib/languages.mjs`).
- **Football checks before rendering:** a pass by a player without the ball, offside receiver, impossible speed, score that does not add up, stat that differs from its cited fact (`scripts/lib/resolve.mjs`).
- **Actions tied to spoken words:** `"at": "slides"` instead of seconds, with estimated timing until the voice exists.
- **Frame check:** overlapping, off-screen or tiny text, and a ball or marked player out of shot.
- **Written process:** `references/process.md` covers research, script, storyboard and approvals.

It needs Node 22+, ffmpeg and Chrome. Demo voice: ElevenLabs "Riddo - All Purpose Bengali" (`Pealfz5lzZgnSsq0oIpZ`), model `eleven_v4`.

## Not included

No player photos, crests or raw audio. The examples render silent. Player positions are reconstructed from match reports. Tested on Linux only. The two skills have similar names and triggers, so choose one entry point.

## README rows for the demos

| Long, 16:9 (Bangla) | Short, 9:16 (Bangla) |
|---|---|
| [![Bangla long demo](demo/bangla-long-demo.gif)](demo/bangla-long-demo.mp4) | [![Bangla Short demo](demo/bangla-short-demo.gif)](demo/bangla-short-demo.mp4) |
