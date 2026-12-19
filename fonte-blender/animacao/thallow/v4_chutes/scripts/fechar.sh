#!/bin/bash
# fecha o Thallow v3 (render completo, repouso, skins, validação) seguindo b_fechar.sh com as minhas pastas e --threads 2
set -e
ID=thallow; BLEND=/root/anim4/thallow/anim_v4.blend; O=/root/anim4/thallow; PY=~/bvenv/bin/python; S=/root/anim_out/_scripts_B
mkdir -p $O/pixelB $O/rpos $O/pdm/$ID/pixel
echo "== render $ID"
timeout 1500 $PY /home/ruina/work/scripts/pixel_render.py -- --id $ID --out $O/pixelB/$ID --blend $BLEND --threads 2 2>&1 | grep -E 'PACK|PIXEL_RENDER|AVISO|rror|TEMPO' || true
cp $O/pixelB/$ID/$ID.json $O/pixelB/$ID/${ID}_*.png $O/pdm/$ID/pixel/
echo "== repouso $ID"
timeout 600 $PY /home/ruina/work/scripts/rpos_render.py -- --id $ID --out $O/rpos/$ID --blend $BLEND --threads 2 2>&1 | grep -E 'PIXEL_RENDER|rror|OK' || true
echo "== skins"
cd $S/skins
B_BASE=$O/pixelB B_RPOS=$O/rpos B_PDM=$O/pdm B_PREV=$O timeout 1200 $PY skin_run.py --id $ID --dest $O/pdm 2>&1 | tail -4
echo "== validação"
$PY $S/valida_B.py $ID /root/anim4/thallow/assets_antes/pixel $O/pdm/$ID/pixel
echo FECHADO
