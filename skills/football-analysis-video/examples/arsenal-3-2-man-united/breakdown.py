"""Goal breakdowns for Arsenal 3-2 Man United. All times are narration seconds (0 = voice starts)."""
from kit import *

ARS_KO = {'raya': (4, 34), 'white': (30, 58), 'konsa': (28, 42), 'gabriel': (28, 26), 'hincapie': (30, 10), 'rice': (40, 38),
          'guimaraes': (40, 29), 'madueke': (47, 58), 'odegaard': (46, 34), 'tzolis': (47, 10), 'havertz': (51, 36)}
MUN_KO = {'lammens': (101, 34), 'mazraoui': (84, 12), 'maguire': (86, 27), 'shaw': (86, 41), 'dalot': (84, 56), 'mainoo': (72, 29),
          'santos': (72, 39), 'mbeumo': (62, 12), 'fernandes': (63, 34), 'mount': (62, 56), 'rashford': (56, 33)}

# ------------------------------------------------------------------------------------------ S01 intro
def s01():
    sc = mk('s01', voice_at=2.5, tail=1.0)
    sc.labels = 'none'
    idle_team(sc, ARS_KO, -3, 25, 0.4)
    idle_team(sc, MUN_KO, -3, 25, 0.4, 1)
    sc.ball.append(dict(k='pass', t0=-3, t1=-2.9, a=(52.5, 34), b=(52.5, 34), peak=0, za=0, zb=0))
    sc.cam = [(-2.5, 52.5, 34, 120, 70, 40, -40), (3.0, 52.5, 34, 70, 32, 42, -8), (10.0, 50, 34, 62, 26, 40, 6), (18.5, 60, 30, 50, 20, 38, 14)]
    sc.sfx += [(-2.3, 'whistle', -4)]
    sc.addh(type='title', t0=-1.6, t1=7.6)
    sc.dim.append((-1.6, 7.8, 90))
    sc.addh(type='kinetic', t0=8.0, t1=16.3, y=360, size=92, lines=[(8.0, 'THE SCORELINE HIDES', (255, 255, 255)), (9.9, 'THE REAL STORY', (255, 214, 0)), (12.0, 'SAME WEAKNESS. AGAIN & AGAIN.', (255, 90, 90))])
    sc.dim.append((7.9, 16.4, 110))
    sc.addh(type='callout', t0=16.3, t1=18.4, text="LET'S BREAK IT DOWN", size=64, y=470, bg=(219, 0, 7), fg=(255, 255, 255))
    sc.score = (0, 0); sc.minute = "FT 3-2"
    sc.scorebug = False
    return sc

# ------------------------------------------------------------------------------------------ S02 lineups
def s02():
    sc = mk('s02', title='THE LINE-UPS', sub='ARTETA 4-2-3-1  vs  POCHETTINO 4-2-3-1')
    sc.diagram = True   # shapes sliding into place, not runs
    ars = {'raya': (5, 34), 'white': (24, 58), 'konsa': (20, 42), 'gabriel': (20, 26), 'hincapie': (24, 10), 'rice': (32, 39),
           'guimaraes': (32, 29), 'madueke': (42, 58), 'odegaard': (41, 34), 'tzolis': (42, 10), 'havertz': (48, 34)}
    mun = {'lammens': (100, 34), 'mazraoui': (82, 10), 'maguire': (85, 27), 'shaw': (85, 41), 'dalot': (82, 58), 'mainoo': (73, 29),
           'santos': (73, 39), 'mbeumo': (63, 10), 'fernandes': (63, 34), 'mount': (63, 58), 'rashford': (57, 34)}
    idle_team(sc, ars, -1, 40, 0.3)
    for pid, (x, y) in mun.items():
        jitter(sc, pid, x, y, -1, 20.3, 0.3, 2)
    # United drop into 4-4-2 out of possession
    m442 = {'lammens': (101, 34), 'mazraoui': (86, 17), 'maguire': (87, 28), 'shaw': (87, 40), 'dalot': (86, 51),
            'mbeumo': (75, 20), 'mainoo': (75, 30), 'santos': (75, 38), 'mount': (75, 48), 'fernandes': (63, 30), 'rashford': (63, 39)}
    tmove = {'fernandes': 25.2, 'mbeumo': 27.9, 'mount': 27.9}
    for pid, (x, y) in m442.items():
        t0 = tmove.get(pid, 22.6)
        sc.move(pid, (t0, *sc.ppos(pid, 20.3)), (t0 + 1.6, x, y), (40, x, y))
    sc.ball.append(dict(k='pass', t0=-2, t1=-1.9, a=(52.5, 34), b=(52.5, 34), peak=0))
    sc.cam = [(-0.5, 28, 36, 66, 46, 46, -6), (16.5, 28, 36, 66, 46, 46, -6), (19.0, 76, 36, 66, 46, 46, 6), (31, 76, 36, 64, 44, 46, 6)]
    hl = [(4.5, ['raya']), (5.8, ['konsa', 'gabriel']), (8.0, ['white', 'hincapie']), (11.0, ['rice', 'guimaraes']),
          (13.4, ['madueke', 'odegaard', 'tzolis']), (16.0, ['havertz']), (18.4, ['rashford'])]
    for t0, ps in hl:
        for p in ps:
            sc.highlights.append((t0, t0 + 2.6, p))
            sc.add(type='ring', t0=t0, t1=t0 + 2.6, p=p, col=YEL)
    sc.add(type='band', t0=11.0, t1=13.4, a=['guimaraes', 'rice'], b=[(36, 39), (36, 29)], col=CYAN, fill=0)
    sc.add(type='line', t0=11.0, t1=13.4, pts=['guimaraes', 'rice'], col=CYAN)
    sc.add(type='tag', t0=11.6, t1=13.4, p=(32, 34), text='DOUBLE PIVOT', bg=(0, 200, 255))
    sc.addh(type='formation', t0=1.9, t1=16.8, team='home', name='ARSENAL', text='4-2-3-1  ·  MIKEL ARTETA', side='L')
    sc.addh(type='formation', t0=17.1, t1=30.0, team='away', name='MAN UNITED', text='4-2-3-1  ·  MAURICIO POCHETTINO', side='R')
    sc.add(type='pulse_tag', t0=18.6, t1=21.0, p='rashford', text='SURPRISE START', bg=(219, 0, 7), fg=(255, 255, 255), z=3.6)
    # 4-4-2 lines
    sc.add(type='line', t0=24.0, t1=31, pts=['mazraoui', 'maguire', 'shaw', 'dalot'], col=RED, grow=0.8)
    sc.add(type='line', t0=28.6, t1=31, pts=['mbeumo', 'mainoo', 'santos', 'mount'], col=RED, grow=0.8)
    sc.add(type='line', t0=26.2, t1=31, pts=['fernandes', 'rashford'], col=RED, grow=0.5)
    sc.add(type='arrow', t0=25.1, t1=29, a=(63, 34), b=(63.5, 31), col=YEL, w=0.5)
    sc.add(type='arrow', t0=27.8, t1=31, a=(63, 13), b=(74, 19), bend=-2, col=YEL, dashed=True)
    sc.add(type='arrow', t0=27.8, t1=31, a=(63, 56), b=(74, 49), bend=2, col=YEL, dashed=True)
    sc.add(type='tag', t0=23.4, t1=31, p=(75, 4), z=0.5, text='OUT OF POSSESSION: 4-4-2', bg=(219, 0, 7), fg=(255, 255, 255), size=34)
    sc.add(type='tag', t0=29.0, t1=31, p=(75, 64), z=0.5, text='WINGERS TUCK IN NARROW', size=30)
    for p in ('fernandes',):
        sc.highlights.append((25.1, 28.0, p))
    for p in ('mount', 'mbeumo'):
        sc.highlights.append((27.8, 31, p))
    sc.score = (0, 0); sc.minute = "KO"
    return sc

# ------------------------------------------------------------------------------------------ S03 goal 1
def s03():
    sc = mk('s03', tail=2.2, title="GOAL 1  ·  7'", sub='TZOLIS  ·  ONE LONG BALL')
    sc.warp = [(-10, -10), (3.7, 3.7), (9.6, 3.7), (15.3, 9.4), (21.0, 9.4), (1000, 1000 - 11.6)]
    W_ = sc
    # Arsenal
    sc.P('raya', (-1, 9, 34), (20, 12, 34))
    sc.P('gabriel', (-1, 82, 28), (6.0, 85, 27), (7.9, 88, 24.5), (9.4, 88.5, 24.5), (12, 91, 26))
    sc.P('konsa', (-1, 34, 36), (14, 40, 40))
    sc.P('rice', (-1, 41, 36), (1.6, 44, 37), (5, 45, 37), (14, 52, 36))
    sc.P('guimaraes', (-1, 44, 27), (14, 52, 27))
    sc.P('white', (-1, 48, 62), (12, 62, 60))
    sc.P('hincapie', (-1, 50, 7), (12, 64, 6))
    sc.P('odegaard', (-1, 64, 36), (6, 72, 35), (12, 82, 34))
    sc.P('madueke', (-1, 70, 60), (12, 86, 56))
    sc.P('havertz', (-1, 74, 36), (6, 84, 36), (9, 90, 37), (14, 93, 37))
    sc.P('tzolis', (-1, 74, 9), (4.9, 77, 8), (7.3, 82, 9.5), (7.9, 83.5, 10.5), (8.6, 87, 13.5), (9.6, 92.6, 19.4), (10.6, 95.5, 22.2), (11.4, 98, 22), (14, 100, 18))
    # United (mid-block 4-4-2)
    sc.P('lammens', (-1, 102, 34), (9, 102, 33), (10.6, 102.5, 31), (11.1, 104, 36))
    sc.P('mazraoui', (-1, 84, 15), (5.5, 84.5, 14), (7.3, 84.5, 13), (8.6, 87, 20), (9.4, 87.8, 20.5), (11, 93, 23))
    sc.P('maguire', (-1, 86, 28), (7.0, 87, 29.5), (11, 92, 30))
    sc.P('shaw', (-1, 86, 40), (8, 90, 38), (11, 95, 34))
    sc.P('dalot', (-1, 84, 53), (8, 89, 50), (11, 94, 46))
    sc.P('mbeumo', (-1, 70, 15), (6, 72, 15), (10, 76, 16))
    sc.P('mainoo', (-1, 70, 28), (8, 75, 30), (11, 80, 30))
    sc.P('santos', (-1, 70, 39), (8, 75, 38))
    sc.P('mount', (-1, 70, 53), (8, 75, 52))
    sc.P('fernandes', (-1, 58, 32), (6, 60, 33))
    sc.P('rashford', (-1, 58, 42), (6, 60, 41))
    # ball
    sc.kick(-1, 1.5, 'konsa', 'rice', 0)
    sc.hold(1.5, 4.9, 'rice')
    sc.kick(4.9, 7.3, 'rice', 'tzolis', 11)           # Rice's diagonal to Tzolis
    sc.hold(7.3, 7.8, 'tzolis')
    sc.kick(7.8, 8.6, 'tzolis', (87.8, 24.3), 2.5, 0, 2.2)   # into Gabriel
    sc.kick(8.6, 9.7, (87.8, 24.3), (93.4, 20.2), 1.8, 2.2, 0)   # headed back into the run
    sc.hold(9.7, 10.7, 'tzolis')
    sc.kick(10.7, 11.15, 'tzolis', (105.5, 36.8), 0.6, 0, 0.5)
    sc.ball.append(dict(k='pass', t0=11.15, t1=13, a=(105.5, 36.8), b=(106.5, 36.0), peak=0, za=0.5, zb=0))
    sc.pose(8.35, 8.85, 'gabriel', 'jump', 0, 0.4)
    sc.pose(8.35, 8.85, 'maguire', 'jump', 0, 0.25)
    sc.pose(10.65, 10.85, 'tzolis', 'kick')
    sc.pose(11.0, 12.5, 'lammens', 'idle', -75, 0.2)
    sc.pose(11.4, 20, 'tzolis', 'celebrate')
    sc.ripple[105] = 11.15
    goal_st = 22.85
    sc.flashes.append(goal_st)
    sc.crowd_excite.append((goal_st, goal_st + 4))
    sc.sfx += [(goal_st, 'roar', -3), (10.8, 'kick', -6), (22.35, 'kick', -2)]
    sc.sfx += [(13.7, 'kick', -8), (14.5, 'kick', -10)]   # one-two with Gabriel
    sc.score_changes.append((goal_st, (1, 0)))
    sc.addh(type='goal', t0=goal_st + 0.1, t1=goal_st + 3.4, team='home', text="17  TZOLIS  7'   ·   1-0")
    # camera
    sc.cam = [(-0.5, 56, 36, 62, 32, 42, -8), (3.7, 62, 36, 60, 32, 42, -4), (9.6, 62, 36, 60, 32, 42, -2), (13.0, 84, 30, 52, 26, 38, 4),
              (15.3, 90, 24, 44, 22, 36, 6), (21.0, 92, 26, 42, 20, 36, 8), (24, 96, 30, 40, 18, 36, 8)]
    # freeze 1: compact block, nobody pressing Rice
    sc.addh(type='freeze', t0=3.7, t1=9.6)
    sc.add(type='line', t0=4.9, t1=9.8, pts=['mazraoui', 'maguire', 'shaw', 'dalot'], col=RED)
    sc.add(type='line', t0=5.6, t1=9.8, pts=['mbeumo', 'mainoo', 'santos', 'mount'], col=RED)
    sc.add(type='band', t0=5.6, t1=9.8, a=['mbeumo', 'mainoo', 'santos', 'mount'], b=['dalot', 'shaw', 'maguire', 'mazraoui'], col=RED, fill=45)
    sc.add(type='tag', t0=6.4, t1=9.8, p=(80, 34), text='COMPACT BANKS OF FOUR', board_at=(92, 34), bg=(219, 0, 7), fg=(255, 255, 255))
    sc.add(type='circle', t0=7.6, t1=11.0, p='rice', r=9, col=GREEN, fill=40)
    sc.add(type='pulse_tag', t0=7.8, t1=11.0, p='rice', text='NO PRESSURE ON RICE', bg=(60, 240, 120), z=3.8)
    sc.add(type='arrow', t0=8.4, t1=9.8, a=(60, 33), b=(52, 35), col=RED, dashed=True)
    sc.add(type='xmark', t0=8.6, t1=9.8, p=(56, 34), z=0.5)
    sc.highlights.append((2.2, 11, 'rice'))
    sc.add(type='arrow', t0=10.2, t1=13.6, a=(45.5, 37), b=(82, 9.8), bend=4, col=YEL, grow=1.2)
    sc.add(type='tag', t0=11.0, t1=13.4, p=(76, 22), z=6, text='LONG DIAGONAL TO TZOLIS')
    # freeze 2: Tzolis free, Mazraoui dragged inside
    sc.addh(type='freeze', t0=15.3, t1=21.0)
    sc.add(type='arrow', t0=15.5, t1=21.2, pts=curve((83.5, 10.5), (93.4, 20.4), -1.5), col=CYAN, dashed=True, grow=0.8)
    sc.add(type='ring', t0=15.6, t1=21.6, p='tzolis', col=YEL)
    sc.highlights.append((15.6, 24, 'tzolis'))
    sc.add(type='arrow', t0=17.4, t1=21.2, a=(84.5, 13.5), b=(87.4, 19.6), col=RED, dashed=True)
    sc.add(type='ring', t0=17.4, t1=21.2, p='mazraoui', col=RED)
    sc.highlights.append((17.4, 21.2, 'mazraoui'))
    sc.add(type='tag', t0=17.8, t1=21.2, p='mazraoui', text='DRAWN TO THE BALL', board_off=(-5.5, 1), bg=(219, 0, 7), fg=(255, 255, 255), z=3.8)
    sc.add(type='zone', t0=19.5, t1=21.2, poly=[(86, 10), (98, 12), (98, 22), (88, 22)], col=CYAN, fill=60, pulse=True)
    sc.add(type='tag', t0=19.7, t1=21.2, p=(80, 12), text='RUN NOT TRACKED', board_at=(76, 9), bg=(0, 200, 255), z=1)
    sc.add(type='xmark', t0=19.9, t1=21.2, p='mbeumo', z=2.4)
    sc.add(type='arrow', t0=22.3, t1=24.2, a=(96, 22.3), b=(105, 36.6), bend=-1, col=YEL, grow=0.35)
    sc.add(type='tag', t0=22.5, t1=24.6, p=(103, 38), z=3.2, text='FAR CORNER')
    sc.add(type='arrow', t0=13.6, t1=16.6, a=(83.5, 10.8), b=(87.6, 23.6), col=CYAN, dashed=True, grow=0.5)
    sc.add(type='tag', t0=13.8, t1=16.8, p=(93.5, 28), z=4, text='ONE-TWO WITH GABRIEL', bg=(60, 240, 120))
    sc.add(type='ring', t0=14.0, t1=16.8, p='gabriel', col=GREEN)
    sc.highlights.append((13.8, 16.8, 'gabriel'))
    sc.score = (0, 0); sc.minute = "7'"
    add_strip(sc)
    return sc

# ------------------------------------------------------------------------------------------ S04 the pattern
def s04():
    sc = mk('s04', title='THE PATTERN', sub="UNITED'S FULL-BACKS LEFT 1 v 2")
    sc.P('raya', (-1, 30, 34))
    sc.P('gabriel', (-1, 52, 26)); sc.P('konsa', (-1, 52, 42))
    sc.P('rice', (-1, 66, 40)); sc.P('guimaraes', (-1, 66, 29), (1.5, 67, 30))
    sc.P('odegaard', (-1, 79, 32), (2.0, 80, 26), (12, 82, 22))
    sc.P('havertz', (-1, 92, 34), (14, 94, 32))
    sc.P('tzolis', (-1, 88, 6), (13.4, 88.6, 9), (16, 90.5, 10))
    sc.P('hincapie', (-1, 80, 5), (9.3, 84, 5), (16.2, 88, 5), (18.0, 99, 15), (20, 101, 18))
    sc.P('madueke', (-1, 92, 62)); sc.P('white', (-1, 82, 63))
    sc.P('lammens', (-1, 102, 34))
    sc.P('mazraoui', (-1, 87, 14), (3.1, 87, 14), (5.0, 88, 21), (14.6, 88, 21), (15.8, 89.5, 11.5), (19, 92, 13))
    sc.P('maguire', (-1, 88, 27), (3.1, 88, 27), (5.0, 89, 29), (18.8, 89, 29), (21, 93, 24))
    sc.P('shaw', (-1, 88, 41), (3.1, 88, 41), (5.0, 89, 37), (18.8, 89, 37), (21, 92, 32))
    sc.P('dalot', (-1, 87, 54), (3.1, 87, 54), (5.0, 88, 45))
    sc.P('mbeumo', (-1, 74, 10), (20, 75, 11)); sc.P('mount', (-1, 74, 58))
    sc.P('mainoo', (-1, 76, 30)); sc.P('santos', (-1, 76, 39))
    sc.P('fernandes', (-1, 66, 33)); sc.P('rashford', (-1, 63, 44))
    sc.kick(-1, 1.5, 'guimaraes', 'odegaard', 0)
    sc.hold(1.5, 13.4, 'odegaard')
    sc.kick(13.4, 14.3, 'odegaard', 'tzolis', 0)
    sc.hold(14.3, 16.3, 'tzolis')
    sc.kick(16.3, 18.0, 'tzolis', (99.5, 15.5), 0)
    sc.hold(18.0, 21, 'hincapie')
    sc.cam = [(-0.5, 84, 32, 46, 38, 40, -2), (8, 86, 34, 54, 44, 44, 2), (12.6, 86, 34, 54, 44, 44, 2), (14.0, 88, 18, 40, 30, 38, 4), (21, 90, 20, 40, 30, 38, 6)]
    sc.add(type='line', t0=3.1, t1=9.0, pts=['mazraoui', 'maguire', 'shaw', 'dalot'], col=RED)
    sc.add(type='zone', t0=4.2, t1=9.0, poly=[(84, 22), (96, 22), (96, 44), (84, 44)], col=RED, fill=55)
    sc.add(type='tag', t0=4.6, t1=8.9, p=(92, 33), z=1, text='SQUEEZE: PROTECT THE MIDDLE', board_at=(98, 34), bg=(219, 0, 7), fg=(255, 255, 255))
    sc.add(type='arrow', t0=6.8, t1=12.5, a=(75, 10), b=(85, 12), col=RED, dashed=True)
    sc.add(type='arrow', t0=6.8, t1=12.5, a=(75, 58), b=(85, 55), col=RED, dashed=True)
    sc.add(type='xmark', t0=7.9, t1=12.5, p=(80, 11), z=0.3)
    sc.add(type='xmark', t0=7.9, t1=12.5, p=(80, 57), z=0.3)
    sc.add(type='tag', t0=8.0, t1=12.5, p='mbeumo', text="DOESN'T TRACK BACK", board_off=(-7, 0), z=3.6, size=26)
    sc.add(type='tag', t0=8.0, t1=12.5, p='mount', text="DOESN'T TRACK BACK", board_off=(-7, 0), z=3.6, size=26)
    for side, ps in (('far', ['tzolis', 'hincapie', 'mazraoui']), ('near', ['madueke', 'white', 'dalot'])):
        pass
    sc.add(type='zone', t0=9.3, t1=13.0, poly=[(78, 1), (96, 1), (96, 18), (78, 18)], col=YEL, fill=40, pulse=True)
    sc.add(type='zone', t0=9.3, t1=13.0, poly=[(78, 50), (96, 50), (96, 67), (78, 67)], col=YEL, fill=40, pulse=True)
    sc.add(type='pulse_tag', t0=9.8, t1=13.0, p=(87, 9), z=1, text='1 v 2', board_at=(96, 9), size=44)
    sc.add(type='pulse_tag', t0=9.8, t1=13.0, p=(87, 58), z=1, text='1 v 2', board_at=(96, 58), size=44)
    for p in ('tzolis', 'hincapie', 'mazraoui'):
        sc.highlights.append((9.6, 21, p))
    sc.add(type='arrow', t0=13.2, t1=15.0, a=(80.5, 22.5), b=(90, 9.5), col=YEL, bend=1)
    sc.add(type='arrow', t0=14.6, t1=18.5, a=(88, 20), b=(89.5, 12.5), col=RED, w=0.5)
    sc.add(type='tag', t0=15.0, t1=18.4, p='mazraoui', text='FULL-BACK DRAWN OUT', bg=(219, 0, 7), fg=(255, 255, 255), z=3.8)
    sc.add(type='zone', t0=15.8, t1=21.5, poly=[(92, 9), (103, 11), (103, 22), (93, 21)], col=CYAN, fill=70, pulse=True)
    sc.add(type='tag', t0=16.0, t1=21.5, p=(99, 17), z=0.5, text='SPACE BEHIND', bg=(0, 200, 255))
    sc.add(type='arrow', t0=16.1, t1=21, pts=curve((88, 5), (99, 15), -2), col=CYAN, dashed=True, grow=1.4)
    sc.add(type='arrow', t0=16.3, t1=21, a=(91, 10.5), b=(99.5, 15.5), col=YEL, grow=1.4)
    sc.add(type='arrow', t0=18.9, t1=21.5, a=(89, 29), b=(93, 24), col=RED, dashed=True)
    sc.add(type='tag', t0=19.0, t1=21.5, p='maguire', text='TOO LATE', bg=(219, 0, 7), fg=(255, 255, 255), z=3.8)
    sc.score = (1, 0); sc.minute = "1ST HALF"
    add_strip(sc)
    return sc

# ------------------------------------------------------------------------------------------ S05 goal 2
def s05():
    sc = mk('s05', tail=2.2, title="GOAL 2  ·  32'", sub='HINCAPIÉ  ·  THE BACK-POST RUN')
    sc.warp = [(-10, -10), (6.4, 6.4), (8.0, 7.2), (14.0, 7.2), (19.4, 8.82), (1000, 1000 - 19.4 + 8.82)]
    sc.P('raya', (-1, 22, 34)); sc.P('gabriel', (-1, 56, 28)); sc.P('konsa', (-1, 58, 42))
    sc.P('rice', (-1, 70, 40)); sc.P('guimaraes', (-1, 68, 28))
    sc.P('white', (-1, 78, 61), (3.0, 82, 60.5), (5.9, 84, 60.5), (9, 85, 60))
    sc.P('madueke', (-1, 90, 55), (8, 92, 50))
    sc.P('odegaard', (-1, 84, 42), (9, 89, 40))
    sc.P('havertz', (-1, 94, 38), (8.4, 99, 36), (9.5, 100, 35))
    sc.P('tzolis', (-1, 92, 18), (8.5, 96, 24))
    sc.P('hincapie', (-1, 76, 8), (3.0, 82, 9), (7.2, 95.5, 24.5), (8.6, 99.3, 30.4), (9.4, 100.5, 31.5))
    sc.P('lammens', (-1, 103, 36), (8.6, 103.4, 35), (9.0, 104, 33))
    sc.P('mazraoui', (-1, 90, 22), (8.6, 95, 27), (9.4, 96, 28))
    sc.P('maguire', (-1, 92, 30), (8.6, 97, 33.5))
    sc.P('shaw', (-1, 92, 38), (8.6, 97, 39))
    sc.P('dalot', (-1, 89, 47), (8.6, 92, 51))
    sc.P('mainoo', (-1, 82, 34), (8.6, 88, 36)); sc.P('santos', (-1, 82, 44), (8.6, 87, 45))
    sc.P('mbeumo', (-1, 80, 18), (8.6, 84, 22)); sc.P('mount', (-1, 80, 56), (8.6, 84, 56))
    sc.P('fernandes', (-1, 70, 38)); sc.P('rashford', (-1, 66, 30))
    sc.kick(-1, 1.6, 'odegaard', 'white', 0)
    sc.hold(1.6, 6.2, 'white')
    sc.kick(6.2, 8.6, 'white', (99.6, 30.5), 3.8, 0, 0.6)
    sc.kick(8.6, 8.92, (99.6, 30.5), (105.4, 34.8), 0.15, 0.6, 1.0)
    sc.ball.append(dict(k='pass', t0=8.92, t1=10.5, a=(105.4, 34.8), b=(106.2, 35.0), peak=0, za=1.0, zb=0))
    sc.pose(6.1, 6.35, 'white', 'kick')
    sc.pose(8.35, 9.4, 'hincapie', 'idle', -72, 0.5)
    sc.pose(9.4, 30, 'hincapie', 'celebrate')
    sc.pose(8.8, 10, 'lammens', 'idle', 70, 0.3)
    sc.ripple[105] = 8.92
    goal_st = 19.4 + (8.92 - 8.82)
    sc.flashes.append(goal_st)
    sc.crowd_excite.append((goal_st, goal_st + 4))
    sc.sfx += [(goal_st, 'roar', -3), (6.3, 'kick', -6), (18.9, 'kick', -6)]
    sc.score_changes.append((goal_st, (2, 0)))
    sc.addh(type='goal', t0=goal_st + 0.1, t1=goal_st + 3.3, team='home', text="5  HINCAPIÉ  32'   ·   2-0")
    sc.cam = [(-0.5, 84, 44, 50, 28, 40, -4), (6.0, 88, 40, 48, 26, 40, -2), (8.0, 92, 36, 44, 24, 38, 2), (14.0, 94, 32, 40, 21, 36, 6), (19.5, 97, 32, 38, 19, 36, 8), (22, 98, 32, 38, 19, 36, 8)]
    sc.add(type='circle', t0=3.2, t1=6.6, p='white', r=7, col=GREEN, fill=40)
    sc.add(type='pulse_tag', t0=3.4, t1=6.6, p='white', text='ALL THE TIME HE WANTS', bg=(60, 240, 120), z=3.8)
    sc.highlights.append((2.9, 7, 'white'))
    sc.add(type='arrow', t0=5.9, t1=8.0, pts=curve((84.5, 60.7), (99.6, 30.5), 3), col=YEL, grow=0.8)
    sc.addh(type='slowmo', t0=6.4, t1=8.0)
    sc.addh(type='freeze', t0=8.0, t1=14.0)
    for p in ('mazraoui', 'maguire', 'shaw', 'dalot'):
        sc.add(type='eye', t0=9.1, t1=14.0, p=p)
    sc.addh(type='callout', t0=9.4, t1=14.0, text='EVERY DEFENDER IS BALL-WATCHING', x=W / 2, y=820, bg=(219, 0, 7), fg=(255, 255, 255), size=44)
    sc.add(type='xmark', t0=12.2, t1=14.0, p='mazraoui', z=2.9, r=14)
    sc.add(type='xmark', t0=12.4, t1=14.0, p='maguire', z=2.9, r=14)
    sc.add(type='tag', t0=12.6, t1=14.0, p=(95, 20), z=0.5, text='NO SHOULDER CHECK', board_at=(80, 34), bg=(219, 0, 7), fg=(255, 255, 255))
    sc.add(type='arrow', t0=14.0, t1=19.4, pts=curve((82, 9), (99.3, 30.4), -3), col=CYAN, dashed=True, grow=1.0)
    sc.add(type='ring', t0=14.0, t1=19.6, p='hincapie', col=CYAN)
    sc.highlights.append((14.0, 24, 'hincapie'))
    sc.add(type='pulse_tag', t0=14.6, t1=18.6, p='hincapie', text='LEFT-BACK ARRIVES UNMARKED', bg=(0, 200, 255), z=3.8)
    sc.addh(type='slowmo', t0=14.0, t1=19.4)
    sc.score = (1, 0); sc.minute = "32'"
    add_strip(sc)
    return sc

# ------------------------------------------------------------------------------------------ S06 penalty
def s06():
    sc = mk('s06', tail=1.6, title="UNITED HIT BACK  ·  45+4'", sub='VAR PENALTY  ·  FERNANDES', col=AWAY_COL)
    cut = 15.3
    # free kick phase (United attack left goal at x=0)
    def P2(pid, a_keys, b_keys):
        sc.P(pid, *(a_keys + b_keys))
    sc.P('fernandes', (-1, 31, 58), (6.0, 31, 58), (6.3, 30.5, 57.6), (cut - 0.01, 30, 56), (cut, 13.5, 35.5), (16.0, 13.5, 35.5), (16.6, 11.6, 34.3), (17.4, 10.5, 33.8), (18, 10, 33))
    sc.P('maguire', (-1, 22, 42), (6.5, 21, 41), (8.4, 12, 37), (cut - 0.01, 11.6, 36.8), (cut, 20, 40))
    sc.P('gabriel', (-1, 16, 36), (8.4, 12.5, 36.2), (cut - 0.01, 12.5, 36.2), (cut, 19, 30))
    sc.P('konsa', (-1, 15, 30), (8.4, 12, 31), (cut - 0.01, 12, 31), (cut, 19, 36))
    sc.P('raya', (-1, 2.5, 34), (8.5, 3, 35), (cut - 0.01, 3, 35), (cut, 0.6, 34), (16.6, 0.6, 34), (17.0, 0.8, 37.5))
    sc.P('white', (-1, 16, 22), (cut - 0.01, 14, 24), (cut, 20, 22))
    sc.P('hincapie', (-1, 16, 46), (cut - 0.01, 14, 44), (cut, 20, 46))
    sc.P('rice', (-1, 17, 40), (cut - 0.01, 13, 40), (cut, 19, 42))
    sc.P('guimaraes', (-1, 18, 33), (cut - 0.01, 14, 33), (cut, 21, 28))
    sc.P('havertz', (-1, 14, 27), (cut - 0.01, 12, 27), (cut, 21, 26))
    sc.P('odegaard', (-1, 24, 56), (cut - 0.01, 24, 54), (cut, 22, 50))
    sc.P('madueke', (-1, 30, 40), (cut - 0.01, 28, 40), (cut, 24, 44))
    sc.P('tzolis', (-1, 40, 30), (cut, 40, 30))
    sc.P('shaw', (-1, 19, 34), (8.4, 11, 32), (cut - 0.01, 11, 32), (cut, 22, 32))
    sc.P('mbeumo', (-1, 20, 28), (8.4, 12, 27), (cut - 0.01, 12, 27), (cut, 22, 38))
    sc.P('rashford', (-1, 18, 46), (8.4, 10, 41), (cut - 0.01, 10, 41), (cut, 21, 44))
    sc.P('mount', (-1, 26, 50), (cut, 24, 30))
    sc.P('mainoo', (-1, 34, 34), (cut, 30, 36))
    sc.P('santos', (-1, 40, 40), (cut, 34, 40))
    sc.P('mazraoui', (-1, 50, 20), (cut, 48, 24)); sc.P('dalot', (-1, 50, 50), (cut, 48, 48))
    sc.P('lammens', (-1, 90, 34))
    sc.ball.append(dict(k='pass', t0=-1, t1=7.2, a=(30.3, 57.8), b=(30.3, 57.8), peak=0))
    sc.kick(7.2, 8.9, (30.3, 57.8), (11.0, 35.5), 4.0, 0, 1.8)
    sc.kick(8.9, 10.3, (11.0, 35.5), (4, 26), 1.2, 1.8, 0)
    sc.ball.append(dict(k='pass', t0=cut, t1=cut + 0.1, a=(11, 34), b=(11, 34), peak=0))
    sc.kick(17.35, 17.75, (11, 34), (-0.3, 31.4), 0.3, 0, 0.4)
    sc.ball.append(dict(k='pass', t0=17.75, t1=19, a=(-0.3, 31.4), b=(-1.2, 31.6), peak=0, za=0.4, zb=0))
    sc.pose(7.1, 7.4, 'fernandes', 'kick')
    sc.pose(8.6, 9.3, 'maguire', 'jump', 0, 0.3)
    sc.pose(9.6, cut - 0.02, 'maguire', 'idle', 88, 0.1)
    sc.pose(17.25, 17.45, 'fernandes', 'kick')
    sc.pose(17.0, 18.5, 'raya', 'idle', 70, 0.3)
    sc.pose(17.9, 30, 'fernandes', 'celebrate')
    sc.ripple[0] = 17.75
    goal_st = 17.75
    sc.flashes += [goal_st, cut]
    sc.crowd_excite.append((goal_st, goal_st + 2.5))
    sc.sfx += [(goal_st, 'roar', -9), (7.2, 'kick', -6), (10.0, 'whistle', -6), (17.35, 'kick', -2), (cut - 0.1, 'whoosh', -4)]
    sc.score_changes.append((goal_st, (2, 1)))
    sc.minute_changes = [(19.4, 'HT')]
    sc.addh(type='goal', t0=goal_st + 0.1, t1=goal_st + 3.0, team='away', text="8  FERNANDES  (PEN) 45+4'  ·  2-1")
    sc.cam = [(-0.5, 22, 42, 48, 26, 40, 4), (7.0, 20, 40, 44, 24, 38, 2), (9.0, 16, 36, 40, 20, 36, 0), (11.0, 16, 36, 40, 20, 36, 0),
              (cut - 0.02, 14, 36, 38, 18, 36, 0), (cut, 10, 34, 30, 12, 40, 8), (18, 8, 34, 28, 11, 40, 10), (22, 10, 34, 30, 12, 40, 8)]
    sc.add(type='arrow', t0=7.0, t1=9.4, pts=curve((30, 57.5), (11, 35.5), 4), col=YEL, grow=0.9)
    sc.add(type='ring', t0=8.4, t1=11.2, p='gabriel', col=RED)
    sc.add(type='ring', t0=8.4, t1=11.2, p='maguire', col=YEL)
    sc.highlights += [(8.4, 11.2, 'gabriel'), (8.4, 11.2, 'maguire')]
    sc.add(type='pulse_tag', t0=9.2, t1=11.2, p=(12, 36.5), z=3.2, text='FOUL: GABRIEL ON MAGUIRE', bg=(219, 0, 7), fg=(255, 255, 255))
    sc.dim.append((11.2, 15.4, 120))
    sc.addh(type='var', text='POSSIBLE PENALTY  ·  FOUL ON MAGUIRE', t0=11.3, t1=15.3, decide=14.6)
    sc.addh(type='callout', t0=15.4, t1=17.2, text='PENALTY', size=70, x=W / 2, y=150, bg=(219, 0, 7), fg=(255, 255, 255))
    sc.add(type='arrow', t0=17.3, t1=19, a=(11, 34), b=(0.2, 31.4), col=YEL, grow=0.3)
    sc.addh(type='callout', t0=19.6, t1=22.9, text='HALF-TIME:  ARSENAL 2-1 MAN UNITED', size=50, x=W / 2, y=780)
    sc.score = (2, 0); sc.minute = "45+4'"
    add_strip(sc)
    return sc

# ------------------------------------------------------------------------------------------ S07 goal 3
def s07():
    sc = mk('s07', tail=2.2, title="GOAL 4  ·  49'", sub='HAVERTZ  ·  LONG BALL, SECOND BALL')
    sc.warp = [(-10, -10), (16.2, 16.2), (17.8, 16.2), (1000, 1000 - 1.6)]
    sc.P('raya', (-1, 10, 34))
    sc.P('gabriel', (-1, 38, 30), (8, 41, 30), (16, 50, 30))
    sc.P('konsa', (-1, 38, 46), (16, 48, 44))
    sc.P('rice', (-1, 52, 38), (16, 62, 38)); sc.P('guimaraes', (-1, 50, 26), (16, 60, 28))
    sc.P('white', (-1, 70, 61), (9.5, 74, 61), (12.8, 87.5, 57.8), (13.8, 88, 57.6), (16, 90, 55))
    sc.P('madueke', (-1, 76, 56), (14, 84, 52))
    sc.P('odegaard', (-1, 68, 40), (14, 82, 42))
    sc.P('havertz', (-1, 80, 38), (12, 85, 41), (14.9, 92.7, 40.3), (16.25, 93.3, 40.0), (16.6, 94.5, 39.6), (18, 98, 38))
    sc.P('tzolis', (-1, 78, 12), (14, 90, 18))
    sc.P('hincapie', (-1, 60, 8), (14, 70, 8))
    sc.P('lammens', (-1, 102, 36), (16.7, 102, 35), (17.1, 103.6, 37.2))
    sc.P('dorgu', (-1, 84, 54), (11, 85.6, 55), (12.9, 89.7, 56.9))
    sc.P('maguire', (-1, 86, 30), (14.9, 89, 34), (16.4, 89.5, 35))
    sc.P('shaw', (-1, 86, 40), (14.9, 88.5, 44), (16.4, 90, 43))
    sc.P('mazraoui', (-1, 84, 18), (16, 88, 24))
    sc.P('mainoo', (-1, 74, 32), (16, 80, 34)); sc.P('santos', (-1, 74, 42), (16, 80, 44))
    sc.P('mbeumo', (-1, 72, 16), (16, 76, 20)); sc.P('fernandes', (-1, 62, 34)); sc.P('rashford', (-1, 62, 44))
    sc.P('dalot', (-1, 74, 56), (16, 80, 52))
    sc.kick(-1, 1.6, 'konsa', 'gabriel', 0)
    sc.hold(1.6, 9.6, 'gabriel')
    sc.kick(9.6, 12.9, 'gabriel', (88.0, 57.5), 15, 0, 2.4)
    sc.kick(13.05, 14.9, (88.0, 57.5), 'havertz', 2.4, 2.4, 0)
    sc.hold(14.9, 16.75, 'havertz')
    sc.kick(16.75, 17.1, 'havertz', (105.4, 36.9), 0.5, 0, 0.9)
    sc.ball.append(dict(k='pass', t0=17.1, t1=19, a=(105.4, 36.9), b=(106.3, 36.5), peak=0, za=0.9, zb=0))
    sc.pose(9.5, 9.8, 'gabriel', 'kick')
    sc.pose(12.6, 13.4, 'white', 'jump', 0, 0.6)
    sc.pose(12.6, 13.4, 'dorgu', 'jump', 0, 0.35)
    sc.pose(16.65, 16.85, 'havertz', 'kick')
    sc.pose(17.0, 18.5, 'lammens', 'idle', -70, 0.3)
    sc.pose(17.4, 30, 'havertz', 'celebrate')
    sc.ripple[105] = 17.1
    goal_st = 17.1 + 1.6
    sc.flashes.append(goal_st)
    sc.crowd_excite.append((goal_st, goal_st + 4))
    sc.sfx += [(goal_st, 'roar', -3), (9.6, 'kick', -6), (18.35, 'kick', -2)]
    sc.score_changes.append((goal_st, (3, 1)))
    sc.minute = "46'"; sc.minute_changes = [(6.0, "49'")]
    sc.score = (2, 1)
    sc.addh(type='goal', t0=goal_st + 0.1, t1=goal_st + 3.3, team='home', text="29  HAVERTZ  49'   ·   3-1")
    sc.addh(type='sub', t0=0.6, t1=5.8, team='away', on=['dorgu'], off=['mount'])
    sc.cam = [(-0.5, 70, 40, 56, 30, 42, -4), (9.0, 66, 40, 54, 30, 42, -2), (12.0, 86, 52, 40, 22, 38, 2), (14.5, 90, 46, 38, 20, 36, 4), (18.5, 96, 40, 38, 18, 36, 8), (22, 97, 40, 38, 18, 36, 8)]
    sc.add(type='ring', t0=1.8, t1=6.0, p='dorgu', col=YEL)
    sc.highlights.append((1.8, 15, 'dorgu'))
    sc.add(type='tag', t0=2.6, t1=6.0, p='dorgu', text='PROTECT THE LEFT SIDE', z=3.8)
    sc.add(type='arrow', t0=9.5, t1=13.4, pts=curve((41.5, 30.3), (88, 57.5), -5), col=YEL, grow=1.6)
    sc.add(type='tag', t0=10.2, t1=13.0, p=(64, 46), z=8, text='CLIPPED OVER THE TOP')
    sc.add(type='ring', t0=11.8, t1=14.6, p='white', col=GREEN)
    sc.add(type='ring', t0=11.8, t1=14.6, p='dorgu', col=RED)
    sc.highlights.append((11.8, 15, 'white'))
    sc.add(type='pulse_tag', t0=13.2, t1=14.8, p='white', text='WHITE WINS THE HEADER', bg=(60, 240, 120))
    sc.add(type='arrow', t0=14.8, t1=17.0, a=(88, 57), b=(92.8, 40.6), col=YEL, dashed=True, grow=0.4)
    sc.addh(type='freeze', t0=16.2, t1=17.8)
    sc.add(type='ring', t0=15.4, t1=18.6, p='havertz', col=YEL)
    sc.highlights.append((15.4, 22, 'havertz'))
    sc.add(type='pulse_tag', t0=16.3, t1=17.8, p='havertz', text='FIRST TO REACT', z=3.8)
    sc.add(type='ring', t0=16.3, t1=17.8, p='maguire', col=RED)
    sc.add(type='ring', t0=16.3, t1=17.8, p='shaw', col=RED)
    sc.add(type='arrow', t0=18.3, t1=20.3, a=(94.6, 39.6), b=(105, 37.1), col=YEL, grow=0.3)
    sc.add(type='tag', t0=18.6, t1=21.0, p=(104, 38.5), z=3.3, text='NEAR POST')
    add_strip(sc)
    return sc

# ------------------------------------------------------------------------------------------ S08 goal 4
def s08():
    sc = mk('s08', tail=2.2, title="GOAL 5  ·  52'", sub='FERNANDES  ·  UNITED STRIKE BACK', col=AWAY_COL)
    sl = 0.15
    sc.warp = [(-10, -10), (5.6, 5.6), (14.5, 5.6 + 8.9 * sl), (1000, 1000 - 14.5 + 5.6 + 8.9 * sl)]
    hp = 5.6 + (14.5 - 5.6) * sl  # header play time 6.935
    sc.P('rashford', (-1, 38, 56), (3.4, 31, 59), (5.2, 25.5, 61.5), (5.5, 25, 61.6), (7, 23, 61))
    sc.P('fernandes', (-1, 26, 38), (5.4, 18, 36), (6.3, 10.5, 32.5), (hp, 7.3, 30.6), (hp + 0.4, 6.4, 30.4), (9, 5, 30))
    sc.P('mbeumo', (-1, 30, 20), (6, 16, 24))
    sc.P('dorgu', (-1, 44, 62), (6, 36, 60))
    sc.P('mainoo', (-1, 36, 34), (6.8, 26, 34)); sc.P('santos', (-1, 44, 40), (6.8, 36, 40))
    sc.P('maguire', (-1, 56, 30)); sc.P('shaw', (-1, 56, 42)); sc.P('mazraoui', (-1, 46, 14), (6, 38, 14))
    sc.P('dalot', (-1, 40, 50), (6, 30, 48))
    sc.P('lammens', (-1, 92, 34))
    sc.P('raya', (-1, 3.0, 35), (6.6, 2.6, 34.5), (hp + 0.25, 1.5, 32.0))
    sc.P('konsa', (-1, 12, 40), (5.6, 10.5, 37.5), (6.3, 9.4, 36.4))
    sc.P('gabriel', (-1, 12, 30), (5.6, 10, 31), (hp, 8.6, 31.3))
    sc.P('white', (-1, 14, 18), (6.5, 10, 24))
    sc.P('hincapie', (-1, 26, 58), (3.4, 27, 59), (5.5, 26.6, 60.4))
    sc.P('rice', (-1, 18, 36), (6.5, 14, 38)); sc.P('guimaraes', (-1, 20, 28), (6.5, 16, 28))
    sc.P('madueke', (-1, 34, 52), (6.5, 28, 52))
    sc.P('odegaard', (-1, 30, 42)); sc.P('tzolis', (-1, 36, 16)); sc.P('havertz', (-1, 44, 34))
    sc.kick(-1, 1.8, 'dorgu', 'rashford', 0)
    sc.hold(1.8, 5.5, 'rashford')
    sc.kick(5.5, hp, 'rashford', (7.0, 30.6), 2.0, 0, 1.9)
    sc.kick(hp, hp + 0.32, (7.0, 30.6), (-0.4, 32.5), 0.1, 1.9, 0.7)
    sc.ball.append(dict(k='pass', t0=hp + 0.32, t1=hp + 2, a=(-0.4, 32.5), b=(-1.3, 32.7), peak=0, za=0.7, zb=0))
    sc.pose(5.4, 5.65, 'rashford', 'kick')
    sc.pose(6.05, 6.5, 'konsa', 'jump', 0, 0.55)
    sc.pose(hp - 0.1, hp + 0.15, 'fernandes', 'jump', 0, 0.4)
    sc.pose(hp + 0.2, hp + 1.2, 'raya', 'idle', 70, 0.25)
    sc.pose(hp + 0.5, 30, 'fernandes', 'celebrate')
    sc.ripple[0] = hp + 0.32
    goal_st = 14.5 + 0.32
    sc.flashes.append(goal_st)
    sc.crowd_excite.append((goal_st, goal_st + 2.5))
    sc.sfx += [(goal_st, 'roar', -9), (5.5, 'kick', -6)]
    sc.score_changes.append((goal_st, (3, 2)))
    sc.addh(type='goal', t0=goal_st + 0.1, t1=goal_st + 3.3, team='away', text="8  FERNANDES  52'   ·   3-2")
    sc.addh(type='slowmo', t0=5.7, t1=14.5)
    sc.cam = [(-0.5, 28, 48, 50, 28, 40, 4), (5.0, 22, 46, 44, 24, 38, 2), (8.0, 12, 38, 36, 18, 36, -2), (14.5, 8, 34, 32, 14, 36, -4), (20, 8, 34, 32, 14, 36, -4)]
    sc.add(type='ring', t0=3.2, t1=6.4, p='rashford', col=YEL)
    sc.highlights.append((3.2, 8, 'rashford'))
    sc.add(type='arrow', t0=3.4, t1=6.0, a=(31, 59), b=(25, 61.5), col=CYAN, dashed=True, grow=0.6)
    sc.add(type='tag', t0=3.8, t1=6.4, p='rashford', text='GETS WIDE', z=3.8, bg=(0, 200, 255))
    sc.add(type='arrow', t0=5.5, t1=14.6, pts=curve((25, 61.5), (7.0, 30.6), 3), col=YEL, grow=1.0)
    sc.add(type='tag', t0=6.0, t1=8.8, p=(18, 48), z=4, text='WHIPPED IN EARLY')
    sc.add(type='line', t0=7.1, t1=12.4, pts=['konsa', 'gabriel'], col=RED)
    sc.add(type='ring', t0=8.6, t1=12.0, p='konsa', col=RED)
    sc.highlights += [(7.1, 12.4, 'konsa'), (7.1, 13.0, 'gabriel')]
    sc.add(type='pulse_tag', t0=9.0, t1=11.2, p='konsa', text='MISJUDGES THE FLIGHT', z=4.0, bg=(219, 0, 7), fg=(255, 255, 255))
    sc.add(type='ring', t0=11.2, t1=13.4, p='gabriel', col=RED)
    sc.add(type='tag', t0=11.3, t1=13.4, p='gabriel', text='BALL BEYOND GABRIEL', z=3.8, bg=(219, 0, 7), fg=(255, 255, 255))
    sc.add(type='ring', t0=12.6, t1=15.2, p='fernandes', col=YEL)
    sc.highlights.append((12.6, 20, 'fernandes'))
    sc.add(type='arrow', t0=12.6, t1=15.0, pts=curve((18, 36), (7.4, 30.7), 1), col=CYAN, dashed=True, grow=0.6)
    sc.score = (3, 1); sc.minute = "52'"
    add_strip(sc)
    return sc

# ------------------------------------------------------------------------------------------ S09 stats
def s09():
    sc = mk('s09', title='THE NUMBERS', sub='WHAT THE STATS SAY')
    sc.show_players = False
    sc.ball.append(dict(k='pass', t0=-1, t1=0, a=(52.5, 34), b=(52.5, 34), peak=0))
    sc.cam = [(-0.5, 52.5, 34, 70, 40, 44, -30), (27, 52.5, 34, 64, 34, 44, 30)]
    sc.dim.append((-0.6, 30, 120))
    rows = [('SHOTS', 11, 16, 11, 16, 2.6, (2.9, 6.7)),
            ('EXPECTED GOALS (xG)', 1.19, 2.84, 1.19, 2.84, 6.6, (6.8, 12.4)),
            ('POSSESSION', '49%', '51%', 49, 51, 12.4, (12.6, 14.4)),
            ('SHOTS ON TARGET', 6, 6, 6, 6, 14.4, (14.5, 17.0)),
            ('PASSES', 481, 503, 481, 503, 15.2, None)]
    sc.addh(type='stats', t0=0.2, t1=20.9, rows=rows)
    sc.addh(type='callout', t0=17.3, t1=20.9, text='UNITED CREATED THE BETTER CHANCES', size=46, y=858, bg=(219, 30, 30), fg=(255, 255, 255))
    sc.addh(type='kinetic', t0=21.0, t1=26.0, y=330, size=88, lines=[(21.0, 'ARSENAL: 3 GOALS FROM 1.19 xG', (255, 255, 255)), (22.6, 'MORE CLINICAL. BETTER ORGANISED.', (255, 214, 0))])
    sc.score = (3, 2); sc.minute = 'FT'
    return sc

# ------------------------------------------------------------------------------------------ S10 closing it out
def s10():
    sc = mk('s10', title='THE FINAL HALF HOUR', sub='ARTETA SHUTS IT DOWN')
    ars = {'raya': (3, 34), 'timber': (16, 52), 'konsa': (14, 40), 'gabriel': (14, 29), 'hincapie': (16, 17),
           'eze': (28, 52), 'zubimendi': (27, 39), 'rice': (27, 30), 'tzolis': (28, 17), 'merino': (36, 37), 'havertz': (40, 30)}
    for pid, (x, y) in ars.items():
        jitter(sc, pid, x + 6, y, -1, 9.5, 0.4)
        sc.move(pid, (10.8, x + 6, y), (13.5, x, y))
    sc.move('gabriel', (14.3, 14, 29), (14.8, 12.5, 32.5), (16.5, 13.5, 30))
    sc.move('konsa', (15.7, 14, 40), (16.3, 12, 37.5), (19, 13, 38))
    mun = {'lammens': (88, 34), 'maguire': (50, 28), 'shaw': (50, 42), 'dalot': (34, 10), 'dorgu': (36, 60),
           'tielemans': (38, 40), 'lacey': (32, 22), 'fernandes': (26, 34), 'rashford': (28, 48), 'cunha': (22, 30), 'zirkzee': (20, 38)}
    adv = {'dalot': (24, 8), 'dorgu': (24, 62), 'cunha': (14, 32), 'zirkzee': (12.5, 37), 'fernandes': (18, 40), 'rashford': (20, 52),
           'lacey': (22, 18), 'tielemans': (30, 38), 'maguire': (42, 30), 'shaw': (42, 42)}
    for pid, (x, y) in mun.items():
        jitter(sc, pid, x + 10, y, -1, 10.5, 0.4, 3)
        tx, ty = adv.get(pid, (x, y))
        sc.move(pid, (13.5, tx, ty), (19.5, tx + 0.5, ty))
    sc.ball.append(dict(k='hold', t0=-1, t1=12.0, pid='tielemans'))
    sc.kick(12.0, 13.4, 'tielemans', 'dorgu', 0)
    sc.hold(13.4, 14.0, 'dorgu')
    sc.kick(14.0, 14.8, 'dorgu', (12.5, 32.5), 3.0, 0, 2.2)
    sc.kick(14.8, 15.6, (12.5, 32.5), (24, 8), 3.5, 2.2, 0)
    sc.hold(15.6, 15.7, 'dalot')
    sc.kick(15.7, 16.3, 'dalot', (12, 37.5), 2.5, 0, 2.2)
    sc.kick(16.3, 17.6, (12, 37.5), (34, 46), 4, 2.2, 0)
    sc.pose(14.55, 14.95, 'gabriel', 'jump', 0, 0.5)
    sc.pose(16.05, 16.45, 'konsa', 'jump', 0, 0.5)
    sc.sfx += [(14.0, 'kick', -8), (15.7, 'kick', -8)]
    sc.addh(type='sub', t0=3.4, t1=5.9, team='home', on=['eze', 'timber'], off=['madueke', 'white'])
    sc.addh(type='sub', t0=6.0, t1=8.4, team='home', on=['merino', 'zubimendi'], off=['odegaard', 'guimaraes'])
    sc.addh(type='sub', t0=10.6, t1=14.0, team='away', on=['cunha', 'zirkzee'], off=['mainoo', 'mazraoui'])
    sc.cam = [(-0.5, 36, 34, 58, 40, 42, -4), (10, 30, 34, 54, 38, 42, 0), (14, 22, 34, 48, 32, 40, 2), (19.5, 22, 34, 48, 32, 40, 4)]
    sc.add(type='line', t0=8.4, t1=12.8, pts=['hincapie', 'gabriel', 'konsa', 'timber'], col=CYAN)
    sc.add(type='line', t0=8.7, t1=12.8, pts=['tzolis', 'rice', 'zubimendi', 'eze'], col=CYAN)
    sc.add(type='band', t0=8.7, t1=12.8, a=['tzolis', 'rice', 'zubimendi', 'eze'], b=['timber', 'konsa', 'gabriel', 'hincapie'], col=CYAN, fill=45)
    sc.add(type='tag', t0=9.0, t1=12.8, p=(22, 4), z=0.5, text='COMPACT MID-BLOCK', bg=(0, 200, 255), size=34)
    for p in ('eze', 'timber', 'merino', 'zubimendi'):
        sc.highlights.append((3.8, 8.0, p))
    for p in ('cunha', 'zirkzee'):
        sc.highlights.append((11.0, 14.2, p))
    sc.add(type='arrow', t0=13.2, t1=15.0, a=(32, 46), b=(22, 40), col=RED, dashed=True)
    sc.add(type='arrow', t0=13.2, t1=15.0, a=(30, 26), b=(20, 32), col=RED, dashed=True)
    sc.add(type='tag', t0=12.8, t1=14.4, p=(26, 64), z=0.5, text='UNITED PUSH MEN FORWARD', bg=(219, 0, 7), fg=(255, 255, 255), size=30)
    sc.add(type='ring', t0=14.4, t1=15.8, p='gabriel', col=GREEN)
    sc.add(type='ring', t0=15.9, t1=17.3, p='konsa', col=GREEN)
    sc.highlights += [(14.4, 15.8, 'gabriel'), (15.9, 17.3, 'konsa')]
    sc.add(type='tag', t0=14.6, t1=15.8, p='gabriel', text='CLEARED', z=4.0, bg=(60, 240, 120))
    sc.add(type='tag', t0=16.1, t1=17.3, p='konsa', text='CLEARED', z=4.0, bg=(60, 240, 120))
    sc.add(type='line', t0=17.4, t1=19.8, pts=['hincapie', 'gabriel', 'konsa', 'timber'], col=GREEN, grow=0.6)
    sc.addh(type='callout', t0=17.5, t1=19.9, text='THE BACK LINE HELD FIRM', size=52, y=800, bg=(60, 240, 120))
    sc.score = (3, 2); sc.minute = "60'"; sc.minute_changes = [(3.4, "75'"), (6.0, "83'"), (10.6, "89'"), (14, "90'")]
    return sc

# ------------------------------------------------------------------------------------------ S11 verdict
def s11():
    sc = mk('s11', tail=3.0, title='THE VERDICT')
    sc.show_players = True
    form = {'tzolis': (60, 30), 'hincapie': (58, 36), 'havertz': (62, 38), 'rice': (56, 31), 'odegaard': (60, 42), 'white': (64, 33)}
    for pid, (x, y) in form.items():
        jitter(sc, pid, x, y, -1, 25, 0.8, 5)
        sc.pose(-1, 25, pid, 'celebrate')
    sc.labels = 'none'
    sc.ball.append(dict(k='pass', t0=-1, t1=0, a=(52.5, 34), b=(52.5, 34), peak=0))
    sc.cam = [(-0.5, 60, 36, 26, 8, 44, -20), (12, 60, 36, 24, 7, 44, 20)]
    sc.crowd_excite.append((-1, 12))
    sc.dim.append((0.8, 12.3, 140))
    sc.addh(type='table', t0=1.0, t1=12.3, bottom_at=3.5, title='PREMIER LEAGUE TABLE', note='AFTER MATCHWEEK 16', rows=CFG['table'])
    sc.addh(type='callout', t0=7.6, t1=12.3, text='FIX THE WIDE DEFENDING, OR KEEP GETTING TARGETED', size=40, y=828, bg=(219, 0, 7), fg=(255, 255, 255))
    sc.addh(type='endcard', t0=12.4, t1=40, sub_at=15.2, cands=[('tzolis', "GOAL 7'"), ('hincapie', "GOAL 32'"), ('havertz', "GOAL 49'"), ('fernandes', "2 GOALS")])
    sc.score = (3, 2); sc.minute = 'FT'
    return sc

GOALS_AND_VERDICT = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11]
