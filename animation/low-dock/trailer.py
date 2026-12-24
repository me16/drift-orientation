"""Low Dock, the trailer cut.  trailer.py SHOT[,SHOT] [--f 1,20,40] [--w 1600 --spp 10 --threads 2 --out DIR] -> linear EXR, graded by finish.py"""
import shots as Z
from shots import *
from rend import *
CUT = dict(c1=96, c2=24, c3=72, c4=36, c5=48, c6=36, c7=24, c8=48, c9=48, c10=48, c11=24, c12=36, c13=60, c14=84); SH3 = {}
CY, MG, VI, AM, RD = '#28c8ff', '#ff2a8a', '#7a3cff', '#ff9a48', '#ff2a1c'
def shot3(fn): SH3[fn.__name__] = fn; return fn
def cl(f, n): return max(0, min(f, n))
def coat3(O, r, sim=0, n=0):
    """open the long coat's front below the belt; optional cloth for the skirts"""
    o = O['donitz_monk_robe']; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 1.24 and abs(v.co.x) < .012+.06*max(0, (1.2-v.co.z)) and v.co.y < 0], context='VERTS'); bm.to_mesh(o.data); bm.free(); sd = o.modifiers.new('hem', 'SOLIDIFY'); sd.thickness = .007; sd.offset = -1
    if sim:
        g = o.vertex_groups.new(name='pin')
        for v in o.data.vertices: g.add([v.index], max(0., min(1., (v.co.z-.9)/.3)), 'REPLACE')
        m = o.modifiers.new('cloth', 'CLOTH'); o.modifiers.move(len(o.modifiers)-1, 1); s = m.settings; s.vertex_group_mass = 'pin'; s.quality = 7; s.mass = .42; s.tension_stiffness = s.compression_stiffness = 16; s.shear_stiffness = 7; s.bending_stiffness = .9; s.air_damping = 1.; m.collision_settings.distance_min = .012; m.collision_settings.collision_quality = 3; m.point_cache.frame_start = -14; m.point_cache.frame_end = n+2
        O['cortu_cargo_pants'].modifiers.new('col', 'COLLISION'); O['cortu_cargo_pants'].collision.thickness_outer = .012; O['cortu_cargo_pants'].collision.cloth_friction = 6
Z.coat = coat3
def relight():
    """drop a v2 shot's key lights; the new cut lights itself"""
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT' and o.name.split('.')[0] in ('key', 'rim', 'kick', 'eye', 'top', 'front'): bpy.data.objects.remove(o)
def neon(p, a=CY, b=MG, e=60, key=AM, k=.35, front=(0, -1, 0), r=1.5):
    """two saturated edges from behind and a soft warm key, round a point; `front` points from the actor toward the lens"""
    p = V(p); fr = V(front).normalized(); s = V((0, 0, 1)).cross(fr); L = []
    for sg, c in ((1, a), (-1, b)): L.append(lamp('neon', 'AREA', p+s*sg*r*.95-fr*r*.65+V((0, 0, .5*r)), p, srgb(c), e, .55, sy=1.6))
    L.append(lamp('neon key', 'AREA', p+fr*r*.95+s*r*.65+V((0, 0, .45*r)), p, srgb(key), e*k, .8)); return L
def cam3(n, fn, **k): return camera(n, fn, k.get('shake'), k.get('hh', 1.))
_umb = {}
def umbrella(col):
    g = Part('umbrella'); K = bpy.data.materials; c = mat('canopy'+col); N = NT(c); N('OutputMaterial', {0: N('BsdfPrincipled', {'Base Color': (.02, .024, .03, 1), 'Roughness': .12, 'Coat Weight': 1.})}); e = emit('umb '+col, srgb(col), 14)
    R = .56; pr = [(R*math.sin(a), .26*math.cos(a)-.0) for a in np.linspace(1.45, .02, 9)]; g.lathe(pr, (0, 0, .78), c, seg=8); g.cyl(.006, .006, 1.05, (0, 0, .5), K['set steel'], 0, seg=8); g.cyl(.010, .010, .62, (0, 0, .5), e, 0, seg=8)
    for i in range(8): a = i*.7854; g.tube([(0, 0, 1.03), (R*.55*math.cos(a), R*.55*math.sin(a), .99), (R*math.cos(a), R*math.sin(a), .81)], .004, K['set steel'], 5, 3)
    return g.obj()
COL = [(.012, .015, .022), (.03, .012, .010), (.016, .016, .02), (.022, .02, .018), (.008, .02, .022), (.025, .025, .03)]
def crowd(n, L):
    for i, (x, y, yaw, cp, a, sp, um) in enumerate(L):
        r, O = load('civ', f'civ{i}'); c = Ch(r); c.clip(cp, a, n+2, 0, (x, y, 0), yaw, sp); [setattr(o, 'color', (*COL[i % 6], 1)) for o in O.values()]
        if um:
            u = umbrella(um); u.rotation_mode = 'QUATERNION'
            for f in c.F:
                H, _ = c.fk(f); s = V((math.sin(yaw), -math.cos(yaw), 0)); p = H['upperarm_r']+s*.24+V((0, 0, -.2)); c.ik(f, 'r', p-s*.03, (-.5, .2, -.8), 1.); c.fingers(f, 'r', .9, .8); u.location = p+V((0, 0, -.08)); u.keyframe_insert('location', frame=f); u.rotation_quaternion = Euler((.10*math.cos(yaw), .10*math.sin(yaw), 0)).to_quaternion(); u.keyframe_insert('rotation_quaternion', frame=f)
        c.key()
def hologram(n, at, yaw, s=5.6, clip='91_33', a=100, col=(CY, MG)):
    r, O = load('goon', 'holo'); c = Ch(r); c.clip(clip, a, n+2, 0, (0, 0, 0), 0, .5, inplace=True); c.key(); e = bpy.data.objects.new('holo', None); bpy.context.scene.collection.objects.link(e); r.parent = e; e.location = at; e.rotation_euler = (0, 0, yaw); e.scale = (s, s, s); bpy.data.objects.remove(O.pop('carbine'))
    m = mat('hologram'); N = NT(m); T = N('Value'); T.name = 'T'; z = N('SeparateXYZ', {0: N('NewGeometry').outputs['Position']}).outputs[2]; w = N('LayerWeight', {'Blend': .35}).outputs['Facing']; sc = N.math('MULTIPLY_ADD', N.math('SINE', N.math('MULTIPLY', N.math('ADD', z, N.math('MULTIPLY', T, .012)), 52.)), .35, .65); bn = N.ramp(N.math('FRACT', N.math('MULTIPLY_ADD', z, .11, N.math('MULTIPLY', T, -.013))), .0, .16, 2.2, 1.)
    st = N.math('MULTIPLY', N.math('MULTIPLY', N.math('MULTIPLY_ADD', N.math('POWER', w, 1.6), 4.6, .22), sc), bn); N('OutputMaterial', {0: N('AddShader', {0: N('BsdfTransparent', {0: (.86, .9, .94, 1)}), 1: N('Emission', {0: N.mix(N.ramp(z, at[2], at[2]+s*1.8), srgb4(col[1]), srgb4(col[0])), 1: st})})}); m.cycles.emission_sampling = 'NONE'
    for o in O.values():
        if o.name in bpy.data.objects and o.type == 'MESH':
            for q in o.material_slots: q.material = m
            o.visible_shadow = False
    UPD_(lambda f: T.outputs[0].__setattr__('default_value', f)); lamp('holo', 'AREA', V(at)+V((0, 1.2, s*1.2)), V(at)+V((0, 6, 0)), srgb(CY), 700, 4.); return e
srgb4 = lambda h: (*srgb(h), 1)
def UPD_(f): Z.UPD.append(f)
def drops(p, f0, N=60, sp=2.4, life=16, d=None, seed=3):
    """a crown of water thrown up by a footfall"""
    m = mat('water'); q = NT(m); q('OutputMaterial', {0: q('BsdfPrincipled', {'Base Color': (.6, .7, .8, 1), 'Metallic': .75, 'Roughness': .03})}); g = np.random.default_rng(seed); p = V(p); O = []
    for i in range(N):
        a = g.uniform(0, 6.283); u = V((math.cos(a), math.sin(a), 0)); v = (u*g.uniform(.25, 1)+V((0, 0, g.uniform(.45, 1.3)))+(V(d)*.5 if d else V())) * sp*g.uniform(.25, 1); r = g.uniform(.0015, .0062)*(1.5 if i % 9 == 0 else 1); me = bpy.data.meshes.new('drop'); b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=2, radius=r); [setattr(w, 'co', V((w.co.x, w.co.y, w.co.z*g.uniform(1, 2.4)))) for w in b.verts]; b.to_mesh(me); b.free(); [setattr(x, 'use_smooth', True) for x in me.polygons]; me.materials.append(m); o = bpy.data.objects.new('drop', me); bpy.context.scene.collection.objects.link(o); s = p+u*g.uniform(.05, .13)
        for f in range(f0-1, f0+life+1): t = max(0, (f-f0)/24); o.location = s+v*t+V((0, 0, -4.9*t*t)) if f >= f0 else s-V((0, 0, .1)); o.keyframe_insert('location', frame=f)
WALK = [(-1.7, 9, 0, '91_10', 60, 1., CY), (1.6, 7.4, PI, '105_31', 60, 1., None), (-.7, 4.6, 0, '104_19', 180, 1., MG), (2.3, 3.2, 0, '105_18', 60, .9, None), (-2.3, -1.5, PI, '08_01', 20, 1., '#ffd9a0'), (.6, -4.8, 0, '105_12', 60, 1., CY), (-1.1, -9., PI, '08_01', 70, 1., None), (1.8, -11.5, PI, '104_28', 40, 1., MG)]
def ship_drift(n, dy, dz=0):
    o = bpy.data.objects['hauler']; q = o.matrix_world.translation.copy()
    for f in (-2, n+2): o.location = q+V((0, dy*f/n, dz*f/n)); o.keyframe_insert('location', frame=f)
    for c in fcurves(o): [setattr(k, 'interpolation', 'LINEAR') for k in c.keyframe_points]
def fcurves(o):
    a = o.animation_data.action
    try: return list(a.fcurves)
    except AttributeError: return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
@shot3
def c1(n):      # the canyon
    crowd(n, WALK); hologram(n, (.25, -19.5, 3.0), -.05, 5.2); ship_drift(n, 7, -1.2)
    cam3(n, lambda f: (V((-.9, 15.6, 9.6)).lerp(V((-.35, 12.2, 1.9)), smooth(f/n*.94+.03)), V((.2, -20, 7.4)).lerp(V((.25, -20, 6.6)), smooth(f/n)), 23+3*f/n, 8., 16.))
@shot3
def c2(n):      # a boot in a puddle
    r, R = hero_r('rusty'); SP_ = .8; hit = 10; r.clip('105_33', 1966-int(hit*5*SP_), n+2, 0, (0, 0, 0), 0, SP_)     # mocap frame 1966: the heel plants
    for f in r.F:
        if f >= hit:
            up = max(0, P_(r, f, 'ball_r').z-.09); r.turn(f, 'foot_r', (1, 0, 0), math.degrees(math.asin(min(.5, up/.145)))*ease(f, hit-1, hit+3))
    for f in r.F: r.F[f]['root'] += V((0, 0, -.044))     # the thick sole stands on the ground
    r.key(); p = P_(r, hit+3, 'ball_r'); print('BALL', [round(P_(r, f, 'ball_r').z, 3) for f in range(n+1)]); p.z = .004
    drops(p+V((0, -.02, 0)), hit+1, 190, 2.7, 13, (0, -1, .25)); drops(p+V((0, .04, 0)), hit+2, 110, 1.7, 12, (.5, -.6, .3), 8); snd(hit+1, 'step'); neon(p+V((0, 0, .3)), CY, MG, 26, r=1.1, k=.25); crowd(n, [(-1.5, 5, 0, '91_10', 60, .6, CY), (1.4, 7, 0, '105_31', 60, .6, MG)])
    cam3(n, lambda f: (p+V((.36-.05*f/n, -.98+.08*f/n, .07)), p+V((0, .1, .19)), 40, 5., p+V((0, -.05, .05))), shake=[(hit+1, .009)])
def steady(c, k=.7):
    """take some of the sway out of a walk"""
    for f in c.F:
        H, _ = c.fk(f); u = (H['neck_01']-H['pelvis']).normalized(); t = V((u.x*(1-k), u.y*(1-k*.4), u.z)).normalized(); ax, an = u.rotation_difference(t).to_axis_angle(); c.turn(f, 'spine_01', ax, math.degrees(an))
def duo(n, yr, yv, sim=1, xr=-.55, xv=.55, sp=1.):
    r, R = hero_r('rusty'); v, O = hero_v('van'); r.clip('105_33', 1840, n+2, 0, (xr, yr, 0), 0, 1.12*sp); v.clip('104_19', 215, n+16, -14, (xv, yv, 0), 0, .92*sp); steady(r); relax(r, r.F); relax(v, v.F); coat3(O, v.r, sim, n); return r, v, R, O
@shot3
def c3(n):      # the two of them, long lens
    r, v, R, O = duo(n, 5.2, 7.7, sp=.72, xr=-.5, xv=.5)
    for f in r.F: r.look(f, (0, -8, 1.5), .8)
    for f in v.F: v.look(f, (.2, -8, 1.75), .85)
    r.key(); v.key(); crowd(n, [(-1.9, 9., PI, '91_10', 60, .8, CY), (1.9, 8.4, PI, '105_31', 60, .8, MG), (.0, 9.6, 0, '104_28', 60, .8, '#ffd9a0'), (2.4, 5.0, PI, '08_01', 20, .8, None), (.9, 12.8, 0, '08_01', 70, .8, CY)])
    a = lamp('neon', 'AREA', (-3., 7.5, 3.4), (0, 4., 1.2), srgb(CY), 260, 1., sy=2.); b = lamp('neon', 'AREA', (3., 7.2, 3.4), (0, 4., 1.2), srgb(MG), 260, 1., sy=2.); lamp('neon key', 'AREA', (-1.8, .2, 2.6), (0, 3.6, 1.2), srgb('#ffb27a'), 150, 1.2)
    cam3(n, lambda f: ((.10-.2*f/n, -3.2+.5*f/n, .62+.1*f/n), (.02, 5, 1.20+.06*f/n), 51, 2.8, P_(r, cl(f, n), 'head')), hh=1.3)
@shot3
def c4(n):      # V'an opens his eyes
    v, O = hero_v('van'); stancer(v, n+16, (0, 0, 0), 0); v.clip('139_05', 385, n+16, -14, (0, 0, 0), 0, .25); coat3(O, v.r)
    for f in v.F: v.look(f, V((.5, -2.4, .9)).lerp(V((.14, -3, 1.83)), ease(f, 5, 17)), 1., 60)
    v.key(); hp = [P_(v, cl(f, n), 'head', (0, -.09, .075)) for f in range(n+3)]; I = bpy.data.materials['iris']; em = next(x for x in I.node_tree.nodes if x.type in ('EMISSION', 'BSDF_PRINCIPLED')); sk = 'Strength' if em.type == 'EMISSION' else 'Emission Strength'
    UPD_(lambda f: em.inputs[sk].__setattr__('default_value', .15+2.6*ease(f, 15, 20)+5*math.exp(-abs(f-20)*.6)*(f > 14))); snd(17, 'eye'); c = hp[22]; neon(c, CY, VI, 9, '#ffa070', .5, r=.9)
    cam3(n, lambda f: (c+V((.17-.03*f/n, -.66+.2*ease(f, 0, n), .02)), hp[cl(f, n)].lerp(c, .6)+V((.02*(1-f/n)+.012, 0, -.028)), 66, 2.8, hp[cl(f, n)]+V((.03, -.0, .0))), hh=.5)
@shot3
def c5(n):      # a red dot on the dwarf
    r, R = hero_r('rusty'); stancer(r, n+2, (0, 0, 0), 0, 385); hd = [P_(r, cl(f, n), 'head') for f in range(n+3)]
    for f in r.F: r.look(f, V((.8, -4, 1.3)).lerp(P_(r, f, 'spine_03')+V((-.05, -1., .05)), ease(f, 20, 26)*(1-ease(f, 32, 38))).lerp(V((-1.2, -5, 3.4)), ease(f, 33, 39)), .85-.42*ease(f, 20, 26)*(1-ease(f, 32, 38)))
    r.key(); org = V((-3.5, -13, 6.5))
    def laser(f):
        if f < 5: return
        S = bpy.context.scene; k = ease(f, 5, 19); c = P_(r, cl(f, n), 'spine_03'); t = c+V((-.20*(1-k)-.11+.012*math.sin(f*.7), 0, .30*(1-k)+.07+.01*math.sin(f*.45))); d = (t-org).normalized(); ok, p, nn, *_ = S.ray_cast(bpy.context.evaluated_depsgraph_get(), org+d*10, d)
        if ok: Z.F.ball(p+nn*.003, .006, 'dot'); Z.F.tube([org, p], [.003, .0012], 'beam', 5); Z.F.light(p+nn*.05, '#ff2010', .5, .02)
    Z.F.add(laser); snd(5, 'laser'); c = hd[10]; neon(c, CY, MG, 16, '#ffb070', .55, r=1.05); crowd(n, [(-1.2, 6, 0, '91_10', 60, .5, CY), (1.3, 7, PI, '105_31', 60, .5, MG)])
    cam3(n, lambda f: (c+V((.34-.06*f/n, -1.25, .10)), hd[cl(f, n)]*.4+c*.6+V((-.01, 0, .06-.10*ease(f, 9, 20)+.10*ease(f, 31, 39))), 50, 4., hd[cl(f, n)]+V((0, -.14, 0))), hh=1.2)
SN = V((-4.0, -12.8, 5.19))
@shot3
def c6(n):      # the mask on the catwalk
    g, G, w = goons('sn'); g.clip('139_09', 440, n+2, 0, tuple(SN), PI, .25); T = V((0, 0, 1.2)); m = {f: gunhold(g, f, w, T) for f in g.F}; g.key(); hp = P_(g, 8, 'head', (0, -.08, .06)); d = (T-hp).normalized()
    Z.F.add(lambda f: f > 3 and Z.F.tube([m[cl(f, n)] @ V((0, .03, .5)), T], [.0016, .0022], 'beam', 5)); s = V((-d.y, d.x, 0)).normalized(); neon(hp, RD, VI, 26, CY, .5, front=(.25, 1, 0), r=1.); lamp('neon', 'AREA', hp+V((.95, .8, .35)), hp, srgb(CY), 34, .5); lamp('neon', 'AREA', hp+V((.1, .9, -.5)), hp, srgb(RD), 7, .3); snd(4, 'laser')
    hz = {f: P_(g, f, 'head', (0, -.08, .06)) for f in g.F}; print('HEAD', [tuple(round(c, 2) for c in hz[f]-hp) for f in range(0, n, 5)])
    def fol(f): L = [hz[cl(f+i, n)] for i in range(-5, 6)]; return hp+(sum(L, V((0, 0, 0)))/len(L)-hp)*.88
    cam3(n, lambda f: (fol(f)+V((-.02-.05*f/n, .98-.10*f/n, .0)), fol(f)+V((.07, 0, -.045)), 34, 2.8, fol(f)+V((0, .06, 0))), hh=1.)
@shot3
def c7(n):      # first shot, slowed down
    Z.F.flk = .55; Z.F.k = .6; g, G, w = goons('g1'); g.clip('139_09', 440, n+2, 0, (-.75, -12.35, 0), PI, .25); Q = (3, 14); T = V((-.2, 1.2, 1.25)); m = {f: gunhold(g, f, w, T, max([math.exp(-(f-q)*.45) for q in Q if f >= q] or [0])) for f in g.F}; g.key(); hp = P_(g, 9, 'head', (0, -.08, .06)); mz = muz(m[9])
    for q in Q: a = muz(m[q]); Z.F.bolt(a, a+(T-a)*1.4, q, hit=False); Z.F.sparks(a, (0, 1, .15), q, 16, 5, life=8, e=0); snd(q, 'shot')
    brass(m, Q); neon(hp, RD, CY, 34, AM, .4, front=(.3, 1, 0), r=1.2)
    cam3(n, lambda f: (hp.lerp(mz, .92)+V((.42-.05*f/n, .42, -.05)), hp.lerp(mz, .35)+V((.02, 0, -.02)), 38, 2.4, hp+V((0, .08, 0))), shake=[(q, .014) for q in Q])
def brass(m, Q):
    c = Part('case'); c.cyl(.006, .005, .034, (0, 0, 0), emit('hot brass', srgb('#ff9a40'), 1.6, (.6, .4, .15)), .001, seg=12); o0 = c.obj()
    for q in Q:
        o = o0.copy(); bpy.context.scene.collection.objects.link(o); s = m[q] @ V((-.03, .05, .08)); v = V((1.1, .1, 1.5))
        for f in range(q-1, q+22): t = max(0, (f-q)/24)*.7; o.location = s+v*t+V((0, 0, -4.9*t*t)) if f >= q else V((0, 0, -5)); o.rotation_euler = (t*31, t*17, 0); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    o0.location = (0, 0, -5)
@shot3
def c8(n):      # the shield
    SH['s4'](n); relight(); lamp('neon', 'AREA', (3.2, 3.4, 2.8), (.6, .8, 1.1), srgb(MG), 170, 1., sy=1.6); lamp('neon', 'AREA', (-2.6, 3.2, 2.8), (.5, 1, 1.2), srgb(CY), 120, 1., sy=1.6)
    cam3(n, lambda f: ((-1.15+.75*f/n, -3.0+.25*f/n, .55), (.1+.3*ease(f, 14, 38), 1.4, 1.05), 27+8*ease(f, 14, n), 2.8, (.8, .5, 1.2)), shake=[(12, .014), (25, .008), (34, .009)], hh=1.8)
@shot3
def c9(n):      # gauntlet
    SH['s5'](n); relight(); lamp('neon', 'AREA', (2.9, 2.4, 2.6), (.8, .8, 1.1), srgb(MG), 120, .8, sy=1.6); lamp('neon', 'AREA', (-1.6, 1.9, 2.2), (.8, .8, 1.1), srgb(CY), 60, .8, sy=1.6)
    cam3(n, lambda f: ((-.12+.16*f/n, 3.45-.25*f/n, 1.42), (.38, -9, .72), 26, 4., 5+6*ease(f, 9, 14)), shake=[(13, .016), (15, .045)], hh=1.6)
@shot3
def c10(n):     # the casting
    Z.F.ls = .3; SH['s6'](n); relight(); c = V((-2.1, -1., 1.55)); neon(c, CY, VI, 48, AM, .22, front=(.5, -1, 0), r=1.4)
    cam3(n, lambda f: ((-1.25-.18*f/n, -3.25+.4*f/n, .82), c+V((-.26, 0, .16)), 24, 2.8, c), shake=[(q, .016) for q in (30, 40)], hh=1.6)
@shot3
def c11(n):     # off the catwalk
    Z.F.off = O = V((.42, .1, 0)); SH['s7'](n); Z.F.soft = .002; relight(); B = SN+O; neon(B+V((0, 0, 1.2)), VI, RD, 90, CY, .3, front=(.6, 1, -.2), r=1.7); lamp('neon', 'AREA', B+V((2.2, 1.9, 2.3)), B+V((0, 0, 1.2)), srgb('#9fdcff'), 190, .9)
    cam3(n, lambda f: (B+V((1.55, 2.5-.1*f/n, 1.05)), B+V((.18, -.2-.25*ease(f, 12, 24), 1.38-.5*ease(f, 12, 25))), 34, 2.8, B+V((0, -.1, 1.4))), shake=[(12, .04)], hh=2.)
@shot3
def c12(n):     # the charge
    SH['s8'](n); relight(); c = V((.85, .55, 1.4)); neon(c, MG, VI, 26, AM, .4, r=1.2)
    cam3(n, lambda f: ((1.36-.1*f/n, -.85+.1*f/n, .92), c+V((-.12, 0, -.05+.05*ease(f, 8, 20))), 34, 2.4, c+V((0, -.1, 0))), shake=[(21, .03)], hh=1.6)
@shot3
def c13(n):     # the drop
    SH['s9'](n); relight(); lamp('neon', 'SPOT', (.7, -5.5, 9.), (.9, -11, 2), srgb('#9ad0ff'), 5200, .4, 64); lamp('neon', 'AREA', (-3., -7., 3.6), (.8, -10.5, 1.8), srgb(MG), 700, 1.6); lamp('neon', 'AREA', (3.2, .4, 2.6), (1.4, -1.1, 1.2), srgb(CY), 60, .8, sy=1.6)
    cam3(n, lambda f: ((-.25, 2.9-.9*f/n+.2*ease(f, 31, 39), .6), (.62, -11, 5.3-3.4*ease(f, 12, 28)), 26, 4., 5.5+5*ease(f, 8, 16)), shake=[(f0, a) for f0, a in ((37, .055), (1, .008))], hh=1.6)
@shot3
def c14(n):     # walking off
    r, v, R, O = duo(n, -.6, -.1, xr=-.78, xv=.74, sp=.85)
    for f in v.F: v.look(f, (3., -9, 2.6), .6*ease(f, 30, 50))
    for f in r.F: r.look(f, (-.5, -20, 2), .8)
    r.key(); v.key(); hologram(n, (0, -20, 1.7), .05, 4.2, a=400); ship_drift(n, 9, 0); crowd(n, [(-2.4, -9, 0, '91_10', 60, .6, CY), (2.5, -10.5, PI, '105_31', 60, .5, MG)])
    lamp('neon', 'AREA', (-3., -5.5, 3.2), (0, -1.6, 1.2), srgb(CY), 240, 1.2, sy=2.); lamp('neon', 'AREA', (2.6, -6.2, 3.2), (0, -1.6, 1.2), srgb(MG), 110, 1.2, sy=2.)
    for q in (18, 47): Z.F.sparks(V((-3.4, -7.5, 4.2)), (.8, .1, -.5), q, 70, 4, life=22, e=220)
    cam3(n, lambda f: ((.05, 3.2-.3*f/n, .42+.1*f/n), (.02, -8, 1.95+.2*f/n), 26, 4., 5.2), hh=.9)
if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('shots'); A.add_argument('--f'); A.add_argument('--w', type=int, default=1600); A.add_argument('--spp', type=int, default=10); A.add_argument('--out', default='ex'); A.add_argument('--threads', type=int, default=2); A.add_argument('--events', action='store_true'); A.add_argument('--part', default='0/1'); A.add_argument('--sim', type=int, default=1); a = A.parse_args(); os.makedirs(a.out, exist_ok=True); pi, pn = map(int, a.part.split('/')); t0 = time.time()
    for k in a.shots.split(','):
        n = CUT[k]; fr = [int(x) for x in a.f.split(',')] if a.f else list(range(1, n+1)); fr = [f for f in fr if f % pn == pi and not os.path.exists(f'{a.out}/{k}_{f:03d}.exr')]
        if not fr and not a.events: continue
        t = time.time(); Z.SND.clear(); S = start(); SH3[k](n); S.frame_start = -14; S.frame_end = n+2; setup(a.w, int(a.w/2.39/2)*2, a.spp, threads=a.threads); S.render.use_persistent_data = True; json.dump([[f, x] for f, x in Z.SND], open(f'{a.out}/ev_{k}.json', 'w')); print('BUILT', k, round(time.time()-t, 1), flush=True)
        if a.events: continue
        if any(m.type == 'CLOTH' for o in bpy.data.objects for m in o.modifiers):
            if a.sim: bakecloth(S, n, a.out, k)
            else: [o.modifiers.remove(m) for o in bpy.data.objects for m in list(o.modifiers) if m.type in ('CLOTH', 'COLLISION')]
        for o in bpy.data.objects:
            if o.type == 'CURVES' and k in ('c4', 'c5', 'c12'): o.cycles.use_motion_blur = False
        T = [x for m in bpy.data.materials if m.node_tree and m.name.startswith(('wet street', 'hologram')) for x in m.node_tree.nodes if x.name == 'T']
        for f in fr:
            fn = f'{a.out}/{k}_{f:03d}.exr'
            if os.path.exists(fn): continue
            t = time.time(); S.frame_set(f); [x.outputs[0].__setattr__('default_value', f) for x in T]; Z.F.draw(f); [u(f) for u in Z.UPD]; shoot(fn[:-4]+'.tmp.exr'); os.replace(fn[:-4]+'.tmp.exr', fn); print('FRAME', k, f, round(time.time()-t, 1), flush=True)
