#!/bin/bash
# frames + soundtrack -> ../way-home.mp4 (1920x1080, 2.39:1 letterbox)
cd "$(dirname "$0")"; PY=${PY:-python3}; OUT=${OUT:-/tmp/wh}; $PY audio.py $OUT/a.wav || exit 1; : > $OUT/list.txt; n=0
for s in A:120 B:108 C:108 D:120 E:108 F:156 G:144; do k=${s%%:*}; for ((i=0;i<${s##*:};i++)); do f=$OUT/fr_${k}_$(printf %04d $i).png; [ -f $f ] || { echo "missing $f"; exit 1; }; printf "file '%s'\nduration 0.0416666667\n" $f >> $OUT/list.txt; done; done
ffmpeg -y -loglevel error -f concat -safe 0 -i $OUT/list.txt -i $OUT/a.wav -vf "fps=24,pad=1920:1080:0:138:black,format=yuv420p" -af "volume=-2dB" -c:v libx264 -preset slow -crf 15 -maxrate 22M -bufsize 44M -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -movflags +faststart -t 36 ../way-home.mp4 && ls -lh ../way-home.mp4
