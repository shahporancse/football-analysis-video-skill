"""Three pieces from one match's real data: a passing network, a heat map and a goal played back from recorded positions."""
from kit import *
from maps import heat_map, pass_network
from matchdata import track


def network():
    sc = mk('network', title='THE PASSES', sub='MELBOURNE VICTORY')
    left = cue(sc, 'Jackson and Bos')
    pass_network(sc, 0.0, sc.duration, 'home', focus=[(left, sc.duration, ('h4', 'h28'), 'THE LEFT SIDE BUILDS')])
    sc.score, sc.minute = (0, 0), "57'"
    return sc


def heat():
    sc = mk('heat', title='THE WINGER', sub='LOGAN ROGERSON')
    heat_map(sc, 0.0, sc.duration, 'a27', note='One of them was the goal')
    sc.score, sc.minute = (0, 0), "63'"
    return sc


def goal():
    """Nothing here is drawn by hand: players and ball come from data/track.csv."""
    sc = mk('goal', tail=1.6, title="GOAL  ·  64'", sub='ROGERSON  ·  REAL POSITIONS')
    line, far = cue(sc, 'De Vries runs'), cue(sc, 'Rogerson waits')
    end = track(sc)
    sc.warp = [(-10, 0), (0.2, 0), (line, 1.6), (far, 6.6), (far + 2.6, end), (1000, end)]
    sc.cam = [(-0.5, 24, 44, 66, 40, 42, 0), (line, 15, 48, 58, 32, 42, 0), (far, 11, 44, 48, 26, 40, 0), (far + 2.6, 8, 38, 34, 17, 38, 0)]
    sc.highlights += [(line, far, 'a15'), (far, sc.duration, 'a27')]
    sc.score, sc.minute = (0, 0), "64'"
    shot = far + 2.6 * (9.9 - 6.6) / (end - 6.6)
    sc.score_changes.append((shot, (0, 1)))
    sc.sfx += [(shot - 0.4, 'kick', -2), (shot, 'roar', -3)]
    return sc
