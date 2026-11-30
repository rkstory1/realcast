# The format, measured (the biggest realistic 3D explainer Shorts)

Measured on 1 Dec 2026 on the channel with 29.9M subscribers whose top Shorts have 140M to 255M views each, frame by
frame on a 30 second Short with 216M views. Use these as targets, not as a script: every Short still gets its own
topic, words and shots.

## Picture
- **A new shot every 3 to 5 seconds** (7 shots in 30 s). Each shot is one clear idea: the everyday view, the tool, the
  cut-away, the macro surface, the reaction, the mechanism, the result. Inside a shot the camera still drifts or
  pushes in slowly; it never sits dead still.
- **Two kinds of view, alternating**: the outside (a real hand, a real object, the skin surface from above) and the
  inside (a cut-away block seen from its cut face). Going back to the outside at the end closes the story.
- **Background**: a flat saturated sky blue, about RGB (110, 175, 224) in the centre and darker in the corners (a
  soft vignette). No floor line in close-ups. The subject fills 50 to 70 % of the frame width.
- **Colours inside the body are bold and simple**: skin (229, 120, 86), deeper layer a strong red (216, 64, 35), fat
  as yellow globules, vessels red and blue, anything "bad" (pus, germs) a glowing yellow-green, forces as white-blue
  arrows that pulse. Each thing has one colour and keeps it.
- **Everything that is said is shown in the same second**: "swell" and the skin rises; "pressure" and the arrows
  squeeze; "pull it out" and the tweezers close. Nothing is explained by a label alone.
- **Small real details sell it**: fine hairs on the skin, a wet highlight, a dent where the splinter went in, tiny
  particles that drift. `rc.Skin` builds these in.

## Sound
- Voice at about -15 LUFS integrated with almost no loudness range (2 LU): level every part and limit the master.
- A light effect on every action (a metal click for tweezers, a soft rubbery stretch for swelling, a wet squish for
  pressure, a pop when something comes free) and a whoosh about 0.4 s before each cut.
- Music is barely there: 20 dB or more under the voice.

## Captions
- 2 to 3 words at a time, white with a black outline, centre of the lower third, changed on the spoken word.

## What this means in realcast
- Plan the Short as **5 to 8 shots** with `rc.shots` (cuts on words) when it has an outside and an inside; use one
  continuous `rc.camera` only when everything happens in one place (the knuckles demo).
- Build the inside as a real cut-away block (`rc.Skin`, or your own block with the same idea) and put the camera on
  its cut face; hide the front cover for the section shots and show it for the top shots (`skin.section`).
- Put particles, arrows, swelling and colour changes on cue words, and give each one a sound in project.json.
