#!/bin/bash
# OUT=dir bash roaches.sh : shot r. The camera is locked off, so the empty scene is rendered once and only the strip with the cockroaches is rendered per frame (explain.py joins them). Resumable.
cd "$(dirname "$0")"; export RW=${RW:-810} SPP=${SPP:-16}; mkdir -p "$OUT/empty"
EMPTY=1 SPP=32 blender -b --factory-startup --python-exit-code 1 -P scene.py -- r 0 "$OUT/empty" 2>&1 | grep -A9 Traceback
for step in 4 2 1; do
  CROP=0,1,.30,.66 blender -b --factory-startup --python-exit-code 1 -P scene.py -- r 0:97:$step "$OUT" 2>&1 | grep -A9 Traceback
  CROP=0,1,0,.66 blender -b --factory-startup --python-exit-code 1 -P scene.py -- r 96:128:$step "$OUT" 2>&1 | grep -A9 Traceback
  CROP=0,1,.30,.66 blender -b --factory-startup --python-exit-code 1 -P scene.py -- r 128:200:$step "$OUT" 2>&1 | grep -A9 Traceback
done
[ "$(ls "$OUT"/r_????.png | wc -l)" = 200 ]
