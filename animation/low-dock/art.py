"""Painted textures for the city: signs, lit rooms, posters, tower windows, the far side of the hollow."""
import numpy as np, math, random, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
R = random.Random(312); T = os.environ.get('LOWDOCK_WORK', os.path.dirname(os.path.abspath(__file__))+'/work')+'/build/tx/'; os.makedirs(T, exist_ok=True)
FM = __import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/tex/Michroma.ttf'; FJ = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf'; FL = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'; FI = '/usr/share/fonts/truetype/crosextra/Caladea-BoldItalic.ttf'
def font(f, s): return ImageFont.truetype(f, int(s))
C = dict(mag=(255, 24, 120), cyan=(24, 220, 255), yel=(255, 214, 10), red=(255, 36, 20), org=(255, 110, 16), grn=(40, 255, 130), vio=(140, 60, 255), wht=(235, 245, 255), blu=(30, 90, 255), teal=(20, 200, 180))
def glyph(d, x, y, s, col, r, w=None):
    """dock script: an invented stencil alphabet of strokes on a 3x4 lattice"""
    w = w or max(2, int(s*.13)); P = [(x+s*(.14+.36*i), y+s*(.1+.27*j)) for j in range(4) for i in range(3)]; E = [(0, 1), (1, 2), (3, 4), (4, 5), (6, 7), (7, 8), (9, 10), (10, 11), (0, 3), (3, 6), (6, 9), (1, 4), (4, 7), (7, 10), (2, 5), (5, 8), (8, 11), (0, 4), (4, 8), (2, 4), (6, 10), (8, 10)]
    for a, b in r.sample(E[:17], 6)+r.sample(E[17:], 1): d.line([P[a], P[b]], fill=col, width=w); [d.rectangle([p[0]-w/2, p[1]-w/2, p[0]+w/2, p[1]+w/2], fill=col) for p in (P[a], P[b])]
    if r.random() < .4: q = r.choice(P); d.ellipse([q[0]-w, q[1]-w, q[0]+w, q[1]+w], fill=col)
def fit(d, t, f, w, h):
    s = h
    while s > 6:
        F = font(f, s); b = d.textbbox((0, 0), t, font=F)
        if b[2]-b[0] <= w and b[3]-b[1] <= h: return F, b
        s *= .95
    return F, b
def put(d, t, f, box, col, **k):
    x0, y0, x1, y1 = box; F, b = fit(d, t, f, x1-x0, y1-y0); d.text(((x0+x1-b[2]+b[0])/2-b[0], (y0+y1-b[3]+b[1])/2-b[1]), t, font=F, fill=col, **k)
def glow(im, r=9, k=1.6): b = im.filter(ImageFilter.GaussianBlur(r)); return Image.fromarray(np.clip(np.asarray(im, float)+np.asarray(b, float)*k, 0, 255).astype(np.uint8))
def grime(im, a=.35, seed=0):
    g = np.random.default_rng(seed); H, W = im.size[1], im.size[0]; n = np.zeros((H, W))
    for o in (4, 9, 20, 60): n += np.asarray(Image.fromarray((g.random((max(2, H//(256//o)+1), max(2, W//(256//o)+1)))*255).astype(np.uint8)).resize((W, H), 3), float)/255/4
    s = np.asarray(Image.fromarray((g.random((3, max(3, W//6)))*255).astype(np.uint8)).resize((W, H), 3), float)/255; k = 1-a*np.clip((n*.6+s*.4-.42)*5, 0, 1); return Image.fromarray((np.asarray(im, float)*k[..., None]).astype(np.uint8))
WORDS = ['LAMPLIGHTER', 'NOODLES', 'IMPOUND', 'PAWN', 'AIR 2cr', 'BUNKS', 'FUEL', 'CHROME', 'OLD RITE', 'BONDS', 'SALVAGE', 'STIM', 'BERTHS', 'TETHER', 'ORE XCHG', 'CLINIC', 'SHRINE', 'CREDIT', 'ROOMS', 'EELS', 'TATTOO', 'GUNS', 'DEBT', 'RELICS', 'PARTS', 'OPEN', 'HOT WATER', 'LAST CALL', 'NO QUESTIONS', 'DRIFTERS']
def blade(i):
    """vertical double-sided sign, 256x1024"""
    r = random.Random(i*7+1); W, H = 256, 1024; w = WORDS[i % len(WORDS)]; c = C[r.choice(['mag', 'cyan', 'yel', 'red', 'org', 'vio', 'cyan', 'mag', 'teal', 'wht'])]; c2 = C[r.choice(['cyan', 'yel', 'mag', 'wht', 'org'])]; k = i % 5
    if k == 0: im = Image.new('RGB', (W, H), c); d = ImageDraw.Draw(im); [glyph(d, 38, 30+j*170, 180, (8, 6, 12), r, 24) for j in range(5)]; put(d, w, FL, (14, 900, 242, 1000), (8, 6, 12))
    elif k == 1:
        im = Image.new('RGB', (W, H), (6, 5, 10)); d = ImageDraw.Draw(im); d.rounded_rectangle([14, 14, W-14, H-14], 40, outline=c, width=9); d.rounded_rectangle([32, 32, W-32, H-32], 28, outline=c2, width=4); [glyph(d, 52, 64+j*170, 150, c2 if j % 2 else c, r, 14) for j in range(5)]; im = glow(im, 12, 1.4)
    elif k == 2:
        L = Image.new('RGB', (H, W), (9, 7, 14)); d = ImageDraw.Draw(L); put(d, w, FM if len(w) < 9 else FL, (50, 50, H-50, W-50), c); d.rectangle([20, 20, H-20, 30], fill=c2); d.rectangle([20, W-30, H-20, W-20], fill=c2); im = glow(L, 10, 1.3).rotate(-90, expand=True)
    elif k == 3:
        im = Image.new('RGB', (W, H), (245, 235, 215)); d = ImageDraw.Draw(im); d.rectangle([0, 0, W, 250], fill=c); glyph(d, 40, 30, 180, (255, 250, 240), r, 26); [glyph(d, 60, 280+j*145, 135, c, r, 17) for j in range(4)]; d.rectangle([0, 880, W, H], fill=(12, 10, 16)); put(d, w, FL, (14, 900, 242, 1000), c2)
    else:
        im = Image.new('RGB', (W, H), (5, 5, 8)); d = ImageDraw.Draw(im); n = Image.new('L', (32, 128), 0); e = ImageDraw.Draw(n)
        for y in range(0, 128, 22): glyph(e, 5, y+1, 21, 255, r, 3)
        a = np.asarray(n)
        for y in range(128):
            for x in range(32): v = a[y, x] > 90; d.ellipse([x*8+1, y*8+1, x*8+7, y*8+7], fill=c if v else tuple(int(q*.07) for q in c))
        im = glow(im, 5, .8)
    grime(im, .24, i).save(f'{T}blade_{i}.png')
def wide(i):
    """fascia sign over a shop, 1024x256"""
    r = random.Random(i*13+5); W, H = 1024, 256; w = WORDS[(i*7+3) % len(WORDS)]; ks = ['mag', 'cyan', 'yel', 'red', 'org', 'grn', 'vio']; c = C[r.choice(ks)]; c2 = C[r.choice(['cyan', 'yel', 'wht', 'mag'])]; k = i % 4
    if k == 0: im = Image.new('RGB', (W, H), c); d = ImageDraw.Draw(im); put(d, w, FL, (250, 40, 1000, 216), (8, 6, 12)); glyph(d, 24, 26, 200, (8, 6, 12), r, 26)
    elif k == 1: im = Image.new('RGB', (W, H), (6, 5, 10)); d = ImageDraw.Draw(im); put(d, w, FI, (40, 24, 984, 200), c); d.line([(60, 222), (964, 222)], fill=c2, width=7); im = glow(im, 14, 1.8)
    elif k == 2: im = Image.new('RGB', (W, H), (240, 232, 214)); d = ImageDraw.Draw(im); [glyph(d, 24+j*150, 40, 170, c, r, 20) for j in range(3)]; put(d, w, FM, (500, 60, 1000, 196), (14, 10, 18))
    else: im = Image.new('RGB', (W, H), (8, 6, 12)); d = ImageDraw.Draw(im); d.rectangle([12, 12, W-12, H-12], outline=c, width=8); put(d, w, FJ, (60, 50, 964, 206), c2); im = glow(im, 9, 1.2)
    grime(im, .22, i+90).save(f'{T}wide_{i}.png')
def poster(i):
    r = random.Random(i+900); W, H = 512, 768; c, c2 = [C[k] for k in r.sample(list(C), 2)]; im = Image.new('RGB', (W, H), tuple(int(v*.22) for v in c)); d = ImageDraw.Draw(im); k = i % 6
    if k == 0:
        for j in range(14): d.arc([W/2-30-j*26, 200-j*26, W/2+30+j*26, 260+j*26], 180, 360, fill=c, width=8)
        d.ellipse([W/2-70, 160, W/2+70, 300], fill=c2); put(d, 'OLD RITE', FM, (30, 560, W-30, 640), (240, 240, 240)); put(d, 'keep the rite', FI, (60, 650, W-60, 720), c2)
    elif k == 1: [d.polygon([(0, y), (W, y-160), (W, y-120), (0, y+40)], fill=c) for y in range(0, H+200, 90)]; d.rectangle([40, 240, W-40, 520], fill=(10, 8, 14)); put(d, 'STRIKE', FL, (60, 260, W-60, 420), c2); put(d, 'FREE LABOR LEAGUE', FJ, (60, 440, W-60, 500), (240, 240, 240))
    elif k == 2: put(d, 'MISSING', FL, (40, 40, W-40, 170), (240, 240, 235)); d.rectangle([90, 200, W-90, 560], fill=(150, 140, 130)); d.ellipse([190, 250, 322, 410], fill=(60, 50, 46)); d.pieslice([130, 400, 382, 720], 180, 360, fill=(60, 50, 46)); d.rectangle([0, 560, W, H], fill=tuple(int(v*.22) for v in c)); put(d, 'NIGHT SHIFT / LOW DOCK', FJ, (40, 590, W-40, 650), c2)
    elif k == 3: d.rectangle([0, 0, W, H], fill=c2); put(d, '2cr', FL, (30, 60, W-30, 380), (10, 8, 14)); put(d, 'A NIGHT', FL, (30, 400, W-30, 540), (10, 8, 14)); [glyph(d, 40+j*150, 580, 140, c, r, 18) for j in range(3)]
    elif k == 4: [d.ellipse([W/2-q, 330-q, W/2+q, 330+q], outline=c if (q//24) % 2 else c2, width=12) for q in range(24, 300, 24)]; put(d, 'TETHER RUNS LATE', FM, (30, 660, W-30, 720), (240, 240, 240))
    else: [glyph(d, 60+(j % 2)*200, 40+(j//2)*220, 200, c if j % 3 else c2, r, 26) for j in range(6)]
    grime(im, .55, i+300).save(f'{T}poster_{i}.png')
def rooms():
    """4x4 atlas of blurred interiors seen through dirty glass"""
    A = Image.new('RGB', (2048, 2048))
    for q in range(16):
        r = random.Random(q+40); W = 512; base = r.choice([(255, 170, 90), (255, 200, 140), (120, 190, 255), (255, 90, 120), (90, 230, 210), (255, 220, 170), (160, 110, 255)]); im = Image.new('RGB', (W, W), tuple(int(v*.3) for v in base)); d = ImageDraw.Draw(im)
        for y in range(W): d.line([(0, y), (W, y)], fill=tuple(int(v*(.5-.36*y/W)) for v in base))
        d.rectangle([90, 60, 422, 400], fill=tuple(int(v*.36) for v in base)); d.polygon([(0, W), (90, 400), (422, 400), (W, W)], fill=tuple(int(v*.12) for v in base))
        for s in range(r.randint(2, 4)):
            y = 130+s*75; d.rectangle([100, y, 412, y+6], fill=(20, 14, 12))
            x = 104
            while x < 400: w = r.randint(8, 30); h = r.randint(16, 55); d.rectangle([x, y-h, x+w, y], fill=tuple(int(v*r.uniform(.05, .75)) for v in r.choice([base, (255, 80, 60), (80, 160, 255), (240, 230, 200)]))); x += w+r.randint(1, 12)
        lx = r.randint(130, 380); d.ellipse([lx-46, 14, lx+46, 60], fill=(255, 250, 235)); d.line([(lx, 0), (lx, 20)], fill=(10, 10, 10), width=4)
        if r.random() < .55: x = r.randint(120, 380); d.ellipse([x-34, 190, x+34, 268], fill=(12, 9, 9)); d.rounded_rectangle([x-72, 262, x+72, 560], 40, fill=(12, 9, 9))
        im = im.filter(ImageFilter.GaussianBlur(5)); d = ImageDraw.Draw(im); m = r.random()
        if m < .4:
            for y in range(0, r.randint(120, 512), 22): d.rectangle([0, y, W, y+13], fill=tuple(int(v*.22) for v in base))
        elif m < .65: c = r.choice([(120, 20, 30), (30, 60, 90), (90, 70, 40)]); [d.rectangle([x, 0, x+18, W], fill=tuple(int(v*r.uniform(.5, 1.3)) for v in c)) for x in range(0, r.randint(100, 300), 18)]
        d.line([(W//2, 0), (W//2, W)], fill=(8, 8, 9), width=12); d.line([(0, 190), (W, 190)], fill=(8, 8, 9), width=10); d.rectangle([0, 0, W-1, W-1], outline=(8, 8, 9), width=14); A.paste(grime(im, .5, q), ((q % 4)*512, (q//4)*512))
    A.save(T+'rooms.png')
def tower(i):
    """facade tile for the mid-distance stacks: lit windows, ducts, strip lights"""
    r = random.Random(i+70); g = np.random.default_rng(i); W, H = 1024, 2048; im = Image.new('RGB', (W, H), (7, 9, 14)); d = ImageDraw.Draw(im); y = 0
    while y < H:
        h = r.choice([26, 32, 40]); x = 0; lit = r.random()
        if r.random() < .06: d.rectangle([0, y, W, y+5], fill=r.choice([C['cyan'], C['mag'], C['org']])); y += 14; continue
        while x < W:
            w = r.choice([14, 18, 26, 40]); 
            if r.random() < .16+.3*lit: c = r.choice([(255, 180, 100), (255, 200, 140), (255, 150, 70), (140, 200, 255), (200, 225, 255), (255, 70, 120), (60, 230, 220)]); k = r.uniform(.15, 1.); d.rectangle([x+2, y+4, x+w-3, y+h-7], fill=tuple(int(v*k) for v in c))
            elif r.random() < .4: d.rectangle([x+2, y+4, x+w-3, y+h-7], fill=(15, 18, 26))
            x += w
        y += h
    im.save(f'{T}tower_{i}.png')
def hollow():
    """the far wall of the hollow: streets of light on rock, 4096x2048"""
    g = np.random.default_rng(5); W, H = 4096, 2048; A = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W]
    def fb(s, o=5):
        n = np.zeros((H, W), np.float32)
        for k in range(o): m = s*2**k; n += np.asarray(Image.fromarray((g.random((m+1, m*2+1))*255).astype(np.uint8)).resize((W, H), 3), np.float32)/255/2**(k+1)
        return n
    dens = np.clip((fb(4)-.46)*4.5, 0, 1); rock = fb(12, 6); warm = fb(6)
    A += (rock[..., None]**2.2)*np.array([10, 13, 20], np.float32)
    P = g.random((H, W)); col = np.where((warm > .5)[..., None], np.array([255, 165, 80.]), np.array([150, 205, 255.]))
    pts = (P < .06*dens); A += pts[..., None]*col*g.uniform(.25, 1., (H, W))[..., None]
    im = Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); 
    for _ in range(420):
        x, y = g.uniform(0, W), g.uniform(0, H); 
        if dens[int(y) % H, int(x) % W] < .25: continue
        a = g.choice([0, math.pi/2, .4, 2.0])+g.normal(0, .05); L_ = g.uniform(60, 420); c = [(255, 170, 80), (255, 130, 60), (120, 200, 255), (255, 60, 130)][int(g.choice(4, p=[.5, .25, .18, .07]))]; k = g.uniform(.3, .9); d.line([(x, y), (x+math.cos(a)*L_, y+math.sin(a)*L_)], fill=tuple(int(v*k) for v in c), width=int(g.integers(1, 4)))
    b = np.asarray(im, np.float32); out = b+np.asarray(im.filter(ImageFilter.GaussianBlur(10)), np.float32)*1.3+np.asarray(im.filter(ImageFilter.GaussianBlur(50)), np.float32)*1.2; Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(T+'hollow.png')
def screens():
    """vending machine front, terminal, and the Ledgerline hologram copy"""
    r = random.Random(8); W, H = 512, 896; im = Image.new('RGB', (W, H), (12, 60, 74)); d = ImageDraw.Draw(im); d.rectangle([20, 20, W-20, 150], fill=C['cyan']); put(d, 'COLD / HOT', FL, (36, 34, W-36, 136), (5, 10, 20))
    for j in range(5):
        for i in range(6): x = 40+i*74; y = 176+j*106; c = C[r.choice(list(C))]; d.rounded_rectangle([x, y, x+50, y+82], 10, fill=c); d.rectangle([x+4, y+24, x+46, y+52], fill=(240, 240, 240)); d.rectangle([x, y+88, x+50, y+94], fill=(255, 80, 40))
    d.rectangle([20, 730, W-20, H-20], fill=(6, 14, 20)); put(d, 'AIR · STIM · SOUP', FJ, (40, 770, W-40, 830), C['yel']); grime(im, .35, 4).save(T+'vend.png')
def decals():
    def mk(n, w, h, f): im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); f(ImageDraw.Draw(im)); im.save(f'{T}{n}.png')
    W_ = (226, 214, 190, 255); B_ = (14, 13, 14, 255)
    mk('d_num', 512, 256, lambda d: (put(d, '07', FJ, (10, 10, 300, 246), W_), d.rectangle([330, 30, 500, 60], fill=W_), put(d, 'DRF', FL, (330, 80, 500, 150), W_), d.rectangle([330, 170, 420, 226], fill=W_)))
    mk('d_haz', 512, 128, lambda d: [d.polygon([(x, 128), (x+64, 0), (x+112, 0), (x+48, 128)], fill=W_ if (x//96) % 1 == 0 else B_) for x in range(-64, 512, 96)])
    mk('d_txt', 512, 192, lambda d: (put(d, 'KEEP HANDS CLEAR', FJ, (6, 6, 506, 60), W_), put(d, 'ARC CELL 40kV', FJ, (6, 70, 400, 120), W_), [glyph(d, 6+i*60, 128, 58, W_, random.Random(i+3), 8) for i in range(7)]))
    mk('d_tri', 256, 256, lambda d: (d.polygon([(128, 14), (246, 230), (10, 230)], fill=(230, 170, 20, 255)), d.polygon([(142, 70), (96, 156), (126, 156), (110, 212), (164, 128), (134, 128)], fill=B_)))
    mk('d_glyph', 256, 512, lambda d: [glyph(d, 50, 10+i*166, 150, W_, random.Random(i+21), 22) for i in range(3)])
if __name__ == '__main__':
    decals()
    from concurrent.futures import ProcessPoolExecutor as X
    with X(4) as e: js = [e.submit(blade, i) for i in range(30)]+[e.submit(wide, i) for i in range(16)]+[e.submit(poster, i) for i in range(12)]+[e.submit(tower, i) for i in range(4)]+[e.submit(f) for f in (rooms, hollow, screens)]; [j.result() for j in js]
    S = Image.new('RGB', (1920, 1100)); [S.paste(Image.open(f'{T}blade_{i}.png').resize((80, 320)), (i % 24*80, 0 if i < 24 else 330)) for i in range(24)]; [S.paste(Image.open(f'{T}wide_{i}.png').resize((320, 80)), (i % 6*320, 330+i//6*84)) for i in range(16)]
    [S.paste(Image.open(f'{T}poster_{i}.png').resize((130, 195)), (i*132, 590)) for i in range(12)]; S.paste(Image.open(T+'vend.png').resize((180, 315)), (1600, 590)); S.paste(Image.open(T+'rooms.png').resize((300, 300)), (0, 795)); S.paste(Image.open(T+'hollow.png').resize((600, 300)), (310, 795)); S.paste(Image.open(T+'tower_0.png').resize((150, 300)), (920, 795)); S.save('tx/_sheet.png')
