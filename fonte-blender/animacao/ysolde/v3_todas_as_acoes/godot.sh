#!/bin/bash
cd /root/anim3/jogo_ysolde
G=~/godot/Godot_v4.8-stable_linux.x86_64; O=/root/anim3/ysolde
timeout 600 $G --headless --path . --import > $O/import.log 2>&1; echo "import: $(grep -c 'SCRIPT ERROR\|^ERROR' $O/import.log) erros"
for OP in VESSRA GRAEL; do
  timeout 900 $G --headless --fixed-fps 60 --path . res://scenes/main.tscn -- --soak=3 --lutadores=YSOLDE,$OP > $O/soak_$OP.log 2>&1
  echo "soak $OP: SCRIPT ERROR=$(grep -c 'SCRIPT ERROR' $O/soak_$OP.log) ERROR=$(grep -c '^ERROR' $O/soak_$OP.log)"; grep -E "SOAK" $O/soak_$OP.log | tail -5
done
rm -rf $O/cap; mkdir -p $O/cap
T=$(python3 -c "print(','.join('%.2f'%(2.0+i*0.1) for i in range(110)))")
timeout 600 xvfb-run -a -s "-screen 0 1440x810x24" $G --rendering-driver opengl3 --fixed-fps 60 --path . res://scenes/main.tscn -- --capturas=$O/cap --tempos=$T --lutadores=YSOLDE,VESSRA --roteiro=aproxima,parado:0.4,soco,parado:0.7,direto,parado:0.8,chute,parado:0.8,chute_alto,parado:0.8,rasteira,parado:0.8,especial2,parado:1.0 --roteiro2=parado > $O/cap.log 2>&1
echo "capturas: $(ls $O/cap | wc -l), SCRIPT ERROR=$(grep -c 'SCRIPT ERROR' $O/cap.log)"
echo GODOT_FIM
