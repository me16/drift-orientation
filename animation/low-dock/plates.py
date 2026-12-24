"""Fitted armour: engineered plates laid over a body part, described as patches in (angle, height) round an axis."""
from gear import *
def surface(objs):
    """BVH over the evaluated meshes, in world space"""
    [o.data.update_tag() for o in objs]; [o.update_tag() for o in objs]; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); VS, FS = [], []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); k = len(VS); VS += [o.matrix_world @ v.co for v in me.vertices]; FS += [tuple(k+i for i in p.vertices) for p in me.polygons]
    return BVHTree.FromPolygons(VS, FS)
class Fit:
    """frame: +Z runs along the limb or torso, +Y is angle 0, +X is angle +90"""
    def __init__(s, frame, bvh=None, far=.45, limit=.5): s.F = frame.copy(); s.I = frame.inverted(); s.b = bvh; s.far = far; s.lim = limit
    def radius(s, a, z):
        d = s.F.to_3x3() @ V((math.sin(a), math.cos(a), 0)); o = s.F @ V((0, 0, z)); h = s.b.ray_cast(o+d*s.far, -d); return (s.far-h[3]) if h[0] is not None and h[3] < s.far else None
    def plate(s, g, c, m, th=.012, off=.004, cut=(1, 1, 1, 1), n=(10, 8), R=None, facet=False, bev=.0025, deg=(3, 2), curl=.0, trim=None):
        """c = corners (angle deg, z): inner-bottom, outer-bottom, outer-top, inner-top.  R(a, z) overrides the fitted surface."""
        nu, nv = n; U = np.linspace(0, 1, nu+1); W = np.linspace(0, 1, nv+1); C_ = [np.array((math.radians(a), z)) for a, z in c]
        P = [[(C_[0]*(1-u)+C_[1]*u)*(1-w)+(C_[3]*(1-u)+C_[2]*u)*w for w in W] for u in U]
        if R is None:
            A, B = [], []
            for u in np.linspace(0, 1, 13):
                for w in np.linspace(0, 1, 9):
                    a, z = (C_[0]*(1-u)+C_[1]*u)*(1-w)+(C_[3]*(1-u)+C_[2]*u)*w; r = s.radius(a, z)
                    if r: A.append([u**i*w**j for i in range(deg[0]+1) for j in range(deg[1]+1)]); B.append(r)
            if len(B) < 20: print('plate missed', c); return s
            A, B = np.array(A), np.array(B); k, *_ = np.linalg.lstsq(A, B, rcond=None); up = np.percentile(B-A@k, 88); rad = lambda i, j: float(sum(k[p*(deg[1]+1)+q]*U[i]**p*W[j]**q for p in range(deg[0]+1) for q in range(deg[1]+1))+up)
        else: rad = lambda i, j: R(math.degrees(P[i][j][0]), P[i][j][1])
        t = bmesh.new(); top, bot = {}, {}; cs = lambda i, j: min((i+j-cut[0], nu-i+j-cut[1], nu-i+nv-j-cut[2], i+nv-j-cut[3]))
        for i in range(nu+1):
            for j in range(nv+1):
                if cs(i, j) < 0: continue
                a, z = P[i][j]; r = rad(i, j)+off; e = min(i, nu-i, j, nv-j) == 0 or cs(i, j) == 0; d = V((math.sin(a), math.cos(a), 0)); top[i, j] = t.verts.new(d*(r+th)+V((0, 0, z))); bot[i, j] = t.verts.new(d*(r-.004 if not e else r-.004-curl)+V((0, 0, z)))
        edges = {}
        for i in range(nu):
            for j in range(nv):
                q = [(i, j), (i+1, j), (i+1, j+1), (i, j+1)]; q = [k for k in q if k in top]
                if len(q) < 3: continue
                t.faces.new([top[k] for k in q]); t.faces.new([bot[k] for k in reversed(q)])
                for a_, b_ in zip(q, q[1:]+q[:1]): edges[a_, b_] = 1
        rim = []
        for (a_, b_) in edges:
            if (b_, a_) not in edges: t.faces.new([top[a_], bot[a_], bot[b_], top[b_]][::1]); rim.append((a_, b_))
        bmesh.ops.recalc_face_normals(t, faces=t.faces); t.normal_update()
        if bev: be = [e for e in (t.edges.get((top[a_], top[b_])) for a_, b_ in rim) if e]; bmesh.ops.bevel(t, geom=be, offset=bev, segments=2, affect='EDGES', profile=.6, clamp_overlap=True)
        g.add(t, m, s.F, smooth=not facet); s.rad = rad; s.P = P; s.th = off+th; return s
    def at(s, u, w, lift=0.):
        """frame on the last plate at (u, w): +Z out of the plate, +Y up"""
        nu, nv = len(s.P)-1, len(s.P[0])-1; i, j = round(u*nu), round(w*nv); a, z = s.P[i][j]; r = s.rad(i, j)+s.th+lift; q = lambda ii, jj: (lambda A: V((math.sin(A[0]), math.cos(A[0]), 0))*(s.rad(ii, jj)+s.th)+V((0, 0, A[1])))(s.P[ii][jj])
        du = q(min(i+1, nu), j)-q(max(i-1, 0), j); dv = q(i, min(j+1, nv))-q(i, max(j-1, 0)); nrm = dv.cross(du).normalized(); d = V((math.sin(a), math.cos(a), 0)); nrm = nrm if nrm.dot(d) > 0 else -nrm; y = (dv-nrm*dv.dot(nrm)).normalized(); x = y.cross(nrm); m = M((x, y, nrm)).transposed().to_4x4(); m.translation = d*r+V((0, 0, z)); return s.F @ m
    def rivets(s, g, uv, r, m):
        for u, w in uv: k = bmesh.new(); bmesh.ops.create_cone(k, cap_ends=True, segments=6, radius1=r, radius2=r*.8, depth=r*.9); g.add(k, m, s.at(u, w, r*.2), r*.2)
        return s
    def block(s, g, u, w, size, m, lift=0., rot=0., bev=.002, taper=1.):
        k = bmesh.new(); bmesh.ops.create_cube(k, size=1)
        for v in k.verts: q = taper if v.co.z > 0 else 1; v.co = V((v.co.x*size[0]*q, v.co.y*size[1]*q, v.co.z*size[2]))
        g.add(k, m, s.at(u, w, size[2]*.35+lift) @ M.Rotation(math.radians(rot), 4, 'Z'), bev); return s
def decal(img, w, h, mx, parent, bone, name='decal'):
    """stencil on a plate: alpha card a hair above the surface"""
    m = bpy.data.materials.get('decal '+img)
    if not m:
        m = mat('decal '+img); n = NT(m); t = n.img(f'{SP}/build/tx/{img}.png', n('TexCoord').outputs['UV']); k = n.math('MULTIPLY', t.outputs[1], n.ramp(n.noise(n('TexCoord').outputs['Object'], 60, 8, .75), .4, .52)); n('OutputMaterial', {0: n('MixShader', {0: k, 1: n('BsdfTransparent'), 2: n('BsdfPrincipled', {'Base Color': t.outputs[0], 'Roughness': .5})})})
    q = bpy.data.meshes.new(name); q.from_pydata([(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)], [], [(0, 1, 2, 3)]); u = q.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): u.data[i].uv = c
    q.materials.append(m); o = bpy.data.objects.new(name, q); bpy.context.scene.collection.objects.link(o); o.matrix_world = mx; attach(o, parent, bone); return o
FRONT = M.Rotation(math.pi, 4, 'Z')       # torso frame: +Y of the frame looks along world -y, so angle 0 is the chest and +angle is the actor's right
def torso(y=0.): return M.Translation((0, y, 0)) @ FRONT
