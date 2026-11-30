"""realcast engine: runs inside Blender (blender -b -P build.py). Everything a realistic 3D explainer Short needs:
the timeline (cue words), the scene and look, real people (MPFB / MakeHuman, CC0), poses and faces on spoken words,
one smooth camera, lights, x-ray layers, real CC0 assets from Poly Haven, captions, and the render settings.

A short's own build.py does:  import rc; S = rc.Story('timeline.json'); rc.scene(S); ...; rc.save('scene.blend')
Times are seconds or cue strings: '3:pop' (part 3, first 'pop'), '3:pop#2' (second 'pop'), '3:pop+0.4', '3:end'.
"""
import bpy, json, math, os, random
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30


# ---------------------------------------------------------------- time
class Story:
    def __init__(self, path='timeline.json'):
        self.tl = json.load(open(path))
        self.fps = self.tl.get('fps', FPS)
        self.end = self.tl['end']
        self.parts = {p['n']: p for p in self.tl['parts']}

    def t(self, c):
        """seconds for a cue: 12.5, '3:pop', '3:pop#2', '3:pop+0.4', '3:start', '3:end'"""
        if isinstance(c, (int, float)): return float(c)
        off = 0.0
        for sign in ('+', '-'):
            if sign in c[1:]:
                c, o = c.rsplit(sign, 1); off = float(o) * (1 if sign == '+' else -1); break
        n, w = c.split(':', 1); p = self.parts[int(n)]
        if w == 'start': return p['start'] + off
        if w == 'end': return p['start'] + p['dur'] + off
        nth = 1
        if '#' in w: w, nth = w.split('#'); nth = int(nth)
        words = w.lower().split()
        ws = p['words']
        hits = [i for i in range(len(ws) - len(words) + 1) if [x['w'] for x in ws[i:i + len(words)]] == words]
        if len(hits) < nth: raise KeyError(f'cue not found: {n}:{w}#{nth} in "{" ".join(x["w"] for x in ws)}"')
        return ws[hits[nth - 1]]['s'] + off

    def f(self, c):
        return int(round(self.t(c) * self.fps)) + 1

    def words(self):
        return [w for p in self.tl['parts'] for w in p['words']]


# ---------------------------------------------------------------- keys
def key(obj, path, frame, value=None, index=-1, ease='AUTO_CLAMPED'):
    if value is not None:
        if index >= 0: getattr(obj, path)[index] = value
        else: setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame, index=index)


def smooth(obj):
    """Bezier ease-in-out on every key of obj (camera moves, poses)."""
    ad = getattr(obj, 'animation_data', None)
    if not ad or not ad.action: return
    for fc in _fcurves(ad.action):
        for k in fc.keyframe_points:
            k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'


def _fcurves(action):
    if hasattr(action, 'fcurves') and len(getattr(action, 'fcurves', [])): return list(action.fcurves)
    out = []
    for layer in getattr(action, 'layers', []):
        for strip in layer.strips:
            for bag in getattr(strip, 'channelbags', []): out += list(bag.fcurves)
    return out


# ---------------------------------------------------------------- scene and look
LOOKS = {
    # name: (background top, background bottom, floor colour, key light colour, exposure)
    'sky': ((0.12, 0.42, 0.86), (0.36, 0.66, 0.95), (0.36, 0.62, 0.90), (1.0, 0.95, 0.88), 0.0),
    'studio': ((0.86, 0.88, 0.9), (0.95, 0.96, 0.97), (0.9, 0.9, 0.9), (1.0, 0.97, 0.92), 0.0),
    'night': ((0.02, 0.04, 0.10), (0.05, 0.09, 0.18), (0.05, 0.07, 0.12), (0.7, 0.8, 1.0), -0.3),
}


def scene(S, look='sky', w=1080, h=1920, samples=20, hdri=None, floor=True, motion_blur=True):
    """Clean scene: Eevee, 9:16, AgX colour, soft shadows, a sky-blue gradient world (or a real HDRI), a floor that
    fades into the background, bloom, vignette, grain. Returns the scene."""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.fps = S.fps
    s.frame_start, s.frame_end = 1, int(math.ceil(S.end * S.fps))
    e = s.eevee
    for a, v in (('taa_render_samples', samples), ('use_shadows', True), ('use_raytracing', True),
                 ('shadow_ray_count', 2), ('shadow_step_count', 8), ('use_fast_gi', True)):
        if hasattr(e, a): setattr(e, a, v)
    s.render.use_motion_blur = motion_blur
    if hasattr(s.render, 'motion_blur_shutter'): s.render.motion_blur_shutter = 0.35
    if hasattr(e, 'motion_blur_steps'): e.motion_blur_steps = 1
    vs = s.view_settings
    try: vs.view_transform = 'Khronos PBR Neutral'      # keeps the sky blue saturated and skin natural
    except Exception: vs.view_transform = 'AgX'
    vs.exposure = LOOKS[look][4]
    s.render.film_transparent = False
    _world(s, look, hdri)
    if floor: _floor(look)
    _post(s)
    return s


def _world(s, look, hdri):
    w = bpy.data.worlds.new('rc-world'); s.world = w
    nt = w.node_tree if w.node_tree else None
    if nt is None:
        w.use_nodes = True; nt = w.node_tree
    N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputWorld')
    bg = N.new('ShaderNodeBackground'); L.new(bg.outputs[0], out.inputs[0])
    if hdri:
        env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdri)
        L.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
        return
    top, bot = LOOKS[look][0], LOOKS[look][1]
    # camera rays see a vertical gradient; lighting sees a soft even sky
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); L.new(sep.outputs[2], ramp.inputs[0])
    ramp.color_ramp.elements[0].position = 0.42; ramp.color_ramp.elements[0].color = (*bot, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (*top, 1)
    lp = N.new('ShaderNodeLightPath')
    mix = N.new('ShaderNodeMixRGB'); mix.inputs[2].default_value = (*[(a + b) / 2 for a, b in zip(top, bot)], 1)
    L.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); L.new(ramp.outputs[0], mix.inputs[2]); mix.inputs[1].default_value = (0.75, 0.82, 0.9, 1)
    L.new(mix.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.9


def _floor(look):
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0)); fl = bpy.context.object; fl.name = 'floor'
    m = bpy.data.materials.new('floor'); fl.data.materials.append(m)
    nt = m.node_tree if m.node_tree else (setattr(m, 'use_nodes', True) or m.node_tree)
    b = nt.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*LOOKS[look][2], 1)
    b.inputs['Roughness'].default_value = 0.85
    # fade the far floor into the background colour so there is no horizon line
    N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord'); g = N.new('ShaderNodeTexGradient'); g.gradient_type = 'SPHERICAL'
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (40, 40, 40)
    L.new(tc.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], g.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (*LOOKS[look][1], 1)
    mixs = N.new('ShaderNodeMixShader'); out = N.get('Material Output')
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    L.new(g.outputs[1], inv.inputs[1])
    sm = N.new('ShaderNodeMapRange'); sm.inputs['From Min'].default_value = 0.55; sm.inputs['From Max'].default_value = 0.98
    L.new(inv.outputs[0], sm.inputs['Value'])
    L.new(sm.outputs[0], mixs.inputs[0]); L.new(b.outputs[0], mixs.inputs[1]); L.new(em.outputs[0], mixs.inputs[2])
    L.new(mixs.outputs[0], out.inputs[0])
    fl.visible_shadow = True
    return fl


def _post(s):
    """Compositor: soft glow on highlights, a slight lens vignette and fine grain (the 'real camera' layer)."""
    try:
        if hasattr(s, 'compositing_node_group'):
            ng = bpy.data.node_groups.new('rc-post', 'CompositorNodeTree'); s.compositing_node_group = ng
            N, L = ng.nodes, ng.links
            rl = N.new('CompositorNodeRLayers')
            out = N.new('NodeGroupOutput'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        else:
            s.use_nodes = True; ng = s.node_tree; N, L = ng.nodes, ng.links
            for n in list(N): N.remove(n)
            rl = N.new('CompositorNodeRLayers'); out = N.new('CompositorNodeComposite')
        img = rl.outputs['Image']
        gl = N.new('CompositorNodeGlare')
        for a, v in (('glare_type', 'FOG_GLOW'), ('quality', 'MEDIUM'), ('size', 7), ('mix', -0.82), ('threshold', 0.85)):
            if hasattr(gl, a):
                try: setattr(gl, a, v)
                except Exception: pass
        for nm, v in (('Strength', 0.18), ('Threshold', 0.85), ('Size', 0.5)):
            if nm in gl.inputs:
                try: gl.inputs[nm].default_value = v
                except Exception: pass
        L.new(img, gl.inputs[0]); img = gl.outputs[0]
        ld = N.new('CompositorNodeLensdist')
        for nm, v in (('Distortion', -0.012), ('Dispersion', 0.006)):
            if nm in ld.inputs: ld.inputs[nm].default_value = v
        L.new(img, ld.inputs[0]); img = ld.outputs[0]
        L.new(img, out.inputs[0])
    except Exception as ex:
        print('post skipped:', ex)


# ---------------------------------------------------------------- light
def lights(key_dir=(-35, 50), key_energy=5.0, rim=True, fill=0.35, warm=True):
    """Sun key (soft), a cool rim from behind, and a big soft fill. key_dir = (azimuth deg, elevation deg)."""
    az, el = map(math.radians, key_dir)
    bpy.ops.object.light_add(type='SUN'); k = bpy.context.object; k.name = 'key'
    k.data.energy = key_energy; k.data.angle = math.radians(6)
    k.data.color = (1.0, 0.93, 0.84) if warm else (1, 1, 1)
    k.rotation_euler = Euler((math.pi / 2 - el, 0, az + math.pi), 'XYZ')
    out = {'key': k}
    if rim:
        bpy.ops.object.light_add(type='AREA', location=(1.5, 3.0, 2.6)); r = bpy.context.object; r.name = 'rim'
        r.data.energy = 900; r.data.size = 2.5; r.data.color = (0.75, 0.85, 1.0)
        _aim(r, (0, 0, 1.3)); out['rim'] = r
    if fill:
        bpy.ops.object.light_add(type='AREA', location=(-2.5, -3.5, 1.6)); f = bpy.context.object; f.name = 'fill'
        f.data.energy = 1400 * fill; f.data.size = 5; f.data.color = (0.85, 0.92, 1.0)
        _aim(f, (0, 0, 1.2)); out['fill'] = f
    return out


def _aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


# ---------------------------------------------------------------- people (MPFB, CC0 MakeHuman assets)
PRESETS = {
    'man': dict(gender=1.0, age=0.5, muscle=0.55, weight=0.5, height=0.55, skin='middleage_caucasian_male', hair='short02',
                brows='eyebrow010', outfit=['male_casualsuit01', 'shoes02']),
    'woman': dict(gender=0.0, age=0.45, muscle=0.5, weight=0.45, height=0.5, skin='middleage_caucasian_female', hair='bob02',
                  brows='eyebrow001', outfit=['female_casualsuit01', 'shoes03']),
    'old man': dict(gender=1.0, age=0.9, muscle=0.4, weight=0.6, height=0.5, skin='old_caucasian_male', hair='short04', hair_colour=(0.55, 0.55, 0.56),
                    brows='eyebrow011', outfit=['male_elegantsuit01', 'shoes01']),
    'kid': dict(gender=1.0, age=0.12, muscle=0.5, weight=0.5, height=0.5, skin='young_caucasian_male', hair='short03',
                brows='eyebrow002', outfit=['male_casualsuit01', 'shoes02']),
}


class Person:
    """A realistic person. p = Person('man', at=(0,0,0), turn=0, shirt=(0.1,0.3,0.7)). p.rig, p.body, p.meshes.
    Poses: p.pose(frame, 'relaxed') or p.pose(frame, {'upperarm01.L': (x,y,z) degrees, ...}).
    Faces: p.face(frame, {'jawOpen': .6, 'browInnerUp': .8}) with ARKit names; p.face(frame, {}) clears."""

    def __init__(self, preset='man', at=(0, 0, 0), turn=0.0, shirt=None, pants=None, name=None, **over):
        from bl_ext.blender_org.mpfb.services.humanservice import HumanService
        c = dict(PRESETS[preset]); c.update(over)
        info = HumanService._create_default_human_info_dict()
        info['phenotype'].update({k: c[k] for k in ('gender', 'age', 'muscle', 'weight', 'height')})
        info.update({'rig': 'default', 'eyes': 'high-poly/high-poly.mhclo',
                     'eyebrows': f"{c['brows']}/{c['brows']}.mhclo", 'eyelashes': 'eyelashes01/eyelashes01.mhclo',
                     'teeth': 'teeth_base/teeth_base.mhclo', 'tongue': 'tongue01/tongue01.mhclo',
                     'hair': f"{c['hair']}/{c['hair']}.mhclo" if c.get('hair') else '',
                     'skin_mhmat': f"skins/{c['skin']}/{c['skin']}.mhmat", 'skin_material_type': 'ENHANCED_SSS',
                     'clothes': [f'{x}/{x}.mhclo' for x in c.get('outfit', [])]})
        before = set(bpy.data.objects)
        self.body = HumanService.deserialize_from_dict(info, HumanService.get_default_deserialization_settings())
        self.objs = [o for o in bpy.data.objects if o not in before]
        self.rig = next(o for o in self.objs if o.type == 'ARMATURE')
        self.meshes = [o for o in self.objs if o.type == 'MESH']
        if name: self.rig.name = name
        for pb in self.rig.pose.bones: pb.rotation_mode = 'XYZ'
        self.rig.location = at; self.rig.rotation_euler = (0, 0, math.radians(turn))
        for o in self.meshes:
            if any(x in o.name for x in ('suit', 'shirt', 'tshirt')): self.clothes_colour(o, shirt)
            if any(x in o.name for x in ('pants', 'jeans')) and pants: self.clothes_colour(o, pants)
        if c.get('hair_colour'):
            for o in self.meshes:
                if c['hair'] and c['hair'] in o.name: self.recolour(o, c['hair_colour'], rough=0.55)
        self._faces_loaded = False

    @staticmethod
    def recolour(o, col, rough=0.6):
        """Tint every material of a mesh (grey hair, a darker coat) by multiplying its base colour."""
        for i, m0 in enumerate(o.data.materials):
            m = m0.copy(); o.data.materials[i] = m
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    src = n.inputs['Base Color'].links[0].from_socket if n.inputs['Base Color'].links else None
                    mul = m.node_tree.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MIX'
                    mul.inputs['Factor'].default_value = 0.75; mul.inputs['B'].default_value = (*col, 1)
                    if src: m.node_tree.links.new(src, mul.inputs['A'])
                    else: mul.inputs['A'].default_value = n.inputs['Base Color'].default_value
                    m.node_tree.links.new(mul.outputs['Result'], n.inputs['Base Color'])

    @staticmethod
    def clothes_colour(o, col):
        """Replace a garment's printed texture (the MakeHuman logo shirt) with plain fabric of colour col."""
        if not col: return
        m = bpy.data.materials.new(o.name + '-fabric')
        nt = m.node_tree if m.node_tree else (setattr(m, 'use_nodes', True) or m.node_tree)
        b = nt.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Roughness'].default_value = 0.9
        if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = 0.4
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 900
        bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.08
        nt.links.new(n.outputs[0], bm.inputs['Height']); nt.links.new(bm.outputs[0], b.inputs['Normal'])
        o.data.materials.clear(); o.data.materials.append(m)

    def bone(self, name):
        return self.rig.pose.bones[name]

    def head_pos(self):
        return self.rig.matrix_world @ self.rig.data.bones['head'].head_local

    def world(self, bone, tail=False):
        b = self.rig.data.bones[bone]
        return self.rig.matrix_world @ (b.tail_local if tail else b.head_local)

    def _hold(self, path, index, frame, ease):
        """Key the value a channel already has at frame-ease, so a new pose eases in over `ease` frames instead of
        drifting from the last key (a pose set at second 20 must not start moving at second 3)."""
        if ease <= 0 or frame - ease < 1: return
        ad = self.rig.animation_data
        if not ad or not ad.action: return
        for fc in _fcurves(ad.action):
            if fc.data_path == path and fc.array_index == index:
                v = fc.evaluate(frame - ease)
                fc.keyframe_points.insert(frame - ease, v); return

    def pose(self, frame, p, hold=0, ease=8):
        """Set and key a pose at frame (and hold it until frame+hold). p: name from POSES or {bone: (x,y,z) deg}.
        The previous pose is held until frame-ease, then eases into this one."""
        rot = dict(POSES[p]) if isinstance(p, str) else dict(p)
        for bn, r in rot.items():
            if bn in ('loc', 'turn'): continue
            for i in range(3): self._hold(f'pose.bones["{bn}"].rotation_euler', i, frame, ease)
        for fr in ([frame] + ([frame + hold] if hold else [])):
            for bn, r in rot.items():
                if bn == 'loc':
                    for i in range(3): self._hold('location', i, fr, ease)
                    self.rig.location = r; self.rig.keyframe_insert('location', frame=fr); continue
                if bn == 'turn':
                    self._hold('rotation_euler', 2, fr, ease)
                    self.rig.rotation_euler[2] = math.radians(r); self.rig.keyframe_insert('rotation_euler', index=2, frame=fr); continue
                pb = self.rig.pose.bones[bn]; pb.rotation_euler = Euler([math.radians(v) for v in r], 'XYZ')
                pb.keyframe_insert('rotation_euler', frame=fr)

    def load_faces(self):
        if self._faces_loaded: return
        from bl_ext.blender_org.mpfb.services.faceservice import FaceService
        FaceService.load_targets(self.body, load_microsoft_visemes=False, load_arkit_faceunits=True)
        self._faces_loaded = True

    def face(self, frame, units, hold=0):
        """ARKit face units at frame. Missing units go back to 0."""
        self.load_faces()
        kb = self.body.data.shape_keys.key_blocks
        sk = self.body.data.shape_keys
        if sk.animation_data and sk.animation_data.action and frame - 6 >= 1:
            for fc in _fcurves(sk.animation_data.action):
                fc.keyframe_points.insert(frame - 6, fc.evaluate(frame - 6))
        for fr in ([frame] + ([frame + hold] if hold else [])):
            for k in kb:
                bare = k.name.split('-', 1)[-1] if k.name.startswith(('!ex-', '$ex-')) else k.name
                if bare in ARKIT:
                    k.value = float(units.get(bare, 0.0)); k.keyframe_insert('value', frame=fr)

    def talk(self, S, part, amount=0.45):
        """Jaw moves on every spoken word of a part (for a character who speaks a line)."""
        self.load_faces(); p = S.parts[part]
        for w in p['words']:
            a, b = int(w['s'] * S.fps) + 1, int(w['e'] * S.fps) + 1
            self.face(a, {'jawOpen': 0.0}); self.face(int((a + b) / 2), {'jawOpen': amount * random.uniform(.6, 1)}); self.face(b, {'jawOpen': 0.05})


try:
    from bl_ext.blender_org.mpfb.services.faceservice import ARKIT_FACEUNITS as _AF
    ARKIT = set(_AF)
except Exception:
    ARKIT = set()

# Poses measured on the MPFB 'default' rig (rest = A-pose). Degrees, XYZ local.
POSES = {
    # rest is an A-pose. upperarm01 Z lowers the arm (L negative, R positive), lowerarm01 X bends the elbow forward,
    # neck01/head X nods down, fingers X curl. Measured with test stills on the MPFB 'default' rig.
    'relaxed': {'upperarm01.L': (4, 0, -40), 'upperarm01.R': (4, 0, 40), 'lowerarm01.L': (12, 0, 0), 'lowerarm01.R': (12, 0, 0),
                'wrist.L': (0, 0, 0), 'wrist.R': (0, 0, 0), 'neck01': (0, 0, 0), 'head': (0, 0, 0), 'spine03': (0, 0, 0)},
    'look down': {'neck01': (14, 0, 0), 'head': (16, 0, 0)},
    'look up': {'neck01': (-10, 0, 0), 'head': (-16, 0, 0)},
    'head left': {'neck01': (0, 14, 0), 'head': (0, 16, 0)},
    'head right': {'neck01': (0, -14, 0), 'head': (0, -16, 0)},
    'hands up R': {'upperarm01.R': (-20, 0, 20), 'lowerarm01.R': (95, 0, 0)},
    'hands up L': {'upperarm01.L': (-20, 0, -20), 'lowerarm01.L': (95, 0, 0)},
    'hands front': {'upperarm01.L': (-25, 0, -32), 'upperarm01.R': (-25, 0, 32), 'lowerarm01.L': (70, 0, 0), 'lowerarm01.R': (70, 0, 0)},
    'shrug': {'upperarm01.L': (0, 0, -25), 'upperarm01.R': (0, 0, 25), 'lowerarm01.L': (70, 0, 20), 'lowerarm01.R': (70, 0, -20)},
}


def fingers(hand='R', curl=0.0, spread=0.0, thumb=None):
    """Finger pose dict: curl 0 = open, 1 = fist. For p.pose(frame, fingers('R', .9))."""
    d = {}
    for f in range(2, 6):
        for j in (1, 2, 3):
            d[f'finger{f}-{j}.{hand}'] = (curl * (70 if j == 1 else 90), 0, (f - 3.5) * spread * (4 if j == 1 else 0))
    tc = curl if thumb is None else thumb
    d[f'finger1-2.{hand}'] = (tc * 35, 0, 0)
    d[f'finger1-3.{hand}'] = (tc * 45, 0, 0)
    return d


def merge(*ds):
    out = {}
    for d in ds: out.update(POSES[d] if isinstance(d, str) else d)
    return out


# ---------------------------------------------------------------- camera
def camera(S, keys, lens=50, dof=None, drift=0.015):
    """One continuous camera. keys: [(time, (x,y,z) position, (x,y,z) target, lens or None), ...]. Smooth bezier
    ease between keys, a slow drift so it never sits dead still. dof = target object or point for focus."""
    bpy.ops.object.camera_add(); cam = bpy.context.object; cam.name = 'cam'
    bpy.context.scene.camera = cam
    cam.data.lens = lens; cam.data.sensor_width = 36; cam.data.clip_start = 0.01
    tgt = bpy.data.objects.new('cam-target', None); bpy.context.scene.collection.objects.link(tgt)
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    for i, k in enumerate(keys):
        t, pos, look = k[0], k[1], k[2]; fr = S.f(t)
        rnd = random.Random(i)
        cam.location = Vector(pos) + Vector([rnd.uniform(-drift, drift) for _ in range(3)])
        cam.keyframe_insert('location', frame=fr)
        tgt.location = look; tgt.keyframe_insert('location', frame=fr)
        if len(k) > 3 and k[3]:
            cam.data.lens = k[3]; cam.data.keyframe_insert('lens', frame=fr)
    smooth(cam); smooth(tgt); smooth(cam.data)
    if dof is not None:
        cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
        if isinstance(dof, bpy.types.Object): cam.data.dof.focus_object = dof
        else: cam.data.dof.focus_object = tgt
    return cam, tgt


# ---------------------------------------------------------------- materials and props
def mat(name, col=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, emit=None, emit_strength=0.0, alpha=1.0, sss=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree if m.node_tree else (setattr(m, 'use_nodes', True) or m.node_tree)
    b = nt.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_strength
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (1.0, 0.25, 0.1)
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        if hasattr(m, 'surface_render_method'): m.surface_render_method = 'BLENDED'
    return m


def xray_material(name='xray', col=(0.45, 0.75, 1.0), strength=1.2):
    """See-through glowing skin: fresnel edge glow, clear in the middle (the 'look inside the body' layer)."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree if m.node_tree else (setattr(m, 'use_nodes', True) or m.node_tree)
    N, L = nt.nodes, nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader')
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6
    L.new(lw.outputs['Facing'], pw.inputs[0]); L.new(pw.outputs[0], mix.inputs[0])
    L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0])
    if hasattr(m, 'surface_render_method'): m.surface_render_method = 'BLENDED'
    m.use_backface_culling = True
    return m


def show(obj, frame, on=True):
    """Key visibility (render and viewport) at frame."""
    obj.hide_render = not on; obj.hide_viewport = not on
    obj.keyframe_insert('hide_render', frame=frame); obj.keyframe_insert('hide_viewport', frame=frame)


def fade(m, frame_in, frame_out=None, dur=8, to=1.0):
    """Fade a material in (and out) by mixing it with transparency: keys a Mix shader's factor named 'rc-fade'."""
    nt = m.node_tree; N, L = nt.nodes, nt.links
    mix = N.get('rc-fade')
    if mix is None:
        out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket
        tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader'); mix.name = 'rc-fade'
        L.new(tr.outputs[0], mix.inputs[1]); L.new(src, mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0])
        if hasattr(m, 'surface_render_method'): m.surface_render_method = 'BLENDED'
    f = mix.inputs[0]
    f.default_value = 0; f.keyframe_insert('default_value', frame=frame_in)
    f.default_value = to; f.keyframe_insert('default_value', frame=frame_in + dur)
    if frame_out:
        f.keyframe_insert('default_value', frame=frame_out); f.default_value = 0; f.keyframe_insert('default_value', frame=frame_out + dur)


def capsule(a, b, r, m, name='capsule'):
    """A rounded rod from point a to point b (bones, pipes, fingers of an x-ray)."""
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, vertices=24, location=(a + b) / 2)
    c = bpy.context.object; c.name = name
    c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    for p in (a, b):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 1.12, location=p, segments=24, ring_count=12)
        s = bpy.context.object; s.parent = c; s.matrix_parent_inverse = c.matrix_world.inverted()
        s.data.materials.append(m); bpy.ops.object.shade_smooth()
    c.data.materials.append(m); bpy.ops.object.shade_smooth()
    return c


def follow(obj, person, bone):
    """Parent obj to a bone of a person, keeping its current world place (it moves with the hand, the head...)."""
    mw = obj.matrix_world.copy()
    obj.parent = person.rig; obj.parent_type = 'BONE'; obj.parent_bone = bone
    bpy.context.view_layer.update(); obj.matrix_world = mw


def xray_hand(person, side, start, end, col=(0.42, 0.78, 1.0), dur=8):
    """Make one hand see-through between frames start and end: the real hand is masked away and a glowing glass copy
    of it takes its place (the bones and joints you add inside show through). Returns the glass object."""
    body = person.body
    vg = body.vertex_groups.new(name=f'rc-hand-{side}')
    names = {f'wrist.{side}', f'metacarpal1.{side}', f'metacarpal2.{side}', f'metacarpal3.{side}', f'metacarpal4.{side}'} | \
        {f'finger{i}-{j}.{side}' for i in range(1, 6) for j in (1, 2, 3)}
    idx = {g.index for g in body.vertex_groups if g.name in names}
    sel = [v.index for v in body.data.vertices if sum(e.weight for e in v.groups if e.group in idx) > 0.5]
    vg.add(sel, 1.0, 'REPLACE')
    cut = body.modifiers.new('rc-hide-hand', 'MASK'); cut.vertex_group = vg.name; cut.invert_vertex_group = True
    glass = body.copy(); glass.data = body.data.copy(); glass.name = f'xray-hand-{side}'
    bpy.context.scene.collection.objects.link(glass)
    for m in list(glass.modifiers):
        if m.type == 'MASK': glass.modifiers.remove(m)
    keep = glass.modifiers.new('rc-only-hand', 'MASK'); keep.vertex_group = vg.name
    # keep the armature first, then the mask
    while glass.modifiers.find('rc-only-hand') > 1:
        bpy.context.view_layer.objects.active = glass; bpy.ops.object.modifier_move_up(modifier='rc-only-hand')
    m = bpy.data.materials.new(f'xray-{side}')
    nt = m.node_tree if m.node_tree else (setattr(m, 'use_nodes', True) or m.node_tree)
    b = nt.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.15
    b.inputs['Emission Color'].default_value = (*col, 1)
    N, L = nt.nodes, nt.links
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.4
    a = N.new('ShaderNodeMapRange'); a.inputs['To Min'].default_value = 0.08; a.inputs['To Max'].default_value = 0.75
    L.new(lw.outputs['Facing'], a.inputs['Value']); L.new(a.outputs[0], b.inputs['Alpha'])
    e = N.new('ShaderNodeMath'); e.operation = 'MULTIPLY'; e.inputs[1].default_value = 2.5
    L.new(lw.outputs['Facing'], e.inputs[0]); L.new(e.outputs[0], b.inputs['Emission Strength'])
    if hasattr(m, 'surface_render_method'): m.surface_render_method = 'BLENDED'
    if hasattr(m, 'use_transparency_overlap'): m.use_transparency_overlap = False
    glass.data.materials.clear(); glass.data.materials.append(m)
    for fr, on in ((1, False), (start, True), (end, False)):
        cut.show_render = cut.show_viewport = on
        cut.keyframe_insert('show_render', frame=fr); cut.keyframe_insert('show_viewport', frame=fr)
        show(glass, fr, on)
    fade(m, start, end - dur, dur=dur)
    return glass


# ---------------------------------------------------------------- Poly Haven (CC0) assets
def polyhaven(kind, slug, res='2k'):
    """Path to a downloaded Poly Haven asset (the skill's fetch.py puts them in ~/.realcast/assets)."""
    base = os.path.expanduser(f'~/.realcast/assets/{kind}/{slug}')
    if kind == 'hdris':
        p = f'{base}/{slug}_{res}.hdr'
        return p if os.path.exists(p) else None
    if kind == 'models':
        for f in os.listdir(base) if os.path.isdir(base) else []:
            if f.endswith('.gltf') or f.endswith('.glb') or f.endswith('.blend'): return os.path.join(base, f)
    return None


def model(slug, at=(0, 0, 0), turn=0, scale=1.0):
    """Import a Poly Haven model (real scanned object, real size in metres)."""
    p = polyhaven('models', slug)
    if not p: raise FileNotFoundError(f'run: fetch.py model {slug}')
    before = set(bpy.data.objects)
    if p.endswith('.blend'):
        with bpy.data.libraries.load(p) as (src, dst): dst.objects = src.objects
        for o in dst.objects: bpy.context.scene.collection.objects.link(o)
    else:
        bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(slug, None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.location = at; root.rotation_euler[2] = math.radians(turn); root.scale = (scale,) * 3
    return root


# ---------------------------------------------------------------- captions (rendered in Blender, on the camera)
def captions(S, cam, words_per=2, size=0.052, y=-0.30, font=None, skip=()):
    """Zack-style captions: one to three words at a time, white, bold, a soft dark shadow, low centre, in front of the
    camera so they are part of the render. words_per: words on screen together. skip: part numbers with no caption."""
    fnt = None
    for f in ([font] if font else []) + [os.path.join(HERE, 'fonts', 'caption.ttf'),
                                         '/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf',
                                         '/System/Library/Fonts/Supplemental/Arial Bold.ttf',
                                         '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']:
        if f and os.path.exists(f): fnt = bpy.data.fonts.load(f); break
    white = mat('cap-white', (1, 1, 1), emit=(1, 1, 1), emit_strength=1.0)
    shade = mat('cap-shadow', (0, 0, 0), alpha=0.8)
    groups = []
    for p in S.tl['parts']:
        if p['n'] in skip: continue
        ws = p['words']; i = 0
        while i < len(ws):
            g = ws[i:i + words_per]
            # never strand a one-letter word; keep short function words with the next word
            groups.append((g[0]['s'], g[-1]['e'], ' '.join(x['t'] for x in g))); i += words_per
    rig = bpy.data.objects.new('cap-rig', None); bpy.context.scene.collection.objects.link(rig); rig.parent = cam
    rig.location = (0, 0, -1.0)
    for i in range(3):   # keep the caption the same size on screen while the lens zooms
        d = rig.driver_add('scale', i).driver; d.type = 'SCRIPTED'
        v = d.variables.new(); v.name = 'lens'; v.targets[0].id_type = 'CAMERA'; v.targets[0].id = cam.data
        v.targets[0].data_path = 'lens'; d.expression = '50/lens'
    for k, (s, e, text) in enumerate(groups):
        nxt = groups[k + 1][0] if k + 1 < len(groups) else e + 0.4
        a, b = int(s * S.fps) + 1, int(min(nxt, e + 0.5) * S.fps) + 1
        for layer, m, off in (('sh', shade, (0.004, -0.004, -0.001)), ('tx', white, (0, 0, 0))):
            cu = bpy.data.curves.new(f'cap{k}{layer}', 'FONT'); cu.body = text.strip(',.')
            if fnt: cu.font = fnt
            cu.size = size; cu.offset = 0.0035 if layer == 'sh' else 0.0; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0
            ob = bpy.data.objects.new(f'cap{k}{layer}', cu); bpy.context.scene.collection.objects.link(ob)
            ob.data.materials.append(m); ob.parent = rig
            ob.location = (off[0], y + off[1], off[2]); ob.visible_shadow = False
            for fr, on in ((1, False), (a, True), (b, False)):
                ob.hide_render = not on; ob.hide_viewport = not on
                ob.keyframe_insert('hide_render', frame=fr); ob.keyframe_insert('hide_viewport', frame=fr)
    return len(groups)


# ---------------------------------------------------------------- save
def save(path='scene.blend'):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path))
    print('saved', os.path.abspath(path), 'frames', bpy.context.scene.frame_end)
