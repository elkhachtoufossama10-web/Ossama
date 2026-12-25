# Portable juicer ads

Three 3D ads (`ad1_problem`, `ad2_demo`, `ad3_money`), each cut to 1080x1920 and 1080x1350.

1. `tex.py` panel images, `sim.py` fruit drop
2. `PLAN=plan.json python cut.py frames voice out` lists the in-between moments
3. `render.sh` renders the frames (`shots.py`) and builds the in-betweens (`mid.py`, `warp.py`)
4. `cut.py frames voice out` adds captions, voice, music and effects

`voice/` holds the spoken lines and the chosen takes; the reference voice is not stored here.
