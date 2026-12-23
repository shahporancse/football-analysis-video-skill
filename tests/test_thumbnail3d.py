"""Which way a thumbnail is drawn. The 3D picture itself needs Blender and is looked at, not tested."""
import os, sys, unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video')
os.environ.update(FAV_MATCH=os.path.join(ROOT, 'assets', 'match-template'), VERT='1', FEED='0', VZOOM='0.56')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from PIL import Image  # noqa: E402
import film, thumbnail  # noqa: E402,F401

PIC = Image.new('RGBA', (1080, 1920))


class Choice(unittest.TestCase):
    def made(self, spec, run):
        with mock.patch('film.parts', lambda: [None]), \
                mock.patch.multiple(thumbnail, blender=lambda: run, specs=lambda kind, ps: [dict(part=0, **spec)],
                                 draw=lambda p, s: 'flat', draw3d=lambda *a: PIC.copy(), clubs=lambda *a: None):
            return ['flat' if i == 'flat' else '3D' for i in thumbnail.make('short')]

    def test_3d_when_blender_is_here(self):
        self.assertEqual(self.made({}, ['python']), ['3D'])

    def test_flat_without_blender_or_when_asked(self):
        self.assertEqual(self.made({}, None), ['flat'])
        self.assertEqual(self.made({'flat': True}, ['python']), ['flat'])
        self.assertEqual(self.made({'photo': 'x.png'}, ['python']), ['flat'])


if __name__ == '__main__':
    unittest.main()
