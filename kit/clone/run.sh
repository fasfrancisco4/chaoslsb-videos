#!/bin/sh
# 1 bola -> cada rebote en la pared crea otra -> el anillo se llena, se agrieta y estalla. pip: pymunk pycairo numpy pillow
# uso: sh run.sh out.mp4 [seed]
set -e; D=$(dirname "$0"); P=${TMPDIR:-/tmp}/clone.pkl
python3 $D/sim.py $P ${2:-3}
python3 $D/sound.py $P ${P%.pkl}.wav
python3 $D/render.py $P video "$1" ${P%.pkl}.wav
