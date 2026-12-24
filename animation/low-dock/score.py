"""The trailer's score and sound effects, synthesized.  score.py out.wav  (reads finish.EDIT and ex3/ev_*.json)"""
import sys, json, os, glob
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR = 48000; FPS = 24; rng = np.random.default_rng(312); H = os.path.dirname(os.path.abspath(__file__)); EV = sys.argv[2] if len(sys.argv) > 2 else H+'/frames'
sys.argv = sys.argv[:2]; EDIT = [('advice', 60), ('c1', 96), ('c2', 24), ('c3', 72), ('c4', 36), ('c5', 48), ('c6', 36), ('black', 12), ('c7', 24), ('c8', 48), ('c9', 48), ('c10', 48), ('c11', 24), ('c12', 36), ('c13', 60), ('c14', 84), ('title', 72), ('sting', 72)]
at = {}; q = 0
for k, n in EDIT: at[k] = q/FPS; q += n
DUR = q/FPS; N = int(DUR*SR); B = .5; t_ = lambda d: np.arange(int(d*SR))/SR
bus = {k: np.zeros((N+SR*6, 2)) for k in ('drum', 'bass', 'syn', 'fx', 'amb')}
def filt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, 'hp', fs=SR, output='sos'), x, axis=0)
    if hi: x = sosfilt(butter(o, hi, 'lp', fs=SR, output='sos'), x, axis=0)
    return x
def put(b, x, t, g=1., pan=0.):
    i = int(t*SR); x = np.atleast_2d(x.T).T if x.ndim == 1 else x; L = np.concatenate([x*np.sqrt((1-pan)/2)*1.414, x*np.sqrt((1+pan)/2)*1.414], 1) if x.shape[1] == 1 else x
    if i < 0: L = L[-i:]; i = 0
    e = min(len(bus[b]), i+len(L)); bus[b][i:e] += L[:e-i]*g
nz = lambda d: rng.standard_normal(int(d*SR)); ph = lambda f: 2*np.pi*np.cumsum(f)/SR; hz = lambda m: 440*2**((m-69)/12)
def saw(f, d, det=.006, v=5):
    t = t_(d); o = np.zeros((len(t), 2))
    for i in range(v): x = f*(1+det*(i-(v-1)/2)/v*2); s = 2*((x*t+rng.random()) % 1)-1; p = i/(v-1) if v > 1 else .5; o[:, 0] += s*(1-p); o[:, 1] += s*p
    return o/v*1.6
def sweeplp(x, f0, f1, res=.8, bl=512):
    """state-variable low-pass whose cutoff moves from f0 to f1 (arrays allowed)"""
    n = len(x); fc = np.linspace(f0, f1, n//bl+1) if np.isscalar(f0) else np.interp(np.linspace(0, 1, n//bl+1), np.linspace(0, 1, len(f0)), f0); o = np.empty_like(x); zi = None
    for j in range(n//bl+1):
        s = butter(4, min(fc[j], 18000), 'lp', fs=SR, output='sos'); a = x[j*bl:(j+1)*bl]
        if not len(a): break
        if zi is None: zi = np.zeros((s.shape[0], 2)+x.shape[1:])
        o[j*bl:(j+1)*bl], zi = sosfilt(s, a, axis=0, zi=zi)
    return o
def env(n, a, r): e = np.ones(n); a, r = int(a*SR), int(r*SR); e[:a] = np.linspace(0, 1, a); e[-r:] *= np.linspace(1, 0, r)**1.5; return e
# ---- instruments
def kick(): t = t_(.42); return np.tanh(2.2*np.sin(ph(44+150*np.exp(-t*38)))*np.exp(-t*7))*.95+.25*filt(nz(.42), 2000)*np.exp(-t*160)
def snare(): t = t_(.45); return .5*np.sin(ph(170+120*np.exp(-t*40)))*np.exp(-t*20)+.75*filt(nz(.45), 1100, 9500)*np.exp(-t*13)+.35*filt(nz(.45), 300, 2600)*np.exp(-t*24)
def hat(o=0): d = .25 if o else .06; t = t_(d); return .3*filt(nz(d), 7500)*np.exp(-t*(14 if o else 70))
def tom(f): t = t_(.5); return .9*np.tanh(1.8*np.sin(ph(f*(1+.8*np.exp(-t*22))))*np.exp(-t*7))
def braam(m, d=2.6, k=1.):
    x = sum(saw(hz(n), d, .012, 7)*g for n, g in ((m, 1), (m-12, 1.1), (m+7, .45), (m+12, .35))); t = t_(d); e = np.minimum(t/.03, 1)*np.exp(-t*1.25); x = sweeplp(x*e[:, None], np.concatenate([np.linspace(500, 3600, 20), np.geomspace(3600, 160, 120)]), 0); return np.tanh(x*2.6)*.6*k
def impact(d=3.2): t = t_(d); return 1.1*np.tanh(2.4*np.sin(ph(27+90*np.exp(-t*8)))*np.exp(-t*1.7))+1.3*filt(nz(d), 30, 700)*np.exp(-t*3.2)+.4*filt(nz(d), 1500)*np.exp(-t*12)
def riser(d):
    t = t_(d); u = t/d; x = filt(np.stack([nz(d), nz(d)], 1), 300); x = sweeplp(x, 400, 14000)*(u**2.4)[:, None]*.5; s = np.sin(ph(110*2**(u*2.6)))+.6*np.sin(ph(165*2**(u*2.6))); g = .5+.5*np.sign(np.sin(ph(4+28*u**2))); return x+(s*u**2*.17*(.4+.6*g))[:, None]
def bassn(m, d, cut): x = saw(hz(m), d, .01, 3)*.8+np.stack([np.sign(np.sin(2*np.pi*hz(m)*t_(d)))]*2, 1)*.35; e = env(len(x), .003, .04); x = sweeplp(x, cut, max(140, cut*.22), bl=256)*e[:, None]; return np.tanh(x*3.2)*.5+np.stack([np.sin(2*np.pi*hz(m-12)*t_(d))*e]*2, 1)*.34
def pad(ns, d, c0=500, c1=1400): x = sum(saw(hz(n), d, .012, 7) for n in ns)/len(ns); return sweeplp(x, c0, c1)*env(len(x), min(1., d*.3), min(1.2, d*.4))[:, None]
def pluck(m, d=.4, c=2600): x = saw(hz(m), d, .008, 3); t = t_(d); return sweeplp(x, c, 300, bl=256)*np.exp(-t*8)[:, None]
def lead(m, d): t = t_(d); v = 1+.004*np.sin(2*np.pi*5.4*t)*np.minimum(t*2, 1); f = hz(m)*v; x = sum(2*((np.cumsum(f*(1+k))/SR) % 1)-1 for k in (-.004, 0, .005)); return filt(x, 200, 3800)*env(len(t), .02, .12)*.28
# ---- effects
def shot():
    t = t_(.5); k = rng.uniform(.88, 1.12); return .6*np.tanh(2.5*np.sin(ph((95+1500*np.exp(-t*30))*k))*np.exp(-t*13))+.7*filt(nz(.5), 500, 7000)*np.exp(-t*30)+.5*np.sin(ph(48+60*np.exp(-t*20)))*np.exp(-t*9)
def hit(): t = t_(.25); f = rng.uniform(1400, 3200); return .2*np.sin(2*np.pi*f*t)*np.exp(-t*32)+.3*filt(nz(.25), 2500)*np.exp(-t*45)
def zap(): d = .8; t = t_(d); g = (rng.random(len(t)//400+1) > .3).repeat(400)[:len(t)]; return (.9*filt(nz(d), 700, 9000)*g+.5*np.sign(np.sin(2*np.pi*(95+20*g)*t)))*np.exp(-t*5)
def boom(): return impact(2.4)
def eldritch(): t = t_(1.); f = 80+620*np.exp(-t*5); return (.6*np.sin(ph(f))+.4*np.sin(ph(f*1.505+12*np.sin(t*70)))+.25*np.sin(2*np.pi*740*t+6*np.sin(t*44)))*np.exp(-t*3.8)+.35*filt(nz(1.), 300, 3000)*np.exp(-t*9)
def charge(): t = t_(.55); return .3*np.sin(ph(160+1100*(t/.55)**2))*(t/.55)**1.5*(1+.4*np.sin(t*190))
def shield(): t = t_(1.); return .5*(np.sin(ph(110+520*(1-np.exp(-t*9))))+.5*np.sin(2*np.pi*930*t))*np.exp(-t*3.5)
def clank(): t = t_(1.1); return sum(.22*np.sin(2*np.pi*f*t)*np.exp(-t*d) for f, d in ((311, 4), (523, 5), (842, 6), (1377, 9), (2210, 13)))+.4*filt(nz(1.1), 1200)*np.exp(-t*40)
def slam(): x = impact(3.4)*1.2; t = t_(3.4); return x+sum(.28*np.sin(2*np.pi*f*t)*np.exp(-t*d) for f, d in ((67, 1.6), (112, 1.8), (183, 2.4), (291, 3.5), (447, 5)))
def thud(): t = t_(.6); return .9*np.sin(ph(45+70*np.exp(-t*25)))*np.exp(-t*8)+.25*filt(nz(.6), 100, 700)*np.exp(-t*14)
def step(): t = t_(.7); return .9*filt(nz(.7), 60, 420)*np.exp(-t*20)*2+.35*filt(nz(.7), 1200, 8000)*(np.exp(-t*9)*np.minimum(t/.02, 1))
def laser(): t = t_(.5); return .16*np.sin(2*np.pi*2350*t+2*np.sin(2*np.pi*31*t))*np.exp(-t*7)
def eye(): t = t_(1.2); return .3*np.sin(ph(220+660*np.minimum(t*3, 1)))*np.exp(-t*3)+.16*np.sin(ph(1320+80*np.sin(t*40)))*np.exp(-t*4)
def ding(): t = t_(1.8); s = int(.13*SR); a = np.sin(2*np.pi*1046.5*t)*np.exp(-t*5); b = np.zeros_like(a); b[s:] = (np.sin(2*np.pi*1568*t)*np.exp(-t*3.2))[:-s]; return .4*(a+b)
def gl(d=.16): t = t_(d); return .35*np.sign(np.sin(2*np.pi*np.repeat(rng.uniform(80, 2400, len(t)//700+1), 700)[:len(t)]*t))*(np.repeat(rng.random(len(t)//350+1), 350)[:len(t)] > .4)
G = dict(shot=.42, hit=.3, boom=.75, zap=.42, eldritch=.5, charge=.5, shield=.6, clank=.5, slam=1., thud=.8, step=1.1, laser=.9, eye=.9, ding=0)
# ---- the score: D minor, 120 bpm, a bar is 2 s; the drop lands on bar 9
bars = lambda b: b*2.
DROP = at['c7']; print('drop', DROP, 'dur', DUR)
rn = np.stack([filt(nz(DUR+2), 900, 7500), filt(nz(DUR+2), 900, 7500)], 1)*.030+np.stack([filt(nz(DUR+2), 60, 300)]*2, 1)*.05; lv = np.interp(np.arange(len(rn))/SR, [0, 1.5, DROP-.5, DROP-.02, DROP+.1, at['c14'], at['title'], DUR], [0, 1, 1, .5, .45, .9, .9, .8]); put('amb', rn*lv[:, None], 0)
put('syn', pad([26, 38, 45], 8.4, 160, 700), 0., .55); put('syn', pad([50, 57, 62, 65], 5., 300, 1500), at['c1'], .30); put('syn', pad([46, 53, 58, 65], 4.2, 400, 1700), at['c1']+4.2, .30); put('syn', pad([48, 55, 60, 64], 3.6, 500, 2400), at['c3']+3., .30); put('syn', pad([50, 57, 62, 69], 3.2, 700, 4000), DROP-3.4, .28)
put('drum', impact(3.), at['c1'], .55); put('syn', braam(38, 2.8), at['c1'], .42); put('syn', braam(34, 2.6), at['c3'], .42); put('syn', braam(38, 1.8, .8), at['c4'], .32); put('syn', braam(41, 1.8, .8), at['c5'], .32); put('syn', braam(37, 1.7, .9), at['c6'], .38)
sq = [50, 57, 62, 65, 64, 62, 57, 53]; t0 = at['c3']
for i in range(int((DROP-.5-t0)/.125)): u = i*.125/(DROP-.5-t0); put('syn', pluck(sq[i % 8]+(12 if i % 16 > 11 else 0), .35, 700+4200*u), t0+i*.125, .16+.14*u, .5*np.sin(i*.8))
for i in range(int((DROP-.5-t0)/B)): put('drum', tom(52 if i % 4 else 44), t0+i*B, .30+.03*i)
for i in range(8): put('drum', tom(70+4*i), DROP-1.5+i*.125, .2+.05*i, .3*(-1)**i)
put('fx', riser(3.9), DROP-.5-3.9, .8)
rf = [26, 26, 38, 26, 26, 29, 26, 38, 26, 26, 41, 26, 24, 24, 36, 25]; ch = [0, 0, -4, -2]; dend = at['c13']+37/FPS; i = 0; hole = at['c10']
while DROP+i*.125 < dend-.06:       # the drop
    t = DROP+i*.125; bar = i//16; m = rf[i % 16]+ch[bar % 4]; br = at['c12'] <= t < at['c12']+.75
    if not br: put('bass', bassn(m, .118, 900+900*((i % 16) in (2, 6, 7, 10, 14))+500*np.sin(i*.39)), t, .62)
    if i % 4 == 0 and not br: put('drum', kick(), t, .95)
    if i % 8 == 4: put('drum', snare(), t, .62)
    if i % 2 == 1: put('drum', hat(i % 4 == 2), t, .38, .25)
    if i % 4 == 2: put('drum', hat(1), t, .42, -.2)
    if bar >= 1 and i % 16 in (0, 3, 6, 10, 12): put('syn', pluck([62, 65, 69, 72, 74][(i*3) % 5]+ch[bar % 4], .5, 5200), t, .22, .4*(-1)**i)
    i += 1
for b, m in enumerate((38, 38, 34, 36, 38)): bt = DROP+2*b; bt < dend and put('syn', braam(m, 1.9, .9), bt, .30)
for t, m, d in ((4, 74, .7), (4.75, 72, .2), (5, 69, .9), (6, 70, .7), (6.75, 69, .2), (7, 65, .9), (8, 67, .5), (8.5, 69, .5), (9, 74, 1.2)): DROP+t+d < dend+.4 and put('syn', lead(m, d), DROP+t, .42)
put('drum', impact(4.), DROP, .9); put('fx', riser(1.4), dend-1.45, .4)
T2 = at['c14']; put('syn', pad([38, 50, 57, 62, 65], 4.4, 500, 2600), T2-.6, .62); put('syn', pad([34, 46, 53, 58, 62], 2.6, 1200, 3200), T2+1.9, .5)
for j, (t, m, d) in enumerate(((0, 74, .95), (1, 77, .45), (1.5, 76, .45), (2, 74, .95), (3, 69, .7))): put('syn', lead(m, d), T2+t, .36)
for j in range(7): put('drum', kick() if j % 2 == 0 else snare()*.7, T2+j*B, .6)
for j in range(28): put('syn', pluck(sq[j % 8]+12, .3, 2600), T2+j*.125, .13, .5*np.sin(j))
T3 = at['title']; put('fx', riser(1.6)[::1], T3-1.62, .45); put('syn', braam(26, 3.6, 1.2), T3, .85); put('syn', braam(38, 3.6, 1.), T3, .55); put('drum', impact(4.5), T3, 1.1); put('syn', pad([26, 38, 50, 57], 4.6, 1800, 200), T3, .5)
for t in (T3+.02, T3+8/FPS, T3+40/FPS, T3+67/FPS, at['advice']+3/FPS, at['advice']+56/FPS, at['c4']+6/FPS, at['c5']+6/FPS, DROP-.02): put('fx', gl(), t, .30)
for j in range(22): put('fx', gl(.02), at['advice']+(6+j)/FPS, .10)
put('fx', ding(), at['sting']+5/FPS, .75); put('fx', gl(.05), at['sting']+27/FPS, .25)
for k in at:
    p = f'{EV}/ev_{k}.json'
    if os.path.exists(p):
        for f, s in json.load(open(p)):
            if f/FPS < dict(EDIT)[k]/FPS: put('fx', globals()[s](), at[k]+(f-1)/FPS, G[s], rng.uniform(-.5, .5) if s in ('shot', 'hit') else 0)
for k, a, d, n in (('c3', 4, 14, 5), ('c14', 4, 15, 5)): [put('fx', step(), at[k]+(a+j*d)/FPS, .3, .15*(-1)**j) for j in range(n)]
# ---- mix: sidechain under the kick, a long wet canyon, soft clipping
tt = np.arange(len(bus['drum']))/SR; sc = np.ones(len(tt)); e = 1-.62*np.exp(-t_(.3)*11); i = 0
while DROP+i*.5 < dend: a = int((DROP+i*.5)*SR); sc[a:a+len(e)] = np.minimum(sc[a:a+len(e)], e); i += 1
for b in ('bass', 'syn'): bus[b] *= sc[:, None]
gap = np.interp(tt, [DROP-.52, DROP-.46, DROP-.03, DROP], [1, .04, .04, 1])
for b in ('syn', 'drum', 'bass'): bus[b] *= gap[:, None]
snd = bus['fx']*.5+bus['syn']*.42+bus['drum']*.10+bus['amb']*.1; ir = np.stack([filt(nz(2.6)*np.exp(-t_(2.6)*2.6), 220, 5200) for _ in (0, 1)], 1); ir /= np.sqrt((ir**2).sum(0)); wet = np.stack([fftconvolve(snd[:, c], ir[:, c])[:len(snd)] for c in (0, 1)], 1)
x = (bus['drum']+bus['bass']+bus['syn']+bus['fx']+bus['amb']+.32*wet)[:N]; x = filt(x, 24); x = np.tanh(x*1.05); n = int(1.1*SR); x[-n:] *= np.linspace(1, 0, n)[:, None]; x *= 10**(-1.5/20)/np.abs(x).max()
wavfile.write(sys.argv[1], SR, (x*32767).astype(np.int16))
for a in np.arange(0, DUR, 2): s = x[int(a*SR):int((a+2)*SR)]; print(f'{a:4.0f}s rms {20*np.log10(np.sqrt((s**2).mean())+1e-9):6.1f} dB', end=' | ')
print()
