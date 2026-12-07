"""build.py: Why Your Arm Bruises After a Blood Test (7 Dec 2026). Our own beats on the sky-blue stage:
a man holding out his arm for a blood test (set P), a cut-away block of skin with a blue vein, the needle, the hole,
the leak, the clot and the cotton pad (set K), and a real-scale forearm patch where the bruise turns purple, green and
yellow (set L)."""
import bpy, os, sys, math, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.environ.get('REALCAST_ENGINE', os.path.expanduser('~/.claude/skills/realcast/blender')))
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.getcwd())
import rc, macro as mc, nails as nl

S = rc.Story('timeline.json'); F = S.f
sc = mc.daylight(S, samples=32)
FNT = nl.font()
man =  rc.Person('man', at=(0, 0, 0), outfit=['male_casualsuit04', 'shoes02'], shirt=(0.05, 0.10, 0.20))
# (materials must be made after the person: MPFB purges orphan materials)
WHITE = rc.mat('label', (1, 1, 1), emit=(1, 1, 1), emit_strength=1.6)
RED = nl.glow('red-glow', (1.0, 0.10, 0.06), 5.0)
GREEN = nl.glow('green-glow', (0.25, 1.0, 0.30), 5.0)
GOLD = nl.glow('gold-glow', (1.0, 0.80, 0.20), 5.0)
PURPLE = nl.glow('purple-glow', (0.70, 0.30, 1.0), 6.0)


def at(frame):
    sc.frame_set(frame); bpy.context.view_layer.update()


def vis(ob, a, b=None):
    for o in [ob] + list(ob.children_recursive):                          # an empty's children hide with it
        rc.show(o, 1, False); rc.show(o, a, True)
        if b: rc.show(o, b, False)


def lab(text, p, size, a, b, face, m=None, name=None, up=(0, 0, 1)):
    return nl.label(text, tuple(p), size, m or WHITE, a, b, name or ('lab-' + text[:12]), face=tuple(face), font=FNT, up=up)


def face_arrow(ar_, cam):
    """rc.arrow lies in the XZ plane facing -Y: turn it about the world Z axis so it faces cam"""
    d = Vector(cam) - ar_.location; d.z = 0
    ang = math.atan2(d.x, -d.y)
    ar_.rotation_euler = (ar_.rotation_euler.x, ar_.rotation_euler.y, ang)


def cyl(name, r, length, m, at_=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=length, location=at_); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o


STEEL = rc.mat('steel', (0.85, 0.86, 0.88), rough=0.16, metal=1.0)

# ================================================================ set P: the man and his arm ==========================
TW = -70                                                                  # forearm twist that turns his palm up
OUT = {'upperarm01.R': (90, 0, -135), 'lowerarm01.R': (5, TW, 0)}
BENT = {'upperarm01.R': (90, 0, -135), 'lowerarm01.R': (128, TW, 0)}
REST = rc.merge('relaxed', OUT, rc.fingers('R', .25, thumb=.2), rc.fingers('L', .3))
man.pose(1, REST, ease=0)
man.face(1, {'browInnerUp': .25})
R = man.rig; PB = R.pose.bones
at(1)
EL = R.matrix_world @ PB['lowerarm01.R'].head; WR = R.matrix_world @ PB['wrist.R'].head
FA = (WR - EL).normalized()
dg = bpy.context.evaluated_depsgraph_get()
hit, Q, nrm, *_ = sc.ray_cast(dg, EL + FA * 0.03 + Vector((0, 0, 0.3)), Vector((0, 0, -1)))
if not hit: Q = EL + FA * 0.03 + Vector((0, 0, 0.035))
print('ELBOW', tuple(EL), 'INNER', tuple(Q))
UP = Vector((0, 0, 1))
ND = (-FA * math.cos(math.radians(22)) - UP * math.sin(math.radians(22))).normalized()   # needle runs up the arm, 22 degrees in
# the syringe: steel needle, green hub, clear barrel, white plunger
syr = bpy.data.objects.new('syringe', None); sc.collection.objects.link(syr)
CLEAR = rc.mat('barrel', (0.92, 0.95, 1.0), rough=0.05, alpha=0.35)
HUB = rc.mat('hub', (0.10, 0.65, 0.35), rough=0.3)
DARKR = rc.mat('blood-in', (0.35, 0.0, 0.01), rough=0.2)
parts = [cyl('needle', 0.0005, 0.034, STEEL, (0, 0, 0.017), 16), cyl('hub', 0.0025, 0.010, HUB, (0, 0, 0.039), 24),
         cyl('barrel', 0.0062, 0.060, CLEAR, (0, 0, 0.074)), cyl('blood-in', 0.0055, 0.030, DARKR, (0, 0, 0.060)),
         cyl('plunger', 0.0012, 0.040, rc.mat('plunger', (0.95, 0.95, 0.95), rough=0.4), (0, 0, 0.115), 16),
         cyl('thumb', 0.0060, 0.003, rc.mat('plunger', (0.95, 0.95, 0.95)), (0, 0, 0.135))]
for p in parts: p.parent = syr
syr.rotation_mode = 'QUATERNION'; syr.rotation_quaternion = (-ND).to_track_quat('Z', 'Y')
INS = Q + ND * 0.006                                                      # 6 mm in
syr.location = INS - ND * 0.0
for fr, d in ((1, 0.0), (F('1:test') - 2, 0.0), (F('2:start') - 4, 0.0)):
    syr.location = INS - ND * d; syr.keyframe_insert('location', frame=fr)
vis(syr, 1, F('2:start'))
# the cotton ball he folds into his elbow
COT = rc.mat('cotton', (0.96, 0.96, 0.94), rough=0.95, sss=0.3)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=0.016, location=Q + UP * 0.008); cot = bpy.context.object; cot.name = 'cotton'
cot.scale = (1.15, 1.0, 0.8); cot.data.materials.append(COT); bpy.ops.object.shade_smooth()
dm = cot.modifiers.new('fluff', 'DISPLACE'); tx = bpy.data.textures.new('fluff', 'CLOUDS'); tx.noise_scale = 0.006; dm.texture = tx; dm.strength = 0.004
mw = cot.matrix_world.copy(); cot.parent = R; cot.parent_type = 'BONE'; cot.parent_bone = 'lowerarm01.R'; bpy.context.view_layer.update(); cot.matrix_world = mw
vis(cot, F('4:cotton') - 6, F('5:start'))
# part 4: he bends his arm over the cotton; part 5: straight again
man.pose(F('4:bend') - 4, REST, ease=4)
man.pose(F('4:bend') + 10, rc.merge(BENT, rc.fingers('R', .55, thumb=.4)), ease=8)
man.pose(F('4:cotton') + 40, rc.merge(BENT, rc.fingers('R', .55, thumb=.4)), ease=8)
man.pose(F('5:start') - 2, REST, ease=1)
man.face(F('4:bend'), {'browInnerUp': .1, 'mouthPressLeft': .3, 'mouthPressRight': .3})
# part 5: a cotton pad pressed flat on the straight arm, with a big glowing arrow
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.017, depth=0.006, location=Q + UP * 0.004); pad = bpy.context.object; pad.name = 'pad-arm'
pad.data.materials.append(COT); bpy.ops.object.shade_smooth()
pad.rotation_mode = 'QUATERNION'; pad.rotation_quaternion = UP.to_track_quat('Z', 'Y')
vis(pad, F('5:keep'), F('6:start'))
CAMP5 = Q + Vector((-0.42, -0.30, 0.16))
arP = rc.arrow(Q + UP * 0.075, Q, length=0.09, width=0.045, col=(0.25, 1.0, 0.35), glow=4.0); face_arrow(arP, CAMP5)
arP.data.materials[0] = nl.glow('arrow-green', (0.25, 1.0, 0.35), 4.0)
vis(arP, F('5:press') - 14, F('6:start')); rc.pulse(arP, F('5:press') - 14, F('6:start'), Q, amount=0.012)
lab('STRAIGHT', Q + Vector((-0.05, 0.02, 0.13)), 0.024, F('5:straight'), F('6:start'), CAMP5, m=GREEN, name='lab-straight')
CAMP4 = Q + Vector((-0.40, -0.34, 0.20))
lab('BENT', EL + Vector((-0.03, -0.07, 0.11)), 0.030, F('4:bend') + 6, F('4:but'), CAMP4, m=RED, name='lab-bent')

# ================================================================ set K: the cut-away skin, the vein and the needle ===
K = Vector((20.0, 0.0, 0.0))
sk = rc.Skin(thick=0.21, at=tuple(K), tone=(0.84, 0.42, 0.30), hairs=40)
bpy.ops.object.light_add(type='AREA', location=K + Vector((0.1, -0.9, 0.25))); l2 = bpy.context.object; l2.data.energy = 14; l2.data.size = 1.2; rc._aim(l2, K + Vector((0, 0, -0.08)))
VZ, VR = -0.152, 0.034                                                    # the vein: depth of its axis, radius
VEIN = rc.mat('vein', (0.04, 0.14, 0.85), rough=0.22, alpha=0.62)
vb = VEIN.node_tree.nodes['Principled BSDF']
if 'Coat Weight' in vb.inputs: vb.inputs['Coat Weight'].default_value = 0.6
vein = cyl('vein', VR, 0.62, VEIN, K + Vector((0, 0.0, VZ)), 64); vein.rotation_euler = (0, math.radians(90), 0)
for o in list(sk.fat.objects):                                            # clear the fat out of the vein's way
    if (Vector((0, o.location.y - K.y, o.location.z - K.z - VZ))).length < VR + 0.016: bpy.data.objects.remove(o)
for o in list(bpy.data.objects):
    if o.name.startswith('vessel') and o.type == 'CURVE': bpy.data.objects.remove(o)
ANG = math.radians(30); D = Vector((math.cos(ANG), 0, -math.sin(ANG)))
NY = -0.012                                                               # the needle runs just in front of the cut face
E = K + Vector((-0.20, NY, 0.0))                                          # where it enters the skin


def s_at_z(z): return (0.0 - z) / math.sin(ANG)


s_top = s_at_z(VZ + math.sqrt(VR * VR - NY * NY)) ; s_bot = s_at_z(VZ - math.sqrt(VR * VR - NY * NY)); s_mid = s_at_z(VZ)
HOLE1 = E + D * s_top; HOLE2 = E + D * s_bot
print('HOLES', tuple(HOLE1), tuple(HOLE2))


def needle(name):
    rig = bpy.data.objects.new(name, None); sc.collection.objects.link(rig)
    sh = cyl(name + '-shaft', 0.0068, 0.60, STEEL, (0, 0, 0.30 + 0.022), 32); sh.parent = rig
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.0068, radius2=0.0004, depth=0.022, location=(0, 0, 0.011)); tip = bpy.context.object
    tip.rotation_euler = (math.pi, 0, 0); tip.data.materials.append(STEEL); bpy.ops.object.shade_smooth(); tip.parent = rig; tip.name = name + '-tip'
    rig.rotation_mode = 'QUATERNION'; rig.rotation_quaternion = (-D).to_track_quat('Z', 'Y')
    return rig


def tip_at(rig, keys):
    for fr, s in keys:
        rig.location = E + D * s; rig.keyframe_insert('location', frame=fr)
    rc.smooth(rig)


nA = needle('needleA'); nB = needle('needleB')
OUTS = -0.25
tip_at(nA, [(1, OUTS), (F('2:needle') - 2, OUTS), (F('2:far'), s_mid), (F('2:back') - 4, s_mid + 0.02), (F('2:vein'), s_bot + 0.05)])
vis(nA, 1, F('2:but') - 3)
tip_at(nB, [(1, s_mid - 0.005), (F('3:comes') - 2, s_mid - 0.005), (F('3:out') + 6, OUTS - 0.2)])
vis(nB, F('2:but') - 3, F('3:out') + 8)


def hole(name, p, a, b=None, r=0.011):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * 0.28, location=p); t = bpy.context.object; t.name = name
    t.rotation_euler = (math.radians(90), 0, 0); t.data.materials.append(RED); t.visible_shadow = False
    t.location.y = K.y - 0.03
    vis(t, a, b); rc.pop(t, a); return t


def frame_at_s(keys, s):
    for (f0, s0), (f1, s1) in zip(keys, keys[1:]):
        if (s0 - s) * (s1 - s) <= 0 and s0 != s1: return int(f0 + (f1 - f0) * (s - s0) / (s1 - s0))
    return keys[-1][0]


kA = [(F('2:needle') - 2, OUTS), (F('2:far'), s_mid), (F('2:back') - 4, s_mid + 0.02), (F('2:vein'), s_bot + 0.05)]
h1 = hole('hole-top', HOLE1, frame_at_s(kA, s_top), F('4:but') - 3)
h2 = hole('hole-back', HOLE2, frame_at_s(kA, s_bot), F('2:but') - 3)
CAMK = K + Vector((0.0, -0.62, -0.06))
lab('BACK WALL', HOLE2 + Vector((0.11, -0.04, -0.045)), 0.026, F('2:back'), F('2:but') - 3, CAMK, m=RED, name='lab-back')
lab('TINY HOLE', HOLE1 + Vector((-0.09, -0.04, 0.055)), 0.026, F('2:tiny'), F('3:start'), CAMK, m=WHITE, name='lab-hole')
# part 3: blood pushes out through the hole, then a clot seals it
BLOOD = (0.72, 0.01, 0.02)
leak3 = rc.particles(HOLE1 + Vector((-0.03, -0.035, 0.04)), 70, F('3:blood') - 3, F('3:clot') - F('3:blood'), F('3:seals') + 18,
                     box=(0.07, 0.01, 0.07), size=(0.004, 0.009), col=BLOOD, drift=(-0.06, 0, 0.05), seed=11, glow=0.6)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1.0, location=HOLE1 + Vector((0, -0.024, 0.004))); clot = bpy.context.object; clot.name = 'clot'
clot.scale = (0.016, 0.012, 0.012); bpy.ops.object.shade_smooth()
dm = clot.modifiers.new('lumps', 'DISPLACE'); tx = bpy.data.textures.new('lumps', 'CLOUDS'); tx.noise_scale = 0.4; dm.texture = tx; dm.strength = 0.25
CLOT = rc.mat('clot', (0.95, 0.62, 0.10), rough=0.35, emit=(1.0, 0.55, 0.05), emit_strength=0.8); clot.data.materials.append(CLOT)
vis(clot, F('3:clot') - 2, F('4:start') + 1); rc.pop(clot, F('3:clot') - 2, dur=10)
lab('CLOT', HOLE1 + Vector((0.0, -0.04, 0.075)), 0.028, F('3:seals'), F('4:start'), CAMK, m=GOLD, name='lab-clot')
# part 4: cotton pad on the skin above, but off the hole; blood leaks into the tissue and spreads
SKIN_HOLE = E
TOPZ = K.z
PX4, PX5 = K.x + 0.21, K.x - 0.10                                        # the pad off the hole (bent arm), then on it
padK = cyl('pad-skin', 0.075, 0.03, COT, Vector((PX4, K.y + 0.03, TOPZ + 0.016)), 48)
dm = padK.modifiers.new('fluff', 'DISPLACE'); dm.texture = bpy.data.textures['fluff']; dm.strength = 0.006
vis(padK, F('4:but') - 3, F('6:start'))
padK.keyframe_insert('location', frame=F('5:press') - 7)
padK.location.x = PX5; padK.keyframe_insert('location', frame=F('5:press') - 6)
A4 = Vector((PX4, K.y - 0.06, TOPZ + 0.03))
arK = rc.arrow(A4 + Vector((0, 0, 0.10)), A4, length=0.10, width=0.05, col=(1.0, 0.25, 0.2), glow=3.5)
arK.data.materials[0] = nl.glow('arrow-red', (1.0, 0.22, 0.16), 3.5)
vis(arK, F('4:press') - 2, F('5:press') - 6); rc.pulse(arK, F('4:press'), F('5:start'), A4, amount=0.01)
A5 = Vector((PX5, K.y - 0.06, TOPZ + 0.03))
arK2 = rc.arrow(A5 + Vector((0, 0, 0.12)), A5, length=0.13, width=0.07, col=(0.25, 1.0, 0.35), glow=4.0)
arK2.data.materials[0] = nl.glow('arrow-green', (0.25, 1.0, 0.35), 4.0)
vis(arK2, F('5:press') - 6, F('6:start')); rc.pulse(arK2, F('5:press'), F('6:start'), A5, amount=0.014)
leak4 = rc.particles(HOLE1 + Vector((0.0, -0.035, 0.0)), 110, F('4:so') - 2, F('5:start') - F('4:so'), F('5:press') - 8,
                     box=(0.30, 0.01, 0.12), size=(0.005, 0.011), col=BLOOD, drift=(0.0, 0, 0.0), seed=12, glow=0.5)
BRUISE_IN = rc.mat('haematoma', (0.30, 0.0, 0.04), rough=0.4, alpha=0.75)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=HOLE1 + Vector((0.02, -0.02, 0.02))); hem = bpy.context.object; hem.name = 'haematoma'
hem.data.materials.append(BRUISE_IN); bpy.ops.object.shade_smooth(); hem.visible_shadow = False
for fr, s in ((1, (0, 0, 0)), (F('4:leaks') - 4, (0.0, 0.0, 0.0)), (F('4:it') + 8, (0.17, 0.02, 0.07)), (F('5:press') - 7, (0.19, 0.02, 0.08)), (F('5:press') - 6, (0, 0, 0))):
    hem.scale = s; hem.keyframe_insert('scale', frame=fr)
sk.ctl.location.x = HOLE1.x
sk.redden(1, 0); sk.redden(F('4:leaks'), 0); sk.redden(F('4:it') + 12, 0.7); sk.redden(F('5:press') - 7, 0.7); sk.redden(F('5:press') - 6, 0)
clot2 = clot.copy(); clot2.data = clot.data; clot2.animation_data_clear(); sc.collection.objects.link(clot2); clot2.name = 'clot2'
clot2.scale = (0.016, 0.012, 0.012); vis(clot2, F('5:spot'), F('6:start')); rc.pop(clot2, F('5:spot'), dur=10)
lab('SEALED', HOLE1 + Vector((-0.06, -0.05, 0.075)), 0.034, F('5:few'), F('6:start'), CAMK, m=GREEN, name='lab-sealed')
lab('LEAKS', HOLE1 + Vector((-0.02, -0.04, 0.085)), 0.028, F('4:leaks'), F('5:start'), CAMK, m=RED, name='lab-leaks')

# ================================================================ set L: the bruise on a real forearm ===============
LA = Vector((0.0, 30.0, 1.0))
arm = mc.Limb(S, at=tuple(LA), cut_len=0.0012, gap=0.0002, depth=0.0002, wave=0.0, tone='light', hairs=1800, name='forearm')
arm.ctl['red'].default_value = 0.35
m = arm.obj.data.materials[0]; nt = m.node_tree; N, L = nt.nodes, nt.links; b = N['Principled BSDF']
src = b.inputs['Base Color'].links[0].from_socket
tc = N.new('ShaderNodeTexCoord')
blob = N.new('ShaderNodeTexNoise'); blob.inputs['Scale'].default_value = 90; blob.inputs['Detail'].default_value = 4; L.new(tc.outputs['Object'], blob.inputs['Vector'])
sc_ = N.new('ShaderNodeMapping'); sc_.inputs['Scale'].default_value = (1 / 0.014, 1 / 0.019, 1 / 0.014); sc_.inputs['Location'].default_value = (-0.003 / 0.014, 0.004 / 0.019, 0)
L.new(tc.outputs['Object'], sc_.inputs[0])
ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(sc_.outputs[0], ln.inputs[0])
wob = N.new('ShaderNodeMath'); wob.operation = 'MULTIPLY_ADD'; wob.inputs[1].default_value = 0.55; L.new(blob.outputs['Fac'], wob.inputs[0]); L.new(ln.outputs['Value'], wob.inputs[2])
fall = N.new('ShaderNodeMapRange'); fall.inputs['From Min'].default_value = 1.35; fall.inputs['From Max'].default_value = 0.55; L.new(wob.outputs[0], fall.inputs['Value'])
amt = N.new('ShaderNodeValue'); amt.name = 'bruise-amount'; amt.outputs[0].default_value = 0.0
mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.use_clamp = True; L.new(fall.outputs[0], mul.inputs[0]); L.new(amt.outputs[0], mul.inputs[1])
bcol = N.new('ShaderNodeRGB'); bcol.name = 'bruise-colour'
mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; L.new(mul.outputs[0], mx.inputs['Factor']); L.new(src, mx.inputs['A']); L.new(bcol.outputs[0], mx.inputs['B'])
L.new(mx.outputs['Result'], b.inputs['Base Color'])
PURP, GRN, YEL, REDB = (0.36, 0.10, 0.42), (0.30, 0.72, 0.20), (1.0, 0.95, 0.42), (0.70, 0.18, 0.20)


def bruise(fr, col, a):
    bcol.outputs[0].default_value = (*col, 1); bcol.outputs[0].keyframe_insert('default_value', frame=fr)
    amt.outputs[0].default_value = a; amt.outputs[0].keyframe_insert('default_value', frame=fr)


bruise(1, PURP, 1.0); bruise(F('1:test'), PURP, 1.0)
bruise(F('2:start'), REDB, 0.0); bruise(F('6:bruise') - 6, REDB, 0.0); bruise(F('6:bruise') + 8, REDB, 0.7)
bruise(F('6:purple') - 10, PURP, 0.9); bruise(F('6:purple') + 2, PURP, 1.0)
bruise(F('6:green') - 10, PURP, 1.0); bruise(F('6:green') + 4, GRN, 0.95)
bruise(F('6:yellow') - 8, GRN, 0.95); bruise(F('6:yellow') + 4, YEL, 0.85)
bruise(F('7:body'), YEL, 0.85); bruise(F('7:spill') + 12, YEL, 0.0)
CAML = LA + Vector((0.06, -0.10, 0.11))
for txt, cue, m_, nm in (('HEMOGLOBIN', '6:purple', PURPLE, 'lab-hb'), ('BILIVERDIN', '6:green', GREEN, 'lab-bv'), ('BILIRUBIN', '6:yellow', GOLD, 'lab-br')):
    nxt = {'6:purple': F('6:green') - 6, '6:green': F('6:yellow') - 6, '6:yellow': F('7:start')}[cue]
    lb = lab(txt, LA + Vector((0.0, 0.024, 0.010)), 0.0085, F(cue) - 2, nxt, CAML, m=m_, name=nm)
    lb.visible_glossy = False                                       # no smeared reflection in the skin's coat

# ================================================================ the shots ==========================================
at(1)
QP = Q
SIDE = Vector((-0.55, -0.42, 0.20))
plan = [
    (0, [(0, LA + Vector((0.035, -0.07, 0.075)), LA + Vector((0.002, 0.004, 0))), ('1:blood', LA + Vector((0.028, -0.055, 0.062)), LA + Vector((0.002, 0.004, 0)))],
     {'lens': 45, 'fstop': 9, 'clip': 0.002}),
    ('1:blood-0.12', [('1:blood-0.12', QP + Vector((-0.75, -0.62, 0.25)), QP + Vector((0.05, 0.05, -0.08))), ('2:start', QP + Vector((-0.50, -0.42, 0.18)), QP + Vector((0.02, 0.02, -0.03)))],
     {'lens': 40, 'fstop': 4}),
    ('2:start-0.12', [('2:start-0.12', K + Vector((-0.02, -0.72, -0.04)), K + Vector((-0.02, 0, -0.10))), ('2:but', K + Vector((0.0, -0.62, -0.06)), K + Vector((0.0, 0, -0.10)))],
     {'lens': 45, 'fstop': 6.3}),
    ('2:but-0.1', [('2:but-0.1', K + Vector((-0.06, -0.46, -0.03)), HOLE1 + Vector((-0.02, 0, -0.02))), ('3:start', K + Vector((-0.04, -0.38, -0.02)), HOLE1 + Vector((-0.01, 0, -0.01)))],
     {'lens': 45, 'fstop': 5.6}),
    ('3:start-0.1', [('3:start-0.1', K + Vector((-0.10, -0.50, -0.01)), HOLE1 + Vector((-0.04, 0, 0.0))), ('3:clot', K + Vector((-0.07, -0.40, -0.02)), HOLE1 + Vector((-0.02, 0, 0.0))),
                     ('4:start', K + Vector((-0.06, -0.36, -0.03)), HOLE1 + Vector((-0.02, 0, 0.0)))], {'lens': 45, 'fstop': 5.6}),
    ('4:start-0.1', [('4:start-0.1', QP + Vector((-0.55, -0.48, 0.24)), QP + Vector((0.02, 0.02, -0.02))), ('4:but', QP + Vector((-0.40, -0.36, 0.20)), QP + Vector((0.0, 0.0, 0.0)))],
     {'lens': 40, 'fstop': 4}),
    ('4:but-0.1', [('4:but-0.1', K + Vector((0.10, -0.92, 0.0)), K + Vector((0.10, 0, -0.04))), ('5:start', K + Vector((0.10, -0.84, 0.0)), K + Vector((0.10, 0, -0.045)))],
     {'lens': 45, 'fstop': 6.3}),
    ('5:start-0.1', [('5:start-0.1', QP + Vector((-0.50, -0.38, 0.20)), QP + Vector((0.02, 0.02, -0.01))), ('5:press', QP + Vector((-0.40, -0.30, 0.16)), QP + Vector((0.0, 0.0, 0.01)))],
     {'lens': 40, 'fstop': 4}),
    ('5:press-0.12', [('5:press-0.12', K + Vector((-0.05, -0.86, 0.0)), K + Vector((-0.05, 0, -0.035))), ('6:start', K + Vector((-0.05, -0.78, 0.0)), K + Vector((-0.05, 0, -0.04)))],
     {'lens': 45, 'fstop': 6.3}),
    ('6:start-0.1', [('6:start-0.1', LA + Vector((0.09, -0.16, 0.16)), LA + Vector((0.002, 0.008, 0))), ('6:change', LA + Vector((0.06, -0.11, 0.11)), LA + Vector((0.002, 0.010, 0.003))),
                     ('6:green', LA + Vector((0.05, -0.095, 0.10)), LA + Vector((0.002, 0.012, 0.004))), ('7:start', LA + Vector((0.045, -0.088, 0.095)), LA + Vector((0.002, 0.012, 0.004)))],
     {'lens': 45, 'clip': 0.002}),
    ('7:start-0.1', [('7:start-0.1', LA + Vector((0.07, -0.13, 0.13)), LA + Vector((0.002, 0.010, 0.0))), (S.end, LA + Vector((0.09, -0.17, 0.17)), LA + Vector((0.002, 0.010, 0.0)))],
     {'lens': 45, 'clip': 0.002}),
]
for cue, on in ((0, True),):
    sk.section(1, True)
rc.shots(S, plan, drift=0.0005)
rc.save('scene.blend')
