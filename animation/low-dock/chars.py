import sys, gzip; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
import glob
from gear import *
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
    bp = n('Bump', {'Strength': .38, 'Distance': .0012, 'Height': h}).outputs[0]
    r = n.math('ADD', n.ramp(n.noise(ob, 35, 3), .3, .7, rough-.1, rough+.1), n.math('MULTIPLY', pores, .06))
    p = n('BsdfPrincipled', {'Base Color': col, 'Roughness': r, 'Subsurface Weight': sss, 'Subsurface Radius': (1., .35, .18), 'Subsurface Scale': .012, 'Normal': bp, 'Specular IOR Level': .45, 'Coat Weight': .06, 'Coat Roughness': .3})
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
def kit():
    """shared hard-surface materials"""
    return dict(steel=pbr('gun steel', 'metal_plate' if False else 'rusty_metal_04', 3., rough=(.1, .75), metal=1., coords='Object', bump=.4, sat=.35, val=.55, extra=worn((.5, .49, .47), 1.)), black=pbr('black polymer', 'hangar_concrete_floor', 4., (.35, .36, .4), rough=(.2, .7), metal=0., coords='Object', bump=.5, extra=worn((.22, .22, .23), .8, .2)),
        paint=pbr('rust paint', 'green_metal_rust', 2.6, (1.35, .5, .2), rough=(.2, .8), metal=0., coords='Object', bump=.8, sat=.25, val=2.2, extra=worn((.45, .43, .4), 1.6, .9)), brass=pbr('brass', 'rusty_metal_04', 3., (1., .7, .32), rough=(.1, .6), metal=1., coords='Object', bump=.3, sat=.3, val=1.2),
        leather=pbr('strap leather', 'fabric_leather_02', 6., (.3, .24, .2), rough=(.3, .9), coords='Object'), rubber=pbr('rubber', 'hangar_concrete_floor', 6., (.3, .3, .32), rough=(.35, .75), coords='Object'), teal=emit('arc teal', srgb('#46f0dc'), 14), tealdim=emit('arc teal dim', srgb('#2fd8c8'), 5), trace=emit('trace', srgb('#8a50ff'), 2.5), lilac=emit('sigil', srgb('#9a5cff'), 12), cell=emit('power cell', srgb('#ff4a1c'), 4), red=emit('lens red', srgb('#ff2418'), 9), amber=emit('ember', srgb('#ff8a2a'), 9))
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
    pts = []
    for a in np.linspace(38, 322, 26):
        d = V((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)); q = h.bvh.ray_cast(V((0, h.E.y+.09, z+.012*math.sin(math.radians(a/2))))+d*.4, -d)
        if q[0]: pts.append(q[0]+d*.004)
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
    h = Head(b, r, eyeobj()); wear(HS, b, 'clothes/toigo_fisherman_sweater', material=pbr('sweater', 'knitted_fleece', 6., (.32, .27, .22), sat=.5)); wear(HS, b, 'clothes/cortu_cargo_pants', material=pbr('trousers', 'denim_fabric', 6., (.62, .5, .38), sat=.25))
    wear(HS, b, 'clothes/matcreator_mc-scifi-armor_jupiter7', sub=2, material=pbr('armour rust', 'green_metal_rust', 2.4, (1.35, .5, .2), rough=(.2, .8), metal=0., sat=.25, val=2.2, extra=worn((.45, .43, .4), 1.6, .9)))
    gloves(b, pbr('glove', 'brown_leather', 4., (.4, .32, .26))); only(b); rusty_gear(r, K, h)
    rng = np.random.default_rng(7); hm = hairmat('beard', (.36, .12, .035), (.17, .055, .02), .24)
    lip = (h.chin.z-h.E.z)/h.u*.0-.66; cx = lambda x: np.abs(x)
    def m_beard(x, y, z):   # jaw and chin, sideburns; clear of the mouth
        side = S_(z*-1, .05, .4)*S_(cx(x), .5, .62)*(1-S_(y, 1.0, 1.12)); front = S_(-z, .78, .86); jaw = S_(-z, .42, .72)*S_(cx(x), .3, .46)*(1-S_(y, 1.05, 1.2)); neck = 1-S_(-z, 1.25, 1.5)
        return np.clip(np.maximum(np.maximum(side, front), jaw)*neck*(1-S_(y, 1.05, 1.2)), 0, 1)
    grow(h, 'beard', 15000, m_beard, lambda x, y, z: vec(x*.35, -.45*(1-S_(y, .2, .8)), -1.), lambda x, y, z: .022+.135*S_(-z, .5, .95)*(1-S_(cx(x), .15, .75)*.6)*(1-.5*S_(y, .4, .9)), hm, rng, 13, .42, .8, .5, 90, .8, .2, .00018, target=lambda C, x, y, z, g: tie(C, h))
    rg = Part('beard ring'); rg.lathe([(.0165, -.01), (.0195, -.009), (.0195, .009), (.0165, .01)], m=K['brass']).lathe([(.0197, -.003), (.0215, 0), (.0197, .003)], m=K['brass']); rg.obj(M.Translation((0, h.chin.y-.012, h.chin.z-h.u*.67)), r, 'head')
    grow(h, 'moustache', 3800, lambda x, y, z: S_(-z, .44, .5)*(1-S_(-z, .6, .66))*(1-S_(cx(x), .4, .5))*(y < .62), lambda x, y, z: vec(np.sign(x)*(.75), -.25, -.75), lambda x, y, z: .075*np.ones_like(x), hm, rng, 11, .32, .82, .45, 60, .75, .06, .00019)
    grow(h, 'brows', 1100, lambda x, y, z: S_(z, .14, .18)*(1-S_(z, .27, .32))*S_(cx(x), .1, .17)*(1-S_(cx(x), .5, .6))*(y < .8), lambda x, y, z: vec(np.sign(x)*1., -.3, .25), lambda x, y, z: .02*np.ones_like(x), hm, rng, 6, .35, .8, .2, 14, .4, .1, .00017)
    grow(h, 'fringe', 9000, lambda x, y, z: S_(y, .85, 1.02)*S_(z, -.55, -.35)*(1-S_(z, .42, .62)), lambda x, y, z: vec(x*.2, .8, -.7), lambda x, y, z: .045*np.ones_like(x), hm, rng, 8, .3, .75, .35, 40, .5, .14, .00017)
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
    grow(h, 'sides', 13000, lambda x, y, z: scalp(x, y, z)*(1-S_(z, .5, .68)), lambda x, y, z: vec(0*x, .8, -.6), lambda x, y, z: .009+.02*S_(z, .1, .5), hm, rng, 5, .3, .8, .2, 0, 0, .05, .00013)
    grow(h, 'stubble', 9000, lambda x, y, z: np.clip(S_(-z, .5, .75)*(1-S_(-z, 1.12, 1.3))*(1-S_(y, 1., 1.15))*(1-(cx(x) < .27)*(z > -.86)*(z < -.68)), 0, 1)*np.maximum(S_(cx(x), .2, .35), S_(-z, .8, .86)+(z > -.7)*(cx(x) < .3)*1.), lambda x, y, z: vec(0*x, -.1, -1.), lambda x, y, z: .0028*np.ones_like(x), hm, rng, 3, .5, .8, .2, 0, 0, 0, .00006)
    t = Part('talisman'); nk = r.matrix_world @ r.pose.bones['neck_01'].head; ro = next(o for o in bpy.data.objects if 'monk_robe' in o.name); zc = nk.z-.2; fy = min((ro.matrix_world @ v.co).y for v in ro.data.vertices if abs(v.co.x) < .05 and abs((ro.matrix_world @ v.co).z-zc) < .03)
    t.cyl(.042, .042, .012, m=K['black'], seg=6, bev=.003).cyl(.036, .036, .014, m=K['brass'], seg=6).cyl(.024, .024, .018, m=K['lilac'], seg=6, bev=.004)
    for a in range(3): t.box((.004, .075, .016), m=K['brass'], bev=.001, rot=(0, 0, a*60))
    t.obj(M.Translation((0, fy-.008, zc)) @ M.Rotation(math.radians(90), 4, 'X'), r, 'spine_03')
    ch = Part('chain'); 
    for x in (-1, 1): ch.tube([(x*.022, fy-.008, zc+.035), (x*.05, fy-.002, zc+.09), (x*.075, fy+.03, zc+.16), (x*.085, fy+.075, zc+.2)], .0028, K['brass'], 8)
    ch.obj(None, r, 'spine_03')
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
if __name__ == '__main__':
    who = sys.argv[1]; reset(); b, r, *_ = globals()[who](); bpy.context.view_layer.update()
    z = max((b.matrix_world @ v.co).z for v in b.data.vertices); print(who, 'height', z, [o.name for o in bpy.data.objects])
    cycles(560, 700, 40, threads=2); world((.02, .025, .035), 1., None); S = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get(); hd = r.matrix_world @ r.pose.bones['head'].head
    bpy.ops.wm.save_as_mainfile(filepath=f'{SP}/build/{who}.blend')
    lamp('key', 'AREA', hd+V((1.1, -1.4, .9)), hd, srgb('#ffc890'), 45, .5); lamp('rim', 'AREA', hd+V((-1.2, 1.2, .7)), hd, srgb('#7fb4ff'), 60, .5); lamp('fill', 'AREA', hd+V((-1.5, -1.5, 0)), hd, srgb('#a8c0ff'), 7, 1.5); lamp('body', 'AREA', (1.8, -2.5, 2.4), (0, 0, .8), srgb('#ffd8b0'), 90, 1)
    S.camera = cam('face', hd+V((.38, -1.05, .1)), hd+V((0, 0, .05)), 85, 4.); shot(f'{SP}/build/lk_{who}_face.png')
    S.camera = cam('body', (1.3, -3.9, 1.2), (0, 0, z*.54), 58); shot(f'{SP}/build/lk_{who}_body.png')
