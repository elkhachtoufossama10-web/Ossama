#!/bin/bash
# OUT=frames bash render.sh : every key frame of the three ads (720x1280, resumable); cut.py makes the frames between from exact motion.
cd "$(dirname "$0")"; mkdir -p "$OUT"
export VEC=1 SPP=${SPP:-8} RW=${RW:-720}
blender -b --factory-startup --python-exit-code 1 -P shots.py -- "${JOBS:-mess:0:99:19,hero:0:99:20,endp:0:200:48,cups:0:81:2,own:0:99:21,endw:0:200:48,endg:0:200:48,wash:0:99:19,sand:0:99:15,desk:0:99:13,gym:0:99:13,usb:0:99:18,drop:0:72:2,macro:0:110:2,blend:0:96:3,pour:0:82:3,blade:0:72:3}" "$OUT" 2>&1 | grep -E "SHOT|VEC|Error|line [0-9]"
