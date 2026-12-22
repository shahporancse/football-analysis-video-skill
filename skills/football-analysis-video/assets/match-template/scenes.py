"""Long video (16:9): the data sections and the running order. See references/long-video.md for the full section list."""
from breakdown import goal1, intro, lineups, verdict
from kit import *


def stats():
    sc = mk('stats', tail=1.5, title='THE NUMBERS')
    sc.show_players = False
    sc.kick(-1, 0, (52.5, 34), (52.5, 34))
    sc.cam = [(-0.5, 52.5, 34, 70, 40, 44, -30), (15, 52.5, 34, 64, 34, 44, 30)]
    sc.dim.append((-0.5, 30, 120))
    shots, best = cue(sc, 'twelve shots'), cue(sc, 'better chances')
    # (label, home shown, away shown, home value, away value, appears at, highlighted from-to)
    sc.addh(type='stats', t0=0.2, t1=30, rows=[('SHOTS', 12, 7, 12, 7, shots - 0.8, (shots, best)), ('EXPECTED GOALS (xG)', 1.6, 0.7, 1.6, 0.7, best - 0.8, (best, 30)),
                                               ('POSSESSION', '55%', '45%', 55, 45, best, None)])
    sc.score, sc.minute = (1, 0), 'FT'
    return sc


LONG = [intro, lineups, goal1, stats, verdict]
