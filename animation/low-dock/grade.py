"""Finishing: linear EXR + depth -> neon-lit air, bloom, anamorphic streaks, halation, lens, film grade, grain."""
import numpy as np, cv2, OpenEXR, sys, os
MISTD = 300.
def load(p):
    with OpenEXR.File(p, separate_channels=True) as f:
        ch = {}
        for part in f.parts: ch.update({k: v.pixels for k, v in part.channels.items()})
    g = lambda s: next((v for k, v in ch.items() if k.endswith(s)), None); rgb = np.stack([g('Combined.'+c) for c in 'RGB'], -1).astype(np.float32); m = g('Mist.Z'); m = g('Mist.V') if m is None else m; m = g('Mist.X') if m is None else m
    return np.nan_to_num(rgb), m.astype(np.float32)*MISTD
def blur(a, s):
    """wide gaussian through a pyramid"""
    k = max(1, int(s/4)); h, w = a.shape[:2]
    if k == 1: return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REFLECT)
    b = cv2.resize(a, (max(8, w//k), max(8, h//k)), interpolation=cv2.INTER_AREA); b = cv2.GaussianBlur(b, (0, 0), s/k, borderType=cv2.BORDER_REFLECT); return cv2.resize(b, (w, h), interpolation=cv2.INTER_CUBIC)
def curve(x):     # filmic: deep toe, long shoulder
    a, b, c, d, e = 2.51, .03, 2.43, .59, .14; return np.clip((x*(a*x+b))/(x*(c*x+d)+e), 0, 1)
_N = {}
def drift(W, H, f):
    """slow banks of mist, two octaves sliding past each other"""
    if not _N:
        r = np.random.default_rng(5)
        for k, n in ((0, 9), (1, 23)): a = r.random((n, n*2)).astype(np.float32); a = np.tile(a, (1, 2)); _N[k] = (cv2.resize(np.pad(a, ((2, 2), (0, 0)), 'wrap'), (4096, 1024), interpolation=cv2.INTER_CUBIC), 2048)
    o = 0
    for k, sp, w in ((0, 1.6, .62), (1, -2.6, .38)): a, p = _N[k]; M_ = np.float32([[W/1700, 0, -((f*sp) % p)*W/1700], [0, H/760, -100*H/760]]); o = o+w*cv2.warpAffine(a, M_, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return np.clip((o-.5)*1.7+.5, 0, 1)
def rainfall(W, H, dep, f, slow=1.):
    """streaks on four depth planes, hidden by whatever stands in front of them; they pick up the light behind"""
    out = np.zeros((H, W), np.float32); u = W/1920
    for i, (d, n, ln, th, a) in enumerate(((1.6, 26, 330, 3.4, .30), (4., 150, 150, 1.5, .55), (9., 420, 74, 1.05, .55), (18., 800, 40, .8, .5))):
        r = np.random.default_rng(100+i); X, Y, S, B = r.random(n), r.random(n), r.uniform(.8, 1.25, n), r.uniform(.3, 1., n); L = ln*u*(.35+.65*slow); im = np.zeros((H, W), np.float32); span = H+2*L; per = ln*u*2.1*slow
        for x, y, s, b, j in zip(X, Y, S, B, range(n)):
            q = y*span+f*per*s; k = int(q//span); yy = q % span-L; xx = ((x+k*.618+j*.13) % 1.06-.03)*W; l = L*s; cv2.line(im, (int(xx*16), int((yy-l)*16)), (int((xx-l*.075)*16), int(yy*16)), float(b), max(1, round(th*u)), cv2.LINE_AA, 4)
        if i == 0: im = cv2.GaussianBlur(im, (0, 0), 2.6*u)
        elif th*u < 1: im *= th*u
        out += im*a*(dep > d)
    return out
def finish(rgb, dep, f=0, expo=1., fog=.012, fogc=(.010, .022, .050), airglow=.55, bloom=.16, streak=.034, grain=.014, ca=.0011, vig=.42, teal=1., sat=1.12, rain=1., slow=1., mist=.7):
    H, W = rgb.shape[:2]; u = W/1920; x = np.minimum(rgb, 60.)*expo; L = x@np.array([.25, .6, .15], np.float32)
    # air: near-black haze that takes the colour of whatever light is close to it on screen
    t = np.exp(-np.clip(dep-2., 0, 48)*fog*(1-mist+2*mist*drift(W, H, f*slow)))[..., None]; g = np.minimum(x, 9.); air = blur(g, 46*u)*.55+blur(g, 130*u)*.45; x = x*t+(np.array(fogc, np.float32)+air*airglow)*(1-t)
    if rain: x = x+rainfall(W, H, dep, f, slow)[..., None]*rain*(np.minimum(air, 1.6)*np.array([.75, .95, 1.1], np.float32)+.012)
    hot = np.maximum(x-.9, 0); hot = hot/(1+hot*.045)
    bl = blur(hot, 3.2*u)*.36+blur(hot, 11*u)*.28+blur(hot, 38*u)*.22+blur(hot, 120*u)*.2; x = x+bl*bloom*2.4
    red = blur(np.maximum(x[..., :1]-.8, 0), 7*u); x[..., 0] += (red if red.ndim == 2 else red[..., 0])*.10
    if streak:
        s = np.maximum(x-5., 0).max(-1); s = np.minimum(s, 30.); k = max(1, int(6*u)); sm = cv2.resize(s, (W//2, H), interpolation=cv2.INTER_AREA); st = cv2.GaussianBlur(sm, (0, 0), sigmaX=95*u, sigmaY=.9*u)*.65+cv2.GaussianBlur(sm, (0, 0), sigmaX=22*u, sigmaY=.8*u)*.35; st = cv2.resize(st, (W, H)); st = st/(1+cv2.GaussianBlur(st, (0, 0), 16*u)/1.1); x = x+st[..., None]*np.array([.22, .5, 1.], np.float32)*streak*6
    if ca:                                                                                     # lens: colour fringing toward the edges
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); cx, cy = W/2, H/2
        for c, k in ((0, 1-ca), (2, 1+ca)): x[..., c] = cv2.remap(x[..., c], cx+(xx-cx)*k, cy+(yy-cy)*k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    r2 = ((np.arange(W)-W/2)/(W/2))**2; q2 = ((np.arange(H)-H/2)/(W/2))**2; x *= (1/(1+vig*(r2[None]+q2[:, None]*1.6))**1.6)[..., None]
    x = np.maximum(x*1.05-.0012, 0); l = (x@np.array([.25, .6, .15], np.float32))[..., None]; x = np.maximum(l+(x-l)*sat, 0)
    M = np.array([[.90, .07, .03], [.05, .90, .05], [.02, .08, .90]], np.float32); y = curve((x@M.T)*.82)**(1/2.2)      # a little channel crosstalk so hot neon goes white in the core
    y = np.clip(y, 0, 1); y = y+(y*y*(3-2*y)-y)*.38
    l = (y@np.array([.3, .59, .11], np.float32))[..., None]; sh = (1-l)**3*.028*teal; y = y+sh*np.array([-.6, .15, .9], np.float32)*np.minimum(l*12, 1); hi = np.clip(l-.55, 0, 1)*.07; y = y+hi*np.array([.8, .25, -.6], np.float32)
    if grain: gn = np.random.default_rng(f+1); n = cv2.GaussianBlur(gn.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .75*max(u, .6)); y = y+n[..., None]*grain*(1.15-l)*1.3
    return np.clip(y, 0, 1)
def save(y, p): cv2.imwrite(p, (y[..., ::-1]*255+.5).astype(np.uint8))
if __name__ == '__main__':
    out = sys.argv[1]; L = [finish(*load(p)) for p in sys.argv[2:]]
    if len(L) == 1: save(L[0], out)
    else: n = 2; h, w = L[0].shape[:2]; o = np.zeros((h*((len(L)+1)//2), w*n, 3), np.float32); [o.__setitem__((slice(i//n*h, i//n*h+h), slice(i%n*w, i%n*w+w)), a) for i, a in enumerate(L)]; save(o, out)
