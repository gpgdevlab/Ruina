#!/bin/bash
cd /root/anim3/ysolde
timeout 900 ~/bvenv/bin/python ysolde_v3.py 2>&1 | grep -E "AVISO|rror|SALVO" | cut -c1-80
timeout 2000 ~/bvenv/bin/python /home/ruina/work/scripts/pixel_render.py -- --id ysolde --out /root/anim3/ysolde/pixel/ysolde --blend /root/anim3/ysolde/anim_v3.blend --actions kick_front,kick_round,victory,crouch_kick,special,hit_low --threads 1 2>&1 | grep -E "AVISO|rror|TEMPO|PIXEL|PACK"
echo RENDER2_FIM
timeout 2500 ~/bvenv/bin/python /home/ruina/work/scripts/rpos_render.py -- --id ysolde --out /root/anim3/ysolde/rpos/ysolde --blend /root/anim3/ysolde/anim_v3.blend --threads 1 2>&1 | grep -E "PIXEL_RENDER|rror|OK|TEMPO"
echo RPOS_FIM
