# Faz os sprites de um lutador: anima + render em N processos + atlas.
# uso: bash fechar.sh <id> [acoes separadas por virgula; vazio = todas] [processos, padrao 3] [id_de_cores]
#   usa <id>.blend + golpes_<id>.py -> <id>_final.blend -> atlas/<id>/<id>.json e <id>_N.png (frames em atlas/<id>/frames)
cd /c/home/claude/v4/novos
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; export PYTHONPATH='C:\home\claude\pylib'
PY="/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe"
id=$1; only=$2; n=${3:-3}; mkdir -p logs atlas/$id
if [ -n "$only" ] && [ -f ${id}_final.blend ]; then extra="--only $only --blend ${id}_final.blend"; else extra=""; fi
"$BL" -b --factory-startup --python-use-system-env --python anima.py -- --id $id $extra > logs/anima_$id.txt 2>&1
grep -q 'ANIMA OK' logs/anima_$id.txt || { echo "ERRO no anima:"; grep -vE '^$' logs/anima_$id.txt | tail -12; exit 1; }
"$PY" -X utf8 dividir.py $id $n "$only" > logs/div_$id.txt
i=0; while read -r lista; do lista=${lista%$'\r'}; [ -z "$lista" ] && continue; i=$((i+1))
  # cada processo tem a sua pasta (o render usa uma pasta tmp); depois junta tudo
  "$BL" -b --factory-startup --python-use-system-env --python pipeline/pixel_render.py -- --id $id --blend ${id}_final.blend --out atlas/$id/p$i --actions $lista --nopack 1 --threads 1 > logs/render_${id}_$i.txt 2>&1 < /dev/null &
done < logs/div_$id.txt; wait
grep -hE 'Error|AVISO|line [0-9]' logs/render_${id}_*.txt | sort | uniq -c | head
mkdir -p atlas/$id/frames atlas/$id/meta atlas/$id/raw
for p in atlas/$id/p*/; do for s in frames meta raw; do cp -f $p$s/* atlas/$id/$s/ 2>/dev/null; done; done; rm -rf atlas/$id/p[0-9]*
"$PY" -X utf8 -c "import sys;sys.path.insert(0,'pipeline');import pixelB_pack as P;P.pack(r'atlas/$id','$id')" 2>&1 | tail -3
ls atlas/$id/frames | wc -l
