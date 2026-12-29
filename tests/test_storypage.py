"""Where the storyboard page cuts a scene into shots, and a long film into parts."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video', 'scripts'))
import folders  # noqa: E402, F401
import storypage  # noqa: E402

TEXT = "Seventeen minutes, and it starts with the goalkeeper. Martínez goes long, over the whole press. Palestra runs into the space behind him, and wins the corner. Neto takes it with his left foot."
WORDS = [dict(text=w, start=i * 0.4, end=i * 0.4 + 0.35) for i, w in enumerate(TEXT.split())]
END = len(WORDS) * 0.4


class Shots(unittest.TestCase):
    def test_automatic_shots_begin_at_a_sentence_and_are_not_too_short(self):
        cuts = [t for t, _ in storypage.split('goal1', WORDS, 0, END, {})]
        self.assertEqual(cuts[0], 0)
        self.assertGreater(len(cuts), 1)
        self.assertTrue(all(b - a >= 2.5 for a, b in zip(cuts, cuts[1:] + [END])))

    def test_board_cuts_at_the_words_with_accents_and_commas(self):
        cuts = storypage.split('goal1', WORDS, -0.3, END, {'goal1': [['Seventeen minutes', 'a'], ['martínez goes long', 'b'], ['not said', 'x'], ['Neto takes', 'c']]})
        self.assertEqual([s for _, s in cuts], ['a', 'b', 'c'])
        self.assertEqual(cuts[0][0], -0.3)
        self.assertAlmostEqual(cuts[1][0], 8 * 0.4 - 0.12)

    def test_parts_of_about_two_minutes_hold_every_scene_once(self):
        scenes = [dict(name=i, start=i * 25, end=i * 25 + 25) for i in range(20)]
        parts = storypage.groups(scenes)
        self.assertEqual(len(parts), 4)
        self.assertEqual([s for p in parts for s in p], scenes)


if __name__ == '__main__':
    unittest.main()
