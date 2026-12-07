---
name: realcast
description: Make realistic 3D explainer Shorts (real-looking people on a clean sky-blue stage, one smooth camera, see-through x-ray views inside the body or an object, small glowing labels, one caption chunk at a time), from a topic to a finished 1080x1920 MP4, rendered in real Blender on the user's own computer in minutes, not overnight. No AI video or image generator: Claude builds every scene with Python in Blender, with free open-source people (MPFB / MakeHuman, 52 ARKit face shapes) and free CC0 assets from Poly Haven. Guides the user step by step and waits for their OK at every gate - install, a researched topic with titles and the hook, a fact-checked script in the "If you..." explainer formula, the voice (ElevenLabs or their own), the look as stills, every shot timed to a spoken word, sound, the render, captions and upload copy. Use it whenever the user asks for a realcast short, realistic 3D animated Shorts, "3D explainer shorts", "what happens inside your body" Shorts, "Claude + Blender shorts", 3D anatomy or science Shorts, or Shorts in the style of the big realistic 3D explainer channels.
---

# realcast: realistic 3D explainer Shorts, from a topic to upload

realcast turns one surprising true fact into a 30 to 60 second vertical Short: a realistic person on a clean sky-blue
stage, a camera that never cuts and glides in close, the skin turning to glowing glass so you see the bones and joints
inside, real objects at real size, short glowing labels, and a caption on every spoken word. Every frame is rendered
by Blender (Eevee) from Python that Claude writes, on the user's own computer, so a 40 second Short renders in about
35 minutes at full size on an M2 Pro Mac mini (a half-size preview in about 15), it can be changed by editing one line, and every Short gets its own scene.

Who does what: **you (Claude) run the whole pipeline; the user decides.** Never skip a gate. At each gate show the
result, ask one clear question, and wait. The user can say "do it all" to merge gates; respect that, but still stop
before anything that costs money (voice credits) unless they already said yes to the cost.

Talk to the user in plain, friendly language. Many users have never used Blender or a terminal: say what you are about
to install or run, in one or two sentences, before you do it. They never need to open Blender themselves.

## The order

```
0. Setup     install once (Blender, people, packs), prove a frame renders    gate: user OKs the install
1. Pitch     a topic, 3 titles, the first line                               gate: user picks
2. Script    facts checked, the explainer formula, 90 to 160 words           gate: user approves the script
3. Voice     ElevenLabs or own audio, word timings                           gate: user picks the route and the cost
4. Look      the first 3 beats as stills                                      gate: user OKs the look
5. Shots     every action on a spoken word, stills after each pass
6. Sound     music under the voice, effects on the same words                 gate: user provides or OKs the music
7. Render    1080x1920 MP4 with captions, phone copy
8. Package   titles, description, hashtags, pinned comment                    gate: user uploads it themselves
```

Paths: `SKILL` = this skill's folder. Shorts live in `$REALCAST_HOME` (default `~/realcast-videos`), one folder each,
`NNN-short-name`. Run commands from the short's folder. `./py` is the skill's Python, `./bl` runs Blender for this short.

---

## Step 0. Setup (first time on a computer)

1. `bash SKILL/scripts/setup.sh check` and show the user the list.
2. If anything is missing, say what will be installed and why, then ask "Shall I install these?" and wait:
   - **Blender** (free, blender.org, about 350 MB): the 3D program that renders every frame. Downloaded from
     download.blender.org and checked against its published checksum.
   - **MPFB** (free, extensions.blender.org): makes realistic people inside Blender, with bones and face shapes.
   - **MakeHuman packs** (CC0, about 500 MB): bodies, skins, eyes, hair, clothes and the 52 ARKit face shapes.
   - **ffmpeg** and **Python** with faster-whisper (finds the time of every spoken word, free and offline).
   Then `bash SKILL/scripts/setup.sh install`. On a Mac without Homebrew the script prints the official command; it
   needs the user's password, so the user runs it in their own terminal.
3. Prove it: `bash SKILL/scripts/setup.sh demo` builds the demo (Why Knuckles Pop, 39 s, on an estimated timing, no
   voice needed) and two contact sheets. Show `~/realcast-videos/000-demo/out/stills/sheet-01.jpg`.
4. If something fails: `bash SKILL/scripts/setup.sh doctor` renders one frame with one person and says what broke.

Works in Claude Code (terminal, desktop app, IDE). It does **not** run in the claude.ai chat or the phone app: those
cannot install or run programs. Any paid Claude plan works; one Short is about one session of work. A Mac with Apple
Silicon or any PC with a recent GPU renders a 40 s Short in 10 to 20 minutes; an older laptop takes longer but works.

## Step 1. Pitch (gate)

Read `references/script.md`. In short:
1. `bash SKILL/scripts/setup.sh new 001-short-name`. Notes go in `brief.md`.
2. Find one surprising, true, visual fact about the body, the home, food, physics or an everyday object: something
   the viewer does or touches every day, where the inside view or the real number changes how they see it.
   `./py ytsearch.py "topic"` shows whether big channels told it recently; pick another angle if they did.
   **Never copy another channel's Short, script or shot list**, even "beat for beat but better". Own topic, own words.
3. Show the user: the fact in two lines, **3 titles** (searched for copies), and **the first line as it will be
   spoken**. Ask "Which topic and title?" Wait.

## Step 2. Script (gate)

The formula (measured on realistic 3D explainers with tens of millions of views; details in references/script.md):
- Line 1 speaks to the viewer: "If you ...", "When you ...", or a plain statement that sounds wrong. No intro.
- Then the inside view in one or two short sentences, the mechanism with one small real number, a second surprise
  (the myth, the person who tested it, the rule nobody knows), and one last line that lands.
- 90 to 160 words, about 2.8 to 3.2 words a second (calmer than cartoon Shorts), short sentences, numbers written as
  spoken, no outro and no "subscribe".
- Every fact checked at a primary source (paper, official body) and logged in brief.md. Soften what is uncertain
  ("scientists estimate"). Cut what cannot be confirmed.
Write `script.md` (`### NN Title` + one fenced block per part, a direction tag first), then `./py script2tts.py` and
`./py est-timeline.py` (an estimated timing, so scenes can be built before any voice exists). Show the script and ask
for the user's edits. YouTube wants a human pass on every script.

## Step 3. Voice (gate)

Say the cost first: `./py tts.py --estimate` (about 1 ElevenLabs credit per character; a Short is about 600 to 900).
- **A. ElevenLabs.** Voice in `project.json` `voice.voice_id`. Use the ElevenLabs connector if this Claude has one (one
  generation per part, text exactly from voice/voice-tts.json), or the API: the user runs `export
  ELEVENLABS_API_KEY=...` in their own terminal (never in chat, never in a file), then `./py tts.py`.
- **B. Own audio.** One file per part in voice/orig/, or one file of the whole script: `./py split-voice.py voice/full.mp3`.
Then:
```
bash pace.sh
cp voice/[0-9]*.mp3 voice/raw/ && ./py transcribe.py voice/raw/[0-9]*.mp3 && ./py align.py && ./py timeline.py
./bl build.py
```
Every cue now sits on the real spoken word: the scene re-times itself.

## Step 4 and 5. Look, then shots

Read `references/format.md` (what the biggest channels do, measured) and `references/world.md` (the engine: people,
poses, faces, x-ray, cut-away skin, particles, arrows, labels, assets, cameras, light) before writing a scene. The short is `build.py`: plain Python that builds the whole scene, with every action on a cue word
(`F('3:bubble')` is the frame where part 3 says "bubble"). The demo is the worked example: a hand that cracks on
"pop", the hand turning to glass on "inside", the joint capsule on "capsule", the bubble on "suddenly", a countdown
on "twenty minutes", a second person on "doctor", a prize on "prize". Study it, then replace it with the topic's own.
- **Cameras:** a Short with an outside and an inside is 5 to 8 shots that cut on words (`rc.shots`), one every 3 to
  5 seconds, each drifting or pushing in. A Short that stays in one place uses one continuous `rc.camera`. The second
  worked example, `examples/splinter/build.py`, shows shots, a cut-away block of skin (`rc.Skin`), tweezers, glowing
  particles and pressure arrows, all on spoken words.
  The third, `examples/blood-vessels/build.py`, has three sets: a person, a football field from the sky and the Earth
  with a route. Its vessels are `blender/vessels.py`: `vs.Net(person)` is a fine net of trunks and capillaries that
  hug the skin, so the body, fingers and toes read; it drains into one line and grows back part by part on words.
  `rc.Globe(..., clouds=...)` is a daylight Earth with clouds, and `vs.chase` + `vs.ride` make a camera that rides
  the growing tip of a route with the line always pointing up the frame.
  The fourth, `examples/stitches-macro/build.py`, is the **surface-macro look** (`blender/macro.py`, read
  `references/macro.md`): a real-scale tanned forearm against the sky, a needle sewing a running stitch that closes
  the cut, swelling, a yellow layer, collagen, red-orange new tissue, the thread coming out and a scar, on one set
  with seven shots. Use it when the story happens on the skin; use `rc.Skin` when it happens under it.
  The fifth, `examples/armor-bullets/build.py`, is a **real place** (`rc.hdri_world`: a Poly Haven HDRI as sky,
  walls, reflections and the ground people stand on, with a sun lamp lined up to it) and **armour and weapons**
  (`blender/armor.py`): a mirror-steel breastplate shaped to the person, a breastplate on a stand, a macro patch of
  real interlinked mail rings, a pistol held in the hand, muzzle flash and smoke, balls and bullets in slow motion,
  dents, a glowing proof mark, a hit spreading over the steel, sparks, and a bullet punching through.
  The sixth, `examples/toenail-island/build.py`, is a **what-if with real numbers** (`blender/nails.py`): one beach
  from an HDRI and four sets far apart on it (a man and a toenail clipper, a glass tank on a table, two drained
  Olympic pools on a deck that fill with a pile of clippings, and a 1:1000 sea with the Manhattan outline and an island
  that grows), thousands of clippings scattered by geometry nodes, counters, and a nail growing on the toe and finger.
  The seventh, `examples/blank-round/build.py`, is **people holding real props in a pose** (a Poly Haven rifle
  instanced five times and parented to the wrist, arm angles found by `aim.py`, a grid search that puts both hands
  on the rifle and writes `aim.json`): a firing squad in an open field seen from behind, a volley, a rack of twelve
  rifles, live and blank cartridges on a table, a bench test of a live round against a blank with recoil arrows,
  a gas puff and a slow bullet, a shoulder ring for the kick, and a wax bullet. The target is never shown.
  The eighth, `examples/blood-test-bruise/build.py`, mixes **all three looks in one Short**: a man in a tee with
  his arm held out palm up (angles from a grid search, `armsearch.py`), a syringe at the inner elbow, the arm bent on
  a cotton ball and then straight with a pad and a green arrow; a cut-away `rc.Skin` block with a see-through vein,
  a needle through the back wall, a tiny hole leaking blood until a clot seals it; and a macro `mc.Limb` with a
  bruise put into its skin material that turns purple, green and yellow on the words.
  The ninth, `examples/jaw-bone/build.py`, is a **cut-away diagram set**: a jaw ridge cross-section built as an
  extruded outline with one shape key (full to shrunk), a spongy-bone panel and a gum band on the cut face, a molar
  pulled out, a socket drawn as dark panels, 380 bone grains poured in, cyan bone cells, a titanium screw turning in
  and a crown landing; plus a Poly Haven bull head recoloured to living brown, and a rabbit leg bone with a titanium
  chamber that will not come out.
- **Colour:** `rc.grade(1.3)` gives the rich colour of the big channels. Check skin on a still after changing it.
- **Story colours are bold and mean one thing each** (white thread, pink swelling, yellow seal, red-orange new
  tissue). The look is bright daylight on the sky stage, never dark and moody.
- **Something new about every 1.5 seconds**, on its word: a pose, a face, a part turning to glass, a label, an object.
- **If a real one exists, download it** (`./py fetch.py search lamp`, then `fetch.py model ...`): Poly Haven is CC0.
  Build by hand only what no library has (the inside of a joint, a bubble, a glowing path).
- **Look gate:** build the first three beats, then `./bl stills 0.5 2.5 4.5`, show `out/stills/sheet-01.jpg`: "Is
  this the look?" Then build the rest.
Checks after every pass: `./bl stills $(seq 0.5 2.5 60)` and read every sheet at full size. Fix: a face or hand cut
by the frame edge, the subject under the caption zone (the lower quarter), an empty frame, inside parts not lined up
with the glass body, a person floating or sunk, a label covering a face.

## Step 6. Sound (gate)

Read `references/sound.md`. One calm, curious music track far under the voice, and small effects on the same words as
the action: a crack, a soft pop, a whoosh on a camera move, a tick for a timer. No audio ships with the skill; use
tracks the user has the rights to (YouTube Audio Library is free). `./py mix.py && ./py sfx.py` writes out/mix.wav.

## Step 7. Render

```
bash render.sh                 # 1080x1920: frames, captions, mix -> out/video.mp4
SAMPLES=8 bash render.sh 50    # a half-size, low-sample preview, about 6x faster
```
Run it in the background and tell the user how long (the 39 s demo: 35 minutes at full size, 15 at half size, on
an M2 Pro Mac mini). It is resumable: frames already on disk are skipped. Keep 16 samples and one worker: 32 samples took 70% longer
and looked the same, and more workers do not help because Eevee already fills the GPU. Then `./py flicker.py out/video.mp4` and stills every 2 s
from the final file, read once more. Phone copy: `ffmpeg -i out/video.mp4 -crf 26 -preset slow out/phone.mp4`.

## Step 8. Package (gate)

Fill `upload.md`: 3 titles (under 60 characters, the surprise, never the answer), a two-line description with 3
hashtags and the sources, a pinned comment that asks one easy question. The user watches the phone copy and uploads it
themselves. Settings: not made for kids; altered or synthetic content: yes (the people are 3D, and the voice may be AI).

---

## Rules that protect the channel

- YouTube does not pay for mass-produced or copied content. Every Short gets its own topic, script, scene and shots,
  and the user's own pass on the script. Never recreate another channel's Short, even "better".
- Facts first: a wrong number in a science Short is the fastest way to lose trust. Log every source in brief.md.
- No real person's likeness. Real people in a story (the doctor in the demo) are generic 3D people, named only by the
  voice.
- Nothing in the skill is sold. Blender (GPL), MPFB (GPL), MakeHuman assets (CC0) and Poly Haven (CC0) are free for
  commercial videos with no credit required; crediting them in the description is kind.

## Files

| File | Does |
|---|---|
| `blender/rc.py` | The engine: Story (cue words to frames), scene and look, Person (MPFB people, poses, ARKit faces, talk), xray_hand, capsule, Skin (cut-away block that swells and reddens), splinter, tweezers, particles, arrow, pulse, pop, shots (cuts on words), vignette, grade (colour), vessel_body, Globe with pins and routes, grow, labels via mat/show/fade, Poly Haven models and HDRIs, camera, lights |
| `blender/macro.py` | The surface-macro look: daylight, Limb (real-scale skin patch with a cut that opens, closes in pieces, swells, story colours, hair), riders on the skin, RunningStitch with needle, bridges, tissue, shrink |
| `blender/armor.py` | Armour and weapons: steel, cuirass (breastplate shaped to a person, half=True for a plate alone), freeze, stand, MailPatch (real rings, spread), arrow, lead_ball (flattens), spitzer, early_pistol, bench, fly, flash, dent, ripple, mark, sparks |
| `blender/nails.py` | What-if props at real scale: keratin, clipping (crescent nail), variants + scatter (thousands by geometry nodes), pile_material, box, tank (glass with a black frame), olympic_pool, deck (a floor with holes), concrete, table, sea, label (any up axis, no shadow), manhattan outline, clipper + snap, glow |
| `blender/vessels.py` | Net (a fine vessel net in a person's exact shape: trunks to every finger and toe, capillaries along the skin; drain, grow by part), along/drawn/tip for routes, chase + ride (a camera that rides a route's tip) |
| `blender/stills.py`, `blender/captions.py` | Half-size stills at given seconds; the caption track (Blender text, rendered once per caption) |
| `scripts/setup.sh` | check, install, new, demo, doctor |
| `scripts/render.sh` | Parallel resumable render, captions and mix to out/video.mp4 |
| `scripts/fetch.py` | Poly Haven search and download (CC0 models, HDRIs, textures) |
| `scripts/script2tts.py`, `est-timeline.py`, `tts.py`, `split-voice.py`, `pace.sh`, `transcribe.py`, `align.py`, `timeline.py` | Script to voice to word-timed `timeline.json` |
| `scripts/mix.py`, `sfx.py`, `gap.py`, `voiceband.py`, `srt.py`, `flicker.py`, `ytsearch.py`, `sheet.sh` | Sound, captions file, checks, research |
| `templates/project/` | A new Short: the demo's build.py, script.md, brief.md, project.json, upload.md |
| `examples/splinter/` | The second worked example: 2 sets, 5 shots, cut-away skin, particles, arrows |
| `examples/armor-bullets/` | The fifth worked example: one castle yard from an HDRI, 3 sets, 11 shots: a knight, a gunsmith, mail in macro, a proof test, a rifle bullet through the plate |
| `examples/toenail-island/` | The sixth worked example: one beach, 4 sets, 16 shots: a toe clipped, a clipping sinking in a tank, 82 billion clippings counted, two Olympic pools filling, a Manhattan-size island growing over 1,000 years |
| `examples/blank-round/` | The seventh worked example: one field, 4 sets, 16 shots: five riflemen with posed rifles, a volley, a rack of twelve, a glowing blank, a bench test of live vs blank recoil, a wax bullet |
| `examples/blood-test-bruise/` | The eighth worked example: 3 sets, 11 shots: a posed arm with a syringe and a cotton pad, a cut-away vein with a needle, a leaking hole and a clot, a macro bruise that changes colour |
| `examples/jaw-bone/` | The ninth worked example: 3 sets, 9 shots: a jaw cross-section that shrinks on a shape key, a tooth pulled, grains poured into the socket, bone cells, a titanium screw and crown, a cow, a rabbit bone with a stuck titanium chamber |
| `examples/blood-vessels/` | The third worked example: 3 sets, 11 shots, a vessel net that drains into a line, a football field, a daylight Earth and a chase along the route |
| `examples/stitches-macro/` | The fourth worked example: the surface-macro look, one set, 7 shots, sewing to scar |
| `references/` | format.md (the format, measured), macro.md (the surface-macro look), script.md (the formula), world.md (engine guide), sound.md, lessons.md |
