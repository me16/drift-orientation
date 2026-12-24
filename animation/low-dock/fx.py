"""Effects, rebuilt from scratch for every frame as a pure function of the frame number."""
from gear import *
import numpy as np
from mathutils import noise as mn
def rnd(*k): return np.random.default_rng(abs(hash(tuple(int(round(x*100)) if isinstance(x, float) else x for x in k))) % (2**32))
class FX:
    ls = 1.  # scale on violet spell light
    k = 1.   # muzzle flash size
    flk = 1.  # how hard muzzle flashes and bolts light the set (turn down where they would strobe)
    def __init__(s):
        s.items = []; s.mats = {}; s.names = []; s.o = bpy.data.objects.new('fx', bpy.data.meshes.new('fx')); bpy.context.scene.collection.objects.link(s.o)
        for k, c, e in (('bolt', '#ff3a1e', 26), ('core', '#ffd8b8', 60), ('spark', '#ffb050', 30), ('arc', '#a8fff4', 55), ('arcg', '#20d8c4', 16), ('lil', '#9a4cff', 22), ('lilc', '#ecd8ff', 60), ('dot', '#ff1008', 40), ('beam', '#ff1a10', .8)): s.mats[k] = emit('fx '+k, srgb(c), e); s.names.append(k); s.o.data.materials.append(s.mats[k])
        s.L = []
        for i in range(7):
            l = bpy.data.lights.new(f'fxl{i}', 'POINT'); l.shadow_soft_size = .12; o = bpy.data.objects.new(l.name, l); bpy.context.scene.collection.objects.link(o); s.L.append(o)
    def tube(s, P, r, k, seg=6):
        P = [V(p) for p in P]; n0 = len(s.v); r = r if isinstance(r, (list, tuple, np.ndarray)) else [r]*len(P); ki = s.names.index(k)
        for i, p in enumerate(P):
            z = P[min(i+1, len(P)-1)]-P[max(i-1, 0)]; z = z.normalized() if z.length > 1e-6 else V((0, 0, 1)); x = z.cross(V((.13, .31, .94))).normalized(); y = z.cross(x)
            s.v += [tuple(p+(x*math.cos(a)+y*math.sin(a))*r[i]) for a in (6.28318*j/seg for j in range(seg))]
        for i in range(len(P)-1):
            for j in range(seg): a = n0+i*seg; s.f.append((a+j, a+(j+1) % seg, a+seg+(j+1) % seg, a+seg+j)); s.m.append(ki)
        s.f.append(tuple(range(n0, n0+seg))); s.m.append(ki); s.f.append(tuple(range(len(s.v)-seg, len(s.v)))); s.m.append(ki)
    def ball(s, p, r, k): s.tube([V(p)+V((0, 0, r*math.sin(a))) for a in np.linspace(-1.5, 1.5, 9)], [r*math.cos(a) for a in np.linspace(-1.5, 1.5, 9)], k, 14)
    def light(s, p, col, e, soft=.12): e = e*(s.ls if col in ('#8a48ff', '#9a50ff', '#a060ff') else 1); s.l.append((V(p), srgb(col), e, soft))
    def draw(s, f):
        s.v, s.f, s.m, s.l = [], [], [], []
        for it in s.items: it(f)
        me = s.o.data; me.clear_geometry(); 
        if s.v: me.from_pydata(s.v, [], s.f); me.polygons.foreach_set('material_index', s.m); me.polygons.foreach_set('use_smooth', [True]*len(s.f))
        me.update(); s.l.sort(key=lambda a: -a[2])
        for i, o in enumerate(s.L):
            on = i < len(s.l); o.hide_render = not on; o.data.energy = s.l[i][2] if on else 0
            if on: o.location = s.l[i][0]; o.data.color = s.l[i][1]; o.data.shadow_soft_size = getattr(s, 'soft', s.l[i][3])
    # -- vocabulary
    def add(s, fn): s.items.append(fn)
    def sparks(s, p, n, f0, N=22, sp=5., k='spark', life=11, e=130, col='#ffa040', spread=1.):
        g = rnd(f0, float(p[0]), float(p[1]), N); D = np.array(V(n).normalized())*.9+g.normal(0, .62*spread, (N, 3)); D *= (g.uniform(.25, 1., N)**1.3*sp)[:, None]; lf = g.uniform(.35, 1, N)*life
        def d(f):
            t = f-f0
            if t < 0 or t > life: return
            if t < 3: s.light(V(p)+V(n)*.12, col, e*(1, .45, .15)[t])
            for i in range(N):
                if t > lf[i]: continue
                q = lambda tt: V(p)+V(D[i])*tt*(1-.012*tt*24/10)+V((0, 0, -4.9*tt*tt)); a, b = q((t+.6)/24), q(max(t-.35, 0)/24)
                if a.z < .01 or (bpy.context.scene.camera and (a-bpy.context.scene.camera.matrix_world.translation).length < .7): continue  # never right in the lens
                w = .004*(1-t/lf[i])+.0012; s.tube([b, a.lerp(b, .3), a], [w*.2, w, w*.6], k, 5)
        s.add(d)
    def bolt(s, a, b, f0, sp=2.1, hit=True, n=None, L=.95):
        a, b = V(a), V(b); d = b-a; D = d.length; d.normalize(); fh = f0+max(1, int(D/sp))
        def dr(f):
            t = f-f0
            if t == 0 or t == 1: s.flash(a, d, 1-.55*t, f)
            if t < 0 or t*sp > D+L: return
            h = min(t*sp+.4, D); l = max(h-L, 0)
            if h-l < .03: return
            p, q = a+d*h, a+d*l; s.tube([q, q.lerp(p, .5), q.lerp(p, .85), p], [.003, .018, .024, .006], 'bolt', 8); s.tube([q.lerp(p, .35), q.lerp(p, .75), p], [.002, .011, .004], 'core', 6); s.light(p, '#ff4422', 26*s.flk)
        s.add(dr)
        if hit: s.sparks(b, n or -d, fh)
        return fh
    def flash(s, a, d, k, f):
        k = k*s.k; g = rnd(f, 77, float(a[1])); a = V(a); d = V(d); u = d.cross(V((0, 0, 1))).normalized(); w = u.cross(d); s.tube([a, a+d*.1*k, a+d*.34*k], [.018*k, .042*k, .002], 'core', 9)
        for i in range(5): an = i*1.2566+g.uniform(-.2, .2); s.tube([a+d*.02, a+d*.07*k+(u*math.cos(an)+w*math.sin(an))*g.uniform(.08, .17)*k], [.016*k, .001], 'bolt', 6)
        s.light(a+d*.12, '#ff6a30', 95*k*s.flk)
    def arc(s, a, b, f, r=.016, k=.13, seed=0, n=6, br=4, bright=1.):
        g = rnd(f, seed, 5); P = [V(a), V(b)]; am = (V(b)-V(a)).length*k
        for _ in range(n):
            Q_ = [P[0]]
            for p, q in zip(P, P[1:]): Q_ += [(p+q)/2+V(g.normal(0, am*.42, 3)), q]
            P = Q_; am *= .52
        s.tube(P, [r*g.uniform(.65, 1.15) for _ in P], 'arc', 6); 
        for _ in range(br):
            i = int(g.integers(3, len(P)-6)); d = (P[-1]-P[0]).normalized(); q = P[i]; L_ = [q]; st = (V(b)-V(a)).length*g.uniform(.012, .03); dv = (d+V(g.normal(0, .5, 3))).normalized()
            for _ in range(int(g.integers(5, 13))): dv = (dv+V(g.normal(0, .32, 3))).normalized(); q = q+dv*st; L_.append(q)
            s.tube(L_, list(np.linspace(r*.36, .001, len(L_))), 'arcg' if g.random() < .5 else 'arc', 5)
        for u in (.12, .5, .9): s.light(V(a).lerp(V(b), u), '#5ffff0', 80*bright*g.uniform(.6, 1.2))
    def crackle(s, p, R, f, n=5, r=.005, seed=0, mat_='arc'):
        g = rnd(f, seed, 9)
        for i in range(n):
            u = V(g.normal(0, 1, 3)).normalized(); w = V(g.normal(0, 1, 3)).normalized(); a = V(p)+u*R*g.uniform(.4, 1); b = V(p)+w*R*g.uniform(.6, 1.5); L_ = [a.lerp(b, t)+V(g.normal(0, R*.16, 3))*(t*(1-t)*4) for t in np.linspace(0, 1, 9)]; s.tube(L_, r*g.uniform(.4, 1.1), mat_, 5)
    def orb(s, p, d, r, f, trail=1.):
        p, d = V(p), V(d).normalized(); u = d.cross(V((0, 0, 1))).normalized(); w = u.cross(d); s.ball(p, r*.62, 'lilc'); s.crackle(p, r*1.25, f, 7, r*.09, 3, 'lil')
        if trail:
            for j in range(3): s.tube([p-d*t*trail+(u*math.cos(t*9+j*2.09+f*.9)+w*math.sin(t*9+j*2.09+f*.9))*r*(1.15-.6*t) for t in np.linspace(0, 1, 26)], list(np.linspace(r*.22, .0015, 26)), 'lil' if j else 'lilc', 6)
        s.light(p, '#8a48ff', 55*r/.09)
    def sigil(s, p, d, R, f, k):
        """the talisman's working: nested turning hexagon rings in front of the hand"""
        p, d = V(p), V(d).normalized(); u = d.cross(V((0, 0, 1))).normalized(); w = u.cross(d)
        for j, (rr, n, sp, r_) in enumerate(((1., 48, .05, .0035), (.86, 6, -.09, .004), (.86, 6, -.09, .004), (.5, 6, .14, .003), (.3, 30, .1, .0025))):
            ph = f*sp+(math.pi/6 if j == 2 else 0); q = p+d*(.02*j); P = [q+(u*math.cos(a+ph)+w*math.sin(a+ph))*R*rr*k for a in np.linspace(0, 6.28318, n+1)]; s.tube(P, r_*k, 'lil', 5)
        for i in range(24): a = i*.2618+f*.05; c = u*math.cos(a)+w*math.sin(a); s.tube([p+c*R*k*1.04, p+c*R*k*(1.09 if i % 3 else 1.16)], .003*k, 'lilc', 4)
        s.light(p-d*.08, '#8a48ff', 15*k)
def cloudmat(name, fire):
    m = mat(name); n = NT(m); ob = n('TexCoord').outputs['Object']; T = n('Value'); T.name = 'T'; A = n('Value'); A.name = 'A'; r = n('VectorMath', {0: ob}, operation='LENGTH').outputs['Value']
    q = n('Mapping', {0: ob, 'Location': n('CombineXYZ', {2: n.math('MULTIPLY', T, -.35)})}).outputs[0]; ns = n.noise(q, 1.7 if fire else 2.6, 6 if not fire else 5, .62 if fire else .7); d = n.math('ADD', n.math('MULTIPLY', n.math('SUBTRACT', .82, r), 1.6), n.math('MULTIPLY', n.math('SUBTRACT', ns, .5), 3.6)); d = n.ramp(d, .1, .75 if fire else 1.5); d = n.math('MULTIPLY', d, n.ramp(r, 1., .86))
    if fire:
        h = n.math('MULTIPLY', n.ramp(n.math('ADD', n.math('MULTIPLY', n.math('SUBTRACT', ns, .5), 2.6), n.math('SUBTRACT', 1.15, n.math('MULTIPLY', T, 1.))), 0, 1.), d); cl = n.mix(n.ramp(h, .25, .9), (1., .1, .012), (1., .55, .16)); v = n('VolumePrincipled', {'Color': (.12, .1, .09, 1), 'Density': n.math('MULTIPLY', d, n.math('MULTIPLY', A, 5.)), 'Emission Strength': n.math('MULTIPLY', n.math('POWER', h, 2.2), 26.), 'Emission Color': cl, 'Anisotropy': .2})
    else: v = n('VolumePrincipled', {'Color': (.6, .52, .44, 1), 'Density': n.math('MULTIPLY', d, n.math('MULTIPLY', A, 1.6)), 'Anisotropy': .3})
    n('OutputMaterial', {1: v}); return m
class Cloud:
    def __init__(s, name, at, f0, dur, size, fire=True, flat=1., grow=.28):
        s.at, s.f0, s.dur, s.size, s.fire, s.flat, s.g = V(at), f0, dur, size, fire, flat, grow; me = bpy.data.meshes.new(name); b = bmesh.new(); bmesh.ops.create_cube(b, size=2); b.to_mesh(me); b.free(); s.o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(s.o); s.m = cloudmat(name, fire); me.materials.append(s.m)
    def __call__(s, f):
        t = (f-s.f0)/24; on = 0 <= t < s.dur; s.o.hide_render = not on
        if not on: return
        k = s.size*(1-math.exp(-(t+.03)/s.g))*(1+.18*t); s.o.scale = (k, k, k*s.flat); s.o.location = s.at+V((0, 0, k*s.flat*(.55 if s.flat < 1 else .35)+t*.5*(s.flat >= 1))); nd = s.m.node_tree.nodes; nd['T'].outputs[0].default_value = t*(2.4 if s.fire else .7)+.0; nd['A'].outputs[0].default_value = (1-t/s.dur)**1.2*getattr(s, 'dens', 1.)
class Shield:
    """hex-celled energy shell; cells flare where bolts land"""
    def __init__(s, r=1.18):
        s.r = r; c = .105; bm = bmesh.new(); s.cells = []; s.hits = []; pr = lambda x, y: V((r*math.sin(math.hypot(x, y)/r)*x/max(math.hypot(x, y), 1e-6), -r*math.cos(math.hypot(x, y)/r), r*math.sin(math.hypot(x, y)/r)*y/max(math.hypot(x, y), 1e-6)))
        for i in range(-13, 14):
            for j in range(-13, 14):
                x = c*1.5*i; y = c*math.sqrt(3)*(j+i/2)
                if math.hypot(x, y*.92) > 1.12: continue
                f = bm.faces.new([bm.verts.new(pr(x+c*.93*math.cos(a), y+c*.93*math.sin(a))) for a in (k*math.pi/3 for k in range(6))]); s.cells.append(pr(x, y))
        me = bpy.data.meshes.new('shield'); bm.to_mesh(me); bm.free(); a = me.attributes.new('g', 'FLOAT', 'CORNER'); e = me.attributes.new('e', 'FLOAT', 'CORNER')
        # inset ring so each cell has a bright rim
        bm = bmesh.new(); bm.from_mesh(me); fs = list(bm.faces); r_ = bmesh.ops.inset_individual(bm, faces=fs, thickness=.011); rim = set(r_['faces']); s.fc = []
        bm.faces.ensure_lookup_table(); cc = np.array([list(x) for x in s.cells]); 
        for f in bm.faces: s.fc.append((int(((cc-np.array(f.calc_center_median()))**2).sum(1).argmin()), f in rim))
        bm.to_mesh(me); bm.free(); s.me = me; m = mat('shield'); n = NT(m); g = n('Attribute', attribute_name='g').outputs['Fac']; w = n('LayerWeight', {'Blend': .3}).outputs['Facing']; st = n.math('MULTIPLY', g, n.math('MULTIPLY_ADD', w, 1.6, .5)); n('OutputMaterial', {0: n('AddShader', {0: n('BsdfTransparent'), 1: n('Emission', {0: n.mix(n.ramp(g, .5, 4.), (.02, .75, .68), (.75, 1., .97)), 1: st})})}); m.cycles.emission_sampling = 'NONE'; me.materials.append(m); s.o = bpy.data.objects.new('shield', me); bpy.context.scene.collection.objects.link(s.o); s.cc = cc
    def set(s, f, k, at, yaw=0.):
        s.o.hide_render = k <= .01
        if k <= .01: return
        s.o.matrix_world = M.Translation(at) @ M.Rotation(yaw, 4, 'Z'); inv = s.o.matrix_world.inverted(); b = np.full(len(s.cc), .1); dist = np.linalg.norm(s.cc-s.cc[np.argmin(s.cc[:, 1])], axis=1); b *= (dist < k*1.6); b += np.exp(-((dist-k*1.5)/.12)**2)*2.2*(k < .99)
        g = rnd(f, 31); b += (g.random(len(b)) < .02)*.25
        for fh, p in s.hits:
            t = f-fh
            if 0 <= t < 12: d = np.linalg.norm(s.cc-np.array(inv @ V(p)), axis=1); b += np.exp(-((d-t*.085)/.12)**2)*4.5*math.exp(-t*.3)+(np.exp(-(d/.16)**2)*9 if t < 2 else 0)
        L = np.concatenate([np.full(len(p.vertices), b[c]*(1. if rim else .16)) for p, (c, rim) in zip(s.me.polygons, s.fc)]); s.me.attributes['g'].data.foreach_set('value', L.astype(np.float32)); s.me.update()
