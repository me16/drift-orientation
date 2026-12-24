"""Low Dock at the bottom of the hollow: a neon canyon of stacked containers.  Builds set.blend.
Street along y (heroes come from +y and walk toward -y), shopfronts at x = -4 / +4, open above to the far side of the asteroid."""
import lowdock as LD
from lowdock import *
TXD = SP+'/build/tx/'; RN = random.Random(77); NG = np.random.default_rng(77)
def panel(name, img, st, uvrect=None, rough=.18, emit_only=False, flick=0.):
    """a lit printed panel: emission seen through a glossy skin"""
    m = mat(name); n = NT(m); uv = n('TexCoord').outputs['UV']; t = n.img(TXD+img, uv).outputs[0]; v = n('Value'); v.name = 'K'; v.outputs[0].default_value = 1.
    e = n('Emission', {0: t, 1: n.math('MULTIPLY', v, st)}); n('OutputMaterial', {0: e if emit_only else n('AddShader', {0: e, 1: n('BsdfPrincipled', {'Base Color': (.004, .004, .004, 1), 'Roughness': rough})})}); m.cycles.emission_sampling = 'NONE'; return m
def quad(name, w, h, m, mx, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    """w x h card facing local -y"""
    q = bpy.data.meshes.new(name); q.from_pydata([(-w/2, 0, -h/2), (w/2, 0, -h/2), (w/2, 0, h/2), (-w/2, 0, h/2)], [], [(0, 1, 2, 3)]); u = q.uv_layers.new()
    for i, c in enumerate(uv): u.data[i].uv = c
    q.materials.append(m); o = link(bpy.data.objects.new(name, q)); o.matrix_world = mx; return o
def side(sx): return M.Rotation(math.radians(90 if sx < 0 else -90), 4, 'Z')       # local -y -> into the street
def lum(img):
    from PIL import Image
    a = np.asarray(Image.open(TXD+img).convert('RGB').resize((64, 64)), float)/255; return float(((a**2.2)@np.array([.25, .6, .15])).mean())
def avg(img):
    from PIL import Image
    a = np.asarray(Image.open(TXD+img).convert('RGB').resize((32, 32)), float)/255; a = a**2.2; w = a.max(-1)+1e-3; c = (a*w[..., None]).sum((0, 1))/w.sum(); return tuple(c/c.max())
def aerial(m, k=.0045, col=(.012, .02, .045)): return m
def mats2():
    K = mats(); 
    K['wetblk'] = pbr('wet black', 'rusty_metal_sheet', .6, (.10, .10, .115), sat=.2, rough=(.05, .55), metal=.6, coords='Object'); K['corr'] = pbr('corrugated', 'rusty_corrugated_iron', .5, (.5, .5, .55), sat=.6, rough=(.15, .8), metal=.4, coords='Object')
    K['tile'] = pbr('shop tile', 'square_tiled_wall', .8, (.55, .6, .6), sat=.5, rough=(.02, .5), coords='Object'); K['plate'] = pbr('deck plate', 'metal_plate', .8, (.35, .35, .38), sat=.3, rough=(.1, .6), metal=.8, coords='Object'); K['tarp'] = pbr('tarp', 'fabric_leather_01', 1.2, (.12, .14, .2), rough=(.1, .7), coords='Object')
    for k, c, s in (('nmag', '#ff1470', 26), ('ncyan', '#14d8ff', 22), ('nyel', '#ffd010', 20), ('nred', '#ff2410', 26), ('norg', '#ff6a10', 24), ('nvio', '#7c30ff', 26), ('nwht', '#e4f0ff', 16), ('ngrn', '#20ff80', 14)): K[k] = emit('neon '+k, srgb(c), s)
    f = mat('wet street'); n = NT(f); a, b = texset('worn_asphalt'), texset('large_grey_tiles'); ob = n('TexCoord').outputs['Object']; mp = n('Mapping', {0: ob, 'Scale': (.36,)*3}).outputs[0]; x = n('SeparateXYZ', {0: ob}); ax = n.math('ABSOLUTE', x.outputs[0]); walk = n.ramp(ax, 2.58, 2.6)
    c = n.mix(walk, n.img(a['diffuse'], mp).outputs[0], n.img(b['diffuse'], mp).outputs[0]); c = n('HueSaturation', {'Saturation': .5, 'Value': .42, 'Color': c}).outputs[0]
    big = n.math('ADD', n.noise(ob, .42, 6, .62), n.math('MULTIPLY', n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', ax, 2.35)), 0, .5, 1, 0), .05)); wet = n.ramp(big, .475, .515); damp = n.ramp(big, .33, .5); c = n.mix(n.math('MULTIPLY', damp, .75), c, (.004, .004, .005))
    ln = n.math('MULTIPLY', n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', ax, 2.42)), .05, .06, 1, 0), n.ramp(n.noise(ob, 3, 8, .75), .43, .52)); c = n.mix(ln, c, (.42, .24, .02))
    r = n('Mix', {0: wet, 2: n('Mix', {0: damp, 2: .5, 3: .16}).outputs[0], 3: .015}).outputs[0]
    h = n.mix(walk, n.img(a['nor_gl'], mp, True).outputs[0], n.img(b['nor_gl'], mp, True).outputs[0]); nn = n('NormalMap', {'Strength': n.math('MULTIPLY', n.math('SUBTRACT', 1., wet), .9), 'Color': h}); 
    # rain rings: expanding ripples on a jittered grid, driven by T (frames)
    T = n('Value'); T.name = 'T'; tot = None
    for j, (sc, ph) in enumerate(((5.2, 0.), (7.1, .37), (6.1, .71))):
        vo = n('TexVoronoi', {'Vector': n('Mapping', {0: ob, 'Location': (j*3.3, j*1.7, 0), 'Scale': (1, 1, 0)}).outputs[0], 'Scale': sc}); life = n.math('FRACT', n.math('ADD', n.math('ADD', n.math('MULTIPLY', T, 1/15.), ph), n('SeparateColor', {0: vo.outputs['Color']}).outputs[0])); d = vo.outputs['Distance']; e = n.math('SUBTRACT', d, n.math('MULTIPLY', life, .42)); w = n.math('MULTIPLY', n.math('SINE', n.math('MULTIPLY', e, 95.)), n.math('MULTIPLY', n.ramp(n.math('ABSOLUTE', e), 0, .06, 1, 0), n.math('SUBTRACT', 1., life))); tot = w if tot is None else n.math('ADD', tot, w)
    bp = n('Bump', {'Strength': .32, 'Distance': .012, 'Height': n.math('ADD', tot, n.math('MULTIPLY', n.noise(ob, 6, 2), .5)), 'Normal': nn}); n('OutputMaterial', {0: n('BsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Normal': bp, 'Specular IOR Level': .62})}); K['street'] = f
    rm = mat('lit rooms'); n = NT(rm); uv = n('TexCoord').outputs['UV']; n('OutputMaterial', {0: n('AddShader', {0: n('Emission', {0: n.img(TXD+'rooms.png', uv).outputs[0], 1: 2.6}), 1: n('BsdfPrincipled', {'Base Color': (.01, .01, .01, 1), 'Roughness': .08})})}); rm.cycles.emission_sampling = 'NONE'; K['rooms'] = rm; return K
def blade(K, i, sx, y, z, h=2.6, out=.75, light=True):
    """double-faced sign standing off the wall on brackets"""
    w = h/4; x = sx*(4.-out-w/2+.0); g = Part('blade'); g.box((w+.1, .2, h+.1), (0, 0, 0), K['wetblk'], .02).box((.05, .23, h+.16), (-w/2-.05, 0, 0), K['steel'], .01).box((.05, .23, h+.16), (w/2+.05, 0, 0), K['steel'], .01)
    for dz in (-h*.36, h*.36): beam(g, (sx*(w/2), 0, dz), (sx*(w/2+out+.1), 0, dz), .05, K['steel']); beam(g, (sx*(w/2), 0, dz), (sx*(w/2+out+.1), 0, dz+.35), .025, K['steel'])
    g.obj(M.Translation((x, y, z))); m = bpy.data.materials.get(f'blade {i}') or panel(f'blade {i}', f'blade_{i}.png', max(1.5, min(9., .9/lum(f'blade_{i}.png')**.8)))
    quad('sign', w, h, m, M.Translation((x, y-.105, z))); quad('sign', w, h, m, M.Translation((x, y+.105, z)) @ M.Rotation(PI, 4, 'Z'))
    if light: c = avg(f'blade_{i}.png'); lamp(f'sign {i} {y:.1f}', 'POINT', (x-sx*.25, y+.6*(1 if i % 2 else -1), z-h*.2), None, c, 95*h, .35)
def fascia(K, i, sx, y, z, w=3., light=True):
    h = w/4; g = Part('fascia'); g.box((w+.12, .22, h+.12), (0, .08, 0), K['wetblk'], .02).box((w+.2, .3, .05), (0, .04, h/2+.09), K['steel'], .01); X = M.Translation((sx*3.78, y, z)) @ side(sx); g.obj(X)
    quad('sign', w, h, bpy.data.materials.get(f'wide {i}') or panel(f'wide {i}', f'wide_{i}.png', max(1.4, min(9., .9/lum(f'wide_{i}.png')**.8))), X @ M.Translation((0, -.035, 0)))
    if light: lamp(f'fascia {i} {y:.1f}', 'AREA', (sx*3.5, y, z-.1), (0, y, .4), avg(f'wide_{i}.png'), 130, w, sy=.5)
def windows(K, sx, y, z, n=2):
    """framed lit windows on a container flank"""
    g = Part('win'); X = M.Translation((sx*3.93, y, z)) @ side(sx)
    for j in range(n):
        x = (j-(n-1)/2)*1.7; w, h = RN.choice([(1.3, 1.0), (1.45, 1.25), (1.0, 1.1)]); g.box((w+.16, .16, .08), (x, 0, h/2+.04), K['wetblk'], .01).box((w+.3, .3, .05), (x, -.05, -h/2-.04), K['steel'], .01).box((.08, .16, h), (x-w/2-.04, 0, 0), K['wetblk'], .01).box((.08, .16, h), (x+w/2+.04, 0, 0), K['wetblk'], .01)
        q = RN.randrange(16); u0, v0 = (q % 4)/4, 1-(q//4+1)/4; e = .004; quad('window', w, h, K['rooms'], X @ M.Translation((x, -.02, 0)), ((u0+e, v0+e), (u0+.25-e, v0+e), (u0+.25-e, v0+.25-e), (u0+e, v0+.25-e)))
        if RN.random() < .4: g.box((w+.5, .7, .03), (x, -.34, h/2+.24), K['corr'], .004, rot=(14, 0, 0))
    g.obj(X)
def balcony(K, sx, y, z, L=4., d=1.05):
    g = Part('balcony'); g.box((L, d, .08), (0, -d/2, 0), K['grate'], .006).box((L, .06, .16), (0, -d, -.02), K['wetblk'], .01)
    for x in np.linspace(-L/2+.04, L/2-.04, int(L/.95)+1): beam(g, (x, -d, 0), (x, -d, 1.02), .04, K['black']); 
    for zz in (.36, .68, 1.02): beam(g, (-L/2, -d, zz), (L/2, -d, zz), .03 if zz < 1 else .05, K['black']); [beam(g, (e*L/2, -d, zz), (e*L/2, 0, zz), .03, K['black']) for e in (-1, 1)]
    for x in (-L/2+.3, L/2-.3): beam(g, (x, 0, -.85), (x, -d+.1, -.05), .06, K['black'])
    if RN.random() < .6: g.box((RN.uniform(.6, 1.6), .04, .8), (RN.uniform(-1, 1), -d-.03, .55), K['tarp'], .01)
    X = M.Translation((sx*3.95, y, z)) @ side(sx); g.obj(X)
    for _ in range(RN.randint(1, 4)):
        n, nm = RN.choice([('plastic_crate_02', ['plastic_crate_02']), ('cardboard_box_01', ['cardboard_box_01']), ('plastic_monobloc_chair_01', ['plastic_monobloc_chair_01']), ('trashbag', ['trashbag'])]); p = X @ V((RN.uniform(-L/2+.4, L/2-.4), -.45, .05)); prop(n, nm, p, RN.uniform(0, 360))
def shop(K, sx, y, w=3.2, tint='#ffb060', sign=0, kind='shelves', e=70):
    """a lit unit cut into the ground-floor wall: tiled box, counter, stock, strip lights"""
    X = M.Translation((sx*4.02, y, 0)) @ side(sx); g = Part('shop'); D = 1.95; H = 2.55; t = K['tile']; 
    g.box((w, .06, H), (0, D, H/2), t, 0).box((.06, D, H), (-w/2, D/2, H/2), t, 0).box((.06, D, H), (w/2, D/2, H/2), t, 0).box((w, D, .05), (0, D/2, H), K['wetblk'], 0).box((w, D, .05), (0, D/2, .03), K['plate'], 0)
    for x in (-w/2-.09, w/2+.09): g.box((.22, .26, H+.1), (x, 0, H/2), K['wetblk'], .02)
    g.box((w+.4, .3, .2), (0, 0, H+.05), K['wetblk'], .02)
    tc = srgb(tint)
    for x in (-w/4, w/4): g.box((w*.36, .07, .04), (x, D*.45, H-.06), K['nwht'], .004)
    if kind == 'shelves':
        for z in (.5, .95, 1.4, 1.85):
            g.box((w-.2, .38, .03), (0, D-.24, z), K['steel'], .004); x = -w/2+.2
            while x < w/2-.2: s = RN.uniform(.07, .2); h = RN.uniform(.1, .36); g.box((s, RN.uniform(.1, .28), h), (x+s/2, D-.26, z+.02+h/2), RN.choice([K['bed'], K['cont'], K['yellow'], K['steel'], K['norg'] if RN.random() < .16 else K['tarp'], K['ncyan'] if RN.random() < .14 else K['bed']]), .008); x += s+RN.uniform(.01, .07)
    if kind != 'open': g.box((w*.62, .5, 1.0), (-w*.14, .55, .5), K['corr'], .02).box((w*.66, .6, .05), (-w*.14, .55, 1.02), K['steel'], .01)
    if kind == 'bar':
        for z in (1.3, 1.75, 2.1):
            g.box((w-.4, .22, .03), (0, D-.16, z), K['nvio'] if z < 1.4 else K['steel'], .003)
            for x in np.arange(-w/2+.35, w/2-.3, .13): g.cyl(.032, .032, .2, (x, D-.18, z+.12), RN.choice([K['yellow'], K['tarp'], K['bed'], K['teal'] if RN.random() < .2 else K['tarp']]), .004, seg=10).cyl(.011, .011, .1, (x, D-.18, z+.26), K['black'], 0, seg=8)
    g.obj(X); lamp(f'shop {y:.1f}', 'AREA', X @ V((0, D*.4, H-.12)), X @ V((0, -.6, 0)), tc, e, w*.7, sy=.9)
    if sign is not None: fascia(K, sign, sx, y, H+.62, w*.98)
def glowcone(K, at, to, r0, r1, col, st):
    """visible light shaft: soft-edged additive cone"""
    m = mat('shaft'); n = NT(m); z = n('SeparateXYZ', {0: n('TexCoord').outputs['Generated']}).outputs[2]; f = n('LayerWeight', {'Blend': .5}).outputs['Facing']; k = n.math('MULTIPLY', n.math('POWER', n.math('SUBTRACT', 1., f), 2.5), n.math('POWER', z, 2.)); n('OutputMaterial', {0: n('AddShader', {0: n('BsdfTransparent'), 1: n('Emission', {0: (*srgb(col), 1), 1: n.math('MULTIPLY', k, st)})})}); m.cycles.emission_sampling = 'NONE'
    a, b = V(at), V(to); g = bmesh.new(); bmesh.ops.create_cone(g, cap_ends=False, segments=64, radius1=r1, radius2=r0, depth=(b-a).length); me = bpy.data.meshes.new('shaft'); g.to_mesh(me); g.free(); [setattr(p, 'use_smooth', True) for p in me.polygons]; me.materials.append(m); o = link(bpy.data.objects.new('shaft', me)); q = (a-b).to_track_quat('Z', 'Y').to_matrix().to_4x4(); q.translation = (a+b)/2; o.matrix_world = q; o.visible_shadow = o.visible_diffuse = False; return o
def vista(K):
    """beyond the roofs: tower stacks, the tether, and the far wall of the hollow"""
    def fogm(name, img, st, k, fog=(.02, .045, .10), sc=(1, 1)):
        m = mat(name); n = NT(m); uv = n('Mapping', {0: n('TexCoord').outputs['UV'], 'Scale': (*sc, 1)}).outputs[0]; d = n('CameraData').outputs['View Distance']; t = n.math('EXPONENT', n.math('MULTIPLY', d, -k)); n('OutputMaterial', {0: n('Emission', {0: n.mix(t, fog, n.mix(1., n.img(TXD+img, uv).outputs[0], (st, st, st), 'MULTIPLY')), 1: 1.})}); m.cycles.emission_sampling = 'NONE'; return m
    def card(w, h, d, x, y, z, m, rot=0):
        t = bpy.data.meshes.new('tower'); vs = [(sx*w/2, sy*d/2, sz*h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)) for sz in (0, 1)]; t.from_pydata(vs, [], [(0, 2, 3, 1), (2, 4, 5, 3), (4, 6, 7, 5), (6, 0, 1, 7), (1, 3, 5, 7)]); u = t.uv_layers.new(); o_ = RN.random()
        for p in t.polygons:
            L_ = (w, d, w, d, .01)[p.index]/34; hh = h/68
            for li, c in zip(p.loop_indices, ((0, 0), (L_, 0), (L_, hh), (0, hh))): u.data[li].uv = (c[0]+o_, c[1]+o_*.7)
        t.materials.append(m); o = link(bpy.data.objects.new('tower', t)); o.location = (x, y, z); o.rotation_euler = (0, 0, rot); return o
    tw = [fogm(f'tower {i}', f'tower_{i}.png', 5., .006) for i in range(4)]
    for s in (-1, 1):
        for i in range(9): y = -52-i*17+RN.uniform(-5, 5); card(RN.uniform(13, 24), RN.uniform(26, 74)+i*5, RN.uniform(12, 20), s*(13+RN.uniform(0, 7)+i*.8), y, -2, RN.choice(tw), RN.uniform(-.15, .15))
        for i in range(8): y = 52+i*17+RN.uniform(-5, 5); card(RN.uniform(13, 24), RN.uniform(26, 74)+i*5, RN.uniform(12, 20), s*(13+RN.uniform(0, 7)+i*.8), y, -2, RN.choice(tw), RN.uniform(-.15, .15))
        for i in range(8): card(RN.uniform(8, 13), RN.uniform(21, 46), RN.uniform(9, 14), s*(16+RN.uniform(0, 8)), 46-i*14, -2, RN.choice(tw), RN.uniform(-.1, .1))
    for i in range(9): card(RN.uniform(12, 30), RN.uniform(50, 130), RN.uniform(12, 24), RN.uniform(-60, 60), -225-RN.uniform(0, 60), -2, RN.choice(tw)); card(RN.uniform(12, 30), RN.uniform(50, 130), RN.uniform(12, 24), RN.uniform(-60, 60), 225+RN.uniform(0, 60), -2, RN.choice(tw))
    hm = fogm('hollow', 'hollow.png', 3.2, .0011, (.02, .045, .10), (3, 2)); g = bmesh.new(); bmesh.ops.create_uvsphere(g, u_segments=64, v_segments=32, radius=1.); me = bpy.data.meshes.new('hollow'); g.to_mesh(me); g.free(); u = me.uv_layers.new()
    for p in me.polygons:
        A = [math.atan2(me.vertices[v].co.z, me.vertices[v].co.x)/6.28318 for v in p.vertices]
        for li, v, a in zip(p.loop_indices, p.vertices, A): a = a+1 if max(A)-min(A) > .5 and a < 0 else a; u.data[li].uv = (a, me.vertices[v].co.y*.5+.5)
    me.materials.append(hm); o = link(bpy.data.objects.new('hollow', me)); o.scale = (330, 520, 330); o.location = (0, 0, 270)
    # the tether: a lit lift line running up to the hub
    t = Part('tether'); 
    for x, y in ((-34, -190),):
        for dx, dy in ((-1.6, 0), (1.6, 0), (0, 1.6)): t.cyl(.35, .35, 330, (x+dx, y+dy, 165), K['black'], 0, seg=8)
        for z in range(6, 330, 9): t.box((4.2, 4.2, .5), (x, y, z), K['nred'] if z % 4 == 0 else K['wetblk'], 0)
        for z in (38, 96, 170): t.box((5, 5, 8), (x, y, z), K['cold'], .3)
    t.obj()
def ship(K, at, s=1., yaw=0., name='hauler'):
    """an ore hauler hanging over the roofs: slab hull, thrusters, running lights"""
    r = random.Random(4); h = Part(name); hm = K['hull']; b = K['wetblk']; h.box((9, 26, 4.2), (0, 0, 0), hm, .5, taper=(.75, .9)).box((5.5, 30, 2.2), (0, 0, -2.6), b, .3).box((4, 7, 2.6), (0, -11, 2.8), hm, .4, taper=(.6, .6)).box((13, 8, 1.4), (0, 7, -.4), b, .3)
    for i in range(260):
        f = r.randrange(3); s_ = (r.uniform(.25, 1.7), r.uniform(.3, 2.6), r.uniform(.12, .5)); m = r.choice([hm, b, K['steel'], b]); 
        if f == 0: h.box(s_, (r.uniform(-2.5, 2.5), r.uniform(-14.5, 14.5), -3.75), m, .03)
        else: q = -1 if f == 1 else 1; h.box((s_[2], s_[1], s_[0]*.7), (q*4.35, r.uniform(-12.5, 12.5), r.uniform(-1.8, 1.)), m, .03)
    for x in (-5.2, 5.2):
        h.cyl(1.5, 1.5, 6, (x, 7.5, -.6), hm, .2, (90, 0, 0)).lathe([(1.45, 0), (1.7, 1.2), (1.5, 1.3), (1.2, .3), (.01, .3)], (x, 10.4, -.6), K['steel'], (-90, 0, 0)).lathe([(1.15, .4), (.01, .4)], (x, 10.4, -.6), K['norg'], (-90, 0, 0))
        for y in (-3, 0, 3): h.cyl(.55, .7, .5, (x*.6, y+7, -2.9), K['steel'], .04).cyl(.5, .5, .04, (x*.6, y+7, -3.17), K['norg'], 0)
    for i in range(8): h.box((.32, .06, .16), (-1.2+i*.35, -14.1, 3.1), K['window'], 0)
    for y in np.arange(-13, 14, 3.2): [h.box((.08, .5, .08), (q*4.6, y, -1.9), K['ncyan'], 0) for q in (-1, 1)]
    for x in (-1.6, 1.6): h.cyl(.3, .3, .1, (x, -14.6, -2.6), K['nwht'], 0, (90, 0, 0)).cyl(.35, .35, .08, (x, -6, -3.8), K['nwht'], 0)
    h.box((.2, .2, .2), (0, 14.9, -2), K['nred'], 0); o = h.obj(M.Translation(at) @ M.Rotation(yaw, 4, 'Z') @ M.Scale(s, 4)); return o
PI = math.pi
def build():
    K = mats2(); proto = container(K); me = proto.data; bpy.data.objects.remove(proto)
    def box(x, y, z, rot=0, c=None): o = link(bpy.data.objects.new('stack', me)); o.location = (x, y, z+1.295); o.rotation_euler = (0, 0, math.radians(rot)); o.color = (*srgb(c or RN.choice(COLS)), 1); return o
    shops = {(1, 2): None, (-1, 1): None}                       # bays (side, row) left open at street level
    rows = list(np.arange(27.5, -48, -6.25)); base = rows.index(15.)
    for sx in (-1, 1):
        for i, y in enumerate(rows):
            k = i-base; top = RN.choice([5, 6, 7, 6])
            for lv in range(top):
                if lv == 0 and ((sx, k) in shops or (sx, k) in SHOPS): continue
                j = RN.uniform(-.07, .07)+(RN.choice([0, 0, .5, -.35]) if lv > 1 else 0); box(sx*(4.0+1.22+j), y+RN.uniform(-.1, .1), lv*2.6, RN.uniform(-.6, .6)+(180 if RN.random() < .5 else 0))
                if lv >= 1 and RN.random() < .62 and not (sx < 0 and lv == 1 and -21 < y < -9): windows(K, sx*1.0, y, lv*2.6+1.35, RN.choice([1, 2, 3]))
                if lv >= 1 and RN.random() < .3 and not (sx < 0 and lv <= 2 and -22 < y < -9): balcony(K, sx, y, lv*2.6+.06, RN.choice([2.6, 4., 5.2]))
            box(sx*6.9, y, 2.6*RN.choice([5, 6]), 0); box(sx*7.3, y, 0); box(sx*7.1, y, 5.2); box(sx*7.1, y, 10.4)
    f = Part('floor'); t = bmesh.new(); bmesh.ops.create_grid(t, x_segments=1, y_segments=1, size=1)
    for v in t.verts: v.co = V((v.co.x*40, v.co.y*110, 0))
    f.add(t, K['street'], M.Identity(4)).box((.3, 90, .02), (0, -8, .002), K['grate'], 0)
    for s in (-1, 1): f.box((1.45, 90, .1), (s*3.33, -8, .012), K['plate'] if False else K['street'], .02)
    f.obj()
    # services overhead: gantries, pipe runs, cable bundles, strings of lamps
    g = Part('gantry')
    for y in (9.5, 1.2, -7.2, -17.5, -30):
        truss(g, (-5.2, y, 10.9), (5.2, y, 10.9), .9, K['black'], 11)
        for sx in (-1, 1): truss(g, (sx*4.3, y, 10.4), (sx*4.3, y, 7.9), .5, K['black'], 3)
    for x, z, r in ((-3.55, 7.2, .13), (-3.3, 7.45, .07), (3.6, 7.6, .16), (3.3, 7.25, .06), (3.22, 7.42, .045), (-3.72, 4.9, .05), (3.74, 5.1, .06), (3.7, 4.95, .035)): g.cyl(r, r, 76, (x, -9, z), K['steel'] if r > .1 else K['rub'], .001, (90, 0, 0), 16)
    for sx in (-1, 1):
        for _ in range(16): y = RN.uniform(-34, 20); r = RN.choice([.035, .05, .08]); z = RN.uniform(4, 13); g.cyl(r, r, z, (sx*(3.9-r), y, z/2+.1), RN.choice([K['steel'], K['rub'], K['black']]), 0, seg=12); [g.box((r*3.4, r*3.4, .05), (sx*(3.9-r), y, zz), K['black'], 0) for zz in np.arange(1, z, 1.7)]
    for i in range(70):
        y = RN.uniform(-38, 20); z = RN.uniform(4.6, 13.5); s = RN.uniform(.3, 1.8); y2 = y+RN.uniform(-5, 5); n = RN.choice([1, 1, 2, 4])
        for k in range(n): q = V((0, RN.uniform(-.06, .06), RN.uniform(-.09, .09))); s2 = s*RN.uniform(.9, 1.2); g.tube([V((-4.05, y, z))+q, V((-2, y*.75+y2*.25, z-s2*.75))+q, V((0, (y+y2)/2, z-s2))+q, V((2, y*.25+y2*.75, z-s2*.75))+q, V((4.05, y2, z+RN.uniform(-.5, .5)))+q], RN.choice([.01, .014, .022]), K['rub'], 6, 6)
    for y, z, c in ((7.5, 4.9, 'norg'), (-3.0, 5.3, 'nyel'), (-15, 5.4, 'norg'), (-22, 4.8, 'ncyan')):       # festoon bulbs
        P = [V((-4, y, z)), V((-2, y+.5, z-.5)), V((0, y+.8, z-.7)), V((2, y+1.2, z-.5)), V((4, y+1.8, z))]; g.tube(P, .009, K['rub'], 6, 6)
        for u in np.linspace(.06, .94, 15): i = min(3, int(u*4)); p = P[i].lerp(P[i+1], u*4-i); g.cyl(.022, .022, .05, p-V((0, 0, .04)), K['black'], 0, seg=8).cyl(.026, .018, .06, p-V((0, 0, .09)), K[c], .006, seg=10)
    # the sniper's catwalk, left
    for y0, y1 in ((-20, -11.5),):
        g.box((1.5, y1-y0, .07), (-4.15, (y0+y1)/2, 5.15), K['grate'], .004)
        for y in np.arange(y0, y1+.1, 1.7): beam(g, (-3.36, y, 5.15), (-3.36, y, 6.2), .045, K['yellow']); beam(g, (-3.4, y, 5.1), (-4.9, y, 4.3), .06, K['black'])
        for z in (5.7, 6.2): beam(g, (-3.36, y0, z), (-3.36, y1, z), .045, K['yellow'])
    g.obj()
    # shops
    for (sx, k), (tint, sg, kind, e) in SHOPS.items(): y = rows[base+k]; shop(K, sx, y-1.45, 2.9, tint, sg, kind, e); shop(K, sx, y+1.6, 2.9, tint if kind != 'bar' else '#ff5a8c', (sg+5) % 16, 'shelves', e*.7)
    # blade signs climbing both walls
    i = 0; 
    for sx in (-1, 1):
        y = 23 if sx < 0 else 21.4
        while y > -44:
            for z in (RN.uniform(3.9, 5.), RN.uniform(7.5, 9.5), RN.uniform(11.5, 14.5)):
                if RN.random() < .82 and not (sx < 0 and z < 7.2 and -21.5 < y < -9.5) and not (sx > 0 and z < 5.2 and -5.4 < y < .6): blade(K, i % 30, sx, y+RN.uniform(-.7, .7), z, RN.choice([2., 2.6, 3.2]), RN.uniform(.15, .8), i % 3 == 0); i += 1
            y -= RN.uniform(3.2, 4.6)
    for j, (sx, y, z, w) in enumerate(((-1, 17.8, 5.7, 3.4), (1, 12.6, 5.6, 3.8), (1, -7, 5.8, 3.6), (-1, -24.6, 3.3, 3.4), (1, -20, 3.2, 3.4), (-1, .8, 5.9, 4.2), (1, -31, 5.8, 4.4), (-1, -34, 6, 4.4))): fascia(K, (j*3+2) % 16, sx, y, z, w)
    for j in range(46):
        sx = RN.choice([-1, 1]); y = RN.uniform(-36, 20); 
        if any(s == sx and abs(rows[base+k]-y) < 3.6 for s, k in list(SHOPS)+list(shops)) or (sx > 0 and -4.6 < y < -.6): continue
        w = RN.uniform(.5, .8); q = j % 12; m = bpy.data.materials.get(f'poster {q}') or posterm(q); quad('poster', w, w*1.5, m, M.Translation((sx*(3.94-j*.0004), y, RN.uniform(1.1, 2.1))) @ side(sx) @ M.Rotation(RN.uniform(-.05, .05), 4, 'Y'))
    # street furniture; barriers, crates and drums sit where the fight needs them
    B = 'concrete_road_barrier_LOD1'
    for x, y, r in ((-2.2, -1.9, 4), (-.75, -11.3, -6), (3.2, .9, 82), (-3.4, 6.2, 88)): prop('concrete_road_barrier', [B], (x, y, 0), r)
    wc = ['wooden_military_crate']
    for x, y, z, r in ((2.35, -10.4, 0, 8), (2.3, -10.45, .43, 3), (3.35, -9.4, 0, 75), (-3.5, -5.3, .1, 92), (-3.45, -5.35, .53, 85), (3.4, 4.6, .1, 88)): prop('wooden_military_crate', wc, (x, y, z), r)
    for x, y, r, l in ((1.35, -10.1, 10, 'Barrel_01'), (3.45, -7.9, 60, 'Barrel_02'), (3.0, -7.4, 200, 'barrel_03'), (3.55, -7.0, 20, 'Barrel_01'), (-3.55, -7.5, 90, 'Barrel_01'), (-3.5, 3.1, 140, 'barrel_03'), (-3.0, 3.5, 30, 'Barrel_02'), (3.5, 7.5, 0, 'barrel_03'), (3.0, 7.9, 40, 'Barrel_01'), (-3.4, -13., 0, 'Barrel_02')): prop(l, [l], (x, y, .06), r)
    junk = [('trashbag', ['trashbag']), ('cardboard_box_01', ['cardboard_box_01']), ('plastic_crate_01', ['plastic_crate_01']), ('plastic_crate_02', ['plastic_crate_02']), ('plastic_crate_03', ['plastic_crate_03']), ('industrial_pastic_container', ['industrial_pastic_container']), ('metal_trash_can', ['metal_trash_can_rust']), ('plastic_monobloc_chair_01', ['plastic_monobloc_chair_01']), ('propane_tank', ['propane_tank']), ('metal_stool_02', ['metal_stool_02'])]
    for _ in range(95):
        sx = RN.choice([-1, 1]); y = RN.uniform(-36, 24); 
        if any(s == sx and abs(rows[base+k]-y) < 3. for s, k in SHOPS) and RN.random() < .7: continue
        l, nm = RN.choice(junk); x = sx*RN.uniform(3.1, 3.7); prop(l, nm, (x, y, .062), RN.uniform(0, 360)); 
        if l.startswith(('plastic_crate', 'cardboard')) and RN.random() < .6: prop(l, nm, (x+.03, y, .062+(.27 if l != 'cardboard_box_01' else .34)), RN.uniform(0, 360))
    prop('portable_generator', ['portable_generator'], (3.4, -5.9, .06), 85); prop('utility_box_01', ['utility_box_01_box_low'], (3.7, 2.6, .06), -90); prop('steel_frame_shelves_01', ['steel_frame_shelves_01'], (-3.72, -7.1, .06), 90); prop('WetFloorSign_01', ['WetFloorSign_01'], (-2.7, 5.1, .06), 30)
    for y in np.arange(20, -36, -3.1):
        for sx in (-1, 1):
            if RN.random() < .75: prop('exterior_aircon_unit', ['exterior_aircon_unit_rusted'], (sx*3.8, y+RN.uniform(-1, 1), RN.choice([3.6, 6.1, 8.7, 11.3])+RN.uniform(-.2, .3)), 90 if sx < 0 else -90)
    for sx, y, z in ((1, 13, 5.3), (1, 13, 9.3), (-1, -27, 5.3), (-1, -27, 9.3)): prop('modular_fire_escape', ['modular_fire_escape_stairs', 'modular_fire_escape_platform_middle', 'modular_fire_escape_railing_middle'], (sx*3.4, y, z), 90 if sx < 0 else -90)
    v = panel('vend', 'vend.png', 3.2)
    for sx, y in ((-1, 5.0), (-1, -9.6), (1, 9.2), (1, -13.8), (-1, 14.6)):
        X = M.Translation((sx*3.62, y, .06)) @ side(sx); h = Part('vend'); h.box((1.05, .7, 1.95), (0, .1, .98), RN.choice([K['nred'] if False else K['tarp'], K['wetblk']]), .04); h.obj(X); quad('vend', .95, 1.66, v, X @ M.Translation((0, -.262, 1.02))); lamp(f'vend {y}', 'AREA', X @ V((0, -.4, 1.1)), X @ V((0, -2, .3)), (.25, .8, 1.), 22, .9, sy=1.5)
    # sodium pendants
    for x, y, z in ((.9, 5.4, 7.2), (-.9, -4.1, 7.3), (.8, -12.6, 7.7), (-.7, -21, 7.4)):
        prop('hanging_industrial_lamp', ['hanging_industrial_lamp'], (x, y, z), 0, 1.7); p = Part('bulb'); p.cyl(.2, .2, .02, (x, y, z-2.2), K['sodium'], 0); p.cyl(.012, .012, 3.4, (x, y, z+1.7), K['rub'], 0, seg=8); p.obj(); lamp(f'sodium {y}', 'SPOT', (x, y, z-2.25), (x, y, 0), srgb('#ff8a30'), 620, .16, 120, .6)
    prop('overhead_crane', ['overhead_crane', 'overhead_crane_winch'], (0, -14.2, 11.6), 0)
    # Ledgerline board
    s = Part('ad frame'); X = M.Translation((3.9, -2.6, 2.65)) @ side(1); s.box((3.5, .16, 2.05), (0, .06, 0), K['wetblk'], .02).box((3.5, .3, .06), (0, -.03, 1.05), K['steel'], .01).box((3.3, .02, .03), (0, -.05, -.975), K['teal'], 0); s.obj(X)
    q = quad('ad', 3.3, 1.86, screen('ad clean', AD+'ad_31.png', 2.4), X @ M.Translation((0, -.03, 0))); screen('ad holed 31', AD+'ad_31_holes.png', 2.4); screen('ad holed 32', AD+'ad_32_holes.png', 2.4); lamp('ad light', 'AREA', (3.7, -2.6, 2.6), (0, -2.6, .8), srgb('#6fe6ee'), 70, 3.2, sy=1.7)
    stall(K); hostel(K); vista(K); ship(K, (1.5, -34, 25), 1., .1)
    lamp('hollow L', 'AREA', (-3, -8, 22), (0, -8, 0), srgb('#2a4a9a'), 900, 7, sy=70)
    world((.0015, .0025, .006), 1.); return K
SHOPS = {(-1, 3): ('#ffb060', 1, 'bar', 80), (1, 0): ('#7ff0ff', 6, 'shelves', 60), (-1, -1): ('#ff70b0', 4, 'shelves', 60), (1, 5): ('#ffd080', 9, 'bar', 70), (-1, 7): ('#80c0ff', 12, 'shelves', 60), (1, 8): ('#ff8050', 15, 'shelves', 70), (1, -2): ('#ffb060', 3, 'bar', 60)}
def posterm(i):
    m = mat(f'poster {i}'); n = NT(m); ob = n('TexCoord'); t = n.img(TXD+f'poster_{i}.png', ob.outputs['UV']).outputs[0]; e = n.ramp(n.noise(ob.outputs['Object'], 5, 8, .75), .37, .42); n('OutputMaterial', {0: n('MixShader', {0: e, 1: n('BsdfTransparent'), 2: n('BsdfPrincipled', {'Base Color': t, 'Roughness': .35})})}); return m
def stall(K):
    LM = mat('paper lantern'); n = NT(LM); z_ = n('SeparateXYZ', {0: n('TexCoord').outputs['Object']}).outputs[2]; fw = n('LayerWeight', {'Blend': .35}).outputs['Facing']; hot = n.math('MULTIPLY', n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', z_, 1.9)), 0, .17, 1., .22), n.math('SUBTRACT', 1.05, fw))
    n('OutputMaterial', {0: n('Emission', {0: n.mix(hot, (.75, .03, .01), (1., .22, .05)), 1: n.math('MULTIPLY_ADD', hot, 5., .3)})}); LM.cycles.emission_sampling = 'NONE'
    s = Part('stall'); s.box((1.9, 5.6, .06), (5.0, 2.5, 2.52), K['black'], .01).box((.06, 5.6, 2.55), (6.1, 2.5, 1.27), K['tile'], 0).box((.7, 3.4, .06), (4.1, 3.9, 1.02), K['steel'], .01).box((.06, 3.4, 1.0), (3.85, 3.9, .5), K['corr'], .01)
    t = bmesh.new(); v = [t.verts.new(c) for c in ((4.1, .1, 2.6), (4.1, 5.3, 2.6), (2.95, 5.3, 2.18), (2.95, .1, 2.18))]; t.faces.new(v); s.add(t, pbr('awning', 'terry_cloth', 1.2, srgb('#8a1a24'), coords='Object'), M.Identity(4))
    for y in np.arange(.5, 5.2, .78): s.lathe([(.05, .17)]+[(.05+.1*math.sin(a)**.7+.004*math.cos(a*34), .16*math.cos(a)) for a in np.linspace(.12, 3.02, 34)]+[(.05, -.17)], (3.0, y, 1.93), LM, seg=28).cyl(.056, .056, .03, (3., y, 2.1), K['black'], .004).cyl(.056, .056, .03, (3., y, 1.765), K['black'], .004)
    for i in range(14): s.cyl(.05, .04, .1, (5.9, 1.+i*.23, 1.35+.4*(i % 3)), K['bed'], .004, seg=16)
    s.box((.3, 4., .03), (5.9, 2.6, 1.28), K['steel'], .004).box((.3, 4., .03), (5.9, 2.6, 1.68), K['steel'], .004).box((.05, 3.2, .05), (5.4, 2.8, 2.45), K['nwht'], 0); s.obj()
    lamp('stall', 'AREA', (4.9, 2.7, 2.4), (3.2, 2.7, .6), srgb('#ff9a48'), 95, 1.2, sy=3.6); text('NOODLES', (3.8, 2.7, 3.02), (90, 0, -90), .46, K['nmag'], .012)
    for y in (3.0, 3.9, 4.8): prop('metal_stool_01', ['metal_stool_01'], (3.35, y, .06), y*50)
def hostel(K):
    s = Part('hostel')
    for i in range(4):
        for j in range(2):
            y = 11.3-i*1.42; z = .72+j*1.22; s.box((.2, 1.3, 1.1), (-4.0, y, z), K['bed'], .1).box((.05, .96, .76), (-3.9, y, z), K['wetblk'], .02).box((.03, .84, .64), (-3.875, y, z), [K['window'], K['nvio'] if False else K['wetblk'], K['window'], K['wetblk']][(i*3+j) % 4], .02).box((.02, .3, .02), (-3.88, y, z+.46), K['teal'], 0)
    s.box((2.4, 6., 2.6), (-5.35, 9.2, 1.3), K['wetblk'], .02); s.obj(); text('BEDS', (-3.8, 9.2, 3.35), (90, 0, 90), .6, K['ncyan'], .012); lamp('hostel', 'AREA', (-3.7, 9.2, 1.4), (0, 9.2, 1), srgb('#ffb060'), 26, 5, sy=2)
if __name__ == '__main__':
    reset(); build()
    for o in bpy.data.objects: o['set'] = 1
    bpy.ops.file.make_paths_absolute(); bpy.ops.wm.save_as_mainfile(filepath=SP+'/build/set.blend', compress=True); print('OBJ', len(bpy.data.objects), 'polys', sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'lights', sum(o.type == 'LIGHT' for o in bpy.data.objects))
