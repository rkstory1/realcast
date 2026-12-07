# Lessons (built on 30 Nov 2026 with the demo, Why Knuckles Pop)

- A pose set late in the short made the arm drift from the first second (Bezier between far-apart keys). Every pose
  now holds the previous one until 8 frames before. Never insert hold keys with options={'NEEDED'}: Blender skips them.
- Captions placed in the 3D scene were hidden by a hand in front of the camera and blurred by depth of field. They are
  now a separate track rendered by Blender and laid on top with ffmpeg.
- Fading the whole skin to show a hand inside made the face flicker and glitch. Only the hand is swapped for a glass
  copy (mask modifiers keyed on and off).
- AgX turned the sky-blue stage grey. Khronos PBR Neutral keeps it bright and the skin natural.
- 48 render samples looked the same as 16 and took three times as long. Default is 16 (rc.scene and macro.daylight).
- MakeHuman casual suits 02, 04 and some female suits carry the MakeHuman logo; check every outfit in a still.
- Independent test (30 Nov 2026): a fresh agent with only this skill made "Why Fingers Wrinkle in Water" (its own
  topic, facts from Biology Letters 2013, Poly Haven table, bowls and a rubber duck, an x-ray hand with vessels and
  nerves). Half-size preview of 39 s: 20 minutes while another render ran on the same Mac. Labels placed near the frame
  edge got cut ("same" at the right edge): keep 3D labels inside the middle 80 % of the frame.

# Lessons from the second demo (1 Dec 2026, How a Splinter Comes Out)
- The first demo was one scene with a small move, and it looked simple next to the big channels. Their Shorts cut
  every 3 to 5 seconds between an outside view and a cut-away. `rc.shots` and `rc.Skin` were built for that.
- Parent an object to a rig before keying the rig's location, or the parent inverse is taken from a stale matrix and
  the object sits a few centimetres off.
- Particles copied from an animated object share its animation. Copy from a hidden template with no keys.
- A swelling made by moving vertices straight up looks like a cone. Use a spherical falloff.
- Read stills from a fresh folder each pass; old stills in the same folder end up in the new sheet.
- Close-up sets with few big meshes render at about 1 s a frame per worker, far faster than a full person.

# Lessons from the third demo (1 Dec 2026, How Far Your Blood Vessels Reach)
- Next to the original, our first splinter render looked low quality only because of colour: flat saturation and a
  swelling that never turned red on top (the red zone was a sphere, so the raised skin left it). Grade first, and
  measure falloffs flat, not in 3D.
- A close-up between two legs shows nothing. Work out what the lens sees at that distance (at 50 mm, 1.2 m away, a
  9:16 frame is only 0.5 m wide) before aiming at "the feet".
- One big ground plane cut through a set 400 m away. Put far sets above or below the ground too, not only to the side.
- A coloured shirt on the MakeHuman casual suit paints the whole outfit. Leave the outfit's own texture.
- Random-walk branches clamped to a cylinder make boxes. Steer them back in and draw them as NURBS.
- A text edit that cuts from "the first match" can cut inside a longer line. Run the build and read the error before
  trusting new stills: a failed build leaves the old scene.blend, and the stills look like nothing changed.

# Lessons from the macro tests (5 Dec 2026, stitches on a forearm)
- Cycles looked almost the same as Eevee on our scenes and was 5 to 10 times slower. Realism came from the skin, the
  scale and the story colours, not the renderer.
- The first "realistic" try guessed the big channels were dark and moody (low warm light, shallow focus). They are
  bright: daylight, sky-blue stage, bold story colours. Study the reference frame by frame before choosing a look.
- Particle hair with `use_advanced_hair` takes its length from the velocity factors, not `hair_length`. At real scale
  `normal_factor` must be about 0.001; at 0.3 each hair was a metre long and streaked the whole frame, sky included.
- Turn motion blur off for moving macro cameras: at a few centimetres away a slow push smears everything.
- A thread that runs under the skin must go deeper than it is thick, or it pokes out as little hooks.
- No free human-skin macro texture exists on ambientCG or Poly Haven. The procedural skin in macro.py (pores, crease
  net, blotches, speckles) is enough at Short size. Human Materials 1 (CC0, Sketchfab) needs a sign-in.
- Rahat's check after the first macro example: too much hair, and it did not look real (16,000 dark 3.5 mm hairs
  made a fur fringe on the limb's edges). The reference has almost no visible hair up close; its skin reads through a
  fine sandy grain. Defaults are now 2,500 fine, short, light hairs, a grain bump and follicle dots.
- Eevee's sun shadow is limited to `shadow_maximum_resolution` (1 mm by default), so threads 1 mm above the skin cast no
  shadow. Set it to 0.00002 at macro scale, and dim the sky's light so the shadows read.

# Lessons from the blood vessels v2 (6 Dec 2026, a remake of the third demo)
- Next to the original, our first vessel body read as a thick wire cage: vessels grown from bone lines fill the limb
  like a tube. Vessels that run along the skin (a walk a few mm under the posed body mesh) show the outline of the
  body, and the eye reads it as a person. `vessels.Net` does that; 3,000 to 4,000 vessels, 1 to 1.5 mm thick, is
  see-through at full body. 8,000 read as a solid red suit.
- Read the body with its clothes cut-outs and subdivision off (`MASK` modifiers named `Delete.*`), or the net has holes
  where the shirt and shoes were.
- Build the net from a pose with open, spread hands (an extra pose key before frame 1), or the fingers merge into a
  mitten. Even then, film the hand from in front and to the side, not from above.
- A camera above a globe and looking ahead sees mostly space: at 0.3 radius up, the horizon is 40 degrees below level.
  Look down at the tip (about 60 degrees) and key the camera's roll so the line points up the frame (`vs.ride`); a
  Track To camera rolls with the world's up and the line runs sideways.
- Fast globe moves smear with the scene's motion blur. Key `render.motion_blur_shutter` down for those shots only.
- The project's `bl` runner pointed at an old dev copy of the engine (`_tools/realcast-dev`). New engine files were
  "not found" until it pointed at `~/.claude/skills/realcast/blender`.

# Lessons from the armour short (6 Dec 2026, "Could a Knight's Armor Stop a Bullet?")
- A breastplate made from the body's own skin (pushed out and thickened) keeps the chest and nipples: it reads as a
  silver t-shirt. Measure the torso's width and depth per height, then build a smooth superellipse shell with a centre
  ridge, a neckline and armholes (`armor.cuirass`). Bone-parent it; plate does not bend.
- Steel in front of a flat blue sky looks like white plastic. A real HDRI place gives the mirror something to show,
  and roughness about 0.13 makes it read as polished armour. Project the HDRI onto the ground plane from the height it
  was shot at, so people stand on its own ground and cast shadows (`rc.hdri_world`).
- On a 9:16 frame the 36 mm sensor is the height, so a 50 mm lens sees only about 20 cm across at 45 cm. Check the
  scale on a still before trusting distances; our first proof-test shots were twice too close.
- Mirror steel makes a dent look like a hole. Keep dents small (2 cm wide, 3 mm deep) and ring them with a glow.
- A plate on a stand must be the breastplate alone, or the camera behind it sees the backplate instead of the hole.
- `Person.world()` reads `matrix_world`: update the view layer after placing the person, or it reads the origin.

# Lessons from the toenail short (6 Dec 2026, "Could Everyone's Toenails Build an Island?")
- Eevee glass and water made with transmission render as nothing when the camera looks through two walls. Use a
  little alpha (glass about 0.1, water about 0.3, tinted blue) and black bars on every edge so the tank reads (`nl.tank`).
- `primitive_cube_add(location=...)` then `transform_apply(scale=True)` can leave the vertices in world space in some
  calls: a box keyed at `location` then sat twice as far away (x=600, not 300). Recentre the mesh by its own vertices
  before keying scale, and check with the world bounding box on the saved scene.
- `./bl script.py` runs Blender with no file. To inspect scene.blend run Blender with the file:
  `"$(cat ~/.realcast/blender)" -b scene.blend -P tests/dbg.py`.
- Making materials before `rc.Person` fails ("StructRNA Material removed"): MPFB purges orphan materials. Make them after.
- Pose keys far apart drift: give every neutral pose the full REST (spine, neck, head, fingers), and key 'turn' or
  'loc' changes as a pair one frame apart, or he spins slowly across a whole part.
- Labels for a top-down camera need their own up axis (`up=(0, 1, 0)`) or they read mirrored; and set visible_shadow
  off, or 3 m letters throw shadows over the set.
- sfx.py cues are spoken words: 'N:start' is not a word. Use each part's first word.

# Lessons from the blank round short (7 Dec 2026, "Could You Tell If You Fired the Blank?")
- A person holding a long prop needs both hands on it. Do not guess arm angles: grid search upperarm and lowerarm
  angles so the wrist tails land on the grip and the forend (`examples/blank-round/aim.py`), save them to aim.json,
  and render front, side and back views before building shots. Keep the prop axis close to the body (about 10 cm in)
  and the butt at shoulder height, or the far hand cannot reach.
- `Person.world(bone)` gives the REST position, not the posed one. For a hand position after a pose, update the view
  layer and read the pose bone (`arm.pose.bones['wrist.R'].tail`, through `matrix_world`).
- Five copies of one downloaded model: import it once, move it to its own collection, and use empties with
  `instance_type='COLLECTION'`. Parent each empty to the wrist keeping `matrix_world`, so the recoil pose moves it.
- A shot that shows a person being shot is out. Show the shooters from behind, the cartridges, the bench test and the
  shoulder; the story still reads.

# Lessons from the blood test short (7 Dec 2026, "Why Your Arm Bruises After a Blood Test")
- MPFB outfit `male_casualsuit04` is the short-sleeve tee (the others cover the inner elbow). `shirt=` recolours the
  whole suit, jeans included: pick one colour that works for both (navy).
- An arm held straight out, palm up, is not guessable from bone names. Grid search upperarm and lowerarm angles and
  score where the hand and the inner elbow face (`examples/blood-test-bruise/armsearch.py`). The palm turn is the
  lowerarm's Y angle (about -70).
- `rc.show` on an empty does not hide its children: loop over `obj.children_recursive` when showing a built prop.
- `rc.mat(name)` returns the existing material, and every `rc.arrow` uses 'arrow'. Give two arrows of different
  colours their own glow materials, or recolouring one turns all of them green.
- A needle inside an opaque vein vanishes. Make the vein a little see-through (alpha about 0.6).
- Emissive labels next to glossy skin smear in its reflection, and DOF blurs them on macro shots. Set the labels'
  `visible_glossy = False` and use no fstop on the limb shots.
- A bruise on `mc.Limb` is easiest inside its skin material: a noise-wobbled radial falloff times an 'amount' value,
  mixed by multiply with an RGB node, both keyed on the words (purple, green, yellow, then fade).
- Keep the puncture tiny on a macro limb (cut_len about 1 mm): the default cut reads as an odd nub.

# Render speed test (7 Dec 2026, on 009)
- Time one frame inside one Blender session after a warm-up render (`tests/bench.py` idea): separate `blender -b`
  runs are noisy because shader compiling lands in the first frames.
- Per frame at 1080x1920: person 2.5 / 1.6 / 1.3 s, skin cut-away 3.5 / 2.3 / 1.7 s, macro limb 6.9 / 4.1 / 3.0 s at
  32 / 16 / 12 samples. 16 samples matched 32 by eye at 1:1 and in frame-to-frame shimmer (PSNR 40.7 vs 40.9 dB).
- 1, 2 and 3 workers rendered 36 frames in 124, 120 and 126 s: the GPU is the limit, so use one worker.
- Raytracing resolution 1 (full) was slower and no better than the default 2.

# Lessons from the jaw bone short (8 Dec 2026, "Why Your Jawbone Disappears After You Lose a Tooth")
- A cross-section that shrinks: build the outline as points, extrude it into a slab, and give the slab one shape
  key built from the same outline at the smaller size. Key the panels on its cut face (spongy bone, gum) the same
  way, so everything shrinks together on one word (`examples/jaw-bone/build.py`, `slab` and `shrink`).
- Draw a socket, new bone or a filling as thin panels just in front of the cut face (y a hair below 0); a boolean
  hole is slower and shimmers.
- Grains poured with keyed scale: if a later key sets scale again (a shrink on a later word), the earlier pour key
  can be undone. Keep every scale key of one object in one function and check the last key's frame.
- A Poly Haven statue (bull_head is bronze) reads as a real animal once every material is swapped for one matte
  brown hide (roughness about 0.7, no metal).
- Sets far apart on one axis still show up in the far background of a long lens. Put each set on its own axis
  (x 20, x -20, x 40) and check a still of each shot for a far object.
- Labels near the frame edge on a pushing camera end up cut. Put them above the subject's centre, not to the side.
- Clear out/stills before `./bl stills`, or old stills land in the new sheets.
- yt-dlp may not be installed: read the reference page in Chrome for the title and the idea; never copy its shots.
