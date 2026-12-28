"""The human body the players are made of: MakeHuman's base body (CC0), cut down to what football needs and packed in people.npz.

    python body.py <makehuman>/makehuman/data        makes people.npz again, needed only to add shapes to SHAPES
"""
import json, os, pathlib, sys
import numpy as np

HERE = pathlib.Path(__file__).parent; SPINE = ['root', 'spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01', 'head']
FACES = ['head/head-oval', 'head/head-square', 'head/head-fat-decr', 'nose/nose-scale-horiz-incr', 'nose/nose-hump-incr', 'nose/nose-scale-vert-incr', 'nose/nose-point-down', 'chin/chin-width-incr', 'chin/chin-prominent-incr', 'chin/chin-height-incr',
         'mouth/mouth-scale-horiz-incr', 'eyebrows/eyebrows-trans-down', 'forehead/forehead-trans-backward']
SHAPES = ['macrodetails/universal-male-young-maxmuscle-averageweight', 'macrodetails/universal-male-young-averagemuscle-averageweight', 'macrodetails/universal-male-young-averagemuscle-minweight', 'macrodetails/caucasian-male-young',
          'macrodetails/african-male-young', 'macrodetails/asian-male-young', 'expression/units/caucasian/mouth-protusion'] + FACES
KEEP = ['body', 'helper-tights', 'helper-l-eye', 'helper-r-eye', 'helper-l-eyelashes-1', 'helper-l-eyelashes-2', 'helper-r-eyelashes-1', 'helper-r-eyelashes-2', 'helper-upper-teeth', 'helper-lower-teeth']


def bone_of(name):
    """The full skeleton has 163 bones. This keeps the ones that a picture can show."""
    side = name[-2:] if name[-2:] in ('.L', '.R') else ''; n = name[:-2] if side else name
    if n in SPINE: return n
    if n.startswith('neck'): return 'neck01'
    if n.startswith('pelvis'): return 'root'
    if n == 'breast': return 'spine02'
    for a, b in (('clavicle', 'clavicle'), ('shoulder', 'clavicle'), ('upperarm', 'upperarm'), ('lowerarm', 'lowerarm'), ('wrist', 'wrist'), ('metacarpal', 'wrist'), ('upperleg', 'upperleg'), ('lowerleg', 'lowerleg'), ('foot', 'foot'), ('toe', 'foot')):
        if n.startswith(a): return b + side
    return n + side if n.startswith('finger') else 'head'


def pack(data, out):
    data = pathlib.Path(data); v, vt, faces, g = [], [], {}, None
    for l in open(data / '3dobjs/base.obj'):
        p = l.split()
        if not p: continue
        if p[0] == 'v': v.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': vt.append([float(x) for x in p[1:3]])
        elif p[0] == 'g': g = p[1]
        elif p[0] == 'f': faces.setdefault(g, []).append([tuple(int(x) - 1 for x in q.split('/')[:2]) for q in p[1:]])
    D = dict(V=np.array(v, 'f4'), VT=np.array(vt, 'f4'))
    for k in KEEP:
        if k in faces: D['F_' + k] = np.array([[*q, *([(-1, -1)] * (4 - len(q)))] for q in faces[k]], 'i4')
    rig = json.loads((data / 'rigs/default.mhskel').read_text()); W = json.loads((data / 'rigs/default_weights.mhw').read_text())['weights']
    D['rig'] = np.array(json.dumps(dict(joints=rig['joints'], bones={k: {q: b[q] for q in ('head', 'tail', 'parent')} for k, b in rig['bones'].items()}), separators=(',', ':')))
    names = sorted({bone_of(b) for b in W}); M = np.zeros((len(v), len(names)))
    for b, pairs in W.items():
        for i, w in pairs: M[i, names.index(bone_of(b))] += w
    r, c = np.nonzero(M); D.update(W_names=np.array(names), W_r=r.astype('i4'), W_c=c.astype('i2'), W_w=M[r, c].astype('f4'))
    for s in SHAPES:
        q = [l.split() for l in open(data / 'targets' / (s + '.target')) if l.strip() and l[0] != '#']; q = [p for p in q if len(p) == 4]; D['I_' + s] = np.array([int(p[0]) for p in q], 'i4'); D['D_' + s] = np.array([[float(x) for x in p[1:]] for p in q], 'f4').reshape(-1, 3)
    np.savez_compressed(out, **D); print(os.path.getsize(out) // 1024, 'KB')


_Z = {}
def _z():
    if not _Z: _Z.update(np.load(HERE / 'people.npz'))
    return _Z


def base():
    z = _z(); return z['V'].astype(float), z['VT'].astype(float), {k[2:]: [[tuple(int(x) for x in q) for q in f if q[0] >= 0] for f in z[k]] for k in z if k.startswith('F_')}


def target(path):
    z = _z(); out = np.zeros((len(z['V']), 3)); out[z['I_' + path]] = z['D_' + path]; return out


def skeleton(): return json.loads(str(_z()['rig']))


def weights(names):
    z = _z(); W = np.zeros((len(z['V']), len(names))); W[z['W_r'], [names.index(str(z['W_names'][c])) for c in z['W_c']]] = z['W_w']; return W


if __name__ == '__main__': pack(sys.argv[1], HERE / 'people.npz')
