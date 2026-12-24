# Low Dock gunfight

A 37.5-second trailer, made in Blender: Rusty Scrap and V'an Ski-born walk into an ambush in Low Dock, Free Harbor Tamsin. Neon, rain, slow motion and a synth score. It's player-safe. The ambushers are deliberately unmarked, and nothing here comes from the GM's secrets. How the characters look is a *suggestion*, not canon.

`low-dock-gunfight.mp4` is the finished film: 1920×804, 24 fps, with sound. **It has flashing gunfire and brief glitch effects.**

## Files

| File | What it does |
| --- | --- |
| `fetch_assets.py` | downloads the scans, clothes and motion capture (about 2 GB) into `work/`, which is not committed |
| `common.py` | materials, lights, render settings |
| `art.py` | neon lettering, posters, decals and window textures, all original |
| `gear.py`, `plates.py` | builders for hard-surface gear, armor plates and hair |
| `chars.py` | Rusty, V'an, the ambusher and the passers-by: MakeHuman bodies, strand hair, scanned materials, modelled gear |
| `lowdock.py`, `city.py` | the alley's parts, and the full neon canyon built from them |
| `mocap.py`, `anim.py` | motion capture retargeted to the characters, with aiming, IK and finger poses on top |
| `fx.py` | bolts, lightning, V'an's sigil, the hex shield, fire, sparks, splashes |
| `shots.py` | the fight's choreography, which some of the trailer's shots reuse |
| `trailer.py` | the fourteen shots, c1 to c14: staging, cameras, lighting, coat simulation, sound cues. Lengths are in `CUT` |
| `grade.py`, `finish.py` | fog, rain, bloom, lens effects and color, then the edit, titles and cards (`EDIT` is the cut) |
| `score.py` | synthesizes the score and sound effects from the cut and the shots' cues |

## Rebuild

Python 3.13. On Linux also `apt-get install ffmpeg libegl1 libegl-mesa0 fonts-jetbrains-mono fonts-inter fonts-liberation fonts-crosextra-caladea`.

    pip install "bpy==5.3.*" numpy scipy pillow opencv-python-headless OpenEXR
    python fetch_assets.py
    python art.py
    python city.py
    for c in rusty van goon civ; do python chars.py $c; done
    ./render.sh c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14
    python finish.py out --ex frames
    python score.py score.wav
    ffmpeg -framerate 24 -i out/%04d.png -i score.wav -c:v libx264 -crf 22.5 -preset slow -tune film -pix_fmt yuv420p \
      -color_primaries bt709 -color_trc bt709 -colorspace bt709 -vf scale=out_color_matrix=bt709 \
      -af "volume=-2.2dB,aresample=192000,alimiter=limit=0.80:attack=2:release=60:level=false,aresample=48000" \
      -c:a aac -aac_coder fast -b:a 256k -movflags +faststart low-dock-gunfight.mp4

`trailer.py` skips frames that exist, so the render can be stopped and restarted. It needs 5 to 8 GB of memory per process, so run two at most on 16 GB, and takes about 80 seconds a frame on two CPU threads (684 frames). For a quick look: `python trailer.py c5 --f 10,30 --w 640 --spp 4 --out test`. For a cleaner picture on a faster machine, raise `--w` to 1920 and `--spp` to 64 in `render.sh`.

The beat is 120 bpm, so a beat is 12 frames; keep shot lengths in multiples of 12, and change them in `CUT` (`trailer.py`) and in both copies of `EDIT` (`finish.py` and `score.py`).

## Credits

- Models and textures: [Poly Haven](https://polyhaven.com) (CC0).
- Bodies, skins and base clothing: [MakeHuman](http://www.makehumancommunity.org) and its community (Cortu, Donitz, MatCreator, MRT, Mindfront), CC0.
- Motion: the data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
- Lettering: Michroma, JetBrains Mono and Inter (SIL Open Font License), Liberation, Caladea.
