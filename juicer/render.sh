#!/bin/bash
# OUT=frames PLAN=plan.json PY=python-with-cv2 bash render.sh : key frames, then exact in-betweens (resumable). plan.json comes from `PLAN=plan.json python cut.py ...`
cd "$(dirname "$0")"; mkdir -p "$OUT/raw" "$OUT/mid"; export SPP=${SPP:-8} RW=${RW:-720}; rm -f "$OUT/raw/stop"
B() { blender -b --factory-startup --python-exit-code 1 "$@" 2>&1 | grep --line-buffered -E "SHOT|MID|Error|line [0-9]"; }
K="mess:0:99:19,hero:0:99:20,endp:0:200:48,own:0:99:21,endw:0:200:48,endg:0:200:48,wash:0:99:19,sand:0:99:15,desk:0:99:13,gym:0:99:13,usb:0:99:18,cups:0:62:2,cups:62:82:6,drop:12:63:3,pour:0:63:3,blend:0:96:3,blade:0:69:3,macro:6:110:3"
B -P shots.py -- "$K" "$OUT"
J=2 $PY warp.py "$OUT" & 
B -P mid.py -- "$PLAN" "$OUT" hero,endp,own,endw,wash,desk,gym,sand,drop & a=$!
B -P mid.py -- "$PLAN" "$OUT" mess,endg,usb,cups,pour,blend,blade,macro & b=$!
wait $a $b; touch "$OUT/raw/stop"; wait; echo ALLDONE
