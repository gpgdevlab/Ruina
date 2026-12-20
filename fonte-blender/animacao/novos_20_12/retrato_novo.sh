# bash retrato_novo.sh <id> [yaw] [escala_busto] [dy] [dx] [ganho]  -> retratos/<id>_{24,32,64,96}.png e retratos/prova_<id>.png (precisa de <id>_final.blend)
cd /c/home/claude/v4/novos; export PYTHONPATH='C:\home\claude\pylib'; BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
id=$1; y=${2:-50}; e=${3:-0.62}; dy=${4:--0.02}; dx=${5:-0.02}
D='C:\home\claude\v4\novos\retratos'
"$BL" -b --factory-startup --python-use-system-env --python busto.py -- $id "$D\\${id}_busto.png" $y $e $dy $dx > logs/ret_$id.txt 2>&1 &
"$BL" -b --factory-startup --python-use-system-env --python busto.py -- $id "$D\\${id}_cabeca.png" $y 0.40 0.06 $dx > logs/ret2_$id.txt 2>&1 & wait
grep -hE 'Error|line ' logs/ret_$id.txt logs/ret2_$id.txt | tail -4
"/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" -X utf8 retrato_pix.py $id ${6:-1.0}
