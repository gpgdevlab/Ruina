"""esticamento das arestas (comprimento no quadro / no repouso) das roupas, todas as ações, quadros dos sprites.
Também confere o comprimento dos ossos (cabeça->cauda no mundo) contra o repouso e se há chave de escala.
uso: ~/bvenv/bin/python estica.py -- <blend> [acoes]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
only = a[1].split(",") if len(a) > 1 else None
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
MESH = ["Petalas", "C_ombro0_l", "C_ombro0_r", "C_ombro1_l", "C_ombro1_r", "Penugem"]
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
def coords(o):
    e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
    c = np.empty(n * 3); me.vertices.foreach_get("co", c); e.to_mesh_clear(); return c.reshape(-1, 3)
E = {}
for m in MESH:
    o = bpy.data.objects[m]; E[m] = np.array([e.vertices[:] for e in o.data.edges])
arm.data.pose_position = "REST"; dg.update()
L0 = {}
for m in MESH:
    c = coords(bpy.data.objects[m]); L0[m] = np.linalg.norm(c[E[m][:, 0]] - c[E[m][:, 1]], axis=1) + 1e-6
arm.data.pose_position = "POSE"
blen0 = {b.name: b.length for b in arm.data.bones}
res = {m: [] for m in MESH}; bone_bad = 0; scale_keys = 0
for act in sorted(bpy.data.actions, key=lambda x: x.name):
    if only and act.name not in only: continue
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    cb = action_get_channelbag_for_slot(act, act.slots[0])
    scale_keys += sum(1 for c in cb.fcurves if c.data_path.endswith(".scale"))
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    for f in range(f0, f1 + 1, 2):
        sc.frame_set(f); dg.update()
        for pb in arm.pose.bones:
            l = (pb.tail - pb.head).length
            if abs(l / blen0[pb.name] - 1) > 0.03: bone_bad += 1
        for m in MESH:
            c = coords(bpy.data.objects[m]); r = np.linalg.norm(c[E[m][:, 0]] - c[E[m][:, 1]], axis=1) / L0[m]
            res[m].append((np.percentile(r, 99.5), r.max(), act.name, (f - f0) // 2))
print("OSSOS fora de 3%:", bone_bad, " chaves de escala:", scale_keys, " inherit_scale:", {b.inherit_scale for b in arm.data.bones})
for m in MESH:
    v = res[m]; p = max(v, key=lambda x: x[0]); mx = max(v, key=lambda x: x[1])
    print(f"ESTICA {m:11s} pior 99,5% {p[0]:4.1f}x ({p[2]} q{p[3]})   pior máximo {mx[1]:5.1f}x ({mx[2]} q{mx[3]})")
