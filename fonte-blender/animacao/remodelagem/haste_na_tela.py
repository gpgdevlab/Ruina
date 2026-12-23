"""Alinha a mão que segura uma arma de haste com a ponta que o jogo usa para acertar. O jogo só guarda pontos na tela, então a direção da mão recuperada
em poses.npz é um palpite; aqui ela é refeita com a ponta ("arma") e o cabo ("arma_b") gravados em cada quadro.
uso: python haste_na_tela.py <modelo.blend> <poses.npz> <saida.npz> <folha.json> [folha.json...]"""
import bpy, sys, json, math
import numpy as np
ent, pz, sai = sys.argv[1:4]; J = {}
for f in sys.argv[4:]: J.update(json.load(open(f))["animacoes"])
bpy.ops.wm.open_mainfile(filepath=ent); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); BS = arm.data.bones; C = json.loads(arm["pano_cfg"])["empunha"]
z = np.load(pz); OS = [str(b) for b in z["ossos"]]; IX = {b: i for i, b in enumerate(OS)}; PAI = [IX[BS[b].parent.name] if b in BS and BS[b].parent else -1 for b in OS]; VIVO = [i for i, b in enumerate(OS) if b in BS]
R0 = {i: np.array(BS[OS[i]].matrix_local) for i in VIVO}; m_ = IX["hand_" + C["l"]]; d = np.array(C["d"]); c0 = np.array(C["c"])
def fk(L, tr):
    G = {}
    for i in VIVO:
        p = PAI[i]; m = (R0[i] if p < 0 else np.linalg.inv(R0[p]) @ R0[i]) @ L[i]
        if OS[i] == "pelvis": m = (G[p] if p >= 0 else np.eye(4)) @ m; m[:3, 3] += tr
        elif p >= 0: m = G[p] @ m
        G[i] = m
    return G
def rigido(A): U, _, V = np.linalg.svd(A[:3, :3]); return U @ V
un = lambda v: v / np.linalg.norm(v)
# câmera: ajusta a matriz 3D -> tela com as juntas que já batem
A, B = [], []
for a in ("idle", "cross", "kick_round", "crouch"):
    for k, q in enumerate(J[a]["quadros"]):
        G = fk(z[a + "|L"][k], z[a + "|T"][k])
        for b in ("hand_l", "hand_r", "foot_l", "foot_r", "calf_l", "calf_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r"): A.append([*G[IX[b]][:3, 3], 1]); B.append(q["ossos"][b])
CAM = np.linalg.lstsq(np.array(A), np.array(B), rcond=None)[0].T; erro = np.abs(np.array(A) @ CAM.T - B).max() * 63; X, Y = un(CAM[0, :3]), un(CAM[1, :3]); Z = np.cross(X, Y); print("CAMERA erro máximo %.1f px, escala %.3f %.3f" % (erro, np.linalg.norm(CAM[0, :3]), np.linalg.norm(CAM[1, :3])))
PONTA = max((np.array(v.co) - c0) @ d for o in bpy.data.objects if o.type == "MESH" and C["osso"] in o.vertex_groups for v in o.data.vertices if any(g.group == o.vertex_groups[C["osso"]].index and g.weight > .5 for g in v.groups)); print("ponta %.2f m do meio, mão a %.2f m da ponta" % (PONTA, PONTA - (np.array(C["pc"]) - c0) @ d))
V = {a: np.array([np.subtract(q["ossos"]["arma"], q["ossos"]["arma_b"]) for q in x["quadros"]]) for a, x in J.items() if a + "|L" in z.files and "arma" in x["quadros"][0]["ossos"]}
LT = max(np.linalg.norm(v, axis=1).max() for v in V.values()) * 1.002; fora = {k: z[k].copy() for k in z.files}
for a, v in V.items():
    n = min(len(v), len(z[a + "|L"])); L = fora[a + "|L"]; f = np.sqrt(np.maximum(0, LT ** 2 - (v ** 2).sum(1))); D = np.array([[un(X * v[k][0] + Y * v[k][1] + Z * s * f[k]) for s in (-1, 1)] for k in range(n)])
    lado = np.array([[abs(D[k, s] @ [1, 0, 0] + .12 * (1 if C["l"] == "r" else -1)) for s in (0, 1)] for k in range(n)]) * .15      # de leve: a ponta vai para a frente do corpo, não para fora
    c = lado[0].copy(); P = []
    for k in range(1, n): t = c[:, None] + (1 - np.clip(D[k - 1] @ D[k].T, -1, 1)) * 6; P.append(t.argmin(0)); c = t.min(0) + lado[k]
    s = [int(c.argmin())]
    for p in P[::-1]: s.append(int(p[s[-1]]))
    s = s[::-1]; gira, resto, HS = [], [], []
    for k in range(n):
        G = fk(L[k], z[a + "|T"][k]); g = G[m_]; at = un(rigido(g) @ R0[m_][:3, :3].T @ d); al = D[k, s[k]]; x = np.cross(at, al); c_ = float(at @ al); K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); R = np.eye(3) + K + K @ K / max(1e-6, 1 + c_)
        N = g.copy(); N[:3, :3] = R @ g[:3, :3]; p = PAI[m_]; T = L[k][m_][:3, 3].copy(); L[k][m_] = np.linalg.inv(G[p] @ np.linalg.inv(R0[p]) @ R0[m_]) @ N; L[k][m_][:3, 3] = T; gira.append(math.degrees(math.acos(max(-1, min(1, c_)))))
        # a haste inteira vai para onde o jogo diz que a ponta está; o pano.py leva a mão até ela
        H = np.eye(4); H[:3, :3] = R @ rigido(g) @ R0[m_][:3, :3].T; H[:3, 3] = g[:3, 3] - H[:3, :3] @ R0[m_][:3, 3]; w = np.array(J[a]["quadros"][k]["ossos"]["arma"]) - CAM @ [*(H[:3, :3] @ (c0 + d * (PONTA - .03)) + H[:3, 3]), 1]
        H[:3, 3] += X * w[0] + Y * w[1]; HS.append(H); resto.append(np.linalg.norm(w) * 63)
    fora[a + "|H"] = np.array(HS)
    print("HASTE %-13s mão gira de %3.0f a %3.0f graus | haste anda até %.1f px" % (a, min(gira), max(gira), max(resto)))
np.savez(sai, **fora); print("HASTE OK")
