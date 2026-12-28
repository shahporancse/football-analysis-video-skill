"""The cartoon 3D look: poses, kits, the change from a clip into 3D, and finding the camera of a picture. Drawing is skipped where OpenGL is missing."""
import os, sys, unittest
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video', 'toon3d')
sys.path.insert(0, ROOT)
try:
    import clip3d, kits, rig, stage    # noqa: E402
except ImportError as e:
    raise unittest.SkipTest(f'needs scripts/requirements-toon3d.txt: {e}')

LINES = [(0, 0, 0), (0, 0, 9.15), (0, 0, -9.15), (9.15, 0, 0), (-9.15, 0, 0), (0, 0, -34), (36, 0, -20.16), (36, 0, 20.16), (47, 0, -9.16), (52.5, 2.44, 3.66)]


class Poses(unittest.TestCase):
    def test_feet_stay_near_the_ground_in_a_run(self):
        r = rig.Rig('slim')
        low = []
        for k in range(16):
            r.solve(0, 0, 0, rig.run(k / 16), 1.0)
            low.append(min(r.world[n][0][1] for n in ('LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase')))
        self.assertLess(max(low), .30)
        self.assertGreater(min(low), -.05)

    def test_a_recorded_pose_moves_only_the_bones_it_turns(self):
        sys.path.insert(0, os.path.join(ROOT, '..', 'real3d'))
        import moves
        r = rig.Rig('slim')
        R = np.stack([np.eye(3)] * len(moves.PARTS))
        r.solve(0, 0, 0, dict(turns=R), 1.0)
        still = {n: r.world[n][0].copy() for n in ('LeftFoot', 'RightFoot', 'Head')}
        self.assertGreater(still['Head'][1], 1.3)
        for n in ('LeftFoot', 'RightFoot'):
            self.assertLess(still[n][1], .2)
        c = np.cos(1.0), np.sin(1.0)
        R[moves.IX['LeftLeg']] = np.array([[1, 0, 0], [0, c[0], -c[1]], [0, c[1], c[0]]])        # one bent knee moves one foot
        r.solve(0, 0, 0, dict(turns=R), 1.0)
        d = {n: np.linalg.norm(r.world[n][0] - still[n]) for n in still}
        self.assertGreater(d['LeftFoot'], .15)
        self.assertLess(d['RightFoot'], .05)

    def test_a_path_goes_through_its_points(self):
        K = [(0, 0, 0), (1, 5, 1), (3, 12, 0)]
        for t, x, z in K:
            self.assertLess(np.hypot(*(rig.path(K, t) - (x, z))), .01)


class Kits(unittest.TestCase):
    def test_every_kit_paints_a_shirt_with_a_number(self):
        for name, k in kits.KITS.items():
            with self.subTest(name):
                a, b = np.asarray(kits.shirt(k, 'NAME', 10)), np.asarray(kits.shirt(k, 'NAME', 7))
                self.assertGreater(np.abs(a.astype(int) - b).sum(), 0)


class Change(unittest.TestCase):
    def setUp(self):
        self.a, self.b = np.full((320, 180, 3), 40, 'u1'), np.full((320, 180, 3), 200, 'u1')
        self.m = np.zeros((320, 180), 'u1')
        self.m[130:190, 70:110] = 255

    def test_starts_as_the_clip_and_ends_as_3d(self):
        self.assertTrue((clip3d.change(self.a, self.b, self.m, 0) == self.a).all())
        self.assertTrue((clip3d.change(self.a, self.b, self.m, 1) == self.b).all())

    def test_players_turn_before_the_rest(self):
        q = clip3d.change(self.a, self.b, self.m, .2)
        self.assertGreater(q[140:180, 80:100].mean(), 150)
        self.assertLess(q[:20, :20].mean(), 60)

    def test_it_only_grows(self):
        new = [(clip3d.change(self.a, self.b, self.m, u) > 190).all(-1).mean() for u in (.2, .4, .6, .8, .95)]
        self.assertEqual(new, sorted(new))


class Camera(unittest.TestCase):
    def test_finds_the_camera_of_a_picture(self):
        for c in (stage.Cam((5, 20, 70), (30, 0, 0), 25, roll=2), stage.Cam((-14, 13, 62), (-10, .6, 16), 16)):
            P = [p for p in LINES if (q := c.project(p, 1920, 1080)) and 0 < q[0] < 1920 and 0 < q[1] < 1080]
            got, miss = clip3d.match_camera([c.project(p, 1920, 1080)[:2] for p in P], P, 1920, 1080)
            self.assertLess(miss, .5)
            self.assertLess(np.linalg.norm(got.eye - c.eye), .5)

    def test_refuses_too_few_points(self):
        with self.assertRaises(ValueError):
            clip3d.match_camera([(0, 0)] * 4, [(0, 0, 0)] * 4, 1920, 1080)


class Drawing(unittest.TestCase):
    def test_a_player_is_in_the_picture_in_his_colour(self):
        try:
            S = stage.Stage(270, 480)
        except SystemExit as e:
            self.skipTest(str(e))
        p = S.player('barcelona-2017', 'MESSI', 10)
        img, mask, _ = S.shoot(stage.Cam((0, 1.1, 4), (0, .95, 0), 40), [(p, 0, 0, np.pi, rig.P())])
        self.assertGreater((mask > 128).mean(), .04)
        c = img[mask > 128].astype(int)
        self.assertGreater(((c[:, 2] > c[:, 0] + 30)).mean(), .25)      # mostly blue


if __name__ == '__main__':
    unittest.main()
