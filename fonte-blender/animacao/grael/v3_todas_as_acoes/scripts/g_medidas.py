import bpy,sys
sys.path.insert(0,"/root/fb")
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/grael/g_final.blend")
arm=bpy.data.objects["Grael"]
B=arm.data.bones
for n in ["pelvis","spine_03","neck_01","head","clavicle_r","upperarm_r","lowerarm_r","hand_r","upperarm_l","thigh_r","calf_r","foot_r","ball_r","chain_r_1","chain_r_2","chain_r_5"]:
    b=B[n]; print(n, tuple(round(x,3) for x in b.head_local), tuple(round(x,3) for x in b.tail_local), round(b.length,3), b.parent.name if b.parent else None)
# bounding of head metal mesh
import numpy as np
for on in ["Grael_Metal","Grael_Tabardo","Grael_Corrente","Grael_Capelete"]:
    o=bpy.data.objects[on]; co=np.array([v.co for v in o.data.vertices]); M=np.array(o.matrix_world)
    w=co@M[:3,:3].T+M[:3,3]; print(on,"min",w.min(0).round(3),"max",w.max(0).round(3))
    vg={g.index:g.name for g in o.vertex_groups}; cnt={}
    for v in o.data.vertices:
        for g in v.groups:
            if g.weight>0.05: cnt[vg[g.group]]=cnt.get(vg[g.group],0)+1
    print("  grupos",sorted(cnt.items(),key=lambda x:-x[1])[:12])
