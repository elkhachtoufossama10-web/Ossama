#!/bin/bash
# full shot, resumable: PY=python OUT=frames CACHE=sky bash film.sh ; every 8th frame first so motion problems show early
cd "$(dirname "$0")"; export KEEP=1 RAW=1 PPD=48 RW=${RW:-1536} SPP=${SPP:-16}; ${PY:-python} bake.py "$CACHE"
for try in 1 2 3; do bash run.sh "$OUT" 0:240:8 4:240:8 2:240:4 1:240:2; [ "$(ls "$OUT"/f_*.png | wc -l)" = 240 ] && exit 0; done; exit 1
