"""Shared helpers for the Low Dock film: Blender setup, materials, asset loading."""
import bpy, math, os, sys, random
from mathutils import Vector as V, Matrix as M, Quaternion as Q, Euler
import addon_utils
HERE = os.path.dirname(os.path.abspath(__file__)); SP = os.environ.get('LOWDOCK_WORK', HERE+'/work'); DL = SP+'/dl'; MH = DL+'/mh'; TX = DL+'/t'; MD = DL+'/m'
os.makedirs(SP+'/build/tx', exist_ok=True)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable('cycles', default_set=True)
def mpfb():
    addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
    import importlib
    P = 'bl_ext.user_default.mpfb.services.'
    return importlib.import_module(P+'humanservice').HumanService, importlib.import_module(P+'targetservice').TargetService
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c)
class NT:
    """Terse node builder: n = NT(mat); n('ShaderNodeX', in=..., props)"""
    def __init__(s, m): 
        s.t = m.node_tree if hasattr(m, 'node_tree') else m; s.t.nodes.clear()
    def __call__(s, kind, _in=None, **p):
        n = s.t.nodes.new(kind if kind.startswith(('Shader', 'Compositor', 'NodeGroup')) else 'ShaderNode'+kind)
        for k, v in p.items(): setattr(n, k, v)
        for k, v in (_in or {}).items():
            i = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
            elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], i)
            else: i.default_value = v
        return n
    def math(s, op, a, b=0., c=None, clamp=False):
        d = {0: a, 1: b}
        if c is not None: d[2] = c
        return s('Math', d, operation=op, use_clamp=clamp).outputs[0]
    def mix(s, f, a, b, blend='MIX'):
        a = (*a, 1) if isinstance(a, tuple) and len(a) == 3 else a; b = (*b, 1) if isinstance(b, tuple) and len(b) == 3 else b
        return s('Mix', {0: f, 6: a, 7: b}, data_type='RGBA', blend_type=blend).outputs[2]
    def ramp(s, x, lo, hi, a=0., b=1.): return s('MapRange', {0: x, 1: lo, 2: hi, 3: a, 4: b}, clamp=True).outputs[0]
    def img(s, path, vec=None, data=False, box=0.):
        im = bpy.data.images.load(path, check_existing=True)
        if data: im.colorspace_settings.name = 'Non-Color'
        n = s('TexImage', {0: vec} if vec else None, image=im)
        if box: n.projection = 'BOX'; n.projection_blend = box
        return n
    def noise(s, vec, scale, detail=4., rough=.6): return s('TexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough}).outputs[0]
def mat(name):
    m = bpy.data.materials.new(name); m.use_fake_user = True
    if not m.node_tree: m.use_nodes = True
    return m
def texset(n):
    d = f'{TX}/{n}'; f = {x.split('.')[0]: f'{d}/{x}' for x in os.listdir(d)}
    if 'diffuse' not in f: f['diffuse'] = next(v for k, v in f.items() if 'diff' in k or 'col' in k)
    return f
def pbr(name, tex, scale=1., tint=None, tintf=1., rough=(0., 1.), metal=None, bump=1., coords='UV', extra=None, sat=1., val=1., wet=0.):
    """Scanned texture set -> principled material. coords: UV, Object (box mapped) or Generated."""
    m = mat(name); n = NT(m); f = texset(tex); box = 0 if coords == 'UV' else .25
    tc = n('TexCoord').outputs[coords]; mp = n('Mapping', {0: tc, 'Scale': (scale,)*3}).outputs[0]
    col = n.img(f['diffuse'], mp, box=box).outputs[0]
    if sat != 1 or val != 1: col = n('HueSaturation', {'Saturation': sat, 'Value': val, 'Color': col}).outputs[0]
    if tint: col = n.mix(tintf, col, tint, 'MULTIPLY')
    if 'rough' in f: r = n.img(f['rough'], mp, True, box).outputs[0]
    else: r = n('SeparateColor', {0: n.img(f['arm'], mp, True, box).outputs[0]}).outputs[1]
    r = n.math('MULTIPLY_ADD', r, rough[1]-rough[0], rough[0], True)
    p = n('BsdfPrincipled', {'Roughness': r})
    if metal is not None: p.inputs['Metallic'].default_value = metal
    elif 'metal' in f: n.t.links.new(n.img(f['metal'], mp, True, box).outputs[0], p.inputs['Metallic'])
    nm = n('NormalMap', {'Strength': bump, 'Color': n.img(f['nor_gl'], mp, True, box).outputs[0]}).outputs[0]
    n.t.links.new(nm, p.inputs['Normal'])
    ctx = dict(n=n, p=p, col=col, rough=r, nrm=nm, uv=mp, tc=tc)
    if extra: extra(ctx); col = ctx['col']
    n.t.links.new(col, p.inputs['Base Color']); n('OutputMaterial', {0: p}); return m
def emit(name, col, st, base=(.01, .01, .01)):
    m = mat(name); n = NT(m); n('OutputMaterial', {0: n('Emission', {0: (*col, 1), 1: st})}); m.cycles.emission_sampling = 'NONE'; return m
def look(o, p, t, roll=0.):
    p, t = V(p), V(t); o.matrix_world = M.Translation(p) @ (t-p).to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ M.Rotation(roll, 4, 'Z')
def lamp(name, kind, loc, tgt, col, e, size=.5, angle=60, blend=.6, sy=None):
    l = bpy.data.lights.new(name, kind); l.color = col; l.energy = e
    if kind == 'AREA':
        l.size = size
        if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    else: l.shadow_soft_size = size
    if kind == 'SPOT': l.spot_size = math.radians(angle); l.spot_blend = blend
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    look(o, loc, tgt if tgt is not None else V(loc)-V((0, 0, 1))); return o
def cam(name, loc, tgt, lens=50, fstop=None, focus=None):
    c = bpy.data.cameras.new(name); c.lens = lens; c.clip_end = 600; o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); look(o, loc, tgt)
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = focus or (V(tgt)-V(loc)).length
    return o
def cycles(w, h, spp, thr=.03, threads=0, vol=False):
    S = bpy.context.scene; r = S.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; c = S.cycles
    c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 3; c.transparent_max_bounces = 16; c.volume_bounces = 0
    c.sample_clamp_indirect = 3; c.caustics_reflective = c.caustics_refractive = False; r.use_persistent_data = True
    if threads: r.threads_mode = 'FIXED'; r.threads = threads
    S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
def world(col=(.01, .012, .02), st=1., hdr=None, rot=0.):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w
    if not w.node_tree: w.use_nodes = True
    n = NT(w); c = (*col, 1)
    if hdr: c = n('TexEnvironment', {0: n('Mapping', {0: n('TexCoord').outputs['Generated'], 'Rotation': (0, 0, rot)})}, image=bpy.data.images.load(f'{DL}/h/{hdr}.hdr')).outputs[0]
    n('OutputWorld', {0: n('Background', {0: c, 1: st})}); return w
def shot(path, f=None):
    S = bpy.context.scene
    if f is not None: S.frame_set(f)
    S.render.image_settings.file_format = 'PNG'; S.render.filepath = path; bpy.ops.render.render(write_still=True)
