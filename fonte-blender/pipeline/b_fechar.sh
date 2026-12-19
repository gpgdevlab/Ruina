#!/bin/bash
# Ajudante B: fecha um lutador (render completo, repouso, skins, validação). NÃO instala (ver b_instalar.sh).
# uso: bash b_fechar.sh <id> <blend>
set -e
ID=$1; BLEND=$2; O=/root/anim_out/$ID; PY=~/bvenv/bin/python; S=/root/anim_out/_scripts_B
mkdir -p $O/pixelB $O/rpos $O/pdm/$ID/pixel
echo "== render $ID"
$PY /home/ruina/work/scripts/pixel_render.py -- --id $ID --out $O/pixelB/$ID --blend $BLEND --threads 2 2>&1 | grep -E 'PACK|PIXEL_RENDER|AVISO|rror|TEMPO' || true
cp $O/pixelB/$ID/$ID.json $O/pixelB/$ID/${ID}_*.png $O/pdm/$ID/pixel/
echo "== repouso $ID"
$PY /home/ruina/work/scripts/rpos_render.py -- --id $ID --out $O/rpos/$ID --blend $BLEND --threads 2 2>&1 | grep -E 'PIXEL_RENDER|rror|OK' || true
SK=$(ls /root/v2/assets/$ID/pixel/skins 2>/dev/null | tr '\n' ' ')
echo "== skins $ID ($SK)"
if [ -n "$SK" ]; then
  cd $S/skins
  B_BASE=$O/pixelB B_RPOS=$O/rpos B_PDM=$O/pdm $PY skin_run.py --id $ID --dest $O/pdm 2>&1 | tail -4
  echo "== validação $ID"
  $PY $S/valida_B.py $ID /root/v2/assets/$ID/pixel $O/pdm/$ID/pixel
fi
echo "FECHADO $ID"
