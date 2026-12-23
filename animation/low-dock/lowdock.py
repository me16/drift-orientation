"""Low Dock: builds the set and saves set.blend.  Alley along y (heroes come from +y, walk toward -y), walls at x = -4 / +4."""
from gear import *
AD = HERE+'/tex/'
RN = random.Random(12)
def link(o, c=None): (c or bpy.context.scene.collection).objects.link(o); return o
# ---------------------------------------------------------------- materials
def containermat():
    m = mat('container'); n = NT(m); f = texset('rusty_painted_metal'); oi = n('ObjectInfo'); ob = n('TexCoord').outputs['Object']
    v = n('VectorMath', {0: ob, 1: n('VectorMath', {0: n('CombineXYZ', {0: oi.outputs['Random'], 1: oi.outputs['Random']}), 1: (7.3, 11.1, 0)}, operation='MULTIPLY')}, operation='ADD').outputs[0]
    mp = n('Mapping', {0: v, 'Scale': (.38,)*3}).outputs[0]; im = lambda k, d=True: n.img(f[k], mp, d, .2).outputs[0]
    g = n('RGBToBW', {0: im('diffuse', False)}).outputs[0]; paint = n.mix(1., oi.outputs['Color'], n('CombineColor', {0: n.math('MULTIPLY', g, 6.5), 1: n.math('MULTIPLY', g, 6.5), 2: n.math('MULTIPLY', g, 6.5)}), 'MULTIPLY')
    rs = n.img(texset('rusty_metal_04')['diffuse'], n('Mapping', {0: v, 'Scale': (.9,)*3}).outputs[0], box=.2).outputs[0]
    st = n.noise(n('Mapping', {0: v, 'Scale': (1.4, 1.4, .22)}).outputs[0], 2.2, 7, .68); z = n('SeparateXYZ', {0: ob}).outputs[2]
    k = n.ramp(n.math('ADD', st, n.math('MULTIPLY', n.ramp(z, .0, -1.3), .13)), .64, .71); d = n.ramp(n.noise(v, .9, 5), .35, .7, .45, 1.)
    c = n.mix(k, paint, rs); c = n.mix(1., c, n('CombineColor', {0: d, 1: d, 2: d}), 'MULTIPLY')
    r = n('Mix', {0: k, 2: n.math('MULTIPLY_ADD', im('rough') if 'rough' in f else .5, .55, .16), 3: .8}).outputs[0]
    p = n('BsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Normal': n('NormalMap', {'Strength': .7, 'Color': im('nor_gl')})}); n('OutputMaterial', {0: p}); return m
def floormat():
    m = mat('wet floor'); n = NT(m); f = texset('hangar_concrete_floor'); f2 = texset('damaged_concrete_floor'); ob = n('TexCoord').outputs['Object']; mp = n('Mapping', {0: ob, 'Scale': (.3,)*3}).outputs[0]
    big = n.noise(ob, .33, 5, .6); a = n.ramp(n.noise(ob, .5, 6, .7), .45, .6)
    c = n.mix(a, n.img(f['diffuse'], mp).outputs[0], n.img(f2['diffuse'], mp).outputs[0]); wet = n.ramp(big, .47, .56); damp = n.ramp(big, .36, .52)
    x = n('SeparateXYZ', {0: ob}); ln = n.math('SUBTRACT', 1., n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', n.math('ABSOLUTE', x.outputs[0]), 2.9)), .05, .06)); ln = n.math('MULTIPLY', ln, n.ramp(n.noise(ob, 3, 8, .75), .44, .52))
    c = n.mix(ln, n('HueSaturation', {'Value': 1.7, 'Saturation': .7, 'Color': c}), (.5, .27, .03)); c = n.mix(n.math('MULTIPLY', damp, .62), c, (.012, .011, .011))
    r = n('Mix', {0: wet, 2: n('Mix', {0: damp, 2: n.math('MULTIPLY_ADD', n.img(f['rough'], mp, True).outputs[0], .5, .32), 3: .24}).outputs[0], 3: .035}).outputs[0]
    nn = n('NormalMap', {'Strength': n.math('MULTIPLY', n.math('SUBTRACT', 1., wet), .9), 'Color': n.img(f['nor_gl'], mp, True).outputs[0]}); rip = n('Bump', {'Strength': .04, 'Distance': .05, 'Height': n.noise(ob, 9, 2), 'Normal': nn})
    n('OutputMaterial', {0: n('BsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Normal': rip})}); return m
def screen(name, path, st):
    m = mat(name); n = NT(m); uv = n('TexCoord').outputs['UV']; t = n.img(path, uv).outputs[0]; y = n('SeparateXYZ', {0: uv}).outputs[1]; sc = n.math('MULTIPLY_ADD', n.math('SINE', n.math('MULTIPLY', y, 1300.)), .1, .9)
    n('OutputMaterial', {0: n('AddShader', {0: n('Emission', {0: t, 1: n.math('MULTIPLY', sc, st)}), 1: n('BsdfPrincipled', {'Base Color': (0, 0, 0, 1), 'Roughness': .12})})}); m.cycles.emission_sampling = 'NONE'; return m
def mats():
    K = dict(cont=containermat(), floor=floormat(), steel=pbr('set steel', 'rusty_metal_04', .8, sat=.55, val=.8, rough=(.2, .9), metal=.7, coords='Object'), black=pbr('set black steel', 'green_metal_rust', .7, (.16, .16, .17), sat=.1, rough=(.25, .85), metal=.3, coords='Object'),
        yellow=pbr('crane yellow', 'green_metal_rust', .7, (1., .55, .08), sat=.1, val=5., rough=(.25, .85), metal=0., coords='Object', extra=None), grate=pbr('grate', 'metal_grate_rusty', 1., coords='Object', sat=.4, val=.7), conc=pbr('wall concrete', 'concrete_wall_008', .35, val=.5, coords='Object'), hull=pbr('hauler hull', 'blue_metal_plate', .22, (.9, .8, .7), sat=.35, val=1.3, rough=(.2, .8), metal=.2, coords='Object'),
        rub=pbr('cable', 'hangar_concrete_floor', 2., (.4, .4, .42), coords='Object'), shut=pbr('shutter', 'painted_metal_shutter', .6, sat=.4, val=.6, coords='Object'), bed=pbr('capsule', 'leather_white', 1., (.55, .55, .5), coords='Object', rough=(.2, .7)))
    for k, c, s in (('sodium', '#ffa04a', 30), ('cold', '#a8d8ff', 14), ('teal', '#2fe0d0', 7), ('red', '#ff2a1c', 10), ('warm', '#ffb066', 5), ('pink', '#ff4a8c', 8), ('blue', '#4aa0ff', 8), ('window', '#ffcf90', 2.4)): K[k] = emit('glow '+k, srgb(c), s)
    return K
# ---------------------------------------------------------------- pieces
def container(K, L=6.06, open_=False):
    """ISO box with modelled corrugation, rails, castings and door furniture; origin at its centre, long axis y"""
    W, H = 2.44, 2.59; g = Part('container'); m = K['cont']; t = bmesh.new(); N = int(L/.28); ys = []; y0 = -L/2+.1; st = (L-.2)/N
    for i in range(N):
        y = y0+i*st
        for u, d in ((0, 0), (.27, 0), (.5, 1), (.77, 1)): ys.append((y+u*st, d))
    ys.append((L/2-.1, 0))
    for sx in (-1, 1):
        col = [[t.verts.new((sx*(W/2-.03-d*.036), y, z)) for z in (-H/2+.14, H/2-.09)] for y, d in ys]
        for a, b in zip(col, col[1:]): t.faces.new((a[0], b[0], b[1], a[1]) if sx > 0 else (a[1], b[1], b[0], a[0]))
    col = [[t.verts.new((x, y, H/2-.05-d*.02)) for x in (-W/2+.06, W/2-.06)] for y, d in ys]
    for a, b in zip(col, col[1:]): t.faces.new((a[0], a[1], b[1], b[0]))
    N2 = 8; xs = [(-W/2+.1+(W-.2)*(i+u)/N2, d) for i in range(N2) for u, d in ((0, 0), (.27, 0), (.5, 1), (.77, 1))]+[(W/2-.1, 0)]; col = [[t.verts.new((x, L/2-.03-d*.036, z)) for z in (-H/2+.14, H/2-.09)] for x, d in xs]
    for a, b in zip(col, col[1:]): t.faces.new((a[1], b[1], b[0], a[0]))
    t.normal_update(); g.add(t, m, M.Identity(4), smooth=False)
    for sx in (-1, 1):
        g.box((.07, L, .15), (sx*(W/2-.035), 0, -H/2+.075), m, .008).box((.06, L, .09), (sx*(W/2-.03), 0, H/2-.045), m, .008)
        for sy in (-1, 1): g.box((.13, .13, H), (sx*(W/2-.065), sy*(L/2-.065), 0), m, .012)
        for sy in (-1, 1):
            for sz in (-1, 1): g.box((.18, .17, .13), (sx*(W/2-.085), sy*(L/2-.08), sz*(H/2-.06)), K['steel'], .014)
    for sy in (-1, 1): g.box((W, .08, .15), (0, sy*(L/2-.04), -H/2+.075), m, .008).box((W, .08, .1), (0, sy*(L/2-.04), H/2-.05), m, .008)
    for sx in (-1, 1):       # doors at -y
        g.box((W/2-.14, .045, H-.28), (sx*(W/4-.035), -L/2+.05, 0), m, .01)
        for z in (-.75, -.25, .25, .75): g.box((W/2-.24, .03, .16), (sx*(W/4-.035), -L/2+.026, z), m, .01)
        for x in (.22, .82):
            g.cyl(.018, .018, H-.18, (sx*x, -L/2-.012, 0), K['steel'], .002, seg=12)
            for z in (-1.1, -.5, .5, 1.1): g.box((.09, .05, .07), (sx*x, -L/2-.005, z), K['steel'], .006)
            g.box((.3, .018, .035), (sx*x+.1, -L/2-.035, -.28), K['steel'], .004)
        for z in (-1., -.35, .35, 1.): g.box((.1, .05, .12), (sx*(W/2-.13), -L/2+.0, z), m, .008)
    g.box((W-.1, L-.1, .06), (0, 0, -H/2+.1), K['black'], 0).box((W-.2, .02, H-.2), (0, -L/2+.09, 0), K['black'], 0); return g.obj()
def beam(g, a, b, w, m, h=None):
    a, b = V(a), V(b); d = b-a; q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); t = bmesh.new(); bmesh.ops.create_cube(t, size=1)
    for v in t.verts: v.co = V((v.co.x*w, v.co.y*(h or w), v.co.z*d.length))
    q.translation = (a+b)/2; g.add(t, m, q, min(w, h or w)*.08, 1)
def truss(g, a, b, s, m, n):
    a, b = V(a), V(b); d = (b-a).normalized(); u = V((0, 0, 1)) if abs(d.z) < .9 else V((1, 0, 0)); x = d.cross(u).normalized()*s/2; y = x.cross(d).normalized()*s/2; C_ = [x+y, x-y, -x-y, -x+y]
    for c in C_: beam(g, a+c, b+c, s*.13, m)
    for i in range(n):
        p, q = a.lerp(b, i/n), a.lerp(b, (i+1)/n)
        for j in range(4):
            c, e = C_[j], C_[(j+1) % 4]; beam(g, p+c, p+e, s*.07, m); beam(g, *((p+c, q+e) if i % 2 else (p+e, q+c)), s*.07, m)
LIB = {}
def prop(lib, names, at, rot=0., scale=1., rx=0., ry=0., col=None):
    key = lib+str(names)
    if key not in LIB:
        with bpy.data.libraries.load(f'{MD}/{lib}/{lib}.blend') as (a, c): c.objects = [o for o in a.objects if o in names]
        LIB[key] = [(o.data, o.matrix_basis.copy()) for o in c.objects if o]; o0 = LIB[key][0][1].translation.copy()
        LIB[key] = [(d, M.Translation(-o0) @ m) for d, m in LIB[key]]
        for o in c.objects: bpy.data.objects.remove(o)
    X = M.Translation(at) @ Euler((math.radians(rx), math.radians(ry), math.radians(rot))).to_matrix().to_4x4() @ M.Scale(scale, 4); out = []
    for d, m in LIB[key]: o = link(bpy.data.objects.new(lib, d)); o.matrix_world = X @ m; out.append(o)
    return out
def text(s, at, rot, size, m, ext=.01):
    c = bpy.data.curves.new('sign', 'FONT'); c.body = s; c.size = size; c.extrude = ext; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.font = bpy.data.fonts.load(AD+'Michroma.ttf', check_existing=True); c.materials.append(m); o = link(bpy.data.objects.new('sign '+s, c)); o.matrix_world = M.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4(); return o
COLS = ['#a8402a', '#2a7688', '#c08a34', '#5b7180', '#7c3326', '#35755c', '#a39d8e', '#2b5486', '#b5602a', '#4a5058', '#2a7688', '#35755c']
def build():
    K = mats(); S = bpy.context.scene; proto = container(K); me = proto.data; bpy.data.objects.remove(proto)
    def box(x, y, z, rot=0, c=None, name='stack', off=0):
        o = link(bpy.data.objects.new(name, me)); o.location = (x, y, z+1.295); o.rotation_euler = (0, 0, math.radians(rot)); o.color = (*srgb(c or RN.choice(COLS)), 1); return o
    # walls of the canyon
    for sx in (-1, 1):
        for i, y in enumerate(np.arange(15, -30, -6.25)):
            for lv in range(4):
                if (sx, i, lv) in ((1, 2, 0), (-1, 1, 0), (-1, 5, 1), (-1, 5, 2), (-1, 5, 3), (1, 5, 3), (1, 0, 3), (-1, 3, 3)): continue
                j = RN.uniform(-.09, .09)+(RN.choice([0, 0, .55]) if lv > 1 else 0); box(sx*(4.0+1.22+j), y+RN.uniform(-.12, .12), lv*2.6, RN.uniform(-.7, .7)+(180 if RN.random() < .5 else 0))
            box(sx*(6.9), y, 2.6*RN.choice([3, 4]), 0); box(sx*7.1, y, 0); box(sx*7.1, y, 5.2)
    me.materials[0] = K['cont']
    # floor
    t = bmesh.new(); bmesh.ops.create_grid(t, x_segments=1, y_segments=1, size=1); f = Part('floor')
    for v in t.verts: v.co = V((v.co.x*30, v.co.y*60, 0))
    f.add(t, K['floor'], M.Identity(4)).box((.3, 90, .02), (0, -8, .002), K['grate'], 0); f.obj()
    # gantries across the canyon, with pipes and cable runs along it
    g = Part('gantry')
    for y in (9.5, 1.2, -7.2, -17.5):
        truss(g, (-5.2, y, 10.9), (5.2, y, 10.9), .9, K['black'], 11)
        for sx in (-1, 1): truss(g, (sx*4.3, y, 10.4), (sx*4.3, y, 7.9), .5, K['black'], 3)
    for x, z, r in ((-3.55, 7.2, .13), (-3.3, 7.45, .07), (3.6, 7.6, .16), (3.3, 7.25, .06), (3.22, 7.42, .045)): g.cyl(r, r, 52, (x, -8, z), K['steel'] if r > .1 else K['rub'], .001, (90, 0, 0), 20)
    for y in np.arange(16, -32, -6.5):
        for x, z in ((-3.45, 7.0), (3.45, 7.1)): g.box((.7, .07, .07), (x, y, z), K['black'], .006).box((.07, .07, 1.3), (x-.25*np.sign(x)*-1, y, z+.6), K['black'], .006)
    # slack cables
    for i in range(16):
        y = RN.uniform(-24, 13); z = RN.uniform(5.2, 9.6); s = RN.uniform(.5, 1.7); y2 = y+RN.uniform(-3, 3); g.tube([(-4.05, y, z), (-2, y*.75+y2*.25, z-s*.75), (0, (y+y2)/2, z-s), (2, y*.25+y2*.75, z-s*.75), (4.05, y2, z+RN.uniform(-.5, .5))], RN.choice([.012, .018, .028]), K['rub'], 8, 8)
    # catwalk on the left, second level: the sniper's perch
    for y0, y1 in ((-20, -11.5),):
        g.box((1.5, y1-y0, .07), (-4.05-.1, (y0+y1)/2, 5.15), K['grate'], .004)
        for y in np.arange(y0, y1+.1, 1.7):
            for z in (5.7, 6.2): pass
            beam(g, (-3.36, y, 5.15), (-3.36, y, 6.2), .045, K['yellow']); beam(g, (-3.4, y, 5.1), (-4.9, y, 4.3), .06, K['black'])
        for z in (5.7, 6.2): beam(g, (-3.36, y0, z), (-3.36, y1, z), .045, K['yellow'])
    g.obj()
    # ambush cover
    B = 'concrete_road_barrier_LOD1'
    for x, y, r in ((-2.2, -1.9, 4), (-.75, -11.3, -6), (3.2, .9, 82), (-3.4, 6.2, 88), (-3.4, 7.9, 92)): prop('concrete_road_barrier', [B], (x, y, 0), r)
    wc = ['wooden_military_crate', 'wooden_military_crate_lid']
    for x, y, z, r in ((2.35, -10.4, 0, 8), (2.3, -10.45, .43, 3), (3.35, -9.4, 0, 75), (-3.5, -5.3, 0, 92), (-3.45, -5.35, .43, 85), (3.4, 4.6, 0, 88)): prop('wooden_military_crate', wc[:1], (x, y, z), r)
    for x, y, r, l in ((1.35, -10.1, 10, 'Barrel_01'), (3.45, -7.9, 60, 'Barrel_02'), (3.0, -7.4, 200, 'barrel_03'), (3.55, -7.0, 20, 'Barrel_01'), (-3.55, -7.5, 90, 'Barrel_01'), (-3.5, 3.1, 140, 'barrel_03'), (-3.0, 3.5, 30, 'Barrel_02'), (3.5, 7.5, 0, 'barrel_03'), (3.0, 7.9, 40, 'Barrel_01'), (-3.4, -13., 0, 'Barrel_02')): prop(l, [l], (x, y, 0), r)
    for x, y, z, r in ((3.45, 5.7, 0, 10), (3.4, 5.75, .27, -14), (3.5, 6.2, 0, 60), (-3.5, 1.9, 0, 12), (-3.45, 1.95, .27, 25)): prop('plastic_crate_01', ['plastic_crate_01'], (x, y, z), r)
    for x, y, r in ((-3.45, .9, 20), (-3.0, 1.25, 120), (3.4, -4.9, 70), (3.5, 10., 0)): prop('trashbag', ['trashbag'], (x, y, 0), r)
    prop('portable_generator', ['portable_generator'], (3.4, -5.9, 0), 85); prop('hand_truck', ['hand_truck'], (-3.55, -8.9, 0), 80); prop('utility_box_01', ['utility_box_01_box_low'], (3.7, 2.6, 0), -90); prop('metal_trash_can', ['metal_trash_can_rust', 'metal_trash_can_rust_lid'][:1], (-3.5, 4.4, 0), 40)
    for y, z, sx in ((-3.6, 3.7, -1), (4.4, 3.8, 1), (-9.5, 3.6, 1), (6.8, 6.3, -1)): prop('exterior_aircon_unit', ['exterior_aircon_unit_rusted'], (sx*3.8, y, z), 90 if sx < 0 else -90)
    prop('security_camera_01', ['security_camera_01'], (3.85, -1.0, 4.4), -110)
    # hanging sodium lamps
    for x, y, z in ((.9, 5.4, 7.2), (-.9, -4.1, 7.3), (.8, -12.6, 7.7), (-.7, -21, 7.4)):
        prop('hanging_industrial_lamp', ['hanging_industrial_lamp'], (x, y, z), 0, 1.7); p = Part('bulb'); p.cyl(.2, .2, .02, (x, y, z-2.2), K['sodium'], 0); p.cyl(.012, .012, 3.4, (x, y, z+1.7), K['rub'], 0, seg=8); p.obj()
        lamp(f'sodium {y}', 'SPOT', (x, y, z-2.25), (x, y, 0), srgb('#ff9a42'), 1500, .16, 128, .5)
    # the big winch container over the kill zone
    prop('overhead_crane', ['overhead_crane', 'overhead_crane_winch'], (0, -14.2, 11.6), 0)
    # Ledgerline board, right wall
    s = Part('ad frame'); X = M.Translation((3.93, -2.6, 2.55)) @ M.Rotation(math.radians(-90), 4, 'Z')
    s.box((3.5, .16, 2.05), (0, .06, 0), K['black'], .02).box((3.5, .3, .06), (0, -.03, 1.05), K['steel'], .01)
    for x in (-1.5, 1.5): s.box((.12, .1, 1.5), (x, .0, -1.7), K['steel'], .01)
    s.box((3.3, .02, .03), (0, -.05, -.975), K['teal'], 0); s.obj(X)
    q = bpy.data.meshes.new('ad'); q.from_pydata([(-1.65, -.03, -.93), (1.65, -.03, -.93), (1.65, -.03, .93), (-1.65, -.03, .93)], [], [(0, 1, 2, 3)]); uv = q.uv_layers.new(); 
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    o = link(bpy.data.objects.new('ad', q)); o.matrix_world = X; q.materials.append(screen('ad clean', AD+'ad_31.png', 1.5)); screen('ad holed 31', AD+'ad_31_holes.png', 1.5); screen('ad holed 32', AD+'ad_32_holes.png', 1.5)
    lamp('ad light', 'AREA', (3.8, -2.6, 2.5), (0, -2.6, 1.2), srgb('#bfe6ea'), 45, 3.2, sy=1.7)
    # noodle stall in the gap, right
    LM = mat('paper lantern'); n = NT(LM); z_ = n('SeparateXYZ', {0: n('TexCoord').outputs['Object']}).outputs[2]; fw = n('LayerWeight', {'Blend': .35}).outputs['Facing']; hot = n.math('MULTIPLY', n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', z_, 1.9)), 0, .17, 1., .22), n.math('SUBTRACT', 1.05, fw))
    n('OutputMaterial', {0: n('Emission', {0: n.mix(hot, (.75, .05, .015), (1., .42, .12)), 1: n.math('MULTIPLY_ADD', hot, 3.2, .25)})}); LM.cycles.emission_sampling = 'NONE'
    s = Part('stall'); s.box((.1, 2.9, .95), (3.75, 2.5+0, .48), K['shut'], .02) if False else None
    s.box((1.9, 5.6, .06), (5.0, 2.5, 2.52), K['black'], .01).box((.06, 5.6, 2.55), (6.1, 2.5, 1.27), K['shut'], 0).box((.7, 3.4, .06), (4.1, 3.9, 1.02), K['steel'], .01).box((.06, 3.4, 1.0), (3.85, 3.9, .5), K['shut'], .01)
    t = bmesh.new(); v = [t.verts.new(c) for c in ((4.1, .1, 2.6), (4.1, 5.3, 2.6), (2.95, 5.3, 2.18), (2.95, .1, 2.18))]; t.faces.new(v); s.add(t, pbr('awning', 'terry_cloth', 1.2, srgb('#a32a1a'), coords='Object'), M.Identity(4))
    for y in np.arange(.5, 5.2, .78): s.lathe([(.05, .17)]+[(.05+.1*math.sin(a)**.7+.004*math.cos(a*34), .16*math.cos(a)) for a in np.linspace(.12, 3.02, 34)]+[(.05, -.17)], (3.0, y, 1.93), LM, seg=28).cyl(.056, .056, .03, (3., y, 2.1), K['black'], .004).cyl(.056, .056, .03, (3., y, 1.765), K['black'], .004)
    for i in range(14): s.cyl(.05, .04, .1, (5.9, 1.+i*.23, 1.35+.4*(i % 3)), K['bed'], .004, seg=16)
    s.box((.3, 4., .03), (5.9, 2.6, 1.28), K['steel'], .004).box((.3, 4., .03), (5.9, 2.6, 1.68), K['steel'], .004).box((.05, 3.2, .05), (5.4, 2.8, 2.45), K['window'], 0); s.obj()
    lamp('stall', 'AREA', (4.9, 2.7, 2.4), (3.2, 2.7, .6), srgb('#ffb468'), 95, 1.2, sy=3.6); text('NOODLES', (3.86, 2.7, 2.98), (90, 0, -90), .42, K['pink'])
    # coffin hostel, left
    s = Part('hostel')
    for i in range(4):
        for j in range(2):
            y = 11.3-i*1.42; z = .72+j*1.22; s.box((.2, 1.3, 1.1), (-4.0, y, z), K['bed'], .1).box((.05, .96, .76), (-3.9, y, z), K['black'], .02).box((.03, .84, .64), (-3.875, y, z), K['window'] if (i*3+j) % 4 else K['black'], .02).box((.02, .3, .02), (-3.88, y, z+.46), K['teal'], 0)
    s.box((2.4, 6., 2.6), (-5.35, 9.2, 1.3), K['black'], .02); s.obj(); text('BEDS', (-3.86, 9.2, 3.35), (90, 0, 90), .55, K['blue']); lamp('hostel', 'AREA', (-3.7, 9.2, 1.4), (0, 9.2, 1), srgb('#ffd29a'), 35, 5, sy=2)
    # berth marks painted on the steel
    pm = mat('stencil'); n = NT(pm); ob = n('TexCoord').outputs['Object']; n('OutputMaterial', {0: n('MixShader', {0: n.ramp(n.noise(ob, 9, 8, .75), .4, .5), 1: n('BsdfTransparent'), 2: n('BsdfPrincipled', {'Base Color': (.55, .5, .42, 1), 'Roughness': .6})})})
    text('LD-09', (-3.955, -8.6, 1.5), (90, 0, 90), 1.1, pm, 0); text('BERTH 31', (3.955, -13.4, 4.0), (90, 0, -90), .8, pm, 0); text('KEEP CLEAR', (3.955, 9, 3.9), (90, 0, -90), .5, pm, 0)
    # berthed hauler closing the far end (-y)
    h = Part('hauler'); hm = K['hull']; h.box((22, 14, 9), (1, -44, 8.5), hm, .8, taper=(.8, .9)).box((11, 9, 5), (0, -38.5, 6.2), hm, .6, taper=(.7, .7)).box((26, 10, 3), (0, -46, 3.4), K['black'], .4)
    for i in range(70): h.box((RN.uniform(.4, 2.4), RN.uniform(.3, .8), RN.uniform(.3, 1.6)), (RN.uniform(-9, 9), -37.2+RN.uniform(-.2, .3), RN.uniform(3.8, 11.)), RN.choice([hm, K['black'], K['steel']]), .03)
    for x in (-5.4, 5.4): h.lathe([(1.1, 0), (1.5, 1.1), (1.75, 2.2), (1.65, 2.25), (1.4, 1.1), (.9, .2), (.01, .2)], (x, -36.6, 3.6), K['steel'], (90, 0, 0)).lathe([(.95, .32), (.01, .32)], (x, -36.6, 3.6), K['warm'], (90, 0, 0))
    for i in range(11): h.box((.55, .06, .2), (-3.+i*.6, -33.95, 7.7), K['window'], .0)
    for x, z, k in ((-9.5, 12, 'red'), (9.5, 12, 'red'), (0, 9.4, 'red')): h.cyl(.14, .14, .2, (x, -36.4, z), K[k], 0)
    for x in (-3., 3.): h.cyl(.28, .28, .1, (x, -33.8, 4.6), K['cold'], 0, (90, 0, 0))
    h.obj()
    # near end (+y): a bay door half open on cold floodlight
    d = Part('bay'); d.box((30, .6, 20), (0, 27, 17.5), K['conc'], 0)
    for i in range(12): d.box((14, .3, .5), (0, 26.6, 7.8+i*.52), K['shut'], .06)
    for x in (-7.4, 7.4): d.box((1.4, 1.2, 9), (x, 26.6, 4.5), K['yellow'], .05)
    for x in (-4.6, -1.6, 1.6, 4.6): d.box((1.6, .1, .5), (x, 30, 6.4), K['cold'], 0)
    d.obj()
    lamp('bay flood', 'SPOT', (0, 33, 7.8), (0, -4, .5), srgb('#8fc4ff'), 13000, .7, 50, .5); lamp('hauler flood L', 'SPOT', (-3, -33.6, 4.6), (-1, 4, .6), srgb('#cfe4ff'), 3000, .25, 42, .6); lamp('hauler flood R', 'SPOT', (3, -33.6, 4.6), (1.5, 4, .6), srgb('#cfe4ff'), 3000, .25, 42, .6)
    lamp('sky fill', 'AREA', (0, -6, 16), (0, -6, 0), srgb('#4d7a94'), 900, 9, sy=44)
    # haze
    v = Part('haze'); vm = mat('haze'); n = NT(vm); vs = n('VolumeScatter', {'Color': (.86, .93, 1, 1), 'Density': .017, 'Anisotropy': .45}); n('OutputMaterial', {1: vs}); v.box((40, 90, 24), (0, -8, 11.9), vm, 0); v.obj()
    world((.006, .011, .018), 1.); return K
if __name__ == '__main__':
    reset(); build(); 
    for o in bpy.data.objects: o['set'] = 1
    bpy.ops.file.make_paths_absolute(); bpy.ops.wm.save_as_mainfile(filepath=SP+'/build/set.blend', compress=True); print('OBJ', len(bpy.data.objects), 'tris', sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'))
