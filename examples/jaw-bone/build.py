"""build.py: Why Your Jawbone Disappears After You Lose a Tooth (8 Dec 2026). Our own beats on the sky-blue stage:
a cut-away block of lower jaw (set J) where a molar comes out, the ridge shrinks to half its width, graft grains
fill the socket, bone cells build new bone and a titanium screw goes in; a bull head for the cow bone (set C); a
rabbit's leg bone with a titanium chamber that will not come out (set R); and a man who smiles at the end (set P)."""
import bpy, bmesh, os, sys, math, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.environ.get('REALCAST_ENGINE', os.path.expanduser('~/.claude/skills/realcast/blender')))
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.getcwd())
import rc, macro as mc, nails as nl

S = rc.Story('timeline.json'); F = S.f
sc = mc.daylight(S)
FNT = nl.font()
man = rc.Person('man', at=(0, 0, 0), outfit=['male_casualsuit04', 'shoes02'], shirt=(0.05, 0.10, 0.20))
# (materials must be made after the person: MPFB purges orphan materials)
WHITE = rc.mat('label', (1, 1, 1), emit=(1, 1, 1), emit_strength=1.6)
RED = nl.glow('red-glow', (1.0, 0.10, 0.06), 2.6)
GREEN = nl.glow('green-glow', (0.25, 1.0, 0.30), 2.6)
GOLD = nl.glow('gold-glow', (1.0, 0.80, 0.20), 2.6)
CYAN = nl.glow('cyan-glow', (0.35, 0.85, 1.0), 2.6)
rnd = random.Random(7)


def at(frame):
    sc.frame_set(frame); bpy.context.view_layer.update()


def vis(ob, a, b=None):
    for o in [ob] + list(ob.children_recursive):                          # an empty's children hide with it
        rc.show(o, 1, False); rc.show(o, a, True)
        if b: rc.show(o, b, False)


def lab(text, p, size, a, b, face, m=None, name=None, up=(0, 0, 1)):
    o = nl.label(text, tuple(p), size, m or WHITE, a, b, name or ('lab-' + text[:12]), face=tuple(face), font=FNT, up=up)
    o.visible_glossy = False
    return o


def key(o, path, fr, val):
    setattr(o, path, val); o.keyframe_insert(path, frame=fr)


def smoothstep(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


# ================================================================ set J: the cut-away jaw ===========================
J = Vector((20.0, 0.0, 0.0))
DEP = 0.34                                                                # how far the block runs back (+y)
ZB = -0.56                                                                # bottom of the block
WB = 0.23                                                                 # half width at the bottom
FULL = (0.150, 0.0)                                                       # crest half width, crest height
SHRUNK = (0.078, -0.065)                                                  # about half the width, a little lower
NS, NA = 22, 28                                                           # points on each side, on the top arc


def outline(wt, zc, off=0.0):
    """ridge cross-section (x, z), bottom-left round the top to bottom-right; off pushes it out along its normal"""
    z0 = zc - wt; pts = []
    for i in range(NS):
        z = ZB + (z0 - ZB) * i / NS
        w = WB + (wt - WB) * smoothstep((z - ZB) / (z0 - ZB)) ** 0.8
        pts.append((-(w + off), z))
    for i in range(NA + 1):
        a = math.pi - math.pi * i / NA
        pts.append(((wt + off) * math.cos(a), z0 + (wt + off) * math.sin(a)))
    for i in range(NS - 1, -1, -1):
        z = ZB + (z0 - ZB) * i / NS
        w = WB + (wt - WB) * smoothstep((z - ZB) / (z0 - ZB)) ** 0.8
        pts.append((w + off, z))
    return pts


def slab(name, shapes, y0, y1, m, at_=J):
    """extrude closed (x, z) outlines between y0 and y1; shapes[0] is the rest shape, the rest become shape keys"""
    n = len(shapes[0]); me = bpy.data.meshes.new(name); bm = bmesh.new()
    F_ = [bm.verts.new((x, y0, z)) for x, z in shapes[0]]
    B_ = [bm.verts.new((x, y1, z)) for x, z in shapes[0]]
    bm.faces.new(F_[::-1]); bm.faces.new(B_)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((F_[i], F_[j], B_[j], B_[i]))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.location = at_; me.materials.append(m)
    if len(shapes) > 1:
        ob.shape_key_add(name='rest')
        for k, sh in enumerate(shapes[1:]):
            sk = ob.shape_key_add(name=f'k{k}')
            for i, (x, z) in enumerate(sh):
                sk.data[i].co = (x, y0, z); sk.data[i + n].co = (x, y1, z)
    return ob


def panel(name, pts, y, m, at_=J):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); V = [bm.verts.new((x, y, z)) for x, z in pts]
    bm.faces.new(V[::-1]); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.location = at_; me.materials.append(m)
    return ob


# materials: ivory cortical bone, porous spongy bone, pink gum, enamel, titanium
BONE = rc.mat('bone', (0.93, 0.87, 0.72), rough=0.55, sss=0.15)


def spongy_mat(name, tint=(0.94, 0.86, 0.66), hole=(0.62, 0.16, 0.14), scale=26.0):
    m = bpy.data.materials.new(name); nt = m.node_tree if m.node_tree else (setattr(m, 'use_nodes', True) or m.node_tree)
    N, L = nt.nodes, nt.links; b = N.get('Principled BSDF')
    tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = scale
    L.new(tc.outputs['Object'], vo.inputs['Vector'])
    no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = scale * 0.6; L.new(tc.outputs['Object'], no.inputs['Vector'])
    ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.05; L.new(no.outputs['Fac'], ad.inputs[0]); L.new(vo.outputs['Distance'], ad.inputs[2])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.06; mr.inputs['From Max'].default_value = 0.10; L.new(ad.outputs[0], mr.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = (*hole, 1); mx.inputs['B'].default_value = (*tint, 1)
    L.new(mr.outputs[0], mx.inputs['Factor']); L.new(mx.outputs['Result'], b.inputs['Base Color'])
    bm_ = N.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = 0.6; bm_.inputs['Distance'].default_value = 0.004
    L.new(mr.outputs[0], bm_.inputs['Height']); L.new(bm_.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.6
    return m


SPONGY = spongy_mat('spongy')
GUM = rc.mat('gum', (0.86, 0.36, 0.40), rough=0.32, sss=0.35)
gb = GUM.node_tree.nodes['Principled BSDF']
if 'Coat Weight' in gb.inputs: gb.inputs['Coat Weight'].default_value = 0.5
ENAMEL = rc.mat('enamel', (0.88, 0.87, 0.82), rough=0.14, sss=0.15)
eb = ENAMEL.node_tree.nodes['Principled BSDF']
if 'Coat Weight' in eb.inputs: eb.inputs['Coat Weight'].default_value = 0.6
ROOT = rc.mat('root', (0.95, 0.89, 0.74), rough=0.3, sss=0.1)
TITAN = rc.mat('titanium', (0.62, 0.64, 0.68), rough=0.22, metal=1.0)
SOCK = rc.mat('socket', (0.20, 0.008, 0.015), rough=0.35)
SOCKRIM = rc.mat('socket-rim', (0.62, 0.07, 0.07), rough=0.4)

jaw = slab('jaw', [outline(*FULL), outline(*SHRUNK)], 0.0, DEP, BONE)
CORT = 0.022                                                              # cortical shell thickness on the cut face
spg = slab('spongy', [outline(*FULL, -CORT), outline(*SHRUNK, -CORT)], -0.0015, 0.0, SPONGY)


def gum_shapes(wt, zc, th=0.032, below=0.20):
    o = outline(wt, zc); g = [p for p in o if p[1] > zc - wt - below]
    out_ = outline(wt, zc, th); go = [p for p in out_ if p[1] > zc - wt - below]
    n = min(len(g), len(go)); return go[:n] + g[:n][::-1]


ga, gb_ = gum_shapes(*FULL), gum_shapes(*SHRUNK)
n = min(len(ga), len(gb_)); gum = slab('gum', [ga[:n], gb_[:n]], -0.003, DEP + 0.003, GUM)
shrink_objs = [jaw, spg, gum]


def shrink(fr, v):
    for o in shrink_objs:
        kb = o.data.shape_keys.key_blocks['k0']; kb.value = v; kb.keyframe_insert('value', frame=fr)


# the molar: crown, two roots, sitting in the cut face (its front half stands proud of the face)
CRZ = FULL[1] + 0.022                                                     # crown bottom (just above the gum top)


def molar(name, y=0.0):
    rig = bpy.data.objects.new(name, None); sc.collection.objects.link(rig); rig.location = J + Vector((0, y, CRZ))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1, location=(0, 0, 0)); cr = bpy.context.object; cr.name = name + '-crown'
    for v in cr.data.vertices:                                            # a molar: bulging sides, a narrow neck, four cusps
        x, y, z = v.co.x * 0.105, v.co.y * 0.095, v.co.z * 0.085
        if z < 0: k = 1 + (z / 0.085) * 0.30; x *= k; y *= k
        if z > 0.035:
            z = 0.035 + (z - 0.035) * 0.45
            z += 0.020 * (math.cos(x / 0.105 * math.pi * 1.0) * math.cos(y / 0.095 * math.pi * 1.0) + 0.6) * min(1, (z - 0.035) / 0.012)
        v.co = (x, y, z)
    ss = cr.modifiers.new('sub', 'SUBSURF'); ss.levels = 1; ss.render_levels = 1
    cr.location = (0, 0, 0.075); cr.data.materials.append(ENAMEL); bpy.ops.object.shade_smooth(); cr.parent = rig
    roots = []
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.012, radius2=0.050, depth=0.30, location=(sx * 0.052, 0, -0.14))
        r = bpy.context.object; r.name = f'{name}-root{sx}'; r.rotation_euler = (0, math.radians(-sx * 6), 0)
        ss = r.modifiers.new('sub', 'SUBSURF'); ss.levels = 1; ss.render_levels = 2
        r.data.materials.append(ROOT); bpy.ops.object.shade_smooth(); r.parent = rig; roots.append(r)
    return rig


tooth = molar('tooth')
T0 = tooth.location.copy()
UPOUT = T0 + Vector((0.05, -0.05, 0.75))                                  # pulled up and out of frame


def extract(t_in, t_out):
    key(tooth, 'location', t_in, T0.copy()); key(tooth, 'location', t_out, UPOUT.copy())
    tooth.rotation_euler = (0, 0, 0); tooth.keyframe_insert('rotation_euler', frame=t_in)
    tooth.rotation_euler = (math.radians(-8), math.radians(10), 0); tooth.keyframe_insert('rotation_euler', frame=t_out)


def put_back(fr):
    key(tooth, 'location', fr - 1, UPOUT.copy()); key(tooth, 'location', fr, T0.copy())
    tooth.rotation_euler = (math.radians(-8), math.radians(10), 0); tooth.keyframe_insert('rotation_euler', frame=fr - 1)
    tooth.rotation_euler = (0, 0, 0); tooth.keyframe_insert('rotation_euler', frame=fr)


# the empty socket left on the cut face (two root-shaped lobes)
def lobe(cx, top, bot, rt, rb, tilt, nn=18):
    pts = []
    for i in range(nn + 1):
        t = i / nn; z = top + (bot - top) * t; r = rt + (rb - rt) * t
        pts.append((cx - r + tilt * t, z))
    for i in range(nn + 1):
        a = math.pi + math.pi * i / nn
        pts.append((cx + tilt + rb * math.cos(a), bot + rb * math.sin(a)))
    for i in range(nn, -1, -1):
        t = i / nn; z = top + (bot - top) * t; r = rt + (rb - rt) * t
        pts.append((cx + r + tilt * t, z))
    return pts


STOP = FULL[1] + 0.012
def neck(rx, rz, cz, top, nn=48):
    pts = []
    for i in range(nn + 1):
        a = math.pi + math.pi * i / nn; pts.append((rx * math.cos(a), cz + rz * math.sin(a)))
    pts.append((rx, top)); pts.append((-rx, top)); return pts
SOCKET_PTS = neck(0.096, 0.085, STOP - 0.005, STOP + 0.018)
LOBES = [lobe(sx * 0.055, STOP - 0.07, STOP - 0.30, 0.050, 0.014, sx * 0.03) for sx in (-1, 1)]
sock = [panel('socket-top', SOCKET_PTS, -0.0045, SOCK)] + [panel(f'socket-{i}', p, -0.0045, SOCK) for i, p in enumerate(LOBES)]
RIM = neck(0.108, 0.097, STOP - 0.005, STOP + 0.022); RL = [lobe(sx * 0.055, STOP - 0.065, STOP - 0.31, 0.062, 0.024, sx * 0.03) for sx in (-1, 1)]
sock += [panel('socket-rim', RIM, -0.0035, SOCKRIM)] + [panel(f'socket-rim{i}', p, -0.0035, SOCKRIM) for i, p in enumerate(RL)]


def inside(x, z):
    def pin(poly):
        c = False; nn_ = len(poly)
        for i in range(nn_):
            x1, z1 = poly[i]; x2, z2 = poly[(i + 1) % nn_]
            if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1): c = not c
        return c
    return pin(SOCKET_PTS) or any(pin(p) for p in LOBES)


# graft grains that fall into the socket
GRAIN = rc.mat('grain', (0.90, 0.80, 0.58), rough=0.55, emit=(1.0, 1.0, 0.95), emit_strength=0.0)
grain_e = GRAIN.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1); gtemp = bpy.context.object; gtemp.name = 'grain-template'
dm = gtemp.modifiers.new('rough', 'DISPLACE'); gtx = bpy.data.textures.new('grain', 'CLOUDS'); gtx.noise_scale = 0.5; dm.texture = gtx; dm.strength = 0.35
gtemp.data.materials.append(GRAIN); gtemp.hide_render = True; gtemp.scale = (0, 0, 0)
GPTS = []
while len(GPTS) < 380:
    x = rnd.uniform(-0.12, 0.12); z = rnd.uniform(STOP - 0.32, STOP - 0.004)
    if inside(x, z): GPTS.append((x, z))
GPTS.sort(key=lambda p: p[1])                                            # the deepest fall in first
grains = []
for i, (x, z) in enumerate(GPTS):
    g = gtemp.copy(); g.hide_render = False; sc.collection.objects.link(g); g.name = f'grain{i}'
    g.rotation_euler = (rnd.random() * 6, rnd.random() * 6, rnd.random() * 6)
    grains.append((g, Vector((x, rnd.uniform(-0.014, -0.006), z)), rnd.uniform(0.0075, 0.0115)))


def pour(t0, t1, tend):
    for i, (g, p, r) in enumerate(grains):
        a = int(t0 + (t1 - t0) * i / len(grains)) + rnd.randint(-2, 2)
        top = J + p + Vector((rnd.uniform(-0.02, 0.02), 0, 0.45))
        key(g, 'location', a, top); key(g, 'location', a + 9, J + p + Vector((0, 0, 0.006))); key(g, 'location', a + 12, J + p)
        for fr, s in ((1, 0), (a - 1, 0), (a, r), (tend, r)): g.scale = (s,) * 3; g.keyframe_insert('scale', frame=fr)


def grains_shrink(t0, t1, k=0.55):
    for g, p, r in grains:
        for fr, s in ((t0, r), (t1, r * k)): g.scale = (s,) * 3; g.keyframe_insert('scale', frame=fr)


def grains_gone(fr):
    for g, p, r in grains:
        g.scale = (0,) * 3; g.keyframe_insert('scale', frame=fr)


# new bone that grows in the socket (spongy, a little brighter), fading in
NEWB = spongy_mat('newbone', tint=(1.0, 0.95, 0.80), hole=(0.86, 0.45, 0.38), scale=34.0)
nb = NEWB.node_tree.nodes['Principled BSDF']; nb.inputs['Alpha'].default_value = 0.0
if hasattr(NEWB, 'surface_render_method'): NEWB.surface_render_method = 'BLENDED'
newb = [panel('newbone-top', SOCKET_PTS, -0.0050, NEWB)] + [panel(f'newbone-{i}', p, -0.0050, NEWB) for i, p in enumerate(LOBES)]


def newbone(fr, a):
    nb.inputs['Alpha'].default_value = a; nb.inputs['Alpha'].keyframe_insert('default_value', frame=fr)


# a ghost of the full ridge (red line), the ghost root that used to push on the bone
ghost_pts = outline(*FULL, 0.004)[NS - 6: NS + NA + 7]
ghost = nl.outline('ghost-ridge', [Vector((x, -0.012, z)) for x, z in ghost_pts], J, 0.0035, RED, closed=False)
XR = rc.xray_material('ghost-tooth', col=(0.45, 0.80, 1.0), strength=1.4)
gtooth = molar('ghost', y=-0.02)
for o in gtooth.children: o.data.materials.clear(); o.data.materials.append(XR)

# the titanium implant: a threaded tapered screw with a collar
imp = bpy.data.objects.new('implant', None); sc.collection.objects.link(imp)
bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.026, radius2=0.040, depth=0.26, location=(0, 0, -0.13)); core = bpy.context.object; core.name = 'implant-core'
core.data.materials.append(TITAN); bpy.ops.object.shade_smooth(); core.parent = imp
for k in range(14):
    z = -0.018 - k * 0.0175; r = 0.040 - (0.014 * (k / 13)) + 0.006
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.0055, major_segments=48, minor_segments=8, location=(0, 0, z))
    th = bpy.context.object; th.name = f'thread{k}'; th.rotation_euler = (math.radians(4), 0, 0); th.data.materials.append(TITAN); bpy.ops.object.shade_smooth(); th.parent = imp
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.030, depth=0.03, location=(0, 0, 0.015)); hx = bpy.context.object; hx.name = 'implant-hex'
hx.data.materials.append(TITAN); hx.parent = imp
IMP_IN = J + Vector((0, -0.002, STOP - 0.02))
IMP_UP = IMP_IN + Vector((0, 0, 0.42))
crown = molar('crown')
for o in list(crown.children):
    if 'root' in o.name: bpy.data.objects.remove(o)
CR_ON = J + Vector((0, -0.002, CRZ))

# ================================================================ set C: the cow ===================================
C = Vector((-20.0, 0.0, 0.0))
bull = rc.model('bull_head', at=tuple(C), turn=0, scale=1.0)
at(1)
mins = Vector((1e9,) * 3); maxs = Vector((-1e9,) * 3)
for o in bull.children_recursive:
    if o.type == 'MESH':
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); mins = Vector(map(min, mins, w)); maxs = Vector(map(max, maxs, w))
size = (maxs - mins); ctr = (maxs + mins) / 2
print('BULL', tuple(size), tuple(ctr))
s = 0.6 / max(size); bull.scale = (s,) * 3; at(1)
mins = Vector((1e9,) * 3); maxs = Vector((-1e9,) * 3)
for o in bull.children_recursive:
    if o.type == 'MESH':
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); mins = Vector(map(min, mins, w)); maxs = Vector(map(max, maxs, w))
bull.location += C - (maxs + mins) / 2
BC = C.copy()
HIDE = rc.mat('cow-hide', (0.20, 0.12, 0.08), rough=0.75)
for o in bull.children_recursive:                                         # a living brown cow, not a bronze statue
    if o.type == 'MESH':
        for i in range(len(o.data.materials)): o.data.materials[i] = HIDE
CAMC = C + Vector((0.0, -1.6, 0.05))

# a small dish of grains in front of the bull
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.11, depth=0.03, location=C + Vector((0.0, -0.38, -0.30))); dish = bpy.context.object; dish.name = 'dish'
dish.data.materials.append(rc.mat('dish', (0.95, 0.96, 0.98), rough=0.1)); bpy.ops.object.shade_smooth()
for i in range(70):
    g = gtemp.copy(); g.hide_render = False; sc.collection.objects.link(g); g.name = f'dish-grain{i}'
    a = rnd.random() * 6.28; rr = 0.095 * math.sqrt(rnd.random())
    g.location = C + Vector((rr * math.cos(a), -0.38 + rr * math.sin(a), -0.28 + rnd.random() * 0.012)); g.scale = (rnd.uniform(0.010, 0.015),) * 3

# ================================================================ set R: the rabbit leg bone and the chamber =======
R = Vector((40.0, 0.0, 0.0))
RB = rc.mat('rabbit-bone', (0.95, 0.89, 0.76), rough=0.5, sss=0.2)
_n = RB.node_tree.nodes; _b = _n['Principled BSDF']; _t = _n.new('ShaderNodeTexNoise'); _t.inputs['Scale'].default_value = 60; _t.inputs['Detail'].default_value = 8
_bp = _n.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value = 0.25; RB.node_tree.links.new(_t.outputs['Fac'], _bp.inputs['Height']); RB.node_tree.links.new(_bp.outputs[0], _b.inputs['Normal'])
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.050, depth=0.56, location=R); shaft = bpy.context.object; shaft.name = 'leg-bone'
shaft.rotation_euler = (0, math.radians(90), 0); shaft.data.materials.append(RB); bpy.ops.object.shade_smooth()
for sx in (-1, 1):
    for dy in (-0.03, 0.03):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.085, location=R + Vector((sx * 0.29, dy, 0.0))); kn = bpy.context.object
        kn.scale = (0.8, 1.0, 0.9); kn.data.materials.append(RB); bpy.ops.object.shade_smooth()
ch = bpy.data.objects.new('chamber', None); sc.collection.objects.link(ch)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.032, depth=0.07, location=(0, 0, 0)); cb = bpy.context.object; cb.name = 'chamber-body'
cb.data.materials.append(TITAN); bpy.ops.object.shade_smooth(); cb.parent = ch
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.040, depth=0.008, location=(0, 0, 0.036)); cf = bpy.context.object; cf.name = 'chamber-flange'
cf.data.materials.append(TITAN); bpy.ops.object.shade_smooth(); cf.parent = ch
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.024, depth=0.004, location=(0, 0, 0.041)); cw = bpy.context.object; cw.name = 'chamber-window'
cw.data.materials.append(rc.mat('chamber-glass', (0.75, 0.9, 1.0), rough=0.03, alpha=0.4)); cw.parent = ch
CH_IN = R + Vector((0, 0, 0.040)); CH_UP = CH_IN + Vector((0, 0, 0.80))
collar = bpy.data.objects.new('collar', None); sc.collection.objects.link(collar); collar.location = CH_IN + Vector((0, 0, 0.012))
bpy.ops.mesh.primitive_torus_add(major_radius=0.038, minor_radius=0.014, major_segments=48, minor_segments=16, location=(0, 0, 0)); co = bpy.context.object
co.name = 'collar-bone'; co.scale = (1, 1, 0.8); dm = co.modifiers.new('lumps', 'DISPLACE'); ct = bpy.data.textures.new('collar', 'CLOUDS'); ct.noise_scale = 0.02; dm.texture = ct; dm.strength = 0.006
co.data.materials.append(RB); bpy.ops.object.shade_smooth(); co.parent = collar
CAMR = R + Vector((0.0, -1.0, 0.30))

CAMJ = J + Vector((0.0, -1.5, -0.05))
# ================================================================ timing: set J =====================================
# part 1: the tooth comes out, the ridge starts to go
extract(F('1:lose') + 2, F('1:tooth') + 10)
for o in sock: vis(o, F('1:tooth') + 2, F('2:start') - 2)
shrink(1, 0.0); shrink(F('1:starts') - 2, 0.0); shrink(F('1:disappear') + 14, 0.30)
lab('BONE LOSS', J + Vector((0.0, -0.03, 0.20)), 0.060, F('1:disappear') - 2, F('2:start') - 1, CAMJ, m=RED, name='lab-loss')
# part 2: the ghost root that used to push, then the ridge shrinks to half
vis(gtooth, F('2:root') - 4, F('2:the') + 2)
for o in gtooth.children: rc.pop(o, F('2:root') - 4)
ar2 = rc.arrow(J + Vector((0.0, -0.08, CRZ + 0.30)), J + Vector((0.0, -0.08, CRZ + 0.10)), length=0.13, width=0.07, col=(0.35, 0.85, 1.0), glow=4.0)
ar2.data.materials[0] = nl.glow('arrow-cyan', (0.35, 0.85, 1.0), 4.0)
vis(ar2, F('2:pushing') - 4, F('2:the') + 2); rc.pulse(ar2, F('2:pushing') - 4, F('2:the'), J + Vector((0.0, -0.08, CRZ)), amount=0.02)
shrink(F('2:lose') - 2, 0.30); shrink(F('2:year') + 8, 1.0)
vis(ghost, F('2:lose') - 2, F('3:start') - 1)
lab('HALF THE WIDTH', J + Vector((0.0, -0.03, 0.22)), 0.056, F('2:half'), F('3:start') - 1, CAMJ, m=WHITE, name='lab-half')
lab('1 YEAR', J + Vector((0.0, -0.03, 0.31)), 0.050, F('2:year') - 2, F('3:start') - 1, CAMJ, m=WHITE, name='lab-year')
# part 3: a fresh socket (full ridge, tooth back in), the tooth comes out, grains pour in
shrink(F('3:start') - 2, 1.0); shrink(F('3:start') - 1, 0.0)
put_back(F('3:start') - 1)
extract(F('3:comes') - 2, F('3:out') + 8)
for o in sock: vis(o, F('3:out') - 2, F('5:start') + 8)
pour(F('3:fill'), F('3:bone') + 4, F('4:build') - 3)
lab('GRAFT', J + Vector((0.0, -0.03, 0.17)), 0.056, F('3:grains'), F('3:and'), CAMJ, m=GOLD, name='lab-graft')
# part 4: the grains clean to white mineral, cells crawl in, new bone grows
grain_e.default_value = 0.0; grain_e.keyframe_insert('default_value', frame=F('4:cleaned') - 4)
grain_e.default_value = 0.35; grain_e.keyframe_insert('default_value', frame=F('4:mineral') + 4)
grain_e.default_value = 0.35; grain_e.keyframe_insert('default_value', frame=F('4:then'))
grain_e.default_value = 0.0; grain_e.keyframe_insert('default_value', frame=F('4:then') + 10)
lab('MINERAL ONLY', J + Vector((0.0, -0.03, 0.12)), 0.036, F('4:mineral') - 2, F('4:accepts'), CAMJ, m=WHITE, name='lab-mineral')
lab('ACCEPTED', J + Vector((0.0, -0.03, 0.12)), 0.040, F('4:accepts'), F('4:then') + 4, CAMJ, m=GREEN, name='lab-ok')
CELL = nl.glow('cell-glow', (0.30, 0.90, 1.0), 6.0)
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1); ctemp = bpy.context.object; ctemp.name = 'cell-template'
ctemp.data.materials.append(CELL); ctemp.hide_render = True; ctemp.scale = (0, 0, 0)
edge = [p for p in SOCKET_PTS[::2]] + [p for L_ in LOBES for p in L_[::3]]
for i in range(46):
    c = ctemp.copy(); c.hide_render = False; sc.collection.objects.link(c); c.name = f'cell{i}'
    ex, ez = rnd.choice(edge); tx_, tz = rnd.choice(GPTS)
    a = F('4:cells') - 4 + rnd.randint(0, 18); b = F('4:build') + rnd.randint(0, 10)
    key(c, 'location', a, J + Vector((ex * 1.08, -0.020, ez - 0.01))); key(c, 'location', b, J + Vector((tx_, -0.021, tz)))
    for fr, s_ in ((1, 0), (a - 1, 0), (a + 4, 0.013), (F('5:start') - 6, 0.013), (F('5:start'), 0)):
        c.scale = (s_, s_, s_ * 0.7); c.keyframe_insert('scale', frame=fr)
lab('BONE CELLS', J + Vector((0.0, -0.03, 0.12)), 0.036, F('4:cells') - 2, F('5:start'), CAMJ, m=CYAN, name='lab-cells')
newbone(1, 0.0); newbone(F('4:build') - 4, 0.0); newbone(F('5:start') + 6, 1.0)
grains_shrink(F('4:build') - 2, F('5:start') + 10, 0.35)
# part 5: six months, the implant screws in
lab('6 MONTHS', J + Vector((0.0, -0.03, 0.24)), 0.058, F('5:six') - 2, F('5:titanium') - 4, CAMJ, m=GOLD, name='lab-6m')
key(imp, 'location', 1, IMP_UP.copy()); key(imp, 'location', F('5:titanium') - 2, IMP_UP.copy()); key(imp, 'location', F('5:screw') + 16, IMP_IN.copy())
imp.rotation_euler = (0, 0, 0); imp.keyframe_insert('rotation_euler', frame=F('5:titanium') - 2)
imp.rotation_euler = (0, 0, math.radians(720)); imp.keyframe_insert('rotation_euler', frame=F('5:screw') + 16)
vis(imp, F('5:titanium') - 2)
lab('TITANIUM', J + Vector((0.0, -0.03, 0.30)), 0.056, F('5:titanium'), F('5:and') + 2, CAMJ, m=CYAN, name='lab-ti')
lab('AN ACCIDENT', J + Vector((0.0, -0.03, 0.30)), 0.056, F('5:accident') - 2, F('6:start'), CAMJ, m=GOLD, name='lab-acc')
# part 7: the crown goes on the stuck screw
CR_UP = CR_ON + Vector((0, 0, 0.40))
key(crown, 'location', 1, CR_UP.copy()); key(crown, 'location', F('7:hold') - 2, CR_UP.copy()); key(crown, 'location', F('7:tooth') + 4, CR_ON.copy())
vis(crown, F('7:hold') - 2)
for o in sock: rc.show(o, F('7:start'), False)

# ================================================================ timing: set C (the cow) =========================
lab('COW BONE', C + Vector((0.0, -0.40, 0.33)), 0.060, F('3:cow') - 2, F('4:cleaned'), CAMC, m=GOLD, name='lab-cow')

# ================================================================ timing: set R (the rabbit) ======================
lab('1952', R + Vector((0.0, -0.05, 0.32)), 0.10, F('6:nineteen') - 2, F('6:put') - 2, CAMR, m=GOLD, name='lab-1952')
lab('RABBIT LEG BONE', R + Vector((0.0, -0.05, 0.30)), 0.050, F('6:rabbit') - 2, F('6:when'), CAMR, m=WHITE, name='lab-rabbit')
key(ch, 'location', 1, CH_UP.copy()); key(ch, 'location', F('6:put') - 2, CH_UP.copy()); key(ch, 'location', F('6:chambers') + 6, CH_IN.copy())
# he pulls: it lifts a hair and snaps back, again and again
pf = F('6:take') - 2
while pf < F('6:couldn\'t') + 6:
    key(ch, 'location', pf, CH_IN.copy()); key(ch, 'location', pf + 3, CH_IN + Vector((0, 0, 0.006))); pf += 6
key(ch, 'location', pf, CH_IN.copy())
arR = rc.arrow(CH_IN + Vector((0.0, -0.06, 0.08)), CH_IN + Vector((0.0, -0.06, 0.25)), length=0.12, width=0.06, col=(1.0, 0.25, 0.2), glow=3.5)
arR.data.materials[0] = nl.glow('arrow-red', (1.0, 0.22, 0.16), 3.5)
vis(arR, F('6:tried') - 2, F('6:the') - 2); rc.pulse(arR, F('6:tried'), F('6:the'), CH_IN + Vector((0, -0.06, 0.35)), amount=0.02)
lab('STUCK', CH_IN + Vector((0.0, -0.10, 0.30)), 0.050, F('6:couldn\'t') - 2, F('6:the') + 4, CAMR, m=RED, name='lab-stuck')
for fr, s_ in ((1, 0), (F('6:grown') - 6, 0), (F('6:metal') + 8, 1.0)): collar.scale = (s_, s_, s_); collar.keyframe_insert('scale', frame=fr)
lab('FUSED', CH_IN + Vector((0.0, -0.06, 0.20)), 0.055, F('6:metal') - 2, S.end + 10, CAMR, m=GOLD, name='lab-fused')

# ================================================================ set P: the man smiles at the end =================
REST = rc.merge('relaxed', rc.fingers('R', .3), rc.fingers('L', .3))
man.pose(1, REST, ease=0)
man.face(1, {})
man.face(F('7:new') - 6, {'mouthSmileLeft': 0.0, 'mouthSmileRight': 0.0})
man.face(F('7:today') - 2, {'mouthSmileLeft': 0.85, 'mouthSmileRight': 0.85, 'cheekSquintLeft': 0.4, 'cheekSquintRight': 0.4})
HP = man.head_pos()
HP = Vector(HP)
print('HEAD', tuple(HP))

# ================================================================ the shots ==========================================
at(1)
LOWJ = J + Vector((0.0, 0.0, -0.10))                                      # aim below centre: the jaw sits high, captions low
plan = [
    (0, [(0, J + Vector((0.10, -1.25, 0.05)), J + Vector((0.0, 0, -0.06))), ('1:starts', J + Vector((0.04, -1.05, 0.0)), J + Vector((0.0, 0, -0.08)))],
     {'lens': 45}),
    ('2:start-0.1', [('2:start-0.1', J + Vector((-0.30, -1.35, 0.10)), LOWJ), ('2:lose', J + Vector((-0.12, -1.30, 0.06)), LOWJ), ('3:start', J + Vector((0.0, -1.25, 0.04)), LOWJ)],
     {'lens': 45}),
    ('3:start-0.1', [('3:start-0.1', J + Vector((0.18, -1.30, 0.05)), LOWJ), ('3:fill', J + Vector((0.06, -1.10, 0.02)), J + Vector((0.0, 0, -0.08))), ('3:cow', J + Vector((0.02, -0.95, 0.0)), J + Vector((0.0, 0, -0.08)))],
     {'lens': 45}),
    ('3:cow-0.08', [('3:cow-0.08', C + Vector((0.25, -1.75, 0.10)), C + Vector((0, 0, -0.08))), ('4:cleaned', C + Vector((0.08, -1.40, 0.05)), C + Vector((0, 0, -0.08)))],
     {'lens': 50}),
    ('4:cleaned-0.1', [('4:cleaned-0.1', J + Vector((-0.05, -0.80, 0.02)), J + Vector((0.0, 0, -0.12))), ('4:then', J + Vector((-0.03, -0.70, 0.0)), J + Vector((0.0, 0, -0.13))),
                     ('5:start', J + Vector((0.02, -0.75, 0.0)), J + Vector((0.0, 0, -0.12)))], {'lens': 45}),
    ('5:start-0.1', [('5:start-0.1', J + Vector((0.20, -1.30, 0.10)), LOWJ), ('5:titanium', J + Vector((0.08, -1.25, 0.12)), J + Vector((0.0, 0, -0.02))),
                     ('6:start', J + Vector((0.0, -1.10, 0.10)), J + Vector((0.0, 0, -0.04)))], {'lens': 45}),
    ('6:start-0.1', [('6:start-0.1', R + Vector((-0.22, -1.15, 0.40)), R + Vector((0, 0, 0.06))), ('6:tried', R + Vector((-0.08, -0.80, 0.26)), R + Vector((0, 0, 0.07))),
                     ('6:the', R + Vector((-0.02, -0.62, 0.18)), R + Vector((0, 0, 0.06))), ('7:start', R + Vector((0.0, -0.58, 0.16)), R + Vector((0, 0, 0.06)))], {'lens': 45}),
    ('7:start-0.1', [('7:start-0.1', J + Vector((0.0, -1.00, 0.06)), J + Vector((0.0, 0, -0.02))), ('7:jaw', J + Vector((-0.05, -1.25, 0.08)), LOWJ)],
     {'lens': 45}),
    ('7:new-0.05', [('7:new-0.05', HP + Vector((0.10, -0.95, -0.02)), HP + Vector((0, 0, -0.06))), (S.end, HP + Vector((0.05, -0.75, -0.02)), HP + Vector((0, 0, -0.07)))],
     {'lens': 50, 'fstop': 4}),
]
# a soft light on the jaw, the bull and the bone
for p, tgt in ((J + Vector((0.4, -1.2, 0.6)), J), (C + Vector((0.6, -1.5, 0.8)), C), (R + Vector((0.4, -1.2, 0.9)), R)):
    bpy.ops.object.light_add(type='AREA', location=p); l2 = bpy.context.object; l2.data.energy = 60; l2.data.size = 1.5; rc._aim(l2, tgt)
rc.shots(S, plan, drift=0.0008)
rc.save('scene.blend')
