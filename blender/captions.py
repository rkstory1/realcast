"""captions.py: the caption track. Renders every caption group (1 to 3 words) as a transparent 1080x1920 PNG with
Blender's own text (white, bold, black outline, soft shadow, low centre) and writes out/cap/list.txt for ffmpeg's
concat demuxer, so render.sh lays them over the video in one pass. Captions sit after the render: focus blur, motion
blur and objects in front never touch them.
blender -b -P captions.py -- timeline.json out/cap [words_per=2] [font.ttf]"""
import bpy, json, os, sys, re
a = sys.argv[sys.argv.index('--') + 1:]
tl = json.load(open(a[0])); out = a[1]; per = int(a[2]) if len(a) > 2 else 2
font = a[3] if len(a) > 3 else None
os.makedirs(out, exist_ok=True)
W, H = 1080, 1920
# groups: at most `per` words, never across a sentence or comma break, never a lone short word at a group end
groups = []
for p in tl['parts']:
    cur = []
    for w in p['words']:
        cur.append(w)
        if len(cur) >= per or re.search(r'[.,!?;:]$', w['t']):
            groups.append(cur); cur = []
    if cur: groups.append(cur)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
s = bpy.context.scene
s.render.engine = 'BLENDER_EEVEE'; s.render.resolution_x, s.render.resolution_y = W, H; s.render.resolution_percentage = 100
s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'
s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
s.eevee.taa_render_samples = 16
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = H / 100; cam.location = (0, 0, 10)
fnt = None
for f in [font, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'caption.ttf'),
          '/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf', '/System/Library/Fonts/Supplemental/Arial Black.ttf',
          '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']:
    if f and os.path.exists(f): fnt = bpy.data.fonts.load(f); break
def m(name, col, a=1.0):
    mt = bpy.data.materials.new(name); nt = mt.node_tree if mt.node_tree else (setattr(mt, 'use_nodes', True) or mt.node_tree)
    for n in list(nt.nodes): nt.nodes.remove(n)
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1)
    if a < 1:
        t = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = a
        nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
        if hasattr(mt, 'surface_render_method'): mt.surface_render_method = 'BLENDED'
    else: nt.links.new(e.outputs[0], o.inputs[0])
    return mt
layers = []
for name, col, alpha, off, z, dx in (('shadow', (0, 0, 0), 0.45, 0.10, 0, 0.06), ('outline', (0, 0, 0), 1.0, 0.075, 1, 0), ('text', (1, 1, 1), 1.0, 0.0, 2, 0)):
    cu = bpy.data.curves.new(name, 'FONT'); cu.size = 1.25; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.offset = off
    if fnt: cu.font = fnt
    ob = bpy.data.objects.new(name, cu); s.collection.objects.link(ob); ob.data.materials.append(m(name, col, alpha))
    ob.location = (dx, -H / 100 * 0.27 - dx, z); layers.append(ob)
lines = []
for i, g in enumerate(groups):
    text = ' '.join(w['t'] for w in g).strip(' "')
    text = re.sub(r'[,.;:]+$', '', text)
    for ob in layers: ob.data.body = text
    # shrink long groups to fit 86% of the width
    bpy.context.view_layer.update()
    wid = max(layers[2].dimensions.x, 0.01)
    k = min(1.0, (W / 100 * 0.86) / wid)
    for ob in layers: ob.scale = (k, k, 1)
    s.render.filepath = os.path.join(out, f'c{i:03d}.png'); bpy.ops.render.render(write_still=True)
    nxt = groups[i + 1][0]['s'] if i + 1 < len(groups) else g[-1]['e'] + 0.6
    lines.append((g[0]['s'], min(nxt, g[-1]['e'] + 0.6), f'c{i:03d}.png'))
for ob in layers: ob.data.body = ''
s.render.filepath = os.path.join(out, 'blank.png'); bpy.ops.render.render(write_still=True)
# concat list: blank until the first word, each caption until the next one starts (or a short hold), blank between
t = 0.0; L = []
for a0, b0, f in lines:
    if a0 > t + 0.01: L.append(('blank.png', a0 - t))
    L.append((f, b0 - max(a0, t))); t = b0
L.append(('blank.png', max(tl['end'] - t, 0.1)))
with open(os.path.join(out, 'list.txt'), 'w') as fh:
    for f, d in L: fh.write(f"file '{f}'\nduration {d:.3f}\n")
    fh.write(f"file '{L[-1][0]}'\n")
print('captions', len(lines))
