"""The players on the pitch: how they move, names on the shirts, and labels that never pile up."""
import os, sys, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video')
os.environ.setdefault('FAV_MATCH', os.path.join(ROOT, 'assets', 'match-template'))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from PIL import Image  # noqa: E402
import figure, timeline    # noqa: E402
from engine import PLAYERS, label_img   # noqa: E402

ALL = list(PLAYERS)[:12]


def scene(spots):
    sc = timeline.Scene('goal1', 6, None)
    for pid, at in spots.items():
        sc.tracks[pid] = timeline.Track([(0, *at)])
    sc.ball_pos = lambda t: (60.0, 30.0, 0.0)
    return sc


class Movement(unittest.TestCase):
    def test_a_run_bends_both_knees(self):
        knees = [figure.posture('run', 0.5, 8, p / 4) for p in range(26)]
        self.assertGreater(max(abs(v[1]) for v in knees), 0.8)
        self.assertGreater(max(abs(v[3]) for v in knees), 0.8)

    def test_the_stride_follows_the_ground_covered(self):
        tr = timeline.Track([(0, 10, 30), (4, 30, 30), (4.01, 80, 30), (6, 80, 30)])
        self.assertAlmostEqual(tr.way(4), 20, delta=0.5)
        self.assertAlmostEqual(tr.way(6), 20, delta=1.4)      # the jump at a cut is not a run

    def test_nothing_snaps_between_two_poses(self):
        pid = ALL[0]
        sc = scene({pid: (60, 34)})
        sc.poses.append((2, 2.6, pid, 'kick', 0, 0.0))
        v = [sc.posture(pid, 1.7 + k / 30) for k in range(36)]
        self.assertLess(max(abs(a - b) for p, q in zip(v, v[1:]) for a, b in zip(p[:9], q[:9])), 1.0)

    def test_feet_stand_where_the_caller_puts_them(self):
        pic, (ox, oy) = figure.draw(9, dict(shirt=(200, 0, 0), sleeve=(200, 0, 0), shorts=(200, 0, 0), socks=(200, 0, 0), num=(255, 255, 255), trim=(255, 255, 255)), (200, 150, 120), (20, 20, 20), 0, figure.posture('idle'), 200)
        x0, y0, x1, y1 = pic.getbbox()
        self.assertAlmostEqual(y1, oy, delta=8)
        self.assertTrue(x0 < ox < x1)


class Shirts(unittest.TestCase):
    def test_a_long_name_stays_between_the_shoulders(self):
        for text in ('ISAK', 'OXLADE-CHAMBERLAIN'):
            self.assertLessEqual(figure.surname(text, (255, 255, 255), 35, 126, 1, 0).width, 126)

    def test_no_text_floats_over_the_pitch(self):
        pid = ALL[0]
        sc = scene({p: (50 + 5 * i, 34) for i, p in enumerate(ALL[:4])})
        sc.cam = [(0, 60, 34, 40, 26, 38, 0)]
        r = timeline.Renderer()
        r.frame(sc, 2.0)
        self.assertEqual(r.names, [])
        sc.highlights = [(0, 6, pid)]
        r.frame(sc, 2.0)
        self.assertEqual(len(r.names), 1)     # the arrow over the one who is talked about


class Names(unittest.TestCase):
    """The other way, "names": "above" in match.json."""
    def setUp(self):
        self.addCleanup(setattr, timeline, 'NAMES', timeline.NAMES)
        timeline.NAMES = 'above'

    def placed(self, spots, lit=()):
        sc = scene(spots)
        sc.highlights = [(0, 6, p) for p in lit]
        sc.cam = [(0, 60, 34, 40, 26, 38, 0)]
        r = timeline.Renderer()
        r.frame(sc, 2.0)
        return r.names

    def test_a_crowd_has_no_name_on_top_of_another(self):
        spots = {p: (56 + (i % 4) * 1.6, 31 + (i // 4) * 1.5) for i, p in enumerate(ALL)}
        names = self.placed(spots, lit=ALL[:1])
        self.assertGreater(len(names), 2)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
                if w > 0 and h > 0:
                    self.assertLess(w * h, 0.15 * min((q[2] - q[0]) * (q[3] - q[1]) for q in (a, b)))

    def test_with_room_everybody_has_a_name(self):
        spots = {p: (46 + (i % 3) * 13, 24 + (i // 3) * 10) for i, p in enumerate(ALL[:6])}
        self.assertEqual(len(self.placed(spots)), 6)

    def test_a_long_surname_stays_short_on_the_pitch(self):
        pid = ALL[0]; old = PLAYERS[pid]
        PLAYERS[pid] = (*old[:2], 'OXLADE-CHAMBERLAIN', *old[3:])
        label_img.cache_clear()
        try:
            self.assertLessEqual(label_img(pid, 20, False).width, 20 * 7)
        finally:
            PLAYERS[pid] = old; label_img.cache_clear()


if __name__ == '__main__':
    unittest.main()
