#!/bin/bash
# render.sh [scale%] [workers]: scene.blend -> out/frames (PNG), then the caption track and
# the final MP4 with the mix (or silent when there is no mix yet). Resumable: frames already on disk are skipped.
#   bash render.sh          1080x1920, 1 worker          bash render.sh 50   a quick half-size preview
#   SAMPLES=8 bash render.sh 50   a faster preview: overrides the scene's Eevee samples (default: keep the scene's)
# One worker: Eevee keeps the GPU full, so 2 or 3 workers were no faster on an M2 Pro (7 Dec 2026, 124/120/126 s for 36 frames).
set -e
SELF="$(python3 -c "import os,sys;print(os.path.realpath(sys.argv[1]))" "$0")"; SKILL="$(cd "$(dirname "$SELF")/.." && pwd)"; B="${BLENDER:-$(cat ~/.realcast/blender 2>/dev/null || echo blender)}"
PCT=${1:-100}; WK=${2:-1}; SMP=""; [ -n "$SAMPLES" ] && SMP=";s.eevee.taa_render_samples=$SAMPLES"
END=$("$B" -b scene.blend --python-expr "import bpy;print('END',bpy.context.scene.frame_end)" 2>/dev/null | awk '/^END/{print $2}')
mkdir -p out/frames
echo "rendering $END frames at $PCT% with $WK workers"
for w in $(seq 0 $((WK-1))); do
  "$B" -b scene.blend --python-expr "import bpy;s=bpy.context.scene;s.render.resolution_percentage=$PCT;s.render.use_overwrite=False;s.render.use_placeholder=True;s.render.image_settings.file_format='PNG'$SMP" \
    -o "//out/frames/f####" -s $((1+w)) -e $END -j $WK -a > out/render-$w.log 2>&1 &
done
wait
"$B" -b -P "$SKILL/blender/captions.py" -- timeline.json out/cap ${WORDS:-2} > out/captions.log 2>&1
FPS=$(python3 -c "import json;print(json.load(open('timeline.json'))['fps'])")
AUDIO=""; [ -f out/mix.wav ] && AUDIO="-i out/mix.wav"
W=$((1080*PCT/100)); H=$((1920*PCT/100))
ffmpeg -v error -y -framerate $FPS -i out/frames/f%04d.png -f concat -safe 0 -i out/cap/list.txt $AUDIO \
  -filter_complex "[1:v]scale=$W:$H,fps=$FPS[c];[0:v][c]overlay=0:0:shortest=1,format=yuv420p[v]" -map "[v]" \
  $( [ -n "$AUDIO" ] && echo "-map 2:a -c:a aac -b:a 256k" ) -c:v libx264 -crf 16 -preset slow -movflags +faststart out/video.mp4
echo "out/video.mp4"
