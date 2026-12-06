import bpy, os, sys, math, itertools, json
from mathutils import Vector, Euler
sys.path.insert(0, os.path.expanduser('~/.claude/skills/realcast/blender'))
os.chdir(os.path.expanduser('~/realcast-videos/008-blank-round'))
import rc
S = rc.Story('timeline.json'); sc = rc.scene(S, look='sky', floor=False)
man = rc.Person('man', at=(0, 0, 0), turn=180)
man.pose(1, 'relaxed', ease=0); sc.frame_set(1); bpy.context.view_layer.update()
r = rc.model('bolt_action_rifle_7_62'); bpy.context.view_layer.update()
pts = [r.matrix_world @ Vector(c) for o in r.children_recursive if o.type == 'MESH' for c in [o.matrix_world @ Vector(cc) for cc in o.bound_box]]
pts = [o.matrix_world @ Vector(c) for o in r.children_recursive if o.type == 'MESH' for c in o.bound_box]
mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
print('RIFLE bbox', tuple(round(v,3) for v in mn), tuple(round(v,3) for v in mx))
sh = man.world('upperarm01.R'); shL = man.world('upperarm01.L'); nk = man.world('neck01')
print('SHOULDER R', tuple(round(v,3) for v in sh), 'L', tuple(round(v,3) for v in shL), 'neck', tuple(round(v,3) for v in nk))
pb = man.rig.pose.bones; RIG = man.rig
def hand(side):
    bpy.context.view_layer.update()
    return RIG.matrix_world @ pb['wrist.' + side].tail
fwd = Vector((0, 1, 0))
# rifle axis level, forward; butt pocket just inside the right shoulder joint, slightly below
BUTT = sh + Vector((0.05 if sh.x < 0 else -0.05, 0.06, 0.0))
L = max(mx - mn)
AX = Vector((-0.10, 1, 0)).normalized()
GRIP = BUTT + AX * 0.22 + Vector((0, 0, -0.06)); FORE = BUTT + AX * 0.38 + Vector((0, 0, -0.035))
print('BUTT', tuple(round(v,3) for v in BUTT), 'GRIP', tuple(round(v,3) for v in GRIP), 'FORE', tuple(round(v,3) for v in FORE), 'len', round(L,3))
def search(side, target, rng):
    best = (9, None)
    ux, uy, uz, lx = rng
    for a in ux:
        for b in uy:
            for c in uz:
                pb['upperarm01.' + side].rotation_euler = Euler([math.radians(v) for v in (a, b, c)])
                for d in lx:
                    pb['lowerarm01.' + side].rotation_euler = Euler((math.radians(d), 0, 0))
                    e = (hand(side) - target).length
                    if e < best[0]: best = (e, (a, b, c, d))
    return best
R = search('R', GRIP, (range(-60, 121, 15), range(-60, 61, 20), range(-90, 91, 15), range(0, 141, 20)))
print('R coarse', R)
a, b, c, d = R[1]
R = search('R', GRIP, (range(a-12, a+13, 4), range(b-16, b+17, 8), range(c-12, c+13, 4), range(max(0,d-16), d+17, 4)))
print('R fine', R)
Lb = search('L', FORE, (range(-60, 121, 15), range(-60, 61, 20), range(-90, 91, 15), range(0, 141, 20)))
print('L coarse', Lb)
a, b, c, d = Lb[1]
Lb = search('L', FORE, (range(a-12, a+13, 4), range(b-16, b+17, 8), range(c-12, c+13, 4), range(max(0,d-16), d+17, 4)))
print('L fine', Lb)
json.dump({'R': R[1], 'L': Lb[1], 'AX': list(AX), 'BUTT': list(BUTT), 'GRIP': list(GRIP), 'FORE': list(FORE)}, open('tests/aim.json', 'w'))
