"""One interface over both formats, so rendering, storyboards and mixing don't care which one they are given."""
from config import VERT
from engine import FPS
from hud import build_caption_groups, draw_hud
from timeline import Renderer

_renderer = None


def renderer():
    global _renderer
    if _renderer is None:
        _renderer = Renderer()
    return _renderer


class Part:
    """A section of the finished video. `s` is always narration time (0 = the voice starts)."""
    def __init__(self, src):
        if VERT:
            import vertical
            self.seg, self.sc = src, vertical.build(src)
            self.name, self.va, self.length = src['name'], src['va'], src['va'] + src['end']
            self.words = [w for w in self.sc.vwords if w['start'] < src['end']]   # a hook may stop in the middle of the scene's text
            self.chip = src.get('headline')
            if callable(self.chip):
                self.chip = self.chip(self.length)
            self.sfx = [(vertical.inv(src, t), n, g) for t, n, g in self.sc.sfx]
            self.sfx = [x for x in self.sfx if x[0] is not None]
        else:
            self.sc = src()
            self.name, self.va, self.length = self.sc.name, self.sc.voice_at, self.sc.duration
            self.words, self.sfx = self.sc.words, self.sc.sfx
            chips = [o for o in self.sc.hud if o['type'] == 'chip']
            self.chip = (chips[0]['title'], chips[0]['sub']) if chips else None
        self.goals = [g for t, _ in self.sc.score_changes for g in [vertical.inv(src, t) if VERT else t] if g is not None]
        self.frames = int(round(self.length * FPS))
        self.gaps = src.get('gaps', []) if VERT else []
        self.kind = src.get('kind') if VERT else None
        self.captions = build_caption_groups(self.words, 0.0)

    def image(self, s):
        if VERT:
            import vertical
            return vertical.frame(self.seg, self.sc, renderer(), self.captions, s)
        img, _, _ = renderer().frame(self.sc, s)
        draw_hud(img, self.sc, s, self.captions)
        return img

    @property
    def text(self):
        return ' '.join(w['text'] for w in self.words if not w['text'].startswith('['))


def sources():
    if VERT:
        from short import SEGS
        return SEGS
    from scenes import LONG
    return LONG


def parts():
    return [Part(s) for s in sources()]
