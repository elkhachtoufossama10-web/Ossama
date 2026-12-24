# One Tree

A 10-second photorealistic shot made only of code: from a water drop on an oak leaf back to the whole tree above a misty valley at sunrise.
No AI video, footage, photos or image textures are used. The film has no sound.

| File | What it does |
| --- | --- |
| `valley.py` | Mountains, conifers, fog and sky, ray-marched into the panorama behind the tree |
| `tree.py` | The oak: branch growth, bark-ready wood, and about 300,000 individually shaped leaves |
| `scene.py` | Blender Cycles scene: materials, dew, moss, grass, birds, light, wind, 85mm camera move |
| `develop.py` | Light shafts, bloom, film curve, grain |
| `shot.py`, `bake.py` | Render frames; bake the sky |

Rendered at 1536x864 and finished at 1920x1080, 24 fps.

    PY=python OUT=frames CACHE=sky bash film.sh    # resumable, several hours on 4 CPU cores
    OUT=frames bash encode.sh

Requires `bpy`, `numpy`, `scipy`, `numba`, `OpenEXR`, `pillow` and `ffmpeg`. `scene.py` also uses `../way-home/stage.py`.
