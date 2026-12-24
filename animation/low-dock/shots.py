"""Low Dock, shot by shot.  shots.py SHOT[,SHOT] [--f 1,20,40 | --all] [--w 1120 --spp 12] --out DIR"""
import sys, time, argparse, json
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anim import *
from fx import *
LEN = dict(s1=72, s2=40, s3=24, s4=54, s5=44, s6=52, s7=22, s8=34, s9=58, s10=84); PI = math.pi; SND = []
def snd(f, k): SND.append((f, k))
def ease(f, a, b): return smooth((f-a)/(b-a))
def start():
    bpy.ops.wm.open_mainfile(filepath=SP+'/build/set.blend'); S = bpy.context.scene
    global F, UPD; F = FX(); UPD = []; return S
def camera(n, fn, shake=None, hh=1.):
    """fn(f) -> pos, target, lens, fstop, focus distance (or point)"""
    c = cam('cam', (0, 0, 1), (0, 1, 1)); S = bpy.context.scene; S.camera = c; c.rotation_mode = 'QUATERNION'; c.data.dof.use_dof = True; c.data.dof.aperture_blades = 7; c.data.dof.aperture_ratio = 1.6; lq = None
    for f in range(0, n+2):
        p, t, lens, fs, fo = fn(f); p, t = V(p), V(t); k = .006*hh; o = lambda j, sp: mn.noise(V((f*sp, j*7.1, 3.3))); p = p+V((o(1, .045), o(2, .04), o(3, .05)))*k*2; d = (t-p).length; t = t+V((o(4, .06), o(5, .05), o(6, .07)))*k*d*.9
        if shake:
            for f0, a in shake:
                if f >= f0: e = a*math.exp(-(f-f0)*.2); t += V((o(7, .9), o(8, .8), o(9, .95)))*e*d; 
        look(c, p, t); q = c.matrix_world.to_quaternion(); 
        if lq and lq.dot(q) < 0: q.negate()
        lq = q; c.location = p; c.rotation_quaternion = q; c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_quaternion', frame=f); c.data.lens = lens; c.data.keyframe_insert('lens', frame=f); c.data.dof.aperture_fstop = fs; c.data.dof.keyframe_insert('aperture_fstop', frame=f); c.data.dof.focus_distance = fo if isinstance(fo, (int, float)) else (V(fo)-p).length; c.data.dof.keyframe_insert('focus_distance', frame=f)
    return c
def coat(O, r, sim=0, n=0):
    """robe -> long open coat; optional cloth simulation of the skirts"""
    o = O['donitz_monk_robe']; bm = bmesh.new(); bm.from_mesh(o.data); seen = set(); kill = []
    for v in bm.verts:
        if v in seen: continue
        st = [v]; I = []; seen.add(v)
        while st:
            x = st.pop(); I.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); st.append(y)
        if len(I) < 700: kill += I
        elif len(I) > 4000: body = I
    bz = {v for v in body if v.co.z < 1.19 and abs(v.co.x) < .016+.05*max(0, (1.1-v.co.z)) and v.co.y < 0}
    bmesh.ops.delete(bm, geom=kill+list(bz), context='VERTS'); bm.to_mesh(o.data); bm.free(); sd = o.modifiers.new('hem', 'SOLIDIFY'); sd.thickness = .008; sd.offset = -1
    K = kitmats(); b = Part('belt'); hp = r.data.bones['spine_01'].head_local; vs = [v.co for v in o.data.vertices if abs(v.co.z-hp.z) < .025 and abs(v.co.x) < .25]; cx = max(v.x for v in vs)+.01; y0, y1 = min(v.y for v in vs)-.008, max(v.y for v in vs)+.008
    b.lathe([(1, -.034), (1.02, -.03), (1.02, .03), (1, .034)], (0, (y0+y1)/2, 0), K[0], scale=(cx, (y1-y0)/2, 1), seg=64).box((.07, .02, .06), (0, y0-.004, 0), K[1], .006).box((.045, .024, .034), (0, y0-.006, 0), K[2], .003)
    for a in (40, -48, 120): b.box((.07, .04, .1), ((cx+.012)*math.sin(math.radians(a)), (y0+y1)/2-((y1-y0)/2+.012)*math.cos(math.radians(a)), -.045), K[0], .01, rot=(0, 0, a))
    r.data.pose_position = 'REST'; bpy.context.view_layer.update(); b.obj(M.Translation((0, 0, hp.z)), r, 'spine_01'); r.data.pose_position = 'POSE'
    if sim:
        g = o.vertex_groups.new(name='pin')
        for v in o.data.vertices: g.add([v.index], max(0., min(1., (v.co.z-.86)/.24)), 'REPLACE')
        m = o.modifiers.new('cloth', 'CLOTH'); o.modifiers.move(len(o.modifiers)-1, 1); s = m.settings; s.vertex_group_mass = 'pin'; s.quality = 7; s.mass = .5; s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 8; s.bending_stiffness = 1.2; s.air_damping = 1.; m.collision_settings.distance_min = .012; m.collision_settings.collision_quality = 3; m.point_cache.frame_start = -14; m.point_cache.frame_end = n+2
        for k in ('cortu_cargo_pants',): c = O[k].modifiers.new('col', 'COLLISION'); O[k].collision.thickness_outer = .012; O[k].collision.cloth_friction = 6
def kitmats():
    a = bpy.data.materials
    f = lambda n: next(m for m in a if m.name.startswith(n)); return f('strap leather') if any(m.name.startswith('strap leather') for m in a) else f('coat'), f('brass'), f('sigil')
def hero_r(n): r, O = load('rusty', n); return Ch(r), O
def hero_v(n): r, O = load('van', n); return Ch(r), O
def goons(n): r, O = load('goon', n); return Ch(r), O, O['carbine']
MUZ = V((0, .074, .59))
def muz(m): return m @ MUZ
def stancer(c, n, pos, yaw, a=385): return c.clip('139_05', a, n+1, 0, pos, yaw, .45)
def fist(c, f, sd, k=.92): c.fingers(f, sd, k, .85)
def relax(c, fr):
    for f in fr: c.fingers(f, 'l', [.22, .3, .36, .42], .25); c.fingers(f, 'r', [.22, .3, .36, .42], .25)
def P_(c, f, b, off=(0, 0, 0)):
    H, A = c.fk(f); return H[b]+A[b] @ c.rest[b].inverted() @ V(off)
SH = {}
def shotdef(fn): SH[fn.__name__] = fn; return fn
@shotdef
def s1(n):
    r, R = hero_r('rusty'); v, O = hero_v('van'); r.clip('105_33', 1840, n+2, 0, (-.62, 6.0, 0), 0, 1.12); v.clip('104_19', 215, n+16, -14, (.72, 9.3, 0), 0, .92); relax(r, r.F); relax(v, v.F); coat(O, v.r, 1, n)
    for f in r.F: r.look(f, (0, -8, 1.6+.3*math.sin(f*.05)), .8)
    for f in v.F: v.look(f, (2.5*ease(f, 26, 44)-1.5*ease(f, 58, 70), -6, 1.9), .8)
    r.key(); v.key(); lamp('kick', 'SPOT', (-3., 1.5, 3.2), (0, 4.4, 1.1), srgb('#ffc890'), 260, .5, 60)
    camera(n, lambda f: ((.95-.45*f/n, -.6+.75*f/n, .52+.06*f/n), (.05, 6, 1.62-.27*ease(f, 0, n)), 33+5*f/n, 2.8, P_(r, max(0, min(f, n)), 'head')))
@shotdef
def s2(n):
    r, R = hero_r('rusty'); v, O = hero_v('van'); r.clip('105_33', 1950, n+2, 0, (-.4, 2.6, 0), 0, 1.1); v.clip('104_19', 300, n+16, -14, (.75, 3.9, 0), 0, .85); relax(r, r.F); relax(v, v.F); coat(O, v.r)
    ds = P_(r, 24, 'spine_03', (0, -.3, .1))
    for f in r.F:
        k = ease(f, 21, 26)*(1-ease(f, 32, 36)); r.look(f, V((0, -8, 1.4)).lerp(P_(r, f, 'spine_03')+V((-.05, -1.1, .02)), k), .85)
    r.key(); v.key(); org = V((-3.5, -13, 6.5)); hd = [P_(r, max(0, min(f, n)), 'head') for f in range(n+3)]
    def laser(f):
        if f < 9: return
        S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); k = ease(f, 9, 21); c = P_(r, f, 'spine_03'); t = c+V((-.23*(1-k)+.02*math.sin(f*.7), 0, .19*(1-k)+.085+.012*math.sin(f*.45))); d = (t-org).normalized(); ok, p, nn, *_ = S.ray_cast(dg, org+d*10, d)
        if ok: F.ball(p+nn*.003, .0085, 'dot'); F.tube([org, p], [.004, .0016], 'beam', 5); F.light(p+nn*.05, '#ff2010', .55, .02)
    F.add(laser); lamp('key', 'AREA', (-1.9, .2, 2.1), (-.4, 2, 1.2), srgb('#ffc99a'), 34, .8); lamp('eye', 'AREA', (.9, .1, 1.1), (-.4, 2, 1.2), srgb('#7fdfe0'), 7, .6)
    camera(n, lambda f: (hd[f]+V((.34, -1.42, .1)), hd[f]+V((.02, 0, .045-.1*ease(f, 7, 18))), 46, 2., (hd[f]+V((0, -.1, 0))-hd[f]-V((.34, -1.42, .1))).length+.0), hh=1.6)
@shotdef
def s3(n):
    g, G, w = goons('g1'); g.clip('139_09', 440, n+2, 0, (-.75, -12.35, 0), PI, .4); m = {}; SH_ = (9, 12, 15, 19, 22)
    for f in g.F: rc = max([math.exp(-(f-q)*.8) for q in SH_ if f >= q] or [0]); m[f] = gunhold(g, f, w, (-.4, 1.2, 1.2), rc, low=.16*(1-ease(f, 0, 5)))
    g.key(); hp = P_(g, 9, 'head', (0, -.08, .06)); mz = muz(m[9])
    for q in SH_: a = muz(m[q]); F.bolt(a, a+(V((-.4, 1.2, 1.2))-a)*1.4, q, hit=False); snd(q, 'shot')
    lamp('key', 'AREA', hp+V((1.5, .9, 1.)), hp, srgb('#ffb070'), 48, .5); lamp('rim', 'AREA', hp+V((-1.2, -1.2, .8)), hp, srgb('#70b8ff'), 60, .6)
    hh_ = {f: P_(g, f, 'head', (0, -.08, .06)) for f in g.F}; c_ = lambda f: max(0, min(f, n)); dz = lambda f: V((0, 0, (hh_[c_(f)].z-hp.z)))
    camera(n, lambda f: (hp.lerp(mz, .8)+V((.52-.07*f/n, .34, -.06))+dz(f)*.8, hp.lerp(hh_[c_(f)], .85)+V((.05, 0, -.055)), 52, 2.4, hh_[c_(f)]+V((0, .06, 0))), [(q, .012) for q in SH_])
def shieldat(c, f): return P_(c, f, 'spine_03')+V((0, .1, .02))
@shotdef
def s4(n):
    r, R = hero_r('rusty'); v, O = hero_v('van'); stancer(r, n+2, (.85, .8, 0), 0); hd = math.atan2(-2.75, 3.); v.clip('128_09', 22, 31, 2, (.55, 2.6, 0), hd, 1.)
    for f in range(-14, 2): v.F[f] = {k: (dict(x) if isinstance(x, dict) else x.copy()) for k, x in v.F[2].items() if k in ('R', 'root', 'W')}
    for f in range(33, n+2): v.F[f] = {k: (dict(x) if isinstance(x, dict) else x.copy()) for k, x in v.F[32].items() if k in ('R', 'root', 'W')}
    sh = Shield(); kk = lambda f: ease(f, 11, 19)
    for f in r.F:
        b = V((0, .16*ease(f, 16, 40), 0)); r.F[f]['root'] += b; r.F[f]['root'].z -= .05*ease(f, 9, 18); r.twistto(f, (.3, -8, 1), .9, offs=18*ease(f, 6, 14)); r.look(f, (0, -9, 1.6)); H, _ = r.fk(f); k = ease(f, 6, 13); j = mn.noise(V((f*.8, 1, 1)))*.012*(f > 16)
        r.ik(f, 'r', H['upperarm_r'].lerp(V((r.F[f]['root'].x-.1, r.F[f]['root'].y-.52+j, 1.16+j)), 1) if k > .02 else H['hand_r'], (-.8, .2, -.6), k); fw = V((0, -.35, 1)).lerp(V((0, -.15, 1)), k); 
        if k > .3: r.hand(f, 'r', fw, (0, 1, .2)); r.fingers(f, 'r', [.12, .1, .12, .2], .1)
        else: r.fingers(f, 'r', .4)
        r.ik(f, 'l', V((r.F[f]['root'].x+.36, r.F[f]['root'].y-.2, .86)), (.8, .5, -.3), .8*ease(f, 5, 12)); fist(r, f, 'l')
    r.key(); v.key(); coat(O, v.r, 0); ps = [shieldat(r, f) for f in range(n+2)]; UPD.append(lambda f: sh.set(f, kk(f), ps[f])); g = np.random.default_rng(4)
    for i in range(27):
        f0 = 2+int(i*1.75)+int(g.integers(0, 2)); a = [V((-.6, -11.6, 1.35)), V((2.2, -11.4, 1.25)), V((-3.6, -12.6, 6.4))][i % 3]
        if i % 5 == 4 or f0 < 9: b = V((g.uniform(-2.6, 2.4), g.uniform(1.2, 5), .02)) if g.random() < .6 else V((3.9*(1 if g.random() < .5 else -1), g.uniform(-1, 3), g.uniform(.7, 2.3))); nn = V((0, 0, 1)) if b.z < .1 else V((-np.sign(b.x), 0, 0))
        else:
            fc = min(n, f0+6); c = ps[fc]; q = c+V((g.uniform(-.42, .42), 0, g.uniform(-.4, .4))); d = (q-a).normalized(); oc = a-c; B = oc.dot(d); b = a+d*(-B-math.sqrt(max(B*B-oc.dot(oc)+sh.r**2, 0))); nn = (b-c).normalized()
        fh = F.bolt(a, b, f0, n=nn, hit=(b-ps[min(n, f0+6)]).length > 1.3); snd(f0, 'shot'); snd(fh, 'hit')
        if (b-ps[min(n, fh)]).length < 1.3: sh.hits.append((fh, b)); F.sparks(b, nn, fh, 9, 3.2, 'arcg', 7, 45, '#40ffe8'); F.sparks(b, nn, fh, 6, 4, 'spark', 7, 0)
    snd(12, 'shield'); F.add(lambda f: kk(f) > .05 and F.light(ps[f]+V((0, -.75, .1)), '#2fe8d8', 46*kk(f), .4)); F.add(lambda f: 5 < f and F.crackle(P_(r, min(f, n), 'hand_r', (0, 0, 0)), .1, f, 4, .004))
    lamp('key', 'AREA', (3., -1.6, 2.6), (.6, .8, 1), srgb('#ffba7c'), 90, .8)
    camera(n, lambda f: ((-.95+.35*f/n, -3.2+.35*f/n, .78), (-.12+.55*ease(f, 14, 38), 1.4, .98), 31+10*ease(f, 14, n), 2.8, P_(r, max(0, min(f, n)), 'head')), [(12, .01), (25, .006), (34, .007)], 1.8)
@shotdef
def s5(n):
    r, R = hero_r('rusty'); g, G, w = goons('g1'); g2, G2, w2 = goons('g2'); stancer(r, n+2, (.85, .8, 0), 0, 395); T = V((-.75, -11.3, .75)); f1 = 13
    for f in r.F:
        k = ease(f, 2, 8); p = ease(f, 9, 13); c = k*(1-p); r.twistto(f, T, 1., offs=-42*c+34*p-8*ease(f, 24, 36)); r.look(f, T); r.F[f]['root'] += V((-.02, .06*c-.2*p, -.04*c-.03*p)); H, _ = r.fk(f); s = H['upperarm_r']; d = (T-s).normalized(); rec = .06*math.exp(-abs(f-14)*.3)*mn.noise(V((f*2., 0, 0)))
        a = s+V((-.3, .2, -.12)); b = s+d*(.5+rec)+V((0, 0, .02)); r.ik(f, 'r', a.lerp(b, p), (-.7, .3, -.5), k); r.hand(f, 'r', d, (0, 0, 1)); fist(r, f, 'r') if p < .9 else r.fingers(f, 'r', .15, .1); r.ik(f, 'l', H['upperarm_l']+V((.16, -.05, -.42)), (.7, .5, -.2), .8); fist(r, f, 'l')
    g.clip('90_18', 72, n+3-f1, f1, (-.75, -12.2, 0), PI, 1.15); h = {k: x for k, x in g.F[f1].items()}
    for f in range(0, f1): g.F[f] = dict(R={k: x.copy() for k, x in h['R'].items()}, root=h['root'].copy(), W={})
    g2.clip('139_09', 440, n+2, 0, (2.3, -11.6, 0), PI, .4); shots2 = (3, 6, 9, 26, 29, 33, 37)
    for f in sorted(g.F):
        if f < f1: gunhold(g, f, w, (.8, .8, 1.1))
        else: t = (f-f1)/24; g.F[f]['root'] += V((-.9*t*(t < .8)-.72*(t >= .8), -2.4*min(t, .7), max(0, 3.4*t-4.9*t*t))); w.hide_render = False; w.location = V((-.7, -12, 1.35))+V((1.6*t, -.8*t, 4.2*t-4.9*t*t)); w.location.z = max(.04, w.location.z); w.keyframe_insert('location', frame=f); w.rotation_quaternion = Euler((t*7, t*5, 1+t*3)).to_quaternion(); w.keyframe_insert('rotation_quaternion', frame=f)
    mm = {f: gunhold(g2, f, w2, (.8, .8, 1.1), max([math.exp(-(f-q)*.8) for q in shots2 if f >= q] or [0])) for f in sorted(g2.F)}
    for q in shots2: a = muz(mm[q]); b = V((3.9, 1.2+.4*q % 2, 1.6)) if q > 12 else V((1.5, .2, 1.2)); F.bolt(a, b, q, n=(-1, 0, 0)); snd(q, 'shot')
    r.key(); g.key(); g2.key(); fr = lambda f: P_(r, max(0, min(f, n)), 'hand_r', (0, -.12, 0))
    def zap(f):
        if 3 < f < f1+13: F.crackle(fr(f), .1+.1*ease(f, 3, f1), f, 6 if f < f1 else 9, .006); F.light(fr(f), '#48f4e4', 40*ease(f, 3, f1))
        if f1 <= f < f1+11: [F.arc(fr(f), T+V((.15*j, 0, .1*j)), f, .021-.007*j, .075, j, br=6-j, bright=1.5-.5*j) for j in range(2 if f < f1+8 else 1)]
    F.add(zap); snd(3, 'charge'); snd(f1, 'zap'); snd(f1+2, 'boom'); cl = Cloud('blast', T+V((0, .1, .1)), f1+2, 1.35, 2.5); sm = Cloud('blast smoke', T+V((0, -.3, .5)), f1+9, 3., 2.7, False, .9, .9); UPD.extend([cl, sm]); F.sparks(T, (0, .8, 1), f1+2, 170, 13, life=24, e=2600, spread=1.2); F.add(lambda f: 0 <= f-f1-2 < 18 and F.light(T+V((0, .3, .8)), '#ff8a3a', 2600*math.exp(-(f-f1-2)*.2), .6))
    debris(T, f1+2, 1.4); lamp('rim', 'AREA', (3., 1.8, 2.8), (.8, .8, 1.1), srgb('#ffb070'), 70, .7)
    camera(n, lambda f: ((-.05+.12*f/n, 3.35-.15*f/n, 1.86), (.42, -9, .3), 29, 4., 5+6*ease(f, 9, 14)), [(f1, .012), (f1+2, .035)], 1.6)
def debris(T, f0, R, seed=1, N=46, keep=False):
    """nearby cover and splinters blown about, ballistic with one bounce"""
    g = np.random.default_rng(seed); L = [(o, o.matrix_world.copy()) for o in bpy.data.objects if o.name.split('.')[0] in ('concrete_road_barrier', 'Barrel_01', 'Barrel_02', 'barrel_03', 'wooden_military_crate') and (V((o.matrix_world.translation.x, o.matrix_world.translation.y, 0))-V((T.x, T.y, 0))).length < R+.9]; wd = next(o for o in bpy.data.objects if o.name.startswith('wooden_military')).data.materials[0]; cm = next(o for o in bpy.data.objects if o.name.startswith('concrete_road')).data.materials[0]
    for i in range(N):
        p = Part('shard'); s = g.uniform(.02, .11, 3)*(1, .7, .4); p.box(tuple(s), m=wd if i % 2 else cm, bev=.002); o = p.obj(); o.matrix_world = M.Translation(T+V(g.normal(0, .15, 3))); L.append((o, o.matrix_world.copy()))
    D = []
    for o, m in L:
        sm_ = o.name.startswith('shard'); d = (m.translation-T); d.z = 0; d = d.normalized() if d.length > .05 else V((0, -1, 0)); v = V(g.normal(0, 1, 3))*3.4+V((0, .6, 4.5)) if sm_ else d*g.uniform(1.4, 2.4)+V((0, -.6, g.uniform(2.4, 3.6)*(.45 if 'concrete' in o.name else 1))); D.append((o, m, v, V(g.normal(0, 1, 3)).normalized(), g.uniform(5, 16) if sm_ else g.uniform(1, 2.4), sm_))
    def up(f):
        t = (f-f0)/24
        for o, m, v, ax, w, sm_ in D:
            if sm_: o.hide_render = t < 0
            if t <= 0: o.matrix_world = m; continue
            z0 = m.translation.z; tl = (v.z+math.sqrt(max(v.z**2+19.6*z0, 0)))/9.8; q = min(t, tl); x = m.translation+v*q+V((0, 0, -4.9*q*q)); a = w*q
            if t > tl: u = min(t-tl, .35); x += V((v.x, v.y, 0))*u*.45*(1-u); x.z = max(.02 if sm_ else 0, x.z+1.2*u-4.9*u*u); a += w*u*.5
            o.matrix_world = M.Translation(x) @ M.Rotation(a, 4, ax) @ m.to_quaternion().to_matrix().to_4x4()
    UPD.append(up)
@shotdef
def s6(n):
    v, O = hero_v('van'); v.clip('139_09', 330, n+16, -14, (-2.1, -.75, 0), .12, .76); T = V((-3.7, -12.9, 6.3)); FR = (30, 40)
    for f in v.F:
        k = ease(f, 6, 22); v.twistto(f, (-2.6, -10, 1), .9, offs=26*k); v.look(f, T if f > 14 else (0, -9, 1.2), .95, 50); H, _ = v.fk(f); s = H['upperarm_r']; d = (T-s).normalized(); rc = max([math.exp(-(f-q)*.35) for q in FR if f >= q] or [0]); v.ik(f, 'r', s+d*(.52-.1*rc)+V((-.03, 0, .02+.05*rc)), (-.5, .2, -.8), k)
        if k > .25: v.hand(f, 'r', V((d.x, d.y, 1.5)), -d); v.fingers(f, 'r', [.02, .12, .22, .3], .05)
        else: v.fingers(f, 'r', .3)
        v.ik(f, 'l', H['upperarm_l']+V((.1, -.36, -.3)), (.6, .3, -.6), .7*k); v.fingers(f, 'l', [.4, .5, .6, .6], .4)
    v.key(); coat(O, v.r, 1, n); hd = {f: P_(v, f, 'hand_r', (0, 0, 0)) for f in range(0, n+2)}; hp = {f: P_(v, f, 'head', (0, -.05, .07)) for f in range(0, n+2)}; dr = lambda f: (T-hd[f]).normalized()
    def cast(f):
        f = max(0, min(f, n)); k = ease(f, 10, 24)
        if k > .02: F.sigil(hd[f]+dr(f)*.2+V((0, 0, .06)), dr(f), .25, f, k); F.crackle(hd[f]+dr(f)*.2+V((0, 0, .06)), .05+.05*k, f, 6, .004, 1, 'lil')
        if 16 < f: F.orb(hd[f]+dr(f)*.21+V((0, 0, .06)), dr(f), .055*max(ease(f, 16, FR[0]-1)*(f < FR[0]), ease(f, FR[0]+3, FR[1]-1)*(FR[0] < f < FR[1])), f, 0) if f not in FR and f < FR[1] else None
        for q in FR:
            t = f-q
            if 0 <= t < 14: F.orb(hd[q]+dr(q)*(.3+t*1.15), dr(q), .1, f, 1.1); t < 3 and F.light(hd[q]+dr(q)*.3, '#a060ff', 150*(1, .5, .2)[t])
    F.add(cast); snd(14, 'charge'); [snd(q, 'eldritch') for q in FR]; g = np.random.default_rng(2)
    for i in range(13): f0 = 1+i*4; b = V((-2.2+g.uniform(-.7, .7), -2.22, g.uniform(.25, .75))) if i % 3 else V((-3.9, g.uniform(-1.5, 1), g.uniform(1.2, 2.4))); a = V((2.2, -11.4, 1.3)); F.bolt(a, b, f0, n=(0, -1, .5) if i % 3 else (1, 0, 0)); snd(f0, 'shot'); snd(f0+4, 'hit')
    lamp('key', 'AREA', (-.4, -2.9, 2.5), (-2.1, -.9, 1.5), srgb('#ffc090'), 26, .7); lamp('rim', 'AREA', (-3.4, 1.2, 2.6), (-2.1, -.8, 1.4), srgb('#7ab8ff'), 90, .8)
    camera(n, lambda f: ((-1.15-.12*f/n, -3.05+.25*f/n, 1.02), hp[max(0, min(f, n))].lerp(V((-2.1, -1., 1.35)), .35)+V((-.36, 0, .17)), 28, 2.2, hp[max(0, min(f, n))]), [(q, .012) for q in FR], 1.6)
@shotdef
def s7(n):
    F.flk = .2; g, G, w = goons('sn'); f1 = 12; base = V((-4.0, -12.8, 5.19))+V(getattr(F, 'off', (0, 0, 0))); g.clip('90_18', 72, n+3-f1, f1, tuple(base), PI, 1.1); h = g.F[f1]
    for f in range(0, f1): g.F[f] = dict(R={k: x.copy() for k, x in h['R'].items()}, root=h['root'].copy(), W={})
    T = V((-2.1, -1, 1.2)); SS = (2, 5, 8); mm = {}
    for f in sorted(g.F):
        if f < f1: mm[f] = gunhold(g, f, w, T, max([math.exp(-(f-q)*.8) for q in SS if f >= q] or [0]))
        else: t = (f-f1)/24; H, _ = g.fk(f); g.turn(f, 'upperarm_r', (1, 0, 0), -70*smooth(t*3)); g.turn(f, 'upperarm_l', (1, 0, 0), -95*smooth(t*3)); w.location = mm[f1-1].translation+V((1.5*t, .4*t, 2.6*t-4.9*t*t)); w.keyframe_insert('location', frame=f); w.rotation_quaternion = (M.Rotation(t*7, 3, V((1, .4, .2)).normalized()) @ mm[f1-1].to_3x3()).to_quaternion(); w.keyframe_insert('rotation_quaternion', frame=f)
    g.key(); ch = P_(g, f1, 'spine_03', (0, -.14, .08)); d = (ch-T).normalized()
    for q in SS: a = muz(mm[q]); F.bolt(a, T, q, hit=False); snd(q, 'shot')
    F.add(lambda f: f1-6 <= f < f1 and F.orb(ch-d*(f1-f)*1.15, d, .1, f, 1.1)); F.sparks(ch, -d, f1, 60, 5.5, 'lil', 15, 260, '#9a50ff'); F.sparks(ch, -d, f1, 26, 4, 'lilc', 10, 0); snd(f1, 'thud'); F.add(lambda f: f1 <= f < f1+9 and F.crackle(P_(g, min(f, n), 'spine_03'), .34, f, 12, .006*(1-(f-f1)/9)+.001, 2, 'lil'))
    lamp('key', 'AREA', base+V((2., 1.8, 2.4)), base+V((0, 0, 1.2)), srgb('#ffb478'), 70, .7); lamp('rim', 'AREA', base+V((.4, -2.6, 2.6)), base+V((0, 0, 1.3)), srgb('#78b8ff'), 120, .8)
    camera(n, lambda f: (base+V((1.75, 2.25-.1*f/n, .78)), base+V((.12, -.25-.25*ease(f, f1, f1+12), 1.42-.4*ease(f, f1, f1+13))), 28, 2.4, base+V((0, -.1, 1.3))), [(f1, .03)], 2.)
@shotdef
def s8(n):
    r, R = hero_r('rusty'); stancer(r, n+2, (.85, .6, 0), 0, 400); T = V((.9, -10.6, 9.6)); f1 = 21
    for f in r.F:
        k = ease(f, 8, 18); r.twistto(f, (.9, -10, 1), .8, offs=24*k); r.look(f, (.9, -10, 1.3+13*ease(f, 2, 9)), 1., 48); H, _ = r.fk(f); s = H['upperarm_r']; d = (T-s).normalized(); rc = math.exp(-(f-f1)*.3) if f >= f1 else 0; r.ik(f, 'r', s+d*(.47-.05*rc)+V((-.05, 0, 0)), (-.7, .1, -.6), k); r.hand(f, 'r', d, (0, .6, .8)) if k > .4 else None; r.fingers(f, 'r', .15 if k > .8 else .7, .2); r.ik(f, 'l', H['upperarm_l']+V((.17, -.12, -.42)), (.7, .4, -.2), .8); fist(r, f, 'l')
    r.key(); fr = lambda f: P_(r, max(0, min(f, n)), 'hand_r', (0, -.12, 0)); hp = P_(r, 14, 'head', (0, -.05, .05))
    def z(f):
        if f > 7: F.crackle(fr(f), .07+.12*ease(f, 7, f1), f, 8, .005); F.light(fr(f)+V((0, .05, .0)), '#48f4e4', 26*ease(f, 7, f1), .08)
        if f1 <= f < f1+9: F.arc(fr(f), T, f, .011, .05, 1, br=6, bright=.55)
    F.add(z); snd(8, 'charge'); snd(f1, 'zap'); lamp('key', 'AREA', (2.4, -.9, 1.9), hp, srgb('#ffb880'), 34, .6); lamp('rim', 'AREA', (-.6, 2., 2.2), hp, srgb('#78b8ff'), 60, .6)
    camera(n, lambda f: ((1.32-.05*f/n, -.95+.06*f/n, .86), hp+V((-.1, 0, -.05+.04*ease(f, 8, 20))), 34, 2.2, hp), [(f1, .02)], 1.6)
@shotdef
def s9(n):
    g2, G2, w2 = goons('g2'); r, R = hero_r('rusty'); stancer(r, n+2, (1.45, -1.1, 0), 0, 400); T0 = V((.7, -11.4, 0)); f0, z0 = 9, 6.7; fl = f0+int(24*math.sqrt(2*z0/9.8)); ju = 14
    for f in r.F: r.twistto(f, (.7, -10, 1), .8); r.look(f, (.7, -10.5, 1.2+6*(1-ease(f, f0+6, fl)))); H, _ = r.fk(f); r.ik(f, 'r', H['upperarm_r']+V((-.16, -.42, .3-.6*ease(f, 14, 28))), (-.7, .2, -.6), 1-ease(f, 16, 32)); r.fingers(f, 'r', .3); fist(r, f, 'l')
    g2.clip('128_09', 24, 30, ju, (1.6, -11.9, 0), PI-.14, 1.); h = g2.F[ju]
    for f in range(0, ju): g2.F[f] = dict(R={k: x.copy() for k, x in h['R'].items()}, root=h['root'].copy(), W={}); g2.look(f, (.7, -11, 1.4+6*ease(f, 5, 10)), .9)
    for f in range(ju+30, n+2): g2.F[f] = dict(R={k: x.copy() for k, x in g2.F[ju+29]['R'].items()}, root=g2.F[ju+29]['root'].copy(), W={})
    for f in g2.F: g2.F[f]['root'].y += 1.*ease(f, ju, ju+20)
    r.key(); g2.key(); w2.matrix_world = M.Translation((2.35, -9.2, .1)) @ M.Rotation(1.57, 4, 'X'); 
    p = next(o for o in bpy.data.objects if o.name.startswith('stack')); C_ = bpy.data.objects.new('drop', p.data); bpy.context.scene.collection.objects.link(C_); C_.color = (*srgb('#2a86a0'), 1); g = Part('sling'); K = bpy.data.materials
    for sx in (-1, 1):
        for sy in (-1, 1): g.tube([(sx*1.1, sy*2.9, 1.3), (sx*.12, sy*.3, 3.1)], .022, K['set steel'], 8, 2)
    g.box((.5, .8, .3), (0, 0, 3.2), K['crane yellow'], .03).cyl(.03, .03, 5., (0, 0, 5.8), K['set steel'], 0, seg=10); sl = g.obj(); cz = V((.7, -11.4, z0+1.3)); clampp = cz+V((0, 0, 3.1)); sl.matrix_world = M.Translation(cz); sl2 = sl.copy(); bpy.context.scene.collection.objects.link(sl2); UPD.append(lambda f: sl2.__setattr__('hide_render', True))
    C_.rotation_mode = 'XYZ'
    for f in range(0, n+2):
        t = max(0, (f-f0)/24); tl = (fl-f0)/24; z = max(z0-4.9*t*t, 0); u = max(0, t-tl); tilt = .16*min(t/tl, 1)*(1-smooth(u*5)); z += .16*abs(math.sin(u*11))*math.exp(-u*7)*(u > 0)
        C_.location = (.7, -11.4, z+1.3+tilt*1.6*(u == 0)); C_.rotation_euler = (-tilt-.012, .03*min(t, 1), PI+.06*min(t*1.3, 1)); C_.keyframe_insert('location', frame=f); C_.keyframe_insert('rotation_euler', frame=f)
    hand = lambda f: P_(r, max(0, min(f, n)), 'hand_r', (0, -.12, 0)); F.add(lambda f: 1 <= f < 9 and F.arc(hand(f), clampp, f, .022, .06, 3, br=6)); F.sparks(clampp, (0, .3, -.6), 3, 90, 7, life=26, e=900); F.sparks(clampp, (0, .3, -.4), 8, 90, 7, life=28, e=900)
    for i in range(6): F.sparks(V((.7+(-1.2 if i % 2 else 1.2), -13.6+i*.9, .06)), (-1 if i % 2 else 1, .5, .5), fl, 26, 6, life=13, e=200)
    du = Cloud('dust', V((.7, -10.6, 0)), fl, 6., 6.6, False, .36, .42); du.dens = 1.7; UPD.append(du); debris(V((.9, -10.4, .2)), fl, 1.9, 5, 60); snd(1, 'zap'); snd(4, 'zap'); snd(f0, 'clank'); snd(fl, 'slam')
    UPD.append(lambda f: [o.__setattr__('hide_render', True) for o in crushed] if f > fl+1 else None); crushed = [o for o in bpy.data.objects if o.name.split('.')[0] in ('wooden_military_crate',) and -2 < o.location.x < 2.4 and -14.5 < o.location.y < -8.2]
    for o in bpy.data.objects:      # the lane lamp hangs in the container's path: move it over the left wall side
        t_ = o.matrix_world.translation
        if (o.name.startswith('hanging_industrial_lamp') and abs(t_.y+12.6) < .3) or o.name.startswith('sodium -12.6'): o.location.x -= 3.3
        elif o.name.startswith('bulb') and o.type == 'MESH' and abs(o.data.vertices[0].co.y+12.6) < .5: o.location.x -= 3.3
    lamp('top', 'SPOT', (.7, -5.5, 9.), (.9, -11, 2), srgb('#bcd8ff'), 6500, .4, 64); lamp('front', 'AREA', (-2.6, -4.6, 3.6), (.8, -10.5, 1.8), srgb('#ffc288'), 520, 1.4)
    camera(n, lambda f: ((-.25, 2.9-.9*f/n+.2*ease(f, fl, fl+8), .72), (.62, -11, 5.1-3.3*ease(f, f0+3, fl-1)), 28, 4., 5.5+5*ease(f, 8, 16)), [(fl, .05), (1, .008)], 1.6)
@shotdef
def s10(n):
    r, R = hero_r('rusty'); v, O = hero_v('van'); r.clip('105_33', 1840, n+2, 0, (1.1, .35, 0), 0, 1.05); v.clip('104_19', 215, n+16, -14, (2.2, -.75, 0), 0, .72); relax(r, r.F); relax(v, v.F); coat(O, v.r, 1, n)
    for f in r.F: r.look(f, (3.9, -2.6, 2.2), .75*ease(f, 34, 48)*(1-ease(f, 70, 80)), 60)
    for f in v.F: v.look(f, (.5, -8, 1.4), .7)
    r.key(); v.key(); ad = bpy.data.objects['ad']; UPD.append(lambda f: ad.data.materials.__setitem__(0, bpy.data.materials['ad holed 31' if f < 54 else 'ad holed 32'])); snd(54, 'ding'); snd(12, 'fizz'); snd(33, 'fizz')
    for q in (12, 33, 62): F.sparks(V((3.88, -3.9, 3.2)), (-1, .1, -.4), q, 26, 2.6, life=16, e=24)
    dr_ = Cloud('drift', V((1., -8.6, 0)), -40, 9., 3.2, False, .3, .5); dr_.dens = .5; UPD.append(dr_); lamp('key', 'AREA', (-1.2, -2.8, 2.6), (1.4, -1.6, 1.1), srgb('#ffb880'), 150, 1.).visible_glossy = False  # else it mirrors in the billboard
    camera(n, lambda f: ((-3.1+.25*f/n, -1.75-.3*f/n, 1.3), (3.9, -2.0-.15*f/n, 1.86), 27, 2.6, 4.3+2.7*ease(f, 36, 50)))
def bakecloth(S, n, out, k):
    """run the cloth once, store it as a PC2 point cache, play that back through a Mesh Cache modifier"""
    import struct
    o = next(o for o in bpy.data.objects if any(m.type == 'CLOTH' for m in o.modifiers)); hide = [m for m in o.modifiers if m.type in ('SUBSURF', 'SOLIDIFY')]; fn = os.path.abspath(f'{out}/coat_{k}.pc2'); nv = len(o.data.vertices)
    if not os.path.exists(fn):
        for m in hide: m.show_viewport = False
        D = []
        for f in range(-14, n+3):
            S.frame_set(f); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); c = np.empty(nv*3, np.float32); e.data.vertices.foreach_get('co', c); D.append(c)
        with open(fn+'.t', 'wb') as h: h.write(struct.pack('<12siiffi', b'POINTCACHE2\0', 1, nv, -14., 1., len(D))); [h.write(c.tobytes()) for c in D]
        os.replace(fn+'.t', fn)
    for m in [m for m in o.modifiers if m.type in ('CLOTH', 'ARMATURE')]: o.modifiers.remove(m)
    for x in bpy.data.objects:
        for m in [m for m in x.modifiers if m.type == 'COLLISION']: x.modifiers.remove(m)
    for m in hide: m.show_viewport = True
    m = o.modifiers.new('cache', 'MESH_CACHE'); m.cache_format = 'PC2'; m.filepath = fn; m.frame_start = -14; m.interpolation = 'LINEAR'; o.modifiers.move(len(o.modifiers)-1, 0)
def post(S):
    ng = bpy.data.node_groups.new('post', 'CompositorNodeTree'); S.compositing_node_group = ng; ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); ld = ng.nodes.new('CompositorNodeLensdist'); go = ng.nodes.new('NodeGroupOutput')
    for k, v in (('Type', 'Bloom'), ('Threshold', 1.3), ('Strength', .42), ('Size', .62), ('Quality', 'Medium'), ('Maximum', 18.)): gl.inputs[k].default_value = v
    try: ld.inputs['Dispersion'].default_value = .006; ld.inputs['Distortion'].default_value = -.004
    except Exception as x: print('lens', x)
    ng.links.new(rl.outputs[0], gl.inputs[0]); ng.links.new(gl.outputs[0], ld.inputs[0]); ng.links.new(ld.outputs[0], go.inputs[0])
if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('shots'); A.add_argument('--f'); A.add_argument('--w', type=int, default=1120); A.add_argument('--spp', type=int, default=12); A.add_argument('--out', default='fr'); A.add_argument('--threads', type=int, default=0); A.add_argument('--events', action='store_true'); a = A.parse_args(); os.makedirs(a.out, exist_ok=True); names = list(LEN)
    for k in a.shots.split(','):
        n = LEN[k]; off = sum(LEN[x] for x in names[:names.index(k)]); fr = [int(x) for x in a.f.split(',')] if a.f else range(1, n+1); fr = [min(x, n) for x in fr]
        if not a.events and all(os.path.exists(f'{a.out}/{off+f:04d}.png') for f in fr): continue
        t = time.time(); SND.clear(); S = start(); SH[k](n); S.frame_start = -14; S.frame_end = n+2; cycles(a.w, int(a.w/2.39/2)*2, a.spp, .06, a.threads); C = S.cycles; C.use_light_tree = False; C.max_bounces = 5; C.diffuse_bounces = 1; C.glossy_bounces = 2; C.transparent_max_bounces = 24; C.volume_biased = True; C.volume_step_rate = 1.5; C.volume_max_steps = 128; C.seed = 0; C.use_animated_seed = True; S.render.use_motion_blur = True; S.render.motion_blur_shutter = .45; S.render.fps = 24; post(S); S.view_settings.exposure = .35
        json.dump([[off+f, x] for f, x in SND], open(f'{a.out}/ev_{k}.json', 'w')); print('BUILT', k, round(time.time()-t, 1), flush=True)
        if a.events: continue
        sim = any(m.type == 'CLOTH' for o in bpy.data.objects for m in o.modifiers)
        if sim: bakecloth(S, n, a.out, k)
        for f in fr:
            fn = f'{a.out}/{off+f:04d}.png'
            if os.path.exists(fn): continue
            t = time.time(); S.frame_set(f); F.draw(f)
            for u in UPD: u(f)
            shot(fn); print('FRAME', k, f, round(time.time()-t, 1), flush=True)
