#!/bin/bash
# uso: cap.sh <jogo> <saida> <OPONENTE>  — captura jab, direto, chute, chute alto e rasteira (roteiro da CPU)
J=$1; D=$2; OP=${3:-ISKRA}; mkdir -p $D
T=$(python3 -c "print(','.join('%.2f'%(2.0+i*0.0667) for i in range(150)))")
cd $J && timeout 200 xvfb-run -a -s "-screen 0 1440x810x24" ~/godot/Godot_v4.8-stable_linux.x86_64 --rendering-driver opengl3 --fixed-fps 60 --path . res://scenes/main.tscn -- --capturas=$D --tempos=$T --lutadores=VESSRA,$OP --roteiro=aproxima,soco,parado:0.5,direto,parado:0.5,chute,parado:0.5,chute_alto,parado:0.5,rasteira,parado:3 --roteiro2=parado:30 > $D/log.txt 2>&1
grep -c "SCRIPT ERROR" $D/log.txt; ls $D | wc -l
