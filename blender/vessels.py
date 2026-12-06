"""vessels.py: a fine, anatomical blood-vessel net in the exact shape of an rc.Person, and a chase camera for routes on
rc.Globe. Made for the v2 of "How far your blood vessels reach" (6 Dec 2026), after the first try (rc.vessel_body)
read as a thick wire cage instead of a body.

    import rc, vessels as vs
    net = vs.Net(man, offset=(0.84, 0, 0))     # trunks + capillaries that hug the skin, beside him
    net.drain(t0, t1)                          # everything runs back to nothing (capillaries first, then trunks)
    net.grow(t0, t1, ['body'])                 # 'body', 'hands', 'feet', 'trunks-body', 'trunks-hands', 'trunks-feet', 'trunks'
    keys = vs.chase(S, globe, route, '4:york', '4:europe+0.4')   # camera keys that ride the growing tip

Every capillary starts on a trunk, goes out to the skin and then runs along it (a random walk kept a few mm under the
skin), with smaller side branches. So the outline of the body, the fingers and the toes read clearly, and a drain or
a grow moves every vessel back to (or out of) its trunk.
"""
import bpy, math, random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import rc

RED = ((0.86, 0.035, 0.03), (0.62, 0.01, 0.02), (0.36, 0.0, 0.03))      # bright artery, artery, vein


def _surface(person, frame):
    """the posed body skin as a BVH tree (clothes cut-outs and subdivision turned off for the read)"""
    sc = bpy.context.scene; sc.frame_set(frame)
    body = person.body; saved = []
    for m in body.modifiers:
        if (m.type == 'MASK' and m.name.startswith('Delete')) or m.type == 'SUBSURF':
            saved.append((m, m.show_viewport, m.show_render)); m.show_viewport = m.show_render = False
    bpy.context.view_layer.update()
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); MW = body.matrix_world.copy()
    verts = [MW @ v.co for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    for m, a, b in saved: m.show_viewport, m.show_render = a, b
    bpy.context.view_layer.update()
    return BVHTree.FromPolygons(verts, polys)


class Net:
    def __init__(self, person, offset=(0, 0, 0), frame=1, seed=11, density=260, depth=0.0035, cap_r=(0.0011, 0.0019), small=1.3,
                 name='vessels'):
        sc = bpy.context.scene; sc.frame_set(frame); bpy.context.view_layer.update()
        self.rnd = rnd = random.Random(seed); small_k = small
        bvh = _surface(person, frame); self.bvh = bvh
        RE = person.rig.evaluated_get(bpy.context.evaluated_depsgraph_get()); MW = RE.matrix_world.copy()
        fwd = (MW.to_3x3() @ Vector((0, -1, 0))).normalized()
        H = lambda b: MW @ RE.pose.bones[b].head
        T = lambda b: MW @ RE.pose.bones[b].tail
        mid = lambda a, b, t=0.5: a.lerp(b, t)

        # ---- the trunks: (region, points, r0, r1) ----------------------------------------------------------------
        trunks = []
        pel = mid(H('pelvis.L'), H('pelvis.R')) + fwd * 0.03
        arch = mid(H('spine01'), H('neck01'), 0.4) + fwd * 0.05
        heart = mid(H('spine02'), H('spine01')) + fwd * 0.07 + (MW.to_3x3() @ Vector((0.02, 0, 0)))
        aorta = [arch, heart, H('spine03') + fwd * 0.06, H('spine04') + fwd * 0.06, H('spine05') + fwd * 0.05, pel]
        trunks.append(('body', aorta, 0.010, 0.0075))
        trunks.append(('body', [arch, H('neck01') + fwd * 0.02, H('neck02') + fwd * 0.02, H('neck03') + fwd * 0.02, H('head') + fwd * 0.03,
                                mid(H('head'), T('head'), 0.45) + fwd * 0.02], 0.0055, 0.0028))
        for s in 'LR':
            sx = MW.to_3x3() @ Vector(((0.012 if s == 'L' else -0.012), 0, 0))
            leg = [pel, H(f'upperleg01.{s}') + fwd * 0.01, H(f'upperleg02.{s}') + fwd * 0.012, H(f'lowerleg01.{s}') + fwd * 0.006,
                   H(f'lowerleg02.{s}'), H(f'foot.{s}'), mid(H(f'foot.{s}'), T(f'foot.{s}'), 0.6)]
            trunks.append(('body', leg, 0.0075, 0.0032))
            trunks.append(('body', [p + sx - fwd * 0.012 for p in leg[1:]], 0.0062, 0.0028))          # its vein
            for k in range(1, 6):
                bones = [b for b in (f'toe{k}-1.{s}', f'toe{k}-2.{s}', f'toe{k}-3.{s}') if b in RE.pose.bones]
                trunks.append(('feet', [leg[-1]] + [H(b) for b in bones] + [T(bones[-1])], 0.0019, 0.0009))
            arm = [arch, H(f'clavicle.{s}') + fwd * 0.01, H(f'shoulder01.{s}'), H(f'upperarm01.{s}'), H(f'upperarm02.{s}'),
                   H(f'lowerarm01.{s}'), H(f'lowerarm02.{s}'), H(f'wrist.{s}')]
            trunks.append(('body', arm, 0.0062, 0.0030))
            trunks.append(('body', [p - fwd * 0.012 for p in arm[2:]], 0.0052, 0.0026))
            wr = H(f'wrist.{s}')
            trunks.append(('hands', [wr, H(f'finger1-1.{s}'), H(f'finger1-2.{s}'), H(f'finger1-3.{s}'), T(f'finger1-3.{s}')], 0.0024, 0.0009))
            for k in range(1, 5):
                trunks.append(('hands', [wr, H(f'metacarpal{k}.{s}'), H(f'finger{k+1}-1.{s}'), H(f'finger{k+1}-2.{s}'),
                                         H(f'finger{k+1}-3.{s}'), T(f'finger{k+1}-3.{s}')], 0.0024, 0.0009))

        # ---- curves: one object per (part); three materials picked per spline -----------------------------------
        mats = [rc.mat(f'{name}-m{i}', c, rough=0.3, sss=0.15, emit=c, emit_strength=0.12) for i, c in enumerate(RED)]
        self.parts = {}
        def cu_for(part, res):
            key = (part, res)
            if key in self.parts: return self.parts[key]
            cu = bpy.data.curves.new(f'{name}-{part}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0
            cu.bevel_resolution = res; cu.resolution_u = 3; cu.use_fill_caps = True
            cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = 'SPLINE'
            for m in mats: cu.materials.append(m)
            self.parts[key] = cu; return cu

        def wiggle(pts, step, amp):
            """resample a polyline every `step` metres with a gentle sideways wander"""
            out = [pts[0]]
            for a, b in zip(pts, pts[1:]):
                n = max(1, int((b - a).length / step))
                for i in range(1, n + 1):
                    out.append(a.lerp(b, i / n))
            ph = [rnd.uniform(0, 6.3) for _ in range(3)]
            return [p + Vector([amp * math.sin(i * 0.9 + ph[j]) for j in range(3)]) * (0 if i in (0, len(out) - 1) else 1)
                    for i, p in enumerate(out)]

        def line(cu, pts, r0, r1, mi):
            sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 3
            sp.material_index = mi
            for i, (p, q) in enumerate(zip(sp.points, pts)):
                p.co = (*(q + Vector(offset)), 1); p.radius = r0 + (r1 - r0) * i / max(1, len(pts) - 1)

        def walk(p, d, steps, size, r0, r1, part, kids):
            """a capillary along the skin from p; returns nothing, adds splines"""
            pts = [p]
            for s in range(steps):
                d = (d + Vector([rnd.uniform(-.5, .5) for _ in range(3)])).normalized()
                q = pts[-1] + d * size * rnd.uniform(.75, 1.25)
                loc, nrm, _, _ = bvh.find_nearest(q)
                if loc is None: break
                q = loc - nrm * depth; d = (d - nrm * d.dot(nrm)).normalized()
                pts.append(q)
            if len(pts) < 3: return
            line(cu_for(part, 0), pts, r0, r1, rnd.choice((0, 1, 1, 2)))
            for _ in range(kids):
                i = rnd.randint(1, len(pts) - 2); dd = (pts[i + 1] - pts[i]).normalized()
                side = dd.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))).normalized()
                walk(pts[i], (dd + side * 1.4).normalized(), rnd.randint(4, 8), size * .7, r0 * .8, r1 * .8, part, 0)

        total = 0.0
        for part, pts, r0, r1 in trunks:
            small = part != 'body'
            w = wiggle(pts, 0.012 if small else 0.035, 0.0006 if small else 0.004)
            line(cu_for('trunks-' + part, 1 if small else 2), w, r0, r1, rnd.choice((0, 1)) if not small else 1)
            L = sum((b - a).length for a, b in zip(pts, pts[1:])); total += L
            # capillaries along this trunk
            dens = density * (small_k if small else 1.0)
            for _ in range(max(2, int(L * dens))):
                i = rnd.randint(0, len(w) - 2); root = w[i].lerp(w[i + 1], rnd.random())
                aim = root + Vector([rnd.uniform(-.06, .06) for _ in range(3)])
                loc, nrm, _, _ = bvh.find_nearest(aim)
                if loc is None: continue
                skin = loc - nrm * depth
                path = [root.lerp(skin, t) + Vector([rnd.uniform(-.004, .004) for _ in range(3)]) * (0 if t in (0, 1) else 1) for t in (0, .35, .7, 1)]
                tang = Vector([rnd.uniform(-1, 1) for _ in range(3)]); tang = (tang - nrm * tang.dot(nrm)).normalized()
                size = 0.0055 if small else rnd.uniform(0.018, 0.03)
                r_a, r_b = (cap_r[0] * .8, cap_r[0] * .55) if small else (rnd.uniform(*cap_r), cap_r[0] * .7)
                # the dive to the skin and the walk along it are one spline, so it grows out of the trunk in one go
                sub = []
                pts2 = path[:]; d = tang
                for s in range(rnd.randint(3, 6) if small else rnd.randint(8, 16)):
                    d = (d + Vector([rnd.uniform(-.5, .5) for _ in range(3)])).normalized()
                    q = pts2[-1] + d * size * rnd.uniform(.75, 1.25)
                    l2, n2, _, _ = bvh.find_nearest(q)
                    if l2 is None: break
                    q = l2 - n2 * depth; d = (d - n2 * d.dot(n2)).normalized(); pts2.append(q)
                line(cu_for(part, 0), pts2, r_a * 1.2, r_b, rnd.choice((0, 1, 1, 2)))
                for _ in range(0 if small else rnd.randint(1, 3)):
                    j = rnd.randint(4, len(pts2) - 2) if len(pts2) > 5 else len(pts2) - 2
                    dd = (pts2[j + 1] - pts2[j]).normalized()
                    side = dd.cross(Vector([rnd.uniform(-1, 1) for _ in range(3)])).normalized()
                    walk(pts2[j], (dd + side * 1.4).normalized(), rnd.randint(4, 8), size * .7, r_b, r_b * .75, part, 0)

        # ---- objects ---------------------------------------------------------------------------------------------
        self.root = bpy.data.objects.new(name, None); sc.collection.objects.link(self.root)
        self.objs = {}
        for (part, res), cu in self.parts.items():
            ob = bpy.data.objects.new(cu.name, cu); sc.collection.objects.link(ob); ob.parent = self.root
            self.objs[part] = ob
            for a in ('bevel_factor_start', 'bevel_factor_end'): cu.keyframe_insert(a, frame=1)
        n = sum(len(cu.splines) for cu in self.parts.values())
        print(f'vessels.Net: {n} vessels, {total:.1f} m of trunk')

    def _match(self, k, parts):
        """parts: None for all, or names: 'body', 'hands', 'feet' (capillaries), 'trunks-body', 'trunks-hands',
        'trunks-feet', or 'trunks' for every trunk"""
        return not parts or k in parts or ('trunks' in parts and k.startswith('trunks'))

    def _key(self, parts, attr, f0, f1, v0, v1):
        for k, ob in self.objs.items():
            if not self._match(k, parts): continue
            cu = ob.data; setattr(cu, attr, v0); cu.keyframe_insert(attr, frame=f0); setattr(cu, attr, v1); cu.keyframe_insert(attr, frame=f1)
            rc.smooth(cu)

    def drain(self, f0, f1):
        """capillaries shrink back into their trunks (f0 to the middle), then the trunks run out towards their far
        ends: the feet, fingers and toes (middle to f1)"""
        m = (f0 + f1) // 2
        self._key(['body', 'hands', 'feet'], 'bevel_factor_end', f0, m + 2, 1.0, 0.0)
        self._key(['trunks'], 'bevel_factor_start', m - 2, f1, 0.0, 1.0)
        for k, ob in self.objs.items():                     # then hold at nothing (start 0, end 0) until a grow
            cu = ob.data; cu.bevel_factor_start = 0.0; cu.bevel_factor_end = 0.0
            cu.keyframe_insert('bevel_factor_start', frame=f1 + 1); cu.keyframe_insert('bevel_factor_end', frame=f1 + 1)

    def grow(self, f0, f1, parts=None):
        """vessels grow out of their roots (trunks from the heart outwards, capillaries out to the skin)"""
        for k, ob in self.objs.items():
            if not self._match(k, parts): continue
            cu = ob.data
            cu.bevel_factor_start = 0.0; cu.keyframe_insert('bevel_factor_start', frame=f0)
            cu.bevel_factor_end = 0.0; cu.keyframe_insert('bevel_factor_end', frame=f0)
            cu.bevel_factor_end = 1.0; cu.keyframe_insert('bevel_factor_end', frame=f1); rc.smooth(cu)

    def show(self, frame, on=True):
        for ob in self.objs.values(): rc.show(ob, frame, on)


# ---- routes on a globe ----------------------------------------------------------------------------------------------
def along(route, frac):
    """point and direction on a Globe.route at fraction frac (0..1) of its drawn length"""
    pts = [Vector(p.co[:3]) for p in route.data.splines[0].points]
    x = max(0.0, min(1.0, frac)) * (len(pts) - 1); i = min(int(x), len(pts) - 2); t = x - i
    p = pts[i].lerp(pts[i + 1], t); d = (pts[i + 1] - pts[i]).normalized()
    return p, d


def drawn(route, frame):
    """how much of the route is drawn at a frame (reads its bevel_factor_end keys)"""
    ad = route.data.animation_data
    for fc in rc._fcurves(ad.action):
        if fc.data_path == 'bevel_factor_end': return fc.evaluate(frame)
    return route.data.bevel_factor_end


def chase(S, globe, route, c0, c1, back=0.18, up=0.30, ahead=0.0, window=9, every=2):
    """camera keys (for rc.shots) that ride behind and above the growing tip of a route and look down at it. Pass the
    camera rc.shots made for them to ride(), so the way the line travels is always up in the frame."""
    f0, f1 = S.f(c0), S.f(c1); raw = []
    for fr in range(f0 - window, f1 + window + 1):
        p, d = along(route, drawn(route, fr)); n = (p - globe.at).normalized()
        d = (d - n * d.dot(n)).normalized()
        raw.append((fr, p + n * up * globe.R - d * back * globe.R, p + d * ahead * globe.R, d))
    keys = []
    for i in range(window, len(raw) - window, every):
        seg = raw[i - window:i + window + 1]
        pos, lk, dv = (sum((s[j] for s in seg), Vector()) / len(seg) for j in (1, 2, 3))
        keys.append(((raw[i][0] - 1) / S.fps, tuple(pos), tuple(lk), tuple(dv.normalized())))
    return keys


def ride(cam, S, keys):
    """turn a camera from rc.shots into one keyed by rotation, its up being the line's direction (from chase())"""
    for c in list(cam.constraints): cam.constraints.remove(c)
    cam.rotation_mode = 'QUATERNION'; prev = None
    for t, pos, lk, upv in keys:
        z = (Vector(pos) - Vector(lk)).normalized(); x = Vector(upv).cross(z).normalized(); y = z.cross(x)
        from mathutils import Matrix
        q = Matrix((x, y, z)).transposed().to_quaternion()
        if prev is not None and prev.dot(q) < 0: q.negate()
        cam.rotation_quaternion = q; cam.keyframe_insert('rotation_quaternion', frame=S.f(t)); prev = q
    rc.smooth(cam)


def tip(S, route, frames, size=0.012, col=(1.0, 0.25, 0.2), glow=8.0, globe=None):
    """a small glowing bead that rides the growing end of a route between two frames"""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=(globe.R if globe else 1) * size); o = bpy.context.object
    o.name = route.name + '-tip'; o.data.materials.append(rc.mat(o.name, col, emit=col, emit_strength=glow)); bpy.ops.object.shade_smooth()
    f0, f1 = frames
    for fr in range(f0, f1 + 1):
        o.location = along(route, drawn(route, fr))[0]; o.keyframe_insert('location', frame=fr)
    rc.show(o, 1, False); rc.show(o, f0, True); rc.show(o, f1 + 1, False)
    return o
