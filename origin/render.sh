#!/bin/bash
# OUT=frames bash render.sh : resumable. Every 2nd frame, plus the odd ones where text types (a) or a reflection sweeps (c); vec.py supplies exact motion for the rest.
cd "$(dirname "$0")"; export RW=${RW:-1280} SPP=${SPP:-20}; mkdir -p "$OUT"
b() { blender -b --factory-startup --python-exit-code 1 "$@" 2>&1 | grep -A9 Traceback; }
for j in "a 0:999:2" "b 0:999:2" "c 0:999:2" "d 0:999:2" "e 0:999:2" "f 0:999:2" "g 0:999:2" "h 0:999:2" "a 1:48:2" "c 1:60:2" $EXTRA; do b -P film.py -- $j "$OUT"; done
for s in b c d f g h; do k=$(ls "$OUT"/${s}_????.png | sed 's/.*_0*\([0-9]\+\).png/\1/' | paste -sd,); b -P vec.py -- $s $k "$OUT/vec"; done
[ "$(ls "$OUT"/?_????.png | wc -l)" = 323 ]
