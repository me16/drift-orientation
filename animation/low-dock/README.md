# Low Dock gunfight

A 19.5-second Blender animation: Rusty Scrap and V'an Ski-born walk into an ambush in Low Dock, Free Harbor Tamsin. It's player-safe. The ambushers are deliberately unmarked, and nothing here comes from the GM's secrets.

- `low-dock-gunfight.mp4`: the finished video, 1080p with sound (rendered at 960×540 and upscaled).
- `low-dock.blend`: the scene, for Blender 5.3 or later. Each shot has its own camera, bound to a timeline marker.
- `build.py`: builds everything in the .blend (set, characters, animation, effects, cameras) and renders it.
- `sound.py`: synthesizes the sound from `events.json`, which `build.py` writes.
- `tex/`: the Ledgerline ad screens and the Michroma font (SIL Open Font License).

To rebuild (Python 3.13):

    pip install bpy numpy scipy
    python build.py --blend low-dock.blend --frames 1-468 --out frames
    python sound.py sound.wav

Choreography is the `RU.ch`, `VA.ch`, `GA.ch`... blocks (keyed as frame, value); framing is `SHOTS`. If you change shot timings, change `CUTS` too.

For a sharper render, open the .blend on a machine with a GPU, set the resolution to 150% (1080p) and raise the Cycles samples to about 64.
