#!/bin/bash
# render.sh SHOTS... : renders each shot, odd frames first, then even; skips finished frames
cd "$(dirname "$0")"
for p in 1/2 0/2; do for k in "$@"; do
  s=8; case $k in c4|c5|c6|c12) s=10;; esac
  for t in 1 2; do python trailer.py $k --part $p --w 1440 --spp $s --threads 2 --out frames && break; done
done; done; echo ALLDONE
