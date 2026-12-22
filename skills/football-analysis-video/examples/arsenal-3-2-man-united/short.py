"""Tactical Short for Arsenal 3-2 Man United: hook, every goal broken down in full, stats and table outro."""
import breakdown as S
from kit import *
from vertical import big_line, follow_cta, full, goal_tracker, players_card, score_card, stat_card, table_card


def hook(img, s):
    big_line(img, s, 0.1, 5.2, '5 GOALS', 560, 190, WHITE)
    big_line(img, s, 1.4, 5.2, '1 VAR PENALTY', 760, 120, GOLD)
    big_line(img, s, 3.0, 5.2, 'A COMEBACK... ALMOST', 920, 96, (255, 90, 90))
    score_card(img, s, 5.25, 9.8, 600)


def outro(img, s):
    stat_card(img, s, -0.3, 5.3, [('SHOTS', '11', '16', 11, 16, 0.3, (0.0, 3.2)), ('EXPECTED GOALS (xG)', '1.19', '2.84', 1.19, 2.84, 2.6, (3.3, 5.4))],
              verdict=(3.3, 'UNITED CREATED THE BETTER CHANCES'))
    players_card(img, s, 5.3, 13.2, [('rice', '66 PASSES  ·  89%  ·  2 INTERCEPTIONS', 5.5), ('white', '2 ASSISTS  ·  75 MINUTES', 8.9),
                                     ('fernandes', '2 GOALS  ·  5 SHOTS  ·  70 PASSES', 10.6)])
    table_card(img, s, 13.2, 17.8, [('1', 'ARSENAL', '37 PTS', '6 CLEAR AT THE TOP', (30, 170, 80), 13.4), ('2', 'MAN CITY', '31 PTS', '', None, 13.7),
                                    ('', '· · ·', '', '', None, 14.0), ('20', 'MAN UNITED', '11 PTS', 'BOTTOM OF THE TABLE', (200, 30, 30), 9.3)],
               'PREMIER LEAGUE', 'AFTER MW16', y=540)
    follow_cta(img, s, 17.8, 24)
    if s < 11.6:
        goal_tracker(img, 5, True, s)


# The 16:9 camera can't hold both the ball and the block in this one, so it pans.
GOAL1_CAM = [(-0.5, 56, 36, 62, 32, 42, -8), (3.7, 66, 36, 60, 32, 42, -4), (4.7, 80, 33, 56, 30, 40, 0), (7.3, 80, 33, 56, 30, 40, 0),
             (8.2, 50, 36, 56, 30, 40, -4), (9.6, 52, 36, 58, 32, 42, -2), (13.0, 84, 30, 52, 26, 38, 4), (15.3, 90, 24, 44, 22, 36, 6),
             (21.0, 92, 26, 42, 20, 36, 8), (24, 96, 30, 40, 18, 36, 8)]

SEGS = [
    dict(scene=S.s01, name='sh_h0', va=0.5, end=9.6, anchors=[(-0.5, -2.0), (9.6, 8.1)], kind='hook', draw=hook,
         headline=('ARSENAL 3-2 MAN UNITED', 'HOW ARSENAL WON IT', HOME_COL, 5.25)),
    full(S.s03, 0, ("GOAL 1  ·  7'", 'NOBODY PRESSES RICE', HOME_COL), GOAL1_CAM, [(4.7, 10.0, -5, 73, 108.5), (15.4, 21.1, -3, 47, 108)]),
    full(S.s04, 1, ('THE PATTERN', 'FULL-BACKS LEFT 1 v 2', HOME_COL), boards=[(3.3, 13.0, -4, 72, 109)]),
    full(S.s05, 1, ("GOAL 2  ·  32'", 'NO SHOULDER CHECK', HOME_COL), boards=[(8.3, 13.9, 8, 71, 108.5)]),
    full(S.s06, 2, ("GOAL 3  ·  45+4'", 'VAR GIVES UNITED HOPE', AWAY_COL)),
    full(S.s07, 3, ("GOAL 4  ·  49'", 'LONG BALL, SECOND BALL', HOME_COL), boards=[(14.9, 18.1, 14, 72, 108.5)]),
    full(S.s08, 4, ("GOAL 5  ·  52'", 'RASHFORD FINDS FERNANDES', AWAY_COL)),
    dict(scene=S.s11, name='sh_o1', va=0.5, end=21.0, anchors=[(-0.5, -0.5), (21.0, 21.0)], kind='outro', draw=outro,
         headline=lambda s: ('FULL TIME', 'ARSENAL SIX POINTS CLEAR' if s >= 13.2 else 'UNITED HAD THE CHANCES', HOME_COL)),
]
