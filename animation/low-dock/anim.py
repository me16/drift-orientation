"""Pose layer: mocap clips retargeted to a character, then edited in world space (aim, IK, look-at, fingers) and keyed."""
from common import *
from mocap import Bvh
import numpy as np
MAP = dict(pelvis='Hips', spine_01='LowerBack', spine_02='Spine', spine_03='Spine1', neck_01='Neck', head='Head')
for a, b in (('l', 'Left'), ('r', 'Right')): MAP.update({'clavicle_'+a: b+'Shoulder', 'upperarm_'+a: b+'Arm', 'lowerarm_'+a: b+'ForeArm', 'hand_'+a: b+'Hand', 'thigh_'+a: b+'UpLeg', 'calf_'+a: b+'Leg', 'foot_'+a: b+'Foot', 'ball_'+a: b+'ToeBase'})
ALIGN = {'upperarm_': 'ForeArm', 'lowerarm_': 'Hand', 'thigh_': 'Leg', 'calf_': 'Foot'}       # limbs: line up bone directions between the two rest poses
def m3(a): return M([list(map(float, r)) for r in a])
def smooth(t): t = max(0., min(1., t)); return t*t*(3-2*t)
class Ch:
    """one character in one shot"""
    def __init__(s, rig):
        s.r = rig; s.b = {b.name: b for b in rig.data.bones}; s.order = [b.name for b in rig.data.bones]; s.W = rig.matrix_world.copy()
        s.rest = {n: b.matrix_local.to_3x3() for n, b in s.b.items()}; s.hd = {n: b.head_local.copy() for n, b in s.b.items()}; s.len = {n: b.length for n, b in s.b.items()}
        s.rel = {n: (b.parent.matrix_local.inverted() @ b.head_local if b.parent else b.head_local.copy()) for n, b in s.b.items()}
        s.leg = (s.hd['calf_l']-s.hd['thigh_l']).length+(s.hd['foot_l']-s.hd['calf_l']).length; s.ank = s.hd['foot_l'].z-(.119 if s.hd['foot_l'].z > .15 else 0); s.F = {}; s.q = {}
        for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
    def child(s, n): return {'upperarm': 'lowerarm', 'lowerarm': 'hand', 'thigh': 'calf', 'calf': 'foot'}[n[:-2]]+n[-2:]
    def clip(s, name, a, frames, t0, pos=(0, 0, 0), yaw=0., speed=1., inplace=False, face=None, hold=True):
        """pose shot frames [t0, t0+frames) from mocap frame a; the actor's first heading is turned to `yaw` (0 faces -y) and starts at pos"""
        B = Bvh(name); I = B.ix; k = s.leg/B.leg; f0 = B.R[a, I['Hips']] @ np.array([0, -1., 0]); y0 = math.atan2(f0[0], -f0[1]) if face is None else face; T = M.Rotation(yaw-y0, 3, 'Z'); p0 = V(B.P[a, 0])
        AL = {}
        for n, src in MAP.items():
            c = next((v for kk, v in ALIGN.items() if n.startswith(kk)), None)
            if c: side = 'Left' if n.endswith('_l') else 'Right'; ds = V(B.P0[I[side+c]]-B.P0[I[src]]).normalized(); dt = (s.hd[s.child(n)]-s.hd[n]).normalized(); AL[n] = dt.rotation_difference(ds).to_matrix()
            elif n.startswith('hand'): AL[n] = AL['lowerarm'+n[-2:]]
            else: AL[n] = M.Identity(3)
        for i in range(frames):
            g = a+i*5*speed; g = min(max(g, 1), B.F-1.001); g0 = int(g); u = g-g0; P = {}
            for n, src in MAP.items():
                q = m3(B.R[g0, I[src]]).to_quaternion().slerp(m3(B.R[g0+1, I[src]]).to_quaternion(), u); P[n] = T @ q.to_matrix() @ AL[n] @ s.rest[n]
            rp = V(B.P[g0, 0]*(1-u)+B.P[g0+1, 0]*u); d = T @ (rp-p0)*k
            if inplace: d.x = d.y = 0
            root = V(pos)+V((d.x, d.y, 0)); root.z = pos[2]+(rp.z-B.floor)*k+s.ank
            s.F[t0+i] = dict(R=P, root=root, W={})
        return s
    def fk(s, f):
        """world head position of every bone"""
        F = s.F[f]; R = F['R']; H = {}; A = {}
        for n in s.order:
            b = s.b[n]; p = b.parent
            if n == 'pelvis': H[n] = F['root'].copy()
            elif n == 'Root': A[n] = s.rest[n]; H[n] = V((0, 0, 0)); continue
            else: H[n] = H[p.name]+A[p.name] @ s.rel[n]
            A[n] = R[n] if n in R else A[p.name] @ (s.rest[p.name].inverted() @ s.rest[n]) @ F['W'].get(n, M.Identity(3))
        F['H'], F['A'] = H, A; return H, A
    def turn(s, f, names, axis, deg):
        """extra world-space rotation on a bone and everything that hangs off it"""
        q = M.Rotation(math.radians(deg), 3, V(axis)); R = s.F[f]['R']
        for n in R:
            b = s.b[n]
            while b is not None:
                if b.name == names: R[n] = q @ R[n]; break
                b = b.parent
    def twistto(s, f, tgt, w=1., share=(('spine_01', .3), ('spine_02', .35), ('spine_03', .35)), offs=0.):
        """yaw the torso so the chest faces a point"""
        H, A = s.fk(f); fw = A['spine_03'] @ s.rest['spine_03'].inverted() @ V((0, -1, 0)); d = V(tgt)-H['spine_03']; a = math.atan2(d.y, d.x)-math.atan2(fw.y, fw.x)+math.radians(offs); a = (a+math.pi) % (2*math.pi)-math.pi
        for n, k in share: s.turn(f, n, (0, 0, 1), math.degrees(a)*k*w)
    def look(s, f, tgt, w=1., lim=65):
        H, A = s.fk(f); e = H['head']+A['head'] @ s.rest['head'].inverted() @ V((0, -.08, .1)); fw = (A['head'] @ s.rest['head'].inverted() @ V((0, -1, 0))).normalized(); d = (V(tgt)-e).normalized(); q = fw.rotation_difference(d); ax, an = q.to_axis_angle(); an = max(-math.radians(lim), min(math.radians(lim), an))*w
        for n, k in (('neck_01', .4), ('head', .6)): s.turn(f, n, ax, math.degrees(an*k))
    def aimbone(s, f, n, d, twist=None):
        """point a limb bone along d; twist = world direction the bone's own rest-up side should face"""
        c = s.child(n) if n[:-2] in ('upperarm', 'lowerarm', 'thigh', 'calf') else None; R = s.F[f]['R']; v = (s.hd[c]-s.hd[n]).normalized() if c else (s.rest[n] @ V((0, 1, 0))); cur = R[n] @ s.rest[n].inverted() @ v; q = cur.rotation_difference(V(d).normalized()).to_matrix(); R[n] = q @ R[n]
    def ik(s, f, sd, tgt, pole, w=1., limb='arm'):
        a, b, c = (('upperarm_', 'lowerarm_', 'hand_') if limb == 'arm' else ('thigh_', 'calf_', 'foot_')); a, b, c = a+sd, b+sd, c+sd; H, A = s.fk(f); S0 = H[a]; T = H[c].lerp(V(tgt), w); d = T-S0; l1, l2 = (s.hd[b]-s.hd[a]).length, (s.hd[c]-s.hd[b]).length; L = max(abs(l1-l2)+.01, min(d.length, (l1+l2)*.9985)); d.normalize()
        x = (l1*l1-l2*l2+L*L)/(2*L); p = V(pole)-d*V(pole).dot(d); cp = H[b]-S0; cp -= d*cp.dot(d); p = (p.normalized()*w+(cp.normalized() if cp.length > 1e-4 else p.normalized())*(1-w)).normalized(); e = S0+d*x+p*math.sqrt(max(l1*l1-x*x, 0)); hk = s.F[f]['R'][c].copy()
        s.aimbone(f, a, e-S0); s.aimbone(f, b, S0+d*L-e); s.F[f]['R'][c] = hk if limb != 'arm' else s.F[f]['R'][b] @ s.rest[b].inverted() @ s.rest[c]
    def hand(s, f, sd, fwd, up):
        """orient a hand: fwd = where the knuckles point, up = the back of the hand"""
        n = 'hand_'+sd; z = V(fwd).normalized(); rf = (s.hd['middle_01_'+sd]-s.hd[n]).normalized(); th = (s.hd['index_01_'+sd]-s.hd['pinky_01_'+sd]).normalized(); ru = rf.cross(th) if sd == 'l' else th.cross(rf); ru.normalize()
        def fr(a, b): b = (b-a*a.dot(b)).normalized(); return M((a, b, a.cross(b))).transposed()
        s.F[f]['R'][n] = fr(z, V(up)) @ fr(rf, ru).inverted() @ s.rest[n]
    def fingers(s, f, sd, curl, thumb=.5, spread=0.):
        W = s.F[f]['W']; cs = curl if isinstance(curl, (list, tuple)) else [curl]*4
        for fn, c in zip(('index', 'middle', 'ring', 'pinky'), cs):
            for j, deg in (('01', 72), ('02', 88), ('03', 62)):
                n = f'{fn}_{j}_{sd}'
                if n in s.b: W[n] = s.curlaxis(n, sd, deg*c)
        for j, deg in (('01', 18), ('02', 40), ('03', 45)):
            n = f'thumb_{j}_{sd}'
            if n in s.b: W[n] = s.curlaxis(n, sd, deg*thumb, True)
    def curlaxis(s, n, sd, deg, th=False):
        ax = (s.hd['index_01_'+sd]-s.hd['pinky_01_'+sd]).normalized(); fw = (s.hd['middle_01_'+sd]-s.hd['hand_'+sd]).normalized(); palm = (ax.cross(fw) if sd == 'l' else fw.cross(ax)).normalized()
        if th: ax = fw if sd == 'r' else -fw; ax = -ax
        else:
            # rotate from the finger direction toward the palm
            ax = fw.cross(palm)
        return M.Rotation(math.radians(deg), 3, s.rest[n].inverted() @ ax)
    def blend(s, f, G, t):
        """mix pose f toward the stored pose dict G"""
        F = s.F[f]
        for n in F['R']: F['R'][n] = F['R'][n].to_quaternion().slerp(G['R'][n].to_quaternion(), t).to_matrix()
        F['root'] = F['root'].lerp(G['root'], t)
    def key(s):
        s.r.matrix_world = M.Identity(4); pb = s.r.pose.bones; last = {}
        for f in sorted(s.F):
            H, A = s.fk(f)
            for n in s.order:
                b = s.b[n]; p = b.parent
                if n == 'Root': continue
                rp = s.rest[p.name].inverted() @ s.rest[n]; q = ((A[p.name] @ rp).inverted() @ A[n]).to_quaternion()
                if n in last and last[n].dot(q) < 0: q.negate()
                last[n] = q; x = pb[n]; x.rotation_quaternion = q; x.keyframe_insert('rotation_quaternion', frame=f)
            x = pb['pelvis']; par = s.rest['Root'] if 'Root' in s.rest else M.Identity(3); x.location = s.rest['pelvis'].inverted() @ (s.F[f]['root']-s.hd['pelvis']); x.keyframe_insert('location', frame=f)
            for n, rel in s.q.items(): pass
def load(who, name=None):
    """append a character library; returns (rig, objects)"""
    with bpy.data.libraries.load(f'{SP}/build/{who}.blend') as (a, c): c.objects = a.objects
    co = bpy.data.collections.new(name or who); bpy.context.scene.collection.children.link(co); O = [o for o in c.objects if o]
    for o in O: co.objects.link(o)
    return next(o for o in O if o.type == 'ARMATURE'), {o.name.split('.')[0] if not o.name.startswith('Human.') else o.name.split('.')[1]: o for o in O}
def gunhold(c, f, gun, tgt, recoil=0., low=0., cheek=1.):
    """shoulder the carbine at a target: place the gun from the right shoulder, then bring both hands to it"""
    c.twistto(f, tgt, 1., offs=-28); H, A = c.fk(f); sh = H['upperarm_r'].lerp(H['spine_03'], .22); fw = (V(tgt)-(sh+V((0, 0, .06)))); fw.normalize(); side = fw.cross(V((0, 0, 1))).normalized(); up = side.cross(fw)
    fw = (fw-up*low*1.1).normalized(); up = side.cross(fw); org = sh+fw*(.255-.045*recoil)+up*(.0-.05*low+.008*recoil)-side*.045; m = M((-side, up, fw)).transposed().to_4x4(); m.translation = org; gun.matrix_world = m; gun.keyframe_insert('location', frame=f)
    if gun.rotation_mode != 'QUATERNION': gun.rotation_mode = 'QUATERNION'
    gun.rotation_quaternion = m.to_quaternion(); gun.keyframe_insert('rotation_quaternion', frame=f); gun.keyframe_insert('location', frame=f)
    g = lambda x, y, z: m @ V((x, y, z)); c.ik(f, 'r', g(-.005, -.005, -.075), -up*.9+side*.5-fw*.1); c.hand(f, 'r', fw*.75-up*.65, side); c.fingers(f, 'r', [.45, .95, .95, .95], .7)
    c.ik(f, 'l', g(.0, .012, .205), -up*1.-side*.45); c.hand(f, 'l', fw*.72+side*.62+up*.25, -up); c.fingers(f, 'l', [.75, .8, .8, .8], .5); c.look(f, g(0, .15, 6), cheek); return m
