"""Poses da forma de lobo do VARKO, com as ferramentas. A animação do varko_lobo.blend antigo já bate com o jogo (0 px de erro), mas o cabo da
serra e o da marreta passavam pelo pulso: aqui eles vão para a palma e a mão gira o mínimo para fechar em volta.
uso: python varko_poses.py <varko_lobo.blend antigo> <modelo novo do lobo.blend> <poses.npz do jogo> <saida.npz>"""
import bpy, sys, json, math
import numpy as np
ant, novo, pz, sai = sys.argv[1:5]
bpy.ops.wm.open_mainfile(filepath=novo); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); PALMA = {l: [np.array(x) for x in v] for l, v in json.loads(arm["pano_cfg"])["cabo_na_palma"].items()}; Rm = {l: np.array(arm.data.bones["hand_" + l].matrix_local)[:3, :3] for l in "lr"}
z = np.load(pz); OJ = [str(b) for b in z["ossos"]]; bpy.ops.wm.open_mainfile(filepath=ant); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); arm.animation_data_create(); BS = arm.data.bones
OSSOS = OJ + [b.name for b in BS if b.name not in OJ and b.name != "manto"]; IX = {b: i for i, b in enumerate(OSSOS)}; R0 = [np.array(BS[b].matrix_local) for b in OSSOS]; PAI = [IX[BS[b].parent.name] if BS[b].parent else -1 for b in OSSOS]
def fk(L, tr):
    G = []
    for i, b in enumerate(OSSOS[:len(L)]):
        p = PAI[i]; m = (R0[i] if p < 0 else G[p] @ np.linalg.inv(R0[p]) @ R0[i]) @ L[i]; m = m.copy()
        if b == "pelvis": m[:3, 3] += tr
        G.append(m)
    return G
def gira(a, b): v = np.cross(a, b); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / max(1e-6, 1 + a @ b)
y, t = math.radians(-70), math.radians(6); d = np.array([math.sin(y) * math.cos(t), -math.cos(y) * math.cos(t), math.sin(t)])      # direção da câmera do sprite
CABO = {"lobo_serra": "srr_cano", "lobo_marreta": "mar_cabo"}; S = {"ossos": np.array(OSSOS)}
for a in sorted(bpy.data.actions, key=lambda a: a.name):
    ANDA = {}; LJ, TJ = z[a.name + "|L"], z[a.name + "|T"]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]; LL, TT = [], []
    for k in range(len(LJ)):
        bpy.context.scene.frame_set(1 + 2 * k); P = arm.pose.bones; L = [np.array(P[b].matrix_basis) for b in OSSOS]; W = {b: np.array(P[b].matrix) for b in OSSOS}
        for i, b in enumerate(OSSOS):
            if b in OJ: L[i] = L[i].copy(); L[i][:3, 3] = 0
        tr = W["pelvis"][:3, 3] - fk(L, np.zeros(3))[IX["pelvis"]][:3, 3]; dp = fk(LJ[k], TJ[k])[OJ.index("pelvis")][:3, 3] - W["pelvis"][:3, 3]; dp -= d * (dp @ d); FER = [b for b in OSSOS if b[:4] in ("srr_", "cor_", "mar_", "gar_")]; M = {b: W[b].copy() for b in FER}
        if a.name in CABO:
            c = W[CABO[a.name]]; e = c[:3, 1] / (np.linalg.norm(c[:3, 1]) + 1e-9); H = W["hand_r"][:3, :3] / np.linalg.norm(W["hand_r"][:3, :3], axis=0); pc, la = PALMA["r"]; X = H @ Rm["r"].T; g = X @ la; e_ = e if g @ e > 0 else -e
            if np.linalg.norm(c[:3, 0]) > .3: X = gira(g, e_) @ X      # só quando a ferramenta está na mão
            p = W["hand_r"][:3, 3] + X @ pc; o = c[:3, 3] + e * ((p - c[:3, 3]) @ e); i, q = IX["hand_r"], PAI[IX["hand_r"]]; m = np.eye(4); m[:3, :3] = (np.linalg.inv(W[OSSOS[q]] @ np.linalg.inv(R0[q]) @ R0[i])[:3, :3]) @ X @ Rm["r"]; L[i] = m
            ANDA[k] = p - o
        if a.name == "lobo_corrente":
            p = W["hand_r"][:3, :3] / np.linalg.norm(W["hand_r"][:3, :3], axis=0) @ Rm["r"].T @ PALMA["r"][0]
            for n in range(10): M["cor_%d" % n][:3, 3] += p * (1 - n / 10)
        for b in FER: M[b][:3, 3] += dp; L[IX[b]] = np.linalg.inv(R0[IX[b]]) @ M[b]
        LL.append(L); TT.append(tr + dp)
    if ANDA:      # nos quadros em que a ferramenta ainda se monta no ar vale o ajuste do quadro bom mais perto (senão ela pula)
        bom = [k for k, v in ANDA.items() if np.linalg.norm(v) < .13]
        for k in ANDA:
            v = ANDA[min(bom, key=lambda j: abs(j - k))]
            for b in FER: LL[k][IX[b]] = np.linalg.inv(R0[IX[b]]) @ (np.array([[1, 0, 0, v[0]], [0, 1, 0, v[1]], [0, 0, 1, v[2]], [0, 0, 0, 1]]) @ R0[IX[b]] @ LL[k][IX[b]])
        print(a.name, "cabo na palma: andou", ["%.0f cm" % (np.linalg.norm(ANDA[k]) * 100) for k in bom], "nos quadros", bom)
    S[a.name + "|L"], S[a.name + "|T"] = np.array(LL), np.array(TT)
np.savez(sai, **S); print("POSES DO LOBO OK")
