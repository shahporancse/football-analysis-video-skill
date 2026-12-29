"""The cartoon 3D look: poses, kits, the change from a clip into 3D, and finding the camera of a picture. Drawing is skipped where OpenGL is missing."""
import os, sys, unittest
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video', 'toon3d')
sys.path.insert(0, ROOT)
try:
    import clip3d, kits, look2d, rig, stage    # noqa: E402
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


    def test_a_loose_shirt_is_cut_out_and_carries_the_number(self):
        a, b = (np.asarray(kits.loose('barcelona-2017', 'MESSI', n)).astype(int) for n in (10, 7))
        self.assertEqual(a[-1, 0, 3], 0)                                   # nothing beside the shirt
        self.assertEqual(a[a.shape[0] // 2, a.shape[1] // 2, 3], 255)
        self.assertGreater(np.abs(a - b).sum(), 0)


class Banner(unittest.TestCase):
    def test_it_is_there_only_between_its_two_times(self):
        from PIL import Image
        card = look2d.banner('GOAL', 'MESSI', 'ASSIST  JORDI ALBA', '90+2', 'RMA 2-3 FCB', Image.new('RGBA', (300, 300), (200, 150, 120, 255)), '#a5143c', '#1b3f9c')

        def seen(t):
            im = Image.new('RGBA', (1080, 1920), (0, 0, 0, 255))
            look2d.slide(im, card, t, (1.0, 3.0, 250))
            return np.asarray(im)[..., :3]
        self.assertEqual(seen(.9).max(), 0)
        self.assertEqual(seen(3.1).max(), 0)
        full = seen(2.0)
        self.assertGreater(full[:420].max(), 200)
        self.assertEqual(full[420:].max(), 0)                              # stays in the top of the picture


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


class Surroundings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.S = stage.Stage(270, 480)
        except SystemExit as e:
            raise unittest.SkipTest(str(e))

    def far(self, a, b):
        return np.abs(a.astype(int) - b).mean()

    def test_the_crowd_and_its_flags_change_with_the_mood(self):
        cam = stage.Cam((30, 2, 0), (60, 9, 0), 50)
        quiet, loud, stunned, flags = (self.S.shoot(cam, [], t=1.0, jump=0, **k)[0] for k in (dict(cheer=0), dict(cheer=1), dict(cheer=0, stun=1), dict(cheer=0, flags=1)))
        for other in (loud, stunned, flags):
            self.assertGreater(self.far(quiet, other), .5)

    def test_flags_wave(self):
        cam = stage.Cam((30, 2, 0), (60, 9, 0), 50)
        a, b = (self.S.shoot(cam, [], t=t, jump=0, cheer=0, flags=1)[0] for t in (1.0, 1.4))
        self.assertGreater(self.far(a, b), .5)

    def test_a_box_and_a_cloth_can_be_put_in_the_picture(self):
        cam = stage.Cam((0, 1.5, 4), (0, 1.2, 0), 40)
        nothing = self.S.shoot(cam, [], t=0)[0]
        m = np.diag([.5, .5, .5, 1.0]); m[1, 3] = 1.2
        box = self.S.shoot(cam, [], t=0, props=[('box', m, '#ffd21f')])[0][240, 135].astype(int)
        self.assertGreater(box[0], box[2] + 60)                            # yellow
        x, y = np.meshgrid(np.linspace(-.52, .52, 25), np.linspace(1.6, .8, 25))
        cloth = self.S.sheet(kits.loose('barcelona-2017', 'MESSI', 10))
        self.assertGreater(self.far(nothing, self.S.shoot(cam, [], t=0, props=[('sheet', cloth, np.stack([x, y, 0 * x], -1))])[0]), 2)

    def test_the_grass_in_front_of_the_goal_is_worn(self):
        cam = stage.Cam((40, 12, 0), (50, 0, 0), 40)
        worn = self.S.shoot(cam, [], t=0)[0]
        self.S.worn = 0.0
        new = self.S.shoot(cam, [], t=0)[0]
        self.S.worn = 1.0
        self.assertGreater(worn[..., 0].mean(), new[..., 0].mean())        # browner


class RealClip(unittest.TestCase):
    """The real clip in front of the example film: credited, short, and not in the repository."""
    def test_named_and_short(self):
        import json
        folder = os.path.join(os.path.dirname(clip3d.__file__), 'example-three-chances')
        with open(os.path.join(folder, 'clip.json'), encoding='utf-8') as fh:
            c = json.load(fh)
        self.assertTrue(1 <= c['to'] - c['from'] <= 3)
        self.assertTrue(c['link'].startswith('https://') and 'CC BY' in c['credit'] and 'Creative Commons' in c['licence'])
        self.assertEqual([t for t, _ in c['x']], sorted(t for t, _ in c['x']))
        self.assertTrue(all(0 <= x <= 1 for _, x in c['x']))

    def test_hoops_go_round_the_shirt(self):
        im = kits.shirt(kits.KITS['barcelona-2016'], '', 0)
        col = lambda y: im.getpixel((kits.TW + 40, int(kits._y(y))))
        self.assertGreater(col(.10)[0], 120)        # red band
        self.assertLess(col(.20)[0], 60)            # blue between two bands


if __name__ == '__main__':
    unittest.main()
