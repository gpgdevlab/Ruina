"""Procura, em todos os quadros, o que atravessa o casaco do CÁSSIO. uso: python fura.py <cassio.blend> [ações]
Conta quantos pedacinhos do pano (cerca de 1 cm² cada) são cortados pela malha da perna, da mão ou da arma. Perna que sai pela
abertura da frente não conta, porque não corta nada. Até uns 6 pedacinhos não aparecem no sprite (menos de 1 pixel)."""
import bpy, sys
import numpy as np
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); so = sys.argv[2].split(",") if len(sys.argv) > 2 else None; sc = bpy.context.scene; D = bpy.data.objects
arm.animation_data_create()
co = D["Corpo"]; nm = [g.name for g in co.vertex_groups]; dono = np.array([nm[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in co.data.vertices])
fc = [tuple(p.vertices) for p in co.data.polygons]; eh = lambda f, *c: any(dono[f[0]].startswith(x) for x in c)
F_PERNA = [f for f in fc if eh(f, "thigh_", "calf_", "foot_", "ball_")]; F_MAO = [f for f in fc if eh(f, "hand_", "index", "middle", "ring", "pinky")]
cas = D["sobretudo"]; mt = np.array([p.material_index for p in cas.data.polygons]); FF = [tuple(p.vertices) for p in cas.data.polygons]; w = np.array([a.value for a in cas.data.attributes["pano_w"].data]); fora = [f for f, m in zip(FF, mt) if m == 0 and w[list(f)].min() > .15]
def pts(o, ev): m = o.evaluated_get(ev).data; a = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", a); return a.reshape(-1, 3)
for a in sorted(x.name for x in bpy.data.actions if not x.name.startswith("_") and (so is None or x.name in so)):
    ac = bpy.data.actions[a]; arm.animation_data.action = ac; arm.animation_data.action_slot = ac.slots[0]; n = int(ac.frame_range[1] + 1) // 2; res = {"perna": [], "mão": [], "arma": []}
    for k in range(n):
        sc.frame_set(1 + 2 * k); ev = bpy.context.evaluated_depsgraph_get(); C = pts(cas, ev); T = BVHTree.FromPolygons([tuple(p) for p in C], fora); Q = pts(co, ev); arma = pts(D["pistola"], ev); usa = np.ptp(arma, axis=0).max() > .05
        cruza = lambda P, F: {x for x, _ in T.overlap(BVHTree.FromPolygons([tuple(p) for p in P], F))}; pol = lambda o: [tuple(p.vertices) for p in o.data.polygons]
        res["perna"].append(len(set.union(cruza(Q, F_PERNA), *(cruza(pts(D[x], ev), pol(D[x])) for x in ("calca", "calcal", "calcar", "sapatol", "sapator") if x in D))))
        res["mão"].append(len(cruza(Q, F_MAO))); res["arma"].append(len(cruza(arma, pol(D["pistola"]))) if usa else 0)
    print("FURA %-12s" % a, "  ".join("%s %s" % (t, "ok" if max(r) <= 6 else "%d (quadro %d; %d quadros)" % (max(r), r.index(max(r)), sum(x > 6 for x in r))) for t, r in res.items()), flush=True)
