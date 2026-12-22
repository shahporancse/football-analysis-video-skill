import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { resolve } from '../skills/football-analysis-video/flat-style/scripts/lib/resolve.mjs';
const base = JSON.parse(fs.readFileSync(new URL('../skills/football-analysis-video/flat-style/assets/template.json', import.meta.url)));
const run = (edit) => { const m = structuredClone(base); edit(m); const d = fs.mkdtempSync(path.join(os.tmpdir(), 'fa-test-')); fs.writeFileSync(path.join(d, 'match.json'), JSON.stringify(m)); return resolve(path.join(d, 'match.json')); };
const play = (m) => m.scenes.find((s) => s.type === 'play'), says = (r, re) => assert.match(r.errors.join('\n'), re);
test('the template is clean', () => { const r = run(() => {}); assert.deepEqual([r.errors, r.warns], [[], []]); });
test('the same shirt number in both teams keeps its own name', () => { const r = run(() => {}); assert.equal(r.data.teams.home.players[8].name, 'Gale'); assert.equal(r.data.teams.away.players[8].name, 'Reed'); });
test('unknown player', () => says(run((m) => { play(m).beats[3].who = 'home.99'; }), /home\.99.*not a player/));
test('two players with one number', () => says(run((m) => { m.teams.home.players[1].n = 1; }), /two players wear number 1/));
test('a goal credited to the wrong team', () => says(run((m) => { play(m).beats.at(-1).score = [1, 2]; }), /does not match a goal/));
test('a word that is never spoken', () => says(run((m) => { play(m).beats[0].at = 'banana'; }), /not spoken/));
test('a pass by a player without the ball', () => says(run((m) => { play(m).beats.find((b) => b.do === 'pass').from = 'home.7'; }), /ball is with/));
test('a stat that differs from its source', () => says(run((m) => { m.scenes.find((s) => s.type === 'stats').rows[0].home = 15; }), /shows 15, but fact/));
test('a fact without a source', () => says(run((m) => { delete m.facts[0].url; }), /no source/));
test('a new language needs its own interface words', () => says(run((m) => { m.language = 'es'; }), /ui\.goal is missing/));
test('offside is noticed', () => assert.match(run((m) => { play(m).setup.home.at['9'] = [84, 38]; }).warns.join(), /offside/));
test('digits and direction follow the language', () => {
  const ui = { goal: 'x', fulltime: 'x', reconstructed: 'x' };
  for (const [l, d, dir] of [['bn', '৩', 'ltr'], ['ar', '٣', 'rtl'], ['ur', '۳', 'rtl'], ['hi', '३', 'ltr']]) { const r = run((m) => Object.assign(m, { language: l, digits: 'native', ui })); assert.equal(r.data.digitChars[3], d); assert.equal(r.data.dir, dir); assert.deepEqual(r.errors, []); }
});
