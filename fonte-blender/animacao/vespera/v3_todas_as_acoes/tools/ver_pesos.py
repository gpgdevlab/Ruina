import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/vespera/v_final.blend")
for name in ["Petalas","C_ombro0_l","C_ombro1_l","Penugem","C_cinta","Asas"]:
    o=bpy.data.objects[name]; me=o.data
    co=np.array([o.matrix_world@v.co for v in me.vertices])
    gn={g.index:g.name for g in o.vertex_groups}
    stats={}; nsingle=0
    for v in me.vertices:
        ws=[(gn[g.group],round(g.weight,2)) for g in v.groups if g.weight>0.01]
        if len(ws)==1: nsingle+=1
        for n,w in ws: stats[n]=stats.get(n,0)+1
    print(name, len(me.vertices), "min",co.min(0).round(3),"max",co.max(0).round(3),"single",nsingle, sorted(stats.items(),key=lambda x:-x[1])[:10])
    if name=="Petalas":
        import collections
        # sample weights by z bands
        for z0 in np.linspace(co[:,2].min(), co[:,2].max(), 6):
            idx=[i for i in range(len(co)) if abs(co[i,2]-z0)<0.03][:3]
            for i in idx: print("  z%.2f x%.2f y%.2f"%tuple(co[i][[2,0,1]]), [(gn[g.group],round(g.weight,2)) for g in me.vertices[i].groups])
        print(" loose parts?", len(me.polygons))
arm=bpy.data.objects["Vespera"]
for b in ["pelvis","thigh_l","thigh_r","calf_l","spine_03","clavicle_r","upperarm_r","wing_root_r"]:
    bb=arm.data.bones[b]; print(b, tuple(round(x,3) for x in bb.head_local), tuple(round(x,3) for x in bb.tail_local))
