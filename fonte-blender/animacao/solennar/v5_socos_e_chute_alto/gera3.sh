export PYTHONPATH='C:\home\ruina\pylib' PYTHONIOENCODING=utf-8; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; PY="/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe"; cd /c/; R=C:/home/ruina/v4/sol
"$B" -b --factory-startup --python-use-system-env --python $R/solennar_v3.py -- --save --only jab,cross,kick_round 2>&1 | grep -iE 'error|ACT'
"$B" -b --factory-startup --python-use-system-env --python C:/home/ruina/v4/pipe/pixel_render.py -- --id solennar --out $R/r --blend $R/solennar_v5.blend --actions jab --threads 8 2>&1 | grep -iE 'error|RENDER OK'
cp /c/home/ruina/v4/sol/r/solennar.json /c/home/ruina/v4/sol/r/solennar_0.png /c/home/ruina/v4/sol/assets/solennar/pixel/
cd /c/home/ruina/v4/sol; "$PY" ../codigo/ruina-arcana/tools/alcance_px.py assets $R/alc_novo.json
mkdir -p prova/data; cp -r ../teste/assets prova/; cp r/solennar.json prova/assets/solennar/pixel/
"$PY" -c "
import json
d=json.load(open('../teste/data/alcance_golpes.json',encoding='utf-8')); n=json.load(open('alc_novo.json'))['solennar']
for k in ('jab','direto','chute_alto'): d['SOLENNAR'][k]=n[k]['alem']
json.dump(d,open('prova/data/alcance_golpes.json','w')); a=json.load(open('r/solennar.json'))['animacoes']
for an,g,o in(('jab','jab','hand_l'),('cross','direto','hand_r'),('kick_round','chute_alto','foot_r')): print(g,'alcance',round(max(q['ossos'][o][0] for q in a[an]['quadros'])+d['SOLENNAR'][g],2),'quadros',len(a[an]['quadros']))
print(len(a),'animacoes')"
"$PY" ../conf/acerta.py C:/home/ruina/v4/sol/prova solennar raiz
"$PY" /c/home/ruina/work/scripts/equilibrio.py $R/r solennar jab,cross,kick_round; "$PY" /c/home/ruina/work/scripts/joelho_tela.py $R/r solennar | tail -3
"$PY" folha.py r f_jab.png jab 0,1,2,3,4,5,6,7; "$PY" folha.py r f_cross.png cross 2,3,4,5,7,9,11,13; "$PY" folha.py r f_kick.png kick_round 2,4,5,6,7,8,10,12
