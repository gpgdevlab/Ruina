"""A tampa do ORLO em cada quadro. Ela só está pousada na boca do pote: quando a cabeça desce de repente a tampa fica para trás, cai e quica.
Nos especiais, na entrada e na vitória ela abre de propósito (ABRE), presa pela borda de trás. O último quadro sempre fecha, para casar com a guarda.
uso: python orlo_tampa.py <modelo.blend> <poses já assentadas.npz> <saida.npz>"""
import bpy, sys, math, json
import numpy as np
ent, pz, sai = sys.argv[1:4]; bpy.ops.wm.open_mainfile(filepath=ent); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); BS = arm.data.bones; inv = np.linalg.inv; QT = json.loads(arm["pano_cfg"])["tampa"].get("abre", 1.)      # quanto a tampa desta roupa pode abrir
Z = dict(np.load(pz)); OS = [str(b) for b in Z["ossos"]]; BASE = [b for b in OS if b != "tampa"]; IX = {b: i for i, b in enumerate(OS)}; R0 = {b.name: np.array(b.matrix_local) for b in BS}
ABRE = {"special": [(0, 0), (3, 12), (5, 38), (8, 10), (11, 0)], "orlo_roda": [(0, 0), (3, 0), (5, 24), (8, 52), (11, 58), (14, 12), (16, 0)], "intro": [(0, 40), (4, 52), (8, 40), (11, 46), (14, 0), (20, 0)],
        "victory": [(0, 0), (4, 6), (8, 50), (12, 58), (17, 44), (22, 48)], "gancho": [(0, 0), (3, 4), (5, 26), (8, 6), (10, 0)], "rola": [(0, 0), (99, 0)]}      # quadro, graus
NOME = "tampa"; B = R0[NOME]; cad = []; b = BS["head"]
while b: cad.insert(0, b.name); b = b.parent
def cabeca(L, T):
    """altura e direção de cima da cabeça no mundo, em cada quadro"""
    H = []
    for X, t in zip(L, T):
        G = np.eye(4); p = None
        for n in cad: G = G @ ((inv(R0[p]) @ R0[n]) if p else R0[n]) @ (X[IX[n]] if n in IX else np.eye(4)); p = n
        M = G @ inv(R0["head"]); q = M @ np.append(B[:3, 3], 1); H.append((q[:3] + t, M[:3, 2]))
    return np.array([h[0] for h in H]), np.array([h[1] for h in H])
for a in [k[:-2] for k in Z if k.endswith("|L")]:
    L = Z[a + "|L"][:, [IX[b] for b in BASE]]; n = len(L); P, U = cabeca(Z[a + "|L"], Z[a + "|T"]); laco = a in ("idle", "crouch", "walk_fwd", "walk_back"); E = np.tile(np.eye(4), (n, 1, 1, 1)); x = v = 0.; ang = np.zeros(n)
    for passe in range(3 if laco else 1):
        for k in range(n):
            i0, i1, i2 = ((k - 2) % n, (k - 1) % n, k) if laco else (max(0, k - 2), max(0, k - 1), k); ac = (P[i2] - 2 * P[i1] + P[i0]) @ U[k]; v = v * .72 - .20 * max(.25, U[k][2]) - ac * 2.8; x += v      # peso fecha, tranco abre
            if a[:4] == "walk" and k in (1, 1 + n // 2): v += .42      # chacoalha a cada pisada
            if a == "idle" and k == 9: v += .44
            if x < 0: x, v = 0., (-v * .38 if v < -.12 else 0.)
            if x > .50: x, v = .50, min(v, 0.)
            ang[k] = x
    for k in range(n):
        fim = 1. if laco or a in ("jump", "jump_kick", "jump_punch", "victory", "knockdown") else min(1., (n - 1 - k) / 2); g = ang[k] * fim
        if a in ABRE: g = max(g * .4, math.radians(np.interp(k, *zip(*ABRE[a]))))
        g *= QT; c, s = math.cos(-g), math.sin(-g); M = np.eye(4); M[:3, :3] = [[1, 0, 0], [0, c, -s], [0, s, c]]; M[2, 3] = .012 * min(1, g * 3); Q = np.eye(4); Q[:3, 3] = B[:3, 3]; E[k, 0] = inv(B) @ Q @ M @ inv(Q) @ B
    Z[a + "|L"] = np.concatenate([L, E], 1); print("TAMPA %-12s" % a, " ".join("%2d" % math.degrees(x) for x in ang))
Z["ossos"] = np.array(BASE + [NOME]); np.savez_compressed(sai, **Z); print("TAMPA OK")
