"""HEXAGOR rolando para trás ao levantar. Usa a conta de ../remodelagem/rola.py nas poses que já estão no modelo (caído, agachado, guarda) e grava a ação "rola".
uso: python rola.py <hexagor pronto.blend> <saida.blend>      (serve para a normal e para cada forma: hexagor_fossil.blend...)
Depois: pixel_render.py --actions rola --nopack 1 e formas_folhas.py, como nas outras ações."""
import sys, os, subprocess, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(AQUI, "..", "novos_20_12")]
import bpy, numpy as np
from mathutils import Matrix
import golpes_hexagor as PZ
ENT, SAI = sys.argv[1:3]; TMP = tempfile.mkdtemp(); bpy.ops.wm.open_mainfile(filepath=ENT); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); sc = bpy.context.scene; BS = arm.data.bones; PB = arm.pose.bones
R = {b.name: np.array(b.matrix_local) for b in BS}; OS = [b.name for b in BS]; Z = {"ossos": np.array(OS)}; inv = np.linalg.inv
def usa(nome): a = bpy.data.actions[nome]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]; return (int(round(a.frame_range[1])) + 1) // 2
for nome in ("knockdown", "crouch", "idle"):
    L, T = [], []
    for g in range(usa(nome)):
        sc.frame_set(1 + 2 * g); M = {b: np.array(PB[b].matrix) for b in OS}; q = []
        for b in OS:
            p = BS[b].parent; base = (M[p.name] @ inv(R[p.name]) if p else np.eye(4)) @ R[b]; x = inv(base) @ M[b]
            if b == "pelvis": T.append(M[b][:3, 3] - base[:3, 3]); x[:3, 3] = 0
            q.append(x)
        L.append(q)
    Z[nome + "|L"], Z[nome + "|T"] = np.array(L), np.array(T)
np.savez(TMP + "/p.npz", **Z)
# joelheira e barriga grossas: encolhe menos que os outros
subprocess.run([sys.executable, "-B", os.path.join(AQUI, "..", "remodelagem", "rola.py"), os.path.abspath(ENT), TMP + "/p.npz", TMP + "/r.npz", "coxa=100", "joelho=108"], check=True)
z = np.load(TMP + "/r.npz"); L, T = z["rola|L"], z["rola|T"]; n = len(L)
if "rola" in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions["rola"])
act = bpy.data.actions.new("rola"); act.use_fake_user = True; arm.animation_data.action = act
for pb in PB: pb.matrix_basis.identity()
for g in range(n):
    G = {}
    for i, b in enumerate(OS):
        p = BS[b].parent; base = (G[p.name] @ inv(R[p.name]) if p else np.eye(4)) @ R[b]; G[b] = base @ L[g][i]
        if b == "pelvis": G[b][:3, 3] += T[g]
        PB[b].matrix_basis = Matrix((inv(base) @ G[b]).tolist())
        for c in ("location", "rotation_quaternion", "scale"): PB[b].keyframe_insert(c, frame=1 + 2 * g, group=b)
# bocas, asas (deitadas enquanto as costas estão no chão), fitas e altura: as mesmas regras das outras ações. O pé só se apoia depois que ele já rolou
PZ.ASAS["rola"] = [(0, 1), (6, 1), (8, .5), (10, 0)]; pe = PZ.apoia
PZ.apoia = lambda PB_, pecas, b: pe(PB_, pecas, b) if sc.frame_current >= 1 + 2 * 7 else None
PZ.depois(arm, ["rola"]); arm.animation_data.action = bpy.data.actions["idle"]; arm.animation_data.action_slot = bpy.data.actions["idle"].slots[0]
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SAI), compress=True); print("ROLA HEXAGOR", n, "quadros")
