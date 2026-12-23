"""Hard-surface builder and strand hair."""
from common import *
import bmesh, numpy as np
from mathutils.bvhtree import BVHTree
class Part:
    def __init__(s, name): s.n = name; s.bm = bmesh.new(); s.mats = []
    def add(s, t, m, mx, bev=0., seg=2, smooth=True):
        if bev: bmesh.ops.bevel(t, geom=[e for e in t.edges if e.calc_face_angle(0) > .5], offset=bev, segments=seg, affect='EDGES', profile=.6, clamp_overlap=True)
        if m not in s.mats: s.mats.append(m)
        i = s.mats.index(m); t.transform(mx)
        for f in t.faces: f.material_index = i; f.smooth = smooth
        me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free(); s.bm.from_mesh(me); bpy.data.meshes.remove(me); return s
    @staticmethod
    def mx(at, rot): return M.Translation(at) @ Euler([math.radians(a) for a in rot], 'XYZ').to_matrix().to_4x4()
    def box(s, size, at=(0, 0, 0), m=None, bev=.004, rot=(0, 0, 0), taper=(1, 1)):
        t = bmesh.new(); bmesh.ops.create_cube(t, size=1)
        for v in t.verts: k = taper if v.co.z > 0 else (1, 1); v.co = V((v.co.x*size[0]*k[0], v.co.y*size[1]*k[1], v.co.z*size[2]))
        return s.add(t, m, s.mx(at, rot), min(bev, min(size)*.45))
    def cyl(s, r1, r2, h, at=(0, 0, 0), m=None, bev=.002, rot=(0, 0, 0), seg=40):
        t = bmesh.new(); bmesh.ops.create_cone(t, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h); return s.add(t, m, s.mx(at, rot), bev)
    def lathe(s, prof, at=(0, 0, 0), m=None, rot=(0, 0, 0), seg=48, scale=(1, 1, 1)):
        """profile [(r, z)...] spun round z"""
        t = bmesh.new(); rings = [[t.verts.new((r*math.cos(a)*scale[0], r*math.sin(a)*scale[1], z*scale[2])) for a in (2*math.pi*i/seg for i in range(seg))] for r, z in prof]
        for a, b in zip(rings, rings[1:]):
            for i in range(seg): t.faces.new((a[i], a[(i+1) % seg], b[(i+1) % seg], b[i]))
        t.normal_update(); return s.add(t, m, s.mx(at, rot))
    def dome(s, r, at, m, a0=0, a1=75, th=.008, scale=(1, 1, 1), rot=(0, 0, 0), seg=40):
        """thick curved plate: a slice of a sphere shell"""
        P = [(r*math.sin(math.radians(a)), r*math.cos(math.radians(a))) for a in np.linspace(a0+.5, a1, 12)]; Q_ = [(max(x-th*math.sin(math.radians(a)), .001), z-th) for (x, z), a in zip(P, np.linspace(a0+.5, a1, 12))]
        e = P[-1]; q = Q_[-1]; return s.lathe(P+[(e[0]+.002, e[1]-.004), (q[0], q[1]-.002)]+Q_[::-1], at, m, rot, seg, scale)
    def tube(s, pts, r, m, seg=12, sub=8):
        """smooth pipe through points"""
        P = [V(p) for p in pts]; P = [P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; L = []
        for i in range(1, len(P)-2):
            for k in range(sub):
                t = k/sub; a, b, c, d = P[i-1:i+3]; L.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
        L.append(P[-2]); t = bmesh.new(); rings = []; up = V((.13, .31, .94)).normalized()
        for i, p in enumerate(L):
            z = (L[min(i+1, len(L)-1)]-L[max(i-1, 0)]).normalized(); x = z.cross(up); x = x.normalized() if x.length > .05 else V((1, 0, 0)); y = z.cross(x)
            rings.append([t.verts.new(p+(x*math.cos(a)+y*math.sin(a))*r) for a in (2*math.pi*j/seg for j in range(seg))])
        for a, b in zip(rings, rings[1:]):
            for j in range(seg): t.faces.new((a[j], b[j], b[(j+1) % seg], a[(j+1) % seg]))
        t.normal_update(); return s.add(t, m, M.Identity(4))
    def bolts(s, pts, r, m, rot=(0, 0, 0)):
        for p in pts: s.cyl(r, r*.85, r*.9, p, m, r*.2, rot, 6)
        return s
    def obj(s, mxw=None, parent=None, bone=None):
        me = bpy.data.meshes.new(s.n); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(m)
        o = bpy.data.objects.new(s.n, me); bpy.context.scene.collection.objects.link(o); 
        md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.keep_sharp = True
        if mxw is not None: o.matrix_world = mxw
        if parent: attach(o, parent, bone)
        return o
def attach(o, rig, bone):
    bpy.context.view_layer.update(); mw = o.matrix_world.copy(); o.parent = rig
    if bone:
        o.parent_type = 'BONE'; o.parent_bone = bone; pb = rig.pose.bones[bone]
        o.matrix_parent_inverse = (rig.matrix_world @ pb.matrix @ M.Translation((0, pb.length, 0))).inverted()
    else: o.matrix_parent_inverse = rig.matrix_world.inverted()
    o.matrix_basis = mw; bpy.context.view_layer.update()
def bonemx(rig, bone, up=V((0, 0, 1))):
    """World frame at a bone's head: +Z along the bone, +Y as close to `up` as possible."""
    pb = rig.pose.bones[bone]; a = rig.matrix_world @ pb.head; b = rig.matrix_world @ pb.tail; z = (b-a).normalized(); y = (V(up)-z*V(up).dot(z)).normalized(); x = y.cross(z); m = M((x, y, z)).transposed().to_4x4(); m.translation = a; return m, (b-a).length

# ------------------------------------------------------------------ hair
def hairmat(name, a, b, grey=0., rough=.32):
    m = mat(name); n = NT(m); i = n('HairInfo'); rn = i.outputs['Random']; c = n.mix(rn, a, b)
    if grey: c = n.mix(n.ramp(n.math('FRACT', n.math('MULTIPLY', rn, 37.7)), 1-grey, 1-grey+.05), c, (.5, .46, .42))
    p = n('BsdfHairPrincipled', {'Color': c, 'Roughness': rough, 'Radial Roughness': .45, 'Coat': .1, 'Random Roughness': .25}, parametrization='COLOR'); n('OutputMaterial', {0: p}); return m
class Head:
    def __init__(s, body, rig, eye):
        s.rig = rig; dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh(); mw = body.matrix_world
        s.v = np.array([mw @ v.co for v in me.vertices]); s.tr = [tuple(t.vertices) for t in (me.calc_loop_triangles() or me.loop_triangles)]
        e = eye.evaluated_get(dg).to_mesh(); ev_ = np.array([eye.matrix_world @ v.co for v in e.vertices]); s.E = V((0, float(ev_[:, 1].min()), float(ev_[:, 2].mean())))
        zmin = s.E.z-.3; keep = [t for t in s.tr if all(s.v[i][2] > zmin and abs(s.v[i][0]) < .13 for i in t)]
        s.tr = keep; s.bvh = BVHTree.FromPolygons([V(x) for x in s.v], keep); H = s.v[np.unique(np.array(keep))]
        f = H[(np.abs(H[:, 0]) < .012) & (H[:, 2] < s.E.z+.02) & (H[:, 2] > s.E.z-.16)]
        s.nose = V(f[f[:, 1].argmin()]); lo = f[(f[:, 1] < s.nose.y+.045)]; s.chin = V(lo[lo[:, 2].argmin()]); s.u = s.E.z-s.chin.z; s.top = float(H[:, 2].max()); s.back = float(H[H[:, 2] > s.E.z][:, 1].max())
        s.halfw = float(np.abs(H[(H[:, 2] > s.E.z+.02)][:, 0]).max()); print('head', s.E, 'nose', s.nose, 'chin', s.chin, 'u', s.u, 'top', s.top, 'halfw', s.halfw, 'back', s.back)
        a = s.v[np.array(keep)]; n = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); ar = np.linalg.norm(n, axis=1); s.a, s.nn, s.p = a, n/np.maximum(ar, 1e-12)[:, None], ar/ar.sum()
    def roots(s, N, rng):
        i = rng.choice(len(s.p), N, p=s.p); r1, r2 = np.sqrt(rng.random(N)), rng.random(N); a = s.a[i]
        P = a[:, 0]*(1-r1)[:, None]+a[:, 1]*(r1*(1-r2))[:, None]+a[:, 2]*(r1*r2)[:, None]; return P, s.nn[i]
    def norm(s, P):
        """face space: x lateral, y back from the nose, z up from the eyes, all in units of eye-to-chin height"""
        return (P[:, 0])/s.u, (P[:, 1]-s.nose.y)/s.u, (P[:, 2]-s.E.z)/s.u
def grow(h, name, N, mask, flow, length, mat_, rng, pts=9, lift=.35, stiff=.75, grav=.35, clump=40, clumpf=.55, frizz=.12, r=.00016, target=None):
    """mask(x,y,z)->prob, flow(x,y,z)->(n,3) direction, length(x,y,z)->metres"""
    P, Nn = h.roots(min(N*40, 420000), rng); x, y, z = h.norm(P); k = rng.random(len(P)) < mask(x, y, z); P, Nn = P[k][:N], Nn[k][:N]; x, y, z = h.norm(P); N = len(P)
    if not N: print('no roots', name); return
    L = length(x, y, z)*rng.uniform(.72, 1.1, N); D = flow(x, y, z); D /= np.linalg.norm(D, axis=1)[:, None]
    D = D-Nn*(D*Nn).sum(1)[:, None]*np.where((D*Nn).sum(1) < 0, 1, 0)[:, None]; d = Nn*lift+D*(1-lift); d /= np.linalg.norm(d, axis=1)[:, None]
    C = np.zeros((N, pts, 3)); C[:, 0] = P-Nn*.0015; G = np.array([0, 0, -1.])
    for j in range(1, pts):
        d = d*stiff+(D*(1-grav)+G*grav)*(1-stiff); d /= np.linalg.norm(d, axis=1)[:, None]; q = C[:, j-1]+d*(L/(pts-1))[:, None]
        for i in range(N):
            c, nn, _, dist = h.bvh.find_nearest(V(q[i]), .03)
            if c is not None:
                off = (V(q[i])-c).dot(nn); mn = .0015+.0022*(j/pts)*(1+(i % 7)/3)
                if off < mn: q[i] = V(q[i])+nn*(mn-off)
        C[:, j] = q
    if target: C = target(C, x, y, z, rng)
    if clump:
        g = rng.choice(N, max(1, N//clump), replace=False); from scipy.spatial import cKDTree; _, ix = cKDTree(P[g]).query(P); gi = g[ix]
        t = np.linspace(0, 1, pts)[None, :, None]; amt = clumpf*t**1.3*rng.uniform(.5, 1, N)[:, None, None]; C = C*(1-amt)+(C[gi]+(P-P[gi])[:, None]*(1-t)*.6)*amt
    if frizz: ph = rng.random((N, 1, 3))*6.28; t = np.linspace(0, 1, pts)[None, :, None]; C += np.sin(t*rng.uniform(4, 11, (N, 1, 1))+ph)*frizz*(L*.12)[:, None, None]*t
    cu = bpy.data.hair_curves.new(name); cu.add_curves([pts]*N); cu.attributes['position'].data.foreach_set('vector', C.reshape(-1).astype(np.float32))
    ra = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', np.tile(r*np.linspace(1, .35, pts), N).astype(np.float32)); cu.materials.append(mat_)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); attach(o, h.rig, 'head'); print(name, N); return o
S_ = lambda x, a, b: np.clip((x-a)/(b-a), 0, 1)**2*(3-2*np.clip((x-a)/(b-a), 0, 1))
vec = lambda *c: np.stack(np.broadcast_arrays(*[np.asarray(a, float) for a in c]), 1).copy()
