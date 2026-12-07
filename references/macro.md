# The surface-macro look (blender/macro.py)

Measured on 5 Dec 2026 against a 30 s Short of the biggest realistic 3D explainer channel (stitches on a leg), frame
by frame, then built and tested on `examples/stitches-macro`. Use it when the story happens **on the skin**: a cut,
stitches, a bite, a rash, a splinter seen from outside, a burn, a blister. Use `rc.Skin` (the cut-away block) when
the story happens **under** it.

## What the look is (and what it is not)
- **Bright, not moody.** Plain daylight, a warm sun low enough that every stitch casts a shadow, little sky fill, and
  the sky-blue stage behind the limb. A first test with
  dark, low warm light and shallow focus looked like a stock medical photo, not like the channel.
- **The limb is real; the story is painted.** Skin with a fine sandy grain, faint follicle dots and almost no visible
  hair up close (a few fine, short, light hairs; never a dark fur), at real
  scale (1 unit = 1 metre), against bold, simple story colours that each mean one thing:
  - thick white thread (about 1 mm across), sewn diagonally down the cut
  - swollen edges: puffy and magenta-pink
  - the layer that seals the gap: bright yellow
  - new tissue: vivid red-orange strands
  - collagen: short cream-white fibres across the gap
- **One continuous story on one set.** The cut, the stitches, the swelling, the healing and the scar all happen on
  the same patch of arm. The shots only change the camera: wide with sky on both sides, macro from above, low and
  oblique with the arm's edge against the sky.
- **The edges of the limb meet the sky.** The patch wraps round a 4 cm radius, so a wide shot shows a real forearm.

## The engine
```python
import rc, macro as mc
S = rc.Story('timeline.json'); F = S.f
mc.daylight(S)                                   # sky stage, sun, grade 1.22, no motion blur, hair as strips
arm = mc.Limb(S, tone='tan')                     # 'tan', 'light', 'deep'; r, cut_len, gap, depth, wave, hairs...
st = mc.RunningStitch(arm)                       # bite, radius, turns; a curved steel needle rides its tip
st.sew('1:needle', '2:heal')                     # grows top to bottom and closes the cut behind it
arm.swell('3:red', '3:swollen+0.6')              # edges puff up and turn pink
arm.colour('yellow', '3:protect', '3:wound', 1)  # story colours: 'pink', 'yellow', 'red' (redness round the cut)
fib = mc.bridges(arm, '4:fibers', '4:gap')       # fibres across the gap
new = mc.tissue(arm, '5:vessels', '5:fills')     # red-orange strands along the gap
arm.unswell('6:week', '6:thread'); st.remove('6:thread', '6:out+0.6')
mc.shrink(fib + new, '6:thin', '6:skin', S)      # settles into a scar
rc.shots(S, plan, drift=0.0005)                  # macro: opts {'lens': 40, 'fstop': 11, 'clip': 0.002}
```
- Anything that sits on the skin is a **rider** (`arm.rider(name, splines, radius, material)`): it gets the same open,
  close and swell shape keys as the skin, so it moves with it. Build new things the same way (a scab, a bite mark,
  a bandage edge): give points as (x round the arm, y along it, height above the skin).
- The cut is open in pieces (`segments`, default 7). `close_along` shuts them from the top down, so a needle can
  close it as it goes.
- Cameras at this scale (cut 5 cm long): wide about 17 cm above the skin at 40 mm, macro 5 to 8 cm, low oblique
  3 cm up and 6 cm back at 45 mm. f/11 keeps the cut sharp and blurs the far arm. `drift` must be under a millimetre.

## Cost
`daylight()` now defaults to 16 samples: about 4 s a frame for a macro limb at full size on an M2 Pro Mac mini (it
was 64 samples and about 11 s a frame, with no visible gain). More workers do not help. Cycles was tried: it looked almost the same and
was 5 to 10 times slower. Stay in Eevee.

## Not done yet (add when a Short needs it)
- Swelling reads as a pink glow from straight above. It is puffy only from the low oblique camera.
- New tissue is strands, not branching clumps.
- No person: the limb is a patch. For "a man walking, then in close", start the Short on an `rc.Person` shot and cut
  to the patch.
- The scar is the dark slit line. A pale pink raised scar would read better.
