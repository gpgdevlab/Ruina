#!/bin/bash
# refaz só algumas ações (render + repouso), reempacota e refaz skins + validação. uso: refaz_acoes.sh a,b
set -e
ID=thallow; A=$1; BLEND=/root/anim4/thallow/anim_v4.blend; O=/root/anim4/thallow; PY=~/bvenv/bin/python; S=/root/anim_out/_scripts_B
cd /tmp
timeout 300 $PY $O/scripts/thallow_v4.py -- --out $BLEND 2>&1 | grep -E "FIAPOS|THALLOW_V3 OK|rror" | cut -c1-80
timeout 900 $PY /home/ruina/work/scripts/pixel_render.py -- --id $ID --out $O/pixelB/$ID --blend $BLEND --actions $A --threads 2 2>&1 | grep -E 'PACK|PIXEL_RENDER|AVISO|rror' || true
cp $O/pixelB/$ID/$ID.json $O/pixelB/$ID/${ID}_*.png $O/pdm/$ID/pixel/
timeout 900 $PY /home/ruina/work/scripts/rpos_render.py -- --id $ID --out $O/rpos/$ID --blend $BLEND --actions $A --threads 2 2>&1 | grep -E 'PIXEL_RENDER|rror' || true
cd $S/skins
B_BASE=$O/pixelB B_RPOS=$O/rpos B_PDM=$O/pdm B_PREV=$O timeout 1500 $PY skin_run.py --id $ID --dest $O/pdm 2>&1 | tail -3
$PY $S/valida_B.py $ID /root/anim4/thallow/assets_antes/pixel $O/pdm/$ID/pixel
echo REFEITO
