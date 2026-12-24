# The Way Home

A 36-second film made only of code: a red fox crosses a winter forest, a frozen lake and a storm, and is met at sunrise.
No models, textures, footage, samples or AI-generated images are used.

| File | What it does |
| --- | --- |
| `fox.py` | The fox: anatomy as a signed distance field, 170,000 groomed hairs, skeleton, and a trot whose paws stay planted |
| `nature.py` | Terrain with footprints that appear as paws land, mountains, snow-laden pines, painted skies, aurora |
| `stage.py` | Blender Cycles scene, materials and camera |
| `film.py` | The seven shots: staging, light, acting, camera |
| `look.py`, `post.py` | Haze, 3D snowfall, breath, paw spray, glow, grade, grain, titles |
| `audio.py` | Score, wind, footsteps and breath, synthesised with numpy and timed from the same gait as the picture |

Run `render.sh` (resumable, a few hours on 4 CPU cores), then `mux.sh`. Requires `bpy`, `numpy`, `scipy`, `scikit-image`, `OpenEXR`, `pillow`, `ffmpeg`, and the Inter font.
