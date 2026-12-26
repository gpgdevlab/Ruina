"""Simula os panos registrados pelo base.py em todas as animações do jogo e grava o resultado em ossos (dá para abrir no Blender).
Cada pano é um lençol de partículas (dinâmica por posições): cai, pega vento, não estica, resiste a dobrar e bate no corpo.
Cabelo é a mesma conta com fios soltos: a raiz fica presa e uma mola leve devolve cada mecha ao penteado.
uso: python pano.py <modelo.blend> <poses1.npz,...> <saida.blend ou ""> [ações] [pasta das simulações]
Com a pasta dá para simular em vários processos (saída "") e juntar tudo num .blend no fim."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Matrix
from bpy_extras.anim_utils import action_ensure_channelbag_for_slot
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import corpo as CO
ent, pz, sai = sys.argv[1:4]; SO = set(sys.argv[4].split(",")) if len(sys.argv) > 4 and sys.argv[4] else None; PASTA = sys.argv[5] if len(sys.argv) > 5 else None
bpy.ops.wm.open_mainfile(filepath=ent); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); I = np.interp; POSE = {}
for f in pz.split(","):
    z = np.load(f); OSSOS = [str(b) for b in z["ossos"]]
    for k in z.files:
        if k.endswith("|L"): POSE[k[:-2]] = (z[k], z[k[:-1] + "T"])
PANOS = json.loads(arm["panos"]); CFG = json.loads(arm.get("pano_cfg", "{}")); IX = {b: i for i, b in enumerate(OSSOS)}
for p in PANOS: p["G"] = np.array(p["G"]).reshape(p["nl"], p["nc"], 3); p["W"] = np.array(p["W"]); p["prende"] = np.repeat(p["prende"], p["nc"])[:, None]; p["fio"] = p.get("tipo") == "fio"
SECO = "seco" in sys.argv[6:]      # seco: sem simular, o pano só acompanha o corpo (serve para conferir pose e para o assenta.py)
SOMA = "soma" in sys.argv[6:]      # soma: o .blend já tem as animações prontas; só acrescenta os ossos dos panos novos
PROPS = {a.name: {k: (v.to_dict() if hasattr(v := a[k], "to_dict") else v) for k in a.keys()} for a in bpy.data.actions}
if not SOMA:
    for b in list(bpy.data.actions): bpy.data.actions.remove(b)
bpy.context.view_layer.objects.active = arm; arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT"); EB = arm.data.edit_bones; NOVOS = []
for p in PANOS:
    for j in range(p["nl"]):
        for i in range(p["nc"]):
            b = EB.new("pano_%s_%d_%d" % (p["nome"], j, i)); b.head = p["G"][j, i]; b.tail = p["G"][j, i] + np.array([0, 0, -.03]); b.parent = EB[p["pai"]]; b.use_connect = False; NOVOS.append(b.name)
bpy.ops.object.mode_set(mode="OBJECT")
def normais(G, fecha):
    X = np.concatenate([G[..., -1:, :], G, G[..., :1, :]], -2) if fecha else G; N = np.cross(np.gradient(X, axis=-2), np.gradient(X, axis=-3)); N = N[..., 1:-1, :] if fecha else N
    return N / (np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9)
for p in PANOS:
    if p["fio"]: continue
    N = normais(p["G"], p["fecha"]); c = p["G"].mean((0, 1)) if p["fecha"] else np.array([0, -.02, 0]); p["sinal"] = np.sign((N * (p["G"] - c) * [1, 1, 0]).sum())
# ---- cinemática no espaço do esqueleto
BS = arm.data.bones; PAI = [IX[BS[b].parent.name] if b in BS and BS[b].parent else -1 for b in OSSOS]; VIVO = [i for i, b in enumerate(OSSOS) if b in BS]; R0 = {i: np.array(BS[OSSOS[i]].matrix_local) for i in VIVO}
def fk(L, tr):
    G = {}
    for i in VIVO:
        p = PAI[i]; m = (R0[i] if p < 0 else np.linalg.inv(R0[p]) @ R0[i]) @ L[i]
        if OSSOS[i] == "pelvis": m = (G[p] if p >= 0 else np.eye(4)) @ m; m = m.copy(); m[:3, 3] += tr
        elif p >= 0: m = G[p] @ m
        G[i] = m
    return G
def rigido(A):
    U, _, Vt = np.linalg.svd(A[:3, :3]); T = np.eye(4); T[:3, :3] = U @ Vt; T[:3, 3] = A[:3, 3]; return T
mistura = lambda A, C, u: rigido(A * (1 - u) + C * u)
FIXO = {b: np.array(m) for b, m in CFG.get("fixos", {}).items()}; FIXO_EM = CFG.get("fixos_em", {})      # dedos fechados na arma em todos os quadros, ou só em algumas ações
TORCE = CFG.get("torce", {}); TORCE_EM = CFG.get("torce_em", {})
ESC = CFG.get("escala", {})      # osso inteiro maior ou menor (mão, por exemplo): os filhos vão junto
def rot(e, g): e = e / np.linalg.norm(e); K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]]); return np.eye(3) + math.sin(g) * K + (1 - math.cos(g)) * K @ K
def vira_palma(L, T, l, fr, pa, graus):
    """mão aberta, erguida e com a palma para o próprio dono: gira em volta dos dedos até a palma olhar para o adversário. O antebraço leva metade da
    torção (é assim que o braço faz) e a raiz da mão não sai do lugar. Entra e sai aos poucos: punho fechado e mão caída ficam como eram"""
    a, m, d = IX["lowerarm_" + l], IX["hand_" + l], IX["middle_02_" + l]; s = lambda x, y, v: (lambda u: u * u * (3 - 2 * u))(min(1., max(0., (v - x) / (y - x)))); L = L.copy(); usa = []
    for k in range(len(L)):
        G = fk(L[k], T[k]); g = lambda i, v: (lambda w: w / np.linalg.norm(w))(rigido(G[i])[:3, :3] @ R0[i][:3, :3].T @ v); f, p = g(m, fr), g(m, pa); fecha = math.degrees(math.acos(max(-1., min(1., float(g(d, fr) @ f))))); w = s(.35, .75, f[2]) * s(.20, .55, p[1]) * s(65, 30, fecha); usa.append(w)
        if w < .01: continue
        t = math.radians(180 * w) * (1 if l == "l" else -1); y = np.eye(4); y[:3, :3] = rot(np.array([0., 1., 0.]), t * graus / 180); A_ = G[a] @ y; H = G[m].copy(); H[:3, :3] = rot(f, t) @ H[:3, :3]; L[k, a] = L[k, a] @ y; L[k, m] = np.linalg.inv(np.linalg.inv(R0[PAI[m]]) @ R0[m]) @ np.linalg.inv(A_) @ H
    return L, usa
for l_, c_ in CFG.get("palma", {}).items():
    for a_ in POSE:
        L_, u_ = vira_palma(*POSE[a_], l_, np.array(c_[0]), np.array(c_[1]), c_[2]); POSE[a_] = (L_, POSE[a_][1])
        if max(u_) > .01 and (not SO or a_ in SO): print("PALMA %s %-13s %d de %d quadros" % (l_, a_, sum(x > .5 for x in u_), len(u_)))
def ergue_arma(L, T, l, cabo, cotovelo, punho):
    """bastão na horizontal, saindo da altura da cintura, parece outra coisa. Com a mão ali e perto do corpo, o cotovelo dobra mais e a ponta sobe. Entra e sai aos poucos:
    golpe de braço esticado e arma já inclinada ficam como eram. cabo: rumo da arma com o esqueleto parado"""
    a, m, b = IX["lowerarm_" + l], IX["hand_" + l], IX["pelvis"]; s = lambda x, y, v: (lambda u: u * u * (3 - 2 * u))(min(1., max(0., (v - x) / (y - x)))); L = L.copy(); usa = []; t_ = np.array(TORCE.get("hand_" + l, [np.eye(3)])[0]); X = np.array([1., 0., 0.])
    for k in range(len(L)):
        G = fk(L[k], T[k]); v = rigido(G[m])[:3, :3] @ t_ @ R0[m][:3, :3].T @ np.array(cabo); p = G[m][:3, 3] - G[b][:3, 3]; e = math.degrees(math.asin(max(-1., min(1., v[2])))); w = s(-50, -25, e) * s(22, 8, e) * s(-.02, .06, p[2]) * s(.42, .34, p[2]) * s(.46, .36, -p[1]) * (v[1] < 0); usa.append(w)
        if w < .01: continue
        for i, g in ((a, cotovelo), (m, punho)):
            B = rigido(fk(L[k], T[k])[PAI[i]])[:3, :3] @ R0[PAI[i]][:3, :3].T @ R0[i][:3, :3]; L[k, i, :3, :3] = B.T @ rot(X, math.radians(-g * w)) @ B @ L[k, i, :3, :3]
    return L, usa
for l_, c_ in CFG.get("ergue", {}).items():
    for a_ in POSE:
        L_, u_ = ergue_arma(*POSE[a_], l_, *c_); POSE[a_] = (L_, POSE[a_][1])
        if max(u_) > .01 and (not SO or a_ in SO): print("ERGUE %s %-13s %d de %d quadros" % (l_, a_, sum(x > .5 for x in u_), len(u_)))
def de_perfil(L, T, alvo, limite):
    """vira a cabeça em volta da vertical até faltarem `alvo` graus para o perfil visto pela câmera do jogo (yaw -70). A raiz do osso não sai do lugar, então
    o golpe e as caixas de acerto não mudam. Não mexe em quem já passou do perfil (giro) nem em cabeça deitada"""
    m = IX["head"]; L = L.copy(); gira = []
    for k in range(len(L)):
        G = fk(L[k], T[k]); f = rigido(G[m])[:3, :3] @ R0[m][:3, :3].T @ np.array([0., -1., 0.]); az = math.degrees(math.atan2(f[1], f[0])); inc = abs(math.degrees(math.asin(max(-1., min(1., f[2])))))
        d = -70 - alvo - az; d = d + 360 if d < -180 else d; u = min(1., max(0., (62 - inc) / 27)); d = limite * math.tanh(max(0., d) / limite) * u * u * (3 - 2 * u) if d < 100 else 0.; gira.append(d)
        if d < .1: continue
        H = np.eye(4); H[:3, :3] = rot(np.array([0., 0., 1.]), math.radians(d)); H = H @ G[m]; H[:3, 3] = G[m][:3, 3]; L[k, m] = np.linalg.inv(G[PAI[m]] @ np.linalg.inv(R0[PAI[m]]) @ R0[m]) @ H
    return L, gira
if "perfil" in CFG:
    for a_ in POSE:
        if a_ == "passinho": continue      # a dança é para quem está assistindo
        L_, u_ = de_perfil(*POSE[a_], *CFG["perfil"]); POSE[a_] = (L_, POSE[a_][1])
        if not SO or a_ in SO: print("PERFIL %-13s gira de %d a %d graus" % (a_, min(u_), max(u_)))
GUIA = {k[:-2]: list(np.load(sys.argv[2])[k]) for k in np.load(sys.argv[2]).files if k.endswith("|H")}      # lugar exato da haste em cada quadro (haste_na_tela.py)
def empunha(nome, L, T, c):
    """arma de haste: ela fica parada onde sempre esteve (o golpe não muda) e a mão procura a melhor pegada em volta dela, quadro a quadro.
    Em cada quadro testa giro em volta da haste, inclinação da mão e altura do cotovelo; ganha o punho mais reto, sem torcer o antebraço além do
    que um braço torce e sem trocar de pegada de repente. Devolve as poses novas e a posição da arma em cada quadro"""
    l, d, c0, pc, o, fr, pa = c["l"], *(np.array(c[x]) for x in ("d", "c", "pc", "o", "fr", "pa")); u_, a_, m_ = (IX[x + l] for x in ("upperarm_", "lowerarm_", "hand_")); s_ = 1. if l == "r" else -1.
    L = L.copy(); n = len(L); g_ = pc - o; t0 = (pc - c0) @ d; un = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9); H0 = np.linalg.inv(R0[m_]); TH, PH, PS = np.arange(-180, 180, 12.), np.array([-32., -16, 0, 16, 32]), np.arange(-70, 71, 20.)
    E3 = [(a, b, e) for a in TH for b in PH for e in PS]; X = np.array(E3); GS = [fk(L[k], T[k]) for k in range(n)]; ARMA = GUIA.get(nome) or [rigido(g[m_]) @ H0 for g in GS]
    if nome in c.get("passa", {}) and nome not in GUIA:      # entre esses dois quadros a haste vai direto, presa no mesmo ponto da mão (sem isso ela apontava para a câmera e virava um toco)
        a, b = c["passa"][nome]; Q0, Q1 = (Matrix(ARMA[k][:3, :3].tolist()).to_quaternion() for k in (a, b)); p0, p1 = (ARMA[k][:3, :3].T @ (GS[k][m_][:3, 3] - ARMA[k][:3, 3]) for k in (a, b))
        for k in range(a + 1, b): w = (k - a) / (b - a); ARMA[k][:3, :3] = np.array(Q0.slerp(Q1, w).to_matrix()); ARMA[k][:3, 3] = GS[k][m_][:3, 3] - ARMA[k][:3, :3] @ ((1 - w) * p0 + w * p1)
    def braco(k, th, ph, ps):
        """(ombro, cotovelo, punho, direção da haste, rotação nova da mão, falta de alcance)"""
        g, A = GS[k], ARMA[k]; S, E, W = (g[i][:3, 3] for i in (u_, a_, m_)); l1, l2 = np.linalg.norm(E - S), np.linalg.norm(W - E); dw = un(A[:3, :3] @ d); Rm = rot(dw, math.radians(th)) @ A[:3, :3] @ rot(pa, math.radians(ph)); W2 = A[:3, :3] @ (c0 + d * t0) + A[:3, 3] - Rm @ g_
        v = W2 - S; r = np.linalg.norm(v); falta = max(0., r - (l1 + l2) * .995); v = v / r; r = min(r, (l1 + l2) * .995); W2 = S + v * r; x = (l1 * l1 - l2 * l2 + r * r) / (2 * r); hh = math.sqrt(max(0., l1 * l1 - x * x)); q = E - S; q = q - v * (q @ v); q = un(q) if np.linalg.norm(q) > .01 else un(np.cross(v, [1., 0, 0]))
        return S, S + v * x + rot(v, math.radians(ps)) @ q * hh, W2, dw, Rm, falta
    def custo(k):
        r = []
        for th, ph, ps in E3:
            S, E, W, dw, Rm, falta = braco(k, th, ph, ps); f, h_, p_ = un(W - E), Rm @ fr, Rm @ pa; u = un(E - S); b = math.degrees(math.acos(np.clip(f @ h_, -1, 1))); x = np.cross(u, f); dobra = np.linalg.norm(x); x = un(x) * s_; tau = math.degrees(math.atan2(p_ @ np.cross(x * s_, f), -(p_ @ x))); tau = (tau + 180) % 360 - 180
            r.append((b / 32) ** 2 + max(0, b - 55) ** 2 / 120 + (max(0, abs(tau) - 70) / 22) ** 2 * min(1, dobra * 1.6) + (ph / 34) ** 2 + (ps / 52) ** 2 + (falta / .012) ** 2 + (np.linalg.norm(E - GS[k][a_][:3, 3]) / .22) ** 2 + max(0, .19 - abs(E[0] - GS[k][IX["spine_03"]][0, 3])) * 14)
        return np.array(r)
    dif = np.abs(X[:, None, 0] - X[None, :, 0]); dif = np.minimum(dif, 360 - dif); TR = (dif / 20) ** 2 + ((X[:, None, 1] - X[None, :, 1]) / 22) ** 2 + ((X[:, None, 2] - X[None, :, 2]) / 26) ** 2; Q = [custo(k) for k in range(n)]; B = getattr(empunha, "guarda", None)
    if B is not None:      # começa e termina na pegada da guarda, quando a pose é a da guarda
        for k in (0, n - 1):
            if np.degrees(np.arccos(np.clip((np.trace(ARMA[k][:3, :3].T @ B[1]) - 1) / 2, -1, 1))) < 25: Q[k] = Q[k] + TR[B[0]] * 6
    if nome in ("idle", "walk_fwd", "walk_back", "crouch"): z = int(np.argmin(sum(Q))); cam = [z] * n      # parado e andando: uma pegada só
    else:
        V_, P_ = Q[0], []
        for k in range(1, n): Z = V_[:, None] + TR; P_.append(Z.argmin(0)); V_ = Z.min(0) + Q[k]
        cam = [int(V_.argmin())]
        for q in P_[::-1]: cam.append(int(q[cam[-1]]))
        cam = cam[::-1]
    if nome == "idle": empunha.guarda = (cam[0], ARMA[0][:3, :3])
    Y = X[cam].copy(); Y[:, 0] = np.degrees(np.unwrap(np.radians(Y[:, 0])))
    for _ in range(2): Y[1:-1] = .5 * Y[1:-1] + .25 * (Y[2:] + Y[:-2])
    pior = 0
    for k in range(n):
        S, E, W, dw, Rm, falta = braco(k, *Y[k]); g = GS[k]; pior = max(pior, math.degrees(math.acos(np.clip(un(W - E) @ (Rm @ fr), -1, 1)))); liga = lambda a, b: np.linalg.inv(rigido(g[PAI[a]] if b is None else b) @ np.linalg.inv(R0[PAI[a]]) @ R0[a])
        gu = rigido(g[u_]); gu[:3, :3] = gira(un(g[a_][:3, 3] - g[u_][:3, 3]), un(E - S)) @ gu[:3, :3]; ga = rigido(g[a_]); f0, f1 = un(g[m_][:3, 3] - g[a_][:3, 3]), un(W - E); ga[:3, :3] = gira(f0, f1) @ ga[:3, :3]; ga[:3, 3] = E
        gm = np.eye(4); gm[:3, :3] = Rm @ R0[m_][:3, :3]; gm[:3, 3] = W; al = Rm @ R0[a_][:3, :3]; al = gira(un(Rm @ (R0[m_][:3, 3] - R0[a_][:3, 3])), f1) @ al; e0, e1 = ga[:3, 0] - f1 * (ga[:3, 0] @ f1), al[:, 0] - f1 * (al[:, 0] @ f1); tw = math.atan2(np.cross(e0, e1) @ f1, e0 @ e1); ga[:3, :3] = rot(f1, tw * .6) @ ga[:3, :3]
        L[k, u_] = liga(u_, None) @ gu; L[k, a_] = liga(a_, gu) @ ga; L[k, m_] = liga(m_, ga) @ gm
        for i in (u_, a_, m_): L[k, i, :3, 3] = 0
    print("PEGADA %-13s giro %4.0f a %4.0f, punho dobra no máximo %.0f graus" % (nome, Y[:, 0].min(), Y[:, 0].max(), pior)); return L, ARMA
def gira(a, b):
    """menor rotação que leva a direção a na direção b"""
    v = np.cross(a, b); c = float(a @ b); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / max(1e-6, 1 + c)
HASTE = {}
if "empunha" in CFG:
    for a_ in ["idle"] + [x for x in POSE if x != "idle"]:
        if SO and a_ not in SO and a_ != "idle" and not (a_ == "crouch" and any(x.startswith("crouch") for x in SO)): continue
        L_, HASTE[a_] = empunha(a_, *POSE[a_], CFG["empunha"]); POSE[a_] = (L_, POSE[a_][1])
CORPO = CO.mede(bpy, arm, ESC, IX, CFG.get("empunha", {}).get("osso"), CFG.get("pendura", ())); FORCA = np.array([-1 if x["grupo"] == "arma" else 0 for x in CORPO["R"]], np.int64); FM = min([p["folga"] for p in PANOS if not p["fio"]] or [.012])
for p in PANOS:
    X = p["G"].reshape(-1, 3); p["ID"], p["BE"] = CO.amostras(p["nl"], p["nc"], p["G"], p["fecha"], p["fio"]); f_ = min(.014, max(.004, p["folga"])) if p["fio"] else min(.034, .014 + (p["folga"] - FM))      # panos por cima dos outros guardam a distância entre as camadas
    p["MG"], p["COBRE"] = CO.folgas(CORPO, p, X, p["ID"], p["BE"], f_, ("tronco", "pernas", "arma") if p["nome"] in CFG.get("solta_do_braco", []) else ("tronco", "pernas", "bracos", "arma") if not p["fio"] or p["bate"] else ("tronco", "bracos"))
    if p["nome"] in CFG.get("solta_da_mao", []): p["MGS"] = (p["MG"].copy(), p["MG"]); p["MG"][:, [k for k, x in enumerate(CORPO["R"]) if x["grupo"] == "arma" or x["osso"].startswith(("lowerarm", "hand"))]] = -9.      # manto que some atrás da mão: bate só no braço de cima
    cob = {x["osso"][-1]: c for x, c in zip(CORPO["R"], p["COBRE"]) if x["osso"].startswith("upperarm")}; capa = not p["fio"] and not p["fecha"] and p["pai"].startswith("spine_03"); p["sobre"] = p["nome"] in CFG.get("sobre_braco", []); p["so_vestindo"] = np.array([(0 if p["sobre"] and not x["osso"].startswith("upperarm") else 1) * cob.get(x["osso"][-1], 0) if x["grupo"] == "bracos" and capa else int(capa and not p["sobre"] and x["grupo"] == "tronco" and not x["osso"].startswith("clavicle")) for x in CORPO["R"]], np.int64)      # capa que cobre o ombro escorrega para trás do braço: não fica pendurada em cima do cotovelo erguido
    if p["COBRE"].any(): print("COBRE", p["nome"], [x["osso"] for x, c in zip(CORPO["R"], p["COBRE"]) if c])
PAR = CO.camadas(PANOS, normais); PN_ = {p["nome"]: p for p in PANOS}; NCAM = [0]
def descola(Y, vezes=1, busca=True):
    """camadas vizinhas não se atravessam. Y: nome -> posições (muda no lugar)"""
    if not PAR: return
    W_ = {n: np.where(PN_[n]["prende"][:, 0] >= .999, 0., 1.) for n in Y}; am = lambda n: np.einsum("qk,qkc->qc", PN_[n]["BE"], Y[n][PN_[n]["ID"]])
    if busca:
        X_ = {n: am(n) for n in {x[k] for x in PAR for k in "ab"}}
        for c in PAR: CO.perto(X_[c["a"]], X_[c["b"]], c["NN"], .06)
    for _ in range(vezes):
        for c in PAR:
            if (c["NN"] < 0).all(): continue
            a, b = PN_[c["a"]], PN_[c["b"]]; N = normais(Y[c["b"]].reshape(b["nl"], b["nc"], 3), b["fecha"]).reshape(-1, 3) * b["sinal"]; CO.separa(Y[c["a"]], W_[c["a"]], a["ID"], a["BE"], Y[c["b"]], W_[c["b"]], b["ID"], b["BE"], N, c["NN"], c["lado"], .013, .022)
def colide(p, y, w, F, N, cobre=True, cap=.02): return CO.bate(y, w, p["ID"], p["BE"], F, CORPO["T"], CORPO["NU"], CORPO["S"], p["MG"], N, p["COBRE"] if cobre else p["so_vestindo"], cap, 10 ** 6 if cobre or not p["sobre"] else int(p["nl"] * .4) * p["nc"])      # "sobre_braco": manto que veste os ombros (Thallow) segue o próprio lado e só no alto
USO = sorted({x["osso"] for x in CORPO["R"] if x["osso"] != "_haste"} | {b for p in PANOS for b in [*p["ossos"], p["pai"]]} | {"pelvis"})
def ligas(p, dobra=None):
    G, nl, nc = p["G"], p["nl"], p["nc"]; L = []; dobra = p["dobra"] if dobra is None else dobra
    for j in range(nl):
        for i in range(nc):
            for dj, di, k in ((0, 1, 1.), (1, 0, 1.), (1, 1, .45), (1, -1, .45), (0, 2, dobra * .4), (2, 0, dobra * 1.4)):
                if p["fio"] and di: continue
                a, b = j + dj, i + di
                if p["fecha"]: b %= nc
                if 0 <= a < nl and 0 <= b < nc and (a, b) != (j, i): L.append((j * nc + i, a * nc + b, np.linalg.norm(G[j, i] - G[a, b]), min(1, k), 1.30 if (p["fecha"] or p["nc"] > 20) and di else 1.))      # saia inteiriça: a barra abre até 30% quando a perna passa, como um evasê
    cores = []
    for x in L:
        for c in cores:
            if x[0] not in c[0] and x[1] not in c[0]: c[0].update(x[:2]); c[1].append(x); break
        else: cores.append(({x[0], x[1]}, [x]))
    return [(np.array([y[0] for y in c]), np.array([y[1] for y in c]), np.array([y[2] for y in c]), np.array([y[3] for y in c]), np.array([y[4] for y in c])) for _, c in cores]
for p in PANOS: p["comp"] = np.concatenate([np.zeros((1, p["nc"])), np.linalg.norm(np.diff(p["G"], axis=0), axis=2).cumsum(0)]).reshape(-1)      # distância de cada nó até a costura
def parentes(p):
    """as duas mechas mais próximas de cada uma (medidas no meio do comprimento), para o cabelo andar em massa e não se abrir em riscos soltos"""
    G, nc = p["G"], p["nc"]; m = G[p["nl"] // 2]; d = np.linalg.norm(m[:, None] - m[None], axis=2) + np.eye(nc) * 9; q = np.argsort(d, 1)[:, :2] if nc > 2 else np.zeros((nc, 0), int)
    return [(q[:, k], np.linalg.norm(G - G[:, q[:, k]], axis=2).reshape(-1)) for k in range(q.shape[1])]
def acompanha():
    """argola, conta, laço e ponta que foram feitos na curva de uma mecha andam colados nela: cada um tinha a sua conta e eles se separavam"""
    H = [p for p in PANOS if p.get("cabelo") is not None]; H.sort(key=lambda p: -p["nc"]); feitos = set()
    for p in PANOS:
        if not p["fio"]: continue
        U = np.linspace(0, 1, p["nl"]); q_ = None
        for h in H:
            if h is p or (h.get("cabelo") is not None and p.get("cabelo") is not None and (p["nc"], p["nome"]) >= (h["nc"], h["nome"])) or h["nome"] in feitos: continue
            uh = np.linspace(0, 1, h["nl"]); HG = np.stack([np.stack([np.interp(U, uh, h["G"][:, i, k]) for k in range(3)], 1) for i in range(h["nc"])], 1); d = np.linalg.norm(p["G"][:, :, None] - HG[:, None], axis=3).max(0)
            if (d.min(1) < .012).all(): q_ = (h, d.argmin(1), uh, U); break
        if q_: p["segue"] = q_; feitos.add(p["nome"]); print("ACOMPANHA", p["nome"], "->", q_[0]["nome"])
    PANOS.sort(key=lambda p: "segue" in p)
def fios(L): x = tuple(np.concatenate([y[i] for y in L]) for i in range(5)); return (x[0].astype(np.int64), x[1].astype(np.int64), *x[2:])
acompanha()
for p in PANOS:
    if p.get("cabelo") is not None: p["parentes"] = parentes(p)
for p in PANOS: p["fios"] = fios(ligas(p)); p["fios_deitado"] = fios(ligas(p, 0.)) if p.get("macio") else p["fios"]
def estica(y, w, A, B, C, K, S):
    """puxa de volta cada fio que esticou, um depois do outro"""
    for q in range(len(A)):
        a, b = A[q], B[q]; W = w[a] + w[b]
        if W == 0: continue
        dx, dy, dz = y[b, 0] - y[a, 0], y[b, 1] - y[a, 1], y[b, 2] - y[a, 2]; l = math.sqrt(dx * dx + dy * dy + dz * dz)
        if l < 1e-6: continue
        r = C[q]
        if l > r: r = min(l, r * S[q])
        c = (l - r) / l / W * K[q]; u, v = c * w[a], c * w[b]
        y[a, 0] += dx * u; y[a, 1] += dy * u; y[a, 2] += dz * u; y[b, 0] -= dx * v; y[b, 1] -= dy * v; y[b, 2] -= dz * v
try:
    from numba import njit; estica = njit(cache=False)(estica)      # sem o numba também roda, só que bem mais devagar
except ImportError: print("sem numba: vai demorar")
def vento(a, k, n):
    """m/s; +y = para trás do lutador, z para cima. É o ar que ele corta: o jogo move o boneco e a animação fica parada"""
    q = k / max(1, n - 1); v = np.array([0., .9, 0.]); f = lambda *y: I(q, np.linspace(0, 1, len(y)), y)
    if a == "walk_fwd": v[1] = 1.9
    elif a == "walk_back": v[1] = -.7
    elif a == "dash_fwd": v[1] = 5.0
    elif a == "dash_back": v[1] = -4.0
    elif a == "jump": v[2] = f(-2.6, -1.6, 1.0, 2.7, 3.1)
    elif a in ("jump_kick", "jump_punch"): v[1] = 1.2; v[2] = f(.6, 1.7, 2.7)
    elif a in ("hit_high", "hit_low"): v[1] = f(-1.0, -3.4, -1.0, .4)
    elif a == "knockdown": v[1] = f(-3.5, -3.5, -.6, 0); v[2] = I(q, [0, .25, .5, .6, 1], [-.5, 1.6, 2.6, 0, 0])
    elif a == "rola": v[1] = f(0, -3., -3., -2., .5, .9)
    elif a in ("intro", "victory", "special"): v[1] = 1.9
    if a in CFG.get("vento", {}): v = np.array([f(*c) if isinstance(c, list) else c for c in CFG["vento"][a]], float)
    return v
DEITA = ("knockdown", "getup", "rola"); NO_AR = ("jump", "ascensao", "limiar_queda"); CAI = {p["nome"]: float(np.linalg.norm(np.diff(p["G"], axis=0), axis=-1).sum(0).mean()) for p in PANOS}      # comprimento de cada pano
def frente(p):
    """0 a 1 por coluna: quanto o pano da cintura fica bem na frente do corpo"""
    t = p["G"][0]; g = np.degrees(np.arctan2(np.abs(t[:, 0]), -t[:, 1])); u = np.clip((70 - g) / 40, 0, 1); return u * u * (3 - 2 * u)
MOLE = {p["nome"]: frente(p) for p in PANOS if p["pai"] == "pelvis" and not p["fio"]}
LACOS = ("idle", "walk_fwd", "walk_back", "crouch", "passinho"); SUB = 16; KS = 10 / SUB; hom = lambda P: np.c_[P, np.ones(len(P))]
def pose(nome, k):
    L, T = POSE[nome]; g = fk(L[k], T[k]); e = {b: rigido(g[IX[b]]) for b in USO}; e["_haste"] = rigido(HASTE[nome][k]) if nome in HASTE else np.eye(4); return e
def le(nome):
    """simulação que já está na pasta"""
    try: z = np.load(os.path.join(PASTA or "", nome + ".npz")); return [{s: z[s][k] for s in z.files} for k in range(len(POSE[nome][0]))]
    except OSError: return None
def guarda(nome, R):
    if PASTA: a = os.path.join(PASTA, nome + ".npz"); np.savez(a + ".%d.npz" % os.getpid(), **{s: np.array([x[s] for x in R]) for s in R[0]}); os.replace(a + ".%d.npz" % os.getpid(), a)
PARADO = {}
def parado(nome, k=0):
    """(pano, pose) num quadro de outra animação: o começo do idle e do crouch, de onde os golpes saem e para onde voltam; o fim da queda, de onde o levantar continua"""
    if nome not in PARADO:
        R = le(nome)
        if not R: R = simula(nome, *POSE[nome]); guarda(nome, R)
        PARADO[nome] = (R[k], pose(nome, k))
    return PARADO[nome]
def longe(a, b): d = np.linalg.norm(a - b, axis=1); return float(d[len(d) // 2:].mean())      # metade de baixo do pano
def firma(p, y, fixo):
    """fio não estica: numa arrancada a ponta ficava para trás, solta da cabeça"""
    nl, nc = p["nl"], p["nc"]; Y = y.reshape(nl, nc, 3); r0 = np.linalg.norm(np.diff(p["G"], axis=0), axis=2) * 1.05; fx = fixo.reshape(nl, nc)
    for l in range(1, nl): d = Y[l] - Y[l - 1]; c = np.linalg.norm(d, axis=1); Y[l] = np.where((fx[l] | (c <= r0[l - 1]))[:, None], Y[l], Y[l - 1] + d * (r0[l - 1] / np.maximum(c, 1e-9))[:, None])
def simula(nome, L, T):
    """em que partes do corpo cada pano bate nesta ação; depois devolve como estava (uma simulação chama outra: o golpe parte da pose parada)"""
    antes = [p["MG"] for p in PANOS]
    for p in PANOS:      # "solta_da_mao" vale fora destas ações: agachado, o antebraço fica de frente para o manto e o pano tem que encostar nele
        if "MGS" in p: p["MG"] = p["MGS"][not nome.startswith(tuple(CFG.get("mao_encosta_em", ["\0"])))]
        if nome in CFG.get("braco_solto_em", {}).get(p["nome"], []): p["MG"] = p["MG"].copy(); p["MG"][:, [k for k, x in enumerate(CORPO["R"]) if x["grupo"] == "bracos"]] = -9.      # ações em que o braço sobe por baixo da capa e a jogava inteira por cima do ombro
    try: return simula_(nome, L, T)
    finally:
        for p, m in zip(PANOS, antes): p["MG"] = m
def simula_(nome, L, T):
    n = len(L); laco = nome in LACOS; E = [pose(nome, k) for k in range(n)]; IP = {b: np.linalg.inv(rigido(R0[IX[b]])) for b in USO}; IP["_haste"] = np.eye(4)
    NEU = {} if nome in ("idle", "crouch", "intro", "_retrato") else {b: pose(b, 0) for b in ("idle", "crouch") if b in POSE}
    neutra = lambda e: min(((max(np.linalg.norm(e[b][:3, 3] - e["pelvis"][:3, 3] - f[b][:3, 3] + f["pelvis"][:3, 3]) for b in USO), q) for q, f in NEU.items()), default=(9, None))      # qual das duas poses paradas está mais perto, e a quantos metros
    dur = {"jab": .050, "crouch_punch": .050, "cross": .055, "kick_front": .055, "kick_round": .060, "dash_fwd": .055, "dash_back": .055}.get(nome, 1 / 15); dt = dur / SUB
    def corpo(p, e): return sum(p["W"][:, i:i + 1] * (hom(p["G"].reshape(-1, 3)) @ (e[b] @ IP[b]).T)[:, :3] for i, b in enumerate(p["ossos"]))
    if SECO: return [{p["nome"]: corpo(p, e) for p in PANOS} for e in E]
    EST = {}; VA = {}      # VA: velocidade da cabeça no passo anterior, para cada cabelo
    def mecha(p, e, x, v, dq, ven, tt, F):
        nl, nc = p["nl"], p["nc"]; alvo = corpo(p, e); seg = 1 - (1 - p["prende"]) ** KS; fixo = seg[:, 0] >= .999; w = np.where(fixo, 0., 1.); desce = np.repeat(np.linspace(0, 1, nl), nc)[:, None]; i = np.tile(np.arange(nc), nl)
        if p.get("onda"): g = 2 * math.pi * tt / (n * dur) * max(1, round(n * dur * .8)) - desce[:, 0] * 3.2 + i * 1.9; alvo = alvo + p["onda"] * desce * np.stack([.5 * np.cos(g), .5 * np.sin(g + 1), np.sin(g)], 1)      # volta ao começo junto com o laço da animação
        raj = np.stack([.25 * np.sin(tt * 6.1 + i * 1.7), .55 * np.sin(tt * 4.7 + i * .5) + .3 * np.sin(tt * 9.3 + i), .35 * np.sin(tt * 5.9 + i * .9)], 1); f = ((ven + raj) * p["vento"] - v) * 4.2 / p["peso"]; f[:, 2] -= p.get("cai", 2.5)
        v = (v + f * dt) * .965 ** KS; y = x + v * dt + dq * p["inercia"] * (1 - desce); y[fixo] = alvo[fixo]; y += (alvo - y) * seg
        for _ in range(8): estica(y, w, *p["fios"])
        if p["bola"]:
            c = (e[p["pai"]] @ IP[p["pai"]] @ np.r_[p["bola"][0], 1])[:3]; d = y - c; l = np.linalg.norm(d, axis=1); m = (l < p["bola"][1]) & ~fixo; y[m] = c + d[m] / l[m][:, None] * p["bola"][1]
            if p.get("rosto"):      # quem recua depressa joga o cabelo para a frente: a mecha que nasce atrás volta em vez de tapar o rosto
                M_ = e[p["pai"]] @ IP[p["pai"]]; b_, r_ = np.array(p["bola"][0]), p["bola"][1]; tapa = lambda P: (P[:, 1] < b_[1] - .1 * r_) & (P[:, 2] < b_[2] + .45 * r_) & (P[:, 2] > b_[2] - 1.9 * r_) & (np.abs(P[:, 0]) < 1.7 * r_)
                m = tapa((y - M_[:3, 3]) @ M_[:3, :3]) & ~tapa(p["G"].reshape(-1, 3)) & ~fixo; y[m] += (alvo[m] - y[m]) * .4
        for _ in range(2): colide(p, y, w, F, y, False); estica(y, w, *p["fios"])
        firma(p, y, fixo)
        y[:, 2] = np.maximum(y[:, 2], .014); nv = (y - x) / dt; sp = np.linalg.norm(nv, axis=1, keepdims=True); return y, nv * np.minimum(1, 7. / np.maximum(sp, 1e-6))
    def cabelo(p, e, ea, x, v, ven, tt, F):
        """mecha de cabelo. O penteado do modelo é o cabelo parado com a cabeça em pé: cada mecha é um pêndulo em volta dele. Quando a cabeça inclina,
        o peso puxa para o novo "para baixo", então o rabo cai em vez de ficar duro e deitado no ar; quando ela para, ele ainda balança e assenta"""
        nl, nc = p["nl"], p["nc"]; alvo = corpo(p, e); M_ = e[p["pai"]] @ IP[p["pai"]]; R = M_[:3, :3]; comp = np.maximum(p["comp"], .03)[:, None]; desce = np.repeat(np.linspace(0, 1, nl), nc)[:, None]; i = np.tile(np.arange(nc), nl)
        seg = 1 - (1 - p["prende"]) ** KS; fixo = seg[:, 0] >= .999; w = np.where(fixo, 0., 1.); seg = seg * np.interp(desce, [0, .15, .45, 1], [1, .8, .14, .08])
        # no pulo o jogo sobe e desce a 7 m/s: na descida o cabelo levanta
        G_ = 28.; baixo = np.array([0, 0, -1.]); raj = np.stack([.25 * np.sin(tt * 6.1 + i * .35), .55 * np.sin(tt * 4.7 + i * .12) + .3 * np.sin(tt * 9.3 + i * .2), .2 * np.sin(tt * 5.9 + i * .3)], 1)
        k_ = G_ / comp * (1 + 9 * max(0, 1 - p["cabelo"])); freio = (.85 + .75 * (1 - min(1, p["cabelo"]))) * np.sqrt(k_)      # mecha curta balança mais rápido que a comprida: o freio segue a frequência de cada uma, senão a curta fica em pé tremendo
        f = G_ * (baixo - R @ baixo) * p["cabelo"] - k_ * (x - alvo) + (ven * ([1, 1, 2.3] if nome.startswith("jump") else 1) + raj) * p["vento"] * 6. / p["peso"]
        da = alvo - corpo(p, ea); raiz = np.tile(da[:nc], (nl, 1)); da = da + (raiz - da) * desce * max(0, 1 - 2.5 * max(0, 1 - p["cabelo"])); va = da / dt      # velocidade da cabeça: a mecha curta gira junto, a comprida só é levada pela raiz
        leva = np.array([.42, .42, .66]) + .65 * (1 - min(1, p["cabelo"])); v = v + (va - VA.get(p["nome"], va)) * np.minimum(.95, leva); VA[p["nome"]] = va      # parte da arrancada vai junto; o resto é o que faz a mecha ficar para trás e depois passar do ponto
        v = va + (v - va + (f - 1.2 * v) * dt) / (1 + freio * dt)      # o freio é contra a própria cabeça; contra o ar, só o 1.2
        for q, _ in p["parentes"]: V = v.reshape(nl, nc, 3); v = (V * .97 + V[:, q] * .03).reshape(-1, 3)
        y = x + v * dt; y[fixo] = alvo[fixo]; y += (alvo - y) * seg
        for _ in range(6): estica(y, w, *p["fios"])
        for q, r in p["parentes"]:      # nem se atravessam nem se abrem: a distância para a vizinha fica perto da do penteado
            Y = y.reshape(nl, nc, 3); d = (Y[:, q] - Y).reshape(-1, 3); l = np.linalg.norm(d, axis=1); c = np.clip(l, r * .55, r * 1.5 + .006); y += np.where(fixo, 0, .25 * (l - c) / np.maximum(l, 1e-6))[:, None] * d
        if p["bola"]:
            c = M_[:3, :3] @ np.array(p["bola"][0]) + M_[:3, 3]; d = y - c; l = np.linalg.norm(d, axis=1); m = (l < p["bola"][1]) & ~fixo; y[m] = c + d[m] / l[m][:, None] * p["bola"][1]
            b_, r_ = np.array(p["bola"][0]), p["bola"][1]; g_ = p["G"].reshape(-1, 3); q = (y - M_[:3, 3]) @ R; m = (q[:, 2] < b_[2] + .7 * r_) & (q[:, 2] > b_[2] - 2.1 * r_) & (np.abs(q[:, 0]) < 1.9 * r_) & (g_[:, 1] > b_[1] - .95 * r_) & ~fixo
            so = np.maximum(0, g_[:, 1] - .16 * r_ - q[:, 1]); y += np.where(m, so * .7, 0)[:, None] * R[:, 1]      # na altura do rosto a mecha não avança além do lugar dela no penteado: o olho continua à mostra
            q = ((y - M_[:3, 3]) @ R)[:, 1]; lim = np.minimum(b_[1] + .30 * r_, g_[:, 1]); m = (g_[:, 1] > b_[1] + .30 * r_) & (q < lim) & ~fixo; y[m] += (R[:, 1] * (lim - q)[:, None])[m] * .5      # o que nasce atrás da nuca não dá a volta no pescoço
        for _ in range(2): colide(p, y, w, F, y, False); estica(y, w, *p["fios"])
        firma(p, y, fixo); y[:, 2] = np.maximum(y[:, 2], .014); nv = (y - x) / dt; sp = np.linalg.norm(nv, axis=1, keepdims=True); return y, nv * np.minimum(1, 6. / np.maximum(sp, 1e-6))
    def passo(e, ea, ven, tt, veste=False):
        dq = e["pelvis"][:3, 3] - ea["pelvis"][:3, 3]; F = CO.posa(CORPO, e, IP); deitado = nome == "knockdown" or nome in ("getup", "rola") and (e["pelvis"] @ IP["pelvis"])[2, 2] < .7
        for p in PANOS:
            x, v = EST[p["nome"]]; nl, nc = p["nl"], p["nc"]
            if "segue" in p: h, q, uh, U = p["segue"]; H = EST[h["nome"]][0].reshape(h["nl"], h["nc"], 3)[:, q]; EST[p["nome"]] = (np.stack([np.stack([np.interp(U, uh, H[:, a, k]) for k in range(3)], 1) for a in range(nc)], 1).reshape(-1, 3), v); continue
            if p["fio"]: EST[p["nome"]] = cabelo(p, e, ea, x, v, ven, tt, F) if p.get("cabelo") is not None else mecha(p, e, x, v, dq, ven, tt, F); continue
            q = x.reshape(nl, nc, 3); N = normais(q, p["fecha"]).reshape(-1, 3); alvo = corpo(p, e); fi = p["fios_deitado"] if deitado else p["fios"]; NA = normais(alvo.reshape(nl, nc, 3), p["fecha"]).reshape(-1, 3) * p["sinal"]
            desce = np.repeat(np.linspace(0, 1, nl), nc)[:, None]
            if deitado and p["dentro"] > 1: alvo[:, 2] -= .26 * desce[:, 0] * np.tile(MOLE[p["nome"]], nl) * (1 - max(0., (e["pelvis"] @ IP["pelvis"])[2, 2]))      # saia armada: a frente subia junto com os joelhos e ficava em pé no ar, um volume estranho no quadril. Quanto mais deitado, mais ela baixa até as coxas
            raj = np.array([0, .45 * math.sin(tt * 5.1) + .25 * math.sin(tt * 8.7 + 1), .15 * math.sin(tt * 6.3)]) + np.array([.30, .22, .15]) * np.sin(tt * 7.3 + np.arange(len(x)) * .61)[:, None]
            rel = (ven + raj) * p["vento"] - v; pn = (rel * N).sum(1, keepdims=True); f = (N * pn * 4.6 + rel * .60) / p["peso"]; f[:, 2] -= 9.8
            v = (v + f * dt) * .986 ** KS; y = x + v * dt + dq * p["inercia"] * (1 - desce); seg = 1 - (1 - p["prende"]) ** KS; fixo = seg[:, 0] >= .999; y[fixo] = alvo[fixo]; w = np.where(fixo, 0., 1.); NO = N * p["sinal"]
            if p["pai"].startswith(("spine_03", "clavicle")) and not p["fecha"] and fixo.any():      # capa não vira por cima da cabeça nem fica deitada no ar sem vento que a segure
                h = y[fixo, 2].max() + .03; so = y[:, 2] - h; y[:, 2] -= np.maximum(so, 0) * .5
                m = p["comp"] * .45 * (1 - min(1, float(np.linalg.norm(ven)) * p["vento"] / 4.5)); so = y[:, 2] - np.maximum(h - m, alvo[:, 2] + .06); y[:, 2] -= np.maximum(so, 0) * .22
            if nome in CFG.get("cauda", {}).get(p["nome"], []): fundo = np.maximum(0, .014 - alvo[:, 2]); no_chao = alvo + np.stack([0 * fundo, fundo * .9, fundo], 1); y += (no_chao - y) * np.where(fixo, 0, .04)[:, None]      # capa mais comprida que a altura de quem agachou: ela acompanha as costas e a sobra corre pelo chão para trás, em vez de estufar como um balão
            if p["nome"] in MOLE and not deitado:      # pano da cintura não vira para cima nem aponta: só passa do limite com a coxa por baixo. Na frente o limite é mais curto (tira esticada para a frente lembra outra coisa)
                g = (.22 + .13 * MOLE[p["nome"]]) if nome.startswith(NO_AR) else (.27 + .36 * MOLE[p["nome"]]); teto = np.tile(y[:nc, 2], nl) - np.tile(g, nl) * desce[:, 0] * CAI[p["nome"]]; so = y[:, 2] - teto; y[:, 2] -= np.where(fixo, 0, np.maximum(so, 0) * (.35 + .2 * np.tile(MOLE[p["nome"]], nl)))
                fr = alvo[:, 1] - y[:, 1] - .012 - .045 * desce[:, 0]; y[:, 1] += np.where(fixo, 0, np.maximum(fr, 0) * .5 * np.tile(MOLE[p["nome"]], nl))      # e o da frente acompanha as coxas: não voa adiante delas
            if p["nome"] in MOLE and deitado: d = ((y - alvo) * NA).sum(1) - .03 - .09 * desce[:, 0]; y -= NA * np.where(fixo, 0, np.maximum(d, 0) * .5)[:, None]      # caindo e caído, a saia fica junto do corpo: de pé em cima do quadril lembrava outra coisa
            if p.get("macio") and deitado:      # a tira da frente encaixa entre as coxas, vira uma calha e passava reta por cima do joelho, como uma tábua: dali em diante ela desce pela canela
                j = np.array([e[b][:3, 3] for b in ("calf_l", "calf_r")]); so = y[:, 2] - j[:, 2].max() - .05 + 1.3 * np.maximum(0, j[:, 1].min() - y[:, 1]); y[:, 2] -= np.where(fixo, 0, np.maximum(so, 0) * .5)
            for it in range(14):
                estica(y, w, *fi)
                if it % 2 or it == 13:
                    alto = (desce[:, 0] < (min(p["dentro"], .3) if deitado else p["dentro"])) & ~fixo; d = ((y - alvo) * NA).sum(1); m = (d < -.010) & alto; y[m] -= NA[m] * (d[m] + .010)[:, None]
                    colide(p, y, w, F, NO if veste or p["sobre"] else NA, veste)      # depois de vestida, "para fora" é as costas de quem usa, não o lado do pano (que dobra)
                    y[:, 2] = np.maximum(y[:, 2], .014)
            y += (alvo - y) * seg
            for _ in range(3): colide(p, y, w, F, NO if veste or p["sobre"] else NA, veste); estica(y, w, *fi)
            nv = (y - x) / dt; sp = np.linalg.norm(nv, axis=1, keepdims=True); EST[p["nome"]] = (y, nv * np.minimum(1, 7. / np.maximum(sp, 1e-6)))
    passo_ = passo
    def passo(e, ea, ven, tt, veste=False):
        passo_(e, ea, ven, tt, veste); NCAM[0] += 1; descola({n: v[0] for n, v in EST.items()}, 1, NCAM[0] % 4 == 0)
    tt = 0.; e0 = E[0]; pe = {b: e0["pelvis"] @ IP["pelvis"] @ rigido(R0[IX[b]]) for b in USO}; pe["_haste"] = e0["pelvis"] @ IP["pelvis"]; ant = pe      # veste com o corpo em pé e só depois vai para a pose
    VA.clear()
    for p in PANOS: x = corpo(p, pe); EST[p["nome"]] = (x, np.zeros_like(x))
    chao = parado("knockdown", -1) if nome in ("getup", "rola") and "knockdown" in POSE else None; sai_de = None if chao or nome.startswith(("jump", *NO_AR)) else neutra(E[0])[1]
    if chao:      # quem levanta começa com o pano do jeito que ele ficou no chão
        VA.clear()
        for p in PANOS: x = chao[0][p["nome"]].copy(); EST[p["nome"]] = (x, np.zeros_like(x))
        ant = chao[1]
        for a in range(int(220 / KS)): e = {b: mistura(chao[1][b], E[0][b], min(1, a * KS / 90)) for b in E[0]}; passo(e, ant, np.zeros(3), tt); ant = e; tt += dt
    if sai_de:      # golpe, passo e defesa partem do pano como ele está na pose parada: vestir de novo podia deixar a aba do outro lado da perna
        x0, f0 = parado(sai_de); ant = f0
        VA.clear()
        for p in PANOS: x = x0[p["nome"]].copy(); EST[p["nome"]] = (x, np.zeros_like(x))
        for a in range(int(110 / KS)): e = {b: mistura(f0[b], E[0][b], min(1, a * KS / 60)) for b in E[0]}; passo(e, ant, vento(nome, 0, n) if laco else np.array([0, .9, 0.]), tt); ant = e; tt += dt
    for a in range(0 if chao or sai_de else int(170 / KS)):
        e = {b: mistura(pe[b], E[0][b], min(1, max(0, (a * KS - 15) / 90))) for b in pe}; passo(e, ant, vento(nome, 0, n) if laco or nome.startswith("jump") else np.array([0, .9, 0.]), tt, a * KS < 60); ant = e; tt += dt
    R = []; foto = lambda: {k: v[0].copy() for k, v in EST.items()}
    def volta(grava):
        nonlocal tt
        for k in range(n):
            if k or laco:
                A, C = E[(k - 1) % n], E[k]; ant = A
                for s in range(1, SUB + 1): e = {b: mistura(A[b], C[b], s / SUB) for b in pe}; passo(e, ant, vento(nome, k, n), tt); ant = e; tt += dt
            if grava: R.append(foto())
    if laco:
        for _ in range(1 if n > 30 else 2): volta(False)
    volta(True)
    if not laco and not nome.startswith("jump"):      # chega ao fim já caindo no lugar: o próximo movimento começa dali
        deitado = nome == "knockdown"      # no chão não venta: o pano termina de cair e fica deitado em cima do corpo
        for _ in range(int((420 if deitado else 100) / KS)): passo(E[-1], E[-1], np.array([0, 0. if deitado else .9, 0.]), tt); tt += dt
        F_ = foto(); m = min(6 if deitado else 4, max(1, n // 2)); d1, volta_a = neutra(E[-1]); virou = []
        if d1 < .07:      # termina na pose parada: o pano acaba como a pose parada começa
            x1, f1 = parado(volta_a); dp = E[-1]["pelvis"][:3, 3] - f1["pelvis"][:3, 3]; alvo_ = {s: x1[s] + dp for s in F_}; virou = [s for s in F_ if longe(F_[s], alvo_[s]) > .08]; F_ = alvo_
        if virou:      # ficou preso ou virado do avesso: simula de trás para a frente, a partir da pose parada, e troca de um para o outro no quadro em que os dois estão mais perto
            cedo = CFG.get("volta_em", {}).get(nome); k1 = max(1, cedo - 1 if cedo else n // 3); T_ = {n - 1: {s: F_[s].copy() for s in F_}}; ant = E[-1]
            VA.clear()
            for s in F_: EST[s] = (F_[s].copy(), np.zeros_like(F_[s]))
            for k in range(n - 1, k1, -1):
                for s in range(1, SUB + 1): e = {b: mistura(E[k][b], E[k - 1][b], s / SUB) for b in E[k]}; passo(e, ant, vento(nome, k - 1, n), tt); ant = e; tt += dt
                T_[k - 1] = foto()
            k0 = cedo + 1 if cedo else min(range(k1 + 1, max(k1 + 2, n - 2)), key=lambda k: sum(longe(R[k][s], T_[k][s]) for s in virou)); print("VOLTA %-12s troca no quadro %d de %d:" % (nome, k0, n), " ".join("%s %.0f cm" % (s, 100 * longe(R[k0][s], T_[k0][s])) for s in virou), flush=True)
            for k in range(k0 - 1, n):
                w = min(1, (k - k0 + 2) / 4)
                for s in virou: R[k][s] = R[k][s] * (1 - w) + T_[k][s] * w
        for k in range(n - m, n):
            w = (k - (n - m) + 1) / m; w = w * w * (3 - 2 * w); dp = E[k]["pelvis"][:3, 3] - E[-1]["pelvis"][:3, 3]
            for s in F_:
                if s not in virou: R[k][s] = R[k][s] * (1 - w) + (F_[s] + dp) * w
    if laco:      # emenda o fim no começo
        A = [dict(r) for r in R]; R.clear(); volta(True); m = min(4, n // 2)
        for k in range(m):
            w = (k + 1) / (m + 1)
            for s in A[k]: A[k][s] = R[k][s] * (1 - w) + A[k][s] * w
        R = A
    for k in range(n): F = CO.posa(CORPO, E[k], IP); descola(R[k], 6)
    for k in range(n):      # emenda mistura duas poses do pano: passa a limpo contra o corpo daquele quadro
        F = CO.posa(CORPO, E[k], IP)
        for p in PANOS:
            y = R[k][p["nome"]]; w = np.where(p["prende"][:, 0] >= .999, 0., 1.); NO = y if p["fio"] else normais(y.reshape(p["nl"], p["nc"], 3), p["fecha"]).reshape(-1, 3) * p["sinal"]
            NA = NO if p["fio"] or p["sobre"] else normais(corpo(p, E[k]).reshape(p["nl"], p["nc"], 3), p["fecha"]).reshape(-1, 3) * p["sinal"]
            for _ in range(8): colide(p, y, w, F, NA, False, .015); estica(y, w, *p["fios_deitado" if nome in DEITA else "fios"])
            y[:, 2] = np.maximum(y[:, 2], .014)
    return R
def quadro_local(P, fecha):
    N = normais(P, fecha); T = np.gradient(P, axis=-3); T /= np.linalg.norm(T, axis=-1, keepdims=True) + 1e-9; Bn = np.cross(N, T); Bn /= np.linalg.norm(Bn, axis=-1, keepdims=True) + 1e-9; return np.stack([Bn, T, np.cross(T, Bn)], -1)
def quadro_fio(P, G, Rh):
    T, T0 = np.gradient(P, axis=0), np.gradient(G, axis=0) @ Rh.T; T /= np.linalg.norm(T, axis=-1, keepdims=True) + 1e-9; T0 /= np.linalg.norm(T0, axis=-1, keepdims=True) + 1e-9
    return np.array([[gira(T0[j, i], T[j, i]) @ Rh for i in range(P.shape[1])] for j in range(P.shape[0])])
REST = {b: np.array(BS[b].matrix_local) for b in NOVOS}; arm.animation_data_create()
def visto(nome, n, so, menos): return np.where([(nome in so and so[nome][0] <= k <= so[nome][1]) if so is not None else not (nome in menos and menos[nome][0] <= k <= menos[nome][1]) for k in range(n)], 1., 1e-4)
def grava(nome, L, T, R):
    GF = [fk(L[k], T[k]) for k in range(len(L))]; a = bpy.data.actions[nome] if SOMA else bpy.data.actions.new(nome); a.use_fake_user = True; sl = a.slots[0] if SOMA else a.slots.new("OBJECT", "Armature"); cb = action_ensure_channelbag_for_slot(a, sl); n = len(L); fr = 1 + 2 * np.arange(n)
    for k, v in PROPS.get(nome, {}).items(): a[k] = v
    a["chao"] = "livre"; a["origem_zero"] = 1
    if nome in LACOS: a["loop"] = True
    def curva(b, canal, i, y):
        f = cb.fcurves.new('pose.bones["%s"].%s' % (b, canal), index=i); f.keyframe_points.add(n); f.keyframe_points.foreach_set("co", np.stack([fr, y], 1).astype(np.float32).ravel()); f.keyframe_points.foreach_set("interpolation", np.ones(n, np.uint8)); f.update()
    def matriz(b, X):
        arm.pose.bones[b].rotation_mode = "QUATERNION"; q = [Matrix(m).to_quaternion() for m in X]
        for k in range(1, n):
            if q[k].dot(q[k - 1]) < 0: q[k].negate()
        q = np.array([x[:] for x in q]); esc = np.linalg.norm(X[:, :3, :3], axis=1)
        for i in range(4): curva(b, "rotation_quaternion", i, q[:, i])
        if np.abs(X[:, :3, 3]).max() > 1e-6:
            for i in range(3): curva(b, "location", i, X[:, i, 3])
        if np.abs(esc - 1).max() > 1e-3:
            for i in range(3): curva(b, "scale", i, esc[:, i])
    if SOMA and "perfil" in CFG and nome != "passinho":      # só a cabeça é regravada
        for f in [f for f in cb.fcurves if f.data_path == 'pose.bones["head"].rotation_quaternion']: cb.fcurves.remove(f)
    for i in ([IX["head"]] if "perfil" in CFG and nome != "passinho" else []) if SOMA else VIVO:
        X = L[:, i].copy()
        if OSSOS[i] == "pelvis":
            r = R0[i][:3, :3]
            for k in range(n):
                gp = GF[k][PAI[i]][:3, :3] if PAI[i] >= 0 else np.eye(3); rp = np.linalg.inv(R0[PAI[i]][:3, :3]) if PAI[i] >= 0 else np.eye(3); X[k, :3, 3] += np.linalg.inv(gp @ rp @ r) @ T[k]
        if OSSOS[i] in TORCE and nome not in TORCE[OSSOS[i]][1]: X[:, :3, :3] = X[:, :3, :3] @ np.array(TORCE[OSSOS[i]][0])
        if nome in TORCE_EM.get(OSSOS[i], {}):
            ex, gr = TORCE_EM[OSSOS[i]][nome]
            for k, g_ in enumerate(I(np.linspace(0, 1, n), np.linspace(0, 1, len(gr)), gr)): X[k, :3, :3] = X[k, :3, :3] @ np.array(Matrix.Rotation(math.radians(g_), 3, ex))
        fx = np.array(FIXO_EM[nome][OSSOS[i]]) if OSSOS[i] in FIXO_EM.get(nome, {}) else FIXO.get(OSSOS[i])
        if fx is not None: X[:, :3, :3] = fx
        if OSSOS[i] in ESC: X[:, :3, :3] *= ESC[OSSOS[i]]
        if OSSOS[i] in CFG.get("aparece", {}): X[:, :3, :3] *= visto(nome, n, *CFG["aparece"][OSSOS[i]])[:, None, None]      # a lança do Kobar: tem pose própria e some quando é arremessada
        matriz(OSSOS[i], X)
    for b, (so, menos) in CFG.get("aparece", {}).items():      # arma que surge do nada: escala quase zero fora da hora dela
        if b not in IX: X = np.tile(np.eye(4), (n, 1, 1)); X[:, :3, :3] *= (visto(nome, n, so, menos) * ESC.get(b, 1.))[:, None, None]; matriz(b, X)
    if nome in HASTE:      # a haste não acompanha a mão: continua no lugar em que o golpe acerta
        b = CFG["empunha"]["osso"]; m = IX["hand_" + CFG["empunha"]["l"]]; rb = np.array(BS[b].matrix_local); e = np.diag([ESC.get(OSSOS[m], 1.)] * 3 + [1.]); matriz(b, np.array([np.linalg.inv(GF[k][m] @ e @ np.linalg.inv(R0[m]) @ rb) @ HASTE[nome][k] @ rb for k in range(n)]))
    for p in PANOS:
        nl, nc = p["nl"], p["nc"]; P = np.array([r[p["nome"]] for r in R]).reshape(n, nl, nc, 3); g = np.array([x[IX[p["pai"]]] for x in GF]); rp = R0[IX[p["pai"]]]
        if p["fio"]: Q = np.array([quadro_fio(x, p["G"], rigido(g[k])[:3, :3] @ rigido(rp)[:3, :3].T) for k, x in enumerate(P)]); Q0 = np.tile(np.eye(3), (nl, nc, 1, 1))
        else: Q = np.array([quadro_local(x, p["fecha"]) for x in P]); Q0 = quadro_local(p["G"], p["fecha"])
        for j in range(nl):
            for i in range(nc):
                b = "pano_%s_%d_%d" % (p["nome"], j, i); A = np.tile(np.eye(4), (n, 1, 1))
                for k in range(n): A[k, :3, :3] = Q[k, j, i] @ Q0[j, i].T @ REST[b][:3, :3]
                A[:, :3, 3] = P[:, j, i]; matriz(b, np.array([np.linalg.inv(g[k] @ np.linalg.inv(rp) @ REST[b]) @ A[k] for k in range(n)]))
if "intro" in POSE:      # pose só do retrato: a da entrada com a cabeça reta (nome com "_": o render dos sprites pula)
    L, T = POSE["intro"][0][:1].copy(), POSE["intro"][1][:1].copy(); g = fk(L[0], T[0]); hd, p = IX["head"], PAI[IX["head"]]; gi = lambda x, z: np.array(Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(x), 3, "X"))
    L[0, hd, :3, :3] = np.linalg.inv(g[p][:3, :3] @ np.linalg.inv(R0[p][:3, :3]) @ R0[hd][:3, :3]) @ gi(-3, -8) @ R0[hd][:3, :3]; POSE["_retrato"] = (np.repeat(L, 2, 0), np.repeat(T, 2, 0))
    if "intro" in HASTE: HASTE["_retrato"] = [HASTE["intro"][0]] * 2
ORDEM = ("idle", "crouch", "knockdown")      # as poses paradas e a queda primeiro: as outras partem do pano delas
for nome, (L, T) in sorted(POSE.items(), key=lambda x: ORDEM.index(x[0]) if x[0] in ORDEM else 9):
    if SO and nome not in SO: continue
    R = le(nome)
    if not R:
        R = simula(nome, L, T); guarda(nome, R)
        est = max([np.linalg.norm(np.diff(np.array([r[p["nome"]] for r in R]).reshape(-1, p["nl"], p["nc"], 3), axis=1), axis=-1).max() / np.linalg.norm(np.diff(p["G"], axis=0), axis=-1).max() for p in PANOS], default=0.); print("PANO %-12s %2d quadros, fio mais esticado %.0f%%" % (nome, len(L), 100 * est), flush=True)
    if sai: grava(nome, L, T, R)
if sai:
    a = bpy.data.actions.get("idle") or bpy.data.actions[0]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]; arm.location = (0, 0, 0); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sai), compress=True)
print("TECIDO OK")
