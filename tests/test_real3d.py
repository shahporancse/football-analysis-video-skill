"""The realistic 3D look: the packed body and movement, and the cloth. Building a whole player is skipped where Blender's Python package is missing."""
import os, sys, unittest
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video')
sys.path[:0] = [os.path.join(ROOT, 'real3d'), os.path.join(ROOT, 'toon3d')]
try:
    import scipy                       # noqa: F401
    import body, cloth, moves          # noqa: E402
except ImportError as e:
    raise unittest.SkipTest(f'needs scripts/requirements-real3d.txt: {e}')


class Body(unittest.TestCase):
    def test_the_pack_holds_everything_a_player_asks_for(self):
        V, VT, F = body.base()
        self.assertEqual(len(V), 19158)
        self.assertGreater(len(F['body']), 13000)
        for s in body.FACES + body.SHAPES[2:6]:
            with self.subTest(s): self.assertGreater(np.abs(body.target(s)).sum(), 0)

    def test_every_point_hangs_on_a_bone(self):
        names = sorted({body.bone_of(b) for b in body.skeleton()['bones']})
        W = body.weights(names)
        self.assertGreater((W[:13380].sum(1) > .99).mean(), .999)


class Moves(unittest.TestCase):
    def test_a_stride_closes(self):
        for n in ('jog', 'run', 'sprint'):
            a, _ = moves.cycle(n, 0.0); b, _ = moves.cycle(n, .999)
            self.assertLess(np.abs(a - b).max(), .35, n)

    def test_strides_start_on_the_same_foot(self):
        for n in ('jog', 'run', 'sprint'):
            z = [(moves.cycle(n, k / 24)[0][moves.IX['LeftUpLeg']] @ np.array([0, -1., 0]))[2] for k in range(24)]
            self.assertIn(int(np.argmax(z)), (0, 1, 23), n)

    def test_all_turns_are_turns(self):
        for R in (moves.cycle('run', .3)[0], moves.clip('shot', -.1)[0], moves.pose(moves.Q.P(lean=20, Lkn=90)), moves.blend(moves.cycle('jog', .1)[0], moves.cycle('run', .6)[0], .4)):
            self.assertLess(np.abs(R @ R.transpose(0, 2, 1) - np.eye(3)).max(), 2e-2)
            self.assertTrue((np.linalg.det(R) > .9).all())

    def test_the_shot_is_hit_with_the_left_foot_and_goes_forward(self):
        a, b = moves.clip('shot', -.12)[0], moves.clip('shot', .02)[0]; i = moves.IX['LeftLeg']; down = np.array([0, -1., 0])
        self.assertGreater((b[i] @ down)[2] - (a[i] @ down)[2], .5)
        self.assertLess(abs(moves.clip('shot', 0)[1][2]), .6)


class Cloth(unittest.TestCase):
    def test_a_sheet_held_at_the_top_hangs_and_keeps_its_length(self):
        n = 9; x, y = np.meshgrid(np.linspace(0, .4, n), np.linspace(1.4, 1.0, n)); P = np.stack([x.ravel(), y.ravel(), np.zeros(n * n)], 1); F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
        c = cloth.Cloth(P, F, (P[:, 1] > 1.39).astype(float), 1.0, .05); far = np.array([[0, 0, -9.], [1, 0, -9.], [0, 1, -9.]]); c.partners(P, far, 3); N = np.tile([0, 0, 1.], (3, 1))
        for k in range(20): q = c.step(P, far, N, np.zeros(3), 1 / 24, wind=(0, 0, 3), first=k == 0)
        self.assertLess(np.abs(q[:n] - P[:n]).max(), .01)
        self.assertGreater(np.abs(q[-n:, 2]).max(), .03)
        self.assertLess(np.linalg.norm(q[-n:] - q[:n], axis=1).max(), .47)


class Player(unittest.TestCase):
    def test_a_player_stands_on_the_grass(self):
        try: import bpy                # noqa: F401
        except ImportError: self.skipTest('no bpy')
        from player import Footballer
        f = Footballer('barcelona-2017', 'TEST', 10, height=1.70, near=False); M = f.frames(moves.named(moves.pose(moves.Q.P())), moves.CANON); y = -f.low(M); f.place(M, (0, y, 0), sim=False)
        self.assertAlmostEqual(f.height, 1.70)
        self.assertTrue(.7 < y < 1.1, y)
        head = (M['head'][:3, :3] @ f.head['head'] + M['head'][:3, 3])[1] + y
        self.assertTrue(1.3 < head < 1.65, head)


if __name__ == '__main__':
    unittest.main()
