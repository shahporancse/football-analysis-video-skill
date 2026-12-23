"""Long video for Arsenal 3-2 Man United: the context, data and lessons sections, and the running order (LONG)."""
import breakdown as S
from analysis import rewind, shape_change, shot_map
from breakdown import ARS_KO, MUN_KO
from config import VERT
from kit import *


def rescol(r):
    return {'W': (30, 170, 80), 'D': (120, 125, 140), 'L': (200, 30, 30)}[r[0]]


def stadium_bg(sc, t0=-1, t1=60, spin=1):
    sc.show_players = False
    sc.labels = 'none'
    sc.scorebug = False
    sc.ball.append(dict(k='pass', t0=-1, t1=0, a=(52.5, 34), b=(52.5, 34), peak=0))
    sc.cam = [(t0, 52.5, 34, 110, 62, 42, -30 * spin), (t1, 52.5, 34, 96, 52, 42, 30 * spin)]


# ------------------------------------------------------------------------------------------ N1 context
def n1():
    sc = mk('n1_context', voice_at=0.8, tail=1.8, title='THE CONTEXT', sub='OPPOSITE ENDS OF THE TABLE')
    stadium_bg(sc)
    sc.dim.append((-1, 40, 120))
    ars_form = [('W', '4-1', 'BOU'), ('L', '2-4', 'RMA'), ('D', '1-1', 'TOT'), ('D', '1-1', 'BRE'), ('D', '2-2', 'MCI')]
    mun_form = [('L', '1-2', 'CRY'), ('D', '1-1', 'RBL'), ('W', '3-1', 'COV'), ('L', '1-2', 'NEW'), ('L', '0-4', 'BRE')]

    def draw(img, st, o):
        # Arsenal row
        a = A(st, 0.0, 31.5)
        if a > 0:
            k = ease((st - 0.0) / 0.5)
            lay, d = panel(1100, 250, a)
            badge(d, 95, 125, 62, 'home')
            put_text(d, (190, 70), 'ARSENAL', font(ANTON, 64), WHITE + (int(255 * a),), 'lm')
            pill(d, 190, 118, '1ST  ·  34 PTS', (30, 170, 80), a, 34)
            put_text(d, (190, 205), 'LAST FIVE', font(BCB, 30), (180, 185, 200, int(255 * a)), 'lm')
            for i, (r, s, opp) in enumerate(ars_form):
                ts = 7.6 + i * 0.35 if i else 5.0
                kk = ease((st - ts) / 0.3)
                if kk <= 0: continue
                x = 470 + i * 124
                hl = (i >= 2 and 7.8 <= st <= 12.3) or (i == 1 and 12.4 <= st <= 15.6)
                d.rounded_rectangle([x, 150 - (8 if hl else 0), x + 112, 236], radius=12, fill=rescol(r) + (int(250 * a * kk),), outline=(GOLD + (int(255 * a),)) if hl else None, width=4)
                put_text(d, (x + 56, 180), r + ' ' + s, font(ANTON, 32), WHITE + (int(255 * a * kk),), 'mm')
                put_text(d, (x + 56, 216), opp, font(BCB, 26), WHITE + (int(230 * a * kk),), 'mm')
            if st >= 6.5:
                kk = ease((st - 6.5) / 0.3)
                pill(d, 470, 40, 'TOP... BUT WOBBLING', (255, 140, 0), a * kk, 34, DARK)
            paste(img, lay, 70 - (1 - k) * 80, 150, 1)
        # United row
        a = A(st, 1.2, 31.5)
        if a > 0:
            k = ease((st - 1.2) / 0.5)
            lay, d = panel(1100, 250, a)
            badge(d, 95, 125, 62, 'away')
            put_text(d, (190, 70), 'MAN UNITED', font(ANTON, 64), WHITE + (int(255 * a),), 'lm')
            pill(d, 190, 118, '11 PTS  ·  CRISIS', (200, 30, 30), a, 34)
            put_text(d, (190, 205), 'LAST FIVE', font(BCB, 30), (180, 185, 200, int(255 * a)), 'lm')
            for i, (r, s, opp) in enumerate(mun_form):
                kk = ease((st - (16.9 + i * 0.3)) / 0.3)
                if kk <= 0: continue
                x = 470 + i * 124
                hl = i == 4 and st >= 27.8
                d.rounded_rectangle([x, 150 - (8 if hl else 0), x + 112, 236], radius=12, fill=rescol(r) + (int(250 * a * kk),), outline=(GOLD + (int(255 * a),)) if hl else None, width=4)
                put_text(d, (x + 56, 180), r + ' ' + s, font(ANTON, 32), WHITE + (int(255 * a * kk),), 'mm')
                put_text(d, (x + 56, 216), opp, font(BCB, 26), WHITE + (int(230 * a * kk),), 'mm')
            paste(img, lay, 70 - (1 - k) * 80, 440, 1)
        # manager change cards
        a = A(st, 18.9, 31.5)
        if a > 0:
            k = ease((st - 18.9) / 0.5)
            lay, d = panel(600, 560, a, outline=(200, 30, 30))
            put_text(d, (300, 44), 'MANAGER CHANGE', font(ANTON, 46), WHITE + (int(255 * a),), 'mm')
            # out
            d.rounded_rectangle([30, 90, 570, 220], radius=16, fill=(40, 44, 60, int(240 * a)))
            put_text(d, (60, 130), 'MICHAEL CARRICK', font(ANTON, 44), WHITE + (int(255 * a),), 'lm')
            put_text(d, (60, 182), 'SACKED  ·  NOVEMBER  ·  UNITED 18TH', font(BCB, 30), (255, 120, 120, int(255 * a)), 'lm')
            if st >= 22.5:
                kk = ease((st - 22.5) / 0.5)
                ph = photo('Mauricio_Pochettino', 200, 250, None, (180, 20, 30), 'MP')
                paste(lay, ph, 30, 260, kk)
                put_text(d, (250, 300), 'MAURICIO', font(BCB, 36), WHITE + (int(255 * a * kk),), 'lm')
                put_text(d, (250, 350), 'POCHETTINO', font(ANTON, 58), GOLD + (int(255 * a * kk),), 'lm')
                put_text(d, (250, 410), 'APPOINTED 13 NOV 2026', font(BCB, 30), WHITE + (int(230 * a * kk),), 'lm')
                put_text(d, (250, 452), 'EX: SPURS · PSG · CHELSEA · USA', font(BCB, 26), (180, 185, 200, int(255 * a * kk)), 'lm')
            paste(img, lay, 1250 + (1 - k) * 120, 150, 1)
    sc.addh(type='custom', t0=-1, t1=40, fn=draw)
    sc.sfx += [(4.2, 'whoosh', -10), (16.0, 'whoosh', -10)]
    return sc


# ------------------------------------------------------------------------------------------ N2 head-to-head + stadium
def n2():
    sc = mk('n2_h2h', voice_at=0.8, tail=1.8, title='HEAD TO HEAD', sub='245 MEETINGS')
    stadium_bg(sc, spin=-1)
    sc.cam = [(-1, 52.5, 34, 110, 62, 42, -30), (17.8, 52.5, 34, 100, 55, 42, 10), (18.0, 40, 44, 46, 9, 52, -30), (28.5, 66, 44, 44, 8, 52, 30)]
    sc.dim += [(-1, 17.9, 130), (17.9, 19.0, 40), (19.0, 30, 20)]
    sc.crowd_excite.append((18, 30))

    def draw(img, st, o):
        a = A(st, 0.0, 17.9)
        if a > 0:
            lay, d = panel(1500, 520, a)
            if st < 5.0:
                k0 = ease((st - 2.7) / 1.0)
                badge(d, 560, 300, 70, 'home'); badge(d, 940, 300, 70, 'away')
                put_text(d, (750, 300), str(int(245 * max(0, k0))) if st >= 2.7 else 'VS', font(ANTON, 120), GOLD + (int(255 * a),), 'mm')
                put_text(d, (750, 420), 'HISTORY IS ON UNITED\'S SIDE', font(ANTON, 50), WHITE + (int(255 * a),), 'mm')
            put_text(d, (750, 60), 'ALL-TIME HEAD-TO-HEAD', font(ANTON, 60), WHITE + (int(255 * a),), 'mm')
            put_text(d, (750, 112), '245 MEETINGS IN ALL COMPETITIONS', font(BCB, 34), (180, 185, 200, int(255 * a)), 'mm')
            cols = [('MAN UNITED WINS', 103, 5.1, AWAY_COL, 'away'), ('DRAWS', 51, 9.5, (90, 95, 110), None), ('ARSENAL WINS', 91, 7.6, HOME_COL, 'home')]
            for i, (lab, n, ts, col, tm) in enumerate(cols if st >= 5.0 else []):
                kk = ease((st - ts) / 0.9)
                if kk <= 0: continue
                cx = 260 + i * 490
                val = int(round(n * kk))
                if tm: badge(d, cx, 210, 46, tm)
                put_text(d, (cx, 330), str(val), font(ANTON, 150), (GOLD if i == 0 else WHITE) + (int(255 * a),), 'mm', 4, (0, 0, 0, int(150 * a)))
                put_text(d, (cx, 430), lab, font(BCB, 36), WHITE + (int(255 * a),), 'mm')
                bw = 360 * n / 103 * kk
                d.rounded_rectangle([cx - 180, 466, cx - 180 + bw, 490], radius=10, fill=col + (int(255 * a),))
            paste(img, lay, W / 2 - 750, 150)
        a = A(st, 11.2, 17.9)
        if a > 0:
            k = ease((st - 11.2) / 0.5)
            lay, d = panel(1500, 150, a, col=(25, 10, 14), outline=HOME_COL)
            put_text(d, (40, 48), 'THIS DECADE: ARSENAL ON TOP', font(ANTON, 46), WHITE + (int(255 * a),), 'lm')
            if st >= 14.0:
                kk = ease((st - 14.0) / 0.4)
                put_text(d, (40, 108), 'BUT LAST MEETING  ·  25 JAN 2026  ·  ARSENAL 2-3 MAN UNITED', font(BCB, 38), GOLD + (int(255 * a * kk),), 'lm')
            paste(img, lay, W / 2 - 750, 700 + (1 - k) * 40)
        # stadium lower third
        a = A(st, 18.3, 30)
        if a > 0:
            k = ease((st - 18.3) / 0.6)
            ph = photo('Emirates_Stadium', 520, 300, None, (150, 10, 20), 'EMIRATES')
            lay, d = panel(1240, 220, a)
            d.rectangle([0, 0, 14, 219], fill=HOME_COL + (int(255 * a),))
            put_text(d, (44, 62), 'EMIRATES STADIUM', font(ANTON, 72), WHITE + (int(255 * a),), 'lm')
            put_text(d, (44, 132), 'LONDON  ·  20 DECEMBER 2026  ·  PREMIER LEAGUE MW16', font(BCB, 36), (190, 195, 210, int(255 * a)), 'lm')
            if st >= 20.3:
                kk = ease((st - 20.3) / 0.5)
                pill(d, 44, 160, '60,000+ FANS  ·  UNDER THE LIGHTS', GOLD, a * kk, 30, DARK)
            paste(img, lay, 80 - (1 - k) * 100, 640)
            if os.path.exists(PHOTOS + 'Emirates_Stadium.jpg') and open(PHOTOS + 'Emirates_Stadium.jpg', 'rb').read(3) == b'\xff\xd8\xff':
                paste(img, ph, 1340 + (1 - k) * 100, 560, a)
    sc.addh(type='custom', t0=-1, t1=40, fn=draw)
    sc.sfx += [(18.0, 'whoosh', -8), (18.2, 'roar', -14)]
    return sc


# ------------------------------------------------------------------------------------------ N3 managers
def n3():
    sc = mk('n3_managers', voice_at=0.8, tail=1.8, title='THE MANAGERS', sub='TWO VERY DIFFERENT PROJECTS')
    stadium_bg(sc)
    sc.dim.append((-1, 40, 130))
    L = [(5.0, 'CONTROL'), (5.9, 'STRUCTURE'), (6.6, 'DEADLY SET PIECES'), (8.0, 'WIDE OVERLOADS')]
    R = [(12.4, 'ENERGY'), (12.9, 'INTENSITY'), (13.8, 'QUICK VERTICAL ATTACKS')]

    def card(img, st, x, t0, name1, name2, phname, col, tags, team, init):
        a = A(st, t0, 26)
        if a <= 0: return
        k = ease((st - t0) / 0.5)
        lay, d = panel(820, 640, a, outline=col)
        ph = photo(phname, 300, 380, None, col, init)
        paste(lay, ph, 30, 30, 1)
        badge(d, 290, 380, 34, team)
        put_text(d, (360, 70), name1, font(BCB, 40), WHITE + (int(255 * a),), 'lm')
        put_text(d, (360, 130), name2, font(ANTON, 76), GOLD + (int(255 * a),), 'lm')
        y = 210
        for ts, tg in tags:
            kk = ease((st - ts) / 0.3)
            if kk <= 0: continue
            pill(d, 360, y, tg, col, a * kk, 30)
            y += 62
        if team == 'away' and st >= 16.4:
            kk = ease((st - 16.4) / 0.35)
            s = 1.4 - 0.4 * kk
            f = font(ANTON, 54 * s)
            put_text(d, (410, 470), '5 WEEKS IN CHARGE', f, GOLD + (int(255 * a * kk),), 'mm', 3, (0, 0, 0, int(200 * a)))
        if team == 'away' and st >= 19.4:
            kk = ease((st - 19.4) / 0.35)
            d.rounded_rectangle([30, 540, 790, 610], radius=14, fill=(219, 0, 7, int(240 * a * kk)))
            put_text(d, (410, 575), 'UNSURE WITHOUT THE BALL', font(ANTON, 44), WHITE + (int(255 * a * kk),), 'mm')
        if team == 'home':
            put_text(d, (360, 470), 'IN CHARGE SINCE DEC 2019', font(BCB, 30), (180, 185, 200, int(255 * a)), 'lm')
        paste(img, lay, x, 150 + (1 - k) * 60)

    def draw(img, st, o):
        card(img, st, 120, 0.2, 'MIKEL', 'ARTETA', 'Mikel_Arteta', HOME_COL, L, 'home', 'MA')
        card(img, st, 980, 0.7, 'MAURICIO', 'POCHETTINO', 'Mauricio_Pochettino', (170, 20, 30), R, 'away', 'MP')
        a = A(st, 22.0, 26)
        if a > 0:
            d = ImageDraw.Draw(img)
            put_text(d, (W / 2, 120), '...AND THAT DECIDED THIS GAME', font(ANTON, 60), GOLD + (int(255 * a),), 'mm', 4, (0, 0, 0, int(200 * a)))
    sc.addh(type='custom', t0=-1, t1=40, fn=draw)
    return sc


# ------------------------------------------------------------------------------------------ N4 players to watch
def n4():
    sc = mk('n4_players', voice_at=0.8, tail=1.8, title='THREE PLAYERS TO WATCH')
    stadium_bg(sc, spin=-1)
    sc.dim.append((-1, 40, 140))
    P = [(0.2, 'rice', 'Declan_Rice', 'DECLAN', 'RICE', '41  ·  MIDFIELD', HOME_COL, [(3.3, 'THE METRONOME'), (5.4, 'STARTS THE ATTACKS'), (7.4, 'ONE PASS = ONE CHANCE')], (2.0, 8.6)),
         (0.5, 'white', 'Ben_White', 'BEN', 'WHITE', '4  ·  RIGHT-BACK', HOME_COL, [(9.8, 'OVERLAPS'), (10.7, 'UNDERLAPS'), (11.7, 'CROSSES FROM THE RIGHT')], (8.6, 13.6)),
         (0.8, 'fernandes', 'Bruno_Fernandes', 'BRUNO', 'FERNANDES', '8  ·  CAPTAIN', (170, 20, 30), [(15.7, 'CAPTAIN'), (16.5, 'CREATOR'), (17.3, 'PENALTY TAKER')], (13.6, 18.4))]
    def ok(n):
        try:
            return open(PHOTOS + n + '.jpg', 'rb').read(3) == b'\xff\xd8\xff'
        except Exception:
            return False
    use_ph = all(ok(p[2]) for p in P)

    def minimap(lay, pid, a, ts):
        k = ease((st_[0] - ts) / 0.5)
        if k <= 0: return
        mw, mh = 200, 130
        m = Image.new('RGBA', (mw, mh), (0, 0, 0, 0)); d = ImageDraw.Draw(m)
        d.rounded_rectangle([0, 0, mw - 1, mh - 1], radius=10, fill=(20, 110, 50, int(235 * a * k)), outline=(255, 255, 255, int(200 * a * k)), width=2)
        sx, sy = (mw - 16) / 105, (mh - 16) / 68
        P_ = lambda x, y: (8 + x * sx, 8 + y * sy)
        lc = (255, 255, 255, int(150 * a * k))
        d.rectangle([*P_(0, 0), *P_(105, 68)], outline=lc, width=2); d.line([P_(52.5, 0), P_(52.5, 68)], fill=lc, width=2)
        d.rectangle([*P_(88.5, 14), *P_(105, 54)], outline=lc, width=2); d.rectangle([*P_(0, 14), *P_(16.5, 54)], outline=lc, width=2)
        zc = (255, 214, 0)
        if pid == 'rice':
            d.ellipse([*P_(30, 22), *P_(52, 46)], fill=zc + (int(130 * a * k),), outline=zc + (int(255 * a * k),), width=2)
            d.line([P_(42, 34), P_(86, 16)], fill=(0, 220, 255, int(255 * a * k)), width=3)
        elif pid == 'white':
            d.rounded_rectangle([*P_(50, 52), *P_(98, 66)], radius=6, fill=zc + (int(130 * a * k),), outline=zc + (int(255 * a * k),), width=2)
            d.line([P_(70, 46), P_(92, 40)], fill=(0, 220, 255, int(255 * a * k)), width=3)
        else:
            d.ellipse([*P_(64, 14), *P_(88, 34)], fill=zc + (int(130 * a * k),), outline=zc + (int(255 * a * k),), width=2)
            d.ellipse([*P_(93, 33), *P_(96, 36)], fill=(255, 255, 255, int(255 * a * k)))
        put_text(d, (mw - 12, 14), 'ATT \u2192', font(BCB, 18), (255, 255, 255, int(220 * a * k)), 'rm')
        lay.alpha_composite(m, (310, 270))
    st_ = [0]

    def draw(img, st, o):
        st_[0] = st
        for i, (t0, pid, ph, n1_, n2_, role, col, tags, win) in enumerate(P):
            a = A(st, t0, 22)
            if a <= 0: continue
            k = ease((st - t0) / 0.5)
            focus = st < 2.0 or win[0] <= st < win[1] or st >= 18.4
            lay, d = panel(540, 770, a, outline=GOLD if focus else None)
            im = photo(ph if use_ph else 'cartoon_' + pid, 480, 380, pid, col)
            paste(lay, im, 30, 30, 1)
            minimap(lay, pid, a, win[0] + 0.4)
            put_text(d, (40, 445), n1_, font(BCB, 40), WHITE + (int(255 * a),), 'lm')
            put_text(d, (40, 500), n2_, font(ANTON, 70), GOLD + (int(255 * a),), 'lm')
            put_text(d, (40, 556), role, font(BCB, 32), (190, 195, 210, int(255 * a)), 'lm')
            y = 596
            for ts, tg in tags:
                kk = ease((st - ts) / 0.3)
                if kk <= 0: continue
                pill(d, 40, y, tg, col, a * kk, 26)
                y += 52
            if not focus:
                lay = Image.blend(Image.new('RGBA', lay.size, (0, 0, 0, 0)), lay, 0.6)
                lay = lay.resize((int(lay.width * 0.94), int(lay.height * 0.94)), Image.BILINEAR)
            paste(img, lay, 90 + i * 590 + (540 - lay.width) / 2, 120 + (1 - k) * 80 + (770 - lay.height) / 2)
    sc.addh(type='custom', t0=-1, t1=40, fn=draw)
    sc.sfx += [(2.0, 'whoosh', -10), (8.7, 'whoosh', -10), (14.1, 'whoosh', -10)]
    return sc


# ------------------------------------------------------------------------------------------ N5 chances
def n5():
    sc = mk('n5_chances', voice_at=0.8, tail=1.8, title='THE CHANCES', sub='IT COULD HAVE BEEN EVEN WILDER')
    sc.show_players = True
    sc.labels = set(['dalot', 'hincapie', 'lammens', 'gabriel', 'mbeumo', 'raya'])
    form = {'dalot': (14, 44), 'raya': (2, 33), 'konsa': (9, 38), 'gabriel': (15, 31), 'mbeumo': (19, 29.5), 'rice': (22, 36),
            'hincapie': (93, 28), 'lammens': (103, 35), 'maguire': (96, 31), 'shaw': (95, 38), 'odegaard': (85, 40)}
    idle_team(sc, form, -1, 30, 0.3, 4)
    sc.ball.append(dict(k='pass', t0=-1, t1=0, a=(52.5, 34), b=(52.5, 34), peak=0))
    sc.score = (3, 2); sc.minute = 'FT'
    sc.cam = [(-1, 52.5, 34, 92, 70, 44, 0), (2.3, 12, 36, 50, 32, 42, 0), (5.4, 12, 36, 50, 32, 42, 0), (6.4, 93, 36, 50, 32, 42, 0),
              (10.8, 93, 36, 50, 32, 42, 0), (11.8, 16, 32, 46, 30, 42, 0), (14.3, 16, 32, 46, 30, 42, 0), (15.4, 52.5, 34, 92, 70, 44, 0)]
    sc.add(type='arrow', t0=2.7, t1=15.0, a=(14, 44), b=(0.2, 30.4), col=RED, grow=0.5)
    sc.add(type='ring', t0=2.7, t1=15.0, p=(0.2, 30.4), col=RED)
    sc.add(type='pulse_tag', t0=3.0, t1=5.6, p=(6, 36), z=4.2, text='DALOT  ·  HITS THE POST', bg=(219, 0, 7), fg=WHITE)
    sc.add(type='arrow', t0=6.6, t1=15.0, a=(93, 28), b=(104.8, 37.6), col=CYAN, grow=0.5)
    sc.add(type='ring', t0=6.6, t1=15.0, p=(104.8, 37.6), col=CYAN)
    sc.add(type='pulse_tag', t0=7.0, t1=10.9, p=(98, 33), z=4.2, text='HINCAPIÉ  ·  TIPPED ONTO THE FRAME', bg=(0, 200, 255))
    sc.highlights += [(6.6, 11, 'hincapie'), (8.6, 11, 'lammens'), (2.7, 5.6, 'dalot'), (11.2, 14.4, 'gabriel'), (14.6, 18, 'raya')]
    sc.add(type='arrow', t0=11.2, t1=15.0, a=(19, 29.5), b=(15.6, 31), col=RED, grow=0.3)
    sc.add(type='xmark', t0=11.6, t1=15.0, p=(15.4, 31.2), z=1.2)
    sc.add(type='pulse_tag', t0=11.8, t1=14.4, p='gabriel', z=3.8, text='GABRIEL BLOCKS MBEUMO', bg=(60, 240, 120))
    sc.add(type='zone', t0=14.6, t1=19, poly=[(0, 24), (6, 24), (6, 44), (0, 44)], col=GREEN, fill=60, pulse=True)

    def draw(img, st, o):
        a = A(st, 14.6, 19.2)
        if a > 0:
            k = ease((st - 14.6) / 0.4)
            lay, d = panel(760, 170, a, outline=(60, 240, 120))
            put_text(d, (40, 60), 'DAVID RAYA', font(ANTON, 60), WHITE + (int(255 * a),), 'lm')
            put_text(d, (40, 125), 'SAVES TO PROTECT THE LEAD', font(BCB, 34), (190, 195, 210, int(255 * a)), 'lm')
            put_text(d, (650, 88), str(int(round(4 * k))), font(ANTON, 140), (60, 240, 120, int(255 * a)), 'mm')
            paste(img, lay, W / 2 - 380, 640)
    sc.addh(type='custom', t0=-1, t1=40, fn=draw)
    return sc


# ------------------------------------------------------------------------------------------ N6 ratings
def n6():
    sc = mk('n6_ratings', voice_at=0.8, tail=1.8, title='PLAYER RATINGS')
    stadium_bg(sc)
    sc.dim.append((-1, 40, 150))
    tiles = [(10.2, 'white', 'Ben_White', 'WHITE', '8.0', '2 ASSISTS'), (15.0, 'hincapie', None, 'HINCAPIÉ', '8.0', 'GOAL + WOODWORK'),
             (18.9, 'raya', None, 'RAYA', '7.5', '4 SAVES'), (19.5, 'tzolis', None, 'TZOLIS', '7.5', "GOAL 7'"), (20.3, 'havertz', None, 'HAVERTZ', '7.5', "GOAL 49'")]

    def draw(img, st, o):
        a = A(st, 1.4, 25)
        if a > 0:
            k = ease((st - 1.4) / 0.5)
            lay, d = panel(620, 760, a, outline=GOLD)
            im = photo('Bruno_Fernandes', 560, 430, 'fernandes', (170, 20, 30))
            paste(lay, im, 30, 30, 1)
            pill(d, 40, 50, 'MAN OF THE MATCH', GOLD, a, 30, DARK)
            put_text(d, (40, 520), 'BRUNO FERNANDES', font(ANTON, 60), WHITE + (int(255 * a),), 'lm')
            put_text(d, (40, 580), 'MAN UNITED  ·  2 GOALS', font(BCB, 34), (190, 195, 210, int(255 * a)), 'lm')
            if st >= 5.7:
                kk = ease((st - 5.7) / 0.6)
                put_text(d, (310, 680), f'{9.5 * kk:.1f}', font(ANTON, 130), GOLD + (int(255 * a),), 'mm', 4, (0, 0, 0, int(200 * a)))
            paste(img, lay, 90, 140 + (1 - k) * 60)
        a2 = A(st, 9.9, 25)
        if a > 0:
            put_text(ImageDraw.Draw(img), (100, 920), 'RATINGS: SPORTSDUNIA', font(BCB, 26), (200, 205, 215, int(255 * a)), 'lm', 2, (0, 0, 0))
        if a2 > 0:
            d0 = ImageDraw.Draw(img)
            put_text(d0, (1300, 170), 'ARSENAL', font(ANTON, 54), WHITE + (int(255 * a2),), 'mm', 3, (0, 0, 0))
            for i, (ts, pid, ph, nm, rt, note) in enumerate(tiles):
                kk = ease((st - ts) / 0.4)
                if kk <= 0: continue
                big = i < 2
                w, h = (480, 360) if big else (320, 300)
                x = 780 + i * 520 if big else 780 + (i - 2) * 350
                y = 220 if big else 610
                lay, d = panel(w, h, a2 * kk, outline=HOME_COL)
                im = photo(ph or 'none_' + pid, w - 40, h - 150, pid, HOME_COL)
                paste(lay, im, 20, 20, 1)
                put_text(d, (24, h - 92), nm, font(ANTON, 46 if big else 38), WHITE + (int(255 * a2 * kk),), 'lm')
                put_text(d, (24, h - 42), note, font(BCB, 28 if big else 24), (190, 195, 210, int(255 * a2 * kk)), 'lm')
                d.rounded_rectangle([w - 130, h - 120, w - 20, h - 20], radius=18, fill=(30, 170, 80, int(250 * a2 * kk)))
                put_text(d, (w - 75, h - 70), rt, font(ANTON, 52), WHITE + (int(255 * a2 * kk),), 'mm')
                paste(img, lay, x, y + (1 - kk) * 40)
    sc.addh(type='custom', t0=-1, t1=40, fn=draw)
    return sc


# ------------------------------------------------------------------------------------------ N9 player stats
# name, pid, minutes, G, A, shots, passes, accuracy, tackles, interceptions (source: FootballFanCast player table)
P_ARS = [('Raya', 'raya', None), ('White', 'white', (75, 0, 2, 0, 42, '83%', 0, 1)), ('Konsa', 'konsa', (90, 0, 0, 1, 59, '95%', 1, 0)),
         ('Gabriel', 'gabriel', (90, 0, 1, 0, 60, '83%', 2, 2)), ('Hincapié', 'hincapie', (90, 1, 0, 2, 35, '83%', 1, 1)),
         ('Rice', 'rice', (90, 0, 0, 0, 66, '89%', 2, 2)), ('Guimarães', 'guimaraes', (83, 0, 0, 2, 38, '90%', 2, 1)),
         ('Ødegaard', 'odegaard', (83, 0, 0, 0, 31, '71%', 1, 0)), ('Madueke', 'madueke', (75, 0, 0, 3, 17, '100%', 0, 1)),
         ('Havertz', 'havertz', (90, 1, 0, 1, 31, '74%', 1, 0)), ('Tzolis', 'tzolis', (90, 1, 0, 2, 28, '72%', 0, 0))]
P_MUN = [('Mazraoui', 'mazraoui', (89, 0, 0, 0, 46, '96%', 2, 0)), ('Maguire', 'maguire', (90, 0, 0, 0, 68, '81%', 0, 0)),
         ('Shaw', 'shaw', (90, 0, 0, 0, 63, '91%', 1, 0)), ('Dalot', 'dalot', (90, 0, 0, 2, 48, '75%', 2, 1)),
         ('Dorgu', 'dorgu', (45, 0, 0, 0, 22, '82%', 1, 1)), ('Mainoo', 'mainoo', (79, 0, 0, 2, 40, '95%', 1, 0)),
         ('A. Santos', 'santos', (66, 0, 0, 0, 28, '89%', 0, 0)), ('Mount', 'mount', (45, 0, 0, 2, 20, '95%', 2, 0)),
         ('Fernandes', 'fernandes', (90, 2, 0, 5, 70, '83%', 1, 0)), ('Mbeumo', 'mbeumo', (78, 0, 0, 2, 17, '100%', 0, 1)),
         ('Rashford', 'rashford', (90, 0, 1, 3, 13, '62%', 0, 0))]


def n9():
    sc = mk('n9_playerstats', voice_at=0.5, tail=6.0, title='PLAYER STATS')
    stadium_bg(sc)
    sc.dim.append((-1, 60, 160))
    cards = [(4.7, 'rice', [('66', 'PASSES'), ('89%', 'ACCURACY'), ('2', 'INTERCEPTIONS')]),
             (13.5, 'white', [('2', 'ASSISTS'), ('75', 'MINUTES'), ('42', 'PASSES')]),
             (19.8, 'gabriel', [('2', 'TACKLES'), ('2', 'INTERCEPTIONS'), ('1', 'ASSIST')]),
             (24.0, 'fernandes', [('2', 'GOALS'), ('5', 'SHOTS'), ('70', 'PASSES')])]
    T_TABLE = 31.6

    def card(img, st, i, ts, pid, stats):
        k = ease((st - ts) / 0.45)
        if k <= 0:
            return
        a = A(st, ts, T_TABLE)
        if a <= 0:
            return
        nxt = cards[i + 1][0] if i + 1 < len(cards) else T_TABLE
        live = st < nxt
        team, num, name = PLAYERS[pid][:3]
        col = HOME_COL if team.startswith('home') else AWAY_COL
        lay, d = panel(440, 660, a, outline=GOLD if live else col)
        im = photo('Bruno_Fernandes' if pid == 'fernandes' else 'none_' + pid, 400, 300, pid, col)
        paste(lay, im, 20, 20, 1)
        d.rounded_rectangle([30, 30, 120, 110], radius=14, fill=col + (int(255 * a),))
        put_text(d, (75, 72), str(num), font(ANTON, 56), WHITE + (int(255 * a),), 'mm')
        put_text(d, (220, 355), name, font(ANTON, 56), WHITE + (int(255 * a),), 'mm')
        for j, (v, lab) in enumerate(stats):
            kk = ease((st - ts - 0.4 - 0.35 * j) / 0.5)
            if kk <= 0:
                continue
            y = 445 + j * 78
            num_v = float(v.rstrip('%'))
            put_text(d, (150, y), f'{int(round(num_v * kk))}' + ('%' if v.endswith('%') else ''), font(ANTON, 64), GOLD + (int(255 * a * kk),), 'rm')
            put_text(d, (175, y), lab, font(BCB, 30), (200, 205, 220, int(255 * a * kk)), 'lm')
        paste(img, lay, 50 + i * 460, 170 + (1 - k) * 60)

    def table(img, st):
        a = A(st, T_TABLE, 80)
        if a <= 0:
            return
        lay, d = panel(1840, 830, a)
        heads = ['MIN', 'G', 'A', 'SH', 'PASS', 'ACC', 'TKL', 'INT']
        for side, (rows, team, title) in enumerate([(P_ARS[1:], 'home', 'ARSENAL'), (P_MUN[:], 'away', 'MAN UNITED')]):
            x0 = 30 + side * 910
            col = HOME_COL if team.startswith('home') else AWAY_COL
            d.rounded_rectangle([x0, 20, x0 + 870, 84], radius=12, fill=col + (int(255 * a),))
            put_text(d, (x0 + 20, 52), title, font(ANTON, 40), WHITE + (int(255 * a),), 'lm')
            for c, h in enumerate(heads):
                put_text(d, (x0 + 330 + c * 72, 112), h, font(BCB, 24), (170, 175, 195, int(255 * a)), 'mm')
            for r, (nm, pid, v) in enumerate(rows):
                y = 160 + r * 58
                if r % 2 == 0:
                    d.rectangle([x0, y - 28, x0 + 870, y + 28], fill=(255, 255, 255, int(14 * a)))
                put_text(d, (x0 + 46, y), str(PLAYERS[pid][1]), font(BCB, 28), (170, 175, 195, int(255 * a)), 'rm')
                put_text(d, (x0 + 62, y), nm.upper(), font(BCB, 34), WHITE + (int(255 * a),), 'lm')
                for c, val in enumerate(v):
                    hi = c in (1, 2) and val
                    put_text(d, (x0 + 330 + c * 72, y), str(val), font(ANTON if hi else BCB, 34 if hi else 30), (GOLD if hi else WHITE) + (int(255 * a),), 'mm')
        put_text(d, (920, 805), 'PLAYER DATA: FOOTBALLFANCAST', font(BCB, 24), (170, 175, 195, int(255 * a)), 'mm')
        paste(img, lay, 40, 130)

    def draw(img, st, o):
        for i, (ts, pid, stats) in enumerate(cards):
            card(img, st, i, ts, pid, stats)
        if st < 4.7:
            a = A(st, 0.2, 4.7)
            if a > 0:
                put_text(ImageDraw.Draw(img), (960, 520), 'THE PLAYER NUMBERS', font(ANTON, 110), WHITE + (int(255 * a),), 'mm', 5, (0, 0, 0))
        table(img, st)
    sc.addh(type='custom', t0=-1, t1=80, fn=draw)
    return sc


# ------------------------------------------------------------------------------------------ N8 quotes
def n8():
    sc = mk('n8_quotes', voice_at=0.8, tail=1.8, title='WHAT THEY SAID', sub='MIKEL ARTETA  ·  POST-MATCH')
    stadium_bg(sc, spin=-1)
    sc.dim.append((-1, 40, 150))
    Q = [(4.0, 11.0, 'TWO DIFFERENT HALVES.', None), (6.1, 11.0, 'IN THE FIRST HALF WE WERE ABSOLUTELY BRILLIANT.', None),
         (11.1, 16.6, 'IT CREATED UNNECESSARY NERVES AROUND THE STADIUM.', None), (16.7, 22.1, 'IT IS NEVER A PENALTY IN THIS LEAGUE.', (219, 0, 7)),
         (22.2, 30, 'LAST YEAR WE LOST THIS GAME, SO WE NEED TO BE HAPPY.', None)]

    def wrap(text, f, maxw):
        out, cur = [], ''
        for w in text.split():
            t = (cur + ' ' + w).strip()
            if f.getlength(t) > maxw and cur:
                out.append(cur); cur = w
            else:
                cur = t
        return out + [cur]

    def draw(img, st, o):
        a = A(st, 1.5, 30)
        if a <= 0: return
        k = ease((st - 1.5) / 0.5)
        ph = photo('Mikel_Arteta', 520, 680, None, HOME_COL, 'MA')
        paste(img, ph, 110 - (1 - k) * 80, 150, a)
        d = ImageDraw.Draw(img)
        put_text(d, (130, 800), 'MIKEL ARTETA', font(ANTON, 52), WHITE + (int(255 * a),), 'lm', 3, (0, 0, 0))
        put_text(d, (130, 850), 'ARSENAL MANAGER  ·  TO SKY SPORTS', font(BCB, 30), (200, 205, 215, int(255 * a)), 'lm', 2, (0, 0, 0))
        for i, (t0, t1, q, hl) in enumerate(Q):
            if not (t0 <= st <= t1): continue
            # stack the first two quotes
            qa = A(st, t0, t1, 0.3, 0.3)
            f = font(ANTON, 76)
            lines = wrap(q, f, 1060)
            y0 = 230 if i != 1 else 230 + 120
            lay = Image.new('RGBA', (1180, 120 + 92 * len(lines)), (0, 0, 0, 0))
            dd = ImageDraw.Draw(lay)
            if hl:
                dd.rounded_rectangle([0, 10, 1180, lay.height - 10], radius=18, fill=hl + (int(200 * qa),))
            put_text(dd, (30, 60), '"', font(ANTON, 150), GOLD + (int(255 * qa),), 'lm')
            nchar = int(len(q) * min(1, (st - t0) / 1.1))
            shown = 0
            for j, ln in enumerate(lines):
                part = ln[:max(0, nchar - shown)]
                shown += len(ln) + 1
                put_text(dd, (100, 60 + j * 92 + 20), part, f, WHITE + (int(255 * qa),), 'lm', 3, (0, 0, 0, int(200 * qa)))
            paste(img, lay, 680, y0)
    sc.addh(type='custom', t0=-1, t1=40, fn=draw)
    return sc


# ------------------------------------------------------------------------------------------ N7 lessons
def n7():
    sc = mk('n7_lessons', voice_at=0.8, tail=2.0, title='WHAT POCHETTINO MUST FIX', col=AWAY_COL)
    ars = dict(ARS_KO); mun = dict(MUN_KO)
    ars.update({'rice': (46, 36), 'hincapie': (58, 8), 'white': (60, 60), 'tzolis': (74, 14), 'havertz': (78, 32), 'odegaard': (70, 40), 'madueke': (80, 56), 'guimaraes': (50, 28)})
    mun.update({'mbeumo': (70, 17), 'fernandes': (62, 32), 'rashford': (64, 40), 'mainoo': (72, 30), 'santos': (73, 39), 'mount': (72, 52),
                'mazraoui': (86, 17), 'maguire': (87, 28), 'shaw': (87, 40), 'dalot': (86, 51)})
    idle_team(sc, ars, -1, 3.2, 0.3, 7); idle_team(sc, mun, -1, 3.2, 0.3, 8)
    # lesson 1: Hincapie bombs on, Mbeumo should follow
    sc.move('hincapie', (3.6, 58, 8), (6.8, 84, 9), (30, 84, 9))
    sc.move('mbeumo', (4.6, 70, 17), (6.8, 74, 15), (30, 74, 15))
    for pid, (x, y) in list(ars.items()) + list(mun.items()):
        if pid not in ('hincapie', 'mbeumo'):
            sc.move(pid, (3.6, *sc.ppos(pid, 3.2)), (30, x + 0.5, y))
    sc.ball.append(dict(k='hold', t0=-1, t1=30, pid='rice'))
    sc.score = (3, 2); sc.minute = 'FT'
    sc.labels = 'all'
    sc.cam = [(-1, 66, 34, 70, 46, 44, -4), (3.4, 70, 26, 56, 34, 42, -4), (7.7, 70, 26, 56, 34, 42, -2), (8.6, 82, 34, 52, 32, 42, 6),
              (13.4, 82, 34, 52, 32, 42, 6), (14.4, 54, 36, 50, 30, 42, -4), (20.8, 54, 36, 50, 30, 42, -2), (22, 66, 34, 72, 48, 44, 0)]
    # 1
    sc.add(type='arrow', t0=3.6, t1=8.0, a=(58, 8), b=(86, 9), col=CYAN, dashed=True, grow=1.5)
    sc.add(type='arrow', t0=5.0, t1=8.0, a=(70, 17), b=(84, 12), col=RED, grow=1.0)
    sc.add(type='ring', t0=4.4, t1=8.0, p='mbeumo', col=RED)
    sc.add(type='pulse_tag', t0=5.4, t1=8.0, p='mbeumo', z=3.8, text='TRACK THE RUN', bg=(219, 0, 7), fg=WHITE)
    sc.highlights += [(3.4, 8, 'hincapie'), (3.4, 8, 'mbeumo')]
    # 2
    for p in ('mazraoui', 'maguire', 'shaw', 'dalot'):
        sc.add(type='eye', t0=8.6, t1=11.0, p=p)
    sc.add(type='zone', t0=10.6, t1=13.8, poly=[(92, 38), (104, 38), (104, 52), (92, 52)], col=CYAN, fill=60, pulse=True)
    sc.add(type='pulse_tag', t0=11.0, t1=13.6, p=(98, 45), z=1, text='CHECK YOUR SHOULDER', bg=(0, 200, 255))
    sc.add(type='line', t0=8.8, t1=13.6, pts=['mazraoui', 'maguire', 'shaw', 'dalot'], col=RED)
    # 3
    sc.add(type='circle', t0=14.2, t1=21.0, p='rice', r=8, col=GREEN, fill=40)
    sc.add(type='arrow', t0=15.6, t1=21.0, a=(61, 32), b=(48.5, 35.5), col=RED, grow=0.8)
    sc.add(type='pulse_tag', t0=16.0, t1=21.0, p='fernandes', z=3.8, text='STEP OUT & PRESS', bg=(219, 0, 7), fg=WHITE)
    sc.add(type='pulse_tag', t0=17.6, t1=21.0, p='rice', z=3.8, text='ALL THE TIME IN THE WORLD', bg=(60, 240, 120))
    sc.highlights += [(14.2, 21, 'rice'), (15.6, 21, 'fernandes')]
    LS = [(3.3, '1', 'WINGERS TRACK THE FULL-BACKS'), (7.7, '2', 'CHECK SHOULDERS, NOT JUST THE BALL'), (13.7, '3', 'PRESS THE DEEP PLAYMAKER')]

    def draw(img, st, o):
        cur = max([i for i, (ts, *_r) in enumerate(LS) if st >= ts] or [-1])
        if cur < 0:
            a0 = A(st, 0.0, 3.4, 0.3, 0.25)
            if a0 > 0:
                dd = ImageDraw.Draw(img)
                for j in range(3):
                    kk = ease((st - 0.4 - j * 0.25) / 0.3)
                    x = W / 2 - 250 + j * 250
                    dd.rounded_rectangle([x - 80, 380, x + 80, 540], radius=24, fill=(219, 0, 7, int(235 * a0 * kk)))
                    put_text(dd, (x, 460), str(j + 1), font(ANTON, 120), WHITE + (int(255 * a0 * kk),), 'mm')
                put_text(dd, (W / 2, 640), 'THREE THINGS TO FIX', font(ANTON, 70), WHITE + (int(255 * a0),), 'mm', 4, (0, 0, 0))
            return
        summary = st >= 21.0
        a = A(st, 3.3, 40)
        if not summary:
            ts, n, txt = LS[cur]
            k = ease((st - ts) / 0.4)
            lay, d = panel(980, 110, a, col=(12, 14, 24), outline=(219, 0, 7))
            d.rounded_rectangle([0, 0, 110, 109], radius=22, fill=(219, 0, 7, int(250 * a)))
            put_text(d, (55, 56), n, font(ANTON, 80), WHITE + (int(255 * a),), 'mm')
            put_text(d, (140, 56), txt, font(ANTON, 50), WHITE + (int(255 * a * k),), 'lm')
            paste(img, lay, W / 2 - 490, 820 - (1 - k) * 30)
        else:
            k = ease((st - 21.0) / 0.5)
            lay, d = panel(1100, 470, a, outline=(219, 0, 7))
            put_text(d, (550, 60), 'THE THREE FIXES', font(ANTON, 62), WHITE + (int(255 * a),), 'mm')
            for i, (ts, n, txt) in enumerate(LS):
                kk = ease((st - 21.0 - i * 0.3) / 0.35)
                y = 140 + i * 100
                d.rounded_rectangle([40, y, 130, y + 80], radius=16, fill=(219, 0, 7, int(250 * a * kk)))
                put_text(d, (85, y + 40), n, font(ANTON, 56), WHITE + (int(255 * a * kk),), 'mm')
                put_text(d, (160, y + 40), txt, font(ANTON, 46), WHITE + (int(255 * a * kk),), 'lm')
            if st >= 22.6:
                kk = ease((st - 22.6) / 0.4)
                put_text(d, (550, 445), '+ FERNANDES & RASHFORD = QUALITY TO CLIMB OUT', font(BCB, 34), GOLD + (int(255 * a * kk),), 'mm')
            sc_dim = Image.new('RGBA', (W, H), (0, 0, 0, int(110 * a * k)))
            img.alpha_composite(sc_dim)
            paste(img, lay, W / 2 - 550, 230 + (1 - k) * 40)
    sc.addh(type='custom', t0=-1, t1=40, fn=draw)
    return sc


# ------------------------------------------------------------------------------------------ X1 goal 2, rewound and corrected
def x1():
    def fix(f):
        f.hold(4.4, 6.2, 'white')
        f.kick(6.2, 8.4, 'white', (98.6, 30.6), 3.8, 0, 2.0)
        f.kick(8.4, 9.9, (98.6, 30.6), (80, 14), 3.0, 2.0, 0)
        f.pose(6.1, 6.35, 'white', 'kick')
        f.pose(8.2, 8.6, 'mazraoui', 'jump', 0, 0.45)
        f.P('mazraoui', (6.4, 94.6, 25.6), (8.3, 98.2, 30.2), (9.4, 98.0, 30.0))
        f.P('hincapie', (7.0, 93.4, 23.0), (8.5, 96.6, 28.4), (9.4, 97.0, 28.8))

    sc = rewind('x1_rewind', S.s05, play=5.2, at=4.4, until=9.6, end=9.7, speed=1.0, sub="GOAL 2  ·  32'", fix=fix, tail=1.8,
                times=lambda sc: (0.0, cue(sc, 'So go back'), cue(sc, 'Here is the moment'), cue(sc, 'He sees the runner')),
                cam=[(-0.5, 91, 36, 48, 26, 40, 0), (5.0, 95, 32, 42, 22, 38, 4), (8.0, 91, 22, 40, 22, 36, 4), (16.0, 91, 21, 38, 21, 36, 4), (21.0, 95, 28, 36, 19, 36, 6)])
    look = cue(sc, 'looks at the ball')
    sc.add(type='eye', t0=look, t1=sc.t_alt, p='mazraoui')
    sc.add(type='ring', t0=cue(sc, 'never checks'), t1=sc.t_alt, p='hincapie', col=RED)
    sc.add(type='tag', t0=cue(sc, 'never checks'), t1=sc.t_alt, p='hincapie', text='UNSEEN', bg=(219, 0, 7), fg=WHITE, z=3.8)
    glance = cue(sc, 'One glance')
    sc.add(type='arrow', t0=glance, t1=sc.t_alt, a='mazraoui', b='hincapie', col=GREEN, grow=0.5)
    sc.addh(type='callout', t0=glance + 0.2, t1=sc.t_alt, text='ONE LOOK OVER THE SHOULDER', y=820, size=48, bg=(60, 240, 120))
    sc.addh(type='callout', t0=cue(sc, 'Same cross'), t1=60, text='SAME CROSS. NO GOAL.', y=820, size=54, bg=(60, 240, 120))
    return sc


# ------------------------------------------------------------------------------------------ X2 shot map and xG timeline
def x2():
    sc = mk('x2_shots', tail=1.8, title='THE SHOT MAP', sub='WHO DESERVED TO WIN?')
    c = lambda words, n=1: cue(sc, words, n)
    six, rash, end = c('Fernandes from six'), c('Rashford'), c('By the end')
    shot_map(sc, 0.0, sc.duration, clock=[(c('Follow'), 0), (c('Look how small'), 45), (c('Then came') - 0.2, 45), (c('the penalty'), 45.4), (c('Havertz') - 0.2, 45.4), (c('Havertz') + 0.4, 49),
                                          (six - 0.3, 49), (six + 0.3, 52), (rash - 0.2, 52), (rash + 0.8, 69), (end - 1.0, 69), (end + 0.6, 91)],
             focus=[(c('Look how small'), c('Then came') - 0.2, 9, 'SMALL DOT, SMALL CHANCE'), (c('the penalty') + 0.2, c('Havertz') - 0.3, 15, 'PENALTY'), (c('Havertz') + 0.5, c('After that'), 16, "ARSENAL'S BIG CHANCE"),
                    (six + 0.4, rash - 0.2, 17, 'FROM SIX YARDS'), (rash + 0.9, end - 0.2, 21, 'STRAIGHT AT RAYA')])
    if not VERT:   # the headline already says it in the Short
        sc.addh(type='callout', t0=c('They won the chances'), t1=c('Three goals') - 0.1, text='UNITED WON THE CHANCES. ARSENAL WON THE MATCH.', y=108, size=46, bg=(255, 214, 0))
        sc.addh(type='callout', t0=c('Three goals'), t1=60, text='THREE GOALS FROM CHANCES WORTH ABOUT ONE', y=108, size=46, bg=(255, 214, 0))
    sc.score = (3, 2); sc.minute = 'FT'
    return sc


# ------------------------------------------------------------------------------------------ X3 how United changed shape
def x3():
    sc = mk('x3_shapes', tail=1.8, title="UNITED'S SHAPES", sub='FOUR SHAPES, ONE MATCH', col=AWAY_COL)
    c = lambda words, n=1: cue(sc, words, n)
    start = ['lammens', 'mazraoui', 'maguire', 'shaw', 'dalot', 'mainoo', 'santos', 'mbeumo', 'fernandes', 'mount', 'rashford']
    without = ['lammens', 'mazraoui', 'maguire', 'shaw', 'dalot', 'mbeumo', 'mainoo', 'santos', 'mount', 'fernandes', 'rashford']
    second = ['lammens', 'mazraoui', 'maguire', 'shaw', 'dalot', 'mainoo', 'santos', 'dorgu', 'mbeumo', 'fernandes', 'rashford']
    late = ['lammens', 'dalot', 'maguire', 'shaw', 'dorgu', 'tielemans', 'fernandes', 'lacey', 'cunha', 'zirkzee', 'rashford']
    shape_change(sc, 'away', [
        dict(t=0, shape='4-2-3-1', ids=start, label='WITH THE BALL', note='FERNANDES BEHIND RASHFORD', line=27, depth=30),
        dict(t=c('Lose the ball'), shape='4-4-2', ids=without, label='WITHOUT THE BALL', note='FERNANDES STEPS UP', line=20, depth=26, width=44),
        dict(t=c('Mount goes off'), shape='3-4-2-1', ids=second, label='FROM HALF-TIME', note='DORGU ON FOR MOUNT', line=25, depth=31, width=54, arrows=['fernandes']),
        dict(t=c('Cunha and Zirkzee'), shape='4-2-4', ids=late, label='THE LAST MINUTES', note='FOUR ATTACKERS, ALL IN', line=29, depth=25, width=42),
    ], until=sc.duration)
    sc.hold(-1, c('Lose the ball'), 'fernandes')
    sc.kick(c('Lose the ball'), c('Lose the ball') + 0.6, 'fernandes', (38, 34))
    sc.cam = [(-0.5, 74, 38, 72, 56, 42, -4), (38, 74, 38, 72, 56, 42, 4)]
    sc.minute = "1'"; sc.minute_changes = [(c('At half-time'), "46'"), (c('Then the last'), "89'")]
    sc.score = (0, 0); sc.scorebug = False
    return sc


# The first goal comes after the line-ups and three names to watch, inside the first minute and a half; the background waits until two goals
# have made it matter, and the managers get the half-time break. Never more than two sections in a row without the pitch.
LONG = [S.s01, S.s02, n4, S.s03, S.s04, S.s05, x1, n1, n2, S.s06, n3, S.s07, S.s08, n5, x2, n9, x3, n6, n8, n7, S.s11]
