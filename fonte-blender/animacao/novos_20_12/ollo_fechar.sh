cd /c/home/claude/v4/novos; BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; export PYTHONPATH='C:\home\claude\pylib'; PY="/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe"
R(){ "$BL" -b --factory-startup --python-use-system-env --python "$@"; }
R ollo_arquivo.py 2>&1 | grep -E "SALVO|Error|line"; R ollo_anim.py 2>&1 | grep -E "OK|Error|line"; i=0
for l in idle,susto anda,volta abre,festeja; do i=$((i+1)); R pipeline/pixel_render.py -- --id ollo --blend ollo_final.blend --out atlas/ollo/p$i --actions $l --nopack 1 --threads 1 > logs/render_ollo_$i.txt 2>&1 & done; wait
grep -h "Error" logs/render_ollo_*.txt; mkdir -p atlas/ollo/{frames,meta,raw}; for p in 1 2 3; do for s in frames meta raw; do cp -f atlas/ollo/p$p/$s/* atlas/ollo/$s/ 2>/dev/null; done; done
"$PY" -X utf8 -c "import sys;sys.path.insert(0,'pipeline');import pixelB_pack as P;P.pack(r'atlas/ollo','ollo')" 2>&1 | tail -2
"$PY" -X utf8 folha_quadros.py ollo idle,anda,abre,festeja,susto,volta 1 logs/fq3.png
