#!/bin/bash
# render completo, repouso, skins e validação (como b_fechar.sh, nas pastas da v4)
set -e
ID=vessra; BLEND=/root/anim4/vessra/anim_v4.blend; O=/root/anim4/vessra; PY=~/bvenv/bin/python; S=/root/anim_out/_scripts_B
mkdir -p $O/pixelB $O/rpos $O/pdm/$ID/pixel
echo "== render"
timeout 3000 $PY /home/ruina/work/scripts/pixel_render.py -- --id $ID --out $O/pixelB/$ID --blend $BLEND --threads 2 > $O/full_log.txt 2>&1
grep -E 'PACK|PIXEL_RENDER|AVISO|TEMPO' $O/full_log.txt || true
cp $O/pixelB/$ID/$ID.json $O/pixelB/$ID/${ID}_*.png $O/pdm/$ID/pixel/
echo "== repouso"
timeout 1200 $PY /home/ruina/work/scripts/rpos_render.py -- --id $ID --out $O/rpos/$ID --blend $BLEND --threads 2 2>&1 | grep -E 'PIXEL_RENDER|rror|OK' || true
echo "== skins"
cd $S/skins
B_BASE=$O/pixelB B_RPOS=$O/rpos B_PDM=$O/pdm timeout 2400 $PY skin_run.py --id $ID --dest $O/pdm 2>&1 | tail -4
echo "== validação"
$PY $S/valida_B.py $ID /root/v2/assets/$ID/pixel $O/pdm/$ID/pixel
echo FECHADO
