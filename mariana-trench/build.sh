#!/usr/bin/env bash
# Renders every frame, synthesises the score and muxes the finished film.
set -euo pipefail; cd "$(dirname "$0")"; mkdir -p build
[ -d node_modules ] || npm install
node render.mjs --jobs "${JOBS:-4}"
python3 audio.py build/score.wav
ffmpeg -y -loglevel error -f concat -safe 0 -i build/list.txt -i build/score.wav -c:v libx264 -preset slow -crf "${CRF:-19}" -maxrate 5200k -bufsize 14M -pix_fmt yuv420p \
  -vf "scale=out_color_matrix=bt709:out_range=tv" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -shortest -movflags +faststart ../mariana-trench.mp4
