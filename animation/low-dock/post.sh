#!/bin/bash
# post.sh framesdir wav out : titles, upscale to 1080p, sound
T="$(dirname "$0")/tex/Michroma.ttf"; M=${MONO:-$(fc-match -f '%{file}' monospace:bold)}
al="if(lt(t,.5),0,if(lt(t,.9),(t-.5)/.4,if(lt(t,2.5),1,max(0,(2.9-t)/.4))))"
ffmpeg -v error -y -framerate 24 -i $1/%04d.png -i $2 -vf "scale=1920:802:flags=lanczos,unsharp=5:5:.35,drawtext=fontfile=$T:text='LOW DOCK':x=96:y=h-190:fontsize=62:fontcolor=white:shadowcolor=black@.55:shadowx=2:shadowy=2:alpha='$al',drawtext=fontfile=$M:text='FREE HARBOR TAMSIN  ·  DRF-01  ·  CY 312':x=100:y=h-108:fontsize=26:fontcolor=0xffc27a:shadowcolor=black@.8:shadowx=2:shadowy=2:alpha='$al',noise=alls=3:allf=t,fade=in:0:10,fade=out:466:18,format=yuv420p" -c:v libx264 -crf 21 -preset ${PRE:-medium} -af volume=-2dB -c:a aac -b:a 192k -movflags +faststart -shortest $3
