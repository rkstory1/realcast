import bpy, os, sys, math, json
from mathutils import Vector
sys.path.insert(0, os.path.expanduser('~/.claude/skills/realcast/blender'))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rc
S = rc.Story('timeline.json'); sc = rc.scene(S, look='sky', floor=False, samples=4)
m = rc.Person('man', at=(0, 0, 0))
R = m.rig; PB = R.pose.bones
want = Vector((0.0, -0.92, -0.38)).normalized()
best = None
for x in range(-150, 151, 15):
  for z in range(-150, 151, 15):
    for y in (0,):
      m.pose(1, rc.merge('relaxed', {'upperarm01.R': (x, y, z), 'lowerarm01.R': (5, 0, 0)}), ease=0)
      sc.frame_set(1); bpy.context.view_layer.update()
      sh = R.matrix_world @ PB['upperarm01.R'].head; wr = R.matrix_world @ PB['wrist.R'].head
      d = (wr - sh).normalized(); e = (d - want).length
      if best is None or e < best[0]: best = (e, x, y, z, tuple(d), tuple(sh), tuple(wr))
print('BEST', best)
