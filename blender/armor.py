"""armor.py: armour, weapons and impacts for realcast (made for "Could a Knight's Armor Stop a Bullet?", 6 Dec 2026).

    import rc, armor as ar
    plate = ar.cuirass(man)                       # a steel breastplate and backplate shaped on his own body
    mail = ar.mail_shirt(man)                     # a mail shirt with short sleeves (ring pattern, see-through gaps)
    patch = ar.MailPatch(at)                      # real interlinked rings for close-ups; patch.spread(t0, t1, centre)
    stand = ar.stand(at, ar.freeze(plate))        # a frozen copy of the breastplate on a wooden post
    a = ar.arrow(); b = ar.lead_ball(); s = ar.spitzer(); g = ar.early_pistol()
    ar.fly(obj, [(frame, point), ...])            # keyed flight, nose along the path
    ar.flash(at, direction, frame)                # muzzle flash, light and smoke
    ar.dent(obj, point, t0, t1)                   # a dent pressed in by a shape key
    ar.ripple(obj, point, t0, t1)                 # a glowing ring that spreads over the steel from a hit
    ar.mark(at, normal, frame)                    # a glowing proof-mark ring around a dent
Everything is at real size (1 unit = 1 metre).
"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
import rc

ARM = ('shoulder', 'upperarm', 'lowerarm', 'wrist', 'finger', 'metacarpal')
HEAD = ('neck', 'head', 'jaw', 'eye', 'levator', 'oris', 'orbicularis', 'oculi', 'risorius', 'temporalis', 'special', 'tongue')
LEG = ('upperleg', 'lowerleg', 'foot', 'toe')


# ---------------------------------------------------------------------------------------------- materials
def steel(name='steel', col=(0.62, 0.63, 0.65), rough=0.13, scratches=0.5):
    """polished but worn steel: metallic, a slightly uneven roughness and fine hammer marks"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); nt = rc._nt(m); N, L = nt.nodes, nt.links; b = N.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = 1.0
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 14; n1.inputs['Detail'].default_value = 6
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough * 0.7; mr.inputs['To Max'].default_value = rough * 1.5
    L.new(n1.outputs[0], mr.inputs['Value']); L.new(mr.outputs[0], b.inputs['Roughness'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 60; n2.inputs['Detail'].default_value = 3
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 90
    mx = N.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = 0.4
    L.new(vo.outputs['Distance'], mx.inputs[0]); L.new(n2.outputs[0], mx.inputs[2])
    bm = N.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.05 * scratches; bm.inputs['Distance'].default_value = 0.0004
    L.new(mx.outputs[0], bm.inputs['Height']); L.new(bm.outputs[0], b.inputs['Normal'])
    m['rc_bsdf'] = b.name
    return m


def wood(name='wood', col=(0.33, 0.18, 0.08)):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); nt = rc._nt(m); N, L = nt.nodes, nt.links; b = N.get('Principled BSDF')
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60, 60, 4)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    w = N.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 0.6; w.inputs['Distortion'].default_value = 6; w.inputs['Detail'].default_value = 4
    L.new(mp.outputs[0], w.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (col[0] * .55, col[1] * .55, col[2] * .55, 1); cr.color_ramp.elements[1].color = (*col, 1)
    L.new(w.outputs['Fac'], cr.inputs[0]); L.new(cr.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.6
    return m


def lead_mat():
    return bpy.data.materials.get('lead') or rc.mat('lead', (0.20, 0.205, 0.215), rough=0.38, metal=0.7)


def copper_mat():
    m = bpy.data.materials.get('copper')
    if m: return m
    m = rc.mat('copper', (0.85, 0.45, 0.25), rough=0.22); b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Metallic'].default_value = 1.0
    return m


# ---------------------------------------------------------------------------------------------- body shells
def _shell(person, name, keep, gap, thick, smooth=12, frame=1):
    """a copy of the body skin with only the vertices keep(groups, co) says yes to, smoothed, pushed out by gap and
    given thickness; it follows the rig like the body does"""
    body = person.body
    ob = body.copy(); ob.data = body.data.copy(); ob.name = name; bpy.context.scene.collection.objects.link(ob)
    helper = None
    for md in list(ob.modifiers):
        if md.type == 'MASK' and 'helper' in md.name.lower(): helper = (md.vertex_group, md.invert_vertex_group)
        if md.type != 'ARMATURE': ob.modifiers.remove(md)
    names = {g.index: g.name for g in ob.vertex_groups}
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    dl = bm.verts.layers.deform.active
    kill = []
    for v in bm.verts:
        ws = {names[i]: w for i, w in v[dl].items()} if dl else {}
        if helper and helper[0]:
            if ((ws.get(helper[0], 0.0) > 0.5) == helper[1]): kill.append(v); continue   # a helper, hidden on the body
        if not keep(ws, v.co): kill.append(v)
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bm.to_mesh(ob.data); bm.free()
    for p in ob.data.polygons: p.use_smooth = True
    sm = ob.modifiers.new('rc-smooth', 'LAPLACIANSMOOTH'); sm.iterations = smooth; sm.lambda_factor = 2.0; sm.use_volume_preserve = True
    dp = ob.modifiers.new('rc-out', 'DISPLACE'); dp.strength = gap; dp.mid_level = 0.0; dp.direction = 'NORMAL'
    so = ob.modifiers.new('rc-thick', 'SOLIDIFY'); so.thickness = thick; so.offset = 1.0; so.use_rim = True; so.use_even_offset = True
    arm = next((m for m in ob.modifiers if m.type == 'ARMATURE'), None)
    if arm:                                                                  # shape it in rest, then pose it
        bpy.context.view_layer.objects.active = ob
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_move_to_index(modifier=arm.name, index=len(ob.modifiers) - 1)
    ss = ob.modifiers.new('rc-sub', 'SUBSURF'); ss.levels = ss.render_levels = 1
    ob.data.materials.clear()
    return ob


def _w(ws, keys):
    return sum(w for k, w in ws.items() if k.startswith(keys))


def _torso_slices(person, z0, z1, n=28, frame=1):
    """the posed torso's width and depth at n heights between z0 and z1 (world): [(z, cx, cy, half_w, front, back)]"""
    RE = person.rig; MW = RE.matrix_world
    zl, zh = (MW.inverted() @ Vector((0, 0, z0 - 0.05))).z, (MW.inverted() @ Vector((0, 0, z1 + 0.05))).z
    def keep(ws, co):
        return zl < co.z < zh and _w(ws, ARM) < 0.15 and _w(ws, HEAD) < 0.3 and _w(ws, LEG) < 0.5
    tmp = _shell(person, 'rc-probe', keep, 0.0, 0.0, smooth=0)
    for md in list(tmp.modifiers):
        if md.type != 'ARMATURE': tmp.modifiers.remove(md)
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); ev = tmp.evaluated_get(dg)
    pts = np.array([tuple(tmp.matrix_world @ v.co) for v in ev.data.vertices])
    me = tmp.data; bpy.data.objects.remove(tmp); bpy.data.meshes.remove(me)
    out = []
    for i in range(n):
        z = z0 + (z1 - z0) * i / (n - 1)
        sl = pts[np.abs(pts[:, 2] - z) < 0.02]
        if len(sl) < 8: out.append(None); continue
        cx = float(np.median(sl[:, 0])); x = sl[:, 0] - cx
        core = sl[np.abs(x) < 0.08]
        cy = float((np.percentile(core[:, 1], 2) + np.percentile(core[:, 1], 98)) / 2) if len(core) else float(np.median(sl[:, 1]))
        out.append([z, cx, cy, float(np.percentile(np.abs(x), 98)),
                    float(cy - np.percentile(core[:, 1], 1)) if len(core) else 0.1, float(np.percentile(core[:, 1], 99) - cy) if len(core) else 0.1])
    good = [o for o in out if o]                                              # fill gaps, then smooth up and down
    for i, o in enumerate(out):
        if o is None: out[i] = list(min(good, key=lambda g: abs(g[0] - (z0 + (z1 - z0) * i / (n - 1)))))
    arr = np.array(out)
    for _ in range(4): arr[1:-1, 1:] = (arr[:-2, 1:] + 2 * arr[1:-1, 1:] + arr[2:, 1:]) / 4
    return arr


def cuirass(person, name='cuirass', gap=0.02, thick=0.0035, ridge=0.018, bone='spine03', frame=1, seg=96, rows=40, half=False):
    """a smooth steel breastplate and backplate shaped to the person's torso (waist to collar), with a centre ridge,
    a dipped neckline, cut-away armpits and a flared waist. It rides the bone, like a rigid plate does. half=True
    makes the breastplate alone (open at the back), for a plate on a stand."""
    RE = person.rig; MW = RE.matrix_world
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    zb = (MW @ RE.pose.bones['spine04'].head).z - 0.02
    zt = (MW @ RE.pose.bones['neck01'].head).z - 0.03
    sl = _torso_slices(person, zb, zt, frame=frame)
    zs = sl[:, 0]
    def prof(z):
        return [float(np.interp(z, zs, sl[:, k])) for k in range(1, 6)]
    fwd_turn = RE.matrix_world.to_3x3()                                       # the person's own front (-Y) and side (X)
    verts, faces = [], []
    ex = 2.6
    for j in range(rows + 1):
        u = j / rows
        for i in range(seg):
            th = (math.pi * (1.02 + 0.96 * i / (seg - 1))) if half else 2 * math.pi * i / seg   # 0 = his side (+X), 1.5 pi = front
            c, s_ = math.cos(th), math.sin(th)
            front = s_ < 0
            ds = min(abs(th), abs(th - math.pi), abs(th - 2 * math.pi))      # how far round from his side
            dip = 0.035 * math.exp(-((th - 1.5 * math.pi) ** 2) / 0.30) + 0.02 * math.exp(-((th - 0.5 * math.pi) ** 2) / 0.30)
            arm = 0.15 * math.exp(-(ds ** 2) / 0.30)
            ztop = zt - 0.03 - dip - arm
            z = zb + u * (ztop - zb)
            cx, cy, hw, fr, bk = prof(z)
            flare = 0.012 * max(0.0, 1 - u / 0.15) ** 2
            a = hw + gap + flare
            bb = (fr if front else bk) + gap + flare
            x = cx + a * math.copysign(abs(c) ** (2 / ex), c)
            y = cy + bb * math.copysign(abs(s_) ** (2 / ex), s_)
            if front: y -= ridge * math.exp(-((x - cx) / (0.22 * a)) ** 2) * (0.4 + 0.6 * u)
            verts.append((x, y, z))
    for j in range(rows):
        for i in range(seg - 1 if half else seg):
            a0, a1 = j * seg + i, j * seg + (i + 1) % seg
            faces.append((a0, a1, a1 + seg, a0 + seg))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    so = ob.modifiers.new('rc-thick', 'SOLIDIFY'); so.thickness = thick; so.offset = 1.0; so.use_rim = True; so.use_even_offset = True
    ss = ob.modifiers.new('rc-sub', 'SUBSURF'); ss.levels = 1; ss.render_levels = 2
    ob.data.materials.append(steel())
    mw = ob.matrix_world.copy()
    ob.parent = RE; ob.parent_type = 'BONE'; ob.parent_bone = bone
    bpy.context.view_layer.update(); ob.matrix_world = mw
    return ob


def mail_shirt(person, name='mail', gap=0.016, scale=520.0):
    """a mail shirt from the hips to the neck with short sleeves; rings as a see-through pattern"""
    RE = person.rig; MW = RE.matrix_world
    zb = (MW @ RE.pose.bones['pelvis.L'].tail).z - 0.02
    zt = (MW @ RE.pose.bones['neck01'].head).z - 0.03
    zl = MW.inverted() @ Vector((0, 0, zb)); zh = MW.inverted() @ Vector((0, 0, zt))
    def keep(ws, co):
        return zl.z < co.z < zh.z and _w(ws, ('lowerarm', 'wrist', 'finger', 'metacarpal')) < 0.2 and \
            _w(ws, HEAD) < 0.2 and _w(ws, ('lowerleg', 'foot', 'toe')) < 0.2 and _w(ws, ('upperarm02',)) < 0.6
    ob = _shell(person, name, keep, gap, 0.0012, smooth=6)
    ob.data.materials.append(mail_material(scale=scale))
    return ob


def mail_material(name='mail-rings', scale=520.0):
    """rings in two offset rows (UV space), see-through between them; metallic steel"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); nt = rc._nt(m); N, L = nt.nodes, nt.links; b = N.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (0.55, 0.56, 0.58, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.35
    tc = N.new('ShaderNodeTexCoord'); sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = scale
    L.new(tc.outputs['UV'], sc.inputs[0])
    def ring(off):
        a = N.new('ShaderNodeVectorMath'); a.operation = 'ADD'; a.inputs[1].default_value = (off, off * 0.7, 0); L.new(sc.outputs[0], a.inputs[0])
        sx = N.new('ShaderNodeVectorMath'); sx.operation = 'MULTIPLY'; sx.inputs[1].default_value = (1.0, 1.4, 1.0); L.new(a.outputs[0], sx.inputs[0])
        fr = N.new('ShaderNodeVectorMath'); fr.operation = 'FRACTION'; L.new(sx.outputs[0], fr.inputs[0])
        sb = N.new('ShaderNodeVectorMath'); sb.operation = 'SUBTRACT'; sb.inputs[1].default_value = (0.5, 0.5, 0); L.new(fr.outputs[0], sb.inputs[0])
        ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(sb.outputs[0], ln.inputs[0])
        d = N.new('ShaderNodeMath'); d.operation = 'SUBTRACT'; d.inputs[1].default_value = 0.37; L.new(ln.outputs['Value'], d.inputs[0])
        ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(d.outputs[0], ab.inputs[0])
        st = N.new('ShaderNodeMapRange'); st.inputs['From Min'].default_value = 0.09; st.inputs['From Max'].default_value = 0.05
        L.new(ab.outputs[0], st.inputs['Value'])
        return st.outputs['Result'], ab.outputs[0]
    r1, d1 = ring(0.0); r2, d2 = ring(0.5)
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(r1, mx.inputs[0]); L.new(r2, mx.inputs[1])
    L.new(mx.outputs[0], b.inputs['Alpha'])
    hb = N.new('ShaderNodeMath'); hb.operation = 'MAXIMUM'; L.new(r1, hb.inputs[0]); L.new(r2, hb.inputs[1])
    bm = N.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.6; bm.inputs['Distance'].default_value = 0.0006
    L.new(hb.outputs[0], bm.inputs['Height']); L.new(bm.outputs[0], b.inputs['Normal'])
    if hasattr(m, 'surface_render_method'): m.surface_render_method = 'DITHERED'
    return m


def freeze(ob, name=None):
    """a static copy of an object as it looks now (modifiers and pose applied), origin at its centre"""
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
    me.transform(ob.matrix_world)
    c = sum((v.co for v in me.vertices), Vector()) / max(1, len(me.vertices))
    me.transform(Matrix.Translation(-c))
    o = bpy.data.objects.new(name or ob.name + '-frozen', me); bpy.context.scene.collection.objects.link(o); o.location = c
    return o


# ---------------------------------------------------------------------------------------------- props
def stand(at, plate, height=None):
    """a wooden post with a cross bar, and plate (a frozen cuirass) hung on it at chest height"""
    at = Vector(at)
    top = height or (plate.location.z + 0.18)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.04, depth=top, location=at + Vector((0, 0.06, top / 2)))
    post = bpy.context.object; post.name = 'stand-post'; post.data.materials.append(wood())
    bpy.ops.mesh.primitive_cube_add(size=1, location=at + Vector((0, 0.06, top - 0.12))); bar = bpy.context.object
    bar.scale = (0.30, 0.05, 0.05); bar.name = 'stand-bar'; bar.data.materials.append(wood())
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.22, depth=0.05, location=at + Vector((0, 0.06, 0.025))); base = bpy.context.object
    base.name = 'stand-base'; base.data.materials.append(wood())
    for o in (post, bar, base): rc.smooth_shade(o) if hasattr(rc, 'smooth_shade') else None
    plate.location = Vector((at.x, at.y, plate.location.z))
    return [post, bar, base]


def arrow(name='arrow', length=0.76):
    """a war arrow along +X with its bodkin tip at the origin"""
    parts = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.0045, depth=length, location=(-length / 2 - 0.03, 0, 0), rotation=(0, math.pi / 2, 0))
    s = bpy.context.object; s.data.materials.append(wood('shaft', (0.55, 0.40, 0.22))); parts.append(s)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.0065, radius2=0.0, depth=0.045, location=(-0.0225, 0, 0), rotation=(0, math.pi / 2, 0))
    t = bpy.context.object; t.data.materials.append(steel('arrow-steel', (0.35, 0.35, 0.37), 0.4)); parts.append(t)
    for k in range(3):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(-length + 0.02, 0, 0)); f = bpy.context.object
        f.scale = (0.06, 0.012, 1); f.location.y = 0
        f.rotation_euler = (math.radians(90 + 120 * k), 0, 0)
        for v in f.data.vertices: v.co.y += 0.5
        f.data.materials.append(rc.mat('fletch', (0.85, 0.82, 0.75), rough=0.8)); parts.append(f)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for p in parts: p.parent = root
    return root


def lead_ball(name='ball', r=0.0085):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r); o = bpy.context.object; o.name = name
    bpy.ops.object.shade_smooth(); o.data.materials.append(lead_mat())
    o.shape_key_add(name='Basis'); k = o.shape_key_add(name='flat')
    for v in k.data:
        v.co.x *= 0.45; v.co.y *= 1.55; v.co.z *= 1.55                   # flattened against a plate in the YZ plane
    return o


def spitzer(name='bullet', length=0.033, r=0.0039):
    """a modern pointed rifle bullet along +X (tip at +X), copper jacket"""
    prof = []
    for i in range(13):                                                     # ogive nose
        t = i / 12; x = length * 0.55 * t; prof.append((length * 0.45 + x, r * math.sqrt(max(0, 1 - (1 - t) ** 2)) if False else r * (1 - t ** 1.8)))
    prof = [(0.0, r * 0.82), (length * 0.08, r)] + [(x, y) for x, y in prof]
    bm = bmesh.new(); seg = 32; rings = []
    for x, y in prof:
        rings.append([bm.verts.new((x, y * math.cos(2 * math.pi * k / seg), y * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(list(reversed(rings[0])))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    o.location.x = 0; me.transform(Matrix.Translation((-length, 0, 0)))  # tip at the origin
    o.data.materials.append(copper_mat())
    return o


def early_pistol(name='wheellock'):
    """a long 16th century style pistol along +X (muzzle at the origin), wooden stock with a ball pommel"""
    parts = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.012, depth=0.30, location=(-0.15, 0, 0), rotation=(0, math.pi / 2, 0))
    b = bpy.context.object; b.data.materials.append(steel('gun-steel', (0.22, 0.22, 0.24), 0.35)); parts.append(b)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.20, 0, -0.016)); st = bpy.context.object
    st.scale = (0.26, 0.03, 0.022); st.data.materials.append(wood('stock', (0.40, 0.20, 0.08))); parts.append(st)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.36, 0, -0.07)); gr = bpy.context.object
    gr.scale = (0.05, 0.03, 0.14); gr.rotation_euler = (0, math.radians(-28), 0); gr.data.materials.append(wood('stock')); parts.append(gr)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.034, location=(-0.40, 0, -0.14)); pm = bpy.context.object
    pm.data.materials.append(wood('stock')); bpy.ops.object.shade_smooth(); parts.append(pm)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.30, 0.022, -0.008)); lk = bpy.context.object
    lk.scale = (0.09, 0.006, 0.035); lk.data.materials.append(steel('gun-steel')); parts.append(lk)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.022, depth=0.008, location=(-0.30, 0.028, -0.005), rotation=(math.pi / 2, 0, 0))
    wl = bpy.context.object; wl.data.materials.append(steel('gun-steel')); parts.append(wl)
    for p in parts:
        bv = p.modifiers.new('bevel', 'BEVEL'); bv.width = 0.003; bv.segments = 2
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for p in parts: p.parent = root
    return root


def bench(at, length=0.7, height=1.0):
    """a wooden test bench (a block on two legs) to clamp a gun on"""
    at = Vector(at); objs = []
    bpy.ops.mesh.primitive_cube_add(size=1, location=at + Vector((0, 0, height - 0.04))); t = bpy.context.object
    t.scale = (length, 0.16, 0.08); objs.append(t)
    for dx in (-length * 0.38, length * 0.38):
        bpy.ops.mesh.primitive_cube_add(size=1, location=at + Vector((dx, 0, (height - 0.08) / 2))); l = bpy.context.object
        l.scale = (0.07, 0.12, height - 0.08); objs.append(l)
    for o in objs: o.data.materials.append(wood())
    return objs


# ---------------------------------------------------------------------------------------------- motion and effects
def aim(obj, d):
    obj.rotation_mode = 'QUATERNION'; obj.rotation_quaternion = Vector(d).normalized().to_track_quat('X', 'Z')


def fly(obj, keys, linear=True, spin=0.0):
    """keys: [(frame, point), ...]: keyed path, the object's +X along the motion; spin turns it round its axis"""
    obj.rotation_mode = 'QUATERNION'
    for i, (fr, p) in enumerate(keys):
        obj.location = p; obj.keyframe_insert('location', frame=fr)
        d = (Vector(keys[min(i + 1, len(keys) - 1)][1]) - Vector(keys[max(i - 1, 0)][1]))
        if d.length > 1e-6:
            q = d.normalized().to_track_quat('X', 'Z')
            if spin: q = q @ Matrix.Rotation(spin * fr, 4, 'X').to_quaternion()
            obj.rotation_quaternion = q; obj.keyframe_insert('rotation_quaternion', frame=fr)
    if linear and obj.animation_data and obj.animation_data.action:
        for fc in rc._fcurves(obj.animation_data.action):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'


def flash(at, d, frame, size=0.09, smoke=True):
    """muzzle flash at the muzzle pointing along d, for two frames, a light, and a puff of grey smoke"""
    at, d = Vector(at), Vector(d).normalized(); objs = []
    m = rc.mat('flash', (1.0, 0.6, 0.15), emit=(1.0, 0.55, 0.12), emit_strength=40.0)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=size * 0.35, radius2=0.0, depth=size, location=at + d * size * 0.5)
    c = bpy.context.object; c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = (-d).to_track_quat('Z', 'Y'); c.data.materials.append(m); objs.append(c)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=size * 0.28, location=at + d * size * 0.12); s = bpy.context.object
    s.data.materials.append(m); objs.append(s)
    for o in objs:
        rc.show(o, 1, False); rc.show(o, frame, True); rc.show(o, frame + 2, False)
    bpy.ops.object.light_add(type='POINT', location=at + d * 0.05); L = bpy.context.object; L.data.color = (1.0, 0.7, 0.35); L.data.shadow_soft_size = 0.05
    for fr, e in ((frame - 1, 0), (frame, 400), (frame + 2, 120), (frame + 5, 0)):
        L.data.energy = e; L.data.keyframe_insert('energy', frame=fr)
    if smoke:
        sm = rc.mat('smoke', (0.55, 0.55, 0.54), rough=1.0, alpha=0.16)
        rnd = random.Random(frame)
        for k in range(7):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.03, location=at); p = bpy.context.object; p.data.materials.append(sm)
            bpy.ops.object.shade_smooth()
            dd = (d + Vector([rnd.uniform(-.35, .35) for _ in range(3)])).normalized()
            for fr, t, sc in ((frame - 1, 0, 0.01), (frame, 0.02, 0.6), (frame + 8, 0.16, 1.6), (frame + 40, 0.30, 2.6)):
                p.location = at + dd * t + Vector((0, 0, 0.0 if t < .1 else t * 0.15)); p.scale = (sc,) * 3
                p.keyframe_insert('location', frame=fr); p.keyframe_insert('scale', frame=fr)
            rc.show(p, 1, False); rc.show(p, frame, True); rc.show(p, frame + 42, False)
            objs.append(p)
    return objs


def _verts_near(ob, point, radius):
    inv = ob.matrix_world.inverted(); pl = inv @ Vector(point)
    return pl, [(v.index, (v.co - pl).length) for v in ob.data.vertices if (v.co - pl).length < radius]


def dent(ob, point, t0, t1, radius=0.03, depth=0.006, direction=None, name='dent'):
    """press a smooth dent into a (frozen) plate at point, opening between frames t0 and t1"""
    if not ob.data.shape_keys: ob.shape_key_add(name='Basis')
    k = ob.shape_key_add(name=name, from_mix=False)
    pl, near = _verts_near(ob, point, radius)
    dirl = (ob.matrix_world.inverted().to_3x3() @ Vector(direction)).normalized() if direction else None
    for i, d in near:
        f = 0.5 * (1 + math.cos(math.pi * d / radius))
        n = dirl if dirl else -ob.data.vertices[i].normal
        k.data[i].co = ob.data.vertices[i].co + n * depth * f
    for fr, v in ((t0, 0.0), (t1, 1.0)):
        k.value = v; k.keyframe_insert('value', frame=fr)
    return k


def ripple(ob, point, t0, t1, col=(1.0, 0.55, 0.08), reach=0.35, width=0.035, glow=6.0):
    """a glowing ring spreads over a steel object from point between t0 and t1 (the force of a hit spreading out)"""
    for i, m0 in enumerate(ob.data.materials):
        m = m0.copy(); ob.data.materials[i] = m; nt = m.node_tree; N, L = nt.nodes, nt.links
        b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        geo = N.new('ShaderNodeNewGeometry'); tc = N.new('ShaderNodeTexCoord')
        ds = N.new('ShaderNodeVectorMath'); ds.operation = 'DISTANCE'; ds.inputs[1].default_value = tuple(point)
        L.new(geo.outputs['Position'], ds.inputs[0])
        rv = N.new('ShaderNodeValue'); rv.name = 'rc-ripple'; rv.outputs[0].default_value = 0.0
        sb = N.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'; L.new(ds.outputs['Value'], sb.inputs[0]); L.new(rv.outputs[0], sb.inputs[1])
        ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(sb.outputs[0], ab.inputs[0])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = width; mr.inputs['From Max'].default_value = 0.0
        L.new(ab.outputs[0], mr.inputs['Value'])
        fv = N.new('ShaderNodeValue'); fv.name = 'rc-ripple-fade'; fv.outputs[0].default_value = 0.0
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(mr.outputs['Result'], mu.inputs[0]); L.new(fv.outputs[0], mu.inputs[1])
        # a second, softer ring behind the first
        sb2 = N.new('ShaderNodeMath'); sb2.operation = 'SUBTRACT'; sb2.inputs[1].default_value = width * 2.2; L.new(sb.outputs[0], sb2.inputs[0])
        ab2 = N.new('ShaderNodeMath'); ab2.operation = 'ABSOLUTE'; L.new(sb2.outputs[0], ab2.inputs[0])
        mr2 = N.new('ShaderNodeMapRange'); mr2.inputs['From Min'].default_value = width; mr2.inputs['From Max'].default_value = 0.0; mr2.inputs['To Max'].default_value = 0.5
        L.new(ab2.outputs[0], mr2.inputs['Value'])
        mu2 = N.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; L.new(mr2.outputs['Result'], mu2.inputs[0]); L.new(fv.outputs[0], mu2.inputs[1])
        ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; L.new(mu.outputs[0], ad.inputs[0]); L.new(mu2.outputs[0], ad.inputs[1])
        b.inputs['Emission Color'].default_value = (*col, 1)
        gm = N.new('ShaderNodeMath'); gm.operation = 'MULTIPLY'; gm.inputs[1].default_value = glow; L.new(ad.outputs[0], gm.inputs[0])
        L.new(gm.outputs[0], b.inputs['Emission Strength'])
        for fr, r, f in ((t0 - 1, 0.0, 0.0), (t0, 0.0, 1.0), (t1 - 6, reach * 0.85, 0.9), (t1, reach, 0.0)):
            rv.outputs[0].default_value = r; rv.outputs[0].keyframe_insert('default_value', frame=fr)
            fv.outputs[0].default_value = f; fv.outputs[0].keyframe_insert('default_value', frame=fr)


def mark(at, normal, frame, r=0.03, col=(1.0, 0.8, 0.2), glow=8.0, hold=None):
    """a glowing ring that pops around a dent (the proof mark)"""
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * 0.06, major_segments=64, minor_segments=8, location=at)
    o = bpy.context.object; o.name = 'proof-ring'; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(normal).to_track_quat('Z', 'Y')
    o.data.materials.append(rc.mat('proof-ring', col, emit=col, emit_strength=glow))
    rc.pop(o, frame, hold)
    return o


class MailPatch:
    """real interlinked rings (European 4-in-1 look) on a slightly curved patch, for close-ups. The patch lies in the
    XZ plane facing -Y, centred on at. spread(t0, t1, centre) pushes the rings around a point apart (a sharp point
    forcing its way through)."""
    def __init__(self, at, w=0.16, h=0.16, ring=0.0042, wire=0.00062, curve=0.25, name='mail-patch', backing=True):
        self.at = Vector(at)
        dx, dz = ring * 1.55, ring * 1.05
        nx, nz = int(w / dx), int(h / dz)
        bpy.ops.mesh.primitive_torus_add(major_radius=ring, minor_radius=wire, major_segments=24, minor_segments=8, location=(0, 0, 0))
        t = bpy.context.object; tv = np.array([v.co[:] for v in t.data.vertices]); tf = [list(p.vertices) for p in t.data.polygons]
        bpy.data.objects.remove(t)
        verts, faces, centres = [], [], []
        for j in range(nz):
            for i in range(nx):
                x = (i - nx / 2) * dx + (dx / 2 if j % 2 else 0); z = (j - nz / 2) * dz
                y = curve * (x * x) / (w * 0.5)                         # bend round like a chest
                tilt = math.radians(28 if j % 2 else -28)
                R = Matrix.Rotation(tilt, 3, 'Z') @ Matrix.Rotation(math.radians(90), 3, 'X')
                c = np.array((x, y, z)); off = len(verts)
                verts += [tuple(np.array(R @ Vector(v)) + c) for v in tv]
                faces += [[off + a for a in f] for f in tf]
                centres.append(Vector(c))
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
        for p in me.polygons: p.use_smooth = True
        self.obj = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(self.obj); self.obj.location = self.at
        self.obj.data.materials.append(steel('ring-steel', (0.58, 0.59, 0.61), 0.3, 0.2))
        self.centres, self.nv = centres, len(tv)
        if backing:                                                     # dark padded cloth under the rings
            bpy.ops.mesh.primitive_plane_add(size=1, location=self.at + Vector((0, 0.006, 0))); p = bpy.context.object
            p.scale = (w * 1.6, h * 1.6, 1); p.rotation_euler = (math.radians(90), 0, 0)
            sd = p.modifiers.new('bend', 'SIMPLE_DEFORM'); sd.deform_method = 'BEND'; sd.deform_axis = 'Y'; sd.angle = math.radians(-35)
            p.data.materials.append(rc.mat('gambeson', (0.16, 0.12, 0.09), rough=0.95)); self.backing = p

    def spread(self, t0, t1, centre, radius=0.018, push=0.007):
        """rings within radius of centre (local x, z) move outward and tip back"""
        ob = self.obj
        if not ob.data.shape_keys: ob.shape_key_add(name='Basis')
        k = ob.shape_key_add(name='spread', from_mix=False); cx, cz = centre
        co = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        for n, c in enumerate(self.centres):
            dvec = Vector((c.x - cx, 0, c.z - cz)); d = dvec.length
            if d > radius * 2.2: continue
            f = max(0.0, 1 - d / (radius * 2.2)) ** 1.2
            mv = (dvec.normalized() if d > 1e-6 else Vector((0, 0, 1))) * push * f + Vector((0, 0.004 * f, 0))
            co[n * self.nv:(n + 1) * self.nv] += np.array(mv)
        k.data.foreach_set('co', co.ravel())
        for fr, v in ((t0, 0.0), (t1, 1.0)):
            k.value = v; k.keyframe_insert('value', frame=fr)
        return k


def sparks(at, frame, n=26, col=(1.0, 0.6, 0.15), speed=0.25, life=9, seed=3, size=0.0012, direction=(0, -1, 0.3)):
    """hot sparks thrown off a scrape or a hit"""
    rnd = random.Random(seed); m = rc.mat('spark', col, emit=col, emit_strength=30.0); objs = []
    for k in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=4, radius=size, location=at); s = bpy.context.object; s.data.materials.append(m)
        d = (Vector(direction).normalized() + Vector([rnd.uniform(-.8, .8) for _ in range(3)])).normalized()
        f0 = frame + rnd.randint(0, 3); v = speed * rnd.uniform(.5, 1.2)
        s.scale = (1, 1, 1)
        for fr in range(f0, f0 + life + 1):
            t = (fr - f0) / 30.0
            s.location = Vector(at) + d * v * t * 30 * 0.1 + Vector((0, 0, -0.5 * 9.8 * t * t * 0.05)); s.keyframe_insert('location', frame=fr)
        rc.show(s, 1, False); rc.show(s, f0, True); rc.show(s, f0 + life, False); objs.append(s)
    return objs
