"""Põe as cinco pétalas da Cambara em cada quadro. Roda depois do assenta.py, com o corpo já no lugar final.
O golpes_cambara.py diz para onde cada uma quer ir: p0..p4 = (ângulo no plano do corpo: 0 frente, 90 alto, 180 costas; graus para o lado de longe; quanto ela
dobra da raiz até a ponta; comprimento; arco para o lado, em metros), "pm" = o quanto ela obedece (1 = golpe, 0 = solta), "pseg" = o quanto gira junto com o
tronco e "pgiro" = o quanto deita (1 = de barriga para cima, no chão). A pétala tem peso e atraso, não entra no chão e passa sempre por fora do corpo.
Os ossos "arma" e "arma_l" vão para a ponta das duas pétalas que batem naquele golpe (ARMA).
uso: python cambara_petalas.py <modelo.blend> <poses.npz> <saida.npz> [ações]"""
import bpy, sys, os, math, json, importlib
import numpy as np
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQ, os.path.join(AQ, "..", "novos_20_12")]
import posekit as K
ent, pz, sai = sys.argv[1:4]; SO = sys.argv[4].split(",") if len(sys.argv) > 4 else None
bpy.ops.wm.open_mainfile(filepath=ent); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); BS = arm.data.bones; INFO = json.loads(arm["pano_cfg"])["petalas"]; NP, NS = len(INFO), 5
rig = K.Rig(arm); PZ = importlib.import_module("golpes_cambara"); M = PZ.moves(K.Helper(rig)); G0 = PZ.G; EX = PZ.EXTRA; Z = dict(np.load(pz)); OS = [str(b) for b in Z["ossos"]]; NV = ["petala%d_%d" % (i, k + 1) for i in range(NP) for k in range(NS)] + ["arma", "arma_l"]; BASE = [b for b in OS if b not in NV]
IX = {b: i for i, b in enumerate(BASE)}; VIVO = [i for i, b in enumerate(BASE) if b in BS]; PAI = [IX.get(BS[b].parent.name, -1) if b in BS and BS[b].parent else -1 for b in BASE]; R0 = {b: np.array(BS[b].matrix_local) for b in BASE + NV if b in BS}; inv = np.linalg.inv; LOOP = ("idle", "walk_fwd", "walk_back", "crouch", "passinho", "cambara_plana")
un = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9); FU = lambda v: np.array([-v[1], v[2]]); CH = ["p%d" % i for i in range(NP)]; SEG = np.array([p["L"] / NS for p in INFO]); LG = np.array([p["larg"] for p in INFO]); LADO = np.array([p["lado"] for p in INFO])
def fk(L, tr):
    G = {}
    for i in VIVO:
        p = PAI[i]; m = (R0[BASE[i]] if p < 0 else inv(R0[BASE[p]]) @ R0[BASE[i]]) @ L[i]; m = m if p < 0 else G[p] @ m
        if BASE[i] == "pelvis": m = m.copy(); m[:3, 3] += tr
        G[i] = m
    return G
def chaves(nome, n):
    if nome in PZ.SOLTAS: full = K.expand([(int(round(2 * g + 1)), dict(G0, **P), *e) for g, P, *e in PZ.SOLTAS[nome]])
    elif nome in M: full = K.expand([(int(round(2 * g + 1)), P, *e) for g, P, *e in M[nome]])
    else: return [dict(G0)] * n
    R = [K.sample(full, 1 + 2 * k) for k in range(n)]; return [EX[nome](1 + 2 * k, dict(P)) if nome in EX and nome in M else P for k, P in enumerate(R)]
CORPO = [("spine_01", "neck_01", .155), ("pelvis", "spine_01", .15), ("neck_01", "head", .10), ("head", None, .165)] + [(a + s, b + s, r) for s in ("_l", "_r") for a, b, r in (("thigh", "calf", .11), ("calf", "foot", .085), ("foot", "ball", .06), ("upperarm", "lowerarm", .065), ("lowerarm", "hand", .06), ("hand", "hand", .075))]
def capsulas(g):
    R = []
    for a, b, r in CORPO: p = g[IX[a]][:3, 3]; q = p + g[IX[a]][:3, 1] / np.linalg.norm(g[IX[a]][:3, 1]) * .12 if b is None else g[IX[b]][:3, 3]; p = q if b is None else p; R.append((FU(p), p[0], FU(q), q[0], r))
    return R
def tilt(g): v = g[IX["neck_01"]][:3, 3] - g[IX["spine_01"]][:3, 3]; f = FU(v); return math.degrees(math.atan2(f[1], f[0]))
T0 = tilt(fk(Z["idle|L"][0][[OS.index(b) for b in BASE]], Z["idle|T"][0])); US = np.linspace(0, 1, NS + 1); SUB = 6
def alvo(P, t, g, fase, vento):
    """os 6 pontos de cada pétala, no plano do corpo, onde ela quer ficar"""
    o = np.array([(g[IX["spine_03"]] @ inv(R0["spine_03"]) @ np.append(p["o"], 1))[:3] for p in INFO]); de = (tilt(g) - T0 + 180) % 360 - 180; X = np.zeros((NP, NS + 1, 2)); C = np.zeros(NP)
    for i in range(NP):
        an, la, do, co, ar = P[CH[i]]; an = an + P["pseg"] * de + vento * 3.2 * math.sin(fase + i * 1.3); C[i] = co; X[i, 0] = FU(o[i])
        for k in range(NS): u = (k + .5) / NS; a = math.radians(an + do * u ** 1.15 + vento * 5. * u * math.sin(fase - 2.2 * u + i * 1.7)); X[i, k + 1] = X[i, k] + SEG[i] * co * np.array([math.cos(a), math.sin(a)])
    return X, C, o
def lateral(X, P, o, cap, pg):
    """quanto cada ponto precisa sair para o lado para a pétala inteira, na largura dela, passar por fora do corpo"""
    l = np.zeros((NP, NS + 1))
    for i in range(NP):
        an, la, do, co, ar = P[CH[i]]; s = US * INFO[i]["L"] * co; base = o[i, 0] + math.tan(math.radians(la)) * s + ar * np.sin(math.pi * US) * LADO[i]; T = un(np.gradient(X[i], axis=0)); W = np.stack([-T[:, 1], T[:, 0]], 1); pre = np.full(NS + 1, -9.); sg = LADO[i]
        for k in range(1, NS + 1):
            for v in (-.8, -.4, 0, .4, .8):
                p = X[i, k] + W[k] * v * LG[i, k] * (1 - pg)
                for a, la_, b, lb_, r in cap: d = b - a; q = np.clip((p - a) @ d / (d @ d + 1e-9), 0, 1); m = np.linalg.norm(a + d * q - p); pre[k] = max(pre[k], sg * (la_ + (lb_ - la_) * q) + math.sqrt(r * r - m * m) + .022) if m < r else pre[k]
        for _ in range(2):      # a subida até lá é aos poucos, para a pétala não quebrar no meio
            for k in range(1, NS + 1): pre[k] = max(pre[k], *(pre[j] - .9 * abs(s[k] - s[j]) for j in range(1, NS + 1)))
        l[i] = sg * np.maximum(sg * base, pre); l[i, 0] = o[i, 0]
    return l
def simula(nome, L, TR, ini):
    n = len(L); P = chaves(nome, n); g = [fk(L[k], TR[k]) for k in range(n)]; laco = nome in LOOP; X = None if ini is None else ini[0].copy(); V = None if ini is None else ini[1].copy(); R = []
    for volta in range(3 if laco else 1):
        R = []
        for k in range(n):
            for s in range(SUB):
                t = k - 1 + (s + 1) / SUB; a = math.floor(t); u = t - a; i0, i1 = (a % n, (a + 1) % n) if laco else (max(0, a), min(n - 1, max(0, a + 1))); f0 = 2 * math.pi * (t % n) / n * (2 if n > 12 else 1) if laco else t * .75
                Y0, Y1 = alvo(P[i0], t, g[i0], f0, 1 - P[i0]["pm"]), alvo(P[i1], t, g[i1], f0, 1 - P[i1]["pm"]); D_ = lambda c: P[i0][c] * (1 - u) + P[i1][c] * u; pm, pg = D_("pm"), D_("pgiro")
                PM = {c: tuple(np.array(P[i0][c]) * (1 - u) + np.array(P[i1][c]) * u) for c in CH}; mi = dict(P[i0], **PM, pseg=D_("pseg")); YA, YB = alvo(mi, t, g[i0], f0, 1 - pm), alvo(mi, t, g[i1], f0, 1 - pm); al = YA[0] * (1 - u) + YB[0] * u; C = YA[1]
                if X is None: X, V = al.copy(), np.zeros_like(al)
                rj = np.array([1., .62, .44, .33, .26, .21]); rj = (rj + (1 - rj) * pm * .72)[None, :, None]; V = V * (.80 - .42 * pm) + (al - X) * rj * .42 + np.array([0, -.0016]) * (1 - pm); Xa = X.copy(); X = X + V * .60; X[:, 0] = al[:, 0]; ce = SEG * C
                for _ in range(5):
                    for j in range(NS): d = X[:, j + 1] - X[:, j]; m = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; e = d * (1 - ce[:, None] / m); X[:, j + 1] -= e * (1. if j == 0 else .8); X[:, j] += 0 if j == 0 else e * .2
                    T = un(np.gradient(X, axis=1)); pis = .022 + LG * np.abs(T[..., 0]) * (1 - pg) * .92; X[:, 1:, 1] = np.maximum(X[:, 1:, 1], np.minimum(pis[:, 1:], np.maximum(.022, X[:, :1, 1])))
                    X[:, 0] = al[:, 0]
                V = V + (X - Xa - V * .60) * .5
            R.append((X.copy(), V.copy()))
    return R, P, g
def monta(R, P, g, nome):
    global LADO
    LADO = np.array(PZ.LADOS.get(nome, [p["lado"] for p in INFO])); n = len(R); O = [np.array([(q[IX["spine_03"]] @ inv(R0["spine_03"]) @ np.append(p["o"], 1))[:3] for p in INFO]) for q in g]; la = np.array([lateral(R[k][0], P[k], O[k], capsulas(g[k]), P[k]["pgiro"]) for k in range(n)]); E = []; mx = LADO[None, :, None] * la; viz = lambda d: np.roll(mx, d, 0) if nome in LOOP else np.concatenate([mx[:1], mx[:-1]] if d > 0 else [mx[1:], mx[-1:]])
    la = LADO[None, :, None] * np.maximum(mx, (viz(1) + viz(-1) + 2 * mx) / 4); ar = PZ.ARMA.get(nome, (4, 2))
    for k in range(n):
        X, H = R[k][0], g[k][IX["spine_03"]] @ inv(R0["spine_03"]); Q = np.stack([la[k], -X[..., 0], X[..., 1]], -1); pg = P[k]["pgiro"]; nr = un(np.array([-(1 - pg), 0, 1.6 * pg])); L = []
        for i in range(NP):
            T = un(np.gradient(Q[i], axis=0))
            for j in range(NS):
                b = "petala%d_%d" % (i, j + 1); d = Q[i, j + 1] - Q[i, j]; y = un(d); z = un(nr - y * (nr @ y)); A = np.eye(4); A[:3, 0] = np.cross(y, z); A[:3, 1] = y * np.linalg.norm(d) / SEG[i]; A[:3, 2] = z; A[:3, 3] = Q[i, j]; L.append(inv(H @ R0[b]) @ A)
        for b, i in zip(("arma", "arma_l"), ar): A = np.eye(4); A[:3, 3] = Q[i, NS - 1] * .35 + Q[i, NS] * .65; B = H @ R0[b]; A[:3, :3] = B[:3, :3]; L.append(inv(B) @ A)
        E.append(L)
    return np.array(E)
FIM = {}; INI = {"getup": "knockdown", "rola": "knockdown", "jump_kick": "jump", "jump_punch": "jump", "cambara_plana": "jump", "crouch_punch": "crouch", "crouch_kick": "crouch", "gancho": "crouch", "crouch_block": "crouch", "crouch_hit": "crouch"}; VOLTA = {"idle": ("jab", "cross", "kick_front", "kick_round", "gancho", "hit_high", "hit_low", "getup", "rola", "special", "cambara_botao", "intro"), "crouch": ("crouch_punch", "crouch_kick", "crouch_hit")}
ORDEM = ["idle", "crouch", "knockdown", "jump"]; NM = sorted([k[:-2] for k in Z if k.endswith("|L")], key=lambda a: ORDEM.index(a) if a in ORDEM else 9); SAI = {}; ix = [OS.index(b) for b in BASE]
for a in NM:
    if SO and a not in SO + ORDEM: continue
    L, T = Z[a + "|L"][:, ix], Z[a + "|T"]; R, P, g = simula(a, L, T, None if a in ("idle", "intro") else FIM[INI.get(a, "idle")]); FIM[a] = R[min(len(R) - 1, 5) if a == "jump" else -1]; n = len(R)
    for de, L_ in VOLTA.items():      # os últimos quadros encostam na guarda, para emendar sem salto
        if a in L_: F = FIM[de + "0"][0]; O_ = R[-1][0][:, :1] - F[:, :1]; R = [(x * (1 - u) + (F + (x[:, :1] - F[:, :1])) * u, v) for (x, v), u in zip(R, [0] * (n - 3) + [.25, .6, 1.])]
    if a in VOLTA: FIM[a + "0"] = R[0]
    E = monta(R, P, g, a); SAI[a + "|L"], SAI[a + "|T"] = np.concatenate([L, E], 1), T; i = PZ.ARMA.get(a, (4, 2))[0]; print("PETALAS %-13s %2d | ponta %s" % (a, n, " ".join("%.2f,%.2f" % tuple(r[0][i, -1]) for r in R[:12])))
np.savez_compressed(sai, ossos=np.array(BASE + NV), **SAI); print("PETALAS OK", len(SAI) // 2)
