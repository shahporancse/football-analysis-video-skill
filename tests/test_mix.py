"""The sound of a finished video."""
import os, subprocess, sys, tempfile, unittest
from types import SimpleNamespace as T
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video')
os.environ.update(FAV_MATCH=os.path.join(ROOT, 'assets', 'match-template'), VERT='1', FEED='0', VZOOM='0.56')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import folders  # noqa: E402, F401
import numpy as np  # noqa: E402
import mix          # noqa: E402


class Voice(unittest.TestCase):
    def test_a_hook_that_stops_early_does_not_talk_over_the_next_section(self):
        tone = np.repeat(np.sin(np.arange(4 * mix.SR) / 20).astype(np.float32)[:, None], 2, 1)
        hook, after = (T(name=n, frames=f, length=f / mix.FPS, va=0.5, sfx=[], gaps=[], kind=None) for n, f in (('hook', 60), ('silent', 90)))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(mix, 'load', lambda name, missing: tone.copy() if name == 'hook' else None):
            out = os.path.join(d, 'mix.wav')
            mix.build([hook, after], out)
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', out, '-f', 'f32le', '-'], capture_output=True, check=True).stdout
        sound = np.abs(np.frombuffer(raw, np.float32).reshape(-1, 2))
        self.assertGreater(sound[mix.SR:int(1.9 * mix.SR)].max(), 0.05)
        self.assertLess(sound[2 * mix.SR:].max(), 0.001)


if __name__ == '__main__':
    unittest.main()
