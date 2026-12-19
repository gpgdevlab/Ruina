#!/bin/bash
cd /root/anim3/ysolde
until grep -q RPOS_FIM run2.log; do sleep 10; done
timeout 900 ~/bvenv/bin/python ysolde_v3.py 2>&1 | grep -E "AVISO|rror|SALVO" | cut -c1-80
A=kick_front,kick_round,crouch_kick
timeout 1500 ~/bvenv/bin/python /home/ruina/work/scripts/pixel_render.py -- --id ysolde --out /root/anim3/ysolde/pixel/ysolde --blend /root/anim3/ysolde/anim_v3.blend --actions $A --threads 1 2>&1 | grep -E "AVISO|rror|TEMPO|PIXEL|PACK"
timeout 1500 ~/bvenv/bin/python /home/ruina/work/scripts/rpos_render.py -- --id ysolde --out /root/anim3/ysolde/rpos/ysolde --blend /root/anim3/ysolde/anim_v3.blend --actions $A --threads 1 2>&1 | grep -E "PIXEL_RENDER|rror|OK|TEMPO"
echo RUN3_FIM
./fechar.sh
