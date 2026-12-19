#!/bin/bash
# fecha a Crysse (3a passada): render completo, repouso, skins, validação. Pastas só em /root/anim3/crysse.
set -e
ID=crysse; O=/root/anim3/crysse; PY=~/bvenv/bin/python; S=/root/anim_out/_scripts_B; BLEND=$O/anim_v3.blend
mkdir -p $O/pixel $O/rpos $O/pdm/$ID/pixel
echo "== render"; timeout 1500 $PY /home/ruina/work/scripts/pixel_render.py -- --id $ID --out $O/pixel/$ID --blend $BLEND --threads 1 2>&1 | grep -E 'PACK|PIXEL_RENDER|AVISO|rror|TEMPO' || true
cp $O/pixel/$ID/$ID.json $O/pixel/$ID/${ID}_*.png $O/pdm/$ID/pixel/
echo "== repouso"; timeout 1500 $PY /home/ruina/work/scripts/rpos_render.py -- --id $ID --out $O/rpos/$ID --blend $BLEND --threads 1 2>&1 | grep -E 'PIXEL_RENDER|rror' || true
echo "== skins"; cd $S/skins
B_BASE=$O/pixel B_RPOS=$O/rpos B_PDM=$O/pdm timeout 1500 $PY skin_run.py --id $ID --dest $O/pdm 2>&1 | tail -4
echo "== validação"; $PY $S/valida_B.py $ID /root/anim3/crysse/assets_antes/pixel $O/pdm/$ID/pixel
echo FECHADO
