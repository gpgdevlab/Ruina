import bpy, sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
for name in ("Algas", "Cinto", "Pesos", "Traje"):
    o = bpy.data.objects[name]; vg = {g.index: g.name for g in o.vertex_groups}
    tot = {}; single = 0
    for v in o.data.vertices:
        gs = [(vg[g.group], g.weight) for g in v.groups if g.weight > 0.01]
        if len(gs) == 1: single += 1
        for n, w in gs: tot[n] = tot.get(n, 0) + w
    print(name, len(o.data.vertices), "um osso só:", single, sorted(tot.items(), key=lambda x: -x[1])[:6])
