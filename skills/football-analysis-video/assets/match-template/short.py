"""Tactical Short (9:16): hook, every goal in full, outro. Reuses the long video's scenes."""
import breakdown as B
from kit import *
from vertical import big_line, follow_cta, full, score_card


def hook(img, s):
    big_line(img, s, 0.0, 9, 'ONE PASS', 620, 190, WHITE)
    big_line(img, s, 1.0, 9, 'BEAT THE WHOLE BLOCK', 800, 96, GOLD)


def outro(img, s):
    score_card(img, s, 0.0, 5.0, 600)
    follow_cta(img, s, 5.0, 60)


# Show the freeze-frame from above, where the shape is easy to read.
_goal = B.goal1()
PRESS, STEP = cue(_goal, 'nobody presses'), cue(_goal, 'the full-back')

SEGS = [
    dict(scene=B.intro, name='short_hook', va=0.4, end=4.2, kind='hook', draw=hook),
    full(B.goal1, 0, ("GOAL 1  ·  23'", 'THE FREE MAN OUTSIDE', HOME_COL), boards=[(PRESS + 0.2, STEP, -4, 72)]),
    dict(scene=B.verdict, name='verdict', va=0.5, end=9.0, kind='outro', draw=outro, headline=('FULL TIME', 'HOME CITY 1-0 AWAY TOWN', HOME_COL)),
]
