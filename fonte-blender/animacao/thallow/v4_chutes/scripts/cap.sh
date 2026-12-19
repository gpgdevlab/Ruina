#!/bin/bash
# uso: cap.sh <pasta> <tempos> [--caixas]
cd /root/anim4/jogo_thallow; mkdir -p $1; rm -f $1/cap_*.png
timeout 400 xvfb-run -a -s "-screen 0 1440x810x24" ~/godot/Godot_v4.8-stable_linux.x86_64 --rendering-driver opengl3 --fixed-fps 60 --path . res://scenes/main.tscn -- --capturas=$1 --tempos=$2 --lutadores=THALLOW,ISKRA --roteiro=aproxima,soco,parado:0.7,direto,parado:0.7,chute,parado:0.7,chute_alto,parado:0.7,rasteira,parado:3 --roteiro2=parado:30 $3 > $1/log.txt 2>&1
grep -c "SCRIPT ERROR" $1/log.txt
