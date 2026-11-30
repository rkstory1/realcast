"""build.py: the short's whole 3D scene, built by code inside Blender (the demo: Why Knuckles Pop).
Run:  blender -b -P build.py            -> scene.blend (then render.sh)
Every action sits on a spoken word: S.f('3:bubble') is the frame where part 3 says "bubble". Change the voice and the
scene re-times itself; change a cue word and run this again (about 20 seconds)."""
import bpy, os, sys, math
from mathutils import Vector
sys.path.insert(0, os.environ.get('REALCAST_ENGINE', os.path.expanduser('~/.claude/skills/realcast/blender')))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import rc

S = rc.Story('timeline.json')
F = S.f
rc.scene(S, look='sky')
L = rc.lights(key_dir=(-40, 45), key_energy=4.0)

# ---------------------------------------------------------------- people
man = rc.Person('man', at=(0, 0, 0))
doc = rc.Person('old man', at=(1.1, 0.5, 0), turn=-22)

# the man raises his right hand in front of his chest, relaxed fingers
man.pose(1, rc.merge('relaxed', 'hands up R', rc.fingers('R', .25), rc.fingers('L', .2), {'head': (8, 0, 0)}))
doc.pose(1, rc.merge('relaxed', rc.fingers('R', .2), rc.fingers('L', .2)))
man.face(1, {})
doc.face(1, {})

# the crack on "pop": the fingers close, the index finger presses, a small jolt, then they open
f = F('1:pop')
man.pose(f - 10, rc.fingers('R', .25))
man.pose(f - 3, rc.fingers('R', .85))
man.pose(f, rc.merge(rc.fingers('R', .95), {'finger2-1.R': (95, 0, 0), 'wrist.R': (-8, 0, 0)}))
man.pose(f + 6, rc.merge(rc.fingers('R', .3), {'wrist.R': (0, 0, 0)}))
man.face(f - 2, {}); man.face(f + 1, {'eyeSquintLeft': .6, 'eyeSquintRight': .6, 'mouthPressLeft': .5, 'mouthPressRight': .5})
man.face(f + 18, {'mouthSmileLeft': .35, 'mouthSmileRight': .35})
bpy.context.view_layer.update()

# hand landmarks for the x-ray (rest of the raised pose)
bpy.context.scene.frame_set(F('2:inside'))
R = man.rig
bpy.context.view_layer.update()
_dg = bpy.context.evaluated_depsgraph_get(); _RE = R.evaluated_get(_dg)
def P(bone, tail=False):
    pb = _RE.pose.bones[bone]; return _RE.matrix_world @ (pb.tail if tail else pb.head)
knuckle = P('finger2-1.R')                      # the index knuckle (MCP joint)
hand = (P('wrist.R') + P('finger3-1.R')) / 2

# ---------------------------------------------------------------- x-ray layer
# the real hand is swapped for a glowing glass copy of itself while we look inside
X0, X1 = F('2:inside') - 4, F('4:dissolve') + 30
rc.xray_hand(man, 'R', X0, X1)

# bones of the right hand: rounded rods along each finger bone, ivory, slightly glowing
bone_m = rc.mat('bone', (0.93, 0.88, 0.76), rough=0.45, emit=(0.95, 0.9, 0.8), emit_strength=0.25, sss=0.2)
rods = []
for fi in range(1, 6):
    chain = ([f'metacarpal{fi - 1}.R'] if fi > 1 else []) + [f'finger{fi}-{j}.R' for j in (1, 2, 3)]
    for bn in chain:
        a, b = P(bn), P(bn, tail=True)
        r = 0.0046 if 'metacarpal' in bn else (0.0042 if bn.endswith('1.R') else 0.0035)
        c = rc.capsule(a + (b - a) * .06, b - (b - a) * .06, r, bone_m, name=f'rod-{bn}')
        rods.append(c)
for c in rods:
    rc.show(c, 1, False); rc.show(c, F('2:inside'), True); rc.show(c, X1, False)
    for ch in c.children: rc.show(ch, 1, False); rc.show(ch, F('2:inside'), True); rc.show(ch, X1, False)

# the joint capsule: a clear shell around the knuckle, filled with pale yellow fluid (pops in on "capsule")
cap_m = rc.mat('capsule', (0.6, 0.85, 1.0), rough=0.1, alpha=0.28, emit=(0.5, 0.8, 1.0), emit_strength=0.4)
fluid_m = rc.mat('fluid', (1.0, 0.86, 0.45), rough=0.05, alpha=0.55, emit=(1.0, 0.8, 0.35), emit_strength=0.6)
d = (P('finger2-1.R', True) - knuckle).normalized()
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=knuckle, segments=48, ring_count=24); capo = bpy.context.object
capo.name = 'joint-capsule'; capo.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.ops.object.shade_smooth()
capo.data.materials.append(cap_m)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=knuckle, segments=48, ring_count=24); flu = bpy.context.object
flu.name = 'fluid'; flu.rotation_euler = capo.rotation_euler; bpy.ops.object.shade_smooth(); flu.data.materials.append(fluid_m)
for o, sc in ((capo, (0.0125, 0.0125, 0.017)), (flu, (0.0105, 0.0105, 0.0145))):
    o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=F('2:capsule') - 2)
    o.scale = [v * 1.15 for v in sc]; o.keyframe_insert('scale', frame=F('2:capsule') + 4)
    o.scale = sc; o.keyframe_insert('scale', frame=F('2:capsule') + 8)
    o.keyframe_insert('scale', frame=F('4:dissolve') + 20)
    o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=F('4:dissolve') + 30)
fluid_m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=F('2:fluid') - 1)
fluid_m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.6
fluid_m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=F('2:fluid') + 5)
fluid_m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.6
fluid_m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=F('2:fluid') + 18)

# "pull the joint apart": the finger's bones slide 3 mm away from the hand bone, and back after the pop
fin = [c for c in rods if c.name.startswith('rod-finger2')]
for c in fin:
    c.keyframe_insert('location', frame=F('3:pull') - 2)
    c.location += d * 0.003; c.keyframe_insert('location', frame=F('3:apart') + 4)
    c.keyframe_insert('location', frame=F('3:pop') + 2)
    c.location -= d * 0.003; c.keyframe_insert('location', frame=F('3:pop') + 10)
    rc.smooth(c)
# "pressure drops": the fluid dims
bsdf = fluid_m.node_tree.nodes['Principled BSDF']
bsdf.inputs['Base Color'].keyframe_insert('default_value', frame=F('3:pressure'))
bsdf.inputs['Base Color'].default_value = (0.7, 0.55, 0.3, 1); bsdf.inputs['Base Color'].keyframe_insert('default_value', frame=F('3:drops') + 6)

# the gas bubble: appears in 3 frames on "suddenly", a flash and a ring on "pop", then shrinks over part 4
gas_m = rc.mat('gas', (0.95, 0.98, 1.0), rough=0.0, alpha=0.6, emit=(0.9, 0.96, 1.0), emit_strength=2.5)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=knuckle + d * 0.002, segments=48, ring_count=24); gas = bpy.context.object
gas.name = 'gas-bubble'; bpy.ops.object.shade_smooth(); gas.data.materials.append(gas_m)
g0 = F('3:suddenly')
for fr, s in ((1, 0), (g0 - 1, 0), (g0 + 3, .0085), (g0 + 6, .0072), (F('4:bubble'), .0072), (F('4:dissolve') + 14, .0012), (F('4:dissolve') + 22, 0)):
    gas.scale = (s,) * 3; gas.keyframe_insert('scale', frame=fr)
bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.04, location=knuckle); ring = bpy.context.object
ring.name = 'pop-ring'; ring.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
ring_m = rc.mat('ring', (1, 1, 1), emit=(0.85, 0.95, 1.0), emit_strength=4.0); ring.data.materials.append(ring_m)
p0 = F('3:pop')
for fr, s in ((1, 0), (p0 - 1, 0), (p0, .006), (p0 + 9, .03), (p0 + 10, 0)):
    ring.scale = (s,) * 3; ring.keyframe_insert('scale', frame=fr)
bpy.ops.object.light_add(type='POINT', location=knuckle); flash = bpy.context.object; flash.data.color = (0.8, 0.92, 1)
for fr, e in ((1, 0), (p0 - 1, 0), (p0 + 1, 60), (p0 + 8, 0)):
    flash.data.energy = e; flash.data.keyframe_insert('energy', frame=fr)

# "twenty minutes": a floating timer beside the knuckle counts down while the bubble shrinks
fnt = None
for fp in ('/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'):
    if os.path.exists(fp): fnt = bpy.data.fonts.load(fp); break
def label(text, at, size, m, a, b, name):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = text; cu.size = size; cu.align_x = 'CENTER'; cu.extrude = size * .08
    cu.bevel_depth = size * .01
    if fnt: cu.font = fnt
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob); ob.data.materials.append(m)
    ob.location = at; ob.rotation_euler = (math.radians(90), 0, 0)
    rc.show(ob, 1, False); rc.show(ob, a, True); rc.show(ob, b, False)
    ob.scale = (0.6,) * 3; ob.keyframe_insert('scale', frame=a); ob.scale = (1,) * 3; ob.keyframe_insert('scale', frame=a + 5)
    return ob
white = rc.mat('label', (1, 1, 1), emit=(1, 1, 1), emit_strength=1.2)
t_at = knuckle + Vector((0.0, -0.03, 0.045))
t0, t1 = F('4:twenty'), F('4:dissolve') + 22
steps = 20
for i in range(steps + 1):
    a = t0 + int((t1 - t0) * i / (steps + 1)); b = t0 + int((t1 - t0) * (i + 1) / (steps + 1))
    label(f'{20 - i} min', t_at, 0.03, white, a, b if i < steps else t1 + 12, f'timer{i}')

# ---------------------------------------------------------------- part 5 and 6: the doctor who tested it
doc_hand = lambda: None
ld = F('5:left')
doc.pose(ld - 12, rc.merge('relaxed', rc.fingers('L', .2)))
doc.pose(ld, rc.merge('hands up L', rc.fingers('L', .3)))
for k in range(7):      # he cracks his left hand again and again while the years go by
    fr = ld + 10 + k * 12
    doc.pose(fr, rc.fingers('L', .9)); doc.pose(fr + 5, rc.fingers('L', .3))
doc.pose(F('6:neither'), rc.merge('hands front', rc.fingers('L', .1), rc.fingers('R', .1)))
doc.face(F('5:doctor'), {'browInnerUp': .3})
doc.face(F('6:prize') - 4, {'mouthSmileLeft': .7, 'mouthSmileRight': .7, 'cheekSquintLeft': .4, 'cheekSquintRight': .4})
man.pose(F('5:arthritis') - 8, rc.merge('relaxed', rc.fingers('R', .2)))
man.pose(F('5:arthritis') + 4, rc.merge('shrug', {'head': (0, 0, 6)}))
man.pose(F('5:one') + 6, rc.merge('relaxed', {'head': (0, 0, 0), 'neck01': (0, -20, 0)}))
man.face(F('5:arthritis'), {'browInnerUp': .7, 'mouthFrownLeft': .3, 'mouthFrownRight': .3})
man.face(F('5:one') + 10, {})

gold = rc.mat('gold', (1.0, 0.75, 0.3), rough=0.25, metal=1.0)
dh = doc.world('head')
years = label('50+ years', Vector((dh.x - 0.05, dh.y - 0.05, dh.z + 0.33)), 0.11, gold, F('5:fifty'), F('6:neither') - 2, 'years')
# the prize: a small golden cup that rises in front of him
bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.05, radius2=0.085, depth=0.11, location=(0, 0, 0)); cup = bpy.context.object
bpy.ops.object.shade_smooth(); cup.data.materials.append(gold)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.012, depth=0.08, location=(0, 0, -0.09)); stem = bpy.context.object; stem.parent = cup; stem.data.materials.append(gold)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.05, depth=0.02, location=(0, 0, -0.135)); base = bpy.context.object; base.parent = cup; base.data.materials.append(gold)
pz = F('6:prize')
cup_at = Vector((dh.x + 0.03, dh.y - 0.25, dh.z - 0.33))
for o in (cup, stem, base): rc.show(o, 1, False); rc.show(o, pz - 3, True)
cup.location = cup_at - Vector((0, 0, 0.25)); cup.keyframe_insert('location', frame=pz - 3)
cup.location = cup_at; cup.keyframe_insert('location', frame=pz + 8); rc.smooth(cup)
cup.rotation_euler = (0, 0, 0); cup.keyframe_insert('rotation_euler', frame=pz - 3)
cup.rotation_euler = (0, 0, math.radians(200)); cup.keyframe_insert('rotation_euler', frame=int(S.end * S.fps))

# ---------------------------------------------------------------- the camera: one continuous move
hp = man.head_pos()
kn = knuckle
cam_keys = [
    (0, kn + Vector((0.10, -0.55, 0.05)), kn + Vector((0, 0, 0.02)), 50),            # hook: the hand, his face soft behind
    ('1:pop', kn + Vector((0.06, -0.34, 0.03)), kn, 50),                              # push in on the crack
    ('1:bones', kn + Vector((0.05, -0.42, 0.03)), kn, 50),
    ('2:inside', kn + Vector((0.03, -0.36, 0.02)), kn, 50),                           # the hand turns to glass
    ('2:capsule', kn + Vector((0.02, -0.26, 0.02)), kn, 50),                          # in on the joint
    ('3:pull', kn + Vector((0.015, -0.21, 0.015)), kn, 50),
    ('3:pop', kn + Vector((0.012, -0.18, 0.012)), kn, 50),
    ('4:it', kn + Vector((0.02, -0.30, 0.04)), kn + Vector((0.0, 0, 0.025)), 50),    # make room for the timer above
    ('4:dissolve+0.6', kn + Vector((0.02, -0.33, 0.045)), kn + Vector((0.0, 0, 0.027)), 50),
    ('5:but', Vector((0.05, -1.5, hp.z - 0.1)), Vector((0.05, 0, hp.z - 0.2)), 38),  # pull back: the man shrugs
    ('5:arthritis+0.5', Vector((0.1, -1.35, hp.z - 0.1)), Vector((0.1, 0, hp.z - 0.18)), 38),
    ('5:one', Vector((0.75, -1.45, dh.z - 0.05)), Vector((dh.x, dh.y, dh.z - 0.2)), 38),     # glide to the doctor
    ('5:left', Vector((dh.x - 0.05, dh.y - 1.15, dh.z - 0.15)), Vector((dh.x, dh.y, dh.z - 0.25)), 42),
    ('5:fifty', Vector((dh.x - 0.1, dh.y - 1.35, dh.z - 0.05)), Vector((dh.x, dh.y, dh.z - 0.1)), 40),
    ('6:neither', Vector((dh.x - 0.05, dh.y - 1.2, dh.z - 0.15)), Vector((dh.x, dh.y, dh.z - 0.22)), 42),
    ('6:prize', Vector((dh.x - 0.05, dh.y - 1.0, dh.z - 0.15)), Vector((dh.x, dh.y, dh.z - 0.2)), 45),
    (S.end, Vector((dh.x - 0.04, dh.y - 0.92, dh.z - 0.13)), Vector((dh.x, dh.y, dh.z - 0.18)), 46),
]
cam, tgt = rc.camera(S, cam_keys, dof=True)
for fr, fs in ((1, 4.0), (X0, 4.0), (X0 + 10, 11.0), (X1 - 6, 11.0), (X1 + 4, 4.0)):   # deep focus inside the hand
    cam.data.dof.aperture_fstop = fs; cam.data.dof.keyframe_insert('aperture_fstop', frame=fr)
# captions are added after the render (captions.py), so focus blur and the hand never cover them
rc.save('scene.blend')
