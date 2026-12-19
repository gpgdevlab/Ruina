import bpy, numpy as np, collections
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/quillon/anim.blend")
for on in ("Shell","Body"):
    ob=bpy.data.objects[on]; names=[g.name for g in ob.vertex_groups]
    neg=0; band=collections.Counter(); bandn=0; rig=0
    zs=[]
    for v in ob.data.vertices:
        z=v.co.z
        ws={names[g.group]:g.weight for g in v.groups}
        if any(w<0 for w in ws.values()): neg+=1
        if 0.70<=z<=0.97:
            bandn+=1
            dom=max(ws,key=ws.get) if ws else None
            band[dom]+=1
            if ws and max(ws.values())>0.95: rig+=1
    print(on, "neg",neg,"band",bandn,"rigid",rig, band.most_common(8))
    # mesh world matrix?
    print(ob.matrix_world)
