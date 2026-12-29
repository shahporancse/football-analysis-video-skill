"""python -m unittest discover tests"""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'skills', 'football-analysis-video', 'scripts'))
import folders  # noqa: E402, F401
import package

MATCH = {'home': {'name': 'ARSENAL'}, 'away': {'name': 'MAN UNITED'}, 'score': [3, 2], 'occasion': 'PREMIER LEAGUE  ·  MATCHWEEK 16', 'sources': ['ESPN'],
         'goals': [{'minute': f"{m}'", 'team': t, 'name': 'SCORER'} for m, t in ((7, 'home'), (32, 'home'), (45, 'away'), (49, 'home'), (52, 'away'))]}


class Package(unittest.TestCase):
    def test_a_match_without_post_still_gets_everything(self):
        out = package.text('youtube', package.facts(MATCH), ['00:00 Intro'])
        for part in ('How Arsenal Beat Man United', 'Chapters\n00:00 Intro', "7' Scorer (Arsenal)", '- ESPN', '## Tags', '#Arsenal #ManUnited #TacticalAnalysis'):
            self.assertIn(part, out)

    def test_draw_has_no_winner(self):
        self.assertNotIn('Beat', ' '.join(package.draft_titles(package.facts({**MATCH, 'score': [1, 1]}))))

    def test_some_goals_only_means_no_goal_list(self):
        self.assertNotIn('Goals\n', package.text('youtube', package.facts({**MATCH, 'goals': MATCH['goals'][:2]})))

    def test_tags_stay_under_the_limit(self):
        tags = package.tags(package.facts({**MATCH, 'post': {'search': [f'a long search phrase number {i}' for i in range(60)]}}))
        self.assertLess(len(', '.join(tags)), 500)

    def test_bangla_hashtags_keep_their_vowels(self):
        self.assertEqual(package.hashtags(package.facts({**MATCH, 'post': {'hashtags': ['রিয়াল মাদ্রিদ']}}), 3), ['#রিয়ালমাদ্রিদ'])

    def test_each_platform_gets_its_own_limit_and_words(self):
        f = package.facts({**MATCH, 'post': {'titles': ['Main'], 'hashtags': list('abcdefg'), 'tiktok': {'titles': ['Only here']}}})
        self.assertIn('Only here', package.text('tiktok', f))
        self.assertNotIn('Only here', package.text('instagram', f))
        self.assertEqual(package.text('instagram', f).count('#A'), 1)
        self.assertEqual(len(package.hashtags(f, package.HASHTAGS['instagram'])), 5)

    def test_problems_are_named(self):
        f = package.facts({**MATCH, 'post': {'titles': ['x' * 101, 'Why it was 1 v 2'], 'summary': 'A great game.', 'question': '?'}})
        found = ' '.join(package.problems(f, ['1 v 2']))
        for part in ('101 characters', 'on the thumbnail and in the title', 'name neither team'):
            self.assertIn(part, found)

    def test_a_topic_without_a_match(self):
        f = package.facts({**{k: v for k, v in MATCH.items() if k not in ('score', 'goals')}, 'post': {'titles': ['How a high press works']}})
        self.assertIn('How a high press works', package.text('shorts', f))


if __name__ == '__main__':
    unittest.main()
