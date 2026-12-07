"""realcast engine: runs inside Blender (blender -b -P build.py). Everything a realistic 3D explainer Short needs:
the timeline (cue words), the scene and look, real people (MPFB / MakeHuman, CC0), poses and faces on spoken words,
one smooth camera, lights, x-ray layers, real CC0 assets from Poly Haven, captions, and the render settings.

A short's own build.py does:  import rc; S = rc.Story('timeline.json'); rc.scene(S); ...; rc.save('scene.blend')
Times are seconds or cue strings: '3:pop' (part 3, first 'pop'), '3:pop#2' (second 'pop'), '3:pop+0.4', '3:end'.
"""
import bpy, json, math, os, random
from mathutils import Vector, Euler, Matrix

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


def scene(S, look='sky', w=1080, h=1920, samples=16, hdri=None, floor=True, motion_blur=True):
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
        hs = N.new('CompositorNodeHueSat'); hs.name = 'rc-grade'
        if 'Saturation' in hs.inputs: hs.inputs['Saturation'].default_value = 1.12
        L.new(img, hs.inputs['Image'] if 'Image' in hs.inputs else hs.inputs[0]); img = hs.outputs[0]
        L.new(img, out.inputs[0])
    except Exception as ex:
        print('post skipped:', ex)


def grade(saturation=1.3, exposure=None):
    """How rich the colours are. 1.0 is what Blender gives, 1.12 is the default, 1.3 to 1.4 is the punchy look of the
    big explainer channels. Check a still: skin must not turn orange."""
    s = bpy.context.scene
    ng = getattr(s, 'compositing_node_group', None) or getattr(s, 'node_tree', None)
    n = ng.nodes.get('rc-grade') if ng else None
    if n and 'Saturation' in n.inputs: n.inputs['Saturation'].default_value = saturation
    if exposure is not None: s.view_settings.exposure = exposure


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


# ================================================================ macro tissue set (skin cross-section) ==========
# A slab of skin seen two ways with one set: its cut front face (epidermis, dermis, fat, vessels, hair roots) and its
# top surface (creased skin with hairs). A control empty makes a swelling that lifts both, and reddens them.
def _nt(m):
    return m.node_tree if m.node_tree else (setattr(m, 'use_nodes', True) or m.node_tree)


def _falloff(nt, ctl):
    """shader nodes: 1 at the control empty's centre, 0 at its radius (smooth)"""
    N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord'); tc.object = ctl
    flat = N.new('ShaderNodeVectorMath'); flat.operation = 'MULTIPLY'; flat.inputs[1].default_value = (1, 1, 0.25)   # the swelling lifts the surface: height must not push it out of the red zone
    L.new(tc.outputs['Object'], flat.inputs[0])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(flat.outputs[0], ln.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHERSTEP'
    mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 1.0
    mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0
    L.new(ln.outputs['Value'], mr.inputs['Value'])
    return mr.outputs[0]


class Skin:
    """skin = rc.Skin(width=.6, depth=.5, thick=.17). skin.ctl is the swelling control: skin.swell(frame, height),
    skin.redden(frame, amount). skin.top, skin.front are the meshes. Units are arbitrary (the set is about 6 mm of
    real skin shown 100x); keep every prop for it in the same units."""
    EPI, DERM = 0.024, 0.115

    def __init__(self, width=0.6, depth=0.5, thick=0.17, at=(0, 0, 0), tone=(0.80, 0.23, 0.14), hairs=70, seed=3, bump_r=0.11, clear=0.09):
        self.W, self.D, self.T, self.at = width, depth, thick, Vector(at)
        rnd = random.Random(seed); self.rnd = rnd
        self.ctl = bpy.data.objects.new('swell-ctl', None); bpy.context.scene.collection.objects.link(self.ctl)
        self.ctl.location = self.at; self.ctl.scale = (bump_r, bump_r * 1.25, bump_r)
        self.tex = bpy.data.textures.new('swell', 'BLEND'); self.tex.progression = 'SPHERICAL'; self.tex.use_color_ramp = True
        cr = self.tex.color_ramp; cr.interpolation = 'B_SPLINE'; cr.elements[0].position = 0.0; cr.elements[0].color = (0, 0, 0, 1); cr.elements[1].position = 1.0; cr.elements[1].color = (1, 1, 1, 1)
        for p_, v_ in ((0.18, 0.2), (0.45, 0.72), (0.75, 0.97)):
            el = cr.elements.new(p_); el.color = (v_, v_, v_, 1)
        self.red = bpy.data.node_groups.new('rc-red', 'ShaderNodeTree')
        self._val = None
        # ---- top surface
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=190, size=1, location=self.at + Vector((0, depth / 2, 0)))
        top = bpy.context.object; top.name = 'skin-top'; top.scale = (width, depth, 1); bpy.ops.object.transform_apply(scale=True)
        bpy.ops.object.shade_smooth(); self.top = top
        top.data.materials.append(self._top_mat(tone))
        # ---- cut front face (x, z), UV v = 1 at the surface
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=80, size=1, location=self.at + Vector((0, 0, -thick / 2)), rotation=(math.radians(90), 0, 0))
        fr = bpy.context.object; fr.name = 'skin-front'; fr.scale = (width, thick, 1); bpy.ops.object.transform_apply(scale=True, rotation=True)
        bpy.ops.object.shade_smooth(); self.front = fr; bpy.context.view_layer.update()
        vg = fr.vertex_groups.new(name='lift')
        for v in fr.data.vertices:
            d = self.at.z - (fr.matrix_world @ v.co).z          # depth below the surface
            vg.add([v.index], max(0.0, 1.0 - d / (self.DERM * 1.05)) ** 1.3, 'REPLACE')
        fr.data.materials.append(self._front_mat())
        for o, grp in ((top, ''), (fr, 'lift')):
            md = o.modifiers.new('swell', 'DISPLACE'); md.texture = self.tex; md.texture_coords = 'OBJECT'; md.texture_coords_object = self.ctl
            md.direction = 'Z'; md.mid_level = 0.0; md.strength = 0.0; md.vertex_group = grp
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=120, size=1, location=self.at + Vector((0, -0.2, 0)))
        cov = bpy.context.object; cov.name = 'skin-cover'; cov.scale = (width, 0.4, 1); bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth()
        cov.data.materials.append(top.data.materials[0]); self.cover = cov; self.cover_parts = [cov]
        md = cov.modifiers.new('swell', 'DISPLACE'); md.texture = self.tex; md.texture_coords = 'OBJECT'; md.texture_coords_object = self.ctl; md.direction = 'Z'; md.mid_level = 0.0; md.strength = 0.0
        self.mods = [top.modifiers['swell'], fr.modifiers['swell'], md]
        self._fat(); self._vessels(); self._hairs(hairs, clear)

    # materials -----------------------------------------------------------------------------------------------
    def _redmix(self, nt, base_socket, red=(0.9, 0.06, 0.04)):
        N, L = nt.nodes, nt.links
        f = _falloff(nt, self.ctl)
        amt = N.new('ShaderNodeValue'); amt.name = 'rc-red-amount'; amt.outputs[0].default_value = 0.0
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.use_clamp = True; L.new(f, mul.inputs[0]); L.new(amt.outputs[0], mul.inputs[1])
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; L.new(mul.outputs[0], mix.inputs['Factor']); L.new(base_socket, mix.inputs['A']); mix.inputs['B'].default_value = (*red, 1)
        return mix.outputs['Result'], amt, mul.outputs[0]

    def _top_mat(self, tone):
        m = bpy.data.materials.new('skin-top'); nt = _nt(m); N, L = nt.nodes, nt.links
        b = N.get('Principled BSDF')
        tc = N.new('ShaderNodeTexCoord')
        # creases: a diamond net of fine lines, plus pores
        vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 62
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 0.72, 1.0); mp.inputs['Rotation'].default_value = (0, 0, 0.5)
        L.new(tc.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], vo.inputs['Vector'])
        cr = N.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.0; cr.inputs['From Max'].default_value = 0.09; L.new(vo.outputs['Distance'], cr.inputs['Value'])
        no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 260; no.inputs['Detail'].default_value = 3; L.new(tc.outputs['Object'], no.inputs['Vector'])
        hsum = N.new('ShaderNodeMath'); hsum.operation = 'MULTIPLY_ADD'; hsum.inputs[1].default_value = 0.12; L.new(no.outputs[0], hsum.inputs[0]); L.new(cr.outputs[0], hsum.inputs[2])
        bm = N.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.55; bm.inputs['Distance'].default_value = 0.004; L.new(hsum.outputs[0], bm.inputs['Height']); L.new(bm.outputs[0], b.inputs['Normal'])
        col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'; col.inputs['A'].default_value = (tone[0] * .8, tone[1] * .68, tone[2] * .68, 1); col.inputs['B'].default_value = (*tone, 1)
        L.new(cr.outputs[0], col.inputs['Factor'])
        out, amt, _ = self._redmix(nt, col.outputs['Result']); L.new(out, b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.42; b.inputs['Subsurface Weight'].default_value = 0.35
        b.inputs['Subsurface Radius'].default_value = (0.03, 0.012, 0.008); b.inputs['Subsurface Scale'].default_value = 0.4
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.15
        self._amts = [amt]
        return m

    def _front_mat(self):
        m = bpy.data.materials.new('skin-front'); nt = _nt(m); N, L = nt.nodes, nt.links
        b = N.get('Principled BSDF'); uv = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'], sep.inputs[0])
        dep = N.new('ShaderNodeMath'); dep.operation = 'MULTIPLY_ADD'; dep.inputs[1].default_value = -self.T; dep.inputs[2].default_value = self.T   # depth below surface
        L.new(sep.outputs['Y'], dep.inputs[0])
        # wavy boundaries
        wn = N.new('ShaderNodeTexNoise'); wn.noise_dimensions = '1D'; wn.inputs['Scale'].default_value = 22
        L.new(sep.outputs['X'], wn.inputs['W'])
        wob = N.new('ShaderNodeMath'); wob.operation = 'MULTIPLY_ADD'; wob.inputs[1].default_value = 0.014; L.new(wn.outputs[0], wob.inputs[0]); L.new(dep.outputs[0], wob.inputs[2])
        nrm = N.new('ShaderNodeMath'); nrm.operation = 'DIVIDE'; nrm.inputs[1].default_value = self.T; L.new(wob.outputs[0], nrm.inputs[0])
        ramp = N.new('ShaderNodeValToRGB'); L.new(nrm.outputs[0], ramp.inputs[0]); e = ramp.color_ramp.elements
        k = 1 / self.T
        stops = [(0.0, (0.85, 0.30, 0.22)), (0.006 * k, (0.80, 0.22, 0.17)), ((self.EPI + .004) * k, (0.62, 0.10, 0.09)), ((self.EPI + .011) * k, (0.62, 0.035, 0.02)),
                 (0.07 * k, (0.50, 0.025, 0.015)), ((self.DERM + .004) * k, (0.40, 0.03, 0.015)), ((self.DERM + .012) * k, (0.70, 0.22, 0.03)), (1.0, (0.50, 0.14, 0.02))]
        e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1); e[1].position, e[1].color = stops[-1][0], (*stops[-1][1], 1)
        for p, c in stops[1:-1]:
            x = e.new(min(p, 0.999)); x.color = (*c, 1)
        # epidermis cells (brick-like rows), dermis fibres
        cells = N.new('ShaderNodeTexVoronoi'); cells.feature = 'DISTANCE_TO_EDGE'; cells.inputs['Scale'].default_value = 1.0
        cm = N.new('ShaderNodeMapping'); cm.inputs['Scale'].default_value = (95, 30, 1); L.new(uv.outputs['UV'], cm.inputs[0]); L.new(cm.outputs[0], cells.inputs['Vector'])
        cl = N.new('ShaderNodeMapRange'); cl.inputs['From Max'].default_value = 0.12; cl.inputs['To Min'].default_value = 0.55; L.new(cells.outputs['Distance'], cl.inputs['Value'])
        inepi = N.new('ShaderNodeMapRange'); inepi.inputs['From Min'].default_value = self.EPI + .008; inepi.inputs['From Max'].default_value = self.EPI + .014
        inepi.inputs['To Min'].default_value = 1; inepi.inputs['To Max'].default_value = 0; L.new(wob.outputs[0], inepi.inputs['Value'])
        cmix = N.new('ShaderNodeMix'); cmix.inputs['A'].default_value = 1.0; L.new(inepi.outputs[0], cmix.inputs['Factor']); L.new(cl.outputs[0], cmix.inputs['B'])
        fib = N.new('ShaderNodeTexNoise'); fib.inputs['Scale'].default_value = 9; fib.inputs['Detail'].default_value = 6
        fm = N.new('ShaderNodeMapping'); fm.inputs['Scale'].default_value = (1.2, 5, 1); L.new(uv.outputs['UV'], fm.inputs[0]); L.new(fm.outputs[0], fib.inputs['Vector'])
        fr = N.new('ShaderNodeMapRange'); fr.inputs['From Min'].default_value = 0.35; fr.inputs['From Max'].default_value = 0.7; fr.inputs['To Min'].default_value = 0.78; fr.inputs['To Max'].default_value = 1.12
        L.new(fib.outputs[0], fr.inputs['Value'])
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(cmix.outputs['Result'], mul.inputs[0]); L.new(fr.outputs[0], mul.inputs[1])
        shade = N.new('ShaderNodeMix'); shade.data_type = 'RGBA'; shade.blend_type = 'MULTIPLY'; shade.inputs['Factor'].default_value = 1
        L.new(ramp.outputs[0], shade.inputs['A']); L.new(mul.outputs[0], shade.inputs['B'])
        out, amt, _ = self._redmix(nt, shade.outputs['Result'], red=(0.95, 0.10, 0.06)); L.new(out, b.inputs['Base Color'])
        bm = N.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.35; bm.inputs['Distance'].default_value = 0.003; L.new(mul.outputs[0], bm.inputs['Height']); L.new(bm.outputs[0], b.inputs['Normal'])
        b.inputs['Roughness'].default_value = 0.3; b.inputs['Subsurface Weight'].default_value = 0.25; b.inputs['Subsurface Radius'].default_value = (0.03, 0.008, 0.005); b.inputs['Subsurface Scale'].default_value = 0.3
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.35
        self._amts.append(amt)
        return m

    # props ---------------------------------------------------------------------------------------------------
    def _fat(self):
        fm = mat('fat', (0.95, 0.55, 0.10), rough=0.22, sss=0.6); rnd = self.rnd
        fb = fm.node_tree.nodes['Principled BSDF']
        if 'Coat Weight' in fb.inputs: fb.inputs['Coat Weight'].default_value = 0.5
        col = bpy.data.collections.new('fat'); bpy.context.scene.collection.children.link(col)
        base = None
        for i in range(int(260 * max(1.0, (self.T - self.DERM) / 0.055))):
            r = rnd.uniform(0.009, 0.019)
            p = self.at + Vector((rnd.uniform(-self.W / 2, self.W / 2), rnd.uniform(-0.012, 0.03), rnd.uniform(-self.T - 0.01, -self.DERM - 0.006)))
            if base is None:
                bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=20, ring_count=12); base = bpy.context.object; bpy.ops.object.shade_smooth(); base.data.materials.append(fm)
                o = base
                for c in list(o.users_collection): c.objects.unlink(o)
                col.objects.link(o)
            else:
                o = base.copy(); col.objects.link(o)
            o.name = f'fat{i}'; o.location = p; o.scale = (r, r * rnd.uniform(.8, 1.1), r * rnd.uniform(.75, 1.0))
        self.fat = col

    def _curve(self, pts, r, m, name):
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
        sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 3
        for p, q in zip(sp.points, pts): p.co = (*q, 1)
        ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob); ob.data.materials.append(m); return ob

    def _vessels(self):
        rnd = self.rnd; dark = mat('vessel-dark', (0.05, 0.015, 0.04), rough=0.3); redv = mat('vessel-red', (0.5, 0.02, 0.02), rough=0.3); pale = mat('nerve', (0.95, 0.80, 0.72), rough=0.4)
        x0 = self.at.x - self.W / 2
        for k, (m, r) in enumerate(((dark, 0.0065), (dark, 0.005), (redv, 0.0045))):     # the big vessels weaving through the fat
            pts = [(x0 + i * self.W / 14, self.at.y - 0.016 - 0.004 * k, self.at.z - self.T + 0.012 + 0.016 * math.sin(i * 1.3 + k * 2) + rnd.uniform(-.006, .006)) for i in range(15)]
            self._curve(pts, r, m, f'vessel{k}')
        for k in range(9):                                                                  # capillary trees in the dermis
            x = self.at.x + rnd.uniform(-self.W / 2 + .03, self.W / 2 - .03)
            if abs(x - self.at.x) < 0.05: continue
            z = self.at.z - self.DERM + rnd.uniform(-.005, .01); m = dark if k % 3 else pale
            trunk = [(x + rnd.uniform(-.006, .006) * i, self.at.y - 0.003, z + i * 0.012) for i in range(5)]
            self._curve(trunk, 0.0016, m, f'cap{k}')
            for j in range(1, 5):
                bx, by, bz = trunk[j]; s = rnd.choice((-1, 1))
                self._curve([(bx, by, bz), (bx + s * .012, by, bz + .006), (bx + s * .026, by, bz + .004 + rnd.uniform(0, .012))], 0.0009, m, f'cap{k}-{j}')

    def hair(self, x, y, length=0.11, lean=(0.1, 0.05), root=True, r=0.0028):
        """one hair at (x, y) on the surface; root=True also draws its follicle bulb under the skin (for hairs on the cut)"""
        hm = mat('hair', (0.03, 0.02, 0.02), rough=0.35)
        base = self.at + Vector((x, y, -0.062 if root else -0.004))
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=r, radius2=r * 0.15, depth=length + (0.062 if root else 0.004))
        h = bpy.context.object; h.name = 'hair'; h.data.materials.append(hm); bpy.ops.object.shade_smooth()
        h.rotation_euler = (lean[1], lean[0], 0); bpy.context.view_layer.update()
        up = h.matrix_world.to_3x3() @ Vector((0, 0, 1)); h.location = base + up * (length + (0.062 if root else 0.004)) / 2
        if root:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=20, ring_count=12, location=base + Vector((0, -0.002, 0.004))); bl = bpy.context.object
            bl.scale = (0.0075, 0.006, 0.013); bl.data.materials.append(hm); bpy.ops.object.shade_smooth(); bl.name = 'hair-bulb'
        return h

    def _hairs(self, n, clear):
        rnd = self.rnd
        for i in range(n):
            x = rnd.uniform(-self.W / 2 + .01, self.W / 2 - .01); y = rnd.uniform(0.02, self.D - .01)
            if (x * x + (y * .8) ** 2) ** .5 < clear * 1.6: continue
            self.hair(x, y, rnd.uniform(.07, .14), (rnd.uniform(-.25, .25), rnd.uniform(-.2, .2)), root=False, r=rnd.uniform(.002, .0032))
        for i in range(int(n * .55)):                                                                    # hairs on the cover (top shots only)
            x = rnd.uniform(-self.W / 2 + .01, self.W / 2 - .01); y = rnd.uniform(-0.38, -0.02)
            if (x * x + (y * .8) ** 2) ** .5 < clear * 1.6: continue
            self.cover_parts.append(self.hair(x, y, rnd.uniform(.07, .14), (rnd.uniform(-.25, .25), rnd.uniform(-.2, .2)), root=False, r=rnd.uniform(.002, .0032)))
        for x, ln in ((-0.105, 0.13), (-0.092, 0.12), (0.082, 0.11), (0.19, 0.12), (-0.22, 0.10)):       # roots visible on the cut
            self.hair(x, 0.0, ln, (rnd.uniform(-.08, .08), 0.02), root=True)

    # animation -----------------------------------------------------------------------------------------------
    def section(self, frame, on=True):
        """on=True: the cut face is open to the camera (section shots). on=False: the skin in front of the cut is
        there, so a top shot sees whole, unbroken skin. Key it on each cut between the two kinds of shot."""
        for o in self.cover_parts:
            o.hide_render = on; o.hide_viewport = on; o.keyframe_insert('hide_render', frame=frame); o.keyframe_insert('hide_viewport', frame=frame)

    def swell(self, frame, height):
        for md in self.mods: md.strength = height; md.keyframe_insert('strength', frame=frame)

    def redden(self, frame, amount):
        for a in self._amts: a.outputs[0].default_value = amount; a.outputs[0].keyframe_insert('default_value', frame=frame)

    def lift(self, x=0.0, y=0.0):
        """how high the swelling lifts a point at (x, y) right now, as a fraction of swell height (for props riding it)"""
        d = Vector(((x) / self.ctl.scale.x, (y) / self.ctl.scale.y)).length
        return max(0.0, 1 - d) ** 2


def splinter(at, length=0.10, r=0.006, tilt=10, col=(0.035, 0.04, 0.03)):
    """a wooden splinter: a long tapered sliver, sharp at the bottom. Its origin is its top end."""
    m = mat('splinter', col, rough=0.6)
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r * 0.12, radius2=r, depth=length, location=(0, 0, -length / 2))
    s = bpy.context.object; s.name = 'splinter'; s.data.materials.append(m)
    bpy.context.scene.cursor.location = (0, 0, 0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    s.scale = (1, 0.55, 1); s.location = at; s.rotation_euler = (0, math.radians(tilt), 0)
    return s


def tweezers(at, length=0.5, gap=0.035, tilt=0):
    """steel tweezers pointing down, tips at `at`. Returns (root, left, right): rotate left/right on Y to close them
    (rc.pinch(tw, frame, closed 0..1))."""
    m = mat('steel', (0.42, 0.45, 0.50), rough=0.32, metal=1.0)
    root = bpy.data.objects.new('tweezers', None); bpy.context.scene.collection.objects.link(root); root.location = at; root.rotation_euler = (0, math.radians(tilt), 0)
    arms = []
    for s in (-1, 1):
        piv = bpy.data.objects.new(f'tw-pivot{s}', None); bpy.context.scene.collection.objects.link(piv); piv.parent = root; piv.location = (0, 0, length)
        bpy.ops.mesh.primitive_cube_add(size=1); a = bpy.context.object; a.name = f'tw-arm{s}'; a.data.materials.append(m)
        a.scale = (length * 0.02, length * 0.045, length); bpy.ops.object.transform_apply(scale=True)
        for v in a.data.vertices:                      # taper to a fine tip at the bottom
            k = (v.co.z / length + 0.5); v.co.y *= 0.18 + 0.82 * k; v.co.x *= 0.5 + 0.5 * k
        a.parent = piv; a.location = (0, 0, -length / 2); bpy.ops.object.shade_flat()
        piv.rotation_euler = (0, s * math.atan2(gap / 2, length), 0); arms.append(piv)
    return root, arms[0], arms[1], length, gap


def pinch(tw, frame, closed):
    root, l, r, length, gap = tw
    a = math.atan2(gap / 2, length) * (1 - closed) + 0.002
    for s, p in ((-1, l), (1, r)):
        p.rotation_euler = (0, s * a, 0); p.keyframe_insert('rotation_euler', frame=frame)


def particles(centre, n, start, spread_frames, end, box=(0.05, 0.012, 0.09), size=(0.003, 0.007), col=(0.85, 1.0, 0.15), drift=(0, 0, 0.02), seed=1, glow=6.0):
    """n small glowing blobs (pus, sparks, bubbles) that pop in one by one from frame `start` over `spread_frames`,
    drift, and shrink away at `end`."""
    m = mat(f'particle-{seed}', col, rough=0.3, emit=col, emit_strength=glow); rnd = random.Random(seed); out = []; base = None
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1); base = bpy.context.object; bpy.ops.object.shade_smooth(); base.data.materials.append(m)
    base.name = f'p{seed}-template'; base.scale = (0, 0, 0); base.hide_render = True          # never keyed: copies must not share its animation
    for i in range(n):
        o = base.copy(); o.hide_render = False; bpy.context.scene.collection.objects.link(o)
        o.name = f'p{seed}-{i}'; g = lambda mu, sg: max(-1.6 * sg, min(1.6 * sg, rnd.gauss(mu, sg)))
        p = Vector(centre) + Vector((g(0, box[0] / 2.2), -abs(g(0, box[1])), g(0, box[2] / 2.2)))
        r = rnd.uniform(*size); a = start + int(rnd.random() ** 1.4 * spread_frames)
        o.location = p; o.keyframe_insert('location', frame=a)
        o.location = p + Vector(drift) * rnd.uniform(.4, 1.6) + Vector((g(0, .004), 0, g(0, .004))); o.keyframe_insert('location', frame=end)
        for fr, s in ((1, 0), (a - 1, 0), (a + 4, r * 1.3), (a + 9, r), (end - 10 - int(rnd.random() * 20), r), (end, 0)):
            o.scale = (s,) * 3; o.keyframe_insert('scale', frame=fr)
        out.append(o)
    return out


def arrow(at, to, length=0.07, width=0.03, col=(0.85, 0.9, 1.0), glow=3.0):
    """a flat glowing arrow at `at` pointing towards `to` (faces the -Y camera). Pulse it with rc.pulse()."""
    m = mat('arrow', col, emit=col, emit_strength=glow)
    L, Wd = length, width
    verts = [(-L / 2, 0, Wd * .22), (L * .1, 0, Wd * .22), (L * .1, 0, Wd * .5), (L / 2, 0, 0), (L * .1, 0, -Wd * .5), (L * .1, 0, -Wd * .22), (-L / 2, 0, -Wd * .22)]
    me = bpy.data.meshes.new('arrow'); me.from_pydata(verts, [], [(0, 1, 2, 3, 4, 5, 6)])
    ob = bpy.data.objects.new('arrow', me); bpy.context.scene.collection.objects.link(ob); ob.data.materials.append(m)
    so = ob.modifiers.new('thick', 'SOLIDIFY'); so.thickness = Wd * 0.18
    d = Vector(to) - Vector(at); ob.location = at; ob.rotation_euler = (0, -math.atan2(d.z, d.x), 0)
    return ob


def pulse(obj, start, end, towards, amount=0.012, every=14):
    """slide obj back and forth towards a point between frames start and end (pressure arrows)"""
    p0 = obj.location.copy(); d = (Vector(towards) - p0).normalized() * amount; f = start; k = 0
    while f <= end:
        obj.location = p0 + d * (k % 2); obj.keyframe_insert('location', frame=f); f += every // 2; k += 1
    smooth(obj)


def pop(obj, frame_in, frame_out=None, dur=5):
    """scale an object in from nothing at frame_in (and out at frame_out)"""
    s = obj.scale.copy()
    for fr, k in ((1, 0), (frame_in - 1, 0), (frame_in + dur, 1.12), (frame_in + dur + 3, 1)):
        obj.scale = s * k; obj.keyframe_insert('scale', frame=fr)
    if frame_out:
        obj.scale = s; obj.keyframe_insert('scale', frame=frame_out); obj.scale = s * 0; obj.keyframe_insert('scale', frame=frame_out + dur)
    obj.scale = s


def textured(name, folder, rough=0.6, scale=1.0):
    """material from a Poly Haven texture folder (fetch.py texture <slug>): diffuse, normal, roughness"""
    m = bpy.data.materials.new(name); nt = _nt(m); N, L = nt.nodes, nt.links; b = N.get('Principled BSDF'); b.inputs['Roughness'].default_value = rough
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,) * 3; L.new(tc.outputs['UV'], mp.inputs[0])
    for f in sorted(os.listdir(folder)):
        p = os.path.join(folder, f); low = f.lower()
        if not low.endswith(('.jpg', '.png')): continue
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p); L.new(mp.outputs[0], t.inputs[0])
        if 'diff' in low or 'col' in low: L.new(t.outputs[0], b.inputs['Base Color'])
        elif 'rough' in low: t.image.colorspace_settings.name = 'Non-Color'; L.new(t.outputs[0], b.inputs['Roughness'])
        elif 'nor_gl' in low:
            t.image.colorspace_settings.name = 'Non-Color'; nm = N.new('ShaderNodeNormalMap'); L.new(t.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
    return m


# ---------------------------------------------------------------- shots (cuts) --------------------------------------
def shots(S, plan, drift=0.004):
    """Several camera shots with hard cuts between them. plan = [(start_cue, keys, opts), ...] where keys are the same
    as rc.camera's and opts may hold lens, fstop, focus (a point or object). Each shot gets its own camera, bound to a
    timeline marker, so Blender switches cameras on the cut. Returns the cameras."""
    sc = bpy.context.scene; cams = []
    for i, (start, keys, opts) in enumerate(plan):
        cam = bpy.data.objects.new(f'cam{i}', bpy.data.cameras.new(f'cam{i}')); sc.collection.objects.link(cam)
        cam.data.lens = opts.get('lens', 50); cam.data.sensor_width = 36; cam.data.clip_start = opts.get('clip', 0.005); cam.data.clip_end = 500
        tgt = bpy.data.objects.new(f'cam{i}-target', None); sc.collection.objects.link(tgt)
        c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        for j, k in enumerate(keys):
            fr = S.f(k[0]); rnd = random.Random(i * 100 + j)
            cam.location = Vector(k[1]) + Vector([rnd.uniform(-drift, drift) for _ in range(3)]); cam.keyframe_insert('location', frame=fr)
            tgt.location = k[2]; tgt.keyframe_insert('location', frame=fr)
            if len(k) > 3 and k[3]: cam.data.lens = k[3]; cam.data.keyframe_insert('lens', frame=fr)
        smooth(cam); smooth(tgt); smooth(cam.data)
        if opts.get('fstop'):
            cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = opts['fstop']
            fo = opts.get('focus'); cam.data.dof.focus_object = fo if isinstance(fo, bpy.types.Object) else tgt
        mk = sc.timeline_markers.new(f'shot{i}', frame=max(1, S.f(start))); mk.camera = cam
        cams.append(cam)
    sc.camera = cams[0]
    return cams


def vignette(strength=0.35):
    """darker corners, like a real lens (the big explainer channels all have it). Call after rc.scene()."""
    s = bpy.context.scene; ng = getattr(s, 'compositing_node_group', None) or getattr(s, 'node_tree', None)
    if ng is None: return
    N, L = ng.nodes, ng.links
    out = next((n for n in N if n.type in ('GROUP_OUTPUT', 'COMPOSITE')), None)
    if out is None or not out.inputs[0].links: return
    src = out.inputs[0].links[0].from_socket
    try:
        el = N.new('CompositorNodeEllipseMask'); bl = N.new('CompositorNodeBlur'); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        for nm, v in (('Size', (1.15, 1.25)),):
            if nm in el.inputs: el.inputs[nm].default_value = v
        if hasattr(el, 'width'): el.width, el.height = 1.15, 1.25
        if 'Size' in bl.inputs:
            try: bl.inputs['Size'].default_value = (260, 260)
            except Exception: bl.inputs['Size'].default_value = 260
        if hasattr(bl, 'size_x'): bl.size_x = bl.size_y = 260
        L.new(el.outputs[0], bl.inputs[0])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 1 - strength; L.new(bl.outputs[0], mr.inputs['Value'])
        mx.inputs['Factor'].default_value = 1.0; L.new(src, mx.inputs['A']); L.new(mr.outputs[0], mx.inputs['B']); L.new(mx.outputs['Result'], out.inputs[0])
    except Exception as ex:
        print('vignette skipped:', ex)


# ---------------------------------------------------------------- the body's vessels, a globe, a route (demo 3)
_VR = (('upperleg', .068), ('lowerleg', .046), ('foot', .034), ('toe', .007), ('pelvis', .095), ('spine', .135), ('clavicle', .05),
       ('shoulder', .05), ('upperarm', .042), ('lowerarm', .033), ('wrist', .028), ('metacarpal', .011), ('finger', .008),
       ('neck', .042), ('head', .082))

def vessel_body(person, density=5200, seed=7, col=(0.80, 0.01, 0.02), dark=(0.40, 0.0, 0.04), frame=1):
    """A whole-body net of blood vessels in the shape of `person` as posed at `frame`: two trunks down every bone and
    thousands of small branches around them. Returns one empty that holds it (move, show and hide that). It does not
    follow later poses, so pose the person first."""
    sc = bpy.context.scene; sc.frame_set(frame); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); RE = person.rig.evaluated_get(dg); MW = RE.matrix_world.copy()
    rnd = random.Random(seed)
    cus = []
    for nm, c in (('vessels-red', col), ('vessels-dark', dark)):
        cu = bpy.data.curves.new(nm, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 2; cu.use_fill_caps = True; cu.resolution_u = 4
        m = mat(nm, c, rough=0.28, sss=0.2, emit=c, emit_strength=0.08); cu.materials.append(m); cus.append(cu)
    def line(cu, pts, r0, r1):
        sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 3
        for i, (p, q) in enumerate(zip(sp.points, pts)):
            p.co = (*q, 1); p.radius = r0 + (r1 - r0) * i / max(1, len(pts) - 1)
    for pb in RE.pose.bones:
        r = next((v for k, v in _VR if pb.name.startswith(k)), None)
        if r is None: continue
        a, b = MW @ pb.head, MW @ pb.tail; ax = b - a; L = ax.length
        if L < 1e-4: continue
        ax.normalize(); u = ax.cross(Vector((0, 1, 0)));
        if u.length < .1: u = ax.cross(Vector((1, 0, 0)))
        u.normalize(); v = ax.cross(u)
        flat = 0.62 if pb.name.startswith(('spine', 'pelvis')) else 1.0          # the torso is wider than it is deep
        head = pb.name == 'head'
        cen = (a + b) / 2
        def steer(p, d):
            """keep a growing branch inside the limb: past the edge it is put back and turned towards the middle"""
            if head:
                q = p - cen; q.z *= 0.8
                if q.length > r: q = q * (r / q.length); q.z /= 0.8; return cen + q, (d - q.normalized() * 1.2).normalized()
                return p, d
            dd = p - a; t = dd.dot(ax); rad = dd - ax * t
            rad.y /= flat
            if t < -0.15 * L or t > 1.15 * L: d = (d - ax * (2.0 if t > 0 else -2.0) * abs(d.dot(ax))).normalized(); t = max(-0.15 * L, min(1.15 * L, t))
            if rad.length > r:
                rad = rad * (r * 0.96 / rad.length); d = (d - rad.normalized() * 1.1).normalized()
            rad.y *= flat
            return a + ax * t + rad, d
        for k, cu in enumerate(cus):                                             # the two trunks
            off = (u * (0.32 if k == 0 else -0.32) + v * 0.12) * r
            pts = [a + ax * (L * i / 4) + off + Vector([rnd.uniform(-.12, .12) * r for _ in range(3)]) for i in range(5)]
            line(cu, pts, max(.0016, r * .085), max(.0014, r * .07))
        for j in range(max(5, int(L * r * density))):                           # the small branches
            if head: p = cen + Vector([rnd.uniform(-.6, .6) * r for _ in range(3)])
            else: p = a + ax * rnd.uniform(0, L) + (u * rnd.uniform(-.5, .5) + v * rnd.uniform(-.5, .5) * flat) * r
            d = (u * rnd.uniform(-1, 1) + v * rnd.uniform(-1, 1) + ax * rnd.uniform(-1, 1)).normalized()
            pts = [p]
            for s in range(rnd.randint(6, 11)):
                d = (d + Vector([rnd.uniform(-.45, .45) for _ in range(3)])).normalized()
                q, d = steer(pts[-1] + d * r * rnd.uniform(.22, .42), d); pts.append(q)
            w = rnd.uniform(.0010, .0024) * (1.0 if r > .02 else .55)
            line(cus[j % 2 if rnd.random() < .7 else 0], pts, w, w * .4)
    root = bpy.data.objects.new('vessel-body', None); sc.collection.objects.link(root)
    for cu in cus:
        ob = bpy.data.objects.new(cu.name, cu); sc.collection.objects.link(ob); ob.parent = root
    return root


def ll(lat, lon, r=1.0):
    """a point on a unit globe (z up) from latitude and longitude in degrees"""
    la, lo = math.radians(lat), math.radians(lon)
    return Vector((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))) * r


class Globe:
    """g = rc.Globe(at, radius, image): the Earth from an equirectangular picture (NASA Blue Marble is public domain),
    with a thin blue air glow and a dark space shell so no sky shows. g.p(lat, lon, h=0) is a world point; g.pin(lat,
    lon) drops a marker; g.route([(lat, lon), ...]) draws a line along great circles and returns it with .grow(frame,
    amount 0..1) and .stops (how far along each waypoint is)."""
    def __init__(self, at=(0, 0, 0), radius=1.0, image=None, space=(0.004, 0.008, 0.03), glow=1.0, lit_side=0.3,
                 clouds=None, cloud_h=0.008, cloud_cut=0.45, air=1.6, air_h=1.035):
        self.at, self.R = Vector(at), radius
        bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=radius, location=self.at); g = bpy.context.object; g.name = 'globe'
        bpy.ops.object.shade_smooth(); self.obj = g
        m = bpy.data.materials.new('earth'); nt = _nt(m); b = nt.nodes.get('Principled BSDF'); b.inputs['Roughness'].default_value = 1.0
        if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.0      # no sun glare on the sea
        if image:
            tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.expanduser(image)); tx.extension = 'REPEAT'
            nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
            dk = nt.nodes.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; dk.inputs['Factor'].default_value = 1; dk.inputs['B'].default_value = (lit_side, lit_side, lit_side, 1)
            nt.links.new(tx.outputs['Color'], dk.inputs['A']); nt.links.new(dk.outputs['Result'], b.inputs['Base Color'])
            b.inputs['Emission Strength'].default_value = glow; nt.links.new(tx.outputs['Color'], b.inputs['Emission Color'])   # the night side still reads
        g.data.materials.append(m)
        # where does longitude 0 sit on this mesh? read it from the UVs, so pins and routes always land on the picture
        uv = g.data.uv_layers.active.data; best = None
        for lp in g.data.loops:
            v = g.data.vertices[lp.vertex_index].co; u = uv[lp.index].uv
            if abs(v.z) < radius * 0.03 and 0.2 < u.x < 0.8:
                best = (math.atan2(v.y, v.x), u.x); break
        self.lon0 = best[0] - (best[1] - 0.5) * 2 * math.pi if best else 0.0
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=radius * air_h, location=self.at); a = bpy.context.object; a.name = 'air'
        bpy.ops.object.shade_smooth(); a.data.materials.append(xray_material('air', (0.25, 0.55, 1.0), air)); a.visible_shadow = False
        if clouds:                                        # a white cloud shell, its picture used as see-through
            bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=radius * (1 + cloud_h), location=self.at); c = bpy.context.object
            c.name = 'clouds'; bpy.ops.object.shade_smooth(); c.rotation_euler = g.rotation_euler; c.visible_shadow = False
            cm = bpy.data.materials.new('clouds'); cn = _nt(cm); cb = cn.nodes.get('Principled BSDF'); cb.inputs['Roughness'].default_value = 1.0
            cb.inputs['Base Color'].default_value = (1, 1, 1, 1)
            if 'Specular IOR Level' in cb.inputs: cb.inputs['Specular IOR Level'].default_value = 0.0
            ct = cn.nodes.new('ShaderNodeTexImage'); ct.image = bpy.data.images.load(os.path.expanduser(clouds)); ct.image.colorspace_settings.name = 'Non-Color'
            cr = cn.nodes.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = cloud_cut; cr.inputs['To Max'].default_value = 0.85
            cn.links.new(ct.outputs['Color'], cr.inputs['Value']); cn.links.new(cr.outputs['Result'], cb.inputs['Alpha'])
            cb.inputs['Emission Color'].default_value = (1, 1, 1, 1); cb.inputs['Emission Strength'].default_value = glow * 0.5
            if hasattr(cm, 'surface_render_method'): cm.surface_render_method = 'BLENDED'
            c.data.materials.append(cm); self.clouds = c
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=radius * 14, location=self.at); s = bpy.context.object; s.name = 'space'
        s.data.materials.append(mat('space', (0, 0, 0), rough=1, emit=space, emit_strength=1.0)); s.visible_shadow = False
        for p in s.data.polygons: p.flip()

    def p(self, lat, lon, h=0.0):
        la, lo = math.radians(lat), math.radians(lon) + self.lon0
        return self.at + Vector((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))) * (self.R * (1 + h))

    def pin(self, lat, lon, size=0.012, col=(1, 1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=self.R * size, location=self.p(lat, lon, 0.006)); o = bpy.context.object
        o.data.materials.append(mat('pin%s' % (col,), col, emit=col, emit_strength=4.0)); bpy.ops.object.shade_smooth(); o.name = 'pin'; return o

    def route(self, stops, width=0.005, h=0.006, col=(1.0, 0.03, 0.03), glow=3.0, name='route'):
        pts, marks, total = [], [0.0], 0.0
        for (a, b) in zip(stops, stops[1:]):
            A, B = ll(*a), ll(*b); ang = A.angle(B); n = max(2, int(math.degrees(ang) / 1.5))
            for i in range(n + (1 if b is stops[-1] else 0)):
                t = i / n; pts.append(((A * math.sin((1 - t) * ang) + B * math.sin(t * ang)) / math.sin(ang)).normalized())
            total += ang; marks.append(total)
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = self.R * width; cu.bevel_resolution = 3; cu.use_fill_caps = True
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        rot = Matrix.Rotation(self.lon0, 3, 'Z')
        for q, d in zip(sp.points, pts): q.co = (*(self.at + (rot @ d) * self.R * (1 + h)), 1)
        ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(mat(name + '-m', col, emit=col, emit_strength=glow)); cu.bevel_factor_end = 0.0
        ob['stops'] = [m / total for m in marks]
        return ob


def grow(curve_obj, frame, amount):
    """how much of a route (or any curve) is drawn at this frame, 0 to 1"""
    curve_obj.data.bevel_factor_end = amount; curve_obj.data.keyframe_insert('bevel_factor_end', frame=frame)
    ad = curve_obj.data.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'


def hdri_world(path, strength=1.0, turn=0.0, height=1.7, ground=True, radius=80.0, sun=True, sun_energy=4.0):
    """A real place from a Poly Haven HDRI: the sky and walls as the background and reflections, plus a ground plane
    that shows the HDRI's own ground projected from the height it was shot at (so people stand on the real ground and
    cast shadows on it), and a sun lamp lined up with the brightest point of the HDRI. turn spins the place (degrees).
    Call after scene(..., floor=False). Returns (ground, sun)."""
    import numpy as np
    s = bpy.context.scene; w = s.world; nt = w.node_tree; N, L = nt.nodes, nt.links
    for n in list(N): N.remove(n)
    img = bpy.data.images.load(os.path.expanduser(path), check_existing=True)
    out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); bg.inputs[1].default_value = strength
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(turn))
    env = N.new('ShaderNodeTexEnvironment'); env.image = img
    L.new(tc.outputs['Generated'], mp.inputs[0]); L.new(mp.outputs[0], env.inputs[0]); L.new(env.outputs[0], bg.inputs[0]); L.new(bg.outputs[0], out.inputs[0])
    gnd = sl = None
    if ground:
        bpy.ops.mesh.primitive_circle_add(vertices=96, radius=radius, fill_type='NGON', location=(0, 0, 0)); gnd = bpy.context.object; gnd.name = 'hdri-ground'
        m = bpy.data.materials.new('hdri-ground'); gnd.data.materials.append(m)
        gn = _nt(m); G, GL = gn.nodes, gn.links; b = G.get('Principled BSDF'); b.inputs['Roughness'].default_value = 0.95
        geo = G.new('ShaderNodeNewGeometry')
        sub = G.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (0, 0, height)
        GL.new(geo.outputs['Position'], sub.inputs[0])
        rot = G.new('ShaderNodeVectorRotate'); rot.rotation_type = 'Z_AXIS'; rot.inputs['Angle'].default_value = math.radians(turn); rot.invert = False
        GL.new(sub.outputs[0], rot.inputs['Vector'])
        nrm = G.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; GL.new(rot.outputs[0], nrm.inputs[0])
        e2 = G.new('ShaderNodeTexEnvironment'); e2.image = img; GL.new(nrm.outputs[0], e2.inputs['Vector'])
        # the HDRI ground already holds the sun's light: show it mostly as emission, keep a little diffuse for shadows
        dim = G.new('ShaderNodeMixRGB'); dim.blend_type = 'MULTIPLY'; dim.inputs[0].default_value = 1.0; dim.inputs[2].default_value = (0.55, 0.55, 0.55, 1)
        GL.new(e2.outputs[0], dim.inputs[1]); GL.new(dim.outputs[0], b.inputs['Base Color'])
    if sun:
        px = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)[::8, ::8, :3].sum(axis=2)
        yy, xx = np.unravel_index(np.argmax(px), px.shape)
        u = xx / px.shape[1]; v = yy / px.shape[0]                                 # pixels start at the bottom row
        lon = (0.5 - u) * 2 * math.pi - math.radians(turn); lat = (v - 0.5) * math.pi
        d = Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))
        bpy.ops.object.light_add(type='SUN'); sl = bpy.context.object; sl.name = 'hdri-sun'
        sl.data.energy = sun_energy; sl.data.angle = math.radians(1.5); sl.data.color = (1.0, 0.96, 0.9)
        sl.rotation_mode = 'QUATERNION'; sl.rotation_quaternion = (-d).to_track_quat('-Z', 'Y')
        print('hdri sun dir', tuple(round(c, 2) for c in d))
    return gnd, sl
