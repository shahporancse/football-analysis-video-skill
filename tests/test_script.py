"""The voice-over read as a whole."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video', 'scripts'))
import folders  # noqa: E402, F401
import readthrough as r  # noqa: E402


def film(rows, goals=()):
    """rows: (name, seconds, pitch, text)"""
    t, sections, words = 0.0, [], []
    for name, length, pitch, text in rows:
        sections.append(dict(name=name, title=name, start=t, end=t + length, pitch=pitch))
        ws = text.split()
        words += [dict(t=t + i / 2.6, text=w) for i, w in enumerate(ws)]
        t += length
    return dict(total=t, sections=sections, words=words, goals=list(goals))


class Order(unittest.TestCase):
    def test_a_late_first_goal_is_named(self):
        slow = film([('intro', 20, True, 'Hello.'), ('history', 100, False, 'Long ago.'), ('goal1', 200, True, 'Goal.')], [140])
        self.assertTrue(any('first goal section starts at 2:00' in p for p in r.problems(slow)))
        self.assertFalse(r.problems(film([('intro', 20, True, 'Hello.'), ('goal1', 300, True, 'Goal.')], [40])))

    def test_no_goals_no_complaint(self):
        self.assertFalse(r.problems(film([('intro', 200, True, 'Nil nil.'), ('end', 200, True, 'That was it.')])))

    def test_three_cards_in_a_row(self):
        cards = film([('a', 20, True, 'x'), ('b', 20, False, 'x'), ('c', 20, False, 'x'), ('d', 20, False, 'x')])
        self.assertTrue(any('3 sections in a row' in p for p in r.problems(cards)))


class Claims(unittest.TestCase):
    def test_absolutes_and_numbers_are_listed(self):
        found = r.claims('Every cross was met by Gabriel. The back line held. They had 12 shots. তারা কখনো থামেনি।')
        self.assertEqual([bool(sure) for _, sure in found], [True, False, True])

    def test_a_sentence_said_twice(self):
        twice = film([('a', 20, True, 'United threw on Cunha and Zirkzee'), ('b', 20, True, 'Then United threw on Cunha and Zirkzee')])
        self.assertTrue(any('both say' in p for p in r.problems(twice)))


if __name__ == '__main__':
    unittest.main()
