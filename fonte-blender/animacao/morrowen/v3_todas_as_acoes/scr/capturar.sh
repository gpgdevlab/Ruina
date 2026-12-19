#!/bin/bash
# uso: capturar.sh <pasta_saida>   (na cópia do jogo, com o que estiver instalado)
d=$1; mkdir -p $d
T=$(python3 -c "print(','.join('%.3f'%(2.5+i/15) for i in range(160)))")
cd /root/anim3/jogo_morrowen && timeout 300 xvfb-run -a -s "-screen 0 1440x810x24" ~/godot/Godot_v4.8-stable_linux.x86_64 --rendering-driver opengl3 --fixed-fps 60 --path . res://scenes/main.tscn -- --capturas=$d --tempos=$T --lutadores=MORROWEN,YSOLDE --roteiro=aproxima,soco,parado:0.7,direto,parado:0.9,chute,parado:0.9,chute_alto,parado:1.1,rasteira,parado:1.3 --roteiro2=parado:99 > $d/log.txt 2>&1
echo "fim $?"; ls $d | wc -l; grep -c "SCRIPT ERROR" $d/log.txt
