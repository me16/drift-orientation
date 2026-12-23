"""BVH reader and retargeter: CMU motion capture -> MPFB game_engine rig."""
import numpy as np, math
import os; DB = os.environ.get('LOWDOCK_WORK', os.path.dirname(os.path.abspath(__file__))+'/work')+'/dl/bvh/'
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)      # y-up, facing +z  ->  z-up, facing -y
class Bvh:
    cache = {}
    def __new__(cls, n):
        if n in cls.cache: return cls.cache[n]
        s = super().__new__(cls); cls.cache[n] = s; s.load(n); return s
    def load(s, n):
        L = open(DB+n+'.bvh').read().split('\n'); s.names, s.par, s.off, s.ch = [], [], [], []; st = []; end = False; i = 0; tail = {}
        while not L[i].startswith('MOTION'):
            w = L[i].split()
            if w and w[0] in ('ROOT', 'JOINT'): s.names.append(w[1]); s.par.append(st[-1] if st else -1); st.append(len(s.names)-1); end = False
            elif w and w[0] == 'End': end = True; st.append(st[-1])
            elif w and w[0] == 'OFFSET':
                o = np.array([float(x) for x in w[1:4]])
                if end: tail[st[-1]] = o
                else: s.off.append(o)
            elif w and w[0] == 'CHANNELS': s.ch.append(w[2:])
            elif w and w[0] == '}': st.pop(); end = False
            i += 1
        D = np.array([[float(x) for x in l.split()] for l in L[i+3:] if l.strip()]); F = len(D); J = len(s.names); R = np.zeros((F, J, 3, 3)); P = np.zeros((F, J, 3)); k = 0
        s.off = np.array(s.off)
        def rot(ax, a):
            c, n_ = np.cos(a), np.sin(a); m = np.zeros((len(a), 3, 3)); m[:] = np.eye(3); i, j = {'X': (1, 2), 'Y': (2, 0), 'Z': (0, 1)}[ax]; m[:, i, i] = c; m[:, j, j] = c; m[:, i, j] = -n_; m[:, j, i] = n_; return m
        for j in range(J):
            r = np.tile(np.eye(3), (F, 1, 1)); t = np.tile(s.off[j], (F, 1))
            for c in s.ch[j]:
                v = D[:, k]; k += 1
                if c.endswith('position'): t[:, 'XYZ'.index(c[0])] = v if s.par[j] < 0 else t[:, 'XYZ'.index(c[0])]
                else: r = r @ rot(c[0], np.radians(v))
            p = s.par[j]
            if p < 0: R[:, j] = r; P[:, j] = t
            else: R[:, j] = R[:, p] @ r; P[:, j] = P[:, p]+np.einsum('fij,j->fi', R[:, p], s.off[j]) if s.ch[j][0].endswith('rotation') else P[:, p]
        s.R = C @ R @ C.T; s.P = P @ C.T; s.F = F; s.ix = {n_: i for i, n_ in enumerate(s.names)}; s.P0 = np.zeros((J, 3))
        for j in range(J): s.P0[j] = (s.P0[s.par[j]] if s.par[j] >= 0 else 0)+(s.off[j] if s.par[j] >= 0 else 0)
        s.P0 = s.P0 @ C.T; s.tail = tail; I = s.ix
        s.leg = np.linalg.norm(s.P0[I['LeftLeg']]-s.P0[I['LeftUpLeg']])+np.linalg.norm(s.P0[I['LeftFoot']]-s.P0[I['LeftLeg']])
        s.floor = np.percentile(np.minimum(s.P[:, I['LeftFoot'], 2], s.P[:, I['RightFoot'], 2]), 4)
if __name__ == '__main__':
    import sys; from PIL import Image, ImageDraw
    N = 16; W = 118; Hh = 128; clips = sys.argv[2:]; im = Image.new('RGB', (N*W+70, len(clips)*Hh), 'white'); d = ImageDraw.Draw(im)
    for r, c in enumerate(clips):
        n, *rg = c.split(':'); b = Bvh(n); a, e = (int(x) for x in rg[0].split('-')) if rg else (0, b.F-1); d.text((2, r*Hh+4), f'{n}\n{b.F}f\n{b.F/120:.1f}s', fill='black')
        # view from the actor's right-front, turning with the clip's first heading
        f0 = b.R[a, b.ix['Hips']] @ np.array([0, -1., 0]); yaw = math.atan2(f0[0], -f0[1]); va = yaw+math.radians(60); rx = np.array([math.cos(va), math.sin(va), 0])
        for i in range(N):
            f = int(a+(e-a)*i/(N-1)); P = b.P[f]; h = P[0]; k = 98/(b.leg*2.15); x0 = 70+i*W+W/2; y0 = r*Hh+Hh-10
            q = lambda j: (x0+float((P[j]-h) @ rx)*k, y0-float(P[j][2]-b.floor)*k)
            for j in range(1, len(b.names)):
                col = (200, 40, 40) if 'Right' in b.names[j] or b.names[j][0] == 'R' and b.names[j][1].isupper() else (30, 60, 200) if 'Left' in b.names[j] or b.names[j][0] == 'L' and b.names[j][1].isupper() else (0, 0, 0); d.line([q(b.par[j]), q(j)], fill=col, width=3)
            x, y = q(b.ix['Head']); d.ellipse([x-6, y-12, x+6, y], outline='black', width=2); d.line([(x0-W/2, y0), (x0+W/2, y0)], fill=(180, 180, 180)); d.text((x0-20, r*Hh+2), str(f), fill=(110, 110, 110))
    im.save(sys.argv[1])
