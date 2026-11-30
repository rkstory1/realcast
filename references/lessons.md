# Lessons (built on 30 Nov 2026 with the demo, Why Knuckles Pop)

- A pose set late in the short made the arm drift from the first second (Bezier between far-apart keys). Every pose
  now holds the previous one until 8 frames before. Never insert hold keys with options={'NEEDED'}: Blender skips them.
- Captions placed in the 3D scene were hidden by a hand in front of the camera and blurred by depth of field. They are
  now a separate track rendered by Blender and laid on top with ffmpeg.
- Fading the whole skin to show a hand inside made the face flicker and glitch. Only the hand is swapped for a glass
  copy (mask modifiers keyed on and off).
- AgX turned the sky-blue stage grey. Khronos PBR Neutral keeps it bright and the skin natural.
- 48 render samples looked the same as 16 and took three times as long. Default is 20.
- MakeHuman casual suits 02, 04 and some female suits carry the MakeHuman logo; check every outfit in a still.
