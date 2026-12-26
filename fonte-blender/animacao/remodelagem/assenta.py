"""Assenta o corpo no chão: em cada quadro o ponto mais baixo do CORPO encosta no piso e a arma não entra nele.
As alturas do jogo antigo encostavam o ponto mais baixo do desenho inteiro. Quando esse ponto era a arma, a capa ou a corrente, o corpo ficava no ar
(era o caso de quase toda queda); e em alguns golpes o pé entrava no chão. Quadro com o corpo bem alto é pulo de propósito e fica como está.
uso: python assenta.py <pronto.blend> <poses.npz> <saida.npz> [ações] [chao=ação,ação]      (o .blend precisa ter essas ações: pano.py ... seco)
chao= diz em quais ações o lutador nunca sai do piso, mesmo que esteja bem alto (o especial e o chute giratório do Vaelor: a espada apoiada erguia o corpo inteiro).
Caído, a perna que sobrou no ar desce pelo quadril; quem ficou equilibrado em cima de uma peça grossa (o tanque do Odrane) tomba até os pés apoiarem; e a peça presa nas costas (a chave do Quillon) entra nelas em vez de segurar o lutador no ar. Sem ações, faz todas menos as do ar. A saída é uma cópia das poses; só muda a altura da bacia, o punho de quem segura arma e o lugar da haste."""
import bpy, sys, json, math, os
import numpy as np
ent, pz, sai = sys.argv[1:4]; PX = 1 / 63; PULO = 14      # px: daí para cima o corpo está no ar porque o golpe é assim
NO_AR = ("jump", "ascensao", "limiar_queda", "limiar_recolhe", "corrente_puxa", "_")      # ações que o jogo toca com o lutador voando
bpy.ops.wm.open_mainfile(filepath=ent); sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); BS = arm.data.bones; ESC = arm.scale[2]
Z = dict(np.load(pz)); OP = sys.argv[4:]; PRESO = next((x[5:].split(",") for x in OP if x.startswith("chao=")), []); OP = [x for x in OP if not x.startswith("chao=")]
ACOES = OP[0].split(",") if OP else [k[:-2] for k in Z if k.endswith("|L") and not k.startswith(NO_AR)]; OSSOS = [str(b) for b in Z["ossos"]]; IX = {b: i for i, b in enumerate(OSSOS)}; EMP = json.loads(arm.get("pano_cfg", "{}")).get("empunha")
def mao_de(b):
    """mão que carrega este osso (a própria mão, dedo ou arma), ou None"""
    b = BS.get(b)
    while b:
        if b.name in ("hand_l", "hand_r"): return b.name
        b = b.parent
AFUNDA = "key"; PANO = ("pano_", "brilho", "arpao", "coroa", "elo_", "balde", "raiz", "petala", AFUNDA); MALHAS = []; PERNA = []; ARMADA = {"_l": False, "_r": False}
for o in bpy.data.objects:      # de quem é cada vértice que aparece: corpo, mão ou arma (pano fica de fora)
    if o.type != "MESH" or o.hide_render or o.parent != arm or not len(o.data.polygons): continue
    nomes = [g.name for g in o.vertex_groups]; dono = np.array([nomes[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in o.data.vertices]); usa = np.zeros(len(dono), bool); li = np.empty(len(o.data.loops), np.int32)
    o.data.loops.foreach_get("vertex_index", li); usa[li] = True; mao = {b: mao_de(b) for b in set(dono) if b}
    c = np.array([u and b != "" and not b.startswith(PANO) and mao[b] is None for u, b in zip(usa, dono)]); PERNA.append({x: np.array([b.startswith(("thigh", "calf", "foot", "ball")) and b.endswith(x) for b in dono])[c] for x in ("_l", "_r")}); h = {s: np.array([bool(u and b != "" and mao[b] == s) for u, b in zip(usa, dono)]) for s in ("hand_l", "hand_r")}; h[AFUNDA] = usa & (dono == AFUNDA); MALHAS.append((o, c, h))
    for s, x in h.items():
        if s != AFUNDA and x.any() and not c.any() and np.ptp(np.array([v.co[:] for v in o.data.vertices])[x], axis=0).max() > .16: ARMADA[s[4:]] = True      # peça comprida só na mão: é arma
def quadro(f):
    """vértices do corpo e de cada mão com a arma dela, no espaço do esqueleto"""
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); C, H = [], {"hand_l": [], "hand_r": [], AFUNDA: []}; inv = np.array(arm.matrix_world.inverted())
    PE = {"_l": [], "_r": []}; TR = []
    for (o, c, h), m_ in zip(MALHAS, PERNA):
        e = o.evaluated_get(dg); m = e.to_mesh(); v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", v); M = inv @ np.array(e.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear()
        if len(v) != len(c): continue
        if c.any(): C.append(v[c]); [PE[x].append(v[c][m_[x]]) for x in PE]; TR.append(v[c][~(m_["_l"] | m_["_r"])])
        for s in H:
            if h[s].any(): H[s].append(v[h[s]])
    return np.concatenate(C), {**{s: np.concatenate(x) if x else np.zeros((0, 3)) for s, x in H.items()}, **{"pe" + s: np.concatenate(x) for s, x in PE.items()}, "tronco": np.concatenate(TR)}
def eixo_ang(e, g): e = e / np.linalg.norm(e); K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]]); return np.eye(3) + math.sin(g) * K + (1 - math.cos(g)) * K @ K
def deita(X, P, folga):
    """giro em volta de P (o punho ou a pegada) e quanto P sobe para X sair do chão. Divide o conserto entre os dois: nem punho quebrado, nem braço levantado à toa"""
    if not len(X) or X[:, 2].min() >= folga: return np.eye(3), 0, 0.
    b = X[X[:, 2].argmin()] - P; e = np.cross(b, [0, 0, 1]); e = e if np.linalg.norm(e) > .02 else np.array([1., 0, 0]); r = []
    for g in range(0, 76, 3): z = float(((X - P) @ eixo_ang(e, math.radians(g))[2]).min() + P[2]); s = max(0., folga - z); r.append(((g / 34) ** 2 + (s * ESC / PX / 5) ** 2, g, s))
    c, g, s = min(r); return eixo_ang(e, math.radians(g)), g, s
LADO = np.array([1., 0, 0])
def tomba(q, g):
    """gira o lutador inteiro para o lado dos pés, em volta do ponto das costas que toca o chão"""
    C, H, J, A = q; P = H["tronco"][H["tronco"][:, 2].argmin()].copy(); R = eixo_ang(LADO, math.radians(g)); f = lambda X: (X - P) @ R.T + P
    if A is not None: A = A.copy(); A[:3, :3] = R @ A[:3, :3]; A[:3, 3] = f(A[:3, 3])
    return R, f, (f(C), {s: R @ x if s == "rumo" else f(x) for s, x in H.items()}, {b: (f(p), R @ B) for b, (p, B) in J.items()}, A)
un = lambda v: v / (np.linalg.norm(v) + 1e-9)
def leva(a, b):
    """menor giro que leva a direção a até b"""
    a, b = un(a), un(b); v = np.cross(a, b); c = float(a @ b); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / max(1e-6, 1 + c)
def braco(S, E, W, W2):
    """dobra o cotovelo para o punho ir de W a W2. Devolve o giro do braço e o do antebraço"""
    l1, l2 = np.linalg.norm(E - S), np.linalg.norm(W - E); v = W2 - S; r = min(np.linalg.norm(v), (l1 + l2) * .998); v = un(v); x = (l1 * l1 - l2 * l2 + r * r) / (2 * r); q = E - S; q = un(q - v * (q @ v)); E2 = S + v * x + q * math.sqrt(max(0., l1 * l1 - x * x)); W2 = S + v * r
    A = leva(E - S, E2 - S); return A, leva(A @ (W - E), W2 - E2) @ A
for an in ACOES:
    act = bpy.data.actions[an]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]; L, T = Z[an + "|L"].copy(), Z[an + "|T"].copy(); n = len(L); rel = []; HS = []; Q = []
    for k in range(n):
        C, H = quadro(1 + 2 * k); PB = arm.pose.bones; rot = lambda b: np.array((PB[b].parent.matrix @ BS[b].parent.matrix_local.inverted() @ BS[b].matrix_local).to_3x3().normalized())      # eixos do osso antes do giro próprio
        Q.append((C, H, {b + s: (np.array(PB[b + s].head), rot(b + s)) for b in ("upperarm", "lowerarm", "hand", "thigh") for s in ("_l", "_r")} | {"pelvis": (np.array(PB["pelvis"].head), rot("pelvis"))}, np.array(PB[EMP["osso"]].matrix @ BS[EMP["osso"]].matrix_local.inverted()) if EMP else None))
        if len(H[AFUNDA]): H["rumo"] = np.array((PB[AFUNDA].tail - PB[AFUNDA].head).normalized())
    tb = np.zeros(n)
    if an in ("knockdown", "getup"):      # quem cai em cima de uma peça grossa (o tanque do Odrane) ficava equilibrado nela, com os pés no ar: o corpo tomba até eles apoiarem
        for k, (C, H, J, A) in enumerate(Q):
            tr = H["tronco"]; P = tr[tr[:, 2].argmin()]; pe = np.concatenate([H["pe_l"], H["pe_r"]]) - P; tr = tr - P; alto = (J["thigh_l"][0][2] - P[2]) * ESC; g = 0
            if alto > .5 or pe[:, 2].min() * ESC < 2 * PX: continue
            while g < 16 and (pe @ (m_ := eixo_ang(LADO, math.radians(g + 1))[2])).min() > (tr @ m_).min(): g += 1
            tb[k] = g * (1 - max(0., min(1., (.44 - alto) / .14)))      # quadril já baixo: a perna sozinha resolve, mais adiante
        tb = np.where(tb.max() < 2, 0, np.maximum.reduce([tb] + [f * np.pad(tb, 2, "edge")[2 + d:2 + d + n] for d, f in ((-1, .7), (1, .7), (-2, .3), (2, .3))]))
        for k in np.where(tb > 0)[0]:
            p0, B = Q[k][2]["pelvis"]; R, f, Q[k] = tomba(Q[k], tb[k]); i = IX["pelvis"]; L[k, i, :3, :3] = B.T @ R @ B @ L[k, i, :3, :3]; T[k] = T[k] + f(p0) - p0
        if tb.any(): print("TOMBA %s graus" % " ".join("%.0f" % g for g in tb))
    baixo = np.array([q[0][:, 2].min() for q in Q]); fundo = np.zeros(n); quica = 11 if an == "knockdown" and n == 15 else -1
    for k, (C, H, J, A) in enumerate(Q):
        sobe = -baixo[k] + (min(3.5 * PX / ESC, max(0., baixo[k] - baixo[k - 1])) if k == quica else 0.)      # o corpo quica de leve ao bater no chão
        if abs(baixo[k]) * ESC < 1.2 * PX and k != quica or an not in ["knockdown", "getup", "rola"] + PRESO and baixo[k] > 0 and baixo[max(0, k - 1):k + 2].max() * ESC > PULO * PX: sobe = 0.      # (a saída e a chegada do pulo também ficam)
        d = np.array([0, 0, sobe]); T[k] = T[k] + d; g_ = {}
        for s in ("_l", "_r"):
            X = H["hand" + s] + d; P = J["hand" + s][0] + d
            if an not in ("knockdown", "getup", "rola") and len(X) and X[:, 2].min() * ESC > -3 * PX: X = X[:0]      # fora da queda, raspar no chão não incomoda
            if EMP and s == "_" + EMP["l"]:      # a haste gira em volta da pegada e a mão vai atrás (pano.py, empunha)
                M = A.copy(); M[:3, :3] /= np.linalg.norm(M[:3, 0]); M[:3, 3] += d; c = M[:3, :3] @ np.array(EMP["c"]) + M[:3, 3]; R, g, sob = deita(X, c, -.5 * PX / ESC); M[:3, :3] = R @ M[:3, :3]; M[:3, 3] = R @ (M[:3, 3] - c) + c + [0, 0, sob]; HS.append(M)
            else:
                R, g, sob = deita(X, P, (-.5 if ARMADA[s] else -1.5) * PX / ESC)
                if g or sob:
                    (S, Bu), (E, Bl), (W, Bh) = (J[b + s] for b in ("upperarm", "lowerarm", "hand")); Ru, Rl = braco(S, E, W, W + [0, 0, sob]); m = lambda b, B, G: L[k, IX[b + s], :3, :3].__setitem__(slice(None), B.T @ G @ B @ L[k, IX[b + s], :3, :3])
                    m("upperarm", Bu, Ru); m("lowerarm", Bl, Ru.T @ Rl); m("hand", Bh, Rl.T @ R)
            if g or sob: g_[s] = (g, sob)
        if an in ("knockdown", "getup", "rola"):      # deitado, a perna também desce até o chão: quem tem as costas grossas ficava com os pés no ar
            w = 0. if an == "rola" else max(0., min(1., (.44 - (J["thigh_l"][0][2] + sobe) * ESC) / .14))      # rolando, a perna fica encolhida
            for s in ("_l", "_r"):
                Hq, B = J["thigh" + s]; X = H["pe" + s] - Hq; z0 = Hq[2] + sobe
                if w <= 0 or (X[:, 2].min() + z0) * ESC < 1.5 * PX: continue
                g = 0
                while g < 28 and (X @ eixo_ang(LADO, math.radians(g + 1))[2]).min() + z0 > -.3 * PX / ESC: g += 1
                g *= w; L[k, IX["thigh" + s], :3, :3] = B.T @ eixo_ang(LADO, math.radians(g)) @ B @ L[k, IX["thigh" + s], :3, :3]
                if g >= 1: g_["p" + s[1]] = (g, 0)
            if len(H[AFUNDA]): fundo[k] = min(.24, max(0., -(H[AFUNDA][:, 2].min() + sobe) * ESC) / max(.3, -H["rumo"][2])) / ESC
        rel.append("%d:%+.0f%s" % (k, sobe * ESC / PX, "".join("/%s%d^%.0f" % (s.strip("_"), g, x * ESC / PX) for s, (g, x) in g_.items())))
    if fundo.any():      # entra e sai em mais de um quadro; quem entrou não fica pulsando
        fundo = np.maximum.reduce([fundo] + [f * np.pad(fundo, 2, "edge")[2 + d:2 + d + n] for d, f in ((-1, .8), (1, .8), (-2, .4), (2, .4))]); L[:, IX[AFUNDA], 1, 3] -= fundo; print("AFUNDA %s cm" % " ".join("%.0f" % (f * ESC * 100) for f in fundo))
    Z[an + "|L"], Z[an + "|T"] = L, T
    if HS: Z[an + "|H"] = np.array(HS)
    print("ASSENTA %-10s %s" % (an, " ".join(rel)))
np.savez_compressed(sai, **Z); print("ASSENTA OK", "arma", [s for s, x in ARMADA.items() if x])
