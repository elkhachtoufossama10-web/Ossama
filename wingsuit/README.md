# Canyon Wingsuit

3D wingsuit game for phone and computer browsers. `index.html` + `game.js` (Three.js) + `audio.js` (all sounds synthesized) + `assets/`.

Rebuild assets: `python blender/terrain.py assets preview.png`, `blender -b --factory-startup -P blender/models.py -- x assets man|tree|ground`, `python blender/tiles.py assets` (needs grass.png and gravel.png from the `ground` part for those two pictures).
Run locally with any static web server.
Then `python blender/pack.py assets` packs the models into `models.json`, which the game loads.
One-file build: `python blender/single.py . out.html`.
