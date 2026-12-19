#!/bin/bash
# fecha o Quillon v3: render completo, repouso, skins e validação (baseado em b_fechar.sh, pastas próprias, --threads 1)
set -e
ID=quillon; BLEND=/root/anim3/quillon/anim_v3.blend; O=/root/anim3/quillon; PY=~/bvenv/bin/python; S=/root/anim_out/_scripts_B
mkdir -p $O/pixelB $O/rpos $O/pdm/$ID/pixel
if [ -z "$SEM_RENDER" ]; then echo "== render"
timeout 1800 $PY /home/ruina/work/scripts/pixel_render.py -- --id $ID --out $O/pixelB/$ID --blend $BLEND --threads 1 ${ACTS:+--actions $ACTS} 2>&1 | grep -E 'PACK|PIXEL_RENDER|AVISO|rror|TEMPO' || true
fi
cp $O/pixelB/$ID/$ID.json $O/pixelB/$ID/${ID}_*.png $O/pdm/$ID/pixel/
if [ -z "$SEM_RPOS" ]; then echo "== repouso"
timeout 900 $PY /home/ruina/work/scripts/rpos_render.py -- --id $ID --out $O/rpos/$ID --blend $BLEND --threads 1 2>&1 | grep -E 'PIXEL_RENDER|rror|OK' || true
fi
echo "== skins"
cd $S/skins
B_BASE=$O/pixelB B_RPOS=$O/rpos B_PDM=$O/pdm timeout 1800 $PY skin_run.py --id $ID --dest $O/pdm 2>&1 | tail -4
echo "== validação"
$PY $S/valida_B.py $ID /root/anim3/jogo_quillon/assets/$ID/pixel $O/pdm/$ID/pixel
echo FECHADO
