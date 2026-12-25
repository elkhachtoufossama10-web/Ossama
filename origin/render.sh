#!/bin/bash
# OUT=frames bash render.sh : all 538 frames, resumable, coarse steps first
cd "$(dirname "$0")"; export RW=${RW:-1280} SPP=${SPP:-20}; mkdir -p "$OUT"
for step in 8 2 1; do for s in a b c d e f g h; do blender -b --factory-startup --python-exit-code 1 -P film.py -- $s 0:999:$step "$OUT" 2>&1 | grep -A9 Traceback; done; done
[ "$(ls "$OUT"/?_????.png | wc -l)" = 538 ]
