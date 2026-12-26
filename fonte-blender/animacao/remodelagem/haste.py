"""Confere se a haste de uma arma comprida passa por dentro do corpo, quadro a quadro. Zero é o certo; o que sobrar, olhar na imagem (perto da barra de um tecido aberto a conta erra o lado).
uso: python haste.py <modelo.blend com as ações> [ação,ação]"""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); so = sys.argv[2].split(",") if len(sys.argv) > 2 else None; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); sc = bpy.context.scene
for o in bpy.data.objects:
    if o.type == "MESH" and o.name not in ("Corpo", "lanca", "arco", "faca", "cabeca"): o.hide_viewport = True
co, la, ca = (bpy.data.objects[n] for n in ("Corpo", next(a for a in ("lanca", "arco", "faca") if a in bpy.data.objects), "cabeca")); G = {g.index: g.name for g in co.vertex_groups}
dono = np.array([G[max(v.groups, key=lambda x: x.weight).group] if v.groups else "" for v in co.data.vertices]); ok = np.array([d[:5] in ("spine", "pelvi", "thigh", "clavi", "neck_", "calf_", "head") for d in dono])
F = [tuple(p.vertices) for p in co.data.polygons if ok[list(p.vertices)].all()]; tot = {}
for ac in sorted(bpy.data.actions, key=lambda a: a.name):
    if so and ac.name not in so or ac.name.startswith("_"): continue
    arm.animation_data_create(); arm.animation_data.action = ac
    try: arm.animation_data.action_slot = ac.slots[0]
    except Exception: pass
    r = []; a, b = map(int, ac.frame_range)
    for f in range(a, b + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); T = BVHTree.FromPolygons([co.evaluated_get(dg).data.vertices[i].co.copy() for i in range(len(co.data.vertices))], F)
        e = la.evaluated_get(dg).data; A, B = (sum((e.vertices[i].co for i in k), Vector()) / 9 for k in (range(9), range(99, 108)))      # os dois topos do tubo da haste
        d = (B - A); L = d.length; d /= L; n = 0; fundo = 0
        for s in np.arange(0, L, .01):
            p = A + d * s; q, no, _, di = T.find_nearest(p)
            if (p - q).dot(no) < 0 and di > .004 or di < .010: n += 1; fundo = max(fundo, di if (p - q).dot(no) < 0 else 0)
        r.append((f, n, round(fundo * 100, 1)))
    pior = max(r, key=lambda x: x[1]); print("HASTE %-14s quadros dentro %2d/%2d  pior: quadro %d, %d cm dentro, %.1f cm fundo" % (ac.name, sum(x[1] > 3 for x in r), len(r), *pior))
