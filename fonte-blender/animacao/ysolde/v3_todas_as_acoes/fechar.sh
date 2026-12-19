#!/bin/bash
# skins + validação + instalação na cópia do jogo (só assets/ysolde/pixel)
set -e
O=/root/anim3/ysolde; PY=~/bvenv/bin/python; S=/root/anim_out/_scripts_B; J=/root/anim3/jogo_ysolde/assets/ysolde/pixel
mkdir -p $O/pdm/ysolde/pixel
cp $O/pixel/ysolde/ysolde.json $O/pixel/ysolde/ysolde_*.png $O/pdm/ysolde/pixel/
echo "== skins"
cd $S/skins
B_BASE=$O/pixel B_RPOS=$O/rpos B_PDM=$O/pdm timeout 3000 $PY skin_run.py --id ysolde --skins futurista,proprio --dest $O/pdm 2>&1 | tail -4
echo "== validação"
$PY $S/valida_B.py ysolde $O/assets_antes/pixel $O/pdm/ysolde/pixel
echo "== instalar"
cp $O/pdm/ysolde/pixel/ysolde.json $O/pdm/ysolde/pixel/ysolde_0.png $J/
for sk in futurista vitral; do cp $O/pdm/ysolde/pixel/skins/$sk/ysolde_0.png $J/skins/$sk/; done
ls -la $J $J/skins/*
echo FECHAR_FIM
