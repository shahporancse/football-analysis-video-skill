# Match research

Two team names are enough. Work like a search engine: collect from everywhere first, compare, then write. Nobody has to ask for the single steps.

1. **Find the match**: web search for the date, score, competition and stadium. If they met more than once, take the latest and say so.
2. **Collect the videos and photos**:

   ```bash
   python SKILL/scripts/fav.py research "Arsenal vs Manchester United" --date 2026-12-20 --out <match>/research --photos "Mikel Arteta, Emirates Stadium"
   ```

   It writes `research.md`: the videos about this match (an older meeting with the same score is left out), their transcripts in `transcripts/`, what is written under them, preview pictures to see the kits, and photos with a free licence and their credit.
3. **Collect the facts** from the table below with web search: at least two match reports, one page of team stats, one of player stats, two tactical write-ups.
4. **Study at least five videos** as in [study.md](study.md): how they open, explain and draw.
5. **Compare.** Read every transcript and fill in the table at the end of `research.md`: which claims come back in several videos, where they disagree, and which report or stat settles it.
6. **Write our own script** from that, as in [script.md](script.md).

## Using other people's videos

- A transcript tells you what others noticed: the free man, the turnover before the goal, the change at half-time. It is not a source. Automatic captions also get names and numbers wrong.
- What five videos already say is the minimum. Look for what the stats show and nobody explains; that is our argument.
- Never reuse sentences. It breaks copyright, and YouTube limits channels that repeat others. `script` and `check` name every run of eight words that is also in a transcript.
- **In the cloud YouTube refuses transcripts** ("confirm you're not a bot"). Don't try to get around that. The list, descriptions and previews still work. Give the user the command from `research.md` to run on their own computer, or ask them to paste a transcript (under a video: "Show transcript") into `transcripts/` as .txt. Go on with the reports meanwhile. If the user's own Chrome is connected, read the transcripts there instead ([study.md](study.md)).
- Google Images shows pictures that belong to photographers and agencies. Use only the ones in `photos/`, after looking at them; otherwise the cartoon portraits.

## The facts

| Need | Where it usually is |
|---|---|
| Line-ups, numbers, substitutions with minutes | Club match report, league site, BBC, ESPN |
| Team stats: shots, on target, possession, passes | ESPN, league site |
| xG and ratings | FotMob, Opta-based sites |
| Every shot: minute, player, distance, xG, result | ESPN match page. Type them in by hand; see [analysis.md](analysis.md) |
| Shapes with and without the ball, and after changes | Line-ups for the starting shape, live blogs and write-ups for the rest |
| Player table: passes, tackles, key passes | FotMob, FootballFanCast, Sofascore |
| How each goal was built | Two written match reports, minute-by-minute blogs |
| Why it was won: shapes, pressing, who was free | Tactical write-ups and post-match analysis (see below) |
| Kits worn | Photos or highlight thumbnails from this match |
| Quotes | Club site or broadcaster interview |

## Tactical write-ups

Search for these every time, even when the user only names the two teams. Try "<home> vs <away> tactical analysis", "<home> <away> how they won",
"<manager> tactics <opponent>" with the date, plus the managers' post-match quotes. Good places: Coaches' Voice, The Athletic, Opta Analyst, Spielverlagerung,
club sites, and long reports in national papers. Read two or three and note for each: the shapes, the space that kept opening, the changes at half-time.

- An analyst's view is an opinion. Use it on screen only if the match reports, the stats or the goals themselves support it.
- When analysts disagree, take the reading that the goals show, and tell the user about the other.
- Write the argument in our own words and list the articles in `sources`. Don't copy sentences or redraw their diagrams.
- If the match is too recent for write-ups, build the argument from the reports and stats, and say so.

If the teams have met more than once lately and no date is given, use the most recent finished match and say which one you chose.

## Checks

0. **Season.** Shirt numbers and squads change every summer; check the page is for this one.
1. **Goals.** For each, write one line: who won the ball, who passed to whom, from where, which foot or head, which corner. Compare two reports.
   Where they disagree, use only what both support and tell the user what is unclear.
2. **Assists.** Reports often name the last pass and skip the one that mattered. The animation needs the whole chain.
3. **Stats.** Compare team totals on two sites. Shots differ by one or two between providers; a big gap means one is wrong or from half-time.
   Take one provider's number and name it. Don't mix providers inside a single row.
4. **Kits.** Away sides often wear a third kit. The usual colours are not evidence; look at a picture from the match.
5. **Table and form.** Check the table was taken after this match, not before.

Provider totals on screen should add up: the scorers' goals equal the score, and possession equals 100.

If a page is blocked, look for the same number on another provider, and say so if there is none. Never fill the gap with an estimate.
