"""realcast macro: the surface-macro look of the big explainer channels, at real scale (1 unit = 1 metre).
A tanned, speckled, hairy limb against the sky-blue stage in daylight, a cut in it that opens and closes in pieces,
thick white running stitches sewn by a curved needle, swelling that turns the edges pink, a bright yellow layer in
the gap, vivid red-orange new tissue. Everything that sits on the skin rides it (shape keys), so it follows the
cut as it closes and the edges as they swell.

    import rc, macro as mc
    S = rc.Story('timeline.json'); F = S.f
    mc.daylight(S)
    arm = mc.Limb(S)                                   # a forearm patch with a cut down the middle
    st = mc.RunningStitch(arm); st.sew('1:needle', '1:shut')      # the cut closes behind the needle
    arm.swell('3:swollen', '3:swollen+0.7')            # puffy pink edges
    arm.colour('yellow', '3:clot', '3:clot+0.5', 1.0)  # the bright yellow layer in the gap
    mc.tissue(arm, '5:tissue', '5:fills')              # red-orange new tissue grows along the gap
    rc.shots(S, plan, drift=0.0005)                    # macro cameras: clip 0.002, lens 35 to 75, fstop 8 to 11
Times are cue strings, seconds (float) or frames (int). See references/macro.md for the look and the numbers.
"""
import bpy, math, random
import numpy as np
from mathutils import Vector, noise
import rc

TONES = {   # base light, base dark, speckle dark, speckle light (linear RGB)
    'tan': ((0.50, 0.29, 0.19), (0.37, 0.20, 0.125), (0.22, 0.10, 0.06), (0.60, 0.40, 0.30)),
    'light': ((0.70, 0.40, 0.29), (0.58, 0.31, 0.22), (0.42, 0.20, 0.13), (0.78, 0.52, 0.42)),
    'deep': ((0.22, 0.10, 0.055), (0.13, 0.055, 0.03), (0.07, 0.03, 0.018), (0.30, 0.16, 0.10)),
}


def _fr(S, c):
    return c if isinstance(c, int) else S.f(c)


def daylight(S, sun=5.0, sky_light=0.42, saturation=1.22, exposure=0.15, samples=64):
    """the bright sky-blue stage with a soft warm sun; no motion blur (a moving macro camera smears it)"""
    sc = rc.scene(S, look='sky', floor=False, samples=samples, motion_blur=False)
    L = rc.lights(key_dir=(-60, 34), key_energy=sun, rim=False, fill=0); L['key'].data.angle = math.radians(2.5)   # low and crisp: the thread casts a shadow
    L['key'].data.shadow_maximum_resolution = 0.00002            # the default (1 mm) loses every shadow at macro scale
    rc.vignette(0.25); rc.grade(saturation)
    for n in sc.world.node_tree.nodes:
        if n.type == 'VALTORGB': n.color_ramp.elements[0].color = (0.30, 0.62, 1.0, 1); n.color_ramp.elements[1].color = (0.05, 0.36, 0.95, 1)
        if n.type == 'MIX_RGB': n.inputs[1].default_value = (0.75 * sky_light, 0.82 * sky_light, 0.9 * sky_light, 1)   # less sky fill: shadows read
    sc.view_settings.exposure = exposure; sc.render.use_motion_blur = False
    sc.render.hair_type = 'STRIP'; sc.render.hair_subdiv = 2
    return sc


class Limb:
    """A patch of a limb (radius r, long along y), wrapped round so its edges meet the sky, with a cut along y at x=0.
    The cut is shut in the mesh's rest shape; shape keys open it in `segments` pieces and swell its edges.
    tone: 'tan', 'light', 'deep'. hairs: fine hairs (0 for none). cut_len, gap and depth in metres."""

    def __init__(self, S, at=(0, 0, 0), r=0.040, length=0.40, cut_len=0.052, gap=0.0024, depth=0.003, wave=0.0018,
                 segments=7, swell_h=0.0022, tone='tan', hairs=2500, hair_len=0.0018, hair_col=(0.13, 0.08, 0.05),
                 res=(620, 1000), seed=1, name='limb'):
        self.S = S; self.R = r; self.C = 0.0003; self.H = cut_len / 2; self.wave_a = wave
        self.G_OPEN, self.D_OPEN, self.G_SHUT, self.D_SHUT = gap, depth, 0.00025, 0.0006
        self.SWELL, self.LIP = swell_h, 0.00015
        self.SEGS = segments; self.SEG_Y = np.linspace(self.H, -self.H, segments + 1)
        self.events = {}; self.riders = []; self.ctl = {}; self._keyed = set(); self.seed = seed
        sc = bpy.context.scene
        u = np.linspace(-1, 1, res[0]); xs = (r * 1.6) * np.sign(u) * np.abs(u) ** 1.8          # dense at the cut
        ys = np.linspace(-length / 2, length / 2, res[1])
        X, Y = np.meshgrid(xs, ys); X = X.ravel(); Y = Y.ravel(); one = np.ones_like(X)
        shut = self.place(X, Y, self.G_SHUT * one, self.D_SHUT * one, self.LIP)
        opn = self.place(X, Y, self.G_OPEN * one, self.D_OPEN * one, self.LIP)
        swl = self.place(X, Y, self.G_SHUT * one, self.D_SHUT * one, swell_h)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(shut)); me.vertices.foreach_set('co', shut.astype(np.float32).ravel())
        i = np.arange(res[0] * res[1]).reshape(res[1], res[0])
        q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel().astype(np.int32))
        me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', (np.arange(len(q)) * 4).astype(np.int32))
        me.update(calc_edges=True); me.validate(); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
        self.obj = ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.location = at
        p = self.prof(Y); ax = np.abs(X); C = self.C
        for nm, v in (('wound', np.where(ax < C * 0.97, 1.0, 0.0) * (p > 0.02)), ('flush', np.exp(-ax / 0.004) * np.clip(p * 1.6, 0, 1)),
                      ('gapline', np.exp(-(ax / 0.0008) ** 2) * (p > 0.02))):
            a = me.attributes.new(nm, 'FLOAT', 'POINT'); a.data.foreach_set('value', v.astype(np.float32))
        ob.shape_key_add(name='Basis')
        for k, w in enumerate(self.seg_weights(Y)):
            kk = ob.shape_key_add(name=f'open{k}'); kk.data.foreach_set('co', (shut + (opn - shut) * w[:, None]).astype(np.float32).ravel())
        ob.shape_key_add(name='swell').data.foreach_set('co', swl.astype(np.float32).ravel())
        ob.data.materials.append(self._material(TONES.get(tone, tone)))
        if hairs:
            vg = ob.vertex_groups.new(name='hair'); wt = np.clip((ax - 0.004) / 0.004, 0, 1)
            for idx in np.nonzero(wt > 0)[0]: vg.add([int(idx)], float(wt[idx]), 'REPLACE')
            ps = ob.modifiers.new('hair', 'PARTICLE_SYSTEM'); pst = ps.particle_system.settings
            pst.type = 'HAIR'; pst.count = hairs; pst.use_advanced_hair = True; pst.hair_length = hair_len
            # with advanced hair the LENGTH is the velocity: at real scale these must be millimetres, or each hair is a metre long
            pst.emit_from = 'FACE'; pst.use_emit_random = True
            pst.normal_factor = hair_len * 0.12; pst.factor_random = hair_len * 0.2; pst.object_align_factor = (hair_len * 0.09, hair_len * 0.97, 0.0)
            pst.root_radius = 1.0; pst.tip_radius = 0.1; pst.radius_scale = 0.000013; pst.use_close_tip = True; pst.render_step = 4
            ps.particle_system.vertex_group_density = 'hair'; ps.particle_system.seed = seed
            ob.data.materials.append(rc.mat(f'{name}-hair', hair_col, rough=0.4)); pst.material = 2

    # ---------------------------------------------------------- geometry
    def prof(self, y): return np.sqrt(np.clip(1 - (np.asarray(y) / self.H) ** 2, 0, 1))
    def wave(self, y): return self.wave_a * np.sin(np.asarray(y) * 95 + 0.6) * self.prof(y) ** 0.5

    def lump(self, x, y):
        return np.array([noise.noise(Vector((a * 40, b * 40, 0.3 + self.seed))) * 0.0004 + noise.noise(Vector((a * 150, b * 150, 1.7))) * 0.00009
                         for a, b in zip(np.atleast_1d(x), np.atleast_1d(y))])

    def place(self, x, y, g, d, lp, trench=True, h=None):
        """rest (x round the limb, y along it) -> local xyz, for a cut with half gap g and depth d (per point) and lips
        swollen by lp. h: height above the skin, for things that sit on it."""
        x = np.asarray(x, float); y = np.asarray(y, float); p = self.prof(y); ax = np.abs(x); sg = np.sign(x); C = self.C
        gg = np.maximum(g * p, C)
        arc = np.where(ax < C, x * gg / C, x + sg * (gg - C) * np.exp(-np.maximum(ax - C, 0) / 0.012)) + self.wave(y) * np.exp(-ax / 0.012)
        r = self.R + self.lump(x, y) + np.where(ax >= C, lp * np.exp(-((ax - C) / 0.0028) ** 2) * np.minimum(1, p * 3), 0.0)
        if trench: r = r - np.where(ax < C, d * p * np.sqrt(np.clip(1 - (ax / C) ** 2, 0, 1)), 0.0)
        if h is not None: r = r + h
        th = arc / self.R
        return np.stack([r * np.sin(th), y, r * np.cos(th) - self.R], 1)

    def seg_weights(self, y):
        t = np.interp(y, self.SEG_Y[::-1], np.linspace(self.SEGS, 0, self.SEGS + 1))
        ws = [np.clip(1 - np.abs(t - (k + 0.5)), 0, 1) for k in range(self.SEGS)]
        s = np.maximum(sum(ws), 1e-6); return [w / s for w in ws]

    # ---------------------------------------------------------- things that ride the skin
    def rider(self, name, spl_rest, radius, m, order=3, ends=None):
        """a NURBS curve on the skin: spl_rest is a list of splines, each a list of (x, y, height above skin) in rest
        space. It gets the same open/swell shape keys as the skin, so it moves with it. ends: tip radius factor."""
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 4
        cu.use_fill_caps = True; cu.resolution_u = 6; cu.bevel_factor_mapping_end = 'SPLINE'
        shapes = {'Basis': [], 'swell': []}; shapes.update({f'open{k}': [] for k in range(self.SEGS)})
        for spl in spl_rest:
            x, y, h = (np.array([q[i] for q in spl]) for i in range(3)); n1 = np.ones_like(x)
            shut = self.place(x, y, self.G_SHUT * n1, 0 * n1, self.LIP, trench=False, h=h)
            opn = self.place(x, y, self.G_OPEN * n1, 0 * n1, self.LIP, trench=False, h=h)
            shapes['Basis'] += list(shut); shapes['swell'] += list(self.place(x, y, self.G_SHUT * n1, 0 * n1, self.SWELL, trench=False, h=h))
            for k, w in enumerate(self.seg_weights(y)): shapes[f'open{k}'] += list(shut + (opn - shut) * w[:, None])
            sp = cu.splines.new('NURBS'); sp.points.add(len(spl) - 1); sp.use_endpoint_u = True; sp.order_u = min(order, len(spl))
            for pt, c in zip(sp.points, shut): pt.co = (*c, 1)
            if ends: sp.points[0].radius = ends; sp.points[-1].radius = ends
        ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob); cu.materials.append(m)
        ob.parent = self.obj
        ob.shape_key_add(name='Basis')
        for kn in [f'open{k}' for k in range(self.SEGS)] + ['swell']:
            kk = ob.shape_key_add(name=kn)
            for n_, c in enumerate(shapes[kn]): kk.data[n_].co = c
        self.riders.append(ob)
        for kn, keys in self.events.items(): self._apply(ob, kn, keys)
        return ob

    def _apply(self, ob, kn, keys):
        kb = ob.data.shape_keys.key_blocks.get(kn)
        if kb is None: return
        for fr, v in keys: kb.value = v; kb.keyframe_insert('value', frame=fr)
        rc.smooth(ob.data.shape_keys)

    def _key(self, kn, keys):
        self.events.setdefault(kn, []).extend(keys)
        for ob in [self.obj] + self.riders: self._apply(ob, kn, keys)

    # ---------------------------------------------------------- what happens to it
    def open_at(self, t):
        """the cut is open from this time (keys every piece fully open)"""
        f = _fr(self.S, t)
        for k in range(self.SEGS): self._key(f'open{k}', [(f, 1.0)])

    def close_along(self, t0, t1, ease=8):
        """the cut closes piece by piece from the top (y+) to the bottom between t0 and t1"""
        f0, f1 = _fr(self.S, t0), _fr(self.S, t1)
        for k in range(self.SEGS):
            tc = f0 + (f1 - f0) * (k + 1.0) / self.SEGS + 4
            self._key(f'open{k}', [(1, 1.0), (int(tc - ease), 1.0), (int(tc + 4), 0.0)])
        self.close_frames = (f0, f1)

    def swell(self, t0, t1, amount=1.0, pink=True):
        """the edges of the cut puff up (and turn pink unless pink=False)"""
        f0, f1 = _fr(self.S, t0), _fr(self.S, t1)
        self._key('swell', [(1, 0.0), (f0, 0.0), (f1, amount)])
        if pink: self.colour('pink', t0, t1, amount)

    def unswell(self, t0, t1):
        f0, f1 = _fr(self.S, t0), _fr(self.S, t1)
        self._key('swell', [(f0, self._value_at('swell', f0)), (f1, 0.0)])
        self.colour('pink', t0, t1, 0.0)

    def _value_at(self, kn, f):
        bpy.context.scene.frame_set(f); return self.obj.data.shape_keys.key_blocks[kn].value

    def colour(self, which, t0, t1, to):
        """fade a story colour to `to` between t0 and t1: 'pink' (swollen edges), 'yellow' (the layer in the gap),
        'red' (redness round the cut, 1 by default)"""
        sock = self.ctl[which]; f0, f1 = _fr(self.S, t0), _fr(self.S, t1)
        if which not in self._keyed: sock.keyframe_insert('default_value', frame=1); self._keyed.add(which)
        bpy.context.scene.frame_set(f0); sock.keyframe_insert('default_value', frame=f0)
        sock.default_value = to; sock.keyframe_insert('default_value', frame=f1)

    # ---------------------------------------------------------- material
    def _material(self, tone):
        m = bpy.data.materials.new('limb-skin'); nt = m.node_tree if m.node_tree else (setattr(m, 'use_nodes', True) or m.node_tree)
        Nn, Ll = nt.nodes, nt.links; b = Nn['Principled BSDF']; tc = Nn.new('ShaderNodeTexCoord')
        def tex(kind, scale, **kw):
            t = Nn.new(kind); t.inputs['Scale'].default_value = scale
            for a_, v in kw.items(): t.inputs[a_].default_value = v
            Ll.new(tc.outputs['Object'], t.inputs['Vector']); return t
        def mr(sock, a_, b_, c=0.0, d=1.0):
            r = Nn.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = a_; r.inputs['From Max'].default_value = b_
            r.inputs['To Min'].default_value = c; r.inputs['To Max'].default_value = d; Ll.new(sock, r.inputs['Value']); return r.outputs[0]
        def mul(a_, b_):
            x = Nn.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; Ll.new(a_, x.inputs[0]); Ll.new(b_, x.inputs[1]); return x.outputs[0]
        def mix(a_, b_, f):
            x = Nn.new('ShaderNodeMix'); x.data_type = 'RGBA'; Ll.new(f, x.inputs['Factor'])
            for s_, v in (('A', a_), ('B', b_)):
                if isinstance(v, tuple): x.inputs[s_].default_value = (*v, 1)
                else: Ll.new(v, x.inputs[s_])
            return x.outputs['Result']
        def attr(n):
            a_ = Nn.new('ShaderNodeAttribute'); a_.attribute_name = n; return a_.outputs['Fac']
        def ctl(name, v0):
            v = Nn.new('ShaderNodeValue'); v.name = name; s_ = v.outputs[0]; s_.default_value = v0; self.ctl[name] = s_
            return s_
        hi, lo, sd, sl = tone
        blot = tex('ShaderNodeTexNoise', 45.0, Detail=6.0, Roughness=0.65)
        speck = tex('ShaderNodeTexVoronoi', 700.0); speck2 = tex('ShaderNodeTexVoronoi', 520.0)
        col = mix(lo, hi, mr(blot.outputs['Fac'], 0.32, 0.68))
        col = mix(col, sd, mr(speck.outputs['Distance'], 0.0, 0.2, 0.85, 0.0))
        col = mix(col, sl, mr(speck2.outputs['Distance'], 0.0, 0.10, 0.45, 0.0))
        foll = tex('ShaderNodeTexVoronoi', 260.0, Randomness=1.0)               # hair follicles: tiny dark dots, sparse
        col = mix(col, sd, mr(foll.outputs['Distance'], 0.0, 0.07, 0.75, 0.0))
        dry = tex('ShaderNodeTexNoise', 22.0, Detail=6.0, Roughness=0.7)       # dry, paler patches
        col = mix(col, tuple(min(1, c * 1.35 + 0.04) for c in hi), mr(dry.outputs['Fac'], 0.55, 0.75, 0.0, 0.45))
        col = mix(col, (0.55, 0.10, 0.08), mul(mr(attr('flush'), 0.0, 1.0, 0.0, 0.55), ctl('red', 1.0)))
        col = mix(col, (0.50, 0.11, 0.17), mul(mr(attr('flush'), 0.05, 0.7, 0.0, 0.85), ctl('pink', 0.0)))
        fn = tex('ShaderNodeTexNoise', 1200.0, Detail=5.0, Roughness=0.6)
        col = mix(col, mix((0.08, 0.004, 0.004), (0.35, 0.02, 0.015), mr(fn.outputs['Fac'], 0.35, 0.68)), attr('wound'))
        col = mix(col, (0.95, 0.62, 0.04), mul(attr('gapline'), ctl('yellow', 0.0)))
        Ll.new(col, b.inputs['Base Color'])
        pores = tex('ShaderNodeTexVoronoi', 2200.0, Randomness=1.0)
        crease = Nn.new('ShaderNodeTexVoronoi'); crease.feature = 'DISTANCE_TO_EDGE'; crease.inputs['Scale'].default_value = 480
        wn = tex('ShaderNodeTexNoise', 800.0, Detail=2.0)
        warp = Nn.new('ShaderNodeVectorMath'); warp.operation = 'MULTIPLY_ADD'; Ll.new(wn.outputs['Color'], warp.inputs[0])
        warp.inputs[1].default_value = (0.0009,) * 3; Ll.new(tc.outputs['Object'], warp.inputs[2]); Ll.new(warp.outputs[0], crease.inputs['Vector'])
        fine = tex('ShaderNodeTexNoise', 2600.0, Detail=3.0, Roughness=0.7)
        grain = tex('ShaderNodeTexVoronoi', 1700.0, Randomness=1.0)               # fine sandy bumps, the texture of real skin up close
        h = mul(mr(pores.outputs['Distance'], 0.0, 0.2), mr(crease.outputs['Distance'], 0.0, 0.05, 0.88, 1.0))
        h = mul(h, mr(grain.outputs['Distance'], 0.0, 0.55, 1.0, 0.55))
        h2 = Nn.new('ShaderNodeMath'); h2.operation = 'MULTIPLY_ADD'; Ll.new(fine.outputs['Fac'], h2.inputs[0]); h2.inputs[1].default_value = 0.7; Ll.new(h, h2.inputs[2])
        bm = Nn.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.75; bm.inputs['Distance'].default_value = 0.0001
        Ll.new(h2.outputs[0], bm.inputs['Height']); Ll.new(bm.outputs[0], b.inputs['Normal'])
        rough = mix((0.5, 0.5, 0.5), (0.66, 0.66, 0.66), mr(pores.outputs['Distance'], 0.0, 0.2, 1.0, 0.0))
        Ll.new(mix(rough, (0.14, 0.14, 0.14), attr('wound')), b.inputs['Roughness'])
        b.inputs['Subsurface Weight'].default_value = 0.45; b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
        if 'Subsurface Scale' in b.inputs: b.inputs['Subsurface Scale'].default_value = 0.0015
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.1; b.inputs['Coat Roughness'].default_value = 0.4
        return m


class RunningStitch:
    """thick white thread in a running stitch down the cut: diagonal over the top, hidden under the skin back across.
    sew(t0, t1) grows it from the top down with a curved needle at its tip, and closes the cut behind it."""

    def __init__(self, limb, turns=9, bite=0.0042, radius=0.00048, col=(0.92, 0.92, 0.90), needle=True):
        self.L = limb; self.A = bite; self.R = radius
        H = limb.H; y_top, y_bot = H * 0.86, -H * 0.86; pitch = (y_top - y_bot) / turns; D = 0.0048; STEPS = 22
        pts = []
        for j in range(turns * STEPS - 1):
            t = j / STEPS; k = math.floor(t); uu = t - k; y0 = y_top - pitch * k
            if uu < 0.55:
                v = uu / 0.55; pts.append((-bite + 2 * bite * v, y0 - D * v, radius * 0.8 + 0.0010 * math.sin(math.pi * v)))
            else:   # under the skin: deeper than the thread is thick, or it pokes out as hooks
                v = (uu - 0.55) / 0.45; pts.append((bite - 2 * bite * v, y0 - D + (D - pitch) * v, -0.0016 * math.sin(math.pi * v) - 0.0012))
        self.rest = pts
        self.obj = limb.rider('thread', [pts], radius, rc.mat('thread-white', col, rough=0.32, sss=0.2), order=4)
        rc.grow(self.obj, 1, 0.0)
        self.needle = None
        if needle:
            steel = rc.mat('steel', (0.8, 0.82, 0.85), rough=0.15, metal=1.0)
            ncu = bpy.data.curves.new('needle', 'CURVE'); ncu.dimensions = '3D'; ncu.bevel_depth = radius * 0.9; ncu.bevel_resolution = 4; ncu.use_fill_caps = True
            sp = ncu.splines.new('NURBS'); RN = 0.0075; npts = [(0, -RN * math.sin(a), RN * (1 - math.cos(a))) for a in np.linspace(0, 2.2, 9)]
            sp.points.add(len(npts) - 1); sp.use_endpoint_u = True; sp.order_u = 3
            for pt, c in zip(sp.points, npts): pt.co = (*c, 1)
            sp.points[0].radius = 0.15
            self.needle = bpy.data.objects.new('needle', ncu); bpy.context.scene.collection.objects.link(self.needle); ncu.materials.append(steel)
            self.needle.parent = limb.obj; self.needle.rotation_mode = 'QUATERNION'; self.needle.scale = (0, 0, 0)

    def sew(self, t0, t1, close=True):
        L = self.L; f0, f1 = _fr(L.S, t0), _fr(L.S, t1)
        if close: L.close_along(f0, f1)
        rc.grow(self.obj, f0, 0.0); rc.grow(self.obj, f1, 1.0)
        if not self.needle: return
        x, y, h = (np.array([q[i] for q in self.rest]) for i in range(3)); n1 = np.ones_like(x)
        shut = L.place(x, y, L.G_SHUT * n1, 0 * n1, L.LIP, trench=False, h=h)
        opn = L.place(x, y, L.G_OPEN * n1, 0 * n1, L.LIP, trench=False, h=h)
        ws = L.seg_weights(y); kbs = self.obj.data.shape_keys.key_blocks; NP = len(x); sc = bpy.context.scene; nd = self.needle
        for fr in range(f0, f1 + 1):
            j = min(NP - 2, int((fr - f0) / max(1, f1 - f0) * (NP - 1))); sc.frame_set(fr)
            vals = [kbs[f'open{k}'].value for k in range(L.SEGS)]
            at = lambda i: shut[i] + sum((opn[i] - shut[i]) * ws[k][i] * vals[k] for k in range(L.SEGS))
            p, q = at(j), at(j + 1)
            nd.location = Vector(p); nd.keyframe_insert('location', frame=fr)
            nd.rotation_quaternion = Vector((0, -1, 0)).rotation_difference(Vector(q - p).normalized()); nd.keyframe_insert('rotation_quaternion', frame=fr)
        for fr, s in ((1, 0), (f0 - 1, 0), (f0 + 2, 1), (f1, 1), (f1 + 4, 0)): nd.scale = (s,) * 3; nd.keyframe_insert('scale', frame=fr)

    def remove(self, t0, t1):
        """the thread is pulled out: it slides away from its start end between t0 and t1"""
        S = self.L.S; f0, f1 = _fr(S, t0), _fr(S, t1); cu = self.obj.data
        cu.bevel_factor_start = 0.0; cu.keyframe_insert('bevel_factor_start', frame=1); cu.keyframe_insert('bevel_factor_start', frame=f0)
        cu.bevel_factor_start = 1.0; cu.keyframe_insert('bevel_factor_start', frame=f1)


def tissue(limb, t0, t1, n=30, col=(1.0, 0.09, 0.01), seed=5):
    """vivid red-orange new tissue that grows in strands along the gap between t0 and t1"""
    rnd = random.Random(seed); S = limb.S; f0, f1 = _fr(S, t0), _fr(S, t1); H = limb.H
    m = rc.mat('new-tissue', col, rough=0.35, emit=col, emit_strength=0.25); out = []
    for s in range(n):
        y0 = rnd.uniform(-H * 0.85, H * 0.7); ln = rnd.uniform(0.006, 0.016); k = 7
        yy = np.linspace(y0, y0 + ln, k); xx = np.array([rnd.uniform(-0.0016, 0.0016) for _ in range(k)]) * limb.prof(yy)
        hh = 0.00035 + np.array([rnd.uniform(0, 0.0003) for _ in range(k)])
        ob = limb.rider(f'tissue{s}', [list(zip(xx, yy, hh))], rnd.uniform(0.0006, 0.001), m, ends=0.35)
        a = f0 + int(rnd.random() * max(1, f1 - f0 - 16)); rc.grow(ob, 1, 0.0); rc.grow(ob, a, 0.0); rc.grow(ob, a + 16, 1.0)
        out.append(ob)
    return out


def bridges(limb, t0, t1, n=26, col=(0.98, 0.94, 0.82), seed=9):
    """short tough fibres that grow across the gap, edge to edge (collagen)"""
    rnd = random.Random(seed); S = limb.S; f0, f1 = _fr(S, t0), _fr(S, t1); H = limb.H; out = []
    m = rc.mat('bridge-fibre', col, rough=0.35, emit=col, emit_strength=0.35)
    for s in range(n):
        y = rnd.uniform(-H * 0.8, H * 0.8); w = 0.0016 + rnd.uniform(0, 0.0012); dy = rnd.uniform(-0.0008, 0.0008)
        side = rnd.choice((-1, 1))
        spl = [(side * w, y, 0.0001), (side * w * 0.35, y + dy * 0.4, 0.0005), (-side * w * 0.35, y + dy * 0.7, 0.0005), (-side * w, y + dy, 0.0001)]
        ob = limb.rider(f'bridge{s}', [spl], rnd.uniform(0.00018, 0.0003), m, ends=0.5)
        a = f0 + int(rnd.random() * max(1, f1 - f0 - 10)); rc.grow(ob, 1, 0.0); rc.grow(ob, a, 0.0); rc.grow(ob, a + 10, 1.0)
        out.append(ob)
    return out


def shrink(objs, t0, t1, S):
    """curves grown with rc.grow fade back to nothing between t0 and t1 (tissue becoming smooth scar, fibres settling)"""
    f0, f1 = _fr(S, t0), _fr(S, t1)
    for ob in objs:
        cu = ob.data; cu.keyframe_insert('bevel_factor_start', frame=1); cu.keyframe_insert('bevel_factor_start', frame=f0)
        cu.bevel_factor_start = 1.0; cu.keyframe_insert('bevel_factor_start', frame=f1); cu.bevel_factor_start = 0.0
