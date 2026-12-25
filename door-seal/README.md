# Door seal ads

Two vertical ads (1080x1920, 24 fps) made with Blender and Python: no AI video, no stock footage.

- `ads/ad1_gap.mp4` (9.3 s): dust and ants come through the gap, the seal goes on, the light disappears.
- `ads/ad2_noglue.mp4` (7.8 s): fitting, close-up of the material, the door swinging with the seal.
- `*_clean.mp4`: the same without captions.

Rebuild (Blender 5.3, Python with numpy and Pillow with raqm, ffmpeg):

    OUT=frames bash render.sh                 # about 3.5 h on 4 CPU cores, resumable
    python post.py frames finished
    FONT=Tajawal-Bold.ttf python ads.py finished ads

Frames render at 810x1440 and are scaled to 1080x1920.

`*_voice.mp4` add a synthetic Saudi voice-over (edge-tts, `ar-SA-HamedNeural`). `voice/` keeps the lines and the scripts that made and mixed them; their paths point at the working folder used at the time.

`ads/explain1_problem.mp4` and `ads/explain2_product.mp4` (27-28 s) are voice-led explainers with no captions. `voice/say.sh` makes the lines; `python explain.py frames voice/l out.mp4 1` (or `2`) slows each shot to its line and mixes the sound (needs opencv).

`ads/saudi1_problem.mp4` (24 s) and `ads/saudi2_product.mp4` (19 s) are the current versions: cockroaches instead of ants, and a Saudi dialect voice. `OUT=dir bash roaches.sh` renders the cockroach shot; pass that folder as `ROACH` to `explain.py` with `voice/saudi` as the voice folder. The voice comes from NAMAA-Saudi-TTS (MIT) with a synthetic sample from Fasee7-Najdi-Small (Apache 2.0) as the reference; `voice/saudi/did.py` checks the dialect.
