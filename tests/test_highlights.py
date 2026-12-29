"""The goal check: what a report leaves out has to be confirmed in the highlights and drawn that way."""
import os, sys, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video')
os.environ.update(FAV_MATCH=os.path.join(ROOT, 'assets', 'match-template'), VERT='0', FEED='0')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import folders  # noqa: E402, F401
import highlights as G  # noqa: E402
from engine import team_of  # noqa: E402
from timeline import Scene  # noqa: E402

SEEN = dict(scorer='h11', into='right', beaten=['a2'], seen='https://youtu.be/x 1:20')


def scene(end=105, post=None):
    """h11 shoots from 95, 40 into the right half of the goal as he sees it; a2 stands 2 m away."""
    sc = Scene('goal1', 12, 'goal1')
    m = lambda x, y: (x, y) if end else (105 - x, 68 - y)
    for pid, x, y in (('h11', 95, 40), ('a2', 94, 42), ('h9', 80, 20), ('a4', 70, 20), ('a1', 103, 34)):
        sc.P(pid, (0, *m(x, y)), (20, *m(x, y)))
    if post is not None:
        sc.kick(3, 4, 'h9', m(104.9, post))
        sc.kick(4, 5, m(104.9, post), 'h11')
    sc.kick(6, 7, 'h11', m(105.4, 36.5))
    sc.kick(7, 8, m(105.4, 36.5), m(106.5, 36))
    sc.score_changes.append((7.0, (1, 0)))
    return sc


def said(checked, sc=None, **goal):
    return G.problems([dict(name='WINGER', minute="23'", team='home', checked=checked, **goal)], [sc or scene()], team_of)


class Facts(unittest.TestCase):
    def test_nobody_looked(self):
        for c in (None, {}, {'scorer': '', 'into': '', 'post': '', 'beaten': [], 'with': [], 'seen': '', 'guess': []}):
            self.assertEqual(len(said(c)), 1)
            self.assertIn('nobody has watched the goal yet', said(c)[0])

    def test_all_confirmed(self):
        self.assertEqual(said(SEEN), [])
        self.assertEqual(said({**SEEN, 'beaten': 'none'}), [])

    def test_a_part_is_missing_or_guessed(self):
        self.assertIn('the beaten defender', said({**SEEN, 'beaten': []})[0])
        self.assertIn('still a guess: beaten', said({**SEEN, 'guess': ['beaten']})[0])
        self.assertIn('must be left, middle or right', said({**SEEN, 'into': 'top'})[0])


class Drawing(unittest.TestCase):
    def test_right_is_the_attackers_right_at_both_ends(self):
        for end in (105, 0):
            self.assertEqual(said(SEEN, scene(end)), [])
            self.assertIn('went in on the left', said({**SEEN, 'into': 'left'}, scene(end))[0])

    def test_the_post(self):
        self.assertEqual(said({**SEEN, 'post': 'right'}, scene(post=37.7)), [])
        self.assertIn('the drawing shows the right post', said({**SEEN, 'post': 'left'}, scene(post=37.7))[0])
        self.assertIn('shows no post', said({**SEEN, 'post': 'left'})[0])
        self.assertIn('names none', said(SEEN, scene(post=30.3))[0])

    def test_the_people(self):
        self.assertIn('h9 scored, but h11 plays the last ball', said({**SEEN, 'scorer': 'h9'})[0])
        self.assertIn('same team', said({**SEEN, 'beaten': ['h9']})[0])
        self.assertIn('a5 lost the scorer, but is not in the scene', said({**SEEN, 'beaten': ['a5']})[0])
        self.assertEqual(said({**SEEN, 'with': [['a2', 'h11']]}), [])
        self.assertIn('never brings them closer', said({**SEEN, 'with': [['a4', 'h11']]})[0])

    def test_the_eyes_and_the_fix_belong_to_the_beaten_man(self):
        sc = scene()
        sc.eyes.append(dict(t0=1, t1=2, p='a4', look='ball', fov=60, h=2, aim=1))
        sc.fixes = [dict(fix={'a4': (90, 30)})]
        out = ' '.join(said(SEEN, sc))
        self.assertIn('through the eyes of a4', out)
        self.assertIn('the fix moves a4', out)


class Flat(unittest.TestCase):
    def test_the_flat_look(self):
        goal = lambda **c: {'scenes': [dict(id='winner', minute="63'", checked=c, beats=[dict(do='shot', to=[105.5, 31]), dict(do='goal', who='home.9')])]}
        self.assertIn('nobody has watched', G.flat(goal())[0])
        ok = dict(scorer='home.9', into='left', beaten=['away.5'], seen='x 0:10')
        self.assertEqual(G.flat(goal(**ok)), [])
        self.assertEqual(len(G.flat(goal(**{**ok, 'scorer': 'home.8', 'into': 'right'}))), 2)


if __name__ == '__main__':
    unittest.main()
