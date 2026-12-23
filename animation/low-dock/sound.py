"""Synthesizes the soundtrack from events.json (written by build.py). python sound.py out.wav"""
import json, os, sys
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile
SR = 48000; H = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(os.path.join(H, 'events.json')))
rng = np.random.default_rng(312); N = int(D['end']/D['fps']*SR); mix = np.zeros((N+SR*4, 2))
t_ = lambda d: np.arange(int(d*SR))/SR
def filt(x, lo=None, hi=None):
    if lo: x = sosfilt(butter(2, lo, 'hp', fs=SR, output='sos'), x)
    if hi: x = sosfilt(butter(2, hi, 'lp', fs=SR, output='sos'), x)
    return x
noise = lambda d: rng.standard_normal(int(d*SR))
sweep = lambda f, d: np.sin(2*np.pi*np.cumsum(f)/SR)
def shot():
    t = t_(.28); k = rng.uniform(.85, 1.15); f = (180+1900*np.exp(-t*26))*k
    return .5*np.sign(sweep(f, 0))*np.exp(-t*17)*.5+.5*sweep(f*.5, 0)*np.exp(-t*12)+.35*filt(noise(.28), 900)*np.exp(-t*55)
def hit(): t = t_(.22); f = rng.uniform(1400, 3200); return .25*np.sin(2*np.pi*f*t)*np.exp(-t*32)+.3*filt(noise(.22), 2500)*np.exp(-t*45)
def glass(): t = t_(.5); return sum(.12*np.sin(2*np.pi*rng.uniform(2500, 8000)*t)*np.exp(-t*rng.uniform(9, 25)) for _ in range(9))+.4*filt(noise(.5), 4000)*np.exp(-t*30)
def boom(d=2.2, k=1.): t = t_(d); return 1.1*np.tanh(2*sweep(28+75*np.exp(-t*7), 0)*np.exp(-t*2.6))+.9*filt(noise(d), 30, 900*k)*np.exp(-t*3.4)*2+.4*filt(noise(d), 1500)*np.exp(-t*14)
def zap():
    t = t_(.6); g = (rng.random(len(t)//400+1) > .35).repeat(400)[:len(t)]
    return (.8*filt(noise(.6), 700, 9000)*g+.45*np.sign(np.sin(2*np.pi*(95+20*g)*t)))*np.exp(-t*6.5)+boom(.6)*.35
def eldritch(): t = t_(.85); f = 90+520*np.exp(-t*5); return (.5*sweep(f, 0)+.35*sweep(f*1.505+12*np.sin(t*70), 0)+.25*np.sin(2*np.pi*740*t+6*np.sin(t*44)))*np.exp(-t*4.2)+.25*filt(noise(.85), 300, 3000)*np.exp(-t*9)
def charge(): t = t_(.5); return .22*sweep(160+900*(t/.5)**2, 0)*(t/.5)**1.5*(1+.4*np.sin(t*190))
def shield(): t = t_(.8); return .4*(sweep(120+500*(1-np.exp(-t*9)), 0)+.5*np.sin(2*np.pi*930*t))*np.exp(-t*4)
def clank(): t = t_(1.1); return sum(.2*np.sin(2*np.pi*f*t)*np.exp(-t*d) for f, d in ((311, 4), (523, 5), (842, 6), (1377, 9), (2210, 13)))+.4*filt(noise(1.1), 1200)*np.exp(-t*40)
def slam():
    x = boom(3., .7)*1.35; t = t_(3.); return x+sum(.28*np.sin(2*np.pi*f*t)*np.exp(-t*d) for f, d in ((67, 1.6), (112, 1.8), (183, 2.4), (291, 3.5), (447, 5)))
def thud(): t = t_(.4); return .8*sweep(45+60*np.exp(-t*25), 0)*np.exp(-t*11)+.2*filt(noise(.4), 100, 700)*np.exp(-t*18)
def fizz(): t = t_(.35); return .3*filt(noise(.35), 3000)*(rng.random(len(t)//250+1) > .5).repeat(250)[:len(t)]*np.exp(-t*8)
def ding(): t = t_(1.6); s = int(.13*SR); a = np.sin(2*np.pi*1046.5*t)*np.exp(-t*5); b = np.zeros_like(a); b[s:] = (np.sin(2*np.pi*1568*t)*np.exp(-t*3.2))[:-s]; return .4*(a+b)
def step(k): t = t_(.16); return k*(filt(noise(.16), 60, 500 if k > .2 else 1100)*np.exp(-t*32)*1.6+.15*np.sin(2*np.pi*430*t)*np.exp(-t*40))
G = dict(shot=.8, hit=.6, glass=.8, boom=.6, zap=.7, eldritch=.75, charge=.8, shield=.8, clank=.8, slam=.7, thud=.7, fizz=.6, ding=.8)
def add(x, f, g, pan=0.):
    i = int((f-1)/D['fps']*SR); mix[i:i+len(x), 0] += x*g*np.sqrt((1-pan)/2)*1.4; mix[i:i+len(x), 1] += x*g*np.sqrt((1+pan)/2)*1.4
for f, k in D['events']: add(globals()[k](), f, G[k], rng.uniform(-.5, .5) if k in ('shot', 'hit') else 0)
for a, b, st, k, p in ((3, 109, 10, .34, -.2), (6, 109, 13, .15, .2), (387, 424, 10, .34, -.1), (389, 468, 13, .15, .1)):      # footsteps
    for f in range(a, b, st): add(step(k), f, 1.3, p)
wet = np.zeros_like(mix)                                             # a big steel canyon
for ch in (0, 1):
    ir = rng.standard_normal(int(2.2*SR))*np.exp(-np.arange(int(2.2*SR))/SR*4.2); ir = filt(ir, 150, 3800)/14
    n = len(mix)+len(ir); wet[:, ch] = np.fft.irfft(np.fft.rfft(mix[:, ch], n)*np.fft.rfft(ir, n), n)[:len(mix)]
t = np.arange(len(mix))/SR
hum = .055*np.sin(2*np.pi*50*t)+.03*np.sin(2*np.pi*100.4*t+np.sin(t*.7))+.05*np.sin(2*np.pi*36*t)*(1+.4*np.sin(t*1.3))
amb = np.stack([hum+.05*filt(rng.standard_normal(len(t)), 60, 420) for _ in (0, 1)], 1)
out = (mix+.09*wet+.55*amb)[:N]; out = np.tanh(out*1.15)
n = int(.5*SR); out[:n] *= np.linspace(0, 1, n)[:, None]; n = int(.45*SR); out[-n:] *= np.linspace(1, 0, n)[:, None]
wavfile.write(sys.argv[1], SR, (out/np.abs(out).max()*.89*32767).astype(np.int16)); print('peak ok', out.shape)
