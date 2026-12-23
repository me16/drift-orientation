"""Low Dock gunfight: builds the whole scene, saves the .blend, renders frames.

  python build.py --blend out.blend                 build and save
  python build.py --frames 1-468 --out DIR          build and render (skips frames already there)
  options: --scale 75  --samples 12  --step 1  --threads 0

Needs Blender 5.x as a module (pip install bpy). Everything is generated here;
the only inputs are the ad screens and font in tex/.
"""
import bpy, bmesh, math, random, os, sys, argparse
from mathutils import Vector as V, Matrix as M, Quaternion, noise
import addon_utils

ap = argparse.ArgumentParser()
ap.add_argument('--blend'); ap.add_argument('--frames'); ap.add_argument('--out')
ap.add_argument('--scale', type=int, default=75); ap.add_argument('--samples', type=int, default=12)
ap.add_argument('--step', type=int, default=1); ap.add_argument('--threads', type=int, default=0)
A = ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)

HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, 'tex')
END = 468
# first frame of each shot; every shot has its own camera
CUTS = [1, 85, 133, 169, 217, 238, 259, 281, 313, 333, 385]
R = random.Random(312)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('cycles', default_set=True)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
S = bpy.context.scene

# ------------------------------------------------------------------ helpers
def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def smooth(t): t = clamp(t); return t*t*(3-2*t)
class K:
    """Keyed value: K((frame, value), ...), eased between keys. Values are floats or tuples."""
    def __init__(s, *k): s.k = [(f, V(v) if isinstance(v, (tuple, list, V)) else float(v)) for f, v in k]
    def __call__(s, f):
        k = s.k
        if f <= k[0][0]: return k[0][1]
        for (a, x), (b, y) in zip(k, k[1:]):
            if f < b: return lerp(x, y, smooth((f-a)/(b-a)))
        return k[-1][1]
def rgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c)
AMBER, TEAL, LILAC, RED = rgb('#ff9a3c'), rgb('#4ff0dc'), rgb('#a86bff'), rgb('#ff2a3a')
FOG = rgb('#4a2a1c')

# ------------------------------------------------------------------ materials
def finish(m, sh, disp=None, fog=True):
    """Depth haze: camera rays fade to the fog colour with distance (cheaper than a volume)."""
    nt = m.node_tree; N = nt.nodes; L = nt.links
    out = N.new('ShaderNodeOutputMaterial')
    if not fog: L.new(sh, out.inputs[0]); return m
    lp = N.new('ShaderNodeLightPath')
    r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value = 7; r.inputs[2].default_value = 62; r.inputs[4].default_value = .8
    L.new(lp.outputs['Ray Length'], r.inputs[0])
    mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
    L.new(r.outputs[0], mu.inputs[0]); L.new(lp.outputs['Is Camera Ray'], mu.inputs[1])
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*FOG, 1); e.inputs[1].default_value = .55
    mx = N.new('ShaderNodeMixShader'); L.new(mu.outputs[0], mx.inputs[0]); L.new(sh, mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0]); return m
def new(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    m.node_tree.nodes.clear(); return m
def pbr(name, col, rough=.6, metal=0., em=None, es=0., wear=0., objcol=False, scale=2., bump=0.):
    m = new(name); N = m.node_tree.nodes; L = m.node_tree.links
    p = N.new('ShaderNodeBsdfPrincipled'); I = p.inputs
    I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    if em: I['Emission Color'].default_value = (*em, 1); I['Emission Strength'].default_value = es
    src = None
    if objcol: src = N.new('ShaderNodeObjectInfo').outputs['Color']
    if wear or bump:
        tc = N.new('ShaderNodeTexCoord'); oi = N.new('ShaderNodeObjectInfo')
        ad = N.new('ShaderNodeVectorMath'); L.new(tc.outputs['Object'], ad.inputs[0]); L.new(oi.outputs['Location'], ad.inputs[1])
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 3; n.inputs['Roughness'].default_value = .68
        L.new(ad.outputs[0], n.inputs['Vector'])
        if wear:
            cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .56-wear*.2; cr.color_ramp.elements[1].position = .62
            L.new(n.outputs[0], cr.inputs[0])
            mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
            L.new(cr.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*col, 1)
            if src: L.new(src, mx.inputs[6])
            mx.inputs[7].default_value = (.085, .035, .016, 1); src = mx.outputs[2]
        if bump:
            b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .02
            L.new(n.outputs[0], b.inputs['Height']); L.new(b.outputs[0], I['Normal'])
    if src: L.new(src, I['Base Color'])
    return finish(m, p.outputs[0])
def glow(name, col, st, fog=False):
    m = new(name); N = m.node_tree.nodes; e = N.new('ShaderNodeEmission')
    e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = st
    return finish(m, e.outputs[0], fog=fog)
def soft(name, col, st, dens, power=2., lit=False, ns=2.5):
    """Smoke, light cones: a shell whose alpha fades at the silhouette, broken up by noise."""
    m = new(name); N = m.node_tree.nodes; L = m.node_tree.links
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; L.new(lw.outputs['Facing'], inv.inputs[1])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; L.new(inv.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = power
    tc = N.new('ShaderNodeTexCoord')
    if lit:
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = ns; n.inputs['Detail'].default_value = 5; L.new(tc.outputs['Object'], n.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .35; mr.inputs[2].default_value = .65; L.new(n.outputs[0], mr.inputs[0]); fac2 = mr.outputs[0]
    else:   # cones: bright at the lamp, gone at the floor (generated z)
        sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sp.inputs[0])
        q = N.new('ShaderNodeMath'); q.operation = 'POWER'; q.inputs[1].default_value = 2.2; L.new(sp.outputs[2], q.inputs[0]); fac2 = q.outputs[0]
    a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; L.new(pw.outputs[0], a.inputs[0]); L.new(fac2, a.inputs[1])
    b = N.new('ShaderNodeMath'); b.operation = 'MULTIPLY'; L.new(a.outputs[0], b.inputs[0]); b.inputs[1].default_value = dens
    oi = N.new('ShaderNodeObjectInfo'); c = N.new('ShaderNodeMath'); c.operation = 'MULTIPLY'; L.new(b.outputs[0], c.inputs[0]); L.new(oi.outputs['Alpha'], c.inputs[1])
    t = N.new('ShaderNodeBsdfTransparent')
    if lit: e = N.new('ShaderNodeBsdfDiffuse'); e.inputs[0].default_value = (*col, 1)
    else: e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = st
    if lit: sh = N.new('ShaderNodeMixShader'); L.new(c.outputs[0], sh.inputs[0]); L.new(t.outputs[0], sh.inputs[1]); L.new(e.outputs[0], sh.inputs[2])
    else:
        d = N.new('ShaderNodeMath'); d.operation = 'MULTIPLY'; L.new(c.outputs[0], d.inputs[0]); d.inputs[1].default_value = st; L.new(d.outputs[0], e.inputs[1])
        sh = N.new('ShaderNodeAddShader'); L.new(t.outputs[0], sh.inputs[0]); L.new(e.outputs[0], sh.inputs[1])
    return finish(m, sh.outputs[0], fog=False)
def screen(name, img, st):
    m = new(name); N = m.node_tree.nodes; L = m.node_tree.links
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, img)); t.image.pack()
    oi = N.new('ShaderNodeObjectInfo'); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(oi.outputs['Alpha'], mu.inputs[0]); mu.inputs[1].default_value = st
    e = N.new('ShaderNodeEmission'); L.new(t.outputs[0], e.inputs[0]); L.new(mu.outputs[0], e.inputs[1])
    return finish(m, e.outputs[0], fog=False)

def floor_mat():
    m = new('wet deck'); N = m.node_tree.nodes; L = m.node_tree.links
    p = N.new('ShaderNodeBsdfPrincipled'); tc = N.new('ShaderNodeTexCoord')
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .42; n.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], n.inputs['Vector'])
    cr = N.new('ShaderNodeMapRange'); cr.inputs[1].default_value = .44; cr.inputs[2].default_value = .56; cr.inputs[3].default_value = .5; cr.inputs[4].default_value = .07
    L.new(n.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], p.inputs['Roughness'])
    br = N.new('ShaderNodeTexBrick'); br.offset = 0; br.inputs['Color1'].default_value = (.034, .036, .042, 1); br.inputs['Color2'].default_value = (.05, .048, .05, 1)
    br.inputs['Mortar'].default_value = (.006, .006, .007, 1); br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = .018
    br.inputs['Brick Width'].default_value = 1.5; br.inputs['Row Height'].default_value = 1.5
    L.new(tc.outputs['Object'], br.inputs['Vector']); L.new(br.outputs[0], p.inputs['Base Color'])
    p.inputs['Metallic'].default_value = .35
    return finish(m, p.outputs[0])

MT = dict(
    cont=pbr('container', (.3, .1, .05), .55, .25, wear=.3, objcol=True, scale=1.1, bump=.25),
    steel=pbr('steel', (.12, .125, .14), .42, .85, wear=.3, scale=5), dark=pbr('dark', (.018, .019, .024), .5, .3),
    lattice=pbr('lattice', (.015, .016, .02), .6, .5), yellow=pbr('hazard yellow', (.55, .3, .03), .5, wear=.45, scale=4),
    rust=pbr('rust armour', (.36, .125, .035), .42, .65, wear=.4, scale=9, bump=.2), plate=pbr('plate', (.23, .24, .26), .32, .9, wear=.2, scale=9),
    skin=pbr('skin', (.42, .21, .13), .55), pale=pbr('pale skin', (.42, .31, .27), .5), beard=pbr('beard', (.34, .15, .07), .8, bump=.6, scale=30), beard2=pbr('beard grey', (.42, .33, .27), .8, bump=.6, scale=30), lens=glow('lens', AMBER, 1.6), lantern=glow('paper lantern', RED, 2.2),
    hair=pbr('hair', (.02, .017, .022), .5), coat=pbr('coat', (.02, .018, .032), .6), cloth=pbr('cloth', (.055, .055, .07), .85),
    goon=pbr('goon armour', (.045, .048, .055), .35, .55), goon2=pbr('goon trim', (.14, .135, .13), .5, .3),
    crate=pbr('crate', (.09, .11, .085), .6, .3, wear=.4, scale=4), white=pbr('white', (.6, .6, .58), .6),
    teal=glow('teal glow', TEAL, 9), lilac=glow('lilac glow', LILAC, 11), red=glow('red glow', RED, 12), amber=glow('amber glow', AMBER, 9),
    lamp=glow('sodium lamp', rgb('#ff9a3c'), 26), warm=glow('warm window', rgb('#ff9a4a'), .75, True), city=glow('far city', rgb('#ffcf9a'), 4), cool=glow('cool', rgb('#8fb4ff'), 5), engine=glow('engine', rgb('#5f8cff'), 1.7),
    shot=glow('shot red', RED, 45), flash=glow('muzzle', rgb('#ff8a4c'), 70), bolt=glow('lightning', rgb('#7dfff0'), 60), beam=glow('eldritch', rgb('#9a55ff'), 42),
    core=glow('beam core', (.95, .85, 1), 50), blast=glow('blast', rgb('#ff7a24'), 9), spark=glow('spark', rgb('#ffb050'), 60), laser=glow('laser', RED, 7),
    cone=soft('light cone', rgb('#ff8c32'), .55, 1, 2.2), smoke=soft('smoke', (.34, .31, .3), 0, .62, 2.6, True, 1.3),
    fire=soft('fireball', rgb('#ffa050'), 0, 1, 1.2, True), deck=floor_mat())
sh = new('shield'); _n = sh.node_tree.nodes; _l = sh.node_tree.links
_w = _n.new('ShaderNodeTexVoronoi'); _w.feature = 'DISTANCE_TO_EDGE'; _w.inputs['Scale'].default_value = 7; _w.inputs['Randomness'].default_value = 0
_t = _n.new('ShaderNodeTexCoord'); _l.new(_t.outputs['Object'], _w.inputs['Vector'])
_m = _n.new('ShaderNodeMapRange'); _m.inputs[1].default_value = 0; _m.inputs[2].default_value = .06; _m.inputs[3].default_value = .035; _m.inputs[4].default_value = .035; _l.new(_w.outputs[0], _m.inputs[0])
_o = _n.new('ShaderNodeObjectInfo'); _q = _n.new('ShaderNodeMath'); _q.operation = 'MULTIPLY'; _l.new(_m.outputs[0], _q.inputs[0]); _l.new(_o.outputs['Alpha'], _q.inputs[1])
_e = _n.new('ShaderNodeEmission'); _e.inputs[0].default_value = (*TEAL, 1); _l.new(_q.outputs[0], _e.inputs[1])
_a = _n.new('ShaderNodeAddShader'); _l.new(_n.new('ShaderNodeBsdfTransparent').outputs[0], _a.inputs[0]); _l.new(_e.outputs[0], _a.inputs[1])
MT['shield'] = finish(sh, _a.outputs[0], fog=False)

# ------------------------------------------------------------------ mesh builder
class Part:
    def __init__(s, name): s.n = name; s.bm = bmesh.new(); s.mats = []
    def _in(s, geom, mat, mx, sm):
        if mat not in s.mats: s.mats.append(mat)
        i = s.mats.index(mat); vs = [g for g in geom if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.transform(s.bm, matrix=mx, verts=vs)
        for f in {f for v in vs for f in v.link_faces}: f.material_index = i; f.smooth = sm
        return s
    def box(s, size, at=(0, 0, 0), mat='steel', bev=.02, taper=1., rot=(0, 0, 0)):
        t = bmesh.new(); bmesh.ops.create_cube(t, size=1)
        for v in t.verts:
            k = taper if v.co.z > 0 else 1; v.co = V((v.co.x*size[0]*k, v.co.y*size[1]*k, v.co.z*size[2]))
        if bev: bmesh.ops.bevel(t, geom=t.edges[:], offset=min(bev, min(size)*.45), segments=2, affect='EDGES', profile=.6)
        return s._merge(t, mat, M.Translation(at) @ euler(rot), False)
    def cyl(s, r1, r2, h, at=(0, 0, 0), mat='steel', seg=20, rot=(0, 0, 0), sm=True, cap=True):
        """Centred on `at`, axis along local z."""
        t = bmesh.new(); bmesh.ops.create_cone(t, cap_ends=cap, segments=seg, radius1=r1, radius2=r2, depth=h)
        return s._merge(t, mat, M.Translation(at) @ euler(rot), sm)
    def sph(s, size, at=(0, 0, 0), mat='steel', rot=(0, 0, 0), sub=3):
        if not isinstance(size, tuple): size = (size,)*3
        t = bmesh.new(); bmesh.ops.create_icosphere(t, subdivisions=sub, radius=1)
        return s._merge(t, mat, M.Translation(at) @ euler(rot) @ M.Diagonal((*size, 1)), True)
    def _merge(s, t, mat, mx, sm):
        if mat not in s.mats: s.mats.append(mat)
        i = s.mats.index(mat); t.transform(mx)
        for f in t.faces: f.material_index = i; f.smooth = sm and len(f.verts) < 9
        me = bpy.data.meshes.new('tmp'); t.to_mesh(me); t.free(); s.bm.from_mesh(me); bpy.data.meshes.remove(me); return s
    def mesh(s):
        me = bpy.data.meshes.new(s.n); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(MT[m])
        return me
    def obj(s, loc=(0, 0, 0), rot=(0, 0, 0)): return put(s.n, s.mesh(), loc, rot)
def euler(r): return M.Rotation(math.radians(r[2]), 4, 'Z') @ M.Rotation(math.radians(r[1]), 4, 'Y') @ M.Rotation(math.radians(r[0]), 4, 'X')
def put(name, me, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o); o.matrix_world = M.Translation(loc) @ euler(rot); return o
def light(name, kind, loc, col, e, size=.3, target=None, angle=70):
    l = bpy.data.lights.new(name, kind); l.color = col; l.energy = e
    if kind == 'AREA': l.size = size
    else: l.shadow_soft_size = size
    if kind == 'SPOT': l.spot_size = math.radians(angle); l.spot_blend = .7
    o = put(name, l, loc)
    if target: o.matrix_world = M.Translation(loc) @ (V(target)-V(loc)).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    return o
# keying
def fcurves(id_):
    a = id_.animation_data and id_.animation_data.action
    if a:
        for l in a.layers:
            for st in l.strips:
                for cb in st.channelbags: yield from cb.fcurves
def show(o, a, b):
    """Visible for frames a..b inclusive."""
    for f, h in ((0, True), (a, False), (b+1, True)):
        o.hide_render = h; o.keyframe_insert('hide_render', frame=f); o.hide_viewport = h; o.keyframe_insert('hide_viewport', frame=f)
def key(o, f, mx=None, alpha=None):
    if mx is not None:
        q = mx.to_quaternion() if o.rotation_mode == 'QUATERNION' else None
        l, r, sc = mx.decompose()
        if o.rotation_mode != 'QUATERNION': o.rotation_mode = 'QUATERNION'
        elif r.dot(o.rotation_quaternion) < 0: r.negate()
        o.location = l; o.rotation_quaternion = r; o.scale = sc
        for p in ('location', 'rotation_quaternion', 'scale'): o.keyframe_insert(p, frame=f)
    if alpha is not None:
        o.color[3] = alpha; o.keyframe_insert('color', index=3, frame=f)
def along(a, b, up=V((0, 0, 1))):
    """Matrix at a with +z pointing to b and +y as close to `up` as possible."""
    z = (V(b)-V(a)).normalized(); y = up - z*up.dot(z)
    if y.length < 1e-4: y = V((0, 1, 0)) - z*z.y
    y.normalize(); x = y.cross(z); m = M((x, y, z)).transposed().to_4x4(); m.translation = V(a); return m

# ------------------------------------------------------------------ the set: Low Dock
W = 4.5                                   # half width of the lane
CL, CW, CH = 6.06, 2.44, 2.59             # container
def container_mesh():
    p = Part('container'); p.box((CW-.1, CL-.1, CH-.1), mat='cont', bev=0)
    n = 22
    for i in range(n):
        y = -CL/2+.25+(CL-.5)*i/(n-1)
        for x in (-1, 1): p.box((.07, .15, CH-.36), (x*(CW/2-.03), y, 0), 'cont', .02)
    for i in range(9):
        x = -CW/2+.24+(CW-.48)*i/8
        for y in (-1, 1): p.box((.14, .06, CH-.36), (x, y*(CL/2-.03), 0), 'cont', .02)
    for x in (-1, 1):
        for y in (-1, 1): p.box((.17, .17, CH), (x*(CW/2-.07), y*(CL/2-.07), 0), 'cont', .02)
        for z in (-1, 1): p.box((.15, CL-.1, .15), (x*(CW/2-.07), 0, z*(CH/2-.08)), 'cont', .02)
    for y in (-1, 1):
        for z in (-1, 1): p.box((CW-.1, .15, .15), (0, y*(CL/2-.07), z*(CH/2-.08)), 'cont', .02)
        for x in (-.75, -.25, .25, .75): p.cyl(.025, .025, CH-.35, (x, y*(CL/2+.05), 0), 'steel', 8)
    return p.mesh()
CM = container_mesh()
PAL = [rgb(c) for c in ('#a8321f', '#b8621c', '#1f4f8a', '#b8901e', '#27635a', '#8f2a22', '#3d4f63', '#a34a1a', '#6d6a60')]
FONT = bpy.data.fonts.load(os.path.join(TEX, 'Michroma.ttf')); FONT.pack()
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SANS = bpy.data.fonts.load(SANS) if os.path.exists(SANS) else FONT
def text(s, loc, rot, size, mat, font=None, ext=.004):
    c = bpy.data.curves.new('txt', 'FONT'); c.body = s; c.font = font or FONT; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = ext
    c.materials.append(MT[mat]); return put('stencil '+s, c, loc, rot)
def cont(loc, rot=(0, 0, 0), col=None):
    o = put('container', CM, loc, rot); o.color = (*(col or R.choice(PAL)), 1); return o

put('deck', Part('deck').box((60, 130, .2), mat='deck', bev=0).mesh(), (0, 20, -.1))
for side in (-1, 1):
    for i in range(11):
        y = -23 + i*(CL+.18)
        for z in range(R.choice((5, 6, 7))):
            if side < 0 and i == 3 and z < 2: continue          # the coffin hostel
            cont((side*(W+CW/2+R.uniform(0, .12)), y, CH/2+z*(CH+.02)))
        for z in range(6): 
            if R.random() < .8: cont((side*(W+CW*1.5+.3+R.uniform(0, .1)), y, CH/2+z*(CH+.02)))
    Part('lane line').box((.12, 120, .006), mat='yellow', bev=0).obj((side*(W-.55), 20, .003))
    Part('rail').cyl(.05, .05, 120, rot=(90, 0, 0), mat='steel', seg=8).obj((side*(W-.02), 20, .16))
for z in range(4):
    for x in (-3.2, 3.0): cont((x, -27.5, CH/2+z*(CH+.02)), (0, 0, 90))
light('back street', 'AREA', (0, -20, 9), rgb('#3fb4c8'), 420, 5, (0, -27, 3))
ROT = {-1: (90, 0, 90), 1: (90, 0, -90)}
for s_, side, y, z, sz, m_, f_ in (('LOW DOCK', 1, 8.2, 3.9, .95, 'white', None), ('40', -1, 13.5, 4, 1.7, 'white', None), ('ДОК 7', -1, 19.8, 1.5, .8, 'white', SANS),
        ('ΤΑΜΣΙΝ', 1, 13.4, 1.4, .7, 'white', SANS), ('KDR-7731', 1, 2.0, 4.0, .62, 'white', None), ('ԲԵՌ 12', 1, 1.6, 1.5, .8, 'white', SANS), ('L-9', 1, 20, 4, 1.5, 'yellow', None), ('DRF-01', -1, 7.4, 6.6, .9, 'white', None)):
    text(s_, (side*(W-.03), y, z), ROT[side], sz, m_, f_)
# coffin hostel: hatches open like drawers
hy = -23+3*(CL+.18); hp = Part('coffin hostel').box((CW, CL, 2*CH), (0, 0, CH), 'dark', .03)
for c in range(5):
    for r_ in range(4):
        y = -2.4+c*1.2; z = .7+r_*1.22; lit = R.random() < .7
        hp.box((.1, 1.02, 1.0), (CW/2, y, z), 'steel', .03)
        hp.box((.06, .84, .82), (CW/2+.04, y, z), 'warm' if lit else 'lattice', .02)
        if lit: hp.box((.55, .9, .06), (CW/2+.3, y, z-.47), 'steel', .02); hp.box((.5, .8, .1), (CW/2+.28, y, z-.4), 'cloth', .03)
hp.obj((-(W+CW/2), hy, 0)); light('hostel', 'AREA', (-W+.8, hy, 2.6), rgb('#ffb978'), 60, 3, (0, hy, 1))
text('COFFINS 2 CR', (-(W-.06), hy, 5.35), ROT[-1], .42, 'red')
# sodium lamps, on alternating sides
lampmesh = Part('sodium lamp').cyl(.05, .05, 1.6, (0, 0, .75), 'steel', 8).cyl(.34, .12, .3, (0, 0, -.02), 'dark').cyl(.27, .27, .03, (0, 0, -.16), 'lamp').mesh()
conemesh = Part('cone').cyl(3.1, .3, 7.4, (0, 0, -3.85), 'cone', 40, cap=False).mesh()
for i in range(8):
    y = -9+i*7.2; x = 2.6*(-1)**i
    put('lamp', lampmesh, (x, y, 7.6)); c = put('cone', conemesh, (x, y, 7.6)); c.visible_shadow = c.visible_glossy = c.visible_diffuse = False
    light('sodium', 'SPOT', (x, y, 7.35), rgb('#ffa256'), 1500, .25, (x, y, 0), 105)
# the black lattice of gantries, and the far side of the hollow beyond it
g = Part('gantry lattice')
for i in range(18):
    y = -26+i*4.4; g.box((22, .28, .5), (0, y, 17.2), 'lattice', 0)
    for x in range(-8, 9, 4): g.box((.12, 4.6, .12), (x, y+2.2, 17+.3*(i % 2)), 'lattice', 0, rot=(0, 0, 28*(-1)**i))
for x in (-6, -2, 2, 6): g.box((.3, 80, .5), (x, 12, 16.9), 'lattice', 0)
g.obj()
c = Part('far city')
for i in range(420):
    a = R.uniform(-1.1, 1.1); r_ = 85; s_ = R.uniform(.12, .45)
    c.box((s_*R.uniform(.5, 2), s_, .1), (math.sin(a)*r_, R.uniform(-20, 150), math.cos(a)*r_-20), R.choice(('city', 'city', 'warm', 'cool')), 0)
c.obj()
# end of the lane: a berthed hauler's stern
h = Part('berthed hauler').box((13, 8, 7.5), (0, 4, 6), 'steel', .6, .86).box((17, 5, 2.4), (0, 5, 3.4), 'dark', .4)
for x in (-3.6, 0, 3.6): h.cyl(1.35, 1.0, 1.4, (x, -.4, 5.6), 'dark', 32, rot=(90, 0, 0)); h.cyl(1.02, 1.02, .1, (x, -1.13, 5.6), 'engine', 32, rot=(90, 0, 0)); h.cyl(.62, .62, .06, (x, -1.2, 5.6), 'dark', 32, rot=(90, 0, 0)); h.cyl(.4, .4, .06, (x, -1.24, 5.6), 'engine', 32, rot=(90, 0, 0)); [h.box((2.0, .05, .07), (x, -1.2, 5.6), 'dark', 0, rot=(0, a, 0)) for a in (0, 45, 90, 135)]
for x in (-5.4, 5.4): h.box((.3, .2, .3), (x, -.2, 9), 'red', .05)
h.obj((0, 33, 0)); light('engines', 'AREA', (0, 31, 5.4), rgb('#8fb4ff'), 900, 7, (0, 12, 1))
light('back fill', 'AREA', (0, -16, 11), rgb('#5f86ff'), 500, 9, (0, 6, 1)); light('hero key', 'AREA', (1.6, 5.2, 3.6), rgb('#ffd2a8'), 95, 1.4, (0, -.5, 1)); lk = light('ad shot key', 'AREA', (1.6, .6, 3.3), rgb('#ffc79a'), 0, 1.6, (-2, 3, .9))
for f, e in ((384, 0), (385, 170)): lk.data.energy = e; lk.data.keyframe_insert('energy', frame=f)
light('teal fill', 'AREA', (4.1, 6, 5), rgb('#4fd8ff'), 110, 4, (0, 2, 1))
# crane rail and trolley
Part('crane').box((15, .5, .6), (0, 0, 0), 'yellow', .05).box((1.5, 1.1, .5), (1, 0, -.5), 'steel', .05).box((.22, .22, .22), (1.5, -.55, -.5), 'amber', .04).obj((0, 16.5, 14.2))
# cover, clutter
def crate(p, s, at=(0, 0, 0)):
    p.box((s, s, s), at, 'crate', .04)
    for a in (-1, 1):
        for b in (-1, 1): p.box((.1, .1, s+.03), (at[0]+a*(s/2-.05), at[1]+b*(s/2-.05), at[2]), 'steel', .02)
    return p
crate(crate(Part('cover van'), 1.05, (0, 0, .53)), .7, (.85, .3, .35)).box((.4, .02, .12), (0, -.54, .7), 'amber', 0).obj((2.75, .75, 0), (0, 0, 8))
CA = crate(Part('cover A'), 1.05, (0, 0, .53)).cyl(.3, .3, .9, (.95, .1, .45), 'yellow').cyl(.31, .31, .08, (.95, .1, .6), 'red').obj((-2.6, 14.3, 0), (0, 0, -9))
CB = Part('cover B').box((2.4, .45, 1.0), (0, 0, .5), 'yellow', .06, .8).box((2.0, .47, .16), (0, -.02, .62), 'dark', .02).obj((1.0, 15.4, 0), (0, 0, 4))
cont((1.0, 20.4, CH/2), (0, 0, 90), rgb('#27635a')); cont((-3.0, 22.9, CH/2), (0, 0, 90), rgb('#a8321f'))
crate(crate(Part('clutter'), .8, (0, 0, .4)), .5, (.1, 0, 1.05)).obj((-3.7, 9.2, 0), (0, 0, 20)); crate(Part('clutter'), .9, (0, 0, .45)).obj((3.6, 9.8, 0), (0, 0, -14))
for x, y in ((-3.9, -.6), (-3.75, .1), (3.9, 6.2), (3.7, 12.2)): Part('drum').cyl(.29, .29, .88, (0, 0, .44), 'rust').cyl(.3, .3, .04, (0, 0, .3), 'steel').cyl(.3, .3, .04, (0, 0, .6), 'steel').obj((x, y, 0))
# noodle stall
Part('stall').box((1.5, 2.4, .95), (0, 0, .48), 'crate', .04).box((1.9, 2.8, .06), (-.1, 0, 2.35), 'rust', .02, rot=(0, -9, 0)).cyl(.03, .03, 2.3, (-.7, 1.2, 1.15)).cyl(.03, .03, 2.3, (-.7, -1.2, 1.15))\
    .cyl(.22, .26, .3, (.1, .5, 1.1), 'plate').sph((.17, .17, .2), (-.75, .7, 2.05), 'lantern').sph((.17, .17, .2), (-.75, -.1, 2.05), 'lantern').sph((.17, .17, .2), (-.75, -.9, 2.05), 'lantern').obj((3.75, -5.6, 0))
light('stall', 'POINT', (2.7, -5.6, 2), RED, 40, .2)
# the Ledgerline ad, bolted to a container
AY, AZ = 3.6, 2.35
Part('ad frame').box((.16, 3.5, 2.06), mat='dark', bev=.04).box((.3, .2, .2), (-.02, 1.6, 1.1)).box((.3, .2, .2), (-.02, -1.6, 1.1)).obj((-W+.1, AY, AZ))
ADS = []
for img, a, b in (('ad_31.png', 1, 200), ('ad_31_holes.png', 201, 441), ('ad_32_holes.png', 442, END)):
    me = bpy.data.meshes.new('ad'); me.from_pydata([(-1.65, -.93, 0), (1.65, -.93, 0), (1.65, .93, 0), (-1.65, .93, 0)], [], [(0, 1, 2, 3)])
    u = me.uv_layers.new()
    for i, c_ in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): u.data[i].uv = c_
    me.materials.append(screen(img, img, 1.5)); o = put('Ledgerline ad', me, (-W+.19, AY, AZ), ROT[-1]); show(o, a, b); ADS.append(o)
    for f in range(a, b+1):
        fl = 1. if f < 200 else (R.choice((.15, .5, 1, 1)) if (f < 216 or 396 < f < 408 or 436 < f < 446) else 1.)
        key(o, f, alpha=fl*(.96+.04*math.sin(f*2.1)))
adl = light('ad light', 'AREA', (-W+.35, AY, AZ), rgb('#5fd8d0'), 75, 2, (0, AY, 1.2))
# cargo drones crawling up the stacks
dm = Part('cargo drone').box((.5, .9, .55), mat='yellow', bev=.12).box((.1, .5, .12), (-.27, 0, .1), 'cool', .03).sph(.07, (-.2, .42, .32), 'red')
for x in (-.1, .2):
    for y in (-1, 1): dm.box((.09, .5, .09), (x, y*.62, .14), 'steel', .02, rot=(25*y, 0, 0)); dm.box((.09, .5, .09), (x, y*.62, -.2), 'steel', .02, rot=(-25*y, 0, 0))
dm = dm.mesh()
for side, y, z0, v in ((1, 5, 7.6, .012), (-1, 9, 5.2, .016), (1, 17, 9, -.01), (-1, -4.6, 8.4, .01), (-1, 16, 9.5, .012)):
    o = put('cargo drone', dm); 
    for f in (1, END): key(o, f, M.Translation((side*(W-.33), y, z0+v*f)) @ euler((0, 0, 0 if side > 0 else 180)))

# ------------------------------------------------------------------ characters
def ik(a, b, l1, l2, pole):
    a, b = V(a), V(b); d = b-a; L = clamp(d.length, abs(l1-l2)+.01, (l1+l2)*.999); d.normalize(); b = a+d*L
    x = (l1*l1-l2*l2+L*L)/(2*L); p = V(pole)-d*V(pole).dot(d)
    p = p.normalized() if p.length > 1e-4 else V((0, 0, 1)); return a+d*x+p*math.sqrt(max(l1*l1-x*x, 0)), b
class Char:
    """Posed procedurally each frame from a few keyed channels, two-bone IK for the limbs."""
    D = dict(hip=.95, hipw=.1, thigh=.47, shin=.45, spine=.5, shw=.2, ua=.29, fa=.27, step=1.3, lean=0, gun=False)
    def __init__(s, name, parts, **dim):
        s.name = name; s.d = {**s.D, **dim}; s.o = {}
        for k, p in parts.items():
            if isinstance(p, Part): p.n = f'{name} {k}'; p = p.mesh()
            for kk in ((k+'L', k+'R') if k in ('thigh', 'shin', 'foot', 'ua', 'fa', 'hand') else (k,)): s.o[kk] = put(f'{name} {kk}', p)
        s.ch = {}; s.muz = {}
    def at(s, k, f, dflt=0.):
        c = s.ch.get(k); return dflt if c is None else c(f)
    def pose(s, f):
        d = s.d; pos = V(s.at('pos', f, V())); walk = s.at('walk', f); crouch = s.at('crouch', f); lean = s.at('lean', f)
        tum = s.at('tumble', f, V()); T = M.Translation(pos) @ M.Rotation(math.radians(s.at('yaw', f)), 4, 'Z')
        H = d['hip']; T = T @ M.Translation((0, 0, H)) @ euler(tum) @ M.Translation((0, 0, -H)); inv = T.inverted()
        dist = s.dist[f] if hasattr(s, 'dist') else 0; ph = dist/d['step']
        hz = H*(1-.46*crouch) + .022*walk*math.cos(ph*4*math.pi)*H; hip = V((.018*walk*math.sin(ph*2*math.pi), -.12*crouch, hz))
        tw = math.radians(s.at('twist', f) + 5*walk*math.sin(ph*2*math.pi)); br = .006*math.sin(f*.13+len(s.name))
        Rs = M.Rotation(tw, 4, 'Z') @ M.Rotation(-math.radians(lean+3*walk), 4, 'X'); P = {}
        P['pelvis'] = M.Translation(hip) @ M.Rotation(tw*.4, 4, 'Z'); sp = M.Translation(hip) @ Rs; P['torso'] = sp @ M.Scale(1+br, 4)
        neck = sp @ V((0, 0, d['spine']))
        look = s.ch.get('look')
        if look: v = (inv @ V(look(f)))-neck; hy_, hp_ = math.atan2(-v.x, v.y), math.atan2(v.z-.1, math.hypot(v.x, v.y))
        else: hy_, hp_ = math.radians(s.at('hyaw', f)), math.radians(s.at('hpitch', f))
        P['head'] = M.Translation(neck) @ M.Rotation(clamp(hy_, -1.35, 1.35), 4, 'Z') @ M.Rotation(clamp(hp_, -.8, .9), 4, 'X')
        fl = s.at('flail', f)
        for sd, x in (('L', -1), ('R', 1)):
            p = (ph + (0 if x < 0 else .5)) % 1; st = d['step']
            if p < .5: fy, fz = st*(.25-p), 0
            else: q = (p-.5)*2; fy, fz = st*(-.25+.5*smooth(q)), .13*math.sin(q*math.pi)
            stance = s.at('stance', f, .12)
            foot = V((x*(d['hipw']+.03+.05*crouch+stance*.3), fy*walk + (1-walk)*(-x)*stance, fz*walk + .08))
            foot += V((x*.1, .25*math.sin(f*.5+x), .25+.12*math.sin(f*.7+x*2)))*fl
            hj = hip+V((x*d['hipw'], 0, -.03)); kn, an = ik(hj, foot, d['thigh'], d['shin'], (x*.25, 1, .1))
            P['thigh'+sd] = along(hj, kn, V((0, 1, 0))); P['shin'+sd] = along(kn, an, V((0, 1, 0)))
            P['foot'+sd] = M.Translation(an) @ M.Rotation(-(.5*max(0, fz*4)+.4*fl), 4, 'X')
            sj = sp @ V((x*d['shw'], 0, d.get('shz', d['spine']-.07))); reach = d['ua']+d['fa']
            sw = -x*math.sin(ph*2*math.pi)*.24*walk
            rest = sp @ V((x*(d['shw']+.09), .06, d['spine']-.07-reach*.9)); rest.y += sw; rest.z += abs(sw)*.25
            aim = s.ch.get('aim'+sd); w = s.at('aimw'+sd, f)
            tgt = rest
            if aim and w: dr = ((inv @ V(aim(f)))-sj).normalized(); tgt = lerp(rest, sj+dr*reach*s.at('ext'+sd, f, .92), w)
            h_ = s.ch.get('hand'+sd)
            if h_: tgt = lerp(tgt, V(h_(f)), s.at('handw'+sd, f, 1.))
            tgt = tgt + V((x*.35, .1*math.sin(f*.9), .55+.2*math.sin(f*.8+x)))*fl
            pole = (x*.7, -.6, -.7)
            if d['gun'] and sd == 'R' or d['gun'] and sd == 'L':
                ga = s.ch.get('gunaim')
                if ga:
                    dr = ((inv @ V(ga(f)))-(sp @ V((.08, .1, d['spine']-.06)))); dr = lerp(V((-.35, .8, -.5)), dr.normalized(), s.at('raise', f, 1.)).normalized()
                    rec = s.rec.get(f, 0); grip = sp @ V((.13, .2-.06*rec, d['spine']-.13+.02*rec))
                    P['gun'] = along(grip, grip+dr+V((0, 0, .06*rec))); 
                    if fl > .5: P['gun'] = None
                    else: tgt = grip+dr*(.02 if sd == 'R' else .36)-V((0, 0, .04)); s.muz[f] = T @ (grip+dr*.72+V((0, 0, .035)))
            el, wr = ik(sj, tgt, d['ua'], d['fa'], pole)
            P['ua'+sd] = along(sj, el, V((0, 1, 0))); P['fa'+sd] = along(el, wr, V((0, 0, 1))); P['hand'+sd] = P['fa'+sd] @ M.Translation((0, 0, d['fa']))
            s.muz[(sd, f)] = T @ (wr+(wr-el).normalized()*.16)
        sway = math.sin(ph*4*math.pi)*5*walk + 24*crouch*0 + 2*math.sin(f*.2)
        for i in range(4):
            if f'tail{i}' in s.o: P[f'tail{i}'] = P['pelvis'] @ M.Rotation(math.radians((-1.5+i)*38), 4, 'Z') @ M.Translation((0, -d['hipw']*1.15, .02)) @ M.Rotation(math.radians(-8-14*walk-sway*(1 if i % 2 else -.6)-28*crouch-50*fl), 4, 'X')
        for k, o in s.o.items():
            if k == 'gun' and P.get('gun') is None:
                o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=f); continue
            if k in P: key(o, f, T @ P[k])
    def bake(s, spans):
        s.rec = getattr(s, 'rec', {}); s.dist = {0: 0}; p0 = V(s.at('pos', 1, V()))
        for f in range(1, END+2):
            p = V(s.at('pos', f, V())); dd = (p-p0).length; s.dist[f] = s.dist[f-1] + (dd if dd < .3 else 0); p0 = p
        for a, b in spans:
            for f in range(a, b+1): s.pose(f)
        for o in s.o.values():
            for f in (0, *[x for a, b in spans for x in (a, b+1)]):
                vis = any(a <= f <= b for a, b in spans); o.hide_render = not vis; o.keyframe_insert('hide_render', frame=f)
                o.hide_viewport = not vis; o.keyframe_insert('hide_viewport', frame=f)

def rusty():
    t = Part('t').box((.62, .42, .5), (0, 0, .26), 'rust', .09, 1.12).box((.5, .1, .3), (0, .23, .24), 'plate', .04).cyl(.085, .085, .06, (0, .29, .2), 'dark', rot=(90, 0, 0)).cyl(.062, .062, .07, (0, .295, .2), 'teal', rot=(90, 0, 0))
    t.box((.48, .24, .46), (0, -.3, .32), 'plate', .06)
    for x in (-.14, .14): t.cyl(.06, .075, .34, (x, -.34, .62), 'dark', 14); t.cyl(.05, .05, .02, (x, -.34, .8), 'amber', 14); t.box((.06, .03, .24), (x, -.43, .3), 'teal', .01)
    t.cyl(.2, .17, .12, (0, 0, .54), 'plate')
    h = Part('h').sph((.155, .165, .17), (0, .01, .15), 'skin').sph((.045, .05, .04), (0, .18, .13), 'skin').sph((.165, .165, .11), (0, -.035, .25), 'rust', rot=(12, 0, 0)).cyl(.17, .165, .03, (0, -.02, .235), 'plate', rot=(12, 0, 0))
    for x in (-1, 1): h.cyl(.046, .046, .05, (x*.06, .13, .3), 'dark', rot=(65, 0, 0)); h.cyl(.034, .034, .054, (x*.06, .132, .301), 'lens', rot=(65, 0, 0)); h.sph((.024, .014, .017), (x*.06, .163, .168), 'white', sub=2); h.sph((.012, .009, .012), (x*.06, .175, .167), 'dark', sub=2); h.box((.085, .035, .026), (x*.062, .17, .2), 'beard', .01, rot=(0, x*16, 0)); h.sph((.035, .05, .05), (x*.155, 0, .14), 'skin')
    h.sph((.16, .12, .13), (0, .09, .04), 'beard').sph((.125, .1, .16), (0, .17, -.08), 'beard').sph((.07, .06, .1), (0, .22, -.21), 'beard2').cyl(.034, .04, .05, (0, .225, -.24), 'plate')
    for x in (-1, 1): h.sph((.075, .03, .03), (x*.055, .185, .075), 'beard', rot=(0, x*18, 0)); h.sph((.035, .035, .13), (x*.09, .2, -.12), 'beard2'); h.cyl(.036, .036, .03, (x*.09, .215, -.2), 'plate')
    p = Part('p').box((.46, .36, .24), (0, 0, -.03), 'cloth', .06).box((.52, .4, .1), (0, 0, .06), 'dark', .03).box((.12, .06, .1), (0, .2, .06), 'plate', .02).box((.12, .1, .16), (.27, .04, -.02), 'crate', .03).box((.12, .1, .16), (-.27, .04, -.02), 'crate', .03)
    ua = Part('ua').cyl(.09, .08, .22, (0, 0, .12), 'cloth').sph((.17, .19, .15), (0, 0, .0), 'rust').cyl(.172, .172, .03, (0, 0, .05), 'plate')
    fa = Part('fa').cyl(.08, .13, .2, (0, 0, .1), 'rust').box((.12, .2, .14), (0, .08, .12), 'plate', .03).box((.04, .06, .15), (0, .185, .12), 'teal', .01).cyl(.135, .135, .04, (0, 0, .2), 'dark')
    ha = Part('hand').box((.2, .15, .18), (0, 0, .09), 'plate', .04).box((.21, .05, .1), (0, .08, .1), 'rust', .02)
    for x in (-.07, 0, .07): ha.box((.055, .09, .08), (x, -.03, .2), 'dark', .02)
    return Char('Rusty', dict(torso=t, head=h, pelvis=p, ua=ua, fa=fa, hand=ha,
        thigh=Part('th').cyl(.125, .1, .28, (0, 0, .14), 'cloth').box((.2, .1, .18), (0, .08, .12), 'rust', .04), shin=Part('sh').cyl(.1, .13, .25, (0, 0, .13), 'plate').sph((.09, .09, .08), (0, .05, 0), 'rust'),
        foot=Part('ft').box((.21, .36, .13), (0, .06, -.015), 'rust', .04).box((.22, .37, .04), (0, .06, -.06), 'dark', .01)), hip=.62, hipw=.15, thigh=.29, shin=.28, spine=.6, shw=.36, ua=.25, fa=.22, step=1.0, shz=.45)
def van():
    t = Part('t').box((.36, .22, .34), (0, 0, .34), 'coat', .07, 1.08).box((.3, .2, .24), (0, 0, .1), 'coat', .06, 1.12).box((.1, .03, .4), (0, .105, .26), 'cloth', .01)
    for x in (-1, 1): t.box((.018, .012, .4), (x*.062, .118, .27), 'lilac', .004); t.box((.1, .06, .16), (x*.1, .06, .5), 'coat', .03, rot=(0, x*14, 0)); t.sph((.075, .085, .07), (x*.2, 0, .44), 'coat')
    t.cyl(.12, .15, .13, (0, -.02, .55), 'coat').cyl(.045, .045, .02, (0, .135, .3), 'plate', 6, rot=(90, 0, 0)).cyl(.028, .028, .026, (0, .138, .3), 'lilac', 6, rot=(90, 0, 0)).cyl(.045, .05, .12, (0, 0, .52), 'pale')
    h = Part('h').sph((.088, .108, .125), (0, .01, .14), 'pale').box((.1, .1, .08), (0, .045, .055), 'pale', .035, 1.1).box((.022, .035, .05), (0, .125, .125), 'pale', .01)
    h.sph((.097, .113, .1), (0, -.014, .195), 'hair').box((.15, .06, .05), (.01, .085, .24), 'hair', .02, rot=(18, 6, 0)).box((.06, .1, .05), (.05, .07, .25), 'hair', .02, rot=(10, 20, 10))
    for x in (-1, 1): h.sph((.016, .01, .011), (x*.036, .106, .155), 'white', sub=2); h.sph((.008, .007, .008), (x*.036, .114, .155), 'lilac', sub=2); h.box((.04, .015, .01), (x*.036, .112, .178), 'hair', .003, rot=(0, x*8, 0)); h.sph((.015, .025, .035), (x*.088, 0, .14), 'pale')
    h.box((.012, .05, .012), (.089, .035, .17), 'lilac', .003).box((.012, .012, .06), (.087, .055, .145), 'lilac', .003)
    pn = Part('tail').box((.19, .022, .62), (0, 0, -.31), 'coat', .008).box((.19, .026, .014), (0, 0, -.6), 'lilac', .003).mesh()
    return Char('Van', dict(torso=t, head=h, pelvis=Part('p').box((.29, .21, .2), (0, 0, 0), 'cloth', .05).box((.32, .23, .05), (0, 0, .08), 'dark', .02),
        ua=Part('ua').cyl(.062, .055, .3, (0, 0, .14), 'coat'), fa=Part('fa').cyl(.056, .06, .24, (0, 0, .12), 'coat').cyl(.063, .063, .015, (0, 0, .23), 'lilac'),
        hand=Part('hd').box((.075, .04, .09), (0, 0, .05), 'pale', .015).box((.07, .03, .08), (0, -.008, .125), 'pale', .012).box((.02, .03, .07), (.045, .01, .06), 'pale', .008),
        thigh=Part('th').cyl(.082, .062, .47, (0, 0, .235), 'cloth'), shin=Part('sh').cyl(.066, .055, .45, (0, 0, .22), 'cloth').cyl(.072, .068, .24, (0, 0, .33), 'dark'),
        foot=Part('ft').box((.1, .27, .1), (0, .055, -.02), 'dark', .03), tail0=pn, tail1=pn, tail2=pn, tail3=pn))
GP = None
def goon(name):
    global GP
    if not GP:
        t = Part('t').box((.42, .28, .32), (0, 0, .34), 'goon', .07, 1.08).box((.32, .22, .22), (0, 0, .1), 'cloth', .05).box((.2, .05, .18), (0, .15, .37), 'goon2', .02).box((.3, .14, .32), (0, -.19, .34), 'goon2', .04).box((.05, .02, .05), (.12, .17, .42), 'red', .005)
        for x in (-1, 1): t.sph((.11, .11, .09), (x*.225, 0, .45), 'goon')
        h = Part('h').sph((.115, .13, .14), (0, 0, .14), 'goon').box((.17, .1, .1), (0, .07, .065), 'goon2', .03).box((.19, .04, .036), (0, .118, .155), 'red', .012).cyl(.03, .03, .05, (.06, .13, .06), 'dark', rot=(90, 0, 0)).cyl(.012, .006, .16, (-.12, -.03, .26), 'dark', 8).cyl(.07, .08, .1, (0, 0, .02), 'dark')
        gun = Part('gun').box((.05, .11, .36), (0, 0, .06), 'dark', .012).cyl(.018, .018, .34, (0, .035, .4), 'steel', 10).cyl(.028, .028, .1, (0, .035, .62), 'dark', 10).box((.045, .1, .16), (0, 0, -.2), 'dark', .01).box((.035, .15, .06), (0, -.1, .1), 'goon2', .01).box((.03, .04, .14), (0, .085, .06), 'dark', .008).box((.052, .012, .16), (0, .03, .1), 'red', .002)
        GP = dict(torso=t, head=h, pelvis=Part('p').box((.33, .24, .2), (0, 0, 0), 'cloth', .05).box((.36, .27, .07), (0, 0, .07), 'goon2', .02), ua=Part('ua').cyl(.065, .06, .3, (0, 0, .14), 'cloth'), fa=Part('fa').cyl(.06, .055, .26, (0, 0, .13), 'cloth').box((.1, .1, .16), (0, .02, .13), 'goon', .03),
            hand=Part('hd').box((.08, .07, .11), (0, 0, .05), 'dark', .02), gun=gun, thigh=Part('th').cyl(.09, .07, .47, (0, 0, .23), 'cloth').box((.13, .06, .2), (0, .06, .2), 'goon', .02), shin=Part('sh').cyl(.07, .06, .45, (0, 0, .22), 'cloth').box((.12, .06, .26), (0, .05, .2), 'goon', .02).sph(.075, (0, .03, 0), 'goon2'), foot=Part('ft').box((.12, .29, .12), (0, .05, -.02), 'dark', .03))
        GP = {k: p.mesh() for k, p in GP.items()}
    return Char(name, GP, gun=True)

# ------------------------------------------------------------------ choreography
RU, VA, GA, GB, GC = rusty(), van(), goon('Goon A'), goon('Goon B'), goon('Goon C')
RU.ch = dict(pos=K((1, (-.9, -6.4, 0)), (3, (-.9, -6.3, 0)), (108, (-.9, -.5, 0)), (384, (-.9, -.5, 0)), (384.5, (-2.0, .4, 0)), (426, (-2.0, 3.3, 0)), (468, (-2.0, 3.35, 0))),
    walk=K((1, 1), (100, 1), (110, 0), (384, 0), (384.5, 1), (416, 1), (427, 0)), stance=K((110, .1), (170, .1), (176, .3), (384, .25), (385, .08)),
    crouch=K((172, 0), (177, .5), (217, .45), (226, .18), (313, .25), (322, .08), (384, 0)), lean=K((172, 0), (177, 10), (217, 8), (226, 2), (236, 6), (238, -9), (246, 2), (313, 6), (322, -8), (329, -14), (336, -6), (384, 0)),
    look=K((1, (-.9, 30, 1.2)), (100, (-.9, 12, 1.2)), (110, (-.9, 5, 1.1)), (115, (-.9, -.05, .55)), (124, (-.9, -.05, .55)), (128, (.8, 15, 2.2)), (232, (-2.6, 14, 1)), (313, (1, 16, 1.4)), (319, (-.6, 12, 5)), (384, (-.6, 12, 5)), (385, (-2, 12, 1.2)), (408, (-2, 12, 1.2)), (418, (-4.4, 3.8, 2.3)), (450, (-4.4, 3.8, 2.3)), (459, (0, 1.4, 1.6))),
    aimL=K((1, (-.9, 14, 1.0))), aimwL=K((170, 0), (175, 1), (218, 1), (224, 0)), extL=K((170, .7), (176, .8)),
    aimR=K((1, (-2.6, 14.3, .7)), (300, (-2.6, 14.3, .7)), (313, (1.0, 16, 9.0))), aimwR=K((221, 0), (228, 1), (247, 1), (258, 0), (314, 0), (321, 1), (340, 1), (350, .6)), extR=K((228, .85), (235, .97), (238, .7), (246, .92), (324, .97), (328, .97), (331, .72), (338, .9)),
    twist=K((221, 0), (228, 18), (250, 14), (258, 0), (314, 0), (321, 14), (384, 0)))
VA.ch = dict(pos=K((1, (.75, -6.0, 0)), (3, (.75, -5.9, 0)), (108, (.75, -.2, 0)), (171, (.75, -.2, 0)), (186, (2.65, -.32, 0)), (384, (2.65, -.32, 0)), (384.5, (-1.0, -.4, 0)), (468, (-1.05, 6.6, 0))),
    walk=K((1, 1), (100, 1), (110, 0), (384, 0), (384.5, 1)), stance=K((110, .1), (180, .3), (384, .2), (385, .08)),
    crouch=K((170, 0), (178, .5), (188, .85), (274, .85), (285, .12), (318, .3)), lean=K((169, 0), (176, 45), (190, 18), (274, 16), (285, 2), (287, -7), (291, 1), (293, -7), (300, 0), (384, 0)),
    look=K((1, (.75, 30, 1.5)), (106, (.75, 12, 1.4)), (112, (-.9, .3, .8)), (124, (-.9, .3, .8)), (129, (2.2, 19, 4)), (258, (2.2, 15, 1.4)), (262, (2.5, .4, .95)), (272, (2.5, .4, .95)), (278, (2.2, 19.5, 4.2)), (384, (2.2, 19.5, 3)), (385, (-1, 20, 1.4)), (425, (-1, 20, 1.4)), (436, (-2, 3.4, 1.2)), (450, (-1, 20, 1.4))),
    aimR=K((1, (2.2, 19.4, 4.0))), aimwR=K((258, .0), (274, 0), (283, 1), (302, 1), (312, .3)), extR=K((283, .95), (285, .97), (287, .75), (290, .97), (292, .75), (298, .92)),
    handR=K((258, (.12, .34, .85)), (266, (-.1, .36, 1.02))), handwR=K((257, 0), (258, 1), (274, 1), (281, 0)), handL=K((258, (-.1, .3, .7)),), handwL=K((257, 0), (258, 1), (276, 1), (284, 0)))
GA.ch = dict(pos=K((133, (-2.6, 15.3, 0)), (239, (-2.6, 15.3, 0)), (240, (-2.6, 15.5, .1)), (246, (-2.2, 16.9, .9)), (256, (-1.7, 18.6, -.74)), (260, (-1.7, 18.7, -.76))), yaw=K((1, 180)), crouch=K((133, .75), (146, .3), (200, .3), (205, .6), (222, .3), (239, .2), (241, 0)), flail=K((239, 0), (242, 1), (258, .8)),
    tumble=K((239, (0, 0, 0)), (247, (-75, 25, 0)), (257, (-95, 50, 0))), look=K((1, (-.9, 0, 1))), gunaim=K((133, (-.9, 0, 1.0)), (236, (-.9, 0, 1.0))), lean=K((1, 6)), stance=K((1, .25)))
GB.ch = dict(pos=K((133, (1.0, 16.4, 0)), (349, (1.0, 16.4, 0)), (355, (.1, 15.6, .35)), (360, (-.9, 14.2, .1)), (365, (-1.5, 13.2, -.74)), (384, (-1.75, 12.7, -.77))), yaw=K((1, 180), (346, 180), (353, 145)), crouch=K((133, .75), (143, .22), (320, .22), (336, .1), (344, .1), (350, .5), (355, .1)), flail=K((349, 0), (354, .7), (366, .35), (376, .15)),
    tumble=K((350, (0, 0, 0)), (358, (-55, 0, 0)), (365, (-86, 10, 0)), (384, (-88, 8, 0))), look=K((133, (-.9, 0, 1)), (337, (-.9, 0, 1)), (342, (1, 14.0, 9))), gunaim=K((133, (-.9, 0, 1.1)), (337, (-.9, 0, 1.1)), (344, (-.6, 10, .2))), lean=K((1, 6), (337, 6), (343, -14), (350, 25)), stance=K((1, .25)))
GC.ch = dict(pos=K((85, (2.2, 19.7, CH)), (290, (2.2, 19.7, CH)), (297, (2.2, 19.5, CH+.1)), (304, (2.2, 18.6, CH-.55)), (311, (2.2, 17.8, -.72)), (320, (2.2, 17.7, -.75))), yaw=K((1, 172)), crouch=K((133, .5), (290, .5), (294, .1)), flail=K((289, 0), (292, .75), (312, .9)),
    tumble=K((289, (0, 0, 0)), (293, (22, 0, 0)), (300, (-40, 10, 0)), (311, (-92, 15, 0))), look=K((1, (-.9, 0, 1))), gunaim=K((85, (-.9, -.3, 1.0)), (240, (-.9, 0, 1.0)), (262, (2.65, 0, 1.0))), lean=K((1, 8)), stance=K((1, .3)))

# ------------------------------------------------------------------ effects
SH = []                                                   # (frame, strength) for camera shake
SND = []                                                  # (frame, kind) for sound.py
lights = []
def flashlight(f, loc, col, e, n=2, size=.12):
    free = next((l for l in lights if l[1] < f-1), None)
    if not free:
        o = light(f'fx light {len(lights)}', 'POINT', loc, col, 0, size); free = [o, -9]; lights.append(free)
        o.data.keyframe_insert('energy', frame=0)
    o = free[0]; free[1] = f+n+1; o.location = loc; o.data.color = col
    for fr, en in [(f-1, 0)]+[(f+i, e*(1-i/n)**1.5) for i in range(n+1)]:
        o.data.energy = en; o.data.keyframe_insert('energy', frame=fr)
    o.keyframe_insert('location', frame=f-1); o.data.keyframe_insert('color', frame=f-1)
sparkm = Part('spark').sph((.011, .011, .075), mat='spark', sub=1).mesh()
def sparks(f, at, n=9, nrm=(0, -1, .4), sp=.17, life=13, mesh=None):
    for _ in range(n):
        o = put('spark', mesh or sparkm); v = (V(nrm).normalized()*R.uniform(.2, 1)+V((R.gauss(0, .5), R.gauss(0, .5), R.gauss(.25, .5))))*sp; p = V(at); L = int(life*R.uniform(.5, 1)); sc = R.uniform(.5, 1.3)
        for i in range(L+2):
            key(o, f+i, along(p, p+v, V((.01, .99, .1))) @ M.Scale(sc*(1-.8*i/(L+1)), 4)); p = p+v; v = v*.95+V((0, 0, -.017))
            if p.z < .02 and v.z < 0: v.z *= -.4; p.z = .02
        show(o, f, f+L)
starm = Part('muzzle flash').sph((.05, .05, .22), (0, 0, .13), 'flash', sub=2)
for a in range(8): k_ = R.uniform(.07, .19); starm.sph((.009, .009, k_), (k_*.8*math.cos(a*.785), k_*.8*math.sin(a*.785), .08), 'flash', rot=(-62*math.sin(a*.785), 62*math.cos(a*.785), 0), sub=1)
starm = starm.mesh(); shotm = Part('shot').cyl(.02, .02, 1.3, mat='shot', seg=8).mesh()
def shoot(ch, f, tgt, hit=True, nrm=(0, 1, .3), spd=3.4):
    """A goon fires at frame f; needs the poses baked first."""
    a = ch.muz.get(f)
    if a is None: return
    b = V(tgt); mx = along(a, b); o = put('muzzle flash', starm); key(o, f, mx @ M.Rotation(R.random()*6, 4, 'Z') @ M.Scale(R.uniform(.8, 1.4), 4)); show(o, f, f+1)
    flashlight(f, a+(b-a).normalized()*.25, rgb('#ff6a3c'), 130); SND.append((f, 'shot'))
    o = put('shot', shotm); L = (b-a).length; n = max(1, int(L/spd)); d = (b-a).normalized()
    for i in range(n+2): key(o, f+i, M.Translation(a+d*min(.7+spd*i, L+3 if not hit else L)) @ mx.to_3x3().to_4x4())
    show(o, f, f+n)
    if hit: sparks(f+n, b, 8, nrm); flashlight(f+n, b+V(nrm).normalized()*.15, rgb('#ffa060'), 45, 3); SND.append((f+n, 'hit'))
smokem = Part('smoke').sph(1, mat='smoke', sub=4).mesh()
def smoke(f, at, r0, r1, life, drift=(0, 0, .02), alpha=1., end=None, squash=1.):
    o = put('smoke', smokem); o.visible_shadow = False; rot = euler([R.uniform(0, 360) for _ in range(3)]); fin = min(f+life, end or END)
    for i in range(0, fin-f+2):
        t = i/life; r = lerp(r0, r1, 1-(1-min(t, 1))**3); key(o, f+i, M.Translation(V(at)+V(drift)*i*(1-.4*t)) @ M.Diagonal((r, r, r*squash, 1)) @ rot @ M.Rotation(i*.012, 4, 'Z'), alpha*clamp(1-t)**1.3)
    show(o, f, fin)
def zap(f, a, b, mat='bolt', n=4, jag=.28, r=.022, frames=4):
    """Jagged lightning, redrawn every frame."""
    a, b = V(a), V(b)
    for i in range(frames):
        c = bpy.data.curves.new('lightning', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r*(1-.2*i); c.bevel_resolution = 2; c.materials.append(MT[mat])
        for k in range(n):
            m = 26; sp = c.splines.new('POLY'); sp.points.add(m-1); w = V()
            t1 = 1 if k < 2 else R.uniform(.3, .8); off = V((R.gauss(0, 1), R.gauss(0, .3), R.gauss(0, 1)))*(0 if k < 2 else 1.1)
            for j in range(m):
                t = j/(m-1); w = w*.6+V([R.gauss(0, jag) for _ in range(3)])*.6; env = min(1, 5*t, 5*(1-t) if k < 2 else 1)
                p = lerp(a, b, t*t1)+w*env+off*t*t; sp.points[j].co = (*p, 1); sp.points[j].radius = (1. if k < 1 else .45)*(1 if k < 2 else 1-t*.8)
        o = put('lightning', c); show(o, f+i, f+i)
    flashlight(f, a+(b-a).normalized()*.4, TEAL, 420, frames); SND.append((f, 'zap'))
beamm = Part('eldritch').cyl(.05, .05, 1, (0, 0, .5), 'beam', 10).mesh(); corem = Part('eldritch core').cyl(.022, .022, 1, (0, 0, .5), 'core', 8).mesh()
def eldritch(f, a, b):
    a, b = V(a), V(b); L = (b-a).length
    for i in range(5):
        s0, s1 = min(1, i*.42), min(1, i*.42+.42)
        s0 = max(0, s0-.42); w = (1.5, 1.5, 1.2, .8, .4)[i]; mx = along(a+(b-a)*s0, b) @ M.Diagonal((w, w, L*max(.02, s1-s0), 1))
        for me in (beamm, corem): o = put('eldritch', me); o.matrix_world = mx; show(o, f+i, f+i)
        # helix wrapped round it
        c = bpy.data.curves.new('helix', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .011; c.materials.append(MT['beam']); sp = c.splines.new('POLY'); m = int(16*L*(s1-s0)/2)+2; sp.points.add(m-1); X = along(a, b)
        for j in range(m): t = lerp(s0, s1, j/(m-1)); g_ = t*L*3.2+i*1.3; sp.points[j].co = (*(X @ V((.13*w*math.cos(g_), .13*w*math.sin(g_), t*L))), 1)
        o = put('helix', c); show(o, f+i, f+i)
    flashlight(f, a+(b-a).normalized()*.35, LILAC, 380, 5); flashlight(f+2, b-(b-a).normalized()*.5, LILAC, 420, 6); SND.append((f, 'eldritch')); sparks(f+2, b, 12, a-b, .16, 14)

for c, sp in ((RU, [(1, END)]), (VA, [(1, END)])): c.bake(sp)
fire = {GA: [150, 154, 158, 164, 178, 184, 190, 197, 224, 228], GB: [147, 152, 161, 166, 174, 181, 188, 194, 201, 209, 221, 227, 315, 318, 322, 326, 330], GC: [156, 163, 172, 186, 199, 207, 230, 262, 269, 276, 284]}
for c, fr in fire.items():
    c.rec = {}
    for f in fr:
        for i, v in enumerate((1, .7, .35, .1)): c.rec[f+i] = max(v, c.rec.get(f+i, 0))
GA.bake([(133, 168), (217, 262)]); GB.bake([(133, 384)]); GC.bake([(60, 332)])
for c in (GA,):                                     # muzzle positions while hidden
    for f in range(169, 217): c.pose(f)
SHC = V((-.88, .28, .92))                                 # shield centre
for c, fr in fire.items():
    for i, f in enumerate(fr):
        if f < 169: shoot(c, f, (R.uniform(-1.8, 1.8), 3.0, R.uniform(.9, 2.0)) if i % 2 else (R.uniform(-3, 3), R.uniform(6, 9), 0), i % 2 == 0, (0, .5, 1))
        elif f < 217:
            if c is GC: shoot(c, f, (2.6+R.uniform(-.4, .4), 1.3, R.uniform(.5, 1.0)), True, (0, 1, .5))
            else: shoot(c, f, SHC+V((R.uniform(-.38, .38), .06, R.uniform(-.38, .38))), True, (0, 1, .3))
        elif f < 258: shoot(c, f, (R.uniform(-2.2, .8), R.uniform(1, 3), 0.02), True, (0, .3, 1))
        elif c is GC: shoot(c, f, (2.6+R.uniform(-.4, .4), 1.28, R.uniform(.6, 1.05)), True, (0, .8, .8))
        else: shoot(c, f, (R.uniform(-1.7, -.1), -.5, R.uniform(1.5, 2.1)), False)
# stray rounds find the ad
for f, y, z in ((198, 4.6, 2.65), (201, 3.95, 2.87), (204, 3.6, 2.15)): sparks(f, (-W+.25, y, z), 14, (1, 0, .3), .15); flashlight(f, (-W+.5, y, z), TEAL, 60, 3); SND.append((f, 'glass'))
# sniper's laser finds Rusty's chest
lm = Part('laser sight').cyl(.0022, .0022, 1, (0, 0, .5), 'laser', 6).mesh(); dot = Part('laser dot').sph((.022, .022, .022), mat='red', sub=2).mesh()
ls, ld = put('laser sight', lm), put('laser dot', dot); lt = K((85, (1.5, 2.8, .02)), (98, (-.2, 1.2, .02)), (107, (-1.05, -.2, .5)), (113, (-.78, -.2, .88)), (121, (-.7, -.2, .84)), (132, (-.74, -.2, .88)))
for f in range(94, 134):
    b = lt(f); a = GC.muz[f]; key(ls, f, along(a, b) @ M.Diagonal((1, 1, (b-a).length, 1))); key(ld, f, M.Translation(b))
show(ls, 94, 132); show(ld, 94, 132)
# Rusty's shield
shp = Part('shield').cyl(.62, .62, .012, mat='shield', seg=6, sm=False)
for qx in range(-4, 5):
    for qy in range(-4, 5):
        cx, cy = .115*1.5*qx*.9, .115*math.sqrt(3)*.9*(qy+.5*(qx % 2))
        if math.hypot(cx, cy) < .5:
            for a in range(3):
                th = math.radians(60*a); shp.box((.1, .0065, .0065), (cx+.09*math.sin(th), cy-.09*math.cos(th), 0), 'teal', 0, rot=(0, 0, 60*a))
shm = shp.mesh(); so = put('shield', shm); so.visible_shadow = False
rim = put('shield rim', Part('rim').cyl(.63, .63, .03, mat='teal', seg=6, cap=False, sm=False).mesh()); rim.visible_shadow = False
hits = [f+4 for c in (GA, GB) for f in fire[c] if 169 <= f < 217]
for f in range(171, 226):
    g_ = smooth((f-171)/5)*smooth((225-f)/4); fl = 1+2.5*sum(math.exp(-(f-h)*.7) for h in hits if f >= h)
    p = V(RU.muz[('L', f)])+V((0, .1, 0)); mx = along(p, p+V((-.05, 1, .05))) @ M.Scale(max(.02, g_), 4); key(so, f, mx, fl*(.8+.2*R.random())); key(rim, f, mx)
show(so, 171, 224); show(rim, 171, 224); SND.append((171, 'shield'))
sl = light('shield light', 'POINT', SHC+V((0, .1, 0)), TEAL, 0, .3)
for f, e in ((170, 0), (176, 40), (217, 40), (224, 0)): sl.data.energy = e; sl.data.keyframe_insert('energy', frame=f)
# charge-up in Rusty's gauntlet
def charge(ch, sd, a, b, mat, col, r=.09, e=60):
    o = put('charge', Part('charge').sph(1, mat=mat, sub=3).mesh()); l = light('charge light', 'POINT', (0, 0, 0), col, 0, .1)
    for f in range(a, b+1):
        t = (f-a)/(b-a); p = ch.muz[(sd, f)]; key(o, f, M.Translation(p) @ M.Scale(r*(.15+.85*t)*(1+.25*math.sin(f*2.3)), 4)); key(l, f, M.Translation(p+V((0, 0, .08)))); l.data.energy = e*t; l.data.keyframe_insert('energy', frame=f)
    l.data.energy = 0; l.data.keyframe_insert('energy', frame=b+1); l.data.keyframe_insert('energy', frame=a-1); show(o, a, b); SND.append((a, 'charge'))
charge(RU, 'R', 224, 235, 'bolt', TEAL); charge(RU, 'R', 318, 327, 'bolt', TEAL); charge(VA, 'R', 260, 285, 'beam', LILAC, .075, 45); charge(VA, 'R', 287, 291, 'beam', LILAC, .07, 45)
# the bolt that takes out cover A
HA = V((-2.35, 13.75, .75)); zap(236, RU.muz[('R', 236)], HA)
show(CA, 1, 239); SH += [(236, .4), (240, 1.)]; SND.append((239, 'boom'))
flashlight(239, HA+V((0, -.3, .5)), rgb('#ffa050'), 800, 9, .4); sparks(239, HA, 50, (0, -.2, 1), .24, 20)
deb = crate(Part('debris'), .28).mesh(); dp = Part('plank').box((.5, .3, .04), mat='crate', bev=.01).mesh()
sparks(239, HA, 10, (0, .2, 1), .22, 26, deb); sparks(239, HA, 12, (0, .1, 1), .22, 26, dp)
fb = Part('fire').sph(1, mat='blast', sub=4).mesh()
for v in fb.vertices: v.co *= 1+.55*noise.fractal(v.co*2.2, 1., 2., 4)
for i in range(7):
    o = put('fireball', fb); p = HA+V((R.uniform(-.5, .5), R.uniform(-.2, .7), R.uniform(-.1, .7)))
    for j in range(7): key(o, 239+j, M.Translation(p+V((0, .03, .06))*j) @ M.Scale(max(.01, R.uniform(.28, .48)*math.sin((j+1)/7.6*math.pi)), 4))
    show(o, 239, 244)
for i in range(11): smoke(240, HA+V((R.uniform(-.8, .8), R.uniform(-.3, 1.2), R.uniform(-.2, .8))), .3, R.uniform(.9, 1.7), R.randint(40, 90), (R.uniform(-.02, .02), R.uniform(-.01, .03), R.uniform(.01, .04)), .9)
# V'an drops the sniper
CT = V((2.2, 19.6, CH+1.05)); eldritch(286, VA.muz[('R', 286)], CT); eldritch(292, VA.muz[('R', 292)], CT+V((0, 0, .1))); SH += [(286, .3), (292, .3), (312, .25)]; SND.append((311, 'thud'))
# the container on the crane
ZT = 14.0-1.0-CH/2-2.2; CUT, HIT = 338, 338+int(24*math.sqrt(2*(ZT-CH/2)/9.8))
hang = cont((1, 16.5, ZT), (0, 0, 90), rgb('#b8621c')); tx = text('TAMSIN FREIGHT', (0, 0, 0), (0, 0, 0), .58, 'white'); clampo = Part('clamp').box((1.1, .7, .25), (0, 0, .12), 'yellow', .04).cyl(.3, .3, .3, (0, 0, .35), 'steel').box((.12, .12, .12), (.4, -.36, .15), 'red', .02).obj()
def hz(f):
    if f <= CUT: return ZT
    if f < HIT: return ZT-4.9*((f-CUT)/24)**2
    t = f-HIT; return CH/2+max(0, .16*math.sin(min(t, 9)/9*math.pi))
for f in [1]+list(range(300, 386)):
    sway = .9*math.sin(f*.06); tilt = 0 if f <= CUT else (6*smooth((f-CUT)/14) if f < HIT else 6*max(0, 1-(f-HIT)/9)); tip = M.Translation((1, 16.5, hz(f))) @ euler((sway*.4 if f < CUT else 0, tilt, 90+(sway if f < CUT else .5)))
    key(hang, f, tip); key(tx, f, tip @ M.Translation((CW/2+.03, 0, .1)) @ euler((90, 0, 90)))
    # the clamp stays up on its cable
    key(clampo, f, M.Translation((1, 16.5, ZT+CH/2 + (0 if f < CUT else .12*math.exp(-(f-CUT)*.08)*math.sin((f-CUT)*.8)))) @ euler((0, 0, sway if f < CUT else 0)))
# the text faces the camera side (-y): container local +x maps to +y after the 90 degree turn, so flip it
for f in [1]+list(range(300, 386)):
    S.frame_current = f; sway = .9*math.sin(f*.06); tilt = 0 if f <= CUT else (6*smooth((f-CUT)/14) if f < HIT else 6*max(0, 1-(f-HIT)/9))
    key(tx, f, M.Translation((1, 16.5, hz(f))) @ euler((0, tilt, 0)) @ M.Translation((0, -CW/2-.03, .1)) @ euler((90, 0, 0)))
cb = Part('crane cables')
for x in (-.35, .35): cb.cyl(.03, .03, 14.2-.7-(ZT+CH/2+.3), (x, 0, 0), 'dark', 8)
cb.obj((1, 16.5, ((14.2-.7)+(ZT+CH/2+.3))/2))
CP = V((1.0, 16.1, ZT+CH/2+.1)); zap(328, RU.muz[('R', 328)], CP, frames=4); zap(335, (-.5, 4, 3.2), CP, frames=3); sparks(335, CP, 40, (0, -.5, -.2), .2, 24); flashlight(336, CP+V((0, -.6, 0)), TEAL, 1500, 8); SH += [(328, .35), (HIT, 2.2)]; SND += [(337, 'clank'), (HIT, 'slam')]
show(CB, 1, HIT-1)
sparks(HIT, (1, 15.2, .1), 50, (0, -1, .5), .28, 20); sparks(HIT, (1, 15.2, .2), 10, (0, -1, .7), .2, 24, dp)
for i in range(30):
    a = R.uniform(-2.6, 4.2); smoke(HIT, (a, R.uniform(14.4, 15.3), .15), .25, R.uniform(.8, 1.7), R.randint(34, 80), (R.uniform(-.04, .04), R.uniform(-.09, -.02), R.uniform(.004, .03)), 1., 384, .8)
flashlight(HIT, (1, 14.6, .6), rgb('#ff9a50'), 700, 6)
# drifting haze after the fight, and the ad still spitting sparks
for f in (397, 404, 437, 443): sparks(f, (-W+.25, 3.95, 2.87), 7, (1, 0, 0), .07, 16); flashlight(f, (-W+.5, 3.95, 2.87), rgb('#ffc070'), 35, 3); SND.append((f, 'fizz'))
SND.append((442, 'ding'))

# ------------------------------------------------------------------ cameras: (first frame, positions, targets, lens, fstop)
SHOTS = [
    (1, K((1, (1.6, -17.5, 9.4)), (84, (.5, -9.2, 2.1))), K((1, (-.2, 2.5, 1.2)), (84, (-.1, 12, 2.3))), 27, None, 0),
    (85, K((85, (.1, 3.9, 1.05)), (132, (-.1, 2.5, 1.05))), K((85, (-.05, -3, 1.12)), (108, (-.08, -.5, 1.12)), (132, (-.12, -.5, 1.12))), 29, None, .3),
    (133, K((133, (-.4, 7.6, .75)), (168, (-.3, 8.5, .85))), K((133, (.35, 17, 2.1)), (168, (.35, 17, 2.1))), 33, None, .5),
    (169, K((169, (-3.3, 3.5, 1.35)), (216, (-2.7, 3.1, 1.15))), K((169, (.6, -.3, .95)), (185, (.7, -.2, .85)), (216, (-.1, -.1, .85))), 30, None, .6),
    (217, K((217, (-2.15, -3.3, 1.75)), (237, (-2.05, -2.7, 1.65))), K((217, (-1.3, 8, .9)), (237, (-1.5, 10, 1.0))), 32, None, .5),
    (238, K((238, (.6, 10.2, 1.0)), (258, (.9, 9.8, 1.2))), K((238, (-2.4, 15.3, 1.1)), (258, (-2.1, 16.4, 1.2))), 30, None, .5),
    (259, K((259, (1.45, 1.5, 1.62)), (280, (1.6, 1.3, 1.6))), K((259, (2.5, -.2, .92)), (272, (2.5, -.2, .94)), (280, (2.5, -.2, 1.2))), 38, None, .3),
    (281, K((281, (1.75, -3.0, 1.15)), (312, (1.85, -2.5, 1.1))), K((281, (2.25, 10, 2.6)), (312, (2.25, 10, 2.3))), 38, None, .4),
    (313, K((313, (-1.75, 1.5, .55)), (332, (-1.65, 1.3, .5))), K((313, (-.85, -.4, 1.0)), (332, (-.8, -.4, 1.2))), 30, None, .4),
    (333, K((333, (-1.9, 6.6, .8)), (384, (-1.8, 7.4, .9))), K((333, (.4, 16, 6.2)), (343, (.4, 16, 5.6)), (HIT-2, (.2, 16, 2.4)), (384, (-.2, 16, 2.0))), 25, None, .4),
    (385, K((385, (1.9, 2.6, 1.55)), (468, (1.15, 3.0, 1.6))), K((385, (-4.4, 3.1, 1.75)), (468, (-4.4, 3.45, 1.85))), 30, None, .2)]
for i, (a, pos, tg, lens, fs, hand) in enumerate(SHOTS):
    b = SHOTS[i+1][0]-1 if i+1 < len(SHOTS) else END
    c = bpy.data.cameras.new(f'shot {i+1}'); c.lens = lens; c.clip_end = 400; o = put(f'shot {i+1:02d}', c)
    for f in range(a, b+2):
        k = sum(s_*math.exp(-(f-h)*.22) for h, s_ in SH if f >= h and h >= a)
        n = lambda s_, q: noise.noise(V((f*q, s_*7.3, i*3.1)))
        p = pos(f)+V((n(1, .06), n(2, .06), n(3, .06)))*.05*hand+V((n(4, .9), 0, n(5, .9)))*.09*k; t = tg(f)+V((n(6, .05), 0, n(7, .05)))*.12*hand+V((n(8, .9), 0, n(9, .9)))*.2*k
        key(o, f, M.Translation(p) @ (t-p).to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ M.Rotation(.02*n(10, .8)*k, 4, 'Z'))
    mk = S.timeline_markers.new(f'shot {i+1}', frame=a); mk.camera = o
    if i == 0: S.camera = o

# hold keys across cuts, so motion blur never smears one shot into the next
lastf = {c-1 for c in CUTS if c > 1}
for o in bpy.data.objects:
    for fc in fcurves(o):
        if 'hide' in fc.data_path: continue
        for kp in fc.keyframe_points:
            if int(kp.co.x) in lastf: kp.interpolation = 'CONSTANT'

# ------------------------------------------------------------------ render settings
w = bpy.data.worlds.new('w'); S.world = w
if not w.node_tree: w.use_nodes = True
bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (.022, .024, .05, 1); bg.inputs[1].default_value = 1
S.frame_start, S.frame_end = 1, END; S.render.fps = 24
r = S.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, A.scale
r.use_motion_blur = True; r.motion_blur_shutter = .45; r.motion_blur_position = 'START'; r.use_persistent_data = True
if A.threads: r.threads_mode = 'FIXED'; r.threads = A.threads
c = S.cycles; c.device = 'CPU'; c.samples = A.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
c.max_bounces = 2; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transmission_bounces = 0; c.transparent_max_bounces = 32; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False; c.use_light_tree = False
for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'     # real lamps sit next to everything that glows
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .35
# bloom
ng = bpy.data.node_groups.new('grade', 'CompositorNodeTree'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); S.compositing_node_group = ng
rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); go = ng.nodes.new('NodeGroupOutput')
for k, v in (('Type', 'Bloom'), ('Threshold', 1.6), ('Strength', .32), ('Size', .55), ('Quality', 'Medium'), ('Maximum', 14.)):
    try: gl.inputs[k].default_value = v
    except Exception as x: print('glare', k, x)
ng.links.new(rl.outputs[0], gl.inputs[0]); ng.links.new(gl.outputs[0], go.inputs[0])

import json; json.dump(dict(end=END, fps=24, events=sorted(SND)), open(os.path.join(HERE, 'events.json'), 'w'))
print('objects', len(bpy.data.objects), 'impact', HIT, flush=True)
S.frame_set(1)
if A.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.blend), compress=True)
if A.frames:
    import time; os.makedirs(A.out, exist_ok=True); r.image_settings.file_format = 'PNG'
    fr = []
    for p in A.frames.split(','): a, *b = p.split('-'); fr += range(int(a), int(b[0] if b else a)+1, A.step)
    for f in fr:
        fn = os.path.join(A.out, f'{f:04d}.png')
        if os.path.exists(fn): continue
        open(fn, 'w').close(); t = time.time(); S.frame_set(f); r.filepath = fn; bpy.ops.render.render(write_still=True); print('FRAME', f, round(time.time()-t, 1), flush=True)
