"""The five steps of a goal: the picture through a player's eyes, distances, two boards side by side, and what `check` says about them."""
import os, sys, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video')
os.environ.update(FAV_MATCH=os.path.join(ROOT, 'assets', 'match-template'), VERT='1', FEED='0', VZOOM='0.56')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import folders  # noqa: E402, F401
import numpy as np  # noqa: E402
import recipe  # noqa: E402
from engine import PLAYERS, W, H, Camera, team_of  # noqa: E402
from film import renderer  # noqa: E402
from hud import draw_hud  # noqa: E402
from kit import mk  # noqa: E402
from timeline import RED, metres  # noqa: E402

TEXT = 'Seven minutes gone. Now you are the defender. The gap is about five metres. One-nil! He should stand closer. So whose man was he?'
STEPS = dict(why='Seven minutes', mistake='Now you are', proof='The gap', fix='He should', hook='So whose')
BACK = next(p for p in PLAYERS if team_of(p) == 'away' and not PLAYERS[p][0].endswith('gk'))
STAR = next(p for p in PLAYERS if team_of(p) == 'home' and not PLAYERS[p][0].endswith('gk'))


def scene(told=STEPS, slow=0.2, proof=True, fix=(90, 36), gap=5):
    recipe.CFG.setdefault('narration', {})['test_recipe'] = TEXT
    recipe.CFG.setdefault('plan', {})['test_recipe'] = dict(why='x', recipe=told)
    sc = mk('test_recipe')
    sc.P(BACK, (0, 92, 34)); sc.P(STAR, (0, 92 - gap, 34)); sc.hold(0, 60, STAR)
    sc.cam = [(0, 92, 34, 34, 20, 38, 0)]
    b = recipe.steps(sc)
    recipe.pace(sc, (b.mistake, b.proof, slow))
    recipe.eyes(sc, BACK, b.mistake, b.proof, STAR)
    if proof:
        sc.add(type='measure', t0=b.proof, t1=b.fix, a=BACK, b=STAR, col=RED)
    if fix:
        recipe.side_by_side(sc, b.fix, sc.duration - sc.voice_at, {BACK: fix}, (82, 107, 22, 46), pair=(BACK, STAR))
    return sc, b


class Steps(unittest.TestCase):
    def tearDown(self):
        recipe.CFG['narration'].pop('test_recipe', None); recipe.CFG['plan'].pop('test_recipe', None)

    def test_a_complete_recipe_has_no_problems(self):
        sc, b = scene()
        self.assertEqual(recipe.problems(sc), [])
        self.assertLess(b.why, b.mistake); self.assertLess(b.fix, b.hook)

    def test_what_is_missing_is_named(self):
        for change, word in ((dict(slow=1), 'full speed'), (dict(proof=False), 'proof'), (dict(fix=None), 'only said'), (dict(fix=(60, 10)), 'nobody can run'), (dict(gap=9), 'says 5 metres'),
                             (dict(told={k: STEPS[k] for k in ('why', 'mistake', 'proof', 'fix') if k != 'why'}), 'has no why')):
            told = change.get('told', STEPS)
            if told is not STEPS:
                recipe.CFG['plan']['test_recipe'] = {}
            sc, _ = scene(**change)
            self.assertTrue(any(word in m for m in recipe.problems(sc)), (word, recipe.problems(sc)))

    def test_pace_keeps_match_time_running_on(self):
        sc, b = scene()
        m = recipe.pace(sc, (2, 6, 0.25), (6, 8, 0))
        self.assertEqual([round(m(t), 6) for t in (2, 6, 7, 8, 9)], [2, 3, 3, 3, 4])

    def test_every_step_can_be_drawn(self):
        sc, b = scene()
        seen = []
        for t in (b.why + 0.5, b.mistake + 1, b.proof + 1, b.hook + 0.5):
            img, _, _ = renderer().frame(sc, t)
            draw_hud(img, sc, t, None)
            seen.append(np.asarray(img.convert('RGB').resize((54, 96))).astype(int))
        for a, b_ in zip(seen, seen[1:]):
            self.assertGreater(abs(a - b_).mean(), 4)


class Eyes(unittest.TestCase):
    def test_the_player_looked_at_is_in_the_middle_in_every_direction(self):
        for tx, ty in ((100, 34), (80, 34), (90, 20), (90, 50), (97, 41)):
            cam = Camera.eyes(90, 34, 2, tx, ty, 1.1, 60)
            x, y, far = cam.project(tx, ty, 1.1)
            self.assertAlmostEqual(x, W / 2, delta=1); self.assertAlmostEqual(y, H / 2, delta=1)
            self.assertGreater(far, 5)

    def test_there_is_grass_under_the_feet_in_every_direction(self):
        sc, _ = scene()
        for look in ((104, 34), (60, 34), (92, 5), (92, 66)):
            sc.eyes = [dict(t0=0, t1=5, p=BACK, look=look, fov=62, h=2.0, aim=1.1)]
            img, _, _ = renderer().frame(sc, 2)
            r, g, b = np.asarray(img.convert('RGB'))[int(H * 0.9)].mean(0)
            self.assertGreater(g, r + 20, look); self.assertGreater(g, b + 20, look)


class Panels(unittest.TestCase):
    def test_distances_are_whole_metres(self):
        self.assertEqual([metres(d) for d in (0.3, 4.4, 4.6)], ['ABOUT 1 M', 'ABOUT 4 M', 'ABOUT 5 M'])

    def test_two_panels_never_overlap_or_leave_the_picture(self):
        for area in ((82, 107, 20, 50), (60, 107, 20, 40), (90, 107, 0, 68), (-2, 20, 24, 46)):
            w, h, ((x0, y0), (x1, y1)) = recipe.layout(area)
            self.assertTrue(x1 >= x0 + w or y1 >= y0 + h + recipe.HEAD)
            self.assertTrue(min(x0, x1) >= 0 and max(x0, x1) + w <= W and max(y0, y1) + h + recipe.HEAD <= 1195, area)


if __name__ == '__main__':
    unittest.main()
