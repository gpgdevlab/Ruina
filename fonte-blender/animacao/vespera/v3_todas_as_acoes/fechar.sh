#!/bin/bash
# fecha a Vespera (anim3): render completo, repouso, skins, validação. Baseado em _scripts_B/b_fechar.sh, com --threads 1.
set -e
ID=vespera; BLEND=/root/anim3/vespera/anim_v3.blend; O=/root/anim3/vespera; PY=~/bvenv/bin/python; S=/root/anim_out/_scripts_B
mkdir -p $O/pixelB $O/rpos $O/pdm/$ID/pixel
if [ "$1" != "semrender" ]; then
echo "== render $ID"
timeout 4000 $PY /home/ruina/work/scripts/pixel_render.py -- --id $ID --out $O/pixelB/$ID --blend $BLEND --threads 1 2>&1 | grep -E 'PACK|PIXEL_RENDER|AVISO|rror|TEMPO' || true
fi
cp $O/pixelB/$ID/$ID.json $O/pixelB/$ID/${ID}_*.png $O/pdm/$ID/pixel/
echo "== repouso $ID"
timeout 1500 $PY /home/ruina/work/scripts/rpos_render.py -- --id $ID --out $O/rpos/$ID --blend $BLEND --threads 1 2>&1 | grep -E 'PIXEL_RENDER|rror|OK' || true
echo "== skins"
cd $S/skins
B_BASE=$O/pixelB B_RPOS=$O/rpos B_PDM=$O/pdm timeout 3000 $PY skin_run.py --id $ID --dest $O/pdm 2>&1 | tail -4
echo "== validação"
$PY $S/valida_B.py $ID /root/v2/assets/$ID/pixel $O/pdm/$ID/pixel
echo "FECHADO $ID"
