"""build.py: Could Everyone's Toenails Build an Island? (6 Dec 2026). Our own beats on one sunny beach (a real HDRI):
a barefoot man and a toenail clipper (set A), a glass tank of water on a table (set B), two drained Olympic pools on a
concrete deck that fill with clippings (set D), and the sea with Manhattan's outline at 1:1000 (set E).
Every action sits on its spoken word."""
import bpy, os, sys, math, random
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.environ.get('REALCAST_ENGINE', os.path.expanduser('~/.claude/skills/realcast/blender')))
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.getcwd())
import rc, nails as nl

S = rc.Story('timeline.json'); F = S.f
sc = rc.scene(S, look='sky', floor=False)
rc.hdri_world('~/.realcast/assets/hdris/spiaggia_di_mondello/spiaggia_di_mondello_4k.hdr', turn=60, sun_energy=4.0)
rc.vignette(0.22); rc.grade(1.15)
FNT = nl.font()


def at(frame):
    sc.frame_set(frame); bpy.context.view_layer.update()


def bone(person, name, tail=True):
    pb = person.rig.pose.bones[name]
    return person.rig.matrix_world @ (pb.tail if tail else pb.head)


def fly(ob, keys, spin=None, linear=False):
    for fr, p in keys:
        ob.location = p; ob.keyframe_insert('location', frame=fr)
    if spin:
        (f0, r0), (f1, r1) = spin
        ob.rotation_euler = r0; ob.keyframe_insert('rotation_euler', frame=f0)
        ob.rotation_euler = r1; ob.keyframe_insert('rotation_euler', frame=f1)
    if linear:
        for fc in rc._fcurves(ob.animation_data.action):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'


def vis(ob, a, b=None):
    rc.show(ob, 1, False); rc.show(ob, a, True)
    if b: rc.show(ob, b, False)


def lab(text, p, size, a, b, face, m=None, name=None, up=(0, 0, 1)):
    m = m or WHITE
    return nl.label(text, tuple(p), size, m, a, b, name or ('lab-' + text[:12]), face=tuple(face), font=FNT, up=up)


# ================================================================ set A: the barefoot man on the beach ===============
man = rc.Person('man', at=(0, 0, 0), outfit=['male_casualsuit01'])
REST = rc.merge('relaxed', {'spine02': (0, 0, 0), 'spine03': (0, 0, 0), 'neck01': (0, 0, 0), 'head': (0, 0, 0)}, rc.fingers('R', .2), rc.fingers('L', .2))
man.pose(1, REST, ease=0); man.face(1, {})
WHITE = rc.mat('label', (1, 1, 1), emit=(1, 1, 1), emit_strength=1.4)
GOLD = nl.glow('gold', (1.0, 0.80, 0.20), 5.0)
KER = nl.keratin()
at(1)
TOE = bone(man, 'toe1-2.R')                                   # the right big toe's tip
TOES = [bone(man, f'toe{k}-{2 if k == 1 else 3}.{s}') for s in ('R', 'L') for k in range(1, 6)]
print('big toe', TOE)

# beat 1: the clipper snaps on "toenails", a crescent springs off
clip_root, hinge, lever = nl.clipper()
clip_root.location = TOE + Vector((0.0, -0.004, 0.006)); clip_root.rotation_euler = (0, 0, math.radians(90))
nl.snap(hinge, lever, F('1:toenails'))
vis(clip_root, F('1:clipped') - 6, F('1:threw'))
for o in clip_root.children_recursive: vis(o, F('1:clipped') - 6, F('1:threw'))
c0 = nl.clipping('clip-big', KER, big=True, seed=1)
c0.rotation_euler = (0, 0, 0)
fs = F('1:toenails')
fly(c0, [(1, TOE + Vector((0, -0.002, 0.007))), (fs, TOE + Vector((0, -0.002, 0.007))), (fs + 6, TOE + Vector((0.025, -0.05, 0.05))),
         (fs + 16, TOE + Vector((0.05, -0.10, -0.02)))],
    spin=((fs, (0, 0, 0)), (fs + 16, (3.5, 1.2, 2.0))))
vis(c0, 1, F('1:threw'))

# he turns to the sea and throws a handful on "threw"
ft = F('1:threw')
man.pose(ft - 14, {'turn': 0}, ease=0)
man.pose(ft - 13, {'turn': 180}, ease=0)
man.pose(ft - 13, rc.merge('relaxed', {'upperarm01.R': (-25, 0, 45), 'lowerarm01.R': (20, 0, 0)}, rc.fingers('R', .7)), ease=0)
man.pose(ft + 3, rc.merge({'upperarm01.R': (115, 0, 40), 'lowerarm01.R': (5, 0, 0)}, rc.fingers('R', .05)), ease=10)
man.pose(F('1:could'), REST, ease=10)
at(ft + 2)
REL = bone(man, 'wrist.R')
rnd = random.Random(3)
small_me = [nl.clipping_mesh(f'cm{k}', width=0.008 + 0.002 * (k % 2), length=0.0016, thick=0.0007, arc=125, seed=k) for k in range(4)]
big_me = [nl.clipping_mesh(f'cb{k}', width=0.017, length=0.0024, thick=0.0012, arc=110, seed=10 + k) for k in range(2)]
for k in range(34):
    me = big_me[k % 2] if k < 4 else small_me[k % 4]
    ob = bpy.data.objects.new(f'thrown{k}', me); sc.collection.objects.link(ob); ob.data.materials.append(KER)
    v = Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(1.0, 1.7), rnd.uniform(0.5, 1.1)))
    p0 = REL + Vector((rnd.uniform(-.03, .03), rnd.uniform(-.03, .03), rnd.uniform(-.03, .03)))
    keys = []
    for i in range(0, 31, 3):                                   # slow motion: 30 frames = 0.4 s of real time
        t = i / 30 * 0.55
        keys.append((ft + 2 + i, p0 + v * t + Vector((0, 0, -4.9 * t * t))))
    fly(ob, keys, spin=((ft + 2, (rnd.random() * 6, rnd.random() * 6, 0)), (ft + 32, (rnd.random() * 9, rnd.random() * 9, rnd.random() * 4))), linear=True)
    ob.scale = (3.0,) * 3
    vis(ob, ft + 2, F('2:start'))

# "could they build an island?": a ghost island out on the sea
ghost_m = nl.pile_material('ghost', scale=3, col=(0.95, 0.90, 0.78))
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1, location=(0, 160, -4.0)); ghost = bpy.context.object
ghost.data.materials.append(ghost_m)
for fr, z in ((F('1:could') - 2, 0.01), (F('1:island') + 4, 7.0)):
    ghost.scale = (45, 22, z); ghost.keyframe_insert('scale', frame=fr)
vis(ghost, F('1:could') - 2, F('2:start'))
q = lab('ISLAND?', (0, 160, 13), 7.0, F('1:island'), F('2:start'), (0.4, -2.0, 1.6))

# ================================================================ set B: the glass tank on the table =================
TB = Vector((-7.0, 6.0, 0.0))
TOP = nl.table(TB)
print('table top', TOP)
TW, TD, TH = 0.30, 0.18, 0.32
glass, frame = nl.tank(TB + Vector((0, 0, TOP)), TW, TD, TH)
WL = TOP + 0.26                                               # water level
water = nl.box('water', (TW - 0.01, TD - 0.01, 0.26 - 0.006), TB + Vector((0, 0, TOP + 0.004 + (0.26 - 0.006) / 2)), nl.water_mat())
c1 = nl.clipping('clip-tank', KER, big=True, seed=4); c1.scale = (2.2, 2.2, 2.2)   # a little bigger so it reads
f_in = F('2:float')
fly(c1, [(F('2:start'), TB + Vector((0.01, 0, WL + 0.16))), (f_in, TB + Vector((0.0, 0, WL + 0.002))),
         (F('2:keratin'), TB + Vector((-0.015, 0.0, WL - 0.06))), (F('2:water'), TB + Vector((0.01, 0.0, WL - 0.15))),
         (F('2:sinks'), TB + Vector((0.0, 0.0, TOP + 0.007))), (F('3:start'), TB + Vector((0.0, 0.0, TOP + 0.006)))],
    spin=((F('2:start'), (0.3, 0.2, 0)), (F('2:sinks'), (0.0, 0.0, 1.4))))
vis(c1, 1)
bub_m = rc.mat('bubble', (1, 1, 1), rough=0.0, alpha=0.35)
for k in range(9):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.0012 + 0.0008 * (k % 3)); b = bpy.context.object
    b.data.materials.append(bub_m)
    x0 = rnd.uniform(-0.02, 0.02)
    fly(b, [(f_in + k, TB + Vector((x0, 0.0, WL - 0.03 - 0.004 * k))), (f_in + 25 + k, TB + Vector((x0 * 1.6, 0.0, WL - 0.002)))])
    vis(b, f_in + k, f_in + 26 + k)
CAMB = TB + Vector((0.05, -0.50, TOP + 0.19))
lab('NAIL 1.34', TB + Vector((-0.105, -0.02, WL + 0.03)), 0.022, F('2:keratin'), F('3:start'), CAMB)
lab('WATER 1.00', TB + Vector((0.095, -0.02, WL - 0.12)), 0.022, F('2:water'), F('3:start'), CAMB)

# ================================================================ beat 3: 8 billion people, ten toes, the count ====
man.pose(F('2:start') - 1, {'turn': 180}, ease=0)
man.pose(F('2:start'), {'turn': 0}, ease=0)
man.pose(F('2:start'), REST, ease=0)
CAM6 = Vector((0.5, -3.3, 1.35))
lab('8 BILLION PEOPLE', (0, 0, 2.15), 0.17, F('3:billion'), F('3:ten'), CAM6)
for k, p in enumerate(TOES):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.006 if k % 5 == 0 else 0.0042,
                                         location=p + Vector((0, 0.002, 0.009))); d = bpy.context.object
    d.data.materials.append(GOLD); rc.pop(d, F('3:ten') + int(k * 1.6), F('3:that'))
CAMT = Vector((0.0, -0.80, 0.46))
lab('x 10', (0, -0.12, 0.17), 0.05, F('3:each'), F('3:that'), CAMT)

# the count: clippings rain past the camera, the counter climbs to 82 billion
RC = Vector((14.0, -6.0, 0.0))                                 # an open patch of sand
for k in range(380):
    me = big_me[k % 2] if k % 5 == 0 else small_me[k % 4]
    ob = bpy.data.objects.new(f'rain{k}', me); sc.collection.objects.link(ob); ob.data.materials.append(KER)
    x, y = rnd.uniform(-0.9, 0.9), rnd.uniform(-0.8, 1.2)
    f0 = F('3:that') - 20 + rnd.randint(0, int(F('4:start') - F('3:that')))
    top, bot = 2.6 + rnd.uniform(0, 0.6), 0.002
    dur = rnd.randint(28, 42)
    fly(ob, [(f0, RC + Vector((x, y, top))), (f0 + dur, RC + Vector((x + rnd.uniform(-.1, .1), y, bot)))],
        spin=((f0, (rnd.random() * 6, rnd.random() * 6, 0)), (f0 + dur, (rnd.random() * 12, rnd.random() * 12, rnd.random() * 6))), linear=True)
    rc.show(ob, 1, False); rc.show(ob, f0, True)
    rc.show(ob, F('4:start'), False); ob.scale = (2.2,) * 3
CAMR = RC + Vector((0.0, -1.2, 0.55))
cnt = ['10', '1,000', '100,000', '10,000,000', '1,000,000,000', '20,000,000,000', '50,000,000,000', '82,000,000,000']
c_a, c_b = F('3:eighty'), F('3:clippings')
for i, t in enumerate(cnt):
    a = c_a + int((c_b - c_a) * i / len(cnt)); b = c_a + int((c_b - c_a) * (i + 1) / len(cnt)) if i < len(cnt) - 1 else F('4:start')
    lab(t, RC + Vector((0, 1.6, 1.55)), 0.16 if i < len(cnt) - 1 else 0.19, a, b, CAMR, name=f'count{i}')
lab('2,000 TONNES', RC + Vector((0, 1.6, 1.25)), 0.13, F('3:thousand'), F('4:start'), CAMR, m=GOLD)

# ================================================================ set D: two drained Olympic pools ==================
PA = Vector((300.0, 0.0, 0.0)); PB = Vector((300.0, 31.0, 0.0))
holes = [(c.x - 25.3, c.x + 25.3, c.y - 12.8, c.y + 12.8) for c in (PA, PB)]
deck = nl.deck('deck', 150, 450, -130, 160, holes, nl.concrete('deck-concrete'), z=-0.001)
poolA, loA, hiA = nl.olympic_pool(PA, 'poolA'); poolB, loB, hiB = nl.olympic_pool(PB, 'poolB')
PILE = nl.pile_material('pile', scale=60)
def fill(c, f0, f1, name, top=-0.12):
    o = nl.box(name, (50.0, 25.0, 2.0), c + Vector((0, 0, -1.0)), PILE)
    vs = o.data.vertices                                          # recentre: x, y about 0, z from 0 to 2
    cx = sum(v.co.x for v in vs) / len(vs); cy = sum(v.co.y for v in vs) / len(vs); z0 = min(v.co.z for v in vs)
    for v in vs: v.co.x -= cx; v.co.y -= cy; v.co.z -= z0
    o.data.update()
    o.location = c + Vector((0, 0, -2.0))
    for fr, z in ((f0, 0.001), (f1, (2.0 + top) / 2.0)):
        o.scale = (1, 1, z); o.keyframe_insert('scale', frame=fr)
    return o
fillA = fill(PA, F('4:pile'), F('4:up') + 14, 'fillA')
fillB = fill(PB, F('4:two') - 2, F('4:pools') + 8, 'fillB')
# real clippings strewn over the corner the closing shot sees
coll = nl.variants(KER, n=6)
bpy.ops.mesh.primitive_plane_add(size=1, location=PA + Vector((-8.0, -8.5, -0.115))); patch = bpy.context.object
patch.scale = (12.0, 8.0, 1); bpy.ops.object.transform_apply(scale=True)
patch.data.materials.append(PILE); nl.scatter(patch, coll, 2600, scale=1.15, seed=9, name='strew')
vis(patch, F('7:start') - 2)
lab('2 OLYMPIC POOLS', (300, 15.5, 9.0), 4.2, F('4:olympic'), F('5:start'), (300 - 34, -46, 44))

# the man goes to the pool for part 4 (for scale) and the ending, the beach for part 6
EDGE = PA + Vector((-8.0, -13.25, 0.06))
man.pose(F('4:start') - 3, {'loc': tuple(EDGE), 'turn': 180}, ease=0)
man.pose(F('4:start') - 4, {'loc': (0, 0, 0), 'turn': 0}, ease=0)
man.pose(F('6:start') - 3, {'loc': (0, 0, 0), 'turn': 0}, ease=0)
man.pose(F('6:start') - 4, {'loc': tuple(EDGE), 'turn': 180}, ease=0)
man.pose(F('7:start') - 3, {'loc': tuple(EDGE), 'turn': 180}, ease=0)
man.pose(F('7:start') - 4, {'loc': (0, 0, 0), 'turn': 0}, ease=0)

# ================================================================ set E: the sea and Manhattan at 1:1000 ============
E = Vector((2000.0, 0.0, 0.0))
nl.sea(E + Vector((0, 0, -0.01)), 900, 'sea', wave=0.25, wave_scale=0.25)
pts = nl.manhattan(0.001)
cen = sum(pts, Vector()) / len(pts)
pts = [p - cen for p in pts]
line = nl.outline('manhattan', pts, E + Vector((0, 0, 0.03)), 0.05, GOLD)
rc.pop(line, F('5:start') + 3)
isl_m = nl.pile_material('island-pile', scale=8, col=(0.92, 0.86, 0.72))
isl = nl.polygon('island', pts, E + Vector((0, 0, 0.012)), isl_m)
for fr, s in ((1, 0.0), (F('5:save') - 1, 0.0), (F('5:save'), 0.004), (F('5:years') + 6, 1.0)):
    isl.scale = (s, s, 1); isl.keyframe_insert('scale', frame=fr)
dot = bpy.data.objects.new('two-pools', None)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.09, location=E + Vector((0, 0, 0.05))); dot = bpy.context.object
dot.data.materials.append(GOLD); rc.pop(dot, F('5:island'), F('5:save'))
bpy.ops.mesh.primitive_torus_add(major_radius=0.55, minor_radius=0.04, location=E + Vector((0, 0, 0.05))); ring = bpy.context.object
ring.data.materials.append(GOLD); rc.pop(ring, F('5:island'), F('5:save'))
CAME = E + Vector((0.0, -9.0, 30.0))
lab('2 POOLS', E + Vector((0, 1.6, 1.0)), 1.1, F('5:island'), F('5:save'), CAME, up=(0, 1, 0))
lab('MANHATTAN', E + Vector((0, 11.5, 1.0)), 1.5, F('5:manhattan'), F('6:start'), CAME, up=(0, 1, 0))
lab('1 M TALL', E + Vector((0, -11.0, 1.0)), 1.3, F('5:meter'), F('5:save'), CAME, up=(0, 1, 0))
years = [1, 50, 120, 200, 300, 400, 520, 640, 760, 880, 1000]
y_a, y_b = F('5:save'), F('5:years')
for i, y in enumerate(years):
    a = y_a + int((y_b - y_a) * i / len(years)); b = y_a + int((y_b - y_a) * (i + 1) / len(years)) if i < len(years) - 1 else F('6:start')
    lab(f'YEAR {y:,}' + ('+' if i == len(years) - 1 else ''), E + Vector((0, -11.0, 1.0)), 1.4, a, b, CAME, m=GOLD if i == len(years) - 1 else WHITE, name=f'year{i}', up=(0, 1, 0))

# ================================================================ beat 6: toenails grow slowly =====================
man.pose(F('6:start') - 3, REST, ease=0)
man.pose(F('6:start'), rc.merge(REST, {'neck01': (18, 0, 0), 'head': (12, 0, 0)}), ease=0)
man.pose(F('6:toenails'), REST, ease=8)
man.face(F('6:slow'), {'browInnerUp': .5, 'mouthPressLeft': .3, 'mouthPressRight': .3}); man.face(F('6:toenails'), {})
at(F('6:start') + 2)
TOE6 = bone(man, 'toe1-2.R'); tip_h = bone(man, 'finger2-3.R', False); TIP = bone(man, 'finger2-3.R')
fdir = (TIP - tip_h).normalized()
grow_toe = nl.clipping('grow-toe', GOLD, big=True, seed=7)
grow_toe.location = TOE6 + Vector((0, -0.002, 0.004)); grow_toe.rotation_euler = (0, 0, math.radians(180))
grow_fin = bpy.data.objects.new('grow-fin', nl.clipping_mesh('grow-fin', width=0.0115, length=0.0035, thick=0.0008, arc=120))
sc.collection.objects.link(grow_fin); grow_fin.data.materials.append(GOLD)
grow_fin.rotation_mode = 'QUATERNION'
side = Vector((1, 0, 0))
nrm = fdir.cross(side).normalized()
grow_fin.rotation_quaternion = Matrix((side, fdir, -nrm)).transposed().to_quaternion()
grow_fin.location = TIP + fdir * 0.0006
for ob, fa, fb in ((grow_toe, F('6:grow'), F('6:month')), (grow_fin, F('6:less'), F('6:fingernails'))):
    for fr, s in ((1, 0.001), (fa, 0.001), (fb, 1.0)):
        ob.scale = (1, s, 1); ob.keyframe_insert('scale', frame=fr)
    vis(ob, fa - 1, F('7:start'))
lab('1.6 MM A MONTH', TOE6 + Vector((0.012, -0.02, 0.05)), 0.0068, F('6:half'), F('6:less'), TOE6 + Vector((0.07, -0.19, 0.09)))
lab('3.5 MM A MONTH', TIP + Vector((0.02, -0.02, 0.06)), 0.011, F('6:fast'), F('7:start'), TIP + Vector((0.09, -0.17, 0.02)))

# ================================================================ beat 7: about to dive in =========================
f7 = F('7:start')
man.pose(f7 - 3, REST, ease=0)
DIVE = {'upperarm01.R': (150, 0, 20), 'upperarm01.L': (150, 0, -20), 'lowerarm01.R': (5, 0, 0), 'lowerarm01.L': (5, 0, 0),
        'spine03': (18, 0, 0), 'spine02': (10, 0, 0), 'neck01': (-8, 0, 0)}
man.pose(F('7:just'), rc.merge(REST, DIVE, rc.fingers('R', .05), rc.fingers('L', .05)), ease=14)
man.pose(F('7:swim') + 4, rc.merge({'spine03': (-6, 0, 0), 'spine02': (-4, 0, 0), 'neck01': (5, 0, 0)},
                                   {'upperarm01.R': (40, 0, 35), 'upperarm01.L': (40, 0, -35), 'lowerarm01.R': (60, 0, 0), 'lowerarm01.L': (60, 0, 0)}), ease=8)
man.face(F('7:pool'), {'mouthSmileLeft': .4, 'mouthSmileRight': .4})
man.face(F('7:swim') + 2, {'noseSneerLeft': .7, 'noseSneerRight': .7, 'mouthUpperUpLeft': .5, 'mouthUpperUpRight': .5,
                           'browDownLeft': .6, 'browDownRight': .6, 'eyeSquintLeft': .5, 'eyeSquintRight': .5})

# ================================================================ cameras ===========================================
H = Vector((0, 0, 1.0))
plan = [
    # 1. the man on the beach, the sea behind him, a slow push in
    (0, [(0, (0.55, -3.6, 1.45), (0, 0, 1.15)), ('1:clipped-0.12', (0.35, -2.7, 1.45), (0, 0, 1.2))], {'lens': 38, 'fstop': 4}),
    # 2. macro: the clipper on his big toe, it snaps
    ('1:clipped-0.12', [('1:clipped-0.12', tuple(TOE + Vector((0.09, -0.17, 0.065))), tuple(TOE + Vector((0, -0.01, 0.0)))),
                        ('1:threw-0.1', tuple(TOE + Vector((0.07, -0.15, 0.055))), tuple(TOE + Vector((0, -0.02, 0.0))))], {'lens': 50, 'fstop': 5.6, 'clip': 0.004}),
    # 3. over his shoulder as he throws a handful at the sea
    ('1:threw-0.1', [('1:threw-0.1', (0.55, -0.85, 1.65), (0.15, 3.0, 1.3)), ('1:could-0.1', (0.5, -0.2, 1.6), (0.1, 5.0, 0.8))], {'lens': 26, 'fstop': 4}),
    # 4. the sea: could they build an island?
    ('1:could-0.1', [('1:could-0.1', (0.4, -2.0, 1.6), (0, 160, 3.0)), ('2:start-0.1', (0.4, -1.2, 1.6), (0, 160, 3.0))], {'lens': 40, 'fstop': 11}),
    # 5. the tank: it does not float, it sinks
    ('2:start-0.1', [('2:start-0.1', tuple(CAMB + Vector((0, -0.05, 0.03))), tuple(TB + Vector((0, 0, WL + 0.02)))),
                     ('2:keratin', tuple(CAMB), tuple(TB + Vector((0, 0, WL - 0.05)))), ('3:start-0.1', tuple(CAMB + Vector((0.02, 0.04, -0.04))), tuple(TB + Vector((0, 0, TOP + 0.08))))],
     {'lens': 26, 'fstop': 6.3, 'clip': 0.01}),
    # 6. 8 billion people
    ('3:start-0.1', [('3:start-0.1', tuple(CAM6), (0, 0, 1.35)), ('3:ten-0.1', tuple(CAM6 + Vector((0, 0.4, 0))), (0, 0, 1.4))], {'lens': 32, 'fstop': 5.6}),
    # 7. ten toes
    ('3:ten-0.1', [('3:ten-0.1', tuple(CAMT), (0, -0.14, 0.06)), ('3:that-0.1', tuple(CAMT + Vector((0, 0.08, -0.02))), (0, -0.14, 0.06))], {'lens': 22, 'fstop': 6.3, 'clip': 0.01}),
    # 8. the rain and the count
    ('3:that-0.1', [('3:that-0.1', tuple(CAMR), tuple(RC + Vector((0, 1.6, 1.25)))), ('4:start-0.1', tuple(CAMR + Vector((0, 0.25, 0.05))), tuple(RC + Vector((0, 1.6, 1.3))))],
     {'lens': 30, 'fstop': 4}),
    # 9. pool A from the air, filling
    ('4:start-0.1', [('4:start-0.1', (300 - 22, -30, 22), tuple(PA + Vector((0, 0, -1.5)))), ('4:two-0.1', (300 - 26, -34, 26), tuple(PA + Vector((0, 2, -1.0))))], {'lens': 30, 'fstop': 11}),
    # 10. pull back: two pools
    ('4:two-0.1', [('4:two-0.1', (300 - 30, -40, 36), (300, 13, -1)), ('5:start-0.1', (300 - 34, -46, 44), (300, 15.5, -1))], {'lens': 30, 'fstop': 11}),
    # 11. the sea from high above: Manhattan's outline, the two pools a speck
    ('5:start-0.1', [('5:start-0.1', tuple(E + Vector((0, -4.0, 16.0))), tuple(E)), ('5:everyone-0.1', tuple(CAME), tuple(E))], {'lens': 32, 'fstop': 11}),
    # 12. a thousand years of saving fills it
    ('5:everyone-0.1', [('5:everyone-0.1', tuple(CAME), tuple(E)), ('6:start-0.1', tuple(CAME + Vector((0, -2.0, 3.0))), tuple(E))], {'lens': 32, 'fstop': 11}),
    # 13. the man looks down at his feet
    ('6:start-0.1', [('6:start-0.1', (0.4, -2.0, 1.55), (0, 0, 1.25)), ('6:toenails-0.1', (0.3, -1.6, 1.4), (0, -0.1, 0.6))], {'lens': 35, 'fstop': 4}),
    # 14. the big toe: 1.6 mm a month
    ('6:toenails-0.1', [('6:toenails-0.1', tuple(TOE6 + Vector((0.09, -0.21, 0.10))), tuple(TOE6)), ('6:less-0.1', tuple(TOE6 + Vector((0.06, -0.17, 0.08))), tuple(TOE6))],
     {'lens': 50, 'fstop': 6.3, 'clip': 0.005}),
    # 15. the fingertip: 3.5 mm a month
    ('6:less-0.1', [('6:less-0.1', tuple(TIP + Vector((0.17, -0.30, 0.10))), tuple(TIP + Vector((0.01, 0, 0.03)))), ('7:start-0.1', tuple(TIP + Vector((0.14, -0.26, 0.09))), tuple(TIP + Vector((0.01, 0, 0.03))))],
     {'lens': 50, 'fstop': 11, 'clip': 0.005}),
    # 16. at the pool full of clippings: about to dive, then not
    ('7:start-0.1', [('7:start-0.1', tuple(EDGE + Vector((3.4, 2.4, 1.9))), tuple(EDGE + Vector((-0.2, -0.3, 0.9)))),
                     ('7:just', tuple(EDGE + Vector((2.7, 1.9, 1.75))), tuple(EDGE + Vector((-0.1, -0.2, 1.1)))),
                     (S.end, tuple(EDGE + Vector((2.4, 1.6, 1.7))), tuple(EDGE + Vector((-0.1, -0.2, 1.2))))], {'lens': 30, 'fstop': 5.6}),
]
cams = rc.shots(S, plan)
rc.save('scene.blend')
