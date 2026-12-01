# realcast

A free Claude Code skill that makes realistic 3D explainer Shorts in real Blender: a real-looking person on a clean
sky-blue stage, one smooth camera, skin that turns to glowing glass so you see the bones and joints inside, captions on
every word. From a topic to a finished 1080x1920 MP4 on your own computer. No AI video generator, no paid course.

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

## Three worked examples

- `templates/project/` : Why Knuckles Pop. One place, one continuous camera, a hand that turns to glass.
- `examples/splinter/` : How a Splinter Comes Out. Two sets, five shots that cut on words, a cut-away block of skin
  that reddens and swells, tweezers, glowing particles and pressure arrows. Copy its `build.py` over a new project's
  to start from it. `references/format.md` holds what the biggest channels do, measured frame by frame.
- `examples/blood-vessels/` : How Far Your Blood Vessels Reach. Three sets, ten shots: a man on a football field with
  a body-shaped net of vessels beside him, the field from the sky, and the Earth with a line drawn around it on the
  spoken place names (`rc.vessel_body`, `rc.Globe`, `rc.grow`).
