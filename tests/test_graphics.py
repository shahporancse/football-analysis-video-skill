"""Unusual matches: the numbers and names that broke a graphic once."""
import os, sys, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video')
os.environ.update(FAV_MATCH=os.path.join(ROOT, 'assets', 'match-template'), VERT='1', FEED='0', VZOOM='0.56')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import folders  # noqa: E402, F401
from PIL import Image, ImageDraw  # noqa: E402
import analysis, board, hud, stats, vertical  # noqa: E402
from engine import ANTON, font    # noqa: E402


class Numbers(unittest.TestCase):
    def test_decimals_stay_as_written(self):
        for v in ('2.54', '89.5%', '66', '4-2', '1st'):
            self.assertEqual(stats.counting(v, 1), v)
        self.assertEqual(stats.counting('2.54', 0.5), '1.27')
        self.assertEqual(stats.counting('90%', 0.5), '45%')

    def test_nil_nil_can_be_drawn(self):
        rows = [('SHOTS ON TARGET', 0, 0, 0, 0, 0.1, None), ('xG', '0.00', '1.20', 0, 1.2, 0.1, (0, 9))]
        hud.stats_panel(Image.new('RGBA', (1920, 1920)), 3, dict(t0=0, t1=9, rows=rows))
        vertical.stat_card(Image.new('RGBA', (1080, 1920)), 3, 0, 9, rows)


class Room(unittest.TestCase):
    def test_a_long_name_gets_smaller(self):
        f = hud.shrink(font(ANTON, 60), 'OXLADE-CHAMBERLAIN', 200)
        self.assertLessEqual(f.getlength('OXLADE-CHAMBERLAIN'), 200)

    def test_text_never_leaves_its_panel(self):
        im = Image.new('L', (300, 100))
        hud.put_text(ImageDraw.Draw(im), (150, 50), 'BORUSSIA MÖNCHENGLADBACH', font(ANTON, 60), 255, 'mm')
        x0, _, x1, _ = im.getbbox()
        self.assertGreater(x0, 0)
        self.assertLess(x1, 300)

    def test_goals_close_together_stay_apart_and_on_the_line(self):
        xs = vertical.spots([3, 5, 44, 46, 47, 88, 89, 95, 121], 90, 990, 120)
        self.assertTrue(all(b - a >= 37.9 for a, b in zip(xs, xs[1:])))
        self.assertGreaterEqual(xs[0], 90)
        self.assertLessEqual(xs[-1], 990)
        self.assertEqual(vertical.spots([], 90, 990, 90), [])


class Shots(unittest.TestCase):
    def test_a_rebound_and_the_shot_before_it_are_one_chance(self):
        old = analysis.CFG.get('shots')
        shot = lambda minute, xg, **more: dict(minute=minute, team='home', player='x', xg=xg, result='off', yards=10, **more)
        try:
            analysis.CFG['shots'] = [shot("10'", 0.1), shot("81'", 0.2), shot("82'", 0.9, rebound=True), shot("85'", 0.3)]
            self.assertAlmostEqual(analysis.xg_total('home'), 0.1 + (1 - 0.8 * 0.1) + 0.3)
            self.assertAlmostEqual(analysis.xg_total('home', 60), 0.1)
            self.assertEqual(analysis.xg_total('away'), 0)
        finally:
            analysis.CFG.pop('shots') if old is None else analysis.CFG.update(shots=old)


class Board(unittest.TestCase):
    def test_the_lines_move_with_the_part_of_the_pitch_that_is_shown(self):
        k = board.BW / 60
        white = lambda im, x, top: im.getpixel((int((12 - 6) * k), int((top - x) * k)))[0] > 150   # y = 12 is outside both boxes
        end, middle = board.pitch(6, 66), board.pitch(6, 66, 72)
        self.assertTrue(white(end, 105, 108.5))
        self.assertTrue(white(middle, 52.5, 72))
        self.assertFalse(white(middle, 68.5, 72))


if __name__ == '__main__':
    unittest.main()
