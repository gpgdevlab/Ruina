import bpy,sys,numpy as np
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/thallow/t_anim.blend")
for on in ['Thallow_Sombra','Thallow_Tiras']:
    o=bpy.data.objects[on]; me=o.data; names={g.index:g.name for g in o.vertex_groups}
    V=np.array([tuple(o.matrix_world@v.co) for v in me.vertices])
    print(on, V.min(0).round(3), V.max(0).round(3), len(me.polygons), 'islands?')
    # lowest 30 verts
    idx=np.argsort(V[:,2])[:15]
    for i in idx:
        v=me.vertices[i]; gs=sorted([(names[g.group],round(g.weight,2)) for g in v.groups],key=lambda x:-x[1])[:3]
        print('  low',i,V[i].round(3),gs)
    # most back (+Y)
    idx=np.argsort(-V[:,1])[:8]
    for i in idx:
        v=me.vertices[i]; gs=sorted([(names[g.group],round(g.weight,2)) for g in v.groups],key=lambda x:-x[1])[:3]
        print('  back',i,V[i].round(3),gs)
