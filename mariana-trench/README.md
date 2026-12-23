# Mariana Trench: a descent from sunlight to 10,935 m

A 2:12 motion-graphics film (1080p, 30 fps) made entirely from code. It uses no stock footage, photos, 3D models, samples or AI-generated images. Output: `../mariana-trench.mp4`.

| File | What it does |
| --- | --- |
| `src/lib.js` | Noise, distance-field sculpting to meshes, underwater light model, marine snow |
| `src/creatures.js` | Fish, manta, jellyfish, sperm whale, anglerfish, octopus, snailfish, amphipods, corals, submersible |
| `src/scenes.js` | The ten scenes: camera, light, animation and timeline |
| `src/hud.js` | Titles, depth gauge, subduction/Everest diagram, closing chart |
| `src/main.js` | Shadows, volumetric light, bloom, depth of field, grade |
| `audio.py` | The whole soundtrack, synthesised with numpy |
| `render.mjs` | Renders frames in headless Chromium and pipes them to ffmpeg (resumable) |

Rebuild (Node, Playwright with Chromium, Python with numpy, and ffmpeg required):

```bash
bash build.sh
```

Test single frames:

```bash
node render.mjs --still 36,52,115
```

Depths and distances use true values. Small animals are enlarged, the diagram exaggerates width, and pressure is calculated from depth and seawater compression.
