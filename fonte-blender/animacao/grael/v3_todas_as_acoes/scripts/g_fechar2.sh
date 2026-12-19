#!/bin/bash
ID=grael; BLEND=/root/anim3/grael/anim_v3.blend; O=/root/anim3/grael; PY=~/bvenv/bin/python; S=/root/anim_out/_scripts_B
echo "== repouso $ID $(date +%T)"
timeout 3000 $PY /home/ruina/work/scripts/rpos_render.py -- --id $ID --out $O/rpos/$ID --blend $BLEND --threads 1 > $O/work/rpos.log 2>&1
grep -E 'PIXEL_RENDER|rror|OK' $O/work/rpos.log | tail -3
echo "== skins $(date +%T)"
cd $S/skins
B_BASE=$O/pixelB B_RPOS=$O/rpos B_PDM=$O/pdm $PY skin_run.py --id $ID --dest $O/pdm 2>&1 | tail -4
echo "== validação"
$PY $S/valida_B.py $ID /root/v2/assets/$ID/pixel $O/pdm/$ID/pixel
echo "FECHADO $ID $(date +%T)"
