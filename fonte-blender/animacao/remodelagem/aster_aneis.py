"""Os anéis do astrolábio do Aster em cada quadro: giroscópio com atraso. Quando a cabeça vira, eles ficam um pouco para trás e voltam balançando;
nos golpes que dão a volta e nos especiais giram de verdade, sempre um número inteiro de voltas, para o último quadro casar com a guarda.
Nas skins, "gira" (em cfg["aneis"]) diz em volta de que eixo a peça roda.
uso: python aster_aneis.py <modelo.blend> <poses já assentadas.npz> <saida.npz>"""
import bpy, sys, json, math
import numpy as np
ent, pz, sai = sys.argv[1:4]; bpy.ops.wm.open_mainfile(filepath=ent); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); BS = arm.data.bones; CFG = json.loads(arm["pano_cfg"])["aneis"]; inv = np.linalg.inv
Z = dict(np.load(pz)); OS = [str(b) for b in Z["ossos"]]; BASE = [b for b in OS if b not in ("anel_a", "anel_b")]; IX = {b: i for i, b in enumerate(OS)}; R0 = {b.name: np.array(b.matrix_local) for b in BS}
VOLTAS = {"special": (2, 14, 2, -3), "aster_marca": (3, 12, 1, -1), "aster_volta": (0, 10, 2, -2), "cross": (1, 13, 1, -1), "crouch_kick": (1, 10, 1, -1), "intro": (4, 18, 2, -1), "victory": (3, 18, 1, -2)}      # do quadro, ao quadro, voltas de cada anel
def rot(e, g): e = np.asarray(e, float) / np.linalg.norm(e); K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]]); return np.eye(3) + math.sin(g) * K + (1 - math.cos(g)) * K @ K
def cabeca(L):
    """giro da cabeça no mundo, em cada quadro"""
    cad = []; b = BS["head"]
    while b: cad.insert(0, b.name); b = b.parent
    R = []
    for X in L:
        G = np.eye(4); p = None
        for n in cad: G = G @ ((inv(R0[p]) @ R0[n]) if p else R0[n]) @ (X[IX[n]] if n in IX else np.eye(4)); p = n
        R.append(G[:3, :3] @ R0["head"][:3, :3].T)
    return R
s3 = lambda u: (lambda u: u * u * (3 - 2 * u))(min(1., max(0., u)))
for a in [k[:-2] for k in Z if k.endswith("|L")]:
    L = Z[a + "|L"][:, [IX[b] for b in BASE]]; H = cabeca(Z[a + "|L"]); n = len(L); laco = a in ("idle", "crouch", "walk_fwd", "walk_back"); E = np.tile(np.eye(4), (n, 2, 1, 1)); x = np.zeros((2, 2)); v = np.zeros((2, 2)); ANG = np.zeros((n, 2, 2))
    for passe in range(3 if laco else 1):      # mola com freio: x = quanto cada anel tomba (em volta de X e de Y da cabeça)
        for k in range(n):
            q = k - 1 if k or laco else 0; D = H[k] @ H[q].T; w = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0]]) / 2      # quanto a cabeça girou desde o quadro anterior
            for i, (mola, freio) in enumerate(((.34, .50), (.50, .42))): v[i] = v[i] * (1 - freio) - x[i] * mola - np.clip(w, -.5, .5) * .55; x[i] = np.clip(x[i] + v[i], -.5, .5)
            ANG[k] = x
    for k in range(n):
        fim = 1. if laco else s3((n - 1 - k) / 3); u, na, nb = 0., 0, 0
        if a in VOLTAS: q0, q1, na, nb = VOLTAS[a]; u = s3((k - q0) / (q1 - q0))
        elif laco: f = 2 * math.pi * k / n; fim = 1.
        for i, (nome, e, voltas) in enumerate((("anel_a", CFG["a"], na), ("anel_b", CFG["b"], nb))):
            bal = .10 * math.sin(2 * math.pi * k / n + 1.9 * i) if a == "idle" else 0.
            M = np.eye(4); M[:3, :3] = rot((1, 0, 0), (ANG[k, i, 0] * fim + bal)) @ rot((0, 1, 0), ANG[k, i, 1] * fim) @ rot(CFG.get("gira", ((1, 0, 0), (0, 0, 1))[i]), 2 * math.pi * voltas * u) @ rot(e, 0); B = R0[nome]; P = np.eye(4); P[:3, 3] = B[:3, 3]      # gira em volta do centro da cabeça
            E[k, i] = inv(B) @ P @ M @ inv(P) @ B
    Z[a + "|L"] = np.concatenate([L, E], 1)
Z["ossos"] = np.array(BASE + ["anel_a", "anel_b"]); np.savez_compressed(sai, **Z); print("ANEIS OK", len([k for k in Z if k.endswith("|L")]), "ações")
