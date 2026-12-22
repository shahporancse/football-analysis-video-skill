# Voice, sound and languages

## ElevenLabs voice

The example video uses the ElevenLabs voice **Riddo - All Purpose Bengali** (`Pealfz5lzZgnSsq0oIpZ`) with the model `eleven_v4`. For another language or tone, choose another voice.

1. **Pick a voice.** List the voices in the account or the voice library, filter by the video's language, and choose a calm, clear narrator. Use the ID the tool returns, never one from memory. Tell the person which you chose.
2. **Generate one file per voice section**, with the exact `text` from `match.json`, delivery tags included. Save it as `voice/<id>.mp3`. Generating costs credits, so finish the script and storyboard first and do not regenerate a good section.
3. **Listen** for player names. If one is wrong, respell it by sound in the text sent to the voice. Keep the right spelling in the words file, because captions come from there.
4. **Get word timings.** Run speech-to-text with word timestamps on each file and save `voice/<id>.words.json`:

```json
[ { "text": "One", "start": 0.08, "end": 0.31 }, { "text": "pass", "start": 0.35, "end": 0.7 } ]
```

An export with a `words` array also works; spacing, sound events and tags are ignored.

5. **Compare the words with the script** and correct misheard names. Then set `audio` and `words` in the section and run `check`.

With the ElevenLabs connector these are the speech and transcription tools. In a terminal, use the ElevenLabs API with a key kept in the environment, never in the project. Any other voice, or a person's own recording, works the same way: audio plus word timings.

Check that your ElevenLabs plan allows the use you have in mind, such as a monetised channel.

## Music and effects

Useful set: a low instrumental bed, stadium ambience, a goal roar, a soft whoosh and a small pop. Generate them or use files you have the rights to. The narrator always stays clearly louder than the bed (`volume` around 0.13).

## Any language

- Set `language`, write `voice`, `ui`, names and all on-screen text in it, and let `check` confirm the fonts. The build looks at the characters used and fetches the matching Noto font, including Bengali, Devanagari, Arabic, Hebrew, Thai, Tamil, Cyrillic, Greek, Chinese, Japanese, Korean and more.
- **Right to left** (Arabic, Persian, Urdu, Hebrew): captions and cards turn around by themselves. The score stays home on the left, in the same order as the badges.
- **No spaces between words** (Japanese, Chinese, Thai): anchors can be any part of the sentence, such as `"at": "パス"`.
- **Endings on names:** many languages attach endings, so an anchor also matches the start or middle of a spoken word. Add `nth` when it comes more than once.
- Use the spelling of names that sports media in that language use.
- **Second language of the same match:** copy the folder, translate the text and `ui`, generate the new voice, and change the word anchors. Positions and facts stay.
- For a script without a font, add a line in `scripts/lib/languages.mjs`.
