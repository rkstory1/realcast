# Music, effects and the mix

No audio ships with this skill. Use only music and effects the user has the rights to on YouTube (YouTube Audio
Library is free; Epidemic Sound, Artlist and similar need a subscription; or their own). Credit them in the
description if the licence asks.

## Music
- A Short needs one track: calm and curious, light piano or soft pulses, no big drums. A second track only for a big turn
  (start it on the turn's part with `from`).
- `./py voiceband.py music/*` shows how much of each track sits in the 1 to 4 kHz voice band. Under about 2% is
  good; over 5% fights the voice.
- project.json: `"music": [ { "file": "music/a.mp3", "from": 1 }, { "file": "music/b.mp3", "from": 9 } ]`
  (`from` = the part where the track starts; it crossfades in just before that part).

## The mix (mix.py)
- Voice: each part levelled to -17 LUFS, a 70 Hz high-pass, light compression.
- Music at -28 LUFS before ducking, sidechain ratio 5: a steady bed that dips under speech.
- Master: static gain to -14 LUFS (YouTube's level) and an oversampled limiter. Never loudnorm (it pumps).
- `./py gap.py`: the voice should sit about 18 dB above the music while talking, and effects about 12 dB under
  the voice. Measure, then ask the user to listen on headphones.

## Sound effects (sfx.py), on the same words as the animation
```
"sfx": [ { "file": "sfx/whoosh.wav", "at": "2:across", "off": -0.3, "peak": -14 },
         { "file": "sfx/pop.wav", "at": "2:drill", "peak": -16 },
         { "file": "sfx/stamp.wav", "at": "3:clicks", "off": 0.2, "peak": -8 } ]
```
`at` is `part:first words` (add `@seconds` to take the first match after that time) or plain seconds; `off` shifts
it; `peak` is the effect's level in dBFS before the master; `len` trims a long one. Run sfx.py after mix.py.
A starter set that covers most explainers: pop, whoosh, swish, click, typing, notify, coins, stamp, boom, alarm,
success, slam. Typical levels: pops -14 to -18, whooshes -12 to -16, a stamp -8, typing -20.
Place them with the picture: a pop when a label appears, a whoosh about 0.3 s before a cut, coins while they fly.
