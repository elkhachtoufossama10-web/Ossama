# From sand

An 81-second film (1920x1080, 24 fps) in which an AI model says what it is and what it is made of, going backwards from a question on a laptop to a chip lying in the sand. Geometry, materials, light, music and sound are code; frames are rendered with Blender Cycles. The narration is an AI voice (Kokoro, Apache 2.0).

```
python tex.py font.otf tex                          # screen text, stars, chip surface
OUT=frames bash render.sh                           # resumable; about 3 h on 4 CPU cores
python voice/en.py bm_george                        # narration (needs kokoro-onnx and its model files)
python cut.py frames voice_dir bm_george film.mp4   # slow-down, finish, score, mix, encode
```

- `film.py`: the eight scenes and camera moves.
- `vec.py`: exact per-pixel motion from the geometry, so `cut.py` can make in-between frames without the tearing that optical flow gives on repeating patterns.
- The laptop, server room, chip and wafer are illustrations, not any company's real hardware.
