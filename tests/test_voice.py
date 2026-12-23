"""The free draft voice: names, word times and what is sent to ElevenLabs. No sound is made here."""
import os, sys, tempfile, unittest
from types import SimpleNamespace as T
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'football-analysis-video', 'scripts'))
import numpy as np  # noqa: E402
import voice        # noqa: E402

SAY = {'Dijk': 'dˈaɪk', 'Van Dijk': 'van dˈaɪk', 'Caicedo': 'kaɪsˈeɪdəʊ'}


class Speaker:
    """Says every letter in a tenth of a second."""
    tokenizer = T(phonemize=lambda s, lang: s.lower())

    def create_timed(self, text, *a, **k):
        return np.zeros(len(text) * 2400, np.float32), 24000, [T(phoneme=c, start=i / 10, end=(i + 1) / 10) for i, c in enumerate(text)]


class Voice(unittest.TestCase):
    def test_listed_names_are_said_as_written_and_the_longest_wins(self):
        self.assertEqual(voice.sound('Then Van Dijk passes', SAY, str.lower), 'then van dˈaɪk passes')
        self.assertEqual(voice.sound('Caicedos', SAY, str.lower), 'caicedos')

    def test_captions_keep_the_text_and_times_go_forward(self):
        text = '[excited] Van Dijk goes, but Caicedo is free! He had 2.54 of it.'
        _, words = voice.speak(Speaker(), text, SAY, 'x', 'en-gb', 1)
        self.assertEqual(' '.join(w['text'] for w in words), 'Van Dijk goes, but Caicedo is free! He had 2.54 of it.')
        for a, b in zip(words, words[1:]):
            self.assertLessEqual(a['end'], b['start'] + 1e-6)

    def test_elevenlabs_gets_names_between_slashes(self):
        cfg = {'say': SAY, 'narration': {'goal1': 'Caicedo scores.'}}
        self.assertEqual(voice.lines(cfg), [('goal1', '/kaɪˈseɪdəʊ/ scores.')])

    def test_a_paid_recording_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(sys.modules, {'kokoro_onnx': T(Kokoro=None)}):
            path = os.path.join(d, 'goal1.mp3')
            open(path, 'w').write('paid')
            voice.run({'narration': {'goal1': 'Goal.'}}, d)
            self.assertEqual(open(path).read(), 'paid')


if __name__ == '__main__':
    unittest.main()
