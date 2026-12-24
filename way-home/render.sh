#!/bin/bash
# Resumable: finished frames are skipped. Needs bpy, scikit-image, scipy, OpenEXR, pillow. PY=python, OUT=frame folder
cd "$(dirname "$0")"; PY=${PY:-python3}; export OUT=${OUT:-/tmp/wh}; mkdir -p $OUT
one(){ for try in 1 2 3; do $PY film.py $1 > $OUT/log_$1.txt 2>&1 && break; done; }
(for s in B E F; do one $s; done) & (for s in C D A G; do one $s; done) & wait
