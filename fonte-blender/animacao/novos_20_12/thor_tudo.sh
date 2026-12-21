cd /c/home/claude/v4/novos; BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; export PYTHONPATH='C:\home\claude\pylib'; PY="/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe"
R(){ "$BL" -b --factory-startup --python-use-system-env --python "$@"; }
"$PY" -X utf8 cores.py; bash fechar.sh thor "" 6; R thor_sem.py 2>&1 | grep -E "SEM OK|Error|line"; "$PY" -X utf8 dividir.py thor 5 "" > logs/div_sem.txt; i=0
while read -r l; do l=${l%$'\r'}; i=$((i+1)); R pipeline/pixel_render.py -- --id thor --blend thor_sem.blend --out atlas/thor_sem/p$i --actions $l --nopack 1 --threads 1 > logs/render_sem_$i.txt 2>&1 < /dev/null & done < logs/div_sem.txt
( R pipeline/pixel_render.py -- --id martelo --blend martelo.blend --out atlas/martelo --actions giro --nopack 1 --threads 1 > logs/render_martelo.txt 2>&1; "$PY" -X utf8 -c "import sys;sys.path.insert(0,'pipeline');import pixelB_pack as P;P.pack(r'atlas/martelo','martelo')" | tail -1 ) &
for x in "96 150" "64 100" "32 64" "24 48"; do set -- $x; R retratos/retrato_thor.py -- $1 $2 > logs/rr_t$1.txt 2>&1 & done; wait
mkdir -p atlas/thor_sem/{frames,meta}; for p in 1 2 3 4 5; do for s in frames meta; do cp -f atlas/thor_sem/p$p/$s/* atlas/thor_sem/$s/; done; done
grep -hE "Error" logs/render_sem_*.txt logs/render_martelo.txt logs/rr_t*.txt | head; "$PY" -X utf8 sem_layout.py; "$PY" -X utf8 retratos/recorta_thor.py
"$PY" -X utf8 liga_thor.py | tail -1; "$PY" -X utf8 alcance_thor.py jogo_thor/assets logs/alc_thor.json | grep thor; "$PY" -X utf8 liga_thor.py; "$PY" -X utf8 roupas.py thor jogo_thor
G=$(ls /c/home/claude/godot/editor/*console*.exe | head -1); "$G" --headless --path jogo_thor --import 2>&1 | grep -E "SCRIPT ERROR|ERROR:" | head -5; "$G" --headless --path jogo_thor res://tools/checar_anim.tscn -- THOR 2>&1 | grep -E "aviso|FALHA|RESUMO"
