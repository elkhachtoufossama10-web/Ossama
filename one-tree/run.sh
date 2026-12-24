#!/bin/bash
# quiet launcher: bash run.sh <out> <frames...>
cd "$(dirname "$0")"; mkdir -p "$1"; ${PY:-python} shot.py "$@" 2>&1 | grep -vE "^[0-9:.]+ +(render|scene|bvh|cycles|sync)|Fra:|CUEW|Error opening"
