"""build.py: Could a Knight's Armor Stop a Bullet? (6 Dec 2026). Our own beats on one castle yard (a real HDRI):
a knight in a mirror-steel breastplate and an old gunsmith with a long pistol (set A), a breastplate on a wooden stand
(set B, the proof test), and a macro patch of real riveted mail (set C). Every action sits on its spoken word."""
import bpy, os, sys, math, random
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.environ.get('REALCAST_ENGINE', os.path.expanduser('~/.claude/skills/realcast/blender')))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import rc, armor as ar

S = rc.Story('timeline.json'); F = S.f
sc = rc.scene(S, look='sky', floor=False)
rc.hdri_world('~/.realcast/assets/hdris/teutonic_castle_moat/teutonic_castle_moat_4k.hdr', sun_energy=4.0)
rc.vignette(0.25); rc.grade(1.12)
dg = lambda: bpy.context.evaluated_depsgraph_get()

def at(frame):
    sc.frame_set(frame); bpy.context.view_layer.update()

def hit(origin, direction, want=None):
    """the first surface a ray meets (optionally only on object want): (point, normal)"""
    o, d = Vector(origin), Vector(direction).normalized()
    for _ in range(6):
        ok, p, n, i, ob, m = sc.ray_cast(dg(), o, d)
        if not ok: return None, None
        if want is None or ob.name == want.name: return p, n
        o = p + d * 0.0005
    return None, None

def look_quat(fwd, up=(0, 0, 1), axis='X'):
    return Vector(fwd).normalized().to_track_quat(axis, 'Z')

# ================================================================ set A: the knight and the gunsmith ================
knight = rc.Person('man', at=(0, 0, 0), shirt=(0.05, 0.04, 0.035), pants=(0.06, 0.05, 0.045))
knight.pose(1, rc.merge('relaxed', rc.fingers('R', .25), rc.fingers('L', .25))); knight.face(1, {})
at(1)
plate = ar.cuirass(knight)
at(1)
CH, CHN = hit((0.0, -1.5, 1.30), (0, 1, 0), plate)          # the middle of his chest, on the steel
print('chest', CH, CHN)

smith = rc.Person('old man', at=(0.55, -4.3, 0), turn=188, shirt=(0.22, 0.16, 0.10), pants=(0.10, 0.08, 0.06))
AIM_R = {'upperarm01.R': (60, 0, 40), 'lowerarm01.R': (5, 0, 0), 'wrist.R': (0, 0, 0)}
smith.pose(1, rc.merge('relaxed', AIM_R, rc.fingers('R', .8, thumb=.6), rc.fingers('L', .2)), ease=0)
smith.face(1, {'eyeSquintRight': .5, 'browDownLeft': .4, 'browDownRight': .4})
at(1)
SH = smith.world('upperarm01.R')
RE = smith.rig.evaluated_get(dg())
wr = RE.matrix_world @ RE.pose.bones['wrist.R'].head; wt = RE.matrix_world @ RE.pose.bones['wrist.R'].tail
pistol = ar.early_pistol()
d = (CH + Vector((0, 0, 0.0)) - wt).normalized()
q = d.to_track_quat('X', 'Z')
pistol.rotation_mode = 'QUATERNION'; pistol.rotation_quaternion = q
grip = wt + (q @ Vector((0.0, 0.0, 0.0)))
pistol.location = wt + q @ Vector((0.36, 0.0, 0.05))          # the grip sits in his hand, the muzzle points at the chest
at(1)
mw = pistol.matrix_world.copy(); pistol.parent = smith.rig; pistol.parent_type = 'BONE'; pistol.parent_bone = 'wrist.R'
bpy.context.view_layer.update(); pistol.matrix_world = mw
at(1)
MZ = pistol.matrix_world.translation.copy(); MD = (pistol.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
print('muzzle', MZ, MD)

# beat 1: he fires on "fired"; a lead ball flies in slow motion and stops just short of the steel on "steel"
f_fire = F('1:fired')
ar.flash(MZ, MD, f_fire, size=0.16)
smith.pose(f_fire, rc.merge(AIM_R, {'wrist.R': (0, 0, 0)}), ease=1); smith.pose(f_fire + 2, {'wrist.R': (-14, 0, 0)}, ease=2)
smith.pose(f_fire + 9, {'wrist.R': (0, 0, 0)}, ease=7)
ball1 = ar.lead_ball('ball1', r=0.0085)
STOP = CH + CHN * 0.16
path = [(f_fire, MZ + MD * 0.03), (F('1:gun'), MZ + (STOP - MZ) * 0.55), (F('1:steel'), STOP), (F('2:start'), STOP + (CH - STOP) * 0.04)]
for fr, p in path:
    ball1.location = p; ball1.keyframe_insert('location', frame=fr)
fc_ball = ball1.animation_data.action
for fc in rc._fcurves(fc_ball):
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
rc.show(ball1, 1, False); rc.show(ball1, f_fire, True); rc.show(ball1, F('2:start') - 1, False)
# a thin trail of air behind it
trail = []
mtr = rc.mat('trail', (0.9, 0.9, 0.9), rough=1, alpha=0.18)
for k in range(10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.006 - k * 0.0004); t = bpy.context.object; t.data.materials.append(mtr)
    c = t.constraints.new('COPY_LOCATION'); c.target = ball1; c.use_offset = True
    t.delta_location = (-(STOP - MZ).normalized()) * (0.012 * (k + 1))
    rc.show(t, 1, False); rc.show(t, f_fire + 2, True); rc.show(t, F('1:steel'), False); trail.append(t)
knight.face(F('1:gun'), {}); knight.face(F('1:steel'), {'eyeWideLeft': .7, 'eyeWideRight': .7, 'browInnerUp': .8, 'jawOpen': .15})
knight.face(F('2:start'), {})

# ================================================================ beat 3 (set A): the hammer and the arrows ==========
hammer = rc.model('ornate_war_hammer')
hammer.rotation_mode = 'QUATERNION'
f_hit = F('3:hit')
HEAD = 0.47
def hammer_at(fr, head, grip_dir):
    zl = Vector(grip_dir).normalized() * -1                                   # local +Z runs from the grip up to the head
    xl = (Vector((0, 1, 0)) - zl * zl.dot(Vector((0, 1, 0)))).normalized()  # the striking face points into the chest
    yl = zl.cross(xl)
    M = Matrix((xl, yl, zl)).transposed()
    hammer.rotation_quaternion = M.to_quaternion(); hammer.keyframe_insert('rotation_quaternion', frame=fr)
    hammer.location = Vector(head) - M @ Vector((0, 0, HEAD)); hammer.keyframe_insert('location', frame=fr)
SIDE = Vector((1.0, -0.35, -0.15))
hammer_at(f_hit - 14, CH + Vector((0.55, -0.55, 0.35)), Vector((0.7, -0.1, -0.5)))
hammer_at(f_hit - 4, CH + Vector((0.18, -0.30, 0.08)), SIDE)
hammer_at(f_hit, CH + CHN * 0.02 + Vector((0.02, 0, 0)), SIDE)
hammer_at(f_hit + 7, CH + Vector((0.10, -0.20, 0.06)), SIDE)
hammer_at(f_hit + 20, CH + Vector((0.45, -0.45, -0.1)), Vector((0.8, -0.2, -0.6)))
rc.show(hammer, 1, False); rc.show(hammer, F('3:start') + 6, True); rc.show(hammer, F('3:chest') + 6, False)
for o in hammer.children_recursive: rc.show(o, 1, False); rc.show(o, F('3:start') + 6, True); rc.show(o, F('3:chest') + 6, False)
ar.ripple(plate, CH, f_hit, F('3:chest') + 10, col=(1.0, 0.55, 0.08), reach=0.42, width=0.018, glow=7.0)
ar.sparks(CH + CHN * 0.01, f_hit, n=18, seed=5, direction=tuple(CHN))
knight.pose(f_hit, {'spine03': (0, 0, 0), 'neck01': (0, 0, 0)}, ease=2); knight.pose(f_hit + 3, {'spine03': (-6, 0, 0), 'neck01': (-5, 0, 0)}, ease=3)
knight.pose(f_hit + 14, {'spine03': (0, 0, 0), 'neck01': (0, 0, 0)}, ease=10)
knight.face(f_hit, {}); knight.face(f_hit + 2, {'eyeSquintLeft': .6, 'eyeSquintRight': .6, 'mouthPressLeft': .5, 'mouthPressRight': .5})
knight.face(F('3:good'), {'mouthSmileLeft': .35, 'mouthSmileRight': .35})

# arrows glance off the plate on "stopped most arrows"
rnd = random.Random(7)
for k, cue in enumerate(('3:stopped-0.15', '3:most', '3:arrows+0.1')):
    a = ar.arrow(f'arrow{k}')
    tgt = CH + Vector((rnd.uniform(-0.09, 0.09), 0, rnd.uniform(-0.12, 0.08)))
    p, n = hit(tgt + Vector((0, -0.6, 0)), (0, 1, 0), plate)
    if p is None: p, n = tgt, CHN
    dirin = Vector((-rnd.uniform(0.55, 0.85), 1.0, rnd.uniform(-0.15, 0.05))).normalized()
    out = (dirin - 2 * dirin.dot(n) * n); out = (out + Vector((rnd.uniform(-.3, .3), 0, 0.25))).normalized()
    fh = F(cue)
    keys = [(fh - 6, p - dirin * 2.4), (fh, p - dirin * 0.004), (fh + 4, p + out * 0.35 + Vector((0, 0, 0.05))), (fh + 14, p + out * 0.9 + Vector((0, 0, -0.35)))]
    ar.fly(a, keys)
    a.rotation_mode = 'QUATERNION'
    for fr, ang in ((fh + 1, 0), (fh + 14, rnd.choice((-1, 1)) * 540)):
        q0 = (out.to_track_quat('X', 'Z')) @ Quaternion((0, 0, 1), math.radians(ang))
        a.rotation_quaternion = q0; a.keyframe_insert('rotation_quaternion', frame=fr)
    for o in [a] + list(a.children): rc.show(o, 1, False); rc.show(o, fh - 6, True); rc.show(o, fh + 15, False)
    ar.sparks(p + n * 0.005, fh, n=10, seed=11 + k, direction=tuple(out), life=7)

# ================================================================ set B: the proof test ==============================
B = Vector((7.0, 3.0, 0.0))
at(1)
_bp = ar.cuirass(knight, 'breastplate', half=True); at(1)
splate = ar.freeze(_bp, 'stand-plate'); bpy.data.objects.remove(_bp)
splate.location = splate.location + (B - Vector((0, 0, 0)))
ar.stand(B, splate)
for o in (splate,): o.data.materials[0] = ar.steel('stand-steel', (0.58, 0.59, 0.61), 0.16)
at(1)
P1, N1 = hit(B + Vector((0.04, -1.5, 1.27)), (0, 1, 0), splate)
P2, N2 = hit(B + Vector((-0.07, -1.5, 1.16)), (0, 1, 0), splate)
P3, N3 = hit(B + Vector((0.09, -1.5, 1.18)), (0, 1, 0), splate)
print('proof points', P1, P2, P3)
SB = B + Vector((0.5, -4.2, 0))                                                # where the gunsmith stands to prove it
f_mv = F('4:start') - 3
smith.pose(f_mv, {'loc': tuple(SB), 'turn': 186}, ease=0)
smith.pose(f_mv - 1, {'loc': (0.55, -4.3, 0), 'turn': 188}, ease=0)
smith.pose(f_mv, rc.merge('relaxed', rc.fingers('R', .8, thumb=.6)), ease=0)
smith.pose(F('4:arrived'), rc.merge('relaxed', rc.fingers('R', .8, thumb=.6)), ease=0)
smith.pose(F('4:shot') - 6, rc.merge(AIM_R, {'wrist.R': (0, 0, 0)}), ease=16)
smith.face(f_mv, {}); smith.face(F('4:shot') - 6, {'eyeSquintRight': .6, 'browDownLeft': .4, 'browDownRight': .4})
smith.face(F('4:prove'), {'mouthSmileLeft': .3, 'mouthSmileRight': .3})
# re-aim the pistol: the hand is where it was, relative to him, so aim with a small turn of his body at the stand
f_shot = F('4:shot')
at(f_shot)
MZ2 = pistol.matrix_world.translation.copy(); MD2 = (pistol.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
need = (P1 - MZ2).normalized()
yaw = math.degrees(math.atan2(need.y, need.x) - math.atan2(MD2.y, MD2.x))
smith.pose(f_shot - 6, {'turn': 186 + yaw}, ease=16)
at(f_shot); MZ2 = pistol.matrix_world.translation.copy(); MD2 = (pistol.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
print('aim 2', MD2, (P1 - MZ2).normalized())
ar.flash(MZ2, MD2, f_shot, size=0.16)
smith.pose(f_shot + 2, {'wrist.R': (-14, 0, 0)}, ease=2); smith.pose(f_shot + 9, {'wrist.R': (0, 0, 0)}, ease=7)
ball2 = ar.lead_ball('ball2')
f_imp = f_shot + 3
for fr, p in ((f_shot, MZ2 + MD2 * 0.03), (f_imp, P1 + N1 * 0.009)):
    ball2.location = p; ball2.keyframe_insert('location', frame=fr)
kb = ball2.data.shape_keys.key_blocks['flat']
for fr, v in ((f_imp - 1, 0), (f_imp + 1, 1)): kb.value = v; kb.keyframe_insert('value', frame=fr)
ball2.rotation_mode = 'QUATERNION'; ball2.rotation_quaternion = (-N1).to_track_quat('X', 'Z')
for fr, p in ((f_imp + 1, P1 + N1 * 0.004), (f_imp + 14, P1 + N1 * 0.06 + Vector((0, 0, -0.25))), (f_imp + 26, Vector((P1.x, P1.y - 0.12, 0.006)))):
    ball2.location = p; ball2.keyframe_insert('location', frame=fr)
rc.show(ball2, 1, False); rc.show(ball2, f_shot, True); rc.show(ball2, F('5:start'), False)
ar.dent(splate, P1, f_imp - 1, f_imp + 1, radius=0.022, depth=0.0035, name='dent1')
ar.sparks(P1 + N1 * 0.004, f_imp, n=16, seed=21, direction=tuple(N1))
ring = ar.mark(P1 + N1 * 0.004, N1, F('4:proof'), r=0.028, col=(1.0, 0.78, 0.18), glow=6.0)
rc.show(ring, 1, False); rc.show(ring, F('4:proof') - 1, True); rc.show(ring, F('6:start'), False)

# beat 5: a slow lead ball flattens against the plate and drops ("slow lead balls ... it often worked")
ball3 = ar.lead_ball('ball3')
f_sq = F('5:balls')
in3 = Vector((0.25, -1.0, 0.04)).normalized()
for fr, p in ((F('5:slow') - 10, P2 - in3 * 0.55), (f_sq, P2 + N2 * 0.009)):
    ball3.location = p; ball3.keyframe_insert('location', frame=fr)
for fc in rc._fcurves(ball3.animation_data.action):
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
ball3.rotation_mode = 'QUATERNION'; ball3.rotation_quaternion = (-N2).to_track_quat('X', 'Z')
kb3 = ball3.data.shape_keys.key_blocks['flat']
for fr, v in ((f_sq - 1, 0), (f_sq + 4, 1)): kb3.value = v; kb3.keyframe_insert('value', frame=fr)
for fr, p in ((f_sq + 4, P2 + N2 * 0.004), (F('5:worked'), P2 + N2 * 0.03 + Vector((0, 0, -0.35))), (F('5:worked') + 14, Vector((P2.x, P2.y - 0.1, 0.006)))):
    ball3.location = p; ball3.keyframe_insert('location', frame=fr)
rc.show(ball3, 1, False); rc.show(ball3, F('5:slow') - 10, True); rc.show(ball3, F('6:start'), False)
ar.dent(splate, P2, f_sq - 1, f_sq + 4, radius=0.02, depth=0.003, name='dent2')
ar.sparks(P2 + N2 * 0.004, f_sq, n=14, seed=31, direction=tuple(N2), speed=0.12)

# beat 6: a modern rifle on the bench; its bullet punches straight through
bench = ar.bench(SB + Vector((-0.6, 0.6, 0)), length=0.8, height=0.95)
rifle = rc.model('bolt_action_rifle_7_62')
at(1)
RM = SB + Vector((-0.6, 0.6, 1.05))
rd = (P3 - RM).normalized()
rifle.rotation_mode = 'QUATERNION'; rifle.rotation_quaternion = rd.to_track_quat('X', 'Z')
rifle.location = RM - rd * 0.0
for o in [rifle] + list(rifle.children_recursive): rc.show(o, 1, False); rc.show(o, F('6:start') - 1, True)
for o in bench: rc.show(o, 1, False); rc.show(o, F('6:start') - 1, True)
RMZ = RM + rd * 0.62
bullet = ar.spitzer('bullet')
f_in = F('6:punch'); f_out = F('6:through') + 4
ar.fly(bullet, [(F('6:modern'), RMZ + rd * 0.02), (F('6:fast') + 6, RMZ + (P3 - RMZ) * 0.72), (f_in, P3 - rd * 0.005), (f_out, P3 + rd * 0.45), (f_out + 30, P3 + rd * 3.0)])
rc.show(bullet, 1, False); rc.show(bullet, F('6:modern'), True); rc.show(bullet, f_out + 25, False)
ar.flash(RMZ, rd, F('6:modern'), size=0.12)
# the holed plate swaps in on "punch"
at(F('6:start'))
holed = ar.freeze(splate, 'stand-plate-holed')
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0062, depth=0.3, location=P3); cut = bpy.context.object
cut.rotation_mode = 'QUATERNION'; cut.rotation_quaternion = rd.to_track_quat('Z', 'Y')
bo = holed.modifiers.new('hole', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
at(F('6:start'))
holed2 = ar.freeze(holed, 'stand-plate-hole'); bpy.data.objects.remove(holed); bpy.data.objects.remove(cut)
holed2.data.materials[0] = splate.data.materials[0]
rc.show(holed2, 1, False); rc.show(holed2, f_in, True); rc.show(splate, 1, True); rc.show(splate, f_in, False)
ar.sparks(P3 + rd * 0.01, f_in + 1, n=30, seed=41, direction=tuple(rd), speed=0.35, life=12)
frag = rc.mat('frag', (0.5, 0.5, 0.52), rough=0.3, metal=1.0)
for k in range(9):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.Random(k).uniform(0.0012, 0.0026), location=P3); fg = bpy.context.object
    fg.data.materials.append(frag); fg.scale = (1.0, 0.4, 0.7)
    dd = (rd + Vector([random.Random(k + 50).uniform(-.45, .45) for _ in range(3)])).normalized()
    ar.fly(fg, [(f_in + 1, P3 + rd * 0.004), (f_in + 16, P3 + dd * 0.5 + Vector((0, 0, -0.06)))], spin=0.6)
    rc.show(fg, 1, False); rc.show(fg, f_in + 1, True); rc.show(fg, f_in + 17, False)
smith.pose(F('6:start'), rc.merge('relaxed', {'turn': 186}), ease=10)
smith.face(F('6:punch') + 6, {'jawOpen': .3, 'eyeWideLeft': .6, 'eyeWideRight': .6, 'browInnerUp': .8})

# ================================================================ set C: a macro patch of real mail ==================
C = Vector((-6.0, 4.0, 1.25))
mail = ar.MailPatch(tuple(C), w=0.30, h=0.28)
# the blade slides across the rings on "slides across the rings", sparks where the edge meets them
sword = rc.model('antique_estoc')
sword.rotation_mode = 'QUATERNION'
bdir = Vector((-0.45, -0.25, 0.86)).normalized()
q_s = bdir.to_track_quat('Z', 'Y')
sword.rotation_quaternion = q_s
CONT = 0.95                                                                 # the point on the blade that touches
fs0, fs1 = F('2:blade'), F('2:rings') + 4
for fr, x in ((fs0 - 6, 0.16), (fs0, 0.09), (fs1, -0.09), (fs1 + 6, -0.16)):
    y = 0.25 * (x * x) / 0.15 - 0.006
    sword.location = C + Vector((x, y, -0.01)) - q_s @ Vector((0, 0, CONT)); sword.keyframe_insert('location', frame=fr)
for fc in rc._fcurves(sword.animation_data.action):
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
for o in [sword] + list(sword.children_recursive): rc.show(o, 1, False); rc.show(o, fs0 - 6, True); rc.show(o, fs1 + 7, False)
for k, fr in enumerate(range(fs0, fs1, 3)):
    x = 0.09 - 0.18 * (fr - fs0) / (fs1 - fs0)
    ar.sparks(C + Vector((x, 0.25 * x * x / 0.15 - 0.008, -0.01)), fr, n=5, seed=60 + k, direction=(-0.6, -1, 0.4), speed=0.12, life=6, size=0.0007)
# a sharp point forces the rings apart on "push them apart"
pt = ar.arrow('bodkin')
fp0, fp1 = F('2:sharp'), F('2:apart') + 6
ar.fly(pt, [(fp0 - 4, C + Vector((0.012, -0.45, 0.004))), (F('2:push'), C + Vector((0.012, -0.012, 0.004))), (fp1, C + Vector((0.012, 0.035, 0.004)))], linear=False)
for o in [pt] + list(pt.children): rc.show(o, 1, False); rc.show(o, fp0 - 4, True); rc.show(o, F('3:start'), False)
mail.spread(F('2:push'), fp1, (0.012, 0.004), radius=0.02, push=0.009)

# ================================================================ cameras ===========================================
K = Vector((0, 0, 0))
side = rd.cross(Vector((0, 0, 1))).normalized()
if side.dot(Vector((1, 0, 0))) < 0: side = -side
def BP(cue):
    fr = F(cue); fc = rc._fcurves(bullet.animation_data.action)
    return Vector([next(c for c in fc if c.data_path == 'location' and c.array_index == i).evaluate(fr) for i in range(3)])
ballmid = MZ + (STOP - MZ) * 0.55
plan = [
    # 1. the knight in his armour, a slow push in
    (0, [(0, (0.35, -3.3, 1.35), (0.0, 0, 1.12)), ('1:someone', (0.25, -2.6, 1.35), (0.0, 0, 1.18))], {'lens': 40, 'fstop': 4}),
    # 2. over the gunsmith's shoulder: he fires
    ('1:someone', [('1:someone', tuple(SH + Vector((0.30, -1.25, 0.22))), tuple(CH + Vector((0, 0, -0.15)))), ('1:gun', tuple(SH + Vector((0.28, -1.10, 0.20))), tuple(CH + Vector((0, 0, -0.15))))], {'lens': 35, 'fstop': 8}),
    # 3. riding beside the ball in slow motion; it hangs in the air in front of the steel
    ('1:gun', [('1:gun', tuple(ballmid + Vector((0.35, -0.05, 0.10))), tuple(ballmid)), ('1:steel', tuple(STOP + Vector((0.32, -0.22, 0.06))), tuple(STOP + (CH - STOP) * 0.5)),
               ('2:start', tuple(STOP + Vector((0.20, -0.30, 0.02))), tuple(STOP + (CH - STOP) * 0.5))], {'lens': 50, 'fstop': 2.8}),
    # 4. macro on the mail; the blade slides, the point pushes
    ('2:start', [('2:start', tuple(C + Vector((0.10, -0.42, 0.09))), tuple(C)), ('2:blade', tuple(C + Vector((0.02, -0.30, 0.05))), tuple(C)),
                 ('2:sharp', tuple(C + Vector((0.13, -0.20, 0.05))), tuple(C + Vector((0.012, 0, 0.004)))), ('3:start', tuple(C + Vector((0.10, -0.15, 0.04))), tuple(C + Vector((0.012, 0, 0.004))))], {'lens': 60, 'fstop': 5.6}),
    # 5. the knight, the hammer hit spreading over the chest
    ('3:start', [('3:start', (0.55, -1.9, 1.40), (0.0, 0, 1.25)), ('3:hit', (0.40, -1.35, 1.38), tuple(CH)), ('3:good', (0.32, -1.2, 1.36), tuple(CH))], {'lens': 45, 'fstop': 4}),
    # 6. from the side as the arrows glance off
    ('3:good', [('3:good', (-0.95, -1.05, 1.45), tuple(CH)), ('4:start', (-0.85, -0.95, 1.40), tuple(CH))], {'lens': 40, 'fstop': 5.6}),
    # 7. the proof test: the stand and the gunsmith
    ('4:start', [('4:start', tuple(SB + Vector((1.9, -1.6, 1.45))), tuple(B + Vector((-0.4, -2.0, 1.1)))), ('4:shot', tuple(SB + Vector((1.5, -1.0, 1.40))), tuple(B + Vector((-0.2, -1.8, 1.1))))], {'lens': 30, 'fstop': 8}),
    # 8. the dent on the plate, then the proof mark
    ('4:prove', [('4:prove', tuple(P1 + Vector((0.32, -0.80, 0.18))), tuple(P1)), ('4:proof', tuple(P1 + Vector((0.14, -0.50, 0.08))), tuple(P1)), ('5:start', tuple(P1 + Vector((0.10, -0.42, 0.06))), tuple(P1))], {'lens': 50, 'fstop': 4}),
    # 9. bulletproof: a slow orbit, then the slow ball flattens and drops
    ('5:start', [('5:start', tuple(P1 + Vector((-0.40, -0.70, 0.16))), tuple((P1 + P2) / 2)), ('5:slow', tuple(P2 + Vector((0.55, -0.62, 0.08))), tuple(P2)),
                 ('5:worked', tuple(P2 + Vector((0.42, -0.58, 0.0))), tuple(P2 + Vector((0, 0, -0.10)))), ('6:start', tuple(P2 + Vector((0.40, -0.62, -0.02))), tuple(P2 + Vector((0, 0, -0.12))))], {'lens': 50, 'fstop': 4}),
    # 10. the rifle, then riding beside its bullet
    ('6:start', [('6:start', tuple(RM + Vector((0.45, -0.75, 0.18))), tuple(RM + rd * 0.35)), ('6:modern', tuple(RM + Vector((0.40, -0.55, 0.12))), tuple(RM + rd * 0.6))]
                + [(cue, tuple(BP(cue) + side * 0.32 - rd * 0.12 + Vector((0, 0, 0.05))), tuple(BP(cue))) for cue in ('6:rifle', '6:twice', '6:fast', '6:fast+0.3')], {'lens': 45, 'fstop': 3.5}),
    # 11. behind the plate: it punches straight through
    ('6:fast+0.25', [('6:fast+0.25', tuple(P3 + rd * 0.75 + Vector((0.30, 0.0, 0.12))), tuple(P3)), ('6:through', tuple(P3 + rd * 0.60 + Vector((0.25, 0.0, 0.10))), tuple(P3)),
                 (S.end, tuple(P3 + rd * 0.50 + Vector((0.20, 0.0, 0.08))), tuple(P3))], {'lens': 45, 'fstop': 4}),
]
cams = rc.shots(S, plan)
rc.save('scene.blend')
