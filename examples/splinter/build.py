"""build.py: How a Splinter Comes Out (realcast demo 2). Two sets, six shots, every action on a spoken word.
Set 1: a real finger on the sky-blue stage. Set 2: a slab of skin seen from its cut face and from above."""
import bpy, os, sys, math
from mathutils import Vector
sys.path.insert(0, os.environ.get('REALCAST_ENGINE', os.path.expanduser('~/.claude/skills/realcast/blender')))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import rc

S = rc.Story('timeline.json'); F = S.f
END = int(S.end * S.fps) + 1
rc.scene(S, look='sky', floor=False)
rc.lights(key_dir=(-30, 55), key_energy=2.0, rim=False, fill=0)
bpy.context.scene.view_settings.exposure = -0.3
rc.vignette(0.3); rc.grade(1.3)
bg = bpy.context.scene.world.node_tree.nodes
for n in bg:
    if n.type == 'VALTORGB': n.color_ramp.elements[0].color = (0.10, 0.52, 1.0, 1); n.color_ramp.elements[1].color = (0.02, 0.30, 0.95, 1)

# ================================================================ set 1: the finger ================================
O = Vector((30, 0, 0))
man = rc.Person('man', at=tuple(O))
man.pose(1, rc.merge('relaxed', 'hands up R', rc.fingers('R', .95, thumb=.8), rc.fingers('L', .2),
                     {'finger2-1.R': (0, 0, 0), 'finger2-2.R': (0, 0, 0), 'finger2-3.R': (0, 0, 0)}))
bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
R = man.rig
def P(bone, tail=False):
    dg = bpy.context.evaluated_depsgraph_get(); RE = R.evaluated_get(dg); pb = RE.pose.bones[bone]
    return RE.matrix_world @ (pb.tail if tail else pb.head)
# turn the whole man so his index finger points straight up, then put the fingertip at a known point
d = (P('finger2-3.R', True) - P('finger2-1.R')).normalized()
R.rotation_mode = 'QUATERNION'; R.rotation_quaternion = d.rotation_difference(Vector((0, 0, 1))) @ R.rotation_quaternion
bpy.context.view_layer.update()
TIP = O + Vector((0, 0, 1.2))
R.location += TIP - P('finger2-3.R', True); bpy.context.view_layer.update()
tip = P('finger2-3.R', True); pelvis = P('root')
side = (pelvis - tip); side.z = 0; side.normalize()                   # the camera sits on the body's side, so the sky is behind the finger
# the finger rises into frame on the first words
sp1 = rc.splinter(tip + Vector((0, 0, 0.016)), length=0.028, r=0.0017, tilt=6)
bpy.context.view_layer.update(); mw = sp1.matrix_world.copy()
sp1.parent = R; sp1.matrix_parent_inverse = R.matrix_world.inverted(); bpy.context.view_layer.update()
base = R.location.copy()
R.location = base - Vector((0, 0, 0.09)); R.keyframe_insert('location', frame=1)
R.location = base; R.keyframe_insert('location', frame=F('1:get')); rc.smooth(R)
tw1 = rc.tweezers(tip + Vector((0.0, 0, 0.25)), length=0.13, gap=0.012)
perp = side.cross(Vector((0, 0, 1)))                                    # tweezers open across the picture
tw1[0].rotation_euler = (0, 0, math.atan2(perp.y, perp.x))
a, b, c = F('1:usually'), F('1:pull'), F('1:out')
for fr, z in ((1, 0.25), (a, 0.25), (b - 4, 0.004), (b + 2, 0.004), (c + 6, 0.30)):
    tw1[0].location = tip + Vector((0, 0, z)); tw1[0].keyframe_insert('location', frame=fr)
rc.smooth(tw1[0])
rc.pinch(tw1, a, 0); rc.pinch(tw1, b - 4, 0); rc.pinch(tw1, b, 1)
# the splinter leaves with the tweezers
sp1.keyframe_insert('location', frame=b + 2)
sp1.location = sp1.location + Vector((0, 0, 0.30)); sp1.keyframe_insert('location', frame=c + 6); rc.smooth(sp1)
bpy.ops.object.light_add(type='AREA', location=tip + side * 0.5 + Vector((0.2, 0, 0.25))); l1 = bpy.context.object; l1.data.energy = 9; l1.data.size = 0.6; rc._aim(l1, tip)

# ================================================================ set 2: the skin ==================================
sk = rc.Skin(thick=0.21, tone=(0.84, 0.40, 0.28))
bpy.ops.object.light_add(type='AREA', location=(0.1, -0.9, 0.25)); l2 = bpy.context.object; l2.data.energy = 14; l2.data.size = 1.2; rc._aim(l2, (0, 0, -0.05))
sp = rc.splinter(Vector((0.0, -0.004, -0.022)), tilt=10)
AX = Vector((math.sin(math.radians(10)), 0, math.cos(math.radians(10))))
def sp_at(fr, z):
    sp.location = Vector((0.0, -0.004, 0)) + AX * z / AX.z; sp.keyframe_insert('location', frame=fr)

T2, T3, T4, T5, T6 = F('2:start'), F('3:start'), F('4:start'), F('5:start'), F('6:start')
# part 2: lodged deep; tweezers poke at the dent and come up empty
tw = rc.tweezers(Vector((0.0, 0.0, 0.5)), length=0.5, gap=0.05); tw[0].rotation_euler = (0, 0, 0.7)
t0, t1 = F('2:tweezers'), F('2:reach')
for fr, z in ((1, 0.6), (t0 - 4, 0.6), (t0 + 10, 0.004), (t1 + 4, 0.004), (t1 + 16, 0.6)):
    tw[0].location = Vector((0.0, 0.0, z)); tw[0].keyframe_insert('location', frame=fr)
rc.pinch(tw, t0, 0); rc.pinch(tw, t0 + 10, 0)
for k in range(3):                                         # three tries
    rc.pinch(tw, t0 + 13 + k * 7, 1); rc.pinch(tw, t0 + 16 + k * 7, 0.2)
# part 3: inflamed, then swelling
sk.redden(1, 0); sk.redden(F('3:inflamed') - 4, 0); sk.redden(F('3:inflamed') + 14, 0.9); sk.redden(F('3:swell') + 20, 1.5)
sk.swell(1, -0.006); sk.swell(F('3:inflamed') - 4, -0.006); sk.swell(F('3:swell') - 8, 0.035); sk.swell(F('3:swell') + 22, 0.085)
sp_at(1, -0.022); sp_at(F('3:inflamed') - 4, -0.022); sp_at(F('3:swell') - 8, 0.0); sp_at(F('3:swell') + 22, 0.036)
# part 4: pus builds up, pressure from every side
pus = rc.particles((0.006, -0.008, -0.04), 90, F('4:pus') - 2, 60, T6 + 30, box=(0.06, 0.008, 0.10), size=(0.0018, 0.0042), seed=4, glow=3.0)
pus2 = rc.particles((0.006, -0.008, -0.085), 45, F('4:builds'), 70, T6 + 30, box=(0.10, 0.008, 0.04), size=(0.0025, 0.0055), col=(0.6, 1.0, 0.1), seed=5, glow=2.5)
arrows = []
for sx in (-1, 1):
    ar = rc.arrow((sx * 0.078, -0.03, -0.03 - 0.008 * sx), (0, -0.03, -0.03), length=0.05, width=0.028)
    rc.pop(ar, F('4:pressure') - 2 + (4 if sx > 0 else 0), F('5:surface') + 6)
    rc.pulse(ar, F('4:pressure'), F('5:surface') + 10, (0, -0.03, -0.03))
    arrows.append(ar)
# part 5: pushed back up
sp_at(F('5:push') - 4, 0.036); sp_at(F('5:surface') + 8, 0.115)
# part 6: the swelling goes down, the tip is out, the tweezers take it
sk.swell(T6 - 6, 0.085); sk.swell(F('6:days') + 14, 0.022)
sk.redden(T6 - 6, 1.5); sk.redden(F('6:days') + 14, 0.55)
sp_at(T6 - 6, 0.115); sp_at(F('6:days') + 14, 0.058)
tw2 = rc.tweezers(Vector((0.012, 0.0, 0.6)), length=0.5, gap=0.05); tw2[0].rotation_euler = (0, 0, 0.7)
g0, g1 = F('6:hand'), F('6:back')
for fr, z in ((1, 0.7), (g0 - 6, 0.7), (g0 + 8, 0.05), (g1, 0.05), (g1 + 16, 0.75)):
    tw2[0].location = Vector((0.012, 0.0, z)); tw2[0].keyframe_insert('location', frame=fr)
rc.pinch(tw2, g0, 0); rc.pinch(tw2, g0 + 8, 0); rc.pinch(tw2, g0 + 13, 1)
sp_at(g1, 0.058); sp_at(g1 + 16, 0.758)
for o in (sp, tw[0], tw2[0]): rc.smooth(o)

# ================================================================ the camera: six shots ============================
FRONT, FRONT_IN = Vector((0.0, -0.50, -0.05)), Vector((0.01, -0.41, -0.05))
LOOKF = Vector((0, 0, -0.062))
TOP, LOOKT = Vector((0.07, -0.58, 0.27)), Vector((0, 0.0, 0.01))
C2, C3, C4, C6 = '2:start-0.12', '2:tweezers-0.15', '4:start-0.1', '6:start-0.1'
plan = [
    (0, [(0, tip + side * 0.30 + Vector((0, 0, -0.01)), tip + Vector((0, 0, -0.012))),
         ('1:usually', tip + side * 0.24 + Vector((0, 0, 0.0)), tip + Vector((0, 0, -0.006))),
         ('1:out+0.4', tip + side * 0.27 + Vector((0, 0, 0.02)), tip + Vector((0, 0, 0.0)))], {'lens': 60, 'fstop': 4, 'clip': 0.02}),
    (C2, [(C2, FRONT, LOOKF), (C3, FRONT_IN, LOOKF)], {'lens': 50, 'fstop': 5.6}),
    (C3, [(C3, TOP, LOOKT), ('3:start', TOP + Vector((-0.02, 0.05, -0.02)), LOOKT),
          ('4:start', TOP + Vector((-0.05, 0.14, -0.06)), LOOKT + Vector((0, 0, 0.025)))], {'lens': 50, 'fstop': 6.3}),
    (C4, [(C4, FRONT + Vector((0, 0.0, 0.03)), LOOKF + Vector((0, 0, 0.04))), ('4:pressure', FRONT_IN + Vector((0, 0.02, 0.03)), LOOKF + Vector((0, 0, 0.04))),
          ('5:push', FRONT_IN + Vector((0, 0.03, 0.04)), LOOKF + Vector((0, 0, 0.05))), ('5:surface+0.4', FRONT_IN + Vector((0, 0.0, 0.06)), LOOKF + Vector((0, 0, 0.075)))], {'lens': 50, 'fstop': 5.6}),
    (C6, [(C6, TOP + Vector((-0.04, 0.10, -0.05)), LOOKT + Vector((0, 0, 0.04))), ('6:hand', TOP + Vector((0.0, 0.14, -0.07)), LOOKT + Vector((0, 0, 0.045))),
          (S.end, TOP + Vector((0.02, 0.10, -0.04)), LOOKT + Vector((0, 0, 0.06)))], {'lens': 50, 'fstop': 6.3}),
]
for cue, on in ((0, True), (C3, False), (C4, True), (C6, False)): sk.section(max(1, F(cue)), on)
rc.shots(S, plan)
rc.save('scene.blend')
