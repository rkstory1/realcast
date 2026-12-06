"""nails.py: nail clippings, piles of them, a pool, a glass tank of water, a sea, an island outline and labels.
Built for 007 (Could Everyone's Toenails Build an Island?). Every size is real (metres) unless a set is scaled."""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix
import rc


def keratin(name='keratin', col=(0.86, 0.78, 0.62)):
    """Nail: pale cream, a little see-through at thin edges, soft gloss."""
    m = rc.mat(name, col, rough=0.38, sss=0.25)
    b = m.node_tree.nodes.get('Principled BSDF')
    if 'Subsurface Radius' in b.inputs: b.inputs['Subsurface Radius'].default_value = (0.002, 0.0015, 0.001)
    if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.25
    nt = m.node_tree
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2200; n.inputs['Detail'].default_value = 6
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.15
    nt.links.new(n.outputs[0], bm.inputs['Height']); nt.links.new(bm.outputs[0], b.inputs['Normal'])
    return m


def clipping_mesh(name='clip', width=0.016, length=0.0022, thick=0.0008, arc=120, curl=0.25, seed=0, ridges=True, nu=36, nv=5):
    """A crescent of nail, centred on its origin, lying in XY (concave side to -Y). width = chord across the toe,
    length = how much nail was cut (the crescent's depth), thick = plate thickness. curl bends it across its width
    like a real nail plate (fraction of the width)."""
    rnd = random.Random(seed)
    a0 = math.radians(arc)
    R = (width / 2) / math.sin(a0 / 2)                       # outer radius from chord
    bm = bmesh.new()
    rows = []
    for i in range(nu + 1):
        u = i / nu
        th = -a0 / 2 + a0 * u
        taper = math.sin(math.pi * u) ** 0.55                 # pointed ends
        d = length * (0.25 + 0.75 * taper) * (1 + rnd.uniform(-0.04, 0.04))
        row = []
        for j in range(nv + 1):
            v = j / nv
            r = R - d * v
            x, y = r * math.sin(th), r * math.cos(th) - R + length / 2
            z = curl * width * (1 - (2 * u - 1) ** 2) * 0.5     # arched across the width
            t = thick * (0.35 + 0.65 * taper)
            row.append((x, y, z, t))
        rows.append(row)
    top, bot = [], []
    for row in rows:
        top.append([bm.verts.new((x, y, z + t / 2)) for x, y, z, t in row])
        bot.append([bm.verts.new((x, y, z - t / 2)) for x, y, z, t in row])
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            bm.faces.new((bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j], bot[i][j]))
    for i in range(nu):                                        # the two long edges (the cut edge and the free edge)
        bm.faces.new((bot[i][0], bot[i + 1][0], top[i + 1][0], top[i][0]))
        bm.faces.new((top[i][nv], top[i + 1][nv], bot[i + 1][nv], bot[i][nv]))
    for i in (0, nu):                                          # the two tips
        for j in range(nv):
            f = (top[i][j], top[i][j + 1], bot[i][j + 1], bot[i][j])
            bm.faces.new(f if i == nu else f[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me


def clipping(name='clip', mat=None, at=(0, 0, 0), big=False, seed=0):
    """One clipping object. big=True: a big-toe crescent (17 mm), else a small toe (8 mm)."""
    if big: me = clipping_mesh(name, width=0.017, length=0.0024, thick=0.0012, arc=110, seed=seed)
    else: me = clipping_mesh(name, width=0.008, length=0.0016, thick=0.0007, arc=125, seed=seed)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat or keratin())
    ob.location = at
    return ob


def variants(mat, n=6, coll_name='clip-variants', low=True):
    """A hidden collection of n clipping shapes (some big, some small) for instancing."""
    coll = bpy.data.collections.new(coll_name); bpy.context.scene.collection.children.link(coll)
    obs = []
    for k in range(n):
        big = k < 2
        me = clipping_mesh(f'cv{k}', width=0.017 if big else 0.008 + 0.002 * (k % 2), length=0.0024 if big else 0.0016,
                           thick=0.0011 if big else 0.0007, arc=110 if big else 125, seed=k, curl=0.22 + 0.04 * k,
                           nu=14 if low else 36, nv=2 if low else 5)
        o = bpy.data.objects.new(f'cv{k}', me); coll.objects.link(o); o.data.materials.append(mat); obs.append(o)
    coll.hide_render = True; coll.hide_viewport = True
    for o in obs: o.hide_render = False
    lc = bpy.context.view_layer.layer_collection.children[coll_name]; lc.exclude = True
    return coll


def _out(node, t):
    return next(o for o in node.outputs if o.type == t and getattr(o, 'enabled', True))


def scatter(surface, coll, density, scale=1.0, seed=0, name='scatter', max_angle=0.0):
    """Geometry nodes: instances of the collection's clippings strewn over `surface` with random turns (a carpet of
    clippings). density per square metre. Real size times `scale`."""
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; L = ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    dist = N.new('GeometryNodeDistributePointsOnFaces'); dist.inputs['Density'].default_value = density
    dist.inputs['Seed'].default_value = seed
    ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = coll
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    inst = N.new('GeometryNodeInstanceOnPoints'); inst.inputs['Pick Instance'].default_value = True
    rv = N.new('FunctionNodeRandomValue'); rv.data_type = 'FLOAT_VECTOR'
    rv.inputs['Min'].default_value = (-0.9, -0.9, 0); rv.inputs['Max'].default_value = (0.9, 0.9, 6.283)
    rv.inputs['Seed'].default_value = seed + 3
    rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    rs.inputs['Min'].default_value = 0.8 * scale; rs.inputs['Max'].default_value = 1.25 * scale
    rs.inputs['Seed'].default_value = seed + 5
    real = N.new('GeometryNodeRealizeInstances')
    L.new(gi.outputs[0], dist.inputs['Mesh']); L.new(dist.outputs['Points'], inst.inputs['Points'])
    L.new(ci.outputs[0], inst.inputs['Instance']); L.new(_out(rv, 'VECTOR'), inst.inputs['Rotation'])
    L.new(_out(rs, 'VALUE'), inst.inputs['Scale'])
    jo = N.new('GeometryNodeJoinGeometry')
    L.new(inst.outputs[0], jo.inputs[0]); L.new(gi.outputs[0], jo.inputs[0])
    L.new(jo.outputs[0], go.inputs[0])
    mod = surface.modifiers.new(name, 'NODES'); mod.node_group = ng
    return mod


def pile_material(name='pile', scale=60.0, col=(0.90, 0.84, 0.70)):
    """A far-away carpet of clippings: cream with crescent-like voronoi edges, shade and bump."""
    m = rc.mat(name, col, rough=0.5)
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    vo2 = nt.nodes.new('ShaderNodeTexVoronoi'); vo2.inputs['Scale'].default_value = scale * 0.5
    nt.links.new(tc.outputs['Object'], vo2.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.45, 0.38, 0.28, 1); ramp.color_ramp.elements[1].position = 0.08
    ramp.color_ramp.elements[1].color = (*col, 1)
    nt.links.new(vo.outputs['Distance'], ramp.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 0.25
    nt.links.new(ramp.outputs['Color'], mix.inputs['A']); nt.links.new(vo2.outputs['Distance'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6
    nt.links.new(vo.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def box(name, size, at, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at); o = bpy.context.object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m)
    return o


def tiles(name='tiles', col=(0.25, 0.62, 0.85), scale=4.0):
    """Pool tiles: small squares with pale grout."""
    m = rc.mat(name, col, rough=0.15)
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.0; br.inputs['Scale'].default_value = scale
    br.inputs['Color1'].default_value = (*col, 1); br.inputs['Color2'].default_value = (col[0] * 0.92, col[1] * 0.95, col[2], 1)
    br.inputs['Mortar'].default_value = (0.85, 0.9, 0.92, 1); br.inputs['Mortar Size'].default_value = 0.03
    br.inputs['Brick Width'].default_value = 0.5; br.inputs['Row Height'].default_value = 0.5
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    return m


def olympic_pool(at, name='pool', deck=None):
    """A 50 x 25 x 2 m pool (FINA), drained, tiled, with 10 lane lines on the floor; the rim at at.z.
    Returns (objects, inner box min, max)."""
    at = Vector(at)
    L, W, D, rim = 50.0, 25.0, 2.0, 1.2
    t = tiles(name + '-tiles', scale=0.5)
    edge = rc.mat(name + '-edge', (0.92, 0.92, 0.90), rough=0.6)
    lane = rc.mat(name + '-lane', (0.05, 0.12, 0.40), rough=0.3)
    obs = []
    obs.append(box(name + '-floor', (L, W, 0.1), at + Vector((0, 0, -D - 0.05)), t))
    for s in (-1, 1):
        obs.append(box(name + f'-wallx{s}', (0.3, W + 0.6, D), at + Vector((s * (L / 2 + 0.15), 0, -D / 2)), t))
        obs.append(box(name + f'-wally{s}', (L, 0.3, D), at + Vector((0, s * (W / 2 + 0.15), -D / 2)), t))
        obs.append(box(name + f'-copx{s}', (rim, W + 2 * rim, 0.12), at + Vector((s * (L / 2 + rim / 2), 0, 0.0)), edge))
        obs.append(box(name + f'-copy{s}', (L, rim, 0.12), at + Vector((0, s * (W / 2 + rim / 2), 0.0)), edge))
    for k in range(8):
        y = -W / 2 + 2.5 + 2.5 * k + 1.25
        obs.append(box(name + f'-lane{k}', (L - 4, 0.25, 0.02), at + Vector((0, y, -D + 0.01)), lane))
        for s in (-1, 1):
            obs.append(box(name + f'-t{k}{s}', (0.25, 1.0, 0.02), at + Vector((s * (L / 2 - 2.5), y, -D + 0.01)), lane))
    return obs, at + Vector((-L / 2, -W / 2, -D)), at + Vector((L / 2, W / 2, 0))


def water_mat(name='water', col=(0.35, 0.68, 0.82), alpha=0.32):
    """Water in a tank, drawn as tinted see-through (Eevee refraction through two layers reads as nothing)."""
    m = rc.mat(name, col, rough=0.04, alpha=alpha)
    return m


def glass_mat(name='glass'):
    return rc.mat(name, (0.92, 0.97, 1.0), rough=0.02, alpha=0.10)


def tank(at, w, d, h, name='tank'):
    """A glass tank with a thin black frame on every edge; at = the middle of its floor. Returns (glass, frame parts)."""
    at = Vector(at)
    g = box(name, (w, d, h), at + Vector((0, 0, h / 2)), glass_mat())
    g.modifiers.new('hollow', 'SOLIDIFY').thickness = 0.004
    fm = rc.mat(name + '-frame', (0.03, 0.03, 0.03), rough=0.35)
    t = 0.008; parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box(name + '-post', (t, t, h), at + Vector((sx * w / 2, sy * d / 2, h / 2)), fm))
        for z in (0, h):
            parts.append(box(name + '-rx', (t, d, t), at + Vector((sx * w / 2, 0, z)), fm))
    for sy in (-1, 1):
        for z in (0, h):
            parts.append(box(name + '-ry', (w, t, t), at + Vector((0, sy * d / 2, z)), fm))
    return g, parts


def sea(at, size, name='sea', col=(0.02, 0.18, 0.28), wave=0.35, wave_scale=1.0):
    """A big flat sea with small waves (bump only), glossy so it takes the sky."""
    bpy.ops.mesh.primitive_plane_add(size=size, location=at); o = bpy.context.object; o.name = name
    m = rc.mat(name, col, rough=0.06)
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 40 * wave_scale
    n.inputs['Detail'].default_value = 8; n.inputs['Roughness'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = wave
    nt.links.new(n.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    o.data.materials.append(m)
    return o


def label(text, at, size, m, a, b, name, face=None, font=None, up=(0, 0, 1)):
    """A glowing 3D label that pops in on frame a and leaves on b; it faces `face` (a point) with `up` as its up."""
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = text; cu.size = size; cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'; cu.extrude = size * .06; cu.bevel_depth = size * .012
    if font: cu.font = font
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob); ob.data.materials.append(m)
    ob.location = at; ob.visible_shadow = False
    if face is not None:
        z = (Vector(face) - Vector(at)).normalized()
        x = Vector(up).cross(z)
        if x.length < 1e-4: x = Vector((1, 0, 0))
        x.normalize(); y = z.cross(x)
        ob.rotation_euler = Matrix((x, y, z)).transposed().to_euler()
    else:
        ob.rotation_euler = (math.radians(90), 0, 0)
    rc.show(ob, 1, False); rc.show(ob, a, True); rc.show(ob, b, False)
    ob.scale = (0.6,) * 3; ob.keyframe_insert('scale', frame=a); ob.scale = (1,) * 3; ob.keyframe_insert('scale', frame=a + 5)
    return ob


def deck(name, x0, x1, y0, y1, holes, m, z=0.0):
    """A flat deck from x0..x1, y0..y1 with rectangular holes [(hx0, hx1, hy0, hy1)], one mesh (so a world-space
    texture runs on unbroken)."""
    xs = sorted({x0, x1} | {h[0] for h in holes} | {h[1] for h in holes})
    ys = sorted({y0, y1} | {h[2] for h in holes} | {h[3] for h in holes})
    bm = bmesh.new(); V = {}
    def v(x, y):
        if (x, y) not in V: V[(x, y)] = bm.verts.new((x, y, z))
        return V[(x, y)]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if any(h[0] <= cx <= h[1] and h[2] <= cy <= h[3] for h in holes): continue
            bm.faces.new((v(xs[i], ys[j]), v(xs[i + 1], ys[j]), v(xs[i + 1], ys[j + 1]), v(xs[i], ys[j + 1])))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m)
    return o


def concrete(name='concrete', col=(0.50, 0.48, 0.45), scale=1.0):
    """Light poured concrete in square slabs, by world position (no UVs needed)."""
    m = rc.mat(name, col, rough=0.85)
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.0; br.inputs['Scale'].default_value = 0.5 * scale
    br.inputs['Color1'].default_value = (*col, 1); br.inputs['Color2'].default_value = (col[0] * 0.95, col[1] * 0.95, col[2] * 0.94, 1)
    br.inputs['Mortar'].default_value = (col[0] * 0.6, col[1] * 0.6, col[2] * 0.6, 1); br.inputs['Mortar Size'].default_value = 0.01
    br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 30.0
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.18
    nt.links.new(br.outputs['Color'], mx.inputs['A']); nt.links.new(n.outputs['Color'], mx.inputs['B'])
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15
    nt.links.new(n.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def table(at, w=0.9, d=0.6, h=0.75, m=None):
    """A plain wooden table; returns its top height."""
    m = m or rc.mat('table-wood', (0.36, 0.22, 0.12), rough=0.45)
    at = Vector(at)
    box('table-top', (w, d, 0.04), at + Vector((0, 0, h - 0.02)), m)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('table-leg', (0.05, 0.05, h - 0.04), at + Vector((sx * (w / 2 - 0.05), sy * (d / 2 - 0.05), (h - 0.04) / 2)), m)
    return at.z + h


def font():
    for p in ('/System/Library/Fonts/Supplemental/Arial Black.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'):
        if os.path.exists(p): return bpy.data.fonts.load(p)
    return None


def manhattan(scale=0.001):
    """Manhattan's outline (rough, from lat/lon), in metres times scale, centred, long axis along +Y."""
    ll = [(40.701, -74.017), (40.709, -74.016), (40.725, -74.012), (40.742, -74.009), (40.758, -74.004),
          (40.772, -73.994), (40.785, -73.988), (40.803, -73.975), (40.820, -73.962), (40.836, -73.951),
          (40.850, -73.946), (40.864, -73.935), (40.873, -73.928), (40.878, -73.921), (40.877, -73.911),
          (40.872, -73.909), (40.865, -73.915), (40.852, -73.925), (40.835, -73.934), (40.818, -73.933),
          (40.805, -73.930), (40.795, -73.927), (40.785, -73.937), (40.776, -73.942), (40.762, -73.955),
          (40.745, -73.969), (40.735, -73.973), (40.725, -73.972), (40.712, -73.977), (40.708, -73.997),
          (40.703, -74.009)]
    lat0 = sum(p[0] for p in ll) / len(ll); lon0 = sum(p[1] for p in ll) / len(ll)
    kx = 111320 * math.cos(math.radians(lat0)); ky = 110540
    pts = [Vector(((lo - lon0) * kx * scale, (la - lat0) * ky * scale, 0)) for la, lo in ll]
    # turn so the island's long axis runs along +Y
    a = math.atan2(pts[12].y - pts[0].y, pts[12].x - pts[0].x) - math.pi / 2
    R = Matrix.Rotation(-a, 3, 'Z')
    return [R @ p for p in pts]


def polygon(name, pts, at, m, z=0.0):
    bm = bmesh.new()
    vs = [bm.verts.new(p + Vector((0, 0, z))) for p in pts]
    f = bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=[f])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = at; o.data.materials.append(m)
    return o


def outline(name, pts, at, r, m, closed=True):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p.x, p.y, p.z, 1)
    sp.use_cyclic_u = closed
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    o.location = at; o.data.materials.append(m)
    return o


def steel(name='clipper-steel'):
    return rc.mat(name, (0.78, 0.79, 0.80), rough=0.18, metal=1.0)


def clipper(name='clipper'):
    """A toenail clipper, 8 cm long, jaws at its origin pointing +X, lever on top. Returns (root, upper jaw, lever).
    Close it by turning the upper jaw about Y (degrees, see snap)."""
    m = steel()
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    def bar(n, size, at, rot=(0, 0, 0), parent=root):
        bpy.ops.mesh.primitive_cube_add(size=1, location=at); o = bpy.context.object; o.name = n
        o.scale = size; bpy.ops.object.transform_apply(scale=True)
        bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = min(size) * 0.45; bv.segments = 3
        o.rotation_euler = [math.radians(a) for a in rot]
        o.data.materials.append(m); o.parent = parent
        for p in o.data.polygons: p.use_smooth = True
        return o
    lower = bar(name + '-lower', (0.075, 0.016, 0.0022), (-0.0375, 0, -0.0035))
    hinge = bpy.data.objects.new(name + '-hinge', None); bpy.context.scene.collection.objects.link(hinge)
    hinge.parent = root; hinge.location = (-0.072, 0, -0.002)
    upper = bar(name + '-upper', (0.075, 0.016, 0.0022), (0.0355, 0, 0.0035), rot=(0, -2.0, 0), parent=hinge)
    jaw_l = bar(name + '-jawl', (0.004, 0.016, 0.003), (-0.001, 0, -0.0016))
    jaw_u = bar(name + '-jawu', (0.004, 0.016, 0.003), (0.071, 0, 0.0016), parent=hinge)
    piv = bpy.data.objects.new(name + '-pivot', None); bpy.context.scene.collection.objects.link(piv)
    piv.parent = root; piv.location = (-0.012, 0, 0.006)
    lever = bar(name + '-lever', (0.062, 0.013, 0.0022), (-0.031, 0, 0.0025), rot=(0, 8, 0), parent=piv)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.002, depth=0.012, location=(-0.012, 0, 0.0)); pin = bpy.context.object
    pin.data.materials.append(m); pin.parent = root
    return root, hinge, piv


def snap(hinge, lever, frame, open_deg=-4.0):
    """Squeeze: the lever presses and the upper jaw closes on frame, then springs back."""
    for fr, a, l in ((frame - 8, open_deg, 8), (frame, 0.0, -6), (frame + 6, 0.0, -6), (frame + 14, open_deg, 8)):
        hinge.rotation_euler = (0, math.radians(a), 0); hinge.keyframe_insert('rotation_euler', frame=fr)
        lever.rotation_euler = (0, math.radians(l), 0); lever.keyframe_insert('rotation_euler', frame=fr)


def glow(name, col=(1.0, 0.78, 0.15), strength=6.0):
    return rc.mat(name, col, emit=col, emit_strength=strength)
