import sys, gzip; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
import glob
from gear import *
from plates import *
TG = SP+'/mpfb/mpfb2-master/src/mpfb/data/targets/'
def base(macro, targets):
    HS, TS = mpfb(); d = TS.get_default_macro_info_dict(); d.update(macro); d['race'] = macro.get('race', dict(caucasian=1., asian=0., african=0.))
    b = HS.create_human(macro_detail_dict=d, scale=.1)
    for t, w in targets.items():
        dd, n = t.split('/')
        for nn in ((('l-'+n[2:], 'r-'+n[2:])) if n.startswith('*-') else (n,)): TS.load_target(b, TG+f'{dd}/{nn}.target.gz', weight=w, name=nn)
    return HS, TS, b
def skin(b, tex, tone=(1, 1, 1), rough=.5, sss=.12, red=.25, tired=0.):
    m = mat('skin'); n = NT(m); uv = n('TexCoord').outputs['UV']; f = [x for x in glob.glob(f'{MH}/skins/{tex}/*') if x.lower().endswith(('png', 'jpg', 'tif')) and 'thumb' not in x and not any(k in os.path.basename(x).lower() for k in ('norm', 'nrm', 'spec', 'bump', '_n.'))]; print('SKIN', f); f = sorted(f, key=lambda x: ('diff' not in x.lower(), x))[0]
    im = n.img(f, uv).outputs[0]; col = n('HueSaturation', {'Saturation': .92, 'Color': im}).outputs[0]; col = n.mix(1., col, tone, 'MULTIPLY')
    # blotchy colour breakup and broken capillaries keep it from looking like plastic
    ob = n('TexCoord').outputs['Object']
    bl = n.ramp(n.noise(ob, 22, 5, .7), .45, .7); col = n.mix(n.math('MULTIPLY', bl, red), col, (.62, .2, .15), 'MIX' if False else 'SOFT_LIGHT')
    sp = n.ramp(n.noise(ob, 160, 2, .5), .62, .72); col = n.mix(n.math('MULTIPLY', sp, .22), col, (.35, .16, .1), 'MULTIPLY')
    pores = n('TexVoronoi', {'Vector': ob, 'Scale': 620.}).outputs[0]; fine = n.noise(ob, 260, 4, .65); lum = n('RGBToBW', {0: im}).outputs[0]
    h = n.math('ADD', n.math('MULTIPLY', pores, .35), n.math('MULTIPLY', fine, .5)); h = n.math('ADD', h, n.math('MULTIPLY', lum, 2.2))
    bp = n('Bump', {'Strength': .75, 'Distance': .0014, 'Height': h}).outputs[0]; sweat = n.math('MULTIPLY', n.ramp(n.noise(ob, 420, 3, .6), .56, .66), n.ramp(n.noise(ob, 26, 3), .42, .6))
    r = n.math('ADD', n.ramp(n.noise(ob, 35, 3), .3, .7, rough-.1, rough+.1), n.math('MULTIPLY', pores, .06)); r = n.math('SUBTRACT', r, n.math('MULTIPLY', sweat, .2))
    p = n('BsdfPrincipled', {'Base Color': col, 'Roughness': r, 'Subsurface Weight': sss, 'Subsurface Radius': (1., .35, .18), 'Subsurface Scale': .006, 'Normal': bp, 'Specular IOR Level': .45, 'Coat Weight': n.math('MULTIPLY', sweat, .35), 'Coat Roughness': .12})
    n('OutputMaterial', {0: p}); b.data.materials.clear(); b.data.materials.append(m); return m
def eyes(o, col, glow=None):
    m = mat('eye'); n = NT(m); pale = col == 'ice'; f = f'{MH}/eyes/materials/{col}_eye.png'; uv = n('TexCoord').outputs['UV']; c = n.img(f, uv).outputs[0]
    t_ = n.img(f, uv); p = n('BsdfPrincipled', {'Alpha': t_.outputs[1], 'Base Color': n('HueSaturation', {'Saturation': .45 if pale else 1.1, 'Value': 1.0, 'Color': c}).outputs[0], 'Roughness': .28, 'Coat Weight': 1., 'Coat Roughness': .02, 'Coat IOR': 1.38, 'Subsurface Weight': .05, 'Subsurface Scale': .004})
    n('OutputMaterial', {0: p}); o.data.materials.clear(); o.data.materials.append(m)
def alpha(o, tint=(1, 1, 1)):
    """brows, lashes: keep the asset's texture and alpha, retint"""
    im = next(i for s in o.material_slots for x in s.material.node_tree.nodes if x.type == 'TEX_IMAGE' and x.image for i in [x.image]); m = mat(o.name+' m'); n = NT(m); t = n('TexImage', image=im)
    p = n('BsdfPrincipled', {'Base Color': n.mix(1., t.outputs[0], tint, 'MULTIPLY'), 'Alpha': t.outputs[1], 'Roughness': .6}); n('OutputMaterial', {0: p}); o.data.materials.clear(); o.data.materials.append(m)
def wear(HS, b, path, kind='Clothes', sub=1, material=None):
    p = path if path.endswith('.mhclo') else glob.glob(f'{MH}/{path}/*.mhclo')[0]
    o = HS.add_mhclo_asset(p, b, asset_type=kind, subdiv_levels=sub, material_type='MAKESKIN')
    if material: o.data.materials.clear(); o.data.materials.append(material)
    for q in o.data.polygons: q.use_smooth = True
    return o
def head(HS, b, eyecol, brow, browtint=(.5, .4, .35)):
    e = wear(HS, b, 'eyes/high-poly', 'Eyes'); eyes(e, eyecol)
    br = wear(HS, b, f'eyebrows/{brow}', 'Eyebrows'); alpha(br, browtint); l = wear(HS, b, 'eyelashes/eyelashes02', 'Eyelashes'); alpha(l, (.3, .25, .2))
    wear(HS, b, 'teeth/teeth_base', 'Teeth'); return e

def worn(bare=(.42, .4, .38), amount=1., dirt=.7):
    """extra() hook: paint rubbed to bare metal on edges, grime in the cavities"""
    def f(c):
        n, p = c['n'], c['p']; ob = n('TexCoord').outputs['Object']; pt = n('NewGeometry').outputs['Pointiness']
        bv = n('Bevel', {'Radius': .006}, samples=3).outputs[0]; g = n('NewGeometry').outputs['Normal']
        ed = n.math('SUBTRACT', 1., n('VectorMath', {0: bv, 1: g}, operation='DOT_PRODUCT').outputs['Value']); ns = n.noise(ob, 28, 6, .7)
        e = n.ramp(n.math('ADD', n.math('MULTIPLY', ed, 7.*amount), n.math('MULTIPLY', ns, .9)), .62, .74); scr = n.ramp(n.noise(n('Mapping', {0: ob, 'Scale': (14, 90, 40)}).outputs[0], 3, 5, .75), .66, .7); e = n.math('MAXIMUM', e, n.math('MULTIPLY', scr, .55))
        dk = n.ramp(n.noise(ob, 7, 6, .7), .42, .68); col = n.mix(n.math('MULTIPLY', dk, dirt), c['col'], (.09, .06, .045), 'MULTIPLY' if dirt < .3 else 'MIX')
        c['col'] = n.mix(e, col, bare); n.t.links.new(n.math('MULTIPLY', e, .95), p.inputs['Metallic'])
        n.t.links.new(n('Mix', {0: e, 2: n.math('ADD', c['rough'], n.math('MULTIPLY', dk, .2)), 3: .3}).outputs[0], p.inputs['Roughness'])
    return f
def only(b, extra=.0):
    """hide body skin that clothing covers"""
    vg = b.vertex_groups.new(name='seen'); idx = {g.index for g in b.vertex_groups if g.name.startswith(('head', 'neck_01', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky'))}; nz = b.parent.pose.bones['neck_01'].head.z-.06-extra
    vg.add([v.index for v in b.data.vertices if sum(g.weight for g in v.groups if g.group in idx) > .3 or (v.co.z > nz and abs(v.co.x) < .13)], 1., 'REPLACE')
    m = b.modifiers.new('seen', 'MASK'); m.vertex_group = 'seen'; b.modifiers.move(len(b.modifiers)-1, 0); s = b.modifiers.new('sub', 'SUBSURF'); s.levels = 1; s.render_levels = 2
def gloves(b, m):
    b.data.materials.append(m); k = len(b.data.materials)-1; idx = {g.index for g in b.vertex_groups if g.name.startswith(('hand', 'thumb', 'index', 'middle', 'ring', 'pinky'))}
    on = {v.index for v in b.data.vertices if sum(g.weight for g in v.groups if g.group in idx) > .3}
    for f in b.data.polygons:
        if all(v in on for v in f.vertices): f.material_index = k
def eyeobj(): return next(o for o in bpy.data.objects if 'high-poly' in o.name)
KK = {}
def kit():
    """shared hard-surface materials"""
    KK.update(steel=pbr('gun steel', 'metal_plate' if False else 'rusty_metal_04', 3., rough=(.1, .75), metal=1., coords='Object', bump=.4, sat=.35, val=.55, extra=worn((.5, .49, .47), 1.)), black=pbr('black polymer', 'hangar_concrete_floor', 4., (.35, .36, .4), rough=(.2, .7), metal=0., coords='Object', bump=.5, extra=worn((.22, .22, .23), .8, .2)),
        paint=pbr('rust paint', 'green_metal_rust', 2.6, (1.35, .5, .2), rough=(.2, .8), metal=0., coords='Object', bump=.8, sat=.25, val=2.2, extra=worn((.45, .43, .4), 1.6, .9)), brass=pbr('brass', 'rusty_metal_04', 3., (1., .7, .32), rough=(.1, .6), metal=1., coords='Object', bump=.3, sat=.3, val=1.2),
        leather=pbr('strap leather', 'fabric_leather_02', 6., (.3, .24, .2), rough=(.3, .9), coords='Object'), rubber=pbr('rubber', 'hangar_concrete_floor', 6., (.3, .3, .32), rough=(.35, .75), coords='Object'), teal=emit('arc teal', srgb('#46f0dc'), 14), tealdim=emit('arc teal dim', srgb('#2fd8c8'), 5), trace=emit('trace', srgb('#8a50ff'), 2.5), lilac=emit('sigil', srgb('#9a5cff'), 12), cell=emit('power cell', srgb('#ff4a1c'), 4), red=emit('lens red', srgb('#ff2418'), 9), amber=emit('ember', srgb('#ff8a2a'), 9), iris=emit('iris', srgb('#a060ff'), 2.4)); return KK
def rusty_gear(r, K, h):
    P = lambda b: r.matrix_world @ r.pose.bones[b].head
    for sd, x in (('l', 1), ('r', -1)):
        mx, L = bonemx(r, 'lowerarm_'+sd, (0, -.3, 1)); g = Part('gauntlet '+sd)
        g.lathe([(.062, L*.22), (.078, L*.2), (.086, L*.26), (.083, L*.42), (.079, L*.44), (.079, L*.5), (.083, L*.52), (.088, L*.7), (.083, L*.72), (.083, L*.77), (.09, L*.79), (.097, L*1.0), (.09, L*1.03), (.07, L*1.0)], m=K['paint'], seg=56)
        for z in (.47, .745): g.lathe([(.0805, L*z-.006), (.0815, L*z), (.0805, L*z+.006)], m=K['tealdim'], seg=48)
        g.box((.085, .05, L*.52), (0, .095, L*.6), K['steel'], .008, taper=(.8, 1)).box((.05, .03, L*.3), (0, .125, L*.62), K['paint'], .006).cyl(.022, .026, .07, (0, .112, L*.92), K['steel']).cyl(.015, .015, .012, (0, .112, L*.92+.037), K['teal'], 0)
        for a in (-55, 55, 125, -125):
            c, s_ = math.sin(math.radians(a)), math.cos(math.radians(a)); g.cyl(.009, .009, L*.5, (c*.1, s_*.1, L*.62), K['steel']).cyl(.013, .013, L*.22, (c*.1, s_*.1, L*.5), K['brass'])
        g.tube([(x*.05, .1, L*.3), (x*.085, .075, L*.2), (x*.07, .03, L*.05), (x*.05, .05, -L*.1)], .008, K['rubber']).bolts([(.09*math.sin(a), .09*math.cos(a), L*.97) for a in np.linspace(.6, 5.7, 9)], .006, K['steel'])
        g.obj(mx, r, 'lowerarm_'+sd)
        mh, l2 = bonemx(r, 'hand_'+sd, (0, -.3, 1)); k = Part('knuckle '+sd); k.box((.105, .022, .07), (0, .03, .045), K['paint'], .008, taper=(.9, 1)).box((.11, .03, .035), (0, .03, .095), K['steel'], .008)
        for i in range(4): k.cyl(.008, .006, .012, (-.038+i*.025, .047, .095), K['steel'], .002, (-90, 0, 0), 8)
        k.obj(mh, r, 'hand_'+sd)
        ma, l3 = bonemx(r, 'upperarm_'+sd, (0, 0, 1)); p = V((0, 0, 1))
        s = Part('pauldron '+sd); R0 = M.Translation(P('upperarm_'+sd)+V((x*.025, 0, .0))) @ M.Rotation(x*math.radians(38), 4, 'Y')
        s.dome(.135, (0, 0, -.01), K['paint'], 0, 72, .012, (1.05, 1.12, 1)).dome(.147, (0, 0, -.02), K['steel'], 58, 80, .01, (1.05, 1.12, 1)).lathe([(.05, .118), (.052, .124), (.03, .128), (.001, .129)], m=K['steel']).bolts([(.108*math.cos(a)*1.05, .108*math.sin(a)*1.12, .072) for a in np.linspace(0, 6.28, 11)[:-1]], .007, K['steel'])
        s.box((.012, .1, .03), (x*.1, 0, .088), K['steel'], .004, rot=(0, x*48, 0)); s.obj(R0, r, 'upperarm_'+sd)
    c3 = P('spine_03'); nk = P('neck_01'); zc = (c3.z*.45+nk.z*.55)-.045; fy = min((o.matrix_world @ v.co).y for o in bpy.data.objects if 'jupiter' in o.name for v in o.data.vertices if abs((o.matrix_world @ v.co).x) < .05 and abs((o.matrix_world @ v.co).z-zc) < .04); by = max((o.matrix_world @ v.co).y for o in bpy.data.objects if 'jupiter' in o.name for v in o.data.vertices if abs((o.matrix_world @ v.co).x) < .1 and abs((o.matrix_world @ v.co).z-zc) < .06)
    ch = Part('arc reactor'); ch.lathe([(.075, 0), (.075, .02), (.066, .028), (.052, .024), (.05, .012), (.001, .012)], m=K['steel']).lathe([(.047, .014), (.045, .019), (.034, .019), (.032, .014)], m=K['teal']).lathe([(.03, .013), (.03, .026), (.022, .03), (.001, .03)], m=K['paint'])
    for a in range(6): ch.box((.012, .03, .012), (.047*math.cos(a*1.047), .047*math.sin(a*1.047), .022), K['steel'], .002, rot=(0, 0, a*60-90))
    ch.obj(M.Translation((0, fy+.012, zc)) @ M.Rotation(math.radians(98), 4, 'X'), r, 'spine_03')
    bk = Part('power pack'); bk.box((.27, .13, .3), (0, .06, .0), K['paint'], .02, taper=(.85, .9)).box((.2, .05, .2), (0, .14, -.01), K['steel'], .01)
    for x in (-1, 1): bk.cyl(.045, .045, .3, (x*.15, .08, .02), K['steel']).cyl(.048, .048, .04, (x*.15, .08, -.06), K['paint']).cyl(.048, .048, .04, (x*.15, .08, .1), K['paint']).cyl(.026, .03, .16, (x*.085, .1, .22), K['steel']).cyl(.024, .024, .005, (x*.085, .1, .301), K['amber'], 0).tube([(x*.13, .1, -.13), (x*.2, .06, -.2), (x*.2, -.05, -.16), (x*.15, -.14, -.12)], .013, K['rubber'])
    for i in range(5): bk.box((.15, .012, .012), (0, .168, -.07+i*.032), K['tealdim'] if i == 2 else K['black'], .002)
    bk.obj(M.Translation((0, by-.02, zc-.03)), r, 'spine_03')
    hp = P('pelvis'); hy = [(o.matrix_world @ v.co) for o in bpy.data.objects if 'jupiter' in o.name or 'cargo' in o.name for v in o.data.vertices if abs((o.matrix_world @ v.co).z-hp.z-.03) < .03]; rx, ry0, ry1 = max(v.x for v in hy if abs(v.x) < .35), min(v.y for v in hy), max(v.y for v in hy)
    bl = Part('belt'); cy = (ry0+ry1)/2; sy = (ry1-ry0)/2+.012; sx = min(rx, .24)+.012; bl.lathe([(1, -.028), (1.03, -.024), (1.03, .024), (1, .028)], (0, cy, 0), K['leather'], scale=(sx, sy, 1), seg=64).box((.075, .025, .062), (0, cy-sy*1.04, 0), K['brass'], .006)
    for a in (35, 62, 118, 145, 215, 250, 290, 325): bl.box((.055, .045, .085), (sx*1.1*math.sin(math.radians(a)), cy-sy*1.1*math.cos(math.radians(a)), -.025), K['leather'], .01, rot=(0, 0, a)).box((.058, .05, .03), (sx*1.1*math.sin(math.radians(a)), cy-sy*1.1*math.cos(math.radians(a)), .012), K['leather'], .008, rot=(0, 0, a))
    bl.obj(M.Translation((0, 0, hp.z+.03)), r, 'pelvis')
    goggles(r, K, h, .36)
def goggles(r, K, h, up=.36):
    g = Part('goggles'); z = h.E.z+h.u*up*1.25; 
    def surf(x, z, off=.0):
        q = h.bvh.ray_cast(V((x, h.E.y-.3, z)), V((0, 1, 0))); return q[0]-V((0, off, 0)), q[1]
    for x in (-1, 1):
        p, nn = surf(x*h.u*.3, z, .006); nn = (nn+V((0, -1.2, .25))).normalized(); q = nn.to_track_quat('Z', 'Y').to_matrix().to_4x4(); q.translation = p; t = Part('x'); a = h.u*.235
        for prof, m in (([(a*1.05, -.012), (a*1.12, .0), (a*1.12, .012), (a*1.0, .02), (a*.86, .02), (a*.82, .012)], K['brass']), ([(a*1.0, -.02), (a*1.08, -.01), (a*1.05, -.004)], K['rubber'])):
            tb = Part('y'); 
            t2 = bmesh.new(); seg = 40; rings = [[t2.verts.new((rr*math.cos(i/seg*6.28318), rr*math.sin(i/seg*6.28318), zz)) for i in range(seg)] for rr, zz in prof]
            for A_, B_ in zip(rings, rings[1:]):
                for i in range(seg): t2.faces.new((A_[i], A_[(i+1) % seg], B_[(i+1) % seg], B_[i]))
            t2.normal_update(); g.add(t2, m, q)
        t3 = bmesh.new(); bmesh.ops.create_uvsphere(t3, u_segments=32, v_segments=12, radius=a*.85); g.add(t3, K['glass'], q @ M.Translation((0, 0, .008)) @ M.Diagonal((1, 1, .22, 1)))
    g.box((h.u*.18, .012, .012), surf(0, z, .012)[0], K['brass'], .003)
    c0 = V((0, h.E.y+.09, z)); AN = np.linspace(36, 324, 41); RR = []
    for a in AN:
        d = V((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)); q = h.bvh.ray_cast(c0+d*.4, -d); RR.append((q[0]-c0).length if q[0] and (q[0]-c0).length < .16 else np.nan)
    RR = np.array(RR); ok = ~np.isnan(RR); RR = np.interp(AN, AN[ok], RR[ok]); RR = np.maximum(RR, np.convolve(np.pad(RR, 3, 'edge'), np.ones(7)/7, 'valid')) 
    pts = [c0+V((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0))*(q+.0035)+V((0, 0, .012*math.sin(math.radians(a/2)))) for a, q in zip(AN, RR)]
    t = bmesh.new(); rings = [[t.verts.new(p+V((0, 0, dz))+((p-V((0, h.E.y+.09, p.z))).normalized()*o)) for dz, o in ((-.014, 0), (-.014, .004), (.014, .004), (.014, 0))] for p in pts]
    for A_, B_ in zip(rings, rings[1:]):
        for i in range(4): t.faces.new((A_[i], B_[i], B_[(i+1) % 4], A_[(i+1) % 4]))
    bmesh.ops.recalc_face_normals(t, faces=t.faces); g.add(t, K['leather'], M.Identity(4)); g.obj(None, r, 'head')
def tie(C, h):
    """gather the beard below the chin through a brass ring, let it flare again"""
    d = (h.chin.z-C[:, :, 2])/h.u; ax = np.array([0, h.chin.y-.012]); w = np.interp(d, [0, .25, .62, .72, 1., 1.6], [1, .85, .3, .3, .52, .5]); C[:, :, 0] = C[:, :, 0]*w; C[:, :, 1] = ax[1]+(C[:, :, 1]-ax[1])*np.minimum(1, w*1.15); return C
def rusty():
    HS, TS, b = base(dict(gender=1., age=.8, muscle=.95, weight=.78, height=.12, proportions=.35), {
        'head/head-scale-horiz-incr': .55, 'head/head-scale-depth-incr': .4, 'head/head-scale-vert-incr': .25, 'head/head-square': .5, 'head/head-age-incr': .5,
        'nose/nose-scale-horiz-incr': .7, 'nose/nose-volume-incr': .7, 'nose/nose-hump-incr': .6, 'nose/nose-point-width-incr': .5, 'nose/nose-width2-incr': .4, 'nose/nose-scale-vert-incr': .2,
        'forehead/forehead-nubian-decr': .2, 'eyebrows/eyebrows-trans-forward': .6, 'eyebrows/eyebrows-trans-down': .3, 'eyes/*-eye-push1-in': .3, 'eyes/*-eye-bag-incr': .6, 'eyes/*-eye-eyefold-angle-down': .4,
        'cheek/*-cheek-bones-incr': .5, 'cheek/*-cheek-volume-incr': .35, 'chin/chin-width-incr': .6, 'chin/chin-bones-incr': .5, 'ears/*-ear-scale-incr': .6, 'ears/*-ear-lobe-incr': .5, 'mouth/mouth-laugh-lines-in': .5,
        'neck/neck-scale-horiz-incr': .7, 'neck/neck-scale-depth-incr': .5, 'neck/neck-scale-vert-decr': .5, 'torso/torso-scale-horiz-incr': .75, 'torso/torso-scale-depth-incr': .45, 'torso/measure-shoulder-dist-incr': .4,
        'arms/*-lowerarm-muscle-incr': .8, 'arms/*-upperarm-muscle-incr': .5, 'hands/*-hand-scale-incr': .7, 'legs/measure-upperleg-height-decr': 1., 'legs/measure-lowerleg-height-decr': 1.})
    skin(b, 'old_caucasian_male', (1., .84, .75), .52, red=.55); r = HS.add_builtin_rig(b, 'game_engine'); head(HS, b, 'brown', 'eyebrow012', (.55, .42, .34)); K = kit()
    K['glass'] = mat('goggle glass'); n = NT(K['glass']); n('OutputMaterial', {0: n('BsdfPrincipled', {'Base Color': (.05, .03, .012, 1), 'Roughness': .06, 'Coat Weight': 1., 'Metallic': .3})})
    h = Head(b, r, eyeobj()); wear(HS, b, 'clothes/toigo_fisherman_sweater', material=pbr('sweater', 'knitted_fleece', 6., (.32, .27, .22), sat=.5)); wear(HS, b, 'clothes/cortu_cargo_pants', material=pbr('trousers', 'denim_fabric', 6., (.3, .26, .22), sat=.2))
    wear(HS, b, 'clothes/matcreator_mc-scifi-armor_jupiter7', sub=2, material=pbr('armour rust', 'green_metal_rust', 2.4, (1.35, .5, .2), rough=(.2, .8), metal=0., sat=.25, val=2.2, extra=worn((.45, .43, .4), 1.6, .9)))
    gloves(b, pbr('glove', 'brown_leather', 4., (.4, .32, .26))); only(b); rusty_gear(r, K, h)
    rng = np.random.default_rng(7); hm = hairmat('beard', (.20, .058, .016), (.075, .022, .009), .16, .4)
    lip = (h.chin.z-h.E.z)/h.u*.0-.66; cx = lambda x: np.abs(x)
    def m_beard(x, y, z):   # jaw and chin, sideburns; clear of the mouth
        side = S_(z*-1, .05, .4)*S_(cx(x), .5, .62)*(1-S_(y, 1.0, 1.12)); front = S_(-z, .78, .86); jaw = S_(-z, .42, .72)*S_(cx(x), .3, .46)*(1-S_(y, 1.05, 1.2)); neck = 1-S_(-z, 1.25, 1.5)
        return np.clip(np.maximum(np.maximum(side, front), jaw)*neck*(1-S_(y, 1.05, 1.2)), 0, 1)
    grow(h, 'beard', 34000, m_beard, lambda x, y, z: vec(x*.35, -.45*(1-S_(y, .2, .8)), -1.), lambda x, y, z: .022+.135*S_(-z, .5, .95)*(1-S_(cx(x), .15, .75)*.6)*(1-.5*S_(y, .4, .9)), hm, rng, 13, .42, .8, .5, 34, .62, .32, .00011, target=lambda C, x, y, z, g: tie(C, h))
    rg = Part('beard ring'); rg.lathe([(.0165, -.01), (.0195, -.009), (.0195, .009), (.0165, .01)], m=K['brass']).lathe([(.0197, -.003), (.0215, 0), (.0197, .003)], m=K['brass']); rg.obj(M.Translation((0, h.chin.y-.012, h.chin.z-h.u*.67)), r, 'head')
    def curl(C, x, y, z, g):
        t = np.linspace(0, 1, C.shape[1])[None]; s = np.sign(x)[:, None]; k = (np.abs(x)/.45)[:, None]; C[:, :, 0] += s*(.012+.02*k)*t**1.6; C[:, :, 2] += .022*k*t**2.6-.010*t*(1-k); C[:, :, 1] += .012*k*t**2; return C
    grow(h, 'moustache', 9000, lambda x, y, z: S_(-z, .42, .5)*(1-S_(-z, .62, .7))*(1-S_(cx(x), .4, .5))*(y < .62), lambda x, y, z: vec(np.sign(x)*(.5+cx(x)*1.6), -.3, -.8), lambda x, y, z: (.034+.05*cx(x)/.45)*rng.uniform(.45, 1.1, len(x)), hm, rng, 11, .3, .8, .3, 20, .45, .3, .00011, target=curl)
    grow(h, 'brows', 1100, lambda x, y, z: S_(z, .14, .18)*(1-S_(z, .27, .32))*S_(cx(x), .1, .17)*(1-S_(cx(x), .5, .6))*(y < .8), lambda x, y, z: vec(np.sign(x)*1., -.3, .25), lambda x, y, z: .02*np.ones_like(x), hm, rng, 6, .35, .8, .2, 14, .4, .1, .00017)
    grow(h, 'fringe', 15000, lambda x, y, z: S_(y, .85, 1.02)*S_(z, -.55, -.35)*(1-S_(z, .42, .62)), lambda x, y, z: vec(x*.2, .8, -.7), lambda x, y, z: .045*np.ones_like(x), hm, rng, 8, .3, .75, .35, 30, .5, .22, .00011)
    return b, r
def van():
    HS, TS, b = base(dict(gender=1., age=.5, muscle=.55, weight=.3, height=.68, proportions=.72), {
        'head/head-oval': .4, 'head/head-fat-decr': .8, 'cheek/*-cheek-bones-incr': .75, 'cheek/*-cheek-inner-decr': .6, 'cheek/*-cheek-volume-decr': .7, 'chin/chin-width-incr': .15, 'chin/chin-bones-incr': .6, 'chin/chin-prominent-incr': .3, 'chin/chin-height-incr': .2,
        'nose/nose-scale-horiz-decr': .2, 'nose/nose-greek-incr': .3, 'nose/nose-hump-incr': .4, 'nose/nose-scale-depth-incr': .2, 'eyes/*-eye-bag-incr': .7, 'eyes/*-eye-push1-in': .4, 'eyes/*-eye-corner2-down': .2, 'eyebrows/eyebrows-trans-down': .4, 'eyebrows/eyebrows-angle-down': .3, 'eyebrows/eyebrows-trans-forward': .5,
        'mouth/mouth-scale-horiz-incr': .1, 'mouth/mouth-angles-down': .3, 'mouth/mouth-upperlip-volume-decr': .6, 'mouth/mouth-lowerlip-volume-decr': .4, 'neck/neck-scale-vert-incr': .2})
    skin(b, 'mindfront_aksel_skin', (.82, .77, .78), .5, red=.2); r = HS.add_builtin_rig(b, 'game_engine'); head(HS, b, 'ice', 'eyebrow001', (.25, .2, .18)); K = kit(); h = Head(b, r, eyeobj())
    wear(HS, b, 'clothes/matcreator_mc-bodysuit-2021', material=pbr('bodysuit', 'poly_wool_herringbone', 9., (.12, .12, .15), sat=.2)); wear(HS, b, 'clothes/cortu_cargo_pants', material=pbr('trousers', 'fabric_leather_02', 5., (.16, .15, .17), rough=(.3, .9)))
    wear(HS, b, 'clothes/donitz_monk_robe', sub=2, material=pbr('coat', 'fabric_leather_02', 7., (.105, .1, .135), rough=(.12, .72), sat=.05, bump=.8)); only(b, .02)
    rng = np.random.default_rng(3); hm = hairmat('hair', (.018, .013, .011), (.045, .03, .024), .03, .28); cx = np.abs
    scalp = lambda x, y, z: S_(z-(.62-.35*S_(cx(x), .3, .62)-1.1*S_(y, .75, 1.25)), 0, .1)*S_(y, .12, .2)*(1-S_(-z, .62, .8))
    grow(h, 'top', 15000, lambda x, y, z: scalp(x, y, z)*S_(z, .42, .6), lambda x, y, z: vec(.55*np.sign(x+.18)*(.4+cx(x)), .95, .1), lambda x, y, z: .038+.05*S_(z, .6, .95), hm, rng, 9, .42, .72, .3, 55, .7, .1, .00015)
    grow(h, 'sides', 13000, lambda x, y, z: scalp(x, y, z)*(1-S_(z, .5, .68))*(cx(x) < .66), lambda x, y, z: vec(0*x, .8, -.6), lambda x, y, z: .009+.02*S_(z, .1, .5), hm, rng, 5, .3, .8, .2, 0, 0, .05, .00013)
    grow(h, 'stubble', 9000, lambda x, y, z: np.clip(S_(-z, .5, .75)*(1-S_(-z, 1.12, 1.3))*(1-S_(y, 1., 1.15))*(1-(cx(x) < .27)*(z > -.86)*(z < -.68)), 0, 1)*np.maximum(S_(cx(x), .2, .35), S_(-z, .8, .86)+(z > -.7)*(cx(x) < .3)*1.), lambda x, y, z: vec(0*x, -.1, -1.), lambda x, y, z: .0028*np.ones_like(x), hm, rng, 3, .5, .8, .2, 0, 0, 0, .00006)
    t = Part('talisman'); nk = r.matrix_world @ r.pose.bones['neck_01'].head; ro = next(o for o in bpy.data.objects if 'monk_robe' in o.name); zc = nk.z-.2; fy = min((ro.matrix_world @ v.co).y for v in ro.data.vertices if abs(v.co.x) < .05 and abs((ro.matrix_world @ v.co).z-zc) < .03)
    t.cyl(.042, .042, .012, m=K['black'], seg=6, bev=.003).cyl(.036, .036, .014, m=K['brass'], seg=6).cyl(.024, .024, .018, m=K['lilac'], seg=6, bev=.004)
    for a in range(3): t.box((.004, .075, .016), m=K['brass'], bev=.001, rot=(0, 0, a*60))
    t.obj(M.Translation((0, fy-.008, zc)) @ M.Rotation(math.radians(90), 4, 'X'), r, 'spine_03')
    ch = Part('chain'); 
    for x in (-1, 1): ch.tube([(x*.022, fy-.008, zc+.035), (x*.05, fy-.002, zc+.09), (x*.075, fy+.03, zc+.16), (x*.085, fy+.075, zc+.2)], .0028, K['brass'], 8)
    ch.obj(None, r, 'spine_03')
    ir = Part('iris')           # an augmented iris: broken rings of light, one eye brighter than the other
    for o_ in [eyeobj()]:
        for x in (-1, 1):
            vs = [o_.matrix_world @ v.co for v in o_.data.vertices if (o_.matrix_world @ v.co).x*x > 0]; fr = min(vs, key=lambda v: v.y); c_ = V((sum(v.x for v in vs)/len(vs), fr.y-.0006, sum(v.z for v in vs)/len(vs)))
            for rr, w_, seg_ in ((.0052, .00045, ((10, 130), (150, 250), (265, 350))), (.0038, .0003, ((40, 200), (230, 385)))):
                for a0, a1 in seg_: ir.tube([c_+V((rr*math.cos(math.radians(a)), .0004*(rr/.005)**2, rr*math.sin(math.radians(a)))) for a in np.linspace(a0, a1, 9)], w_, K['iris'], 6, 3)
    ir.obj(None, r, 'head')
    im = Part('temple implant')      # machine half of the pact: a socket at the temple, traces along the jaw
    for x, z in ((1, .18),):
        o_ = V((h.halfw*1.2, h.E.y+h.u*.62, h.E.z+h.u*z)); q = h.bvh.ray_cast(o_, V((-1, 0, 0))); m_ = q[1].to_track_quat('Z', 'Y').to_matrix().to_4x4(); m_.translation = q[0]; im.lathe([(.013, -.002), (.0135, .0025), (.01, .004), (.008, .002), (.001, .002)], m=K['steel']); im.lathe([(.0075, .0022), (.006, .0035), (.001, .0035)], m=K['lilac']); im.obj(m_, r, 'head')
    tr = Part('traces')
    for dz, dy in ((-.0, .0), (-.05, .05), (.05, -.04)):
        pts = []
        for i in range(9):
            t_ = i/8; q = h.bvh.find_nearest(V((h.halfw, h.E.y+h.u*(.66+dy+.18*math.sin(t_*2.6)), h.E.z+h.u*(.12+dz-t_*.95)))); pts.append(q[0]+q[1]*.0004)
        tr.tube(pts, 0.0006, K['trace'], 6, 3)
    tr.obj(None, r, 'head'); return b, r
def goon():
    HS, TS, b = base(dict(gender=1., age=.55, muscle=.8, weight=.55, height=.62, proportions=.55), {'torso/torso-scale-horiz-incr': .25})
    skin(b, 'middleage_caucasian_male'); r = HS.add_builtin_rig(b, 'game_engine'); head(HS, b, 'brown', 'eyebrow001'); K = kit(); h = Head(b, r, eyeobj())
    dk = pbr('fatigues', 'denim_fabric', 6., (.2, .2, .2), sat=.15); wear(HS, b, 'clothes/toigo_fisherman_sweater', material=dk); wear(HS, b, 'clothes/cortu_cargo_pants', material=dk)
    wear(HS, b, 'clothes/matcreator_mc-scifi-armor_jupiter7', sub=2, material=pbr('armour dark', 'green_metal_rust', 2.4, (.34, .33, .33), rough=(.2, .75), metal=0., sat=.12, val=1., extra=worn((.4, .39, .37), 1.1, .35)))
    wear(HS, b, 'clothes/donitz_monk_robe_hood', sub=2, material=pbr('hood', 'denim_fabric', 5., (.22, .2, .19), sat=.1)); gloves(b, pbr('glove', 'brown_leather', 4., (.14, .13, .13))); only(b)
    sk = K['rubber']; b.data.materials[0] = sk; vg = b.vertex_groups['seen']; vg.remove([v.index for v in b.data.vertices if v.co.z > h.chin.z-.02 and v.co.y < h.E.y+.1])
    for o in list(bpy.data.objects):
        if any(k in o.name for k in ('high-poly', 'eyebrow', 'eyelash', 'teeth')): bpy.data.objects.remove(o)
    with bpy.data.libraries.load(f'{MD}/old_gas_mask/old_gas_mask.blend') as (a, c): c.objects = ['old_gas_mask']
    g = c.objects[0]; bpy.context.scene.collection.objects.link(g); bm = bmesh.new(); bm.from_mesh(g.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -.185], context='VERTS'); vs = [v.co.copy() for v in bm.verts]; lo = [v for v in vs if v.z < -.165]; jc = V((0, sum(v.y for v in lo)/len(lo), -.175)); bm.to_mesh(g.data); bm.free()
    off = V((0, h.back+.018-max(v.y for v in vs), h.top+.008-max(v.z for v in vs))); T_ = M.Translation(off); g.matrix_world = T_; attach(g, r, 'head'); bv = BVHTree.FromPolygons([v.co for v in g.data.vertices], [p.vertices[:] for p in g.data.polygons])
    f = Part('filter'); R_ = M.Translation(jc) @ M.Rotation(math.radians(118), 4, 'X')
    f.lathe([(.02, -.012), (.024, -.004), (.024, .006), (.045, .01), (.05, .014), (.05, .02), (.047, .022), (.047, .034), (.05, .036), (.05, .046), (.046, .052), (.034, .053), (.032, .049), (.001, .049)], m=K['black'])
    for a in range(10): f.box((.004, .02, .004), (.02*math.cos(a*.628), .02*math.sin(a*.628), .05), K['steel'], .001, rot=(0, 0, math.degrees(a*.628)+90))
    f.obj(T_ @ R_, r, 'head'); le = Part('lens glow'); K['lens'] = emit('mask lens', srgb('#ff2a14'), 1.1)
    for x in (-1, 1):
        q = bv.ray_cast(V((x*.043, -.4, -.008)), V((0, 1, 0))); m_ = q[1].to_track_quat('Z', 'Y').to_matrix().to_4x4(); m_.translation = q[0]+q[1]*.0015
        t = bmesh.new(); bmesh.ops.create_circle(t, cap_ends=True, segments=32, radius=.0225); le.add(t, K['lens'], m_)
    le.obj(T_, r, 'head')
    hp = r.matrix_world @ r.pose.bones['pelvis'].head; bl = Part('rig'); bl.lathe([(1, -.024), (1.04, -.02), (1.04, .02), (1, .024)], m=K['leather'], scale=(.178, .135, 1), seg=64)
    for a in (28, 60, 300, 332, 150, 210): bl.box((.06, .045, .1), (.2*math.sin(math.radians(a)), -.157*math.cos(math.radians(a)), -.03), K['leather'], .008, rot=(0, 0, a)).box((.064, .05, .034), (.2*math.sin(math.radians(a)), -.157*math.cos(math.radians(a)), .015), K['leather'], .008, rot=(0, 0, a))
    bl.obj(M.Translation((0, hp.y-.01, hp.z+.04)), r, 'pelvis')
    gn = carbine(K); mx, L = bonemx(r, 'hand_r'); gn.matrix_world = M.Translation((-.75, -.35, 1.25)) @ M.Rotation(math.radians(90), 4, 'X') @ M.Rotation(math.radians(70), 4, 'Y'); return b, r
def carbine(K):
    """barrel along +Z, up is +Y, origin at the pistol grip"""
    g = Part('carbine'); s, k = K['steel'], K['black']
    g.box((.042, .062, .235), (0, .062, .055), k, .006).box((.036, .03, .22), (0, .1, .05), k, .005).box((.046, .012, .1), (0, .07, .07), s, .003).box((.03, .042, .1), (0, .0, -.012), k, .012, rot=(-72, 0, 0)).box((.032, .1, .042), (0, -.012, -.005), k, .011, rot=(16, 0, 0))
    g.box((.03, .13, .055), (0, -.005, .1), k, .006, rot=(-9, 0, 0)).box((.034, .022, .06), (0, -.074, .109), s, .004, rot=(-9, 0, 0)).tube([(0, .03, .025), (0, .0, .03), (0, -.004, .055), (0, .03, .07)], .003, s, 8)
    g.box((.05, .056, .2), (0, .072, .27), k, .008, taper=(.86, .88))
    for i in range(5):
        for x in (-1, 1): g.box((.004, .026, .018), (x*.0245, .072, .2+i*.034), K['cell'] if i % 2 == 0 else s, .002, rot=(0, 0, 0))
    g.cyl(.0105, .0105, .2, (0, .074, .44), s).cyl(.017, .017, .075, (0, .074, .545), s, .003).lathe([(.0172, .515), (.019, .519), (.0172, .523)], (0, .074, 0), s)
    for i in range(3): g.box((.037, .006, .01), (0, .074, .525+i*.018), k, .001)
    for i in range(13): g.box((.02, .006, .0075), (0, .119, -.04+i*.0165), s, .001)
    g.box((.026, .032, .085), (0, .14, .04), k, .006).cyl(.0165, .0165, .1, (0, .152, .04), k, .003).cyl(.0135, .0135, .003, (0, .152, .0905), K['red'], 0)
    g.box((.03, .034, .11), (0, .068, -.115), k, .008).box((.026, .016, .13), (0, .02, -.135), k, .006, rot=(-22, 0, 0)).box((.034, .125, .022), (0, .03, -.185), K['rubber'], .008).cyl(.012, .012, .14, (.026, .045, .29), s).cyl(.0125, .0125, .004, (.026, .045, .361), K['red'], 0)
    g.box((.024, .06, .026), (0, .018, .3), k, .008, rot=(-14, 0, 0)).bolts([(x*.0215, y, z) for x in (-1, 1) for y, z in ((.05, -.03), (.05, .14), (.085, .0))], .004, s, (0, 90, 0)); return g.obj()

def tone(o, name, m):
    for s in o.material_slots:
        if s.material and s.material.name.startswith(name): s.material = m
def find(k): return next(o for o in bpy.data.objects if k in o.name)
def drop(*ks):
    for o in list(bpy.data.objects):
        if any(o.name.startswith(k) for k in ks): bpy.data.objects.remove(o)
def slab(r0, w, drop=0., z0=.1, facets=3):
    """flat facets with a tight rounded crease, instead of a tube"""
    st = 2*w/facets
    def R(a, z): c = (round((a+w)/st-.5)+.5)*st-w; c = max(-w+st/2, min(w-st/2, c)); return r0*math.cos(math.radians(st/2))/math.cos(math.radians(a-c))-drop*max(0, -z/z0)**2
    return R
def limb(r, bone, up, bvh, far=.2): mx, L = bonemx(r, bone, up); return Fit(mx, bvh, far), L
def rusty3(b, r, K):
    """slab armour of a mining rig, cut down for one stubborn dwarf"""
    drop('pauldron'); arm = find('jupiter7'); sw = find('sweater'); arm.data.materials.clear(); arm.data.materials.append(K['under']); bv = surface([arm, sw, find('cargo')]); P, S, D, T_, A = K['paint'], K['steel'], K['dark'], K['tealdim'], K['amber']
    g = Part('cuirass'); F = Fit(torso(-.0), bv, .4); q = lambda x, *c: [(x*a, z) for a, z in c]
    for x in (1, -1):
        F.plate(g, q(x, (7, 1.075), (56, 1.085), (47, 1.225), (7, 1.245)), P, .02, .006, (0, 3, 2, 1), (12, 10)); F.rivets(g, ((.12, .1), (.85, .35), (.75, .9), (.12, .9)), .0065, S).block(g, .62, .52, (.045, .012, .012), D).block(g, .62, .42, (.045, .012, .012), D).block(g, .62, .62, (.045, .012, .012), D)
        if x < 0: chest = F.at(.55, .8, .0012)
        else: chest2 = F.at(.45, .2, .0012)
        F.plate(g, q(x, (60, 1.06), (96, 1.05), (88, 1.17), (54, 1.2)), D, .012, .004, (1, 2, 2, 1)); F.rivets(g, ((.3, .2), (.7, .8)), .005, S)
        for i, z in enumerate((1.0, .952, .904)): F.plate(g, q(x, (3, z+.004), (36-i*2, z+.008), (38-i*2, z+.05), (3, z+.046)), P if i != 1 else S, .014, .004+.002*i, (0, 1, 1, 0), (8, 5)); F.block(g, .55, .5, (.03, .01, .008), D if i != 1 else P)
        for i, z in enumerate((.99, .93)): F.plate(g, q(x, (42, z), (78, z+.004), (80, z+.05), (43, z+.054)), D, .01, .003, (1, 1, 1, 1), (8, 5))
        F.plate(g, q(x, (112, 1.06), (166, 1.05), (160, 1.24), (118, 1.24)), P, .014, .004, (1, 0, 0, 2)); g.tube([F.F @ V((x*.1, .16, 1.0)), F.F @ V((x*.17, .15, 1.03)), F.F @ V((x*.21, .06, 1.08)), F.F @ V((x*.2, -.05, 1.1))], .011, K['rubber'])
    g.box((.018, .02, .16), (0, F.F.translation.y-.205, .975), S, .004); g.obj(None, r, 'spine_03')
    decal('d_num', .075, .0375, chest, r, 'spine_03'); decal('d_txt', .07, .026, chest2, r, 'spine_03'); ar = find('arc reactor'); ar.matrix_basis = M.Translation((0, -.02, .008)) @ ar.matrix_basis
    for sd, x in (('l', 1), ('r', -1)):
        up = V((x*.35, 0, 1)); mx, L = bonemx(r, 'upperarm_'+sd, up); U = Fit(mx, bv, .2); g = Part('pauldron '+sd)
        lam = lambda r0, k: (lambda a, z: r0-.045*max(0, (-z-.0)/.075)**2*k-.012*abs(a/70)**3)
        for i, (z0, z1, r0, m_, w) in enumerate(((-.085, .04, .158, P, 74), (.03, .088, .147, S, 70), (.078, .134, .137, P, 64))):
            U.plate(g, ((-w, z0+.018*(i == 0)), (w, z0+.018*(i == 0)), (w-6, z1), (-w+6, z1)), m_, .014, 0, (4, 4, 2, 2) if not i else (2, 2, 2, 2), (18, 10), R=slab(r0+.008, w, .05 if not i else 0, .085), bev=.003, curl=.012); U.rivets(g, ((.02, .8), (.98, .8), (.34, .85), (.66, .85)) if not i else ((.17, .5), (.83, .5)), .0065, S if m_ is P else D)
            if i == 0: top = U.at(.5, .55, .0015); U.block(g, .17, .4, (.05, .055, .01), D, 0).block(g, .83, .4, (.05, .055, .01), D, 0)
            if i == 1: U.block(g, .5, .5, (.07, .008, .005), T_)
        g.obj(None, r, 'upperarm_'+sd); decal('d_haz' if sd == 'l' else 'd_num', .1, .028 if sd == 'l' else .05, top, r, 'upperarm_'+sd)
        W, L = limb(r, 'lowerarm_'+sd, (0, -.3, 1), None); g = Part('gauntlet shell '+sd); rr = lambda a, z: .108+.012*(z/L)
        W.plate(g, ((-62, L*.24), (62, L*.24), (50, L*.66), (-50, L*.66)), P, .012, 0, (4, 4, 2, 2), (18, 12), R=slab(.114, 62), bev=.003); W.rivets(g, ((.17, .2), (.83, .2), (.17, .8), (.83, .8)), .006, S); W.block(g, .5, .5, (.05, .06, .016), S, 0, taper=.8).block(g, .5, .5, (.03, .04, .02), D, .01)
        W.plate(g, ((-56, L*.69), (56, L*.69), (44, L*1.02), (-44, L*1.02)), S, .012, .002, (2, 2, 4, 4), (18, 10), R=slab(.116, 56), bev=.003); W.block(g, .33, .5, (.008, .05, .008), T_).block(g, .67, .5, (.008, .05, .008), T_)
        for a in (100, 180, -100): W.plate(g, ((a-30, L*.3), (a+30, L*.3), (a+26, L*.95), (a-26, L*.95)), D, .01, 0, (2, 2, 2, 2), (10, 8), R=lambda a, z: .1)
        g.obj(None, r, 'lowerarm_'+sd)
        W, L = limb(r, 'thigh_'+sd, (0, -1, 0), bv); g = Part('cuisse '+sd)
        W.plate(g, ((-50, L*.22), (50, L*.22), (42, L*.74), (-42, L*.74)), P, .014, .006, (2, 2, 2, 2)); W.rivets(g, ((.2, .15), (.8, .15), (.2, .85), (.8, .85)), .006, S).block(g, .5, .5, (.07, .05, .01), S, 0, taper=.85).block(g, .5, .5, (.045, .008, .012), A)
        for q0 in (90, -90): W.plate(g, ((q0-30, L*.2), (q0+30, L*.2), (q0+26, L*.7), (q0-26, L*.7)), D, .01, .004, (1, 1, 1, 1))
        g.obj(None, r, 'thigh_'+sd); W, L = limb(r, 'calf_'+sd, (0, -1, 0), bv); g = Part('greave '+sd)
        W.plate(g, ((-46, -L*.1), (46, -L*.1), (50, L*.14), (-50, L*.14)), S, .018, .008, (2, 2, 1, 1), (8, 6)); W.rivets(g, ((.2, .5), (.8, .5)), .008, D)
        W.plate(g, ((-52, L*.2), (52, L*.2), (40, L*.86), (-40, L*.86)), P, .016, .006, (1, 1, 3, 3), (10, 10)); W.block(g, .5, .35, (.03, .09, .012), S).block(g, .5, .75, (.05, .01, .01), T_).rivets(g, ((.15, .1), (.85, .1), (.25, .85), (.75, .85)), .006, S)
        for q0 in (95, -95): W.plate(g, ((q0-32, L*.22), (q0+32, L*.22), (q0+28, L*.8), (q0-28, L*.8)), D, .01, .004, (1, 1, 1, 1))
        g.obj(None, r, 'calf_'+sd)
def collar(K, r, bone, zc, m, lit, h=.13, r0=.088, y0=.0, open_=24):
    g = Part('collar'); F = Fit(torso(y0)); R = lambda a, z: r0+.05*((z-zc)/h)**1.4+.016*abs(math.cos(math.radians(a/2)))**3*(-1)+.018*math.sin(math.radians(abs(a)/2)); F.plate(g, ((open_, zc), (360-open_, zc), (360-open_-16, zc+h), (open_+16, zc+h)), m, .007, 0, (0, 0, 2, 2), (40, 8), R=R, bev=.002); 
    if lit: F.plate(g, ((open_+15, zc+h*.93), (360-open_-15, zc+h*.93), (360-open_-16, zc+h*.955), (open_+16, zc+h*.955)), lit, .0085, 0, (0, 0, 0, 0), (40, 1), R=R, bev=0)
    return g.obj(None, r, bone)
def van3(b, r, K):
    """a courier's long coat over a harness, and an arm that isn't his"""
    ro = find('monk_robe'); bs = find('bodysuit'); LIT = K['lilac2']; S, D, C_ = K['steel'], K['dark'], K['chrome']
    bm = bmesh.new(); bm.from_mesh(ro.data); seen = set(); L_ = []
    for v in bm.verts:
        if v in seen: continue
        st = [v]; I = []; seen.add(v)
        while st:
            x = st.pop(); I.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); st.append(y)
        L_.append(I)
    bmesh.ops.delete(bm, geom=[v for I in L_ if len(I) in (2304, 560, 224, 320) for v in I], context='VERTS'); bm.to_mesh(ro.data); bm.free(); ro.data.materials.clear(); ro.data.materials.append(K['coatm'])
    el = r.matrix_world @ r.pose.bones['lowerarm_r'].head; ax = ((r.matrix_world @ r.pose.bones['lowerarm_r'].tail)-el).normalized()
    for o in (ro, bs):
        bm = bmesh.new(); bm.from_mesh(o.data); mw = o.matrix_world; bmesh.ops.delete(bm, geom=[v for v in bm.verts if (mw @ v.co).x < -.3 and ((mw @ v.co)-el).dot(ax) > .015], context='VERTS'); bm.to_mesh(o.data); bm.free()
    idx = {g.index for g in b.vertex_groups if g.name.startswith('lowerarm') and g.name.endswith('_r') or g.name == 'hand_r' or g.name.endswith('_r') and g.name.startswith(('thumb', 'index', 'middle', 'ring', 'pinky'))}; vg = b.vertex_groups['seen']; on = {v.index for v in b.data.vertices if sum(g.weight for g in v.groups if g.group in idx) > .5}; vg.add(list(on), 1., 'REPLACE'); print('masks', [(m.name, m.vertex_group, m.invert_vertex_group) for m in b.modifiers if m.type == 'MASK']); [b.vertex_groups[m.vertex_group].remove(list(on)) for m in b.modifiers if m.type == 'MASK' and m.vertex_group != 'seen' and m.invert_vertex_group]
    b.data.materials.append(C_); k = len(b.data.materials)-1
    for f in b.data.polygons:
        if all(v in on for v in f.vertices): f.material_index = k
    bv = surface([b]); W, L = limb(r, 'lowerarm_r', (0, -.3, 1), bv, .16); g = Part('chrome forearm')
    for i, (a0, a1) in enumerate(((-58, 58), (64, 176), (184, 296))): W.plate(g, ((a0, L*.1), (a1, L*.1), (a1-3, L*.52), (a0+3, L*.52)), C_, .007, .003, (1, 1, 1, 1), (9, 6), bev=.0015); W.plate(g, ((a0+2, L*.55), (a1-2, L*.55), (a1-6, L*.92), (a0+6, L*.92)), C_ if i else D, .006, .003, (1, 1, 2, 2), (9, 6), bev=.0015)
    for z in (.535, ): W.plate(g, ((0, L*(z-.012)), (359.9, L*(z-.012)), (359.9, L*(z+.012)), (0, L*(z+.012))), LIT, .002, .003, (0, 0, 0, 0), (30, 1), bev=0)
    for a in (61, 180, 299): W.plate(g, ((a-2, L*.1), (a+2, L*.1), (a+2, L*.9), (a-2, L*.9)), LIT, .001, .003, (0, 0, 0, 0), (1, 6), bev=0)
    g.lathe([(.056, -.02), (.062, -.015), (.062, .012), (.056, .017)], m=S); m0, _ = bonemx(r, 'lowerarm_r', (0, -.3, 1)); g.obj(None, r, 'lowerarm_r')
    nk = r.matrix_world @ r.pose.bones['neck_01'].head; collar(K, r, 'spine_03', nk.z-.055, K['coatm'], LIT, .112, .080, .0)
    bv = surface([ro]); F = Fit(torso(0), bv, .4); g = Part('harness'); hb = r.matrix_world @ r.pose.bones['spine_03'].head
    for x in (1, -1): F.plate(g, [(x*a, z) for a, z in ((26, 1.27), (33, 1.27), (50, 1.55), (42, 1.55))], K['leather'], .005, .005, (0, 0, 0, 0), (2, 12), bev=.001); F.block(g, .5, .55, (.03, .03, .012), S).block(g, .5, .25, (.022, .034, .02), D)
    F.plate(g, ((-85, 1.27), (85, 1.27), (85, 1.305), (-85, 1.305)), K['leather'], .005, .006, (0, 0, 0, 0), (24, 1), bev=.001); F.block(g, .5, .5, (.045, .042, .014), S); [F.block(g, u, .5, (.03, .07, .024), D) for u in (.16, .26, .74, .84)]; g.obj(None, r, 'spine_03')
    mx, L = bonemx(r, 'upperarm_l', V((.35, 0, 1))); U = Fit(mx); g = Part('shoulder plate')
    for i, (z0, z1, r0, w) in enumerate(((-.06, .05, .098, 66), (.043, .1, .092, 60), (.093, .15, .086, 54))): U.plate(g, ((-w, z0), (w, z0), (w-6, z1), (-w+6, z1)), D if i % 2 else C_, .009, 0, (4, 4, 2, 2), (18, 10), R=slab(r0+.004, w, .04 if not i else 0, .06), bev=.002, curl=.008); U.rivets(g, ((.17, .5), (.83, .5)), .004, S)
    U.block(g, .5, .5, (.05, .006, .004), LIT); g.obj(None, r, 'upperarm_l')
def goon3(b, r, K):
    arm = find('jupiter7'); arm.data.materials.clear(); arm.data.materials.append(K['under']); bv = surface([arm, find('sweater'), find('cargo')]); D, S, R_ = K['dark'], K['steel'], K['redstrip']; F = Fit(torso(0), bv, .4); g = Part('vest'); q = lambda x, *c: [(x*a, z) for a, z in c]
    for x in (1, -1):
        F.plate(g, q(x, (4, 1.31), (52, 1.32), (44, 1.5), (5, 1.52)), D, .02, .006, (0, 3, 2, 1), (12, 10)); F.rivets(g, ((.15, .12), (.8, .4), (.15, .9)), .006, S).block(g, .5, .75, (.05, .008, .006), R_)
        for i, z in enumerate((1.24, 1.18, 1.12)): F.plate(g, q(x, (3, z), (38, z+.004), (40, z+.054), (3, z+.05)), D, .014, .004, (0, 1, 1, 0), (8, 5))
        F.plate(g, q(x, (110, 1.26), (174, 1.25), (166, 1.5), (118, 1.5)), D, .016, .004, (1, 0, 0, 2))
    g.obj(None, r, 'spine_03')
    for sd, x in (('l', 1), ('r', -1)):
        mx, L = bonemx(r, 'upperarm_'+sd, V((x*.35, 0, 1))); U = Fit(mx); g = Part('pauldron '+sd)
        for i, (z0, z1, r0, w) in enumerate(((-.07, .05, .125, 70), (.043, .1, .117, 64), (.093, .15, .109, 58))): U.plate(g, ((-w, z0), (w, z0), (w-6, z1), (-w+6, z1)), D, .012, 0, (4, 4, 2, 2), (18, 10), R=slab(r0+.005, w, .045 if not i else 0, .07), bev=.0025, curl=.01); U.rivets(g, ((.17, .6), (.83, .6)), .005, S)
        U.block(g, .5, .5, (.05, .006, .004), R_); g.obj(None, r, 'upperarm_'+sd); W, L = limb(r, 'lowerarm_'+sd, (0, -.3, 1), None); g = Part('bracer '+sd); W.plate(g, ((-70, L*.15), (70, L*.15), (56, L*.95), (-56, L*.95)), D, .012, 0, (4, 4, 4, 4), (18, 12), R=slab(.064, 70)); W.rivets(g, ((.17, .2), (.83, .2)), .005, S); g.obj(None, r, 'lowerarm_'+sd)
        for bn, z0, z1, w in (('thigh_', .2, .75, 48), ('calf_', .12, .85, 50)): W, L = limb(r, bn+sd, (0, -1, 0), bv); g = Part(bn+sd); W.plate(g, ((-w, L*z0), (w, L*z0), (w-10, L*z1), (-w+10, L*z1)), D, .014, .005, (2, 2, 2, 2)); W.rivets(g, ((.2, .15), (.8, .15), (.5, .85)), .006, S); g.obj(None, r, bn+sd)
def kit3(K):
    K['dark'] = pbr('dark plate', 'green_metal_rust', 2.4, (.13, .13, .15), rough=(.12, .6), metal=.4, coords='Object', bump=.6, sat=.1, val=1., extra=worn((.42, .41, .4), 1.3, .3)); K['under'] = pbr('under armour', 'rubber_tiles', 5., (.05, .05, .058), rough=(.2, .6), metal=0., coords='Object', bump=.7, sat=.1)
    K['lilac2'] = emit('seam violet', srgb('#8a3cff'), 8); K['redstrip'] = emit('strip red', srgb('#ff1c10'), 14); K['coatm'] = pbr('coat leather', 'fabric_leather_01', 3.5, (.05, .048, .06), rough=(.05, .62), sat=.02, coords='Object', bump=1.1)
    m = mat('chrome'); n = NT(m); ob = n('TexCoord').outputs['Object']; sm = n.noise(ob, 24, 6, .7); n('OutputMaterial', {0: n('BsdfPrincipled', {'Base Color': (.62, .63, .68, 1), 'Metallic': 1., 'Roughness': n.ramp(sm, .35, .75, .07, .34), 'Normal': n('Bump', {'Strength': .12, 'Distance': .002, 'Height': n.noise(ob, 90, 3)})})}); K['chrome'] = m; return K

def civ():
    """a dock hand in a rain poncho, for the crowd; the face stays in the hood"""
    HS, TS, b = base(dict(gender=.7, age=.5, muscle=.5, weight=.5, height=.55, proportions=.5), {}); skin(b, 'middleage_caucasian_male'); r = HS.add_builtin_rig(b, 'game_engine'); head(HS, b, 'brown', 'eyebrow001'); K = kit(); h = Head(b, r, eyeobj())
    m = mat('poncho'); n = NT(m); ob = n('TexCoord').outputs['Object']; n('OutputMaterial', {0: n('BsdfPrincipled', {'Base Color': n('ObjectInfo').outputs['Color'], 'Roughness': n.ramp(n.noise(ob, 14, 5), .35, .7, .34, .7), 'Normal': n('Bump', {'Strength': .8, 'Distance': .03, 'Height': n.noise(ob, 9, 5, .6)})})})
    wear(HS, b, 'clothes/matcreator_mc-bodysuit-2021', material=pbr('civ under', 'denim_fabric', 6., (.05, .05, .055), sat=.1)); wear(HS, b, 'clothes/cortu_cargo_pants', material=pbr('civ trousers', 'denim_fabric', 6., (.1, .1, .12), sat=.1)); wear(HS, b, 'clothes/donitz_monk_robe', sub=1, material=m); wear(HS, b, 'clothes/donitz_monk_robe_hood', sub=1, material=m); gloves(b, pbr('glove', 'brown_leather', 4., (.05, .05, .055))); only(b); b.data.materials[0] = K['rubber']
    vg = b.vertex_groups['seen']; vg.remove([v.index for v in b.data.vertices if v.co.z > h.chin.z-.02 and v.co.y < h.E.y+.1])
    for o in list(bpy.data.objects):
        if any(k in o.name for k in ('high-poly', 'eyebrow', 'eyelash', 'teeth')): bpy.data.objects.remove(o)
    return b, r
def civ3(b, r, K):
    ro = find('monk_robe'); g = ro.vertex_groups.new(name='loose')
    for v in ro.data.vertices: z = v.co.z; g.add([v.index], max(0., min(1., (1.5-z)/.5)), 'REPLACE')
    t = bpy.data.textures.new('folds', 'CLOUDS'); t.noise_scale = .16
    d = ro.modifiers.new('loose', 'DISPLACE'); d.strength = .11; d.mid_level = 0.; d.texture = t; d.vertex_group = 'loose'; s = ro.modifiers.new('ease', 'SMOOTH'); s.iterations = 6; s.factor = .6; s.vertex_group = 'loose'
if __name__ == '__main__':
    who = sys.argv[1]; reset(); b, r, *_ = globals()[who](); globals()[who+'3'](b, r, kit3(KK)); bpy.context.view_layer.update()
    z = max((b.matrix_world @ v.co).z for v in b.data.vertices); print(who, 'height', z, [o.name for o in bpy.data.objects])
    bpy.ops.wm.save_as_mainfile(filepath=f'{SP}/build/{who}.blend')
