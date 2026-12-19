#!/bin/bash
cd /root/anim3/ysolde
timeout 900 ~/bvenv/bin/python ysolde_v3.py 2>&1 | grep -E "AVISO|rror|SALVO" | cut -c1-80
timeout 1500 ~/bvenv/bin/python /home/ruina/work/scripts/pixel_render.py -- --id ysolde --out /root/anim3/ysolde/pixel/ysolde --blend /root/anim3/ysolde/anim_v3.blend --actions crouch_kick --threads 1 2>&1 | grep -E "AVISO|rror|TEMPO|PIXEL|PACK"
timeout 1500 ~/bvenv/bin/python /home/ruina/work/scripts/rpos_render.py -- --id ysolde --out /root/anim3/ysolde/rpos/ysolde --blend /root/anim3/ysolde/anim_v3.blend --actions crouch_kick --threads 1 2>&1 | grep -E "PIXEL_RENDER|rror|OK|TEMPO"
./fechar.sh
cd /root/anim3/jogo_ysolde && timeout 600 ~/godot/Godot_v4.8-stable_linux.x86_64 --headless --path . --import > /root/anim3/ysolde/import2.log 2>&1
timeout 900 ~/godot/Godot_v4.8-stable_linux.x86_64 --headless --fixed-fps 60 --path . res://scenes/main.tscn -- --soak=3 --lutadores=YSOLDE,QUILLON > /root/anim3/ysolde/soak_QUILLON.log 2>&1
echo RUN4_FIM
