"""build.py: How Far Your Blood Vessels Reach (realcast demo 3). Three sets, ten shots, every action on a spoken word.
Set 1: a man on a football field with his blood vessels beside him. Set 2: the field from the sky. Set 3: the Earth."""
import bpy, os, sys, math
from mathutils import Vector
sys.path.insert(0, os.environ.get('REALCAST_ENGINE', os.path.expanduser('~/.claude/skills/realcast/blender')))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import rc

S = rc.Story('timeline.json'); F = S.f
rc.scene(S, look='sky', floor=False)
rc.lights(key_dir=(-35, 52), key_energy=4.2, rim=True, fill=0.35)
rc.vignette(0.28); rc.grade(1.25)
for n in bpy.context.scene.world.node_tree.nodes:
    if n.type == 'VALTORGB': n.color_ramp.elements[0].color = (0.30, 0.66, 1.0, 1); n.color_ramp.elements[1].color = (0.05, 0.36, 0.95, 1)

# ================================================================ set 1: the field ==================================
YD = 0.9144; LEN = 100 * YD; HALF_W = 53.3 * YD / 2
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, LEN / 2, 0)); fld = bpy.context.object; fld.name = 'field'; fld.scale = (900, 900, 1)
m = bpy.data.materials.new('grass'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; b = N.get('Principled BSDF'); b.inputs['Roughness'].default_value = 0.9
geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
def math_(op, a, bv, clamp=False):
    n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, bv)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L.new(v, n.inputs[i])
    return n.outputs[0]
y5 = math_('DIVIDE', sep.outputs['Y'], 5 * YD)
band = math_('MODULO', math_('FLOOR', y5, None), 2)                                   # mowing bands, 5 yards each
frac = math_('FRACT', y5, None)
line = math_('LESS_THAN', math_('ABSOLUTE', math_('SUBTRACT', frac, 0.5), None), 0.022)   # a yard line every 5 yards
ax = math_('ABSOLUTE', sep.outputs['X'], None)
inx = math_('LESS_THAN', ax, HALF_W)
iny = math_('MULTIPLY', math_('GREATER_THAN', sep.outputs['Y'], -10 * YD), math_('LESS_THAN', sep.outputs['Y'], LEN + 10 * YD))
side = math_('MULTIPLY', math_('GREATER_THAN', ax, HALF_W - 0.22), math_('LESS_THAN', ax, HALF_W + 0.02))
inplay = math_('MULTIPLY', math_('GREATER_THAN', sep.outputs['Y'], -0.2), math_('LESS_THAN', sep.outputs['Y'], LEN + 0.2))
endz = math_('SUBTRACT', 1.0, inplay)
white = math_('MAXIMUM', math_('MULTIPLY', math_('MULTIPLY', line, inx), inplay), math_('MULTIPLY', side, iny), True)
onf = math_('MULTIPLY', inx, iny)
noise = N.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 3.0; noise.inputs['Detail'].default_value = 6; L.new(geo.outputs['Position'], noise.inputs['Vector'])
g1 = N.new('ShaderNodeMix'); g1.data_type = 'RGBA'; g1.inputs['A'].default_value = (0.055, 0.26, 0.035, 1); g1.inputs['B'].default_value = (0.08, 0.34, 0.045, 1); L.new(band, g1.inputs['Factor'])
g2 = N.new('ShaderNodeMix'); g2.data_type = 'RGBA'; g2.inputs['B'].default_value = (0.045, 0.21, 0.03, 1); L.new(g1.outputs['Result'], g2.inputs['A']); L.new(math_('MULTIPLY', endz, onf), g2.inputs['Factor'])
g3 = N.new('ShaderNodeMix'); g3.data_type = 'RGBA'; g3.inputs['A'].default_value = (0.04, 0.19, 0.03, 1); L.new(g2.outputs['Result'], g3.inputs['B']); L.new(onf, g3.inputs['Factor'])
g4 = N.new('ShaderNodeMix'); g4.data_type = 'RGBA'; g4.blend_type = 'MULTIPLY'; g4.inputs['Factor'].default_value = 0.35; L.new(g3.outputs['Result'], g4.inputs['A']); L.new(noise.outputs[0], g4.inputs['B'])
g5 = N.new('ShaderNodeMix'); g5.data_type = 'RGBA'; g5.inputs['B'].default_value = (0.95, 0.95, 0.95, 1); L.new(g4.outputs['Result'], g5.inputs['A']); L.new(white, g5.inputs['Factor'])
L.new(g5.outputs['Result'], b.inputs['Base Color']); fld.data.materials.append(m)

MX, VX = -0.40, 0.44
man = rc.Person('man', at=(MX, 0, 0))
man.pose(1, rc.merge('relaxed', rc.fingers('R', .2), rc.fingers('L', .2)))
man.face(1, {})
ves = rc.vessel_body(man)
bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
_RE = man.rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
def BP(bone, tail=False):
    pb = _RE.pose.bones[bone]; return _RE.matrix_world @ (pb.tail if tail else pb.head) + Vector((VX - MX, 0, 0))
HAND, FOOT = BP('wrist.L', True), BP('foot.L', True)
# the vessels step out of him on "took ... out of your body"; he turns his head to look
a, b_ = F('1:took'), F('1:body') + 4
for fr, x in ((1, 0.0), (a, 0.0), (b_, VX - MX)):
    ves.location = (x, 0, 0); ves.keyframe_insert('location', frame=fr)
man.pose(F('1:vessel'), 'relaxed'); man.pose(F('1:body') + 6, rc.merge('relaxed', 'head left', {'spine01': (0, 10, 0)}))
man.face(F('1:body'), {}); man.face(F('1:body') + 8, {'jawOpen': .35, 'browInnerUp': .7, 'eyeWideLeft': .6, 'eyeWideRight': .6})
man.pose(F('1:how'), rc.merge('relaxed', 'head left', {'spine01': (0, 10, 0)})); man.pose(F('1:reach'), rc.merge('relaxed', {'head': (0, 0, 0), 'neck01': (0, 0, 0), 'spine01': (0, 0, 0)}))
# the end: they go back inside him
c, d = F('7:all'), F('7:packed') + 6
for fr, x in ((c, VX - MX), (d, 0.0)):
    ves.location = (x, 0, 0); ves.keyframe_insert('location', frame=fr)
rc.smooth(ves)
for ch in ves.children:
    rc.show(ch, 1, False); rc.show(ch, a - 1, True); rc.show(ch, d + 2, False)
man.pose(F('7:start') - 2, rc.merge('relaxed', 'head left')); man.pose(d, rc.merge('relaxed', 'look down', 'hands front', rc.fingers('R', .1), rc.fingers('L', .1)))
man.face(F('7:start'), {'browInnerUp': .5}); man.face(F('7:inside') + 4, {'mouthSmileLeft': .5, 'mouthSmileRight': .5})

# the guess: one red line down the field
red = rc.mat('guess-line', (1.0, 0.02, 0.02), emit=(1.0, 0.02, 0.02), emit_strength=2.5)
bpy.ops.mesh.primitive_cube_add(size=1, location=(VX, 0, 0.06)); gl = bpy.context.object; gl.name = 'guess-line'; gl.data.materials.append(red)
for v in gl.data.vertices: v.co.y += 0.5                                                 # grow from its start
gl.scale = (0.55, 0.001, 0.05)
g0, g1_ = F('2:start'), F('2:field')
rc.show(gl, 1, False); rc.show(gl, g0 - 2, True); rc.show(gl, F('3:start') - 2, False)
gl.keyframe_insert('scale', frame=g0); gl.scale = (0.55, LEN, 0.05); gl.keyframe_insert('scale', frame=g1_); rc.smooth(gl)

# ================================================================ set 3: the Earth ==================================
G = Vector((400, 0, 300))
earth = rc.Globe(tuple(G), 1.0, '~/.realcast/assets/earth/earth16k-july.jpg')
NY, GC, TOK, SYD = (40.7, -74.0), (36.1, -112.1), (35.7, 139.7), (-33.9, 151.2)
loop = [NY, GC, (34, -160), TOK, (42, 88), (48, 10), NY, (22, -112), (12, -160), (16, 122), (22, 66), (27, 8), NY]
r1 = earth.route(loop, width=0.0055)
st = r1['stops']
for cue, i in (('4:new', 0), ('4:canyon', 1), ('4:pacific+0.25', 2), ('4:going', 3), ('4:asia+0.1', 4), ('4:europe+0.3', 5), ('5:thousand', 6),
               ('5:miles+0.3', 8), ('5:twice+0.2', 10), ('5:earth+0.3', 12)):
    rc.grow(r1, F(cue), st[i])
rc.show(r1, 1, True); rc.show(r1, F('6:start') - 2, False)
r2 = earth.route([NY, (30, -120), (0, -160), (-20, 175), SYD], width=0.008, col=(1.0, 0.75, 0.05), name='route-new')
rc.show(r2, 1, False); rc.show(r2, F('6:start') - 2, True)
rc.grow(r2, F('6:still'), 0.0); rc.grow(r2, F('6:australia') + 6, 1.0)
for (la, lo), cue in ((NY, '4:new'), (GC, '4:canyon'), (TOK, '4:going'), (SYD, '6:australia')):
    p = earth.pin(la, lo); rc.pop(p, F(cue) - 2)
bpy.ops.object.light_add(type='SUN'); sun2 = bpy.context.object; sun2.data.energy = 3.0; sun2.rotation_euler = (math.radians(50), 0, math.radians(20))

# ================================================================ the camera: ten shots =============================
def E(lat, lon, dist): return earth.p(lat, lon, dist - 1.0)
FC = Vector((0, LEN / 2, 0)); VP = Vector((VX, 0, 0))
plan = [
    (0, [(0, (0.0, -4.6, 1.30), (0.02, 0, 0.98)), ('1:body', (0.02, -4.0, 1.25), (0.02, 0, 0.98)), ('2:start', (0.04, -3.7, 1.22), (0.04, 0, 1.0))], {'lens': 50, 'fstop': 5.6}),
    ('2:start-0.12', [('2:start-0.12', (VX + 2.0, -10.0, 9.0), (VX, 22, 0)), ('2:length', (VX + 1.0, -6.0, 40), (VX, 36, 0)), ('2:field+0.3', (0.0, LEN / 2 - 6, 132), tuple(FC)),
                      ('3:start', (0.0, LEN / 2 - 6, 138), tuple(FC))], {'lens': 35}),
    ('3:start-0.1', [('3:start-0.1', (VX + 0.15, -1.9, 1.05), (VX, 0, 1.18)), ('3:reaching', (VX - 0.05, -1.25, 1.30), (VX, 0, 1.28))], {'lens': 50, 'fstop': 4}),
    ('3:reaching-0.08', [('3:reaching-0.08', tuple(HAND + Vector((0.50, -0.70, 0.10))), tuple(HAND + Vector((0, 0, 0.02)))), ('3:and', tuple(HAND + Vector((0.40, -0.56, 0.06))), tuple(HAND))], {'lens': 60, 'fstop': 8}),
    ('3:and+0.05', [('3:and+0.05', (VX + 0.10, -2.3, 0.55), (VX, 0, 0.22)), ('4:start', (VX + 0.02, -1.8, 0.42), (VX, 0, 0.18))], {'lens': 50, 'fstop': 8}),
    ('4:start-0.1', [('4:start-0.1', tuple(E(30, -80, 1.75)), tuple(earth.p(38, -84))), ('4:canyon', tuple(E(26, -100, 1.6)), tuple(earth.p(37, -102))),
                     ('4:cross+0.1', tuple(E(26, -128, 1.9)), tuple(earth.p(35, -125)))], {'lens': 40}),
    ('4:cross+0.1', [('4:cross+0.1', tuple(E(24, -178, 2.6)), tuple(earth.p(30, 178))), ('4:going', tuple(E(26, 145, 2.5)), tuple(earth.p(32, 135))),
                     ('5:start', tuple(E(36, 60, 2.7)), tuple(earth.p(40, 50)))], {'lens': 40}),
    ('5:start', [('5:start', tuple(E(30, 10, 3.6)), tuple(G)), ('5:miles', tuple(E(24, -70, 3.9)), tuple(G)), ('6:start', tuple(E(18, -170, 4.2)), tuple(G))], {'lens': 40}),
    ('6:start', [('6:start', tuple(E(32, -84, 3.5)), tuple(G)), ('6:still', tuple(E(26, -96, 3.2)), tuple(G)), ('6:reach', tuple(E(8, -140, 3.1)), tuple(G)),
                 ('6:australia+0.3', tuple(E(-18, 172, 3.0)), tuple(G)), ('7:start', tuple(E(-22, 165, 2.9)), tuple(G))], {'lens': 40}),
    ('7:start-0.1', [('7:start-0.1', (0.1, -4.3, 1.3), (0.0, 0, 1.0)), ('7:packed', (MX + 0.2, -3.2, 1.35), (MX + 0.05, 0, 1.2)), (S.end, (MX + 0.12, -2.5, 1.45), (MX, 0, 1.32))], {'lens': 50, 'fstop': 4}),
]
rc.shots(S, plan)
rc.save('scene.blend')
