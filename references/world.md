# The engine (blender/rc.py)

Everything is Python that runs inside Blender. A short's `build.py` starts like the demo:
```python
import rc
S = rc.Story('timeline.json'); F = S.f          # F('3:bubble') = the frame where part 3 says "bubble"
rc.scene(S, look='sky')                          # Eevee, 9:16, sky-blue stage that fades into the floor, glow, lens
rc.lights(key_dir=(-40, 45), key_energy=4.0)     # warm soft key, cool rim, big soft fill
```
Cue strings: `'3:pop'`, `'3:pop#2'` (second "pop"), `'3:pop+0.4'` (0.4 s later), `'3:start'`, `'3:end'`, or seconds.
A missing word raises an error that lists the words of that part.

## Looks
`look='sky'` (the classic bright sky-blue explainer stage), `'studio'` (light grey), `'night'` (deep blue), or a real
place: `rc.scene(S, hdri=rc.polyhaven('hdris', 'hospital_room'))` after `./py fetch.py hdri hospital_room`.
Colour is Khronos PBR Neutral: saturated blue, natural skin. Do not switch to Standard (skin turns plastic).

## People (MPFB, MakeHuman CC0)
```python
man = rc.Person('man', at=(0, 0, 0), turn=0)            # presets: man, woman, old man, kid
doc = rc.Person('old man', at=(1.1, 0.5, 0), turn=-22, skin='old_african_male', hair='short02')
```
Any preset value can be overridden: gender, age (0 to 1), muscle, weight, height, skin (a folder in MPFB's skins),
hair, brows, outfit (MakeHuman clothes names), hair_colour. Outfits without printed logos: male_casualsuit01, 03, 05,
male_elegantsuit01, male_worksuit01, female_elegantsuit01, female_sportsuit01. Check a new outfit in a still: some
MakeHuman shirts carry the MakeHuman logo.

### Poses (degrees, keyed on frames; each new pose holds the old one until 8 frames before, then eases in)
```python
man.pose(1, rc.merge('relaxed', 'hands up R', rc.fingers('R', .25)))
man.pose(F('1:pop'), rc.merge(rc.fingers('R', .95), {'finger2-1.R': (95, 0, 0)}))
```
Measured on the MPFB 'default' rig (rest is an A-pose):
- `upperarm01.L` Z negative lowers the left arm, `upperarm01.R` Z positive lowers the right; X negative lifts it forward.
- `lowerarm01.*` X positive bends the elbow (forearm comes forward and up).
- `neck01` and `head` X positive nod down, Y turns the head.
- Fingers `fingerN-1..3` X positive curl (1 = fist). `metacarpalK` belongs to finger K+1 (there is no metacarpal for
  the thumb). `rc.fingers(side, curl)` does the whole hand.
Named poses in `rc.POSES`: relaxed, look down, look up, head left, head right, hands up R, hands up L, hands front,
shrug. Add to it rather than writing raw numbers in every short.

### Faces (52 ARKit face shapes)
`man.face(frame, {'browInnerUp': .8, 'jawOpen': .35, 'eyeWideLeft': .6, 'eyeWideRight': .6})`; any unit not named
goes back to 0. Useful sets: surprise (browInnerUp, eyeWide*, jawOpen .3), wince (eyeSquint*, mouthPress*), smile
(mouthSmile*, cheekSquint*), worry (browInnerUp, mouthFrown*). `man.talk(S, part)` moves the jaw on every word of a
part (for a person who speaks a line).

## Looking inside: x-ray
```python
rc.xray_hand(man, 'R', start_frame, end_frame)   # that hand becomes glowing glass; the rest of him stays real
```
Then build the inside from the bones' real positions at that moment (the demo's `P(bone)`), so it lines up with the
glass: `rc.capsule(a, b, radius, rc.mat('bone', ...))` for bones, spheres for joints and bubbles, all keyed with
`rc.show(obj, frame, on)` and scale keys. Take positions from the evaluated rig (`R.evaluated_get(depsgraph)`) after
`scene.frame_set(frame)`, and keep the hand still while the inside is shown.

## Objects and labels
- Real objects: `./py fetch.py search chair`, `./py fetch.py model WoodenTable_01`, then `rc.model('WoodenTable_01',
  at=(x, y, z), turn=30)`. Real size in metres.
- Materials: `rc.mat(name, colour, rough, metal, emit, emit_strength, alpha, sss)`.
- Glowing 3D labels and counters: the demo's `label()` (Blender text with a little depth, faces the camera, pops in).
  Keep them to two or three words; the captions carry the sentence.
- `rc.fade(material, in_frame, out_frame)` fades any material in and out.
- `rc.follow(obj, person, 'wrist.R')` parents a prop to a hand so it moves with it.

## Camera
`rc.camera(S, keys, dof=True)`: keys are `(cue, position, target, lens)`. Bezier ease between keys and a slow drift.
- One key every 1 to 3 seconds, on a word. Push in to explain, pull back to resolve, glide sideways to a new subject.
- Close-ups of a hand: 0.2 to 0.45 m away at 50 mm. A face: 0.6 to 0.9 m. A person head to knee: 1.2 to 1.6 m at 38 to
  45 mm. Keep the subject in the upper two thirds: the captions take the lower quarter.
- Focus: deep focus (f/8 to f/11) when the inside detail matters, f/2.8 to f/4 for a person against the sky. Key
  `cam.data.dof.aperture_fstop` like the demo.

## Shots with cuts (rc.shots)
One continuous camera (`rc.camera`) suits a Short that stays in one place. A Short that goes from the outside to the
inside and back needs cuts, one about every 3 to 5 seconds (references/format.md):
```python
plan = [
  (0,        [(0, pos, look), ('1:usually', pos2, look2)],            {'lens': 60, 'fstop': 4, 'clip': 0.02}),
  ('2:start-0.12', [('2:start-0.12', FRONT, LOOKF), ('2:tweezers', FRONT_IN, LOOKF)], {'lens': 50, 'fstop': 5.6}),
  ('2:tweezers-0.15', [...], {...}),
]
rc.shots(S, plan)        # one camera per shot, bound to timeline markers; the cut lands just before the word
```
Each shot has its own keys (it moves a little inside the shot), lens and focus. Cut 0.1 to 0.15 s before the first
word of the new idea. Sets can sit far apart in the same scene (the demo's finger is 30 m from the skin block), so one
build.py holds the whole Short.

## Cut-away skin (rc.Skin) and things that happen in it
```python
sk = rc.Skin(thick=0.21)                  # a block of skin: surface with fine hairs, layers, fat, vessels on the cut face
sk.section(F(cue), True)                  # True: cut face open to the camera; False: closed, for shots from above
sk.redden(frame, 0..1)                    # the skin around the middle turns red
sk.swell(frame, height)                   # the surface rises into a bump (negative = a small dent)
sp = rc.splinter(at, length, r, tilt)     # origin at its top end
tw = rc.tweezers(at, length, gap); rc.pinch(tw, frame, 0..1)
pus = rc.particles(centre, n, start, spread_frames, end, box=..., size=..., col=..., glow=...)   # they appear one by one and drift
ar = rc.arrow(at, to); rc.pop(ar, frame_in, frame_out); rc.pulse(ar, start, end, towards)       # a force
rc.vignette(0.3)                          # darker corners, like the big channels
```
`examples/splinter/build.py` is the worked example: 2 sets, 5 shots, a finger with tweezers, the lodged splinter,
swelling on "swell", pus on "pus", arrows on "pressure", the splinter rising on "push". Other cut-aways (a tooth, a
pipe in a wall, a battery) follow the same idea: a block with a cut face, layers by depth, parts that move on words.
Key every change twice: once just before it starts (the old value) and once where it ends.

## Colour (rc.grade)
`rc.grade(1.3)` after `rc.scene()` sets how rich the colours are (1.0 is plain Blender, 1.12 the default, 1.3 the
punchy look of the big explainer channels). Check a still after: skin must stay skin, not orange. The first splinter
render looked washed out next to the original until this went from 1.0 to 1.3 and the swelling got its own red.

## The whole body's vessels, the Earth, a route (rc.vessel_body, rc.Globe)
```python
man = rc.Person('man', at=(-0.4, 0, 0)); man.pose(1, 'relaxed')
ves = rc.vessel_body(man)                 # a body-shaped net of vessels, built from his bones as posed at frame 1
ves.location = (0.84, 0, 0); ves.keyframe_insert('location', frame=F('1:body'))   # it steps out of him
earth = rc.Globe((400, 0, 300), 1.0, '~/.realcast/assets/earth/earth16k-july.jpg')   # far from the other sets
line = earth.route([(40.7, -74.0), (36.1, -112.1), (35.7, 139.7)])                  # (lat, lon) stops, great circles
rc.grow(line, F('4:new'), 0.0); rc.grow(line, F('4:canyon'), line['stops'][1])     # drawn up to stop 1 on "canyon"
pin = earth.pin(40.7, -74.0); rc.pop(pin, F('4:new'))
cam = earth.p(30, -80, 0.75)              # a point 0.75 radius above lat 30, lon -80 (for camera keys)
```
The Earth picture is NASA Blue Marble (public domain): download the 21600 px file from science.nasa.gov and scale it
to 16384 px. For clouds, `fetch.py clouds x` gets an 8k cloud map (Solar System Scope, CC BY 4.0, so credit it in
the description) for `rc.Globe(..., clouds=path, cloud_cut=0.45)`; a lower `cloud_cut` shows more cloud. For a
bright daylight Earth use `lit_side=0.85, glow=0.42, air=0.9, air_h=1.022`. The globe lights itself a little so the night side still reads, and has no sun glare on the sea.
`examples/blood-vessels/build.py` is the worked example: 3 sets (a man on a field, the field from the sky, the Earth)
and 10 shots. From one place only about 140 degrees of the globe show, so a long route needs a camera that travels
with the line.

## A real place, armour and weapons (rc.hdri_world, armor.py)
```python
rc.scene(S, floor=False)
rc.hdri_world('~/.realcast/assets/hdris/teutonic_castle_moat/teutonic_castle_moat_4k.hdr')   # sky, walls, ground, sun
import armor as ar
plate = ar.cuirass(man)                     # mirror-steel breastplate and backplate, rides spine03
bp = ar.cuirass(man, 'bp', half=True); stand_plate = ar.freeze(bp); ar.stand((7, 3, 0), stand_plate)
mail = ar.MailPatch((-6, 4, 1.25), w=0.3, h=0.28); mail.spread(f0, f1, (0.012, 0.004))   # real rings in macro
pistol = ar.early_pistol()                  # muzzle at its origin, +X; parent it to wrist.R (bone parent)
ar.flash(muzzle, direction, frame); ar.fly(ball, [(frame, point), ...])
ar.dent(stand_plate, p, f0, f1); ar.mark(p, normal, frame); ar.ripple(plate, p, f0, f1); ar.sparks(p, frame)
```
A forward-pointing right arm on the MPFB rig is `{'upperarm01.R': (60, 0, 40), 'lowerarm01.R': (5, 0, 0)}` (found by a
search over angles; positive X brings the arm forward). A person can move between sets with `pose(frame, {'loc': ..., 'turn': ...})`.

## Big numbers at real scale (nails.py)
```python
import nails as nl
KER = nl.keratin(); c = nl.clipping('c', KER, big=True)          # one clipping, convex side +Y, about 15 mm
coll = nl.variants(KER, n=6); nl.scatter(plane, coll, density=2600, scale=1.0)   # thousands, by geometry nodes
glass, frame = nl.tank(at, 0.30, 0.18, 0.32)                     # see-through glass with black edges
objs, lo, hi = nl.olympic_pool((300, 0, 0)); nl.deck('deck', x0, x1, y0, y1, holes, nl.concrete())
pts = nl.manhattan(scale=0.001); nl.outline('mh', pts, at, 0.4, GOLD); nl.polygon('isle', pts, at, PILE)
nl.label('2 POOLS', p, 1.2, m, f0, f1, 'lab-pools', up=(0, 1, 0))   # glowing text, pops in and out
root, hinge, lever = nl.clipper(); nl.snap(hinge, lever, frame)   # jaws at the origin, +X
```
Put each set far from the others on the same HDRI ground (the HDRI ground disc is about 80 m across, so a set of 50 m
pools goes at x=300 on its own deck). A pile that grows is a box whose mesh runs from z=0 to 2 with its origin at the
floor, keyed on scale z.

## Captions
Added after the render by `blender/captions.py` (render.sh does it): 1 to 2 words at a time, white with a black
outline, never split across a comma or full stop. They are never blurred by focus and never hidden behind a hand.

## Speed
Eevee with 16 samples (the default), raytracing on: about 1.5 s (a person) to 4 s (a macro limb) a frame at 1080x1920
on an M2 Pro Mac mini, one worker. Measured on 009 (7 Dec 2026): 32 samples cost 70% more time for SSIM 0.996+ and the
same frame-to-frame shimmer; 2 or 3 workers were no faster than one, because Eevee already fills the GPU. Older note: Measured on the demo (39 s, 1158 frames): full size with two workers 35 minutes, the half-size
preview (`render.sh 50`) about 15 minutes. Stills first,
always: never start a full render before the sheets look right.
