#!/bin/bash
# resumable: OUT=frames bash render.sh   (every 6th frame first, so motion problems show early; TEX made on first run)
cd "$(dirname "$0")"; export RW=${RW:-810} SPP=${SPP:-16}; mkdir -p "$OUT" tex; [ -f tex/planks_h.png ] || ${PY:-python3} planks.py tex
for step in 6 3 1; do for s in a b c d e; do blender -b --factory-startup --python-exit-code 1 -P scene.py -- $s 0:999:$step "$OUT" 2>&1 | grep -A9 Traceback; done; done
[ "$(ls "$OUT"/?_????.png | wc -l)" = 342 ]
