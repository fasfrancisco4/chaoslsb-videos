#!/bin/sh
# Torre de bloques vs 3 bolas de demolición (1 / 10 / 100 TONS). pip: pymunk pycairo numpy scipy
# uso: sh run.sh out.mp4   (args sim: pkl, tiempo sim en fotograma 0, inicio cámara lenta)
set -e; D=$(dirname "$0"); P=${TMPDIR:-/tmp}/wb.pkl
python3 $D/sim.py $P -0.6 14.85
python3 $D/texts.py $P 14.85
python3 $D/sound.py $P ${P%.pkl}.wav
python3 $D/render.py $P video "$1" ${P%.pkl}.wav
