"""Grava em cada quadro a ponta ("arma") e o cabo ("arma_b") de uma arma de haste que tem osso próprio, para o jogo saber onde o golpe acerta.
Serve para ações novas (o gancho) e para as antigas quando a pose mudou. uso: python ponta_da_haste.py <animado.blend> <pasta render> <ação,ação ou "" para todas do render>"""
import bpy, sys, json, os
import numpy as np
ent, pasta, acao = sys.argv[1:4]; bpy.ops.wm.open_mainfile(filepath=ent); sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); C = json.loads(arm["pano_cfg"])["empunha"]
c0, d = np.array(C["c"]), np.array(C["d"]); T = [(np.array(v.co) - c0) @ d for o in bpy.data.objects if o.type == "MESH" and C["osso"] in o.vertex_groups for v in o.data.vertices if any(g.group == o.vertex_groups[C["osso"]].index and g.weight > .5 for g in v.groups)]
R = np.linalg.inv(np.array(arm.data.bones[C["osso"]].matrix_local))
for acao in acao.split(",") if acao else sorted(f[:-5] for f in os.listdir(pasta + "/meta") if f[:-5] in bpy.data.actions):
    ac = bpy.data.actions[acao]; arm.animation_data.action = ac
    if hasattr(ac, "slots") and ac.slots: arm.animation_data.action_slot = ac.slots[0]
    f = "%s/meta/%s.json" % (pasta, acao); J = json.load(open(f)); P, Q, H = [], [], []
    for q in J["quadros"]:
        sc.frame_set(int(q["src"])); bpy.context.view_layer.update(); W = np.array(arm.matrix_world)
        for b in ("hand_l", "hand_r", "foot_l", "foot_r", "calf_l", "calf_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r"): P.append([*(W @ np.array([*arm.pose.bones[b].head, 1]))[:3], 1]); Q.append(q["ossos"][b])
        H.append([W @ np.array(arm.pose.bones[C["osso"]].matrix) @ R @ np.array([*(c0 + d * x), 1]) for x in (max(T) - .03, min(T) + .02)])
    CAM = np.linalg.lstsq(np.array(P), np.array(Q), rcond=None)[0].T; print("câmera, erro máximo %.2f px" % (np.abs(np.array(P) @ CAM.T - Q).max() * 63))
    for q, (a, b) in zip(J["quadros"], H): q["ossos"]["arma"] = [round(float(x), 4) for x in CAM @ a]; q["ossos"]["arma_b"] = [round(float(x), 4) for x in CAM @ b]
    json.dump(J, open(f, "w")); print("PONTA OK", acao, [q["ossos"]["arma"] for q in J["quadros"]])
