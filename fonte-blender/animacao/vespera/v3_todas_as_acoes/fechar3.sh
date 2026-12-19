#!/bin/bash
ID=vespera; BLEND=/root/anim3/vespera/anim_v3.blend; O=/root/anim3/vespera; PY=~/bvenv/bin/python; S=/root/anim_out/_scripts_B; A=cross,kick_front
timeout 1500 $PY /home/ruina/work/scripts/pixel_render.py -- --id $ID --out $O/pixelB/$ID --blend $BLEND --threads 1 --actions $A 2>&1 | grep -E 'PACK|PIXEL_RENDER|AVISO|rror' || true
cp $O/pixelB/$ID/$ID.json $O/pixelB/$ID/${ID}_*.png $O/pdm/$ID/pixel/
timeout 1500 $PY /home/ruina/work/scripts/rpos_render.py -- --id $ID --out $O/rpos/$ID --blend $BLEND --threads 1 --actions $A 2>&1 | grep -E 'PIXEL_RENDER|rror' || true
cd $S/skins
B_BASE=$O/pixelB B_RPOS=$O/rpos B_PDM=$O/pdm timeout 3000 $PY skin_run.py --id $ID --dest $O/pdm 2>&1 | tail -3
$PY $S/valida_B.py $ID /root/v2/assets/$ID/pixel $O/pdm/$ID/pixel
echo "FECHADO $ID"
