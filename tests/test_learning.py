"""python -m unittest discover tests"""
import contextlib, io, json, os, sys, tempfile, unittest, zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'skills', 'football-analysis-video', 'scripts'))
import folders  # noqa: E402, F401
import openings, retention, topics

EN = {'home': {'name': 'ARSENAL'}, 'away': {'name': 'MAN UNITED'}, 'score': [3, 2], 'players': {'maz': {'name': 'MAZRAOUI'}}}
BN = {'teams': {'home': {'name': 'আর্সেনাল', 'players': [{'n': 8, 'name': 'ওডেগার্ড'}]}, 'away': {'name': 'রিয়াল মাদ্রিদ', 'players': []}}, 'result': [2, 4]}
TIMES = {'total': 600.0, 'sections': [{'name': n, 'title': n, 'start': a, 'end': b} for n, a, b in (('Intro', 0, 30), ('Head-to-head', 30, 120), ('Goal 1', 120, 500), ('Verdict', 500, 600))],
         'words': [{'t': 61.0, 'text': 'They'}, {'t': 61.5, 'text': 'last'}, {'t': 62.0, 'text': 'met'}, {'t': 300.0, 'text': 'Watch'}]}


def curve():
    """1 point lost per step in the head-to-head, 0.2 elsewhere, and 6 at once at 60 seconds."""
    out, v = [], 100.0
    for i in range(100):
        out.append(v)
        v -= 6 if i == 9 else 1 if 5 <= i < 20 else 0.2
    return out


class Openings(unittest.TestCase):
    def test_the_result_needs_a_question(self):
        for text, cfg in (('Arsenal three, Manchester United two!', EN), ('Arsenal 3-2 Man United. What a game.', EN), ('আর্সেনাল দুই, রিয়াল মাদ্রিদ চার।', BN)):
            self.assertIn('no question', ' '.join(openings.notes(text, cfg, False)))
            self.assertNotIn('no question', ' '.join(openings.notes(text, cfg)))      # one line of five: the question comes in the next
        self.assertEqual(openings.notes('Arsenal three, Manchester United two. But United had the better chances. So how did they lose?', EN, False), [])
        self.assertEqual(openings.notes("Arsenal three, Manchester United two. Let's look at how it happened.", EN, False), [])

    def test_a_good_line_has_no_notes(self):
        self.assertEqual(openings.notes('Look at Mazraoui. He is watching the ball.', EN), [])
        self.assertEqual(openings.notes('One against two, and Mazraoui gets no help.', EN), [])
        self.assertEqual(openings.notes('তেরো মিনিটে ওডেগার্ড এক গোল ফেরালেন।', BN), [])

    def test_greetings(self):
        for text, cfg in (('Welcome back! Arsenal again.', EN), ('স্বাগতম, আজ আর্সেনাল।', BN)):
            self.assertIn('says nothing about the match', ' '.join(openings.notes(text, cfg)))
        self.assertNotIn('says nothing', ' '.join(openings.notes('Othello Mazraoui', EN)))

    def test_the_voice_must_start_with_the_chosen_line(self):
        cfg = {**EN, 'openings': {'long': ['Look at Mazraoui. He is watching.', 'b', 'c']}}
        self.assertEqual(openings.problems(cfg, '[calm] Look at Mazraoui. He is watching.', 'long'), [])
        self.assertIn('does not start', openings.problems(cfg, 'Watch Mazraoui now, all alone.', 'long')[0])
        self.assertIn('no "openings"', openings.problems(EN, '', 'long')[0])
        self.assertEqual(openings.options({'openings': {'short': ['x']}}, 'feed'), ['x'])


class Retention(unittest.TestCase):
    def export(self, folder, translated=False, comma=False):
        path, number = os.path.join(folder, 'x.zip'), lambda x: f'"{x:.2f}"'.replace('.', ',') if comma else f'{x:.2f}'
        head = 'Posición (%),Retención (%)' if translated else 'Video position (%),Absolute audience retention (%)'
        with zipfile.ZipFile(path, 'w') as z:
            z.writestr('Todo.csv' if translated else 'All.csv', '\ufeff' + head + '\n' + '\n'.join(f'{i},{number(v)}' for i, v in enumerate(curve())))
            z.writestr('Detailed activity.csv', 'Video position (%),Started watching,Stopped watching,Seen\n' + '\n'.join(f'{i},{"1,000" if not i else 1},{60 if i == 10 else 2},{1000 - i}'.replace('1,000', '"1,000"') for i in range(100)))
            z.writestr('Subscribers.csv', 'Video position (%),Status,Retention\n' + '\n'.join(f'{i},Yes,50' for i in range(100)))
        return path

    def test_export_in_any_language(self):
        for translated, comma in ((False, False), (True, True)):
            with tempfile.TemporaryDirectory() as d:
                c, detail = retention.load(self.export(d, translated, comma))
                self.assertEqual([round(x, 2) for x in c], [round(x, 2) for x in curve()])
                self.assertEqual(detail[0], [1000, 2, 1000])

    def test_the_weak_section_and_the_drop_are_named(self):
        with tempfile.TemporaryDirectory() as d:
            r = retention.read(*retention.load(self.export(d)), TIMES)
        self.assertEqual(r['drops'][0]['section']['title'], 'Head-to-head')
        self.assertLessEqual(r['drops'][0]['start'], 60)
        self.assertEqual(r['drops'][0]['why'], 'left')
        self.assertEqual(r['drops'][0]['said'], 'They last met')
        text = retention.write(r, 'x')
        self.assertRegex(text, r'Head-to-head .*loses people fastest')
        self.assertEqual(text.count('loses people fastest'), 1)

    def test_an_even_curve_blames_nothing(self):
        r = retention.read([100 - i * 0.3 for i in range(100)], [None] * 100, TIMES)
        self.assertEqual(r['drops'], [])
        self.assertNotIn('fastest', retention.write(r, 'x'))

    def test_a_different_file_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'a.csv')
            with open(path, 'w') as fh:
                fh.write('a,b\n1,2\n')
            with self.assertRaises(SystemExit):
                retention.load(path)


class Topics(unittest.TestCase):
    def videos(self):
        day = 86400
        big = [{'channel': 'Big', 'title': f'Big {i}', 'views': 1_000_000, 'time': 1000 * day} for i in range(6)]
        small = [{'channel': 'Small', 'title': f'Small {i}', 'views': 1000, 'time': 1000 * day} for i in range(6)]
        return big + small + [{'channel': 'Small', 'title': 'How | it [works]', 'views': 9000, 'time': 1000 * day, 'url': 'https://example.com'},
                              {'channel': 'Small', 'title': 'Brand new', 'views': 10, 'time': 1099 * day}, {'channel': 'Tiny', 'title': 'x', 'views': 5}]

    def test_a_small_channel_can_win(self):
        ranked, thin = topics.rank(self.videos(), now=1100 * 86400)
        self.assertEqual((ranked[0]['channel'], ranked[0]['times'], thin), ('Small', 9, ['Tiny']))
        self.assertEqual(ranked[0]['usual'], 1000)      # the new video doesn't pull it down
        text = topics.write(ranked, thin, 2)
        self.assertIn('| 9.0x | 9.0k | 100 days |', text)
        self.assertIn('[How / it (works)](https://example.com)', text)
        self.assertNotIn('Big 1', text)

    def test_a_formation_is_not_a_score(self):
        rows = [{'channel': 'A', 'title': t, 'views': v} for t, v in [('The new 4-1-4-1 explained', 900)] * 5 + [('Derby 2-1', 100)] * 7]
        self.assertIn('| Title has a score | 0% | 100% |', topics.write(*topics.rank(rows), 2))

    def test_views_of_shorts_are_read_from_the_page(self):
        said = ['How, he scored 2 views, 3.4 thousand views - play Short', 'B, 1.2 million views - play Short', 'C, 1,234 views - play Short', 'D, 1 view - play Short', 'E, No views - play Short', 'F']
        page = {'a': [{'shortsLockupViewModel': {'entityId': f'shorts-shelf-item-v{i}', 'accessibilityText': t}} for i, t in enumerate(said)]}
        self.assertEqual(topics.shorts_views(f'<script>var ytInitialData = {json.dumps(page)};</script>'), {'v0': 3400, 'v1': 1_200_000, 'v2': 1234, 'v3': 1, 'v4': 0})
        self.assertEqual(topics.shorts_views('<html>Before you continue</html>'), {})

    def test_no_views_is_not_the_same_as_no_hits(self):
        text = topics.write([], [], 2)
        self.assertIn('gave no view counts', text)
        self.assertNotIn('Nothing reached', text)

    def test_nothing_found(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            topics.run(['nonsense'], d)


if __name__ == '__main__':
    unittest.main()
