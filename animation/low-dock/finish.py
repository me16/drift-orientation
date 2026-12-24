"""Finishing and edit: EXRs + cards -> numbered frames.  finish.py OUTDIR [--part i/n] [--only a,b] [--ex DIR]"""
import argparse, os; from grade import *; from PIL import Image, ImageDraw, ImageFont; import random
W, H = 1920, 804; T = os.path.dirname(os.path.abspath(__file__))+'/'
FM = T+'tex/Michroma.ttf'; FJ = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf'
EDIT = [('advice', 60), ('c1', 96), ('c2', 24), ('c3', 72), ('c4', 36), ('c5', 48), ('c6', 36), ('black', 12), ('c7', 24), ('c8', 48), ('c9', 48), ('c10', 48), ('c11', 24), ('c12', 36), ('c13', 60), ('c14', 84), ('title', 72), ('sting', 72)]      # 120 bpm: a beat is 12 frames
GR = dict(c1=dict(expo=1.05), c2=dict(expo=1., slow=.45), c3=dict(expo=1.05, slow=.8), c4=dict(expo=.82, slow=.35, fog=.009), c5=dict(expo=.86, slow=.5), c6=dict(expo=1.1, slow=.5), c7=dict(expo=.9, slow=.45), c8=dict(expo=.95), c9=dict(expo=.95), c10=dict(expo=.9), c11=dict(expo=1.05, slow=.6), c12=dict(expo=.88), c13=dict(expo=1.05), c14=dict(expo=1.05, slow=.85))
def at(k): i = 0; return next(sum(n for _, n in EDIT[:j]) for j, (q, _) in enumerate(EDIT) if q == k)
def layer(fn):
    im = Image.new('L', (W, H), 0); fn(ImageDraw.Draw(im)); return np.asarray(im, np.float32)/255
def track(d, xy, s, f, sp, anchor='l'):
    w = sum(d.textlength(c, font=f)+sp for c in s)-sp; x = xy[0]-(w/2 if anchor == 'm' else 0)
    for c in s: d.text((x, xy[1]), c, font=f, fill=255); x += d.textlength(c, font=f)+sp
    return w
def scram(s, k, seed):
    r = random.Random(seed); n = int(len(s)*k); return s[:n]+''.join(r.choice('/\\|_#=+<>01') if c != ' ' else ' ' for c in s[n:n+4])
def glitch(y, a, seed):
    """horizontal tearing and channel split, a in 0..1"""
    r = np.random.default_rng(seed); o = y.copy()
    for _ in range(int(3+13*a)): h = int(r.integers(4, 70)); t = int(r.integers(0, H-h)); o[t:t+h] = np.roll(o[t:t+h], int(r.normal(0, 90*a)), 1)
    k = int(4+22*a); o[..., 0] = np.roll(o[..., 0], k, 1); o[..., 2] = np.roll(o[..., 2], -k, 1); return o
def lit(m, col, f, dep=60., st=9., **k):
    """a type layer pushed through the same lens and grade as the film"""
    return finish(m[..., None]*np.array(col, np.float32)*st, np.full((H, W), dep, np.float32), f, fog=.004, **k)
def lower(y, f, n, name, sub, col, side='l'):
    k = min(1, (f-6)/7)*min(1, (n-2-f)/4)
    if k <= 0: return y
    F1, F2 = ImageFont.truetype(FM, 46), ImageFont.truetype(FJ, 19); x = 130 if side == 'l' else W-130-ImageDraw.Draw(Image.new('L', (4, 4))).textlength(name, font=F1)-6*len(name)
    m = layer(lambda d: (track(d, (x, 612), scram(name, k*1.1, f//2), F1, 6), track(d, (x+3, 682), scram(sub, k*1.2, f//2+9), F2, 3))); b = layer(lambda d: d.rectangle([x, 596, x+int(210*k), 599], fill=255))
    if f < 11 or f > n-5: m = np.roll(m, int(np.random.default_rng(f).normal(0, 14)), 1)
    g = blur(m, 9)[..., None]*.30; c = np.array(col, np.float32); y = y*(1-.35*blur(np.maximum(m, b), 26)[..., None]*2.2).clip(.4, 1); return np.clip(y*(1-m[..., None])+m[..., None]*.97+g*c+b[..., None]*c, 0, 1)
def card(k, f, n):
    if k == 'black': return lit(np.zeros((H, W), np.float32), (0, 0, 0), f, rain=0)
    if k == 'advice':
        F1, F2 = ImageFont.truetype(FJ, 22), ImageFont.truetype(FJ, 30); a = min(1, max(0, (f-6)/22)); L = 'PERSONS ENTERING LOW DOCK DO SO AT THEIR OWN EXPENSE.'
        m = layer(lambda d: (track(d, (W/2, 340), 'COMMONWEAL CIVIC ADVISORY  /  FREE HARBOR TAMSIN', F1, 5, 'm') if f > 3 else 0, track(d, (W/2-548, 392), scram(L, a, f//2), F2, 2.3), d.rectangle([W/2-548, 452, W/2-548+int(1096*a), 453], fill=150)))
        y = lit(m, (.62, .92, 1.), f, st=2.4*min(1, (n-f)/6), rain=1.6); return glitch(y, .5, f) if f in (4, 5, n-3, n-2) else y
    if k == 'title':
        z = 1+.035*f/n; F1, F2 = ImageFont.truetype(FM, int(178*z)), ImageFont.truetype(FJ, 24); a = min(1, f/3); fl = 1 if f > 9 or f in (1, 2, 5, 6, 8) else .18
        w = layer(lambda d: track(d, (W/2, 268-(z-1)*90), 'LOW DOCK', F1, 34*z, 'm')); s = layer(lambda d: track(d, (W/2, 548), scram('FREE HARBOR TAMSIN   //   CY 312', min(1, max(0, (f-16)/16)), f//2), F2, 9, 'm') if f > 16 else 0); inner = cv2.erode(w, np.ones((7, 7))); ed = np.clip(w-inner, 0, 1); q = np.clip((np.arange(H)-330)/170, 0, 1)[:, None, None]; c = np.array([.1, .75, 1.], np.float32)*(1-q)+np.array([1., .04, .40], np.float32)*q*1.3
        x = (ed[..., None]*c*5.5+inner[..., None]*(c*.6+.12)*1.2)*fl+s[..., None]*np.array([.6, .9, 1.])*1.9; hz = blur(ed, 150)[..., None]*c*1.6*fl; e = min(1, (n-f)/8)
        y = finish(((x+hz)*e).astype(np.float32), np.full((H, W), 60., np.float32), f, fog=.006, rain=1.5); return glitch(y, .9 if f < 4 else .4, f) if f < 4 or f in (9, 10, 41, 42, n-4, n-3) else y
    if k == 'sting':        # the gig board has the last word
        y = lit(np.zeros((H, W), np.float32), (0, 0, 0), f, rain=1.2); im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); I = lambda s, w='SemiBold': ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf', s); e = 1-(1-min(1, max(0, (f-5)/9)))**3; X, Y = W/2-370, 282-90*(1-e)
        if f <= 5: return y
        d.rounded_rectangle([X, Y, X+740, Y+236], 24, fill=(238, 243, 245, 255)); d.rounded_rectangle([X, Y, X+740, Y+58], 24, fill=(16, 42, 66, 255)); d.rectangle([X, Y+34, X+740, Y+58], fill=(16, 42, 66, 255)); d.text((X+28, Y+14), 'LEDGERLINE', font=ImageFont.truetype(FM, 21), fill=(120, 230, 226)); d.text((X+712, Y+17), 'now', font=I(20, 'Regular'), fill=(170, 190, 205), anchor='ra')
        d.text((X+28, Y+80), 'Gig complete. Thank you for your labor.', font=I(29), fill=(14, 26, 38)); d.text((X+28, Y+126), 'Escrow released, less our 20%.', font=I(23, 'Regular'), fill=(70, 88, 102))
        if f > 26: d.text((X+28, Y+170), 'Damages billed to crew:', font=I(23, 'Regular'), fill=(70, 88, 102)); d.text((X+300, Y+170), 'one (1) shipping container', font=I(23), fill=(196, 40, 46))
        a = np.asarray(im, np.float32)/255; al = a[..., 3:]*e*min(1, (n-f)/8); hz = blur(a[..., :3]*al, 60)*.22; return np.clip(y+hz*(1-al), 0, 1)*(1-al)+a[..., :3]*al*.93
def frame(k, f, n, ex):
    if k in ('advice', 'black', 'title', 'sting'): return card(k, f, n)
    p = f'{ex}/{k}_{f:03d}.exr'
    if not os.path.exists(p): return None
    rgb, dep = load(p); rgb = np.maximum(cv2.resize(np.log1p(rgb), (W, H), interpolation=cv2.INTER_LANCZOS4), 0); rgb = np.expm1(rgb).astype(np.float32); dep = cv2.resize(dep, (W, H), interpolation=cv2.INTER_LINEAR); y = finish(rgb, dep, f+at(k), **GR[k])
    if k == 'c4': y = lower(y, f, n, "V'AN SKI-BORN", 'TALISMAN-BEARER / MERIDIAN PRIME', (.55, .25, 1.))
    if k == 'c5': y = lower(y, f, n, 'RUSTY SCRAP', 'ARMORER / LICENSE: DECLINED TO STATE', (1., .5, .12), 'r')
    if (k, f) in (('c1', 1), ('c7', 1), ('c7', 2), ('c4', 36), ('c5', 48), ('c11', 1), ('c13', 1)): y = glitch(y, .55, f)
    if k == 'c1' and f < 14: y = y*(f/14)**.8
    return y
if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('out'); A.add_argument('--part', default='0/1'); A.add_argument('--only'); A.add_argument('--ex', default=T+'frames'); a = A.parse_args(); os.makedirs(a.out, exist_ok=True); pi, pn = map(int, a.part.split('/')); cv2.setNumThreads(1); i = 0
    for k, n in EDIT:
        for f in range(1, n+1):
            i += 1; o = f'{a.out}/{i:04d}.png'
            if i % pn != pi or os.path.exists(o) or (a.only and k not in a.only.split(',')): continue
            y = frame(k, f, n, a.ex)
            if y is not None: save(y, o)
