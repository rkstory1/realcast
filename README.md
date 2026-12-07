# realcast

A free Claude Code skill that makes realistic 3D explainer Shorts in real Blender: real-looking people on a clean
sky-blue stage or in a real place, smooth cameras that cut on the spoken word, skin that turns to glowing glass so you
see the bones inside, polished steel, chain mail, a whole Earth from space, and captions on every word. From a topic to
a finished 1080x1920 MP4 on your own computer. No AI video generator, no paid course.

![demo](docs/demo.jpg)

## What it does
- Researches a topic and writes a fact-checked script in the proven "If you..." explainer formula (your topic, your words)
- Voice with ElevenLabs or your own recording, timed to the word with faster-whisper (free, offline)
- Builds the whole scene in Blender with Python: realistic people from MPFB (MakeHuman, CC0) with 52 face shapes, real
  CC0 objects and light from Poly Haven, x-ray views, labels, and every action on a spoken word
- Stills before any render, then a parallel, resumable Eevee render (the 39 s demo in 35 minutes on an M2 Pro Mac mini;
  a half-size preview in about 15)
- Captions, music and effects under the voice, upload copy

## Install
1. Install [Claude Code](https://claude.com/claude-code).
2. Put this folder in your skills folder:
   ```
   git clone https://github.com/rkstory1/realcast ~/.claude/skills/realcast
   ```
3. Open Claude Code and say: `Use the realcast skill to make a Short about <your topic>`.
   The first time, it checks your computer and installs Blender, the MPFB add-on, the free MakeHuman packs, ffmpeg
   and Python packages (it asks first).

Works on macOS (Apple Silicon or Intel) and Linux. Windows: use WSL.

## Licences
The skill: MIT. Blender and MPFB: GPL (free to use for any video). MakeHuman assets and Poly Haven assets: CC0, no
credit needed. Use only music you have the rights to.

## Worked examples

- `templates/project/` : Why Knuckles Pop. One place, one continuous camera, a hand that turns to glass.
- `examples/splinter/` : How a Splinter Comes Out. Two sets, five shots that cut on words, a cut-away block of skin
  that reddens and swells, tweezers, glowing particles and pressure arrows. Copy its `build.py` over a new project's
  to start from it. `references/format.md` holds what the biggest channels do, measured frame by frame.
- `examples/blood-vessels/` : How Far Your Blood Vessels Reach. Three sets, ten shots: a man on a football field with
  a body-shaped net of vessels beside him, the field from the sky, and the Earth with a line drawn around it on the
  spoken place names (`rc.vessel_body`, `rc.Globe`, `rc.grow`).
- `examples/stitches-macro/` : the macro look. A close shot of real-looking skin with fine hair, grain and follicles
  for stitches and wounds.
- `examples/armor-bullets/` : Could a Knight's Armor Stop a Bullet? A real castle yard from a Poly Haven HDRI
  (`rc.hdri_world`), a knight in a polished breastplate, a smith who fires a pistol at it, dents, a proof mark and a
  modern bullet punching through (`armor.py`).
- `examples/toenail-island/` : Could Everyone's Toenails Build an Island? One beach, a toenail clipper, a clipping
  sinking in a tank, 82 billion clippings counted, two Olympic pools filling and a Manhattan-size island growing (`nails.py`).
- `examples/blank-round/` : Could You Tell If You Fired the Blank? Five riflemen holding real rifles in a posed aim
  (`aim.py`), a volley, a glowing blank cartridge, a live round against a blank on a test bench, and a wax bullet.
- `examples/blood-test-bruise/` : Why Your Arm Bruises After a Blood Test. A posed arm with a syringe and a cotton
  pad, a cut-away vein with a needle and a leaking hole that a clot seals, and a macro bruise turning purple, green, yellow.
- `examples/jaw-bone/` : Why Your Jawbone Disappears After You Lose a Tooth. A jaw cut-away that shrinks, a tooth
  pulled, cow bone grains poured into the socket, bone cells, a titanium screw and crown, and the 1952 rabbit test.

## Shorts made with it

Every finished Short, full MP4s in the [showcase release](https://github.com/rkstory1/realcast/releases/tag/showcase).

| 001 Wrinkly fingers | 002 Splinter | 003 Blood vessels | 004 Stitches | 005 Blood vessels v2 | 006 Armor vs bullets | 007 Toenail island | 008 Blank round | 009 Blood test bruise | 010 Jaw bone |
|---|---|---|---|---|---|---|---|---|---|
| ![](docs/shorts/001.jpg) | ![](docs/shorts/002.jpg) | ![](docs/shorts/003.jpg) | ![](docs/shorts/004.jpg) | ![](docs/shorts/005.jpg) | ![](docs/shorts/006.jpg) | ![](docs/shorts/007.jpg) | ![](docs/shorts/008.jpg) | ![](docs/shorts/009.jpg) | ![](docs/shorts/010.jpg) |
| [39 s](https://github.com/rkstory1/realcast/releases/download/showcase/001-wrinkly-fingers.mp4) | [27 s](https://github.com/rkstory1/realcast/releases/download/showcase/002-splinter.mp4) | [33 s](https://github.com/rkstory1/realcast/releases/download/showcase/003-blood-vessels.mp4) | [31 s](https://github.com/rkstory1/realcast/releases/download/showcase/004-stitches.mp4) | [33 s](https://github.com/rkstory1/realcast/releases/download/showcase/005-blood-vessels-v2.mp4) | [38 s](https://github.com/rkstory1/realcast/releases/download/showcase/006-armor-bullets.mp4) | [43 s](https://github.com/rkstory1/realcast/releases/download/showcase/007-toenail-island.mp4) | [42 s](https://github.com/rkstory1/realcast/releases/download/showcase/008-blank-round.mp4) | [44 s](https://github.com/rkstory1/realcast/releases/download/showcase/009-blood-test-bruise.mp4) | [48 s](https://github.com/rkstory1/realcast/releases/download/showcase/010-jaw-bone.mp4) |
