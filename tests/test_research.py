"""Finding the right match, reading transcripts, and keeping other people's words out of ours."""
import datetime as dt, json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video', 'scripts'))
import folders  # noqa: E402, F401
import research as r  # noqa: E402

DAY = dt.date(2026, 12, 20)


def video(i, title, when=dt.date(2026, 12, 21), views=10, about=''):
    return dict(id=i, title=title, description=about, view_count=views, timestamp=dt.datetime.combine(when, dt.time(12)).timestamp())


class Match(unittest.TestCase):
    def test_ways_to_write_it(self):
        for s in ('Arsenal vs Man Utd', 'Arsenal v Man Utd', 'Arsenal 3-2 Man Utd', 'Arsenal - Man Utd'):
            self.assertEqual(r.teams(s), ['Arsenal', 'Man Utd'])
        self.assertEqual(r.teams('Real Madrid vs Paris Saint-Germain'), ['Real Madrid', 'Paris Saint-Germain'])
        with self.assertRaises(SystemExit):
            r.teams('Arsenal')

    def test_the_right_match_and_order(self):
        sides = [r.called('Arsenal'), r.called('Manchester United')]
        vs = [video('a', 'Arsenal 3-2 Man Utd highlights', views=900), video('b', 'How Arsenal beat Man United', views=5), video('b', 'How Arsenal beat Man United'),
              video('c', 'Arsenal 3-2 Man Utd tactical analysis', dt.date(2023, 1, 23), 9000), video('d', 'Arsenal v Man City analysis'), video('e', 'Tactical battle', about='Arsenal against Manchester United')]
        kept, old = r.choose(vs, sides, DAY)
        self.assertEqual([v['id'] for v in kept], ['e', 'b', 'a'])
        self.assertEqual(old, 1)

    def test_manchester_alone_is_neither_club(self):
        self.assertFalse(r.about(video('x', 'Arsenal win in Manchester'), [r.called('Arsenal'), r.called('Manchester United')]))


class Words(unittest.TestCase):
    def test_caption_file(self):
        raw = json.dumps({'events': [{'tStartMs': 0}, {'tStartMs': 500, 'segs': [{'utf8': 'Watch'}, {'utf8': ' Rice'}]}, {'tStartMs': 900, 'segs': [{'utf8': '\n'}]}, {'tStartMs': 40000, 'segs': [{'utf8': 'Goal'}]}]})
        self.assertEqual(r.spoken(raw), [(0.5, 'Watch Rice'), (40.0, 'Goal')])

    def test_copied_sentences_are_found(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'v.txt'), 'w', encoding='utf-8') as fh:
                fh.write('[0:10] so the full-back is left alone\n[0:40] against two attackers every single time and nobody helps')
            hit = r.borrowed('Look. The full-back is left alone against two attackers every single time. Then goal.', d)
            self.assertEqual(len(hit), 1)
            self.assertIn('left alone against two', hit[0][0])
            self.assertFalse(r.borrowed('Nobody helps him, and two men are free on that side of the pitch.', d))


class Photos(unittest.TestCase):
    def test_only_free_large_photos_of_the_right_person(self):
        def p(title, licence, width=2000, year='2025'):
            return dict(title='File:' + title, imageinfo=[dict(mime='image/jpeg', width=width, height=width, url='u', descriptionurl='d',
                        extmetadata=dict(LicenseShortName={'value': licence}, Artist={'value': '<a href="x">Ann B</a>'}, DateTimeOriginal={'value': year}, GPSLatitude={'value': 51.5}))])
        pages = [p('Mikel Arteta old.jpg', 'CC BY 2.0', year='2013'), p('Mikel Arteta.jpg', 'CC BY-SA 4.0'), p('Mikel Arteta nc.jpg', 'CC BY-NC 2.0'), p('Mikel Arteta small.jpg', 'CC0', 300), p('Arsenal team.jpg', 'CC0')]
        found = r.candidates({'query': {'pages': dict(enumerate(pages))}}, 'Mikel Arteta')
        self.assertEqual([(c['title'], c['author']) for c in found], [('Mikel Arteta.jpg', 'Ann B'), ('Mikel Arteta old.jpg', 'Ann B')])


if __name__ == '__main__':
    unittest.main()
