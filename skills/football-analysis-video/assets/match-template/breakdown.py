"""The scenes both videos share: one function per section. Times are narration seconds; cue(sc, 'words') finds them.

Pitch: x 0-105 (home attack towards 105), y 0-68 (0 = far touchline, so a home left-winger has a small y).
"""
from kit import *

HOME_SHAPE = {'h1': (5, 34), 'h2': (28, 58), 'h4': (24, 42), 'h5': (24, 26), 'h3': (28, 10), 'h6': (42, 38), 'h8': (44, 28),
              'h7': (62, 58), 'h10': (60, 36), 'h11': (64, 9), 'h9': (72, 34)}
AWAY_BLOCK = {'a1': (101, 34), 'a2': (86, 17), 'a4': (87, 28), 'a5': (87, 40), 'a3': (86, 51),
              'a7': (75, 18), 'a6': (75, 29), 'a8': (75, 39), 'a11': (75, 50), 'a9': (63, 30), 'a10': (63, 40)}


def intro():
    sc = mk('intro', voice_at=1.5, tail=0.8)
    sc.labels = 'none'
    idle_team(sc, HOME_SHAPE, -2, 20)
    idle_team(sc, AWAY_BLOCK, -2, 20, seed=1)
    sc.hold(-2, 20, 'h6')
    sc.cam = [(-1.5, 52.5, 34, 110, 62, 40, -30), (6, 56, 34, 62, 28, 40, 6)]
    t = cue(sc, 'but the scoreline')
    sc.addh(type='title', t0=-1.2, t1=t)
    sc.dim.append((-1.2, 20, 90))
    sc.addh(type='kinetic', t0=t, t1=20, y=380, size=88, lines=[(t, 'THE SCORELINE HIDES', WHITE), (cue(sc, 'real story'), 'THE REAL STORY', GOLD)])
    sc.scorebug = False
    sc.sfx.append((-1.2, 'whistle', -4))
    return sc


def lineups():
    sc = mk('lineups', title='THE LINE-UPS', sub='4-2-3-1  vs  4-4-2 BLOCK')
    idle_team(sc, HOME_SHAPE, -1, 20, 0.3)
    idle_team(sc, AWAY_BLOCK, -1, 20, 0.3, 2)
    sc.hold(-1, 20, 'h6')
    away, banks = cue(sc, 'Away Town'), cue(sc, 'two compact')
    sc.cam = [(-0.5, 40, 36, 62, 44, 46, -4), (away - 0.3, 40, 36, 62, 44, 46, -4), (away + 1.2, 76, 36, 60, 42, 46, 4)]
    sc.addh(type='formation', t0=0.3, t1=away, team='home', name=CFG['home']['name'], text='4-2-3-1', side='L')
    sc.addh(type='formation', t0=away, t1=20, team='away', name=CFG['away']['name'], text='4-4-2 WITHOUT THE BALL', side='R')
    sc.add(type='line', t0=banks, t1=20, pts=['a2', 'a4', 'a5', 'a3'], col=RED)
    sc.add(type='line', t0=banks + 0.4, t1=20, pts=['a7', 'a6', 'a8', 'a11'], col=RED)
    sc.minute = 'KO'
    return sc


def goal1():
    """Cause first (free passer), then the consequence (free runner), then the finish."""
    sc = mk('goal1', tail=2.4, title="GOAL 1  ·  23'", sub='WINGER  ·  THE FREE MAN OUTSIDE')
    press, look, step, free, one = (cue(sc, w) for w in ('nobody presses', 'so he has', 'the full-back', 'leaves the winger', 'one pass'))
    # Freeze from the pressing point until the full-back steps in: scene time runs on, match time waits.
    f = step - press
    sc.warp = [(-10, -10), (press, press), (step, press), (1000, 1000 - f)]
    go = one - f                      # match time of the pass
    idle_team(sc, {k: v for k, v in HOME_SHAPE.items() if k not in ('h11', 'h6')}, -1, 40)
    idle_team(sc, {k: v for k, v in AWAY_BLOCK.items() if k not in ('a1', 'a2')}, -1, 40, seed=1)
    sc.P('h6', (-1, 44, 37), (go, 47, 37), (40, 50, 36))
    sc.P('h11', (-1, 70, 8), (press, 74, 8), (go, 84, 9), (go + 1.6, 94, 20), (go + 2.6, 97, 22), (40, 97, 22))
    sc.P('a2', (-1, 86, 16), (press, 86, 17), (go, 82, 25), (go + 1.6, 88, 24), (40, 90, 24))
    sc.P('a1', (-1, 102, 34), (go + 1.6, 102.5, 31), (go + 2.2, 103.5, 33), (40, 103.5, 33))
    sc.hold(-1, go, 'h6')
    sc.kick(go, go + 1.6, 'h6', 'h11', 3)
    sc.kick(go + 1.6, go + 2.1, 'h11', (105.4, 36.6), 0.5, 0, 0.6)
    sc.kick(go + 2.1, go + 3.5, (105.4, 36.6), (106.4, 36), 0, 0.6, 0)
    sc.pose(go + 1.5, go + 1.75, 'h11', 'kick')
    sc.pose(go + 2.6, 40, 'h11', 'celebrate')
    goal = go + 2.1 + f               # back to scene time
    sc.ripple[105] = go + 2.1
    sc.flashes.append(goal)
    sc.crowd_excite.append((goal, goal + 4))
    sc.score_changes.append((goal, (1, 0)))
    sc.sfx += [(one, 'kick', -6), (goal - 0.5, 'kick', -2), (goal, 'roar', -3)]
    sc.addh(type='goal', t0=goal + 0.1, t1=goal + 3, team='home', text="11  WINGER  23'   ·   1-0")
    sc.cam = [(-0.5, 58, 34, 58, 32, 42, -4), (press, 60, 32, 54, 30, 40, -2), (step, 74, 26, 50, 28, 40, 2), (one, 82, 22, 46, 25, 38, 4), (goal, 96, 28, 38, 18, 36, 8)]
    # cause
    sc.highlights += [(0.5, step, 'h6'), (free, goal + 3, 'h11')]
    sc.addh(type='freeze', t0=press, t1=step)
    sc.add(type='circle', t0=press, t1=step, p='h6', r=8, col=GREEN)
    sc.add(type='pulse_tag', t0=press + 0.2, t1=step, p='h6', text='NO PRESSURE', bg=(60, 240, 120), z=3.8)
    sc.add(type='line', t0=look, t1=step, pts=['a7', 'a6', 'a8', 'a11'], col=RED)
    # consequence
    sc.add(type='tag', t0=step + 0.4, t1=one, p='a2', text='DRAWN INSIDE', bg=(219, 0, 7), fg=WHITE, z=3.8)
    sc.add(type='zone', t0=free, t1=goal, poly=[(84, 4), (100, 4), (100, 22), (86, 20)], col=CYAN, pulse=True)
    sc.add(type='arrow', t0=one, t1=goal, a=(47, 37), b=(94, 20), bend=-4, col=YEL)
    sc.score, sc.minute = (0, 0), "23'"
    add_strip(sc)
    return sc


def verdict():
    sc = mk('verdict', tail=4.0, title='THE VERDICT')
    idle_team(sc, HOME_SHAPE, -1, 30)
    sc.labels = 'none'
    sc.hold(-1, 30, 'h6')
    q = cue(sc, 'who was')
    sc.cam = [(-0.5, 52, 34, 60, 34, 44, -20), (12, 52, 34, 56, 30, 44, 20)]
    sc.dim.append((-0.3, q, 130))
    sc.addh(type='table', t0=0.2, t1=q, bottom_at=1.0, title='LEAGUE TABLE', note='AFTER MATCHWEEK 1', rows=CFG['table'])
    sc.addh(type='endcard', t0=q, t1=60, sub_at=q + 1.5, cands=[('h11', "GOAL 23'"), ('h6', 'ASSIST')])
    sc.score, sc.minute = (1, 0), 'FT'
    return sc
