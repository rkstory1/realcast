"""build.py: Could You Tell If You Fired the Blank? (7 Dec 2026). Our own beats on one open field (a real HDRI): a row of
five riflemen seen from behind and the side, never a target (set A), a table of cartridges (set B), a rack of twelve
rifles for 1945 (set R) and a test bench where a live rifle and a blank fire side by side (set C)."""
import bpy, os, sys, math, random, json
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.environ.get('REALCAST_ENGINE', os.path.expanduser('~/.claude/skills/realcast/blender')))
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.getcwd())
import rc, armor as ar, nails as nl

S = rc.Story('timeline.json'); F = S.f
sc = rc.scene(S, look='sky', floor=False)
rc.hdri_world('~/.realcast/assets/hdris/belfast_open_field/belfast_open_field_4k.hdr', turn=0, sun_energy=4.0)
rc.vignette(0.22); rc.grade(1.15)
FNT = nl.font()


def at(frame):
    sc.frame_set(frame); bpy.context.view_layer.update()


def vis(ob, a, b=None):
    rc.show(ob, 1, False); rc.show(ob, a, True)
    if b: rc.show(ob, b, False)


def lab(text, p, size, a, b, face, m=None, name=None, up=(0, 0, 1)):
    return nl.label(text, tuple(p), size, m or WHITE, a, b, name or ('lab-' + text[:12]), face=tuple(face), font=FNT, up=up)


# ---------------------------------------------------------------- the rifle, once, shown many times as instances
src = rc.model('bolt_action_rifle_7_62')
RIFLE = bpy.data.collections.new('rifle')
for o in [src] + list(src.children_recursive):
    for c in list(o.users_collection): c.objects.unlink(o)
    RIFLE.objects.link(o)
MZL = Vector((0.60, -0.007, 0.035))                     # the muzzle in the rifle's own space (+X forward, butt at -0.635)


def rifle(name):
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = RIFLE
    sc.collection.objects.link(e); e.rotation_mode = 'QUATERNION'
    return e


WHITE = None

# ================================================================ set A: the row of five riflemen =====================
A = json.load(open('aim.json'))
a1, a2, a3, a4 = A['R']; b1, b2, b3, b4 = A['L']
AIM = rc.merge('relaxed', {'upperarm01.R': (a1, a2, a3), 'lowerarm01.R': (a4, 0, 0), 'upperarm01.L': (b1, b2, b3), 'lowerarm01.L': (b4, 0, 0),
                           'spine03': (0, 0, 0), 'neck01': (10, 0, 8), 'head': (10, -6, 10)}, rc.fingers('R', .7), rc.fingers('L', .7))
AX = Vector(A['AX']); BUTT0 = Vector(A['BUTT'])
XS = (-2.2, -1.1, 0.0, 1.1, 2.2)
OLIVE = [(0.10, 0.12, 0.07), (0.11, 0.12, 0.08), (0.09, 0.11, 0.07), (0.12, 0.13, 0.08), (0.10, 0.11, 0.07)]
men, guns = [], []
for i, x in enumerate(XS):
    m = rc.Person('man', at=(x, 0, 0), turn=180, shirt=OLIVE[i], pants=(0.05, 0.05, 0.04), name=f'shooter{i}',
                  height=0.5 + 0.04 * ((i * 3) % 5 - 2), weight=0.45 + 0.05 * (i % 3))
    m.pose(1, AIM, ease=0); m.face(1, {'browDownLeft': .3, 'browDownRight': .3, 'eyeSquintRight': .4})
    men.append(m)
WHITE = rc.mat('label', (1, 1, 1), emit=(1, 1, 1), emit_strength=1.4)
GOLD = nl.glow('gold', (1.0, 0.78, 0.18), 6.0)
ORANGE = nl.glow('orange', (1.0, 0.45, 0.10), 7.0)
at(1)
for i, m in enumerate(men):
    sh = m.world('upperarm01.R')
    butt = sh + (BUTT0 - Vector((0.19, 0.018, 1.423))) * 1.0 if False else Vector((m.rig.location.x, 0, 0)) + BUTT0
    # the search was done on the default man; re-anchor the butt on this man's own shoulder
    butt = sh + Vector((-0.05, 0.06, 0.0))
    g = rifle(f'gun{i}'); g.rotation_quaternion = AX.to_track_quat('X', 'Z'); g.location = butt + AX * 0.635
    bpy.context.view_layer.update(); mw = g.matrix_world.copy()
    g.parent = m.rig; g.parent_type = 'BONE'; g.parent_bone = 'wrist.R'; bpy.context.view_layer.update(); g.matrix_world = mw
    guns.append(g)
at(1)
SHOULDER = men[2].world('upperarm01.R') + Vector((-0.05, 0.06, 0.0))


def fire(i, frame, size=0.14, kick=1.0):
    """man i fires on frame: muzzle flash and smoke from his rifle, and the kick rocks his shoulders back"""
    at(frame)
    mz = guns[i].matrix_world @ MZL; d = (guns[i].matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    ar.flash(mz, d, frame, size=size)
    m = men[i]
    m.pose(frame, {'spine03': (0, 0, 0), 'neck01': (10, 0, 8)}, ease=1)
    m.pose(frame + 2, {'spine03': (-5 * kick, 0, 3 * kick), 'neck01': (4, 0, 8)}, ease=2)
    m.pose(frame + 12, {'spine03': (0, 0, 0), 'neck01': (10, 0, 8)}, ease=10)


for i in range(5):
    fire(i, F('3:shot') + (0, 1, 0, 2, 1)[i])
fire(2, F('5:fires'), size=0.16, kick=1.3)

# the kick felt in the shoulder: a glowing ring where the butt meets him
def ring(name, p, a, b, col, r0, r1, normal=AX):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.06, location=p); t = bpy.context.object; t.name = name
    t.rotation_mode = 'QUATERNION'; t.rotation_quaternion = Vector(normal).to_track_quat('Z', 'Y'); t.data.materials.append(col); t.visible_shadow = False
    vis(t, a, b)
    for fr, r in ((a, r0), (a + 8, r1), (b, r1 * 1.1)):
        t.scale = (r, r, r); t.keyframe_insert('scale', frame=fr)
    return t


at(F('5:feels'))
SH5 = men[2].world('upperarm01.R') + Vector((-0.04, 0.07, 0.0))
ring('felt-small', SH5, F('5:feels'), F('5:shoulder'), GOLD, 0.01, 0.035)
at(F('5:fires') + 2)
SH5b = men[2].world('upperarm01.R') + Vector((-0.04, 0.07, 0.0))
ring('felt-big', SH5b, F('5:fires') + 1, F('6:start'), ORANGE, 0.02, 0.11)
CAM5 = SH5 + Vector((0.75, 0.25, 0.10))
lab('KICK', SH5b + Vector((0.10, 0.10, -0.24)), 0.06, F('5:fires') + 2, F('6:start'), CAM5, m=ORANGE)

# question marks over the heads: whose shot was real?
CAM3 = Vector((-3.4, 3.6, 1.9))
for i, x in enumerate(XS):
    hp = men[i].head_pos() + Vector((0, 0, 0.34))
    lab('?', hp, 0.24, F('3:every') + i * 3, F('4:start'), CAM3, m=GOLD, name=f'q{i}')

# ================================================================ set B: cartridges on a table ======================
TB = Vector((-8.0, -6.0, 0.0)); TOP = nl.table(TB, w=0.7, d=0.45)
BRASS = rc.mat('brass', (0.78, 0.56, 0.22), rough=0.22, metal=1.0)
WAX = rc.mat('wax', (0.95, 0.55, 0.15), rough=0.35, alpha=0.85, sss=0.4)


def case(p, name):
    """a 7.62 mm rifle case standing on its base: body, shoulder and neck"""
    parts = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.006, depth=0.040, location=p + Vector((0, 0, 0.020))); parts.append(bpy.context.object)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.006, radius2=0.0044, depth=0.004, location=p + Vector((0, 0, 0.042))); parts.append(bpy.context.object)
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.0044, depth=0.007, location=p + Vector((0, 0, 0.0475))); parts.append(bpy.context.object)
    for o in parts:
        o.data.materials.append(BRASS); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_smooth()
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); root.location = p
    for o in parts: o.parent = root; o.location -= p
    return root, parts


def cartridge(p, kind, name):
    root, parts = case(Vector(p), name)
    if kind == 'blank':                                  # a star-crimped mouth, closed, no bullet
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.0044, radius2=0.0006, depth=0.012, location=Vector(p) + Vector((0, 0, 0.057)))
        c = bpy.context.object; c.data.materials.append(BRASS); c.parent = root; c.location -= Vector(p); parts.append(c)
    else:
        b = ar.spitzer(name + '-b', length=0.031, r=0.0039)
        b.rotation_euler = (0, math.radians(-90), 0); b.location = Vector(p) + Vector((0, 0, 0.051 + 0.031 - 0.006))
        if kind == 'wax': b.data.materials[0] = WAX
        b.parent = root; b.location -= Vector(p); parts.append(b)
    return root, parts


CART = []
for k in range(5):
    p = TB + Vector((-0.10 + k * 0.05, 0.0, TOP))
    CART.append(cartridge(p, 'blank' if k == 3 else 'live', f'cart{k}'))
blank_root, blank_parts = CART[3]
# the blank lights up gold on "blank" (and again at the very end)
bglow = rc.mat('blank-glow', (1.0, 0.78, 0.2), metal=1.0, rough=0.2, emit=(1.0, 0.7, 0.15), emit_strength=0.0)
for o in blank_parts: o.data.materials[0] = bglow
nt = bglow.node_tree.nodes.get('Principled BSDF')
for fr, e in ((F('1:blank') - 1, 0.0), (F('1:blank') + 4, 2.5), (F('1:could'), 0.0), (F('7:it') - 2, 0.0), (F('7:conscience'), 3.0)):
    nt.inputs['Emission Strength'].default_value = e; nt.inputs['Emission Strength'].keyframe_insert('default_value', frame=fr)
CAMB = TB + Vector((0.02, -0.34, TOP + 0.13))
lab('BLANK', TB + Vector((0.05, -0.01, TOP + 0.08)), 0.016, F('1:blank'), F('1:could'), CAMB, m=GOLD)
# the wax round slides in on "wax", the others step aside
wax_root, wax_parts = cartridge(TB + Vector((0.20, 0.0, TOP)), 'wax', 'cart-wax')
vis(wax_root, F('6:reports'))
for o in wax_parts: vis(o, F('6:reports'))
for fr, x in ((F('6:reports'), 0.20), (F('6:wax'), 0.05)):
    wax_root.location.x = TB.x + x; wax_root.keyframe_insert('location', index=0, frame=fr)
for r, ps in CART:                                        # the table is cleared for the wax round, then for the blank alone
    if r is blank_root:
        for fr, x in ((F('6:reports'), r.location.x), (F('6:wax') - 4, TB.x + 0.30), (F('7:start'), TB.x + 0.30), (F('7:it') - 1, TB.x + 0.05)):
            r.location.x = x; r.keyframe_insert('location', index=0, frame=fr)
    else:
        for o in [r] + ps: vis(o, 1, F('6:wax') - 2)
lab('WAX', TB + Vector((0.05, -0.01, TOP + 0.112)), 0.018, F('6:wax'), F('6:kick'), CAMB, m=ORANGE)
for o in [wax_root] + wax_parts: rc.show(o, F('7:it') - 1, False)

# ================================================================ set R: twelve rifles in a rack, 1945 =================
RK = Vector((-8.0, 6.0, 0.0))
WOOD = ar.wood('rack-wood', (0.30, 0.17, 0.08))
nl.box('rack-rail', (1.7, 0.08, 0.05), RK + Vector((0, 0.10, 1.02)), WOOD)
nl.box('rack-foot', (1.7, 0.30, 0.04), RK + Vector((0, 0.02, 0.02)), WOOD)
for sx in (-0.84, 0.84):
    nl.box('rack-post', (0.06, 0.06, 1.05), RK + Vector((sx, 0.10, 0.52)), WOOD)
RACK = []
for k in range(12):
    g = rifle(f'rack{k}')
    up = Vector((0, 0.10, 1)).normalized()
    g.rotation_quaternion = up.to_track_quat('X', 'Y') @ Quaternion((1, 0, 0), math.radians(90))
    g.location = RK + Vector((-0.71 + k * 0.13, 0.0, 0.04)) + up * 0.635
    RACK.append(g)
CAMR = RK + Vector((0.0, -2.6, 1.15))
lab('1945', RK + Vector((0, 0.05, 1.62)), 0.20, F('2:nineteen'), F('3:start'), CAMR)
for k in range(12):
    lab(str(k + 1), RK + Vector((-0.71 + k * 0.13, -0.03, 1.36)), 0.055, F('2:twelve') + k * 2, F('3:start'), CAMR, name=f'n{k}')
bk = 7
lab('BLANK', RK + Vector((-0.71 + bk * 0.13, -0.03, 1.47)), 0.07, F('2:blank'), F('3:start'), CAMR, m=GOLD)
ring('rack-blank', RK + Vector((-0.71 + bk * 0.13, -0.02, 1.36)), F('2:blank'), F('3:start'), GOLD, 0.02, 0.05, normal=(0, -1, 0))

# ================================================================ set C: the test bench, live above, blank below ======
C = Vector((8.0, 0.0, 0.0))
RESTM = ar.wood('rest-wood', (0.38, 0.22, 0.10))
for dx in (-0.35, 0.25):
    nl.box('rest-low', (0.07, 0.08, 0.58), C + Vector((dx, 0, 0.29)), RESTM)                  # under the lower rifle
    nl.box('rest-high', (0.07, 0.07, 1.10), C + Vector((dx, 0.12, 0.55)), RESTM)              # behind it, to the upper rifle
    nl.box('rest-peg', (0.07, 0.16, 0.03), C + Vector((dx, 0.06, 1.095)), RESTM)
live = rifle('bench-live'); live.rotation_quaternion = Quaternion(); live.location = C + Vector((0.0, 0, 1.10 + 0.06))
blank = rifle('bench-blank'); blank.rotation_quaternion = Quaternion(); blank.location = C + Vector((0.0, 0, 0.62 + 0.06))
CAMC = C + Vector((0.05, -2.15, 0.92))
f_live = F('4:kicks'); f_blank = F('4:blank') + 6; f_both = F('6:kick')


def kick(g, frame, dist, back=10):
    x0 = g.location.x
    for fr, x in ((frame, x0), (frame + 2, x0 - dist), (frame + back, x0 - dist * 0.85), (frame + back + 14, x0)):
        g.location.x = x; g.keyframe_insert('location', index=0, frame=fr)


def shot_fx(g, frame, size=0.14):
    mz = g.location + MZL
    ar.flash(mz, (1, 0, 0), frame, size=size)
    return mz


mzL = shot_fx(live, f_live); kick(live, f_live, 0.09)
bullet = ar.spitzer('bullet', length=0.031 * 3, r=0.0039 * 3)
ar.fly(bullet, [(f_live, mzL + Vector((0.02, 0, 0))), (F('4:forward') + 8, mzL + Vector((0.24, 0, 0))), (F('4:blank'), mzL + Vector((0.32, 0, 0)))])
vis(bullet, f_live, F('4:blank'))
mzB = shot_fx(blank, f_blank, size=0.10); kick(blank, f_blank, 0.008)
# the gas of the blank: a bigger, slower puff
for k in range(6):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.03, location=mzB); p = bpy.context.object; p.data.materials.append(rc.mat('gas', (0.85, 0.85, 0.84), rough=1, alpha=0.2))
    bpy.ops.object.shade_smooth(); r = random.Random(k)
    d = Vector((1, r.uniform(-.3, .3), r.uniform(-.2, .3))).normalized()
    for fr, t, s in ((f_blank, 0.0, 0.2), (f_blank + 6, 0.10, 1.3), (F('4:gas') + 10, 0.24, 2.4), (F('5:start'), 0.30, 2.8)):
        p.location = mzB + d * t; p.scale = (s,) * 3; p.keyframe_insert('location', frame=fr); p.keyframe_insert('scale', frame=fr)
    vis(p, f_blank, F('5:start'))
# arrows: the bullet forward, the kick backward (big for live, small for blank)
RED = (1.0, 0.35, 0.12); BLUE = (0.55, 0.85, 1.0)
a_fwd = rc.arrow(mzL + Vector((0.12, -0.08, 0.10)), mzL + Vector((0.9, -0.08, 0.10)), length=0.22, width=0.08, col=BLUE, glow=4)
vis(a_fwd, F('4:forward'), F('4:blank')); rc.pop(a_fwd, F('4:forward'))
a_kL = rc.arrow(live.location + Vector((-0.20, -0.08, 0.16)), live.location + Vector((-2, -0.08, 0.16)), length=0.32, width=0.11, col=RED, glow=4)
vis(a_kL, f_live + 2, F('5:start')); rc.pop(a_kL, f_live + 2)
a_kB = rc.arrow(blank.location + Vector((-0.20, -0.08, 0.16)), blank.location + Vector((-2, -0.08, 0.16)), length=0.06, width=0.03, col=RED, glow=4)
vis(a_kB, F('4:barely'), F('5:start')); rc.pop(a_kB, F('4:barely'))
lab('LIVE', C + Vector((0.08, -0.08, 1.27)), 0.06, F('4:rifle'), F('5:start'), CAMC)
lab('BULLET', mzL + Vector((0.16, -0.08, 0.17)), 0.05, F('4:bullet'), F('4:blank'), CAMC, m=rc.mat('blue-lab', BLUE, emit=BLUE, emit_strength=3))
lab('BLANK', C + Vector((0.08, -0.08, 0.79)), 0.06, F('4:blank'), F('5:start'), CAMC, m=GOLD)
lab('NO BULLET', mzB + Vector((0.08, -0.08, 0.16)), 0.045, F('4:no'), F('5:start'), CAMC)
# part 6: the odd rifle now fires wax: both kick, and the lower arrow is nearly as big
shot_fx(live, f_both); kick(live, f_both, 0.09)
shot_fx(blank, f_both + 1, size=0.13); kick(blank, f_both + 1, 0.075)
a_kL2 = rc.arrow(live.location + Vector((-0.20, -0.08, 0.16)), live.location + Vector((-2, -0.08, 0.16)), length=0.32, width=0.11, col=RED, glow=4)
vis(a_kL2, f_both + 2, F('7:start')); rc.pop(a_kL2, f_both + 2)
a_kW = rc.arrow(blank.location + Vector((-0.20, -0.08, 0.16)), blank.location + Vector((-2, -0.08, 0.16)), length=0.28, width=0.10, col=RED, glow=4)
vis(a_kW, f_both + 3, F('7:start')); rc.pop(a_kW, f_both + 3)
lab('LIVE', C + Vector((0.08, -0.08, 1.27)), 0.06, f_both - 2, F('7:start'), CAMC, name='lab-live2')
lab('WAX', C + Vector((0.08, -0.08, 0.79)), 0.06, f_both - 2, F('7:start'), CAMC, m=ORANGE, name='lab-wax2')

# ================================================================ set A labels: Utah 2010 ============================
CAM6 = Vector((4.2, -5.5, 3.4))
lab('UTAH 2010', (0.0, 1.5, 2.65), 0.45, F('6:utah'), F('6:reports'), CAM6)

# ================================================================ the shots ==========================================
M2 = men[2]; HEAD2 = M2.head_pos(); at(1)
PB = M2.rig.pose.bones; HANDS = M2.rig.matrix_world @ ((PB['wrist.R'].tail + PB['wrist.L'].tail) / 2)
plan = [
    # 1. behind the row: a firing squad on an open field
    (0, [(0, (0.4, -5.4, 2.1), (0.0, 4.0, 1.1)), ('1:one-0.1', (0.3, -4.5, 2.0), (0.0, 4.0, 1.15))], {'lens': 24, 'fstop': 5.6}),
    # 2. the cartridges: one of them is a blank
    ('1:one-0.1', [('1:one-0.1', tuple(CAMB + Vector((-0.04, -0.03, 0.02))), tuple(TB + Vector((0.0, 0, TOP + 0.04)))),
                   ('1:could-0.1', tuple(CAMB), tuple(TB + Vector((0.02, 0, TOP + 0.045))))], {'lens': 50, 'fstop': 4, 'clip': 0.01}),
    # 3. the middle man down his rifle: could you tell?
    ('1:could-0.1', [('1:could-0.1', tuple(HEAD2 + Vector((0.55, 0.65, -0.05))), tuple(HEAD2 + Vector((0.0, 0.1, -0.08)))),
                     ('2:start-0.1', tuple(HEAD2 + Vector((0.45, 0.55, -0.05))), tuple(HEAD2 + Vector((0.0, 0.1, -0.08))))], {'lens': 40, 'fstop': 2.8}),
    # 4. 1945: the rack of twelve rifles
    ('2:start-0.1', [('2:start-0.1', tuple(CAMR + Vector((0, -0.6, 0.2))), tuple(RK + Vector((0, 0, 1.15)))),
                     ('2:twelve-0.1', tuple(CAMR), tuple(RK + Vector((0, 0, 1.15))))], {'lens': 30, 'fstop': 5.6}),
    # 5. along the rack to the blank
    ('2:twelve-0.1', [('2:twelve-0.1', tuple(CAMR), tuple(RK + Vector((0, 0, 1.15)))),
                      ('3:start-0.1', tuple(CAMR + Vector((0.15, 1.0, 0.15))), tuple(RK + Vector((-0.71 + bk * 0.13, 0, 1.3))))], {'lens': 30, 'fstop': 5.6}),
    # 6. behind the row: they all fire
    ('3:start-0.1', [('3:start-0.1', (-1.0, -5.2, 2.0), (0.2, 3.0, 1.2)), ('3:so-0.1', (-0.8, -4.6, 1.95), (0.2, 3.0, 1.2))], {'lens': 22, 'fstop': 5.6}),
    # 7. from the front side: a question over every head
    ('3:so-0.1', [('3:so-0.1', tuple(CAM3), (0.0, 0.0, 1.55)), ('4:start-0.1', tuple(CAM3 + Vector((0.6, -0.2, 0))), (0.3, 0.0, 1.55))], {'lens': 30, 'fstop': 5.6}),
    # 8. the bench: the live rifle kicks and throws its bullet
    ('4:start-0.1', [('4:start-0.1', tuple(CAMC + Vector((0.28, 0, 0.14))), tuple(C + Vector((0.30, 0, 1.06)))),
                     ('4:blank-0.1', tuple(CAMC + Vector((0.30, 0.25, 0.12))), tuple(C + Vector((0.32, 0, 1.0))))], {'lens': 32, 'fstop': 8}),
    # 9. the blank: only gas, barely a kick
    ('4:blank-0.1', [('4:blank-0.1', tuple(CAMC + Vector((0.25, 0, -0.06))), tuple(C + Vector((0.27, 0, 0.86)))),
                     ('5:start-0.1', tuple(CAMC + Vector((0.25, 0.3, -0.06))), tuple(C + Vector((0.27, 0, 0.84))))], {'lens': 32, 'fstop': 8}),
    # 10. his shoulder
    ('5:start-0.1', [('5:start-0.1', tuple(SH5 + Vector((0.95, 0.35, 0.18))), tuple(SH5 + Vector((0, 0.05, -0.02)))),
                     ('5:shoulder-0.1', tuple(CAM5), tuple(SH5))], {'lens': 40, 'fstop': 3.5}),
    # 11. he fires: the kick
    ('5:shoulder-0.1', [('5:shoulder-0.1', tuple(CAM5), tuple(SH5)), ('6:start-0.1', tuple(CAM5 + Vector((0.12, 0.05, 0.03))), tuple(SH5))], {'lens': 40, 'fstop': 3.5}),
    # 12. Utah, 2010
    ('6:start-0.1', [('6:start-0.1', tuple(CAM6), (0.0, 1.0, 1.4)), ('6:reports-0.1', tuple(CAM6 + Vector((-0.6, 0.8, -0.3))), (0.0, 1.0, 1.5))], {'lens': 26, 'fstop': 8}),
    # 13. the wax bullet
    ('6:reports-0.1', [('6:reports-0.1', tuple(CAMB + Vector((0.03, -0.02, 0.0))), tuple(TB + Vector((0.08, 0, TOP + 0.045)))),
                       ('6:kick-0.1', tuple(CAMB + Vector((0.03, 0.06, -0.01))), tuple(TB + Vector((0.05, 0, TOP + 0.05))))], {'lens': 50, 'fstop': 4, 'clip': 0.01}),
    # 14. the bench again: wax kicks almost like live
    ('6:kick-0.1', [('6:kick-0.1', tuple(CAMC + Vector((0, -0.2, 0.0))), tuple(C + Vector((-0.05, 0, 0.92)))),
                    ('7:start-0.1', tuple(CAMC + Vector((0, 0.1, 0.0))), tuple(C + Vector((-0.05, 0, 0.92))))], {'lens': 30, 'fstop': 8}),
    # 15. their hands
    ('7:start-0.1', [('7:start-0.1', tuple(HANDS + Vector((0.75, 0.1, 0.12))), tuple(HANDS)), ('7:it-0.1', tuple(HANDS + Vector((0.6, 0.05, 0.1))), tuple(HANDS))],
     {'lens': 45, 'fstop': 2.8}),
    # 16. the blank alone, glowing: their conscience
    ('7:it-0.1', [('7:it-0.1', tuple(CAMB + Vector((0.03, 0.0, 0.0))), tuple(TB + Vector((0.05, 0, TOP + 0.035)))),
                  (S.end, tuple(CAMB + Vector((0.03, 0.12, -0.02))), tuple(TB + Vector((0.05, 0, TOP + 0.035))))], {'lens': 50, 'fstop': 3.2, 'clip': 0.01}),
]
cams = rc.shots(S, plan)
rc.save('scene.blend')
