"""A thumbnail is a reference picture and a prompt; the 3D picture is only made when asked for, and is looked at, not tested."""
import os, sys, unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video')
os.environ.update(FAV_MATCH=os.path.join(ROOT, 'assets', 'match-template'), VERT='1', FEED='0', VZOOM='0.56')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import folders  # noqa: E402, F401
from PIL import Image  # noqa: E402
import film, thumbnail  # noqa: E402,F401

PIC = Image.new('RGBA', (1080, 1920))


class Choice(unittest.TestCase):
    def made(self, spec, run):
        with mock.patch('film.parts', lambda: [None]), \
                mock.patch.multiple(thumbnail, blender=lambda: run, specs=lambda kind, ps: [dict(part=0, lines=['X'], **spec)],
                                 draw=lambda p, s: 'flat', draw3d=lambda *a: PIC.copy(), clubs=lambda *a: None):
            return ['flat' if i == 'flat' else '3D' for i, _ in thumbnail.make('short')]

    def test_the_reference_is_the_default(self):
        self.assertEqual(self.made({}, ['python']), ['flat'])

    def test_3d_only_when_asked_and_possible(self):
        self.assertEqual(self.made({'render': True}, ['python']), ['3D'])
        self.assertEqual(self.made({'render': True}, None), ['flat'])
        self.assertEqual(self.made({'render': True, 'photo': 'x.png'}, ['python']), ['flat'])


class Prompt(unittest.TestCase):
    def test_words_number_and_shape_but_no_real_name(self):
        pid, p = next(iter(thumbnail.PLAYERS.items()))
        text = thumbnail.prompt({'lines': ['2 JOBS'], 'player': pid, 'rings': [pid], 'arrows': [], 'mood': 'worried'}, 'short')
        for part in ('9:16', '"2 JOBS"', f'number "{p[1]}"', 'does not look like any real person', 'No other text'):
            self.assertIn(part, text)
        self.assertNotIn(p[2].lower(), text.lower())


if __name__ == '__main__':
    unittest.main()
