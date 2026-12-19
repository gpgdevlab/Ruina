import bpy
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/iskra/anim_jogo.blend")
for o in bpy.data.objects:
    if o.type!="MESH": continue
    cnt={}
    for p in o.data.polygons: cnt[p.material_index]=cnt.get(p.material_index,0)+1
    print(o.name,[(o.data.materials[i].name if o.data.materials[i] else None,c) for i,c in sorted(cnt.items())])
    vg={g.name:0 for g in o.vertex_groups}
    names=[g.name for g in o.vertex_groups]
    for v in o.data.vertices:
        if v.groups:
            g=max(v.groups,key=lambda g:g.weight); vg[names[g.group]]+=1
    print("   ",sorted([(k,c) for k,c in vg.items() if c],key=lambda x:-x[1])[:14])
