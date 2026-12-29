"""Real match data: reading it, drawing it, and measuring positions in a picture."""
import contextlib, csv, io, json, os, shutil, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video')
MATCH = os.path.join(ROOT, 'examples', 'melbourne-0-1-auckland-data')
os.environ.update(FAV_MATCH=MATCH, VERT='0', FEED='0')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import folders  # noqa: E402, F401
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
import check, config, engine, maps, matchdata as D, positions  # noqa: E402
from timeline import Scene  # noqa: E402

E = lambda minute, team, player, kind, x, y, to=None, ex=None, ey=None, ok=True: dict(minute=minute, half=1, team=team, player=player, type=kind, x=x, y=y, to=to, end_x=ex, end_y=ey, ok=ok)


def setUpModule():
    """The other test files may have loaded another match first."""
    with open(os.path.join(MATCH, 'match.json'), encoding='utf-8') as fh:
        cfg = json.load(fh)
    people = {k: (p['team'] + ('_gk' if p.get('gk') else ''), p['number'], p['name'], *p.get('look', (0, 0, 0))) for k, p in cfg['players'].items()}
    for change in (mock.patch.object(config, 'MATCH_DIR', MATCH), mock.patch.dict(engine.PLAYERS, people, clear=True)):
        change.start()
        unittest.addModuleCleanup(change.stop)


class Data(unittest.TestCase):
    rows = [E(1, 'home', 'h4', 'pass', 20, 20, 'h28', 40, 10), E(2, 'home', 'h28', 'pass', 40, 10, 'h4', 22, 20), E(3, 'home', 'h28', 'pass', 50, 10, 'h4', 60, 30, ok=False),
            E(4, 'away', 'a2', 'shot', 90, 30), E(50, 'home', 'h28', 'sub', None, None), E(60, 'home', 'h4', 'pass', 30, 30, 'h28', 45, 10)]

    def test_a_touch_counts_once_and_a_lost_pass_is_no_link(self):
        self.assertEqual(D.touches('h28', rows=self.rows), [(40, 10), (50, 10)])
        self.assertEqual(len(D.touches('home', rows=self.rows)), 4)
        at, pairs = D.network('home', rows=self.rows)
        self.assertEqual(pairs, {('h28', 'h4'): 3})
        self.assertEqual(at['h28'][2], 3)

    def test_the_average_stops_at_the_first_change(self):
        span = D.before_first_change('home', self.rows)
        self.assertEqual(span, (0.0, 50))
        self.assertEqual(D.network('home', span, self.rows)[1], {('h28', 'h4'): 2})
        self.assertEqual(D.before_first_change('away', self.rows)[1], 999.0)

    def test_the_real_match(self):
        at, pairs = D.network('home', D.before_first_change('home', D.events()))
        self.assertEqual((len(at), max(pairs, key=pairs.get), max(pairs.values())), (11, ('h28', 'h4'), 16))
        self.assertLess(at['h28'][1], 34)       # the left-back is on the left
        self.assertGreater(at['h16'][1], 34)
        self.assertEqual(len(D.touches('a27')), 19)

    def test_statsbomb_and_its_licence(self):
        who = lambda i, n: {'id': i, 'name': n}
        team, line = {'name': 'Home City'}, [dict(player=who(i, f'P {n}'), jersey_number=i, position={'name': 'Goalkeeper' if i == 1 else 'Back'}) for i, n in ((1, 'One'), (2, 'Two'))]
        ev = lambda kind, **k: dict(type={'name': kind}, team=team, period=1, minute=3, second=30, **k)
        data = [ev('Starting XI', tactics={'lineup': line}), ev('Pass', player=who(1, 'P One'), location=[120, 80], **{'pass': dict(recipient=who(2, 'P Two'), end_location=[60, 0])}),
                ev('Pass', player=who(2, 'P Two'), location=[60, 40], **{'pass': dict(recipient=who(1, 'P One'), end_location=[0, 0], outcome={'name': 'Out'})})]
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'match.json'), 'w') as fh:
                json.dump(dict(home={'name': 'HOME CITY'}, away={'name': 'AWAY'}, players={}), fh)
            with open(os.path.join(d, 'sb.json'), 'w') as fh:
                json.dump(data, fh)
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                D.run(d, os.path.join(d, 'sb.json'))
            self.assertIn('STOP AND READ', said.getvalue())
            rows = D.events(d)
            self.assertEqual([(r['player'], r['x'], r['y'], r['to'], r['end_x'], r['ok']) for r in rows], [('h1', 105, 68, 'h2', 52.5, True), ('h2', 52.5, 34, None, None, False)])
            with mock.patch.object(check, 'MATCH_DIR', d):
                self.assertIn('may not be used in a video that earns money', check.data_problems()[0])
                os.remove(os.path.join(d, 'data', 'source.json'))
                self.assertIn('does not say where the data comes from', check.data_problems()[0])

    def test_recorded_positions_go_into_a_scene(self):
        sc = Scene('x', 12, 'x')
        end = D.track(sc, 1.0)
        with open(os.path.join(MATCH, 'data', 'track.csv')) as fh:
            rows = [r for r in csv.DictReader(fh) if r['t'] == '6.0']
        self.assertAlmostEqual(end, 11.5, 1)
        self.assertEqual(len(sc.tracks), 22)
        for r in rows:
            got = sc.ball_pos(7.0) if r['player'] == 'ball' else sc.ppos(r['player'], 7.0)
            self.assertLess(np.hypot(got[0] - float(r['x']), got[1] - float(r['y'])), 0.4, r['player'])

    def test_too_little_to_draw(self):
        with mock.patch.object(maps, 'events', lambda: self.rows), self.assertRaises(ValueError):
            maps.pass_network(Scene('x', 9, 'x'), 0, 9, 'home')


class Pictures(unittest.TestCase):
    def test_heat_is_where_the_ball_was(self):
        im = np.asarray(maps.glow(((90, 10),) * 6, 525, 340, False))
        y, x = np.unravel_index(im[..., :3].sum(-1).argmax(), im.shape[:2])
        self.assertTrue(abs(x - 450) < 8 and abs(y - 50) < 8, (x, y))
        self.assertEqual(im[300, 100, 3], 0)
        up = np.asarray(maps.glow(((90, 10),) * 6, 340, 525, True))         # attack up: goal at the top, left stays left
        y, x = np.unravel_index(up[..., :3].sum(-1).argmax(), up.shape[:2])
        self.assertTrue(abs(x - 50) < 8 and abs(y - 75) < 8, (x, y))

    def test_both_draw(self):
        for make in (lambda sc: maps.heat_map(sc, 0, 9, 'a27', note='One note'), lambda sc: maps.pass_network(sc, 0, 9, 'away', focus=[(4, 6, 'a23', 'THE STARTER')])):
            sc = Scene('x', 9, 'x')
            make(sc)
            frames = []
            for t in (0.5, 3.5, 5):
                img = Image.new('RGBA', (1920, 1080), (0, 90, 30, 255))
                sc.hud[-1]['fn'](img, t, sc.hud[-1])
                frames.append(img.tobytes())
            self.assertEqual(len(set(frames)), 3 if 'network' in str(make.__code__.co_names) else 2)


class Positions(unittest.TestCase):
    M = np.array([[9.0, 3.0, 300], [0.4, 5.0, 210], [0.0004, 0.0042, 1]])     # metres -> pixels of an ordinary main camera
    NAMES = ('right box far corner', 'right box near corner', 'right spot', 'halfway far', 'halfway near', 'right corner far')

    def points(self):
        known = positions.landmarks()
        return {n: tuple(positions.through(self.M, [known[n]])[0]) for n in self.NAMES}

    def test_players_come_back_in_metres(self):
        at, miss, _ = positions.locate(self.points(), {'h9': tuple(positions.through(self.M, [(91.5, 30.2)])[0])})
        self.assertEqual(at['h9'], (91.5, 30.2))
        self.assertLess(max(miss.values()), 0.1)

    def test_a_wrong_point_shows(self):
        pts = self.points()
        pts['right spot'] = (pts['right spot'][0] + 90, pts['right spot'][1])
        self.assertGreater(max(positions.solve(pts)[1].values()), 3)

    def test_what_cannot_be_solved(self):
        pts = self.points()
        for bad in ({k: pts[k] for k in self.NAMES[:3]}, {**pts, 'the tunnel': (1, 1)}, {n: (i * 10, i * 7) for i, n in enumerate(('halfway far', 'halfway near', 'centre spot', 'circle far', 'circle near'))}):
            with self.assertRaises(ValueError):
                positions.solve(bad)

    def test_the_command(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as said:
            Image.new('RGB', (1280, 720)).save(os.path.join(d, 'f.png'))
            with open(os.path.join(d, 'p.json'), 'w') as fh:
                json.dump({'pitch': {k: [float(a) for a in v] for k, v in self.points().items()}, 'players': {'h9': [900, 300]}}, fh)
            positions.run(os.path.join(d, 'f.png'), os.path.join(d, 'p.json'), os.path.join(d, 'out'))
            self.assertTrue(os.path.isfile(os.path.join(d, 'out', 'positions.jpg')))
            self.assertIn("'h9': (", said.getvalue())
        shutil.rmtree(d, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
