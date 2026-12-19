#!/bin/bash
# uso: capturar.sh <pasta_saida>   (na cópia do jogo, Solennar x Odrane, roteiro com os 5 golpes)
d=$1; rm -rf $d; mkdir -p $d
T=$(python3 -c "print(','.join('%.2f'%(2.0+i*0.067) for i in range(150)))")
cd /root/anim3/jogo_solennar && timeout 300 xvfb-run -a -s "-screen 0 1440x810x24" ~/godot/Godot_v4.8-stable_linux.x86_64 --rendering-driver opengl3 --fixed-fps 60 --path . res://scenes/main.tscn -- --capturas=$d --tempos=$T --lutadores=SOLENNAR,ODRANE --roteiro=parado:0.5,soco:1.0,parado:0.4,direto:1.3,parado:0.4,chute:1.3,parado:0.4,chute_alto:1.4,parado:0.4,rasteira:1.6,parado:5 --roteiro2=parado:30 > $d/log.txt 2>&1
grep -c "SCRIPT ERROR" $d/log.txt; ls $d | wc -l
