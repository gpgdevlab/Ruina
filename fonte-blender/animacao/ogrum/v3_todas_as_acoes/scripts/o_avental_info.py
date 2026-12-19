import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/ogrum/o_final.blend")
arm = bpy.data.objects["Ogrum"]
for b in ("pelvis","spine_01","thigh_l","thigh_r","calf_l"):
    print(b, tuple(round(x,3) for x in arm.data.bones[b].head_local), tuple(round(x,3) for x in arm.data.bones[b].tail_local))
for name in ("Avental","Tachas","Cinto","Body"):
    o = bpy.data.objects[name]
    me = o.data
    co = np.array([o.matrix_world @ v.co for v in me.vertices])
    print(name, "min", co.min(0).round(3), "max", co.max(0).round(3), o.matrix_world.translation)
    gn = {g.index:g.name for g in o.vertex_groups}
    dom = {}
    import collections
    bins = collections.defaultdict(collections.Counter)
    for v,c in zip(me.vertices, co):
        if not v.groups: continue
        g = max(v.groups, key=lambda g:g.weight)
        bins[round(c[2],1)][gn[g.group]] += 1
    if name in ("Avental","Tachas","Cinto"):
        for z in sorted(bins): print("  z",z, dict(bins[z].most_common(4)))
