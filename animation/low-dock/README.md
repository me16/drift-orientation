# Low Dock gunfight

A 20-second Blender film in a stylized-realism look: Rusty Scrap and V'an Ski-born walk into an ambush in Low Dock, Free Harbor Tamsin. It's player-safe. The ambushers are deliberately unmarked, and nothing here comes from the GM's secrets. How the characters look is a *suggestion*, not canon.

- `low-dock-gunfight.mp4`: the finished film, 2.39:1 with sound (rendered at 1120×468 and upscaled to 1920×802).
  It has rapid flashes and strobing gunfire.
- `chars.py`: Rusty, V'an and the ambusher: anatomy from MakeHuman (MPFB), strand hair, scanned materials, modelled gear.
- `lowdock.py`: the set. `gear.py`: the hard-surface and hair builders. `common.py`: materials, lights, render settings.
- `mocap.py`, `anim.py`: motion capture retargeted to the characters, with aiming, IK and finger poses on top.
- `fx.py`: bolts, lightning, V'an's sigil, the hex shield, fire and dust.
- `shots.py`: the ten shots (staging, cameras, lighting, sound cues). Lengths are in `LEN`.
- `sound.py`: synthesizes the soundtrack from `events.json`, which `events.py` merges from the shots.
- `fetch_assets.py`: downloads the scans, clothes and motion capture (about 1 GB) into `work/`, which is not committed.

To rebuild (Python 3.13; on Linux also `apt-get install libegl1 libegl-mesa0`):

    pip install bpy==5.3.* numpy scipy pillow
    python fetch_assets.py
    python chars.py rusty; python chars.py van; python chars.py goon
    python lowdock.py
    python shots.py s1,s2,s3,s4,s5,s6,s7,s8,s9,s10 --out frames
    python events.py frames; python sound.py sound.wav
    bash post.sh frames sound.wav low-dock-gunfight.mp4

`shots.py` skips frames that exist, so it can be stopped and restarted. `python shots.py s6 --f 10,40 --w 560 --spp 6 --out test` is a quick preview. It takes about 3.7 GB of memory per process. For a sharper film, raise `--w` to 1920 and `--spp` to 64 on a faster machine.

## Credits

- Models and textures: [Poly Haven](https://polyhaven.com) (CC0).
- Bodies, skins and base clothing: [MakeHuman](http://www.makehumancommunity.org) and its community (Cortu, Donitz, MatCreator, MRT, Mindfront), CC0.
- Motion: the data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
- Lettering: Michroma (SIL Open Font License).
