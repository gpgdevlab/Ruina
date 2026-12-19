#!/bin/bash
ID=vespera; BLEND=/root/anim3/vespera/anim_v3.blend; O=/root/anim3/vespera; PY=~/bvenv/bin/python; S=/root/anim_out/_scripts_B
echo "== repouso (resto) $(cat $O/work/rpos_falta.txt)"
timeout 2500 $PY /home/ruina/work/scripts/rpos_render.py -- --id $ID --out $O/rpos/$ID --blend $BLEND --threads 1 --actions $(cat $O/work/rpos_falta.txt) 2>&1 | grep -E 'PIXEL_RENDER|rror|OK' || true
echo "== skins"
cd $S/skins
B_BASE=$O/pixelB B_RPOS=$O/rpos B_PDM=$O/pdm timeout 3000 $PY skin_run.py --id $ID --dest $O/pdm 2>&1 | tail -4
echo "== validação"
$PY $S/valida_B.py $ID /root/v2/assets/$ID/pixel $O/pdm/$ID/pixel
echo "FECHADO $ID"
