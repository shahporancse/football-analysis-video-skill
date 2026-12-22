# Other languages

Everything the viewer reads or hears should be in one language: voice, captions, headlines, tags, stat names, team and player names.
Ask once if it is unclear which one the user wants. The example match is in English.

These steps are for the stadium look. The flat look finds fonts for most scripts by itself and handles right-to-left ones: see [flat-style.md](flat-style.md).

1. **match.json**: set `"language": "bn"` (Bangla) or another code. Write the narration, names and team names in that language.
   For Bangla, Hindi, Marathi, Nepali and Assamese, `"digits": "native"` shows scores, minutes and stats in the language's own numerals; shirt numbers on the pitch stay as they are.
2. **labels**: translate the words the renderer writes by itself. Any you leave out stay English:

   ```json
   "labels": {"GOAL!": "গোল!", "FULL TIME": "খেলা শেষ", "MATCH STATS": "ম্যাচের পরিসংখ্যান", "PLAYER STATS": "খেলোয়াড়দের পরিসংখ্যান",
              "PAUSED": "থামানো", "SLOW-MO": "স্লো মোশন", "HT": "বিরতি", "FT": "শেষ", "SUBSCRIBE": "সাবস্ক্রাইব", "SUBSCRIBED": "সাবস্ক্রাইবড", "FOLLOW": "ফলো করুন"}
   ```

   Also available: `VAR CHECK`, `CHECKING`, `DECISION: PENALTY`, `SUBSTITUTION`, `SUBSTITUTIONS`, `LEAGUE TABLE`, `FULL TACTICAL BREAKDOWN`, `ON THE CHANNEL`.
3. **Scenes**: `cue(sc, '...')` must quote the narration in its own language. Translate the text of tags, titles and stat strips too.
   Quote a name without its ending if you like: `cue` also matches the start of a spoken word.
4. **Font**: the default fonts write most European languages. Bangla switches to the bundled Hind Siliguri by itself. For any other script,
   put a `.ttf` that has both that script and Latin digits in the match folder and set `"font": "file.ttf"`. `check` reports letters the font can't write.
5. **Voice**: pick a voice that speaks the language natively, and make one short sample before paying for the whole script.
   For Bangla, ElevenLabs' library voice "Riddo - All Purpose Bengali" with the model `eleven_v4` made the two Bangla demos.

Spell names the way that language's sports media do.
Write the script in the language from the start, the way its commentators talk. A translated English script sounds translated.
For right-to-left scripts such as Arabic, use the flat look; the stadium look lays captions out left to right.

Look closely at the storyboard. Longer words may need shorter tags, and a native speaker should read it before the voice is made.
