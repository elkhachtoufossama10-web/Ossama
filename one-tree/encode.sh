#!/bin/bash
cd "$(dirname "$0")"; [ "$(ls "$OUT"/f_*.png | wc -l)" = 240 ] || { echo missing frames; exit 1; }
ffmpeg -v error -y -framerate 24 -i "$OUT/f_%04d.png" -c:v libx264 -preset slow -crf 14 -maxrate 45M -bufsize 60M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709 -movflags +faststart ../one-tree.mp4
