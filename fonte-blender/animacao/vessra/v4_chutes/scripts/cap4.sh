#!/bin/bash
# uso: cap4.sh <jogo> <saida> [OPONENTE] — chute, chute alto, rasteira e chute no ar (roteiro da CPU), 15 fps
J=$1; D=$2; OP=${3:-ISKRA}; mkdir -p $D
T=$(python3 -c "print(','.join('%.4f'%(1.5+i/15) for i in range(200)))")
cd $J && timeout 300 xvfb-run -a -s "-screen 0 1440x810x24" ~/godot/Godot_v4.8-stable_linux.x86_64 --rendering-driver opengl3 --fixed-fps 60 --path . res://scenes/main.tscn -- --capturas=$D --tempos=$T --lutadores=VESSRA,$OP --roteiro=aproxima,chute,parado:0.6,aproxima,chute_alto,parado:0.6,aproxima,rasteira,parado:0.6,aproxima,pulo,parado:3 --roteiro2=parado:30 > $D/log.txt 2>&1
echo "SCRIPT ERROR: $(grep -c 'SCRIPT ERROR' $D/log.txt)"; ls $D | wc -l
