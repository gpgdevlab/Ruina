"""Põe a corrente e o balde do Zahrak em cada quadro. Roda depois do assenta.py, com as mãos já no lugar final.
A corrente é uma fila de pontos com peso: uma ponta sai do punho, a outra prende na alça do balde. Nos golpes o golpes_<id>.py diz onde o balde está
("bal": frente, lado, cima, em metros, contados do chão) e quanta corrente saiu da mão ("cl"); quando "bw" é 0 ele fica solto e só a física manda
(apanhar, cair, levantar). O que não saiu da mão some: a sobra é a que já vai enrolada no antebraço.
uso: python corrente.py <modelo.blend> <id> <poses.npz> <saida.npz> [ações] [folha=palitos.png]"""
import bpy, sys, os, math, json, importlib
import numpy as np
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQ, os.path.join(AQ, "..", "novos_20_12")]
import posekit as K
ent, cid, pz, sai = sys.argv[1:5]; OP = dict(a.split("=", 1) for a in sys.argv[5:] if "=" in a); SO = next((a.split(",") for a in sys.argv[5:] if "=" not in a), None)
bpy.ops.wm.open_mainfile(filepath=ent); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); BS = arm.data.bones; CFG = json.loads(arm["pano_cfg"]); C = CFG["corrente"]; ESC = CFG["escala"].get("hand_r", 1.); N, ESP = C["n"], C["esp"]
rig = K.Rig(arm); PZ = importlib.import_module("golpes_" + cid); M = PZ.moves(K.Helper(rig)); EXTRA = getattr(PZ, "EXTRA", {}); LOOP = {"idle", "walk_fwd", "walk_back", "crouch"}; Z = dict(np.load(pz)); OS = [str(b) for b in Z["ossos"]]; ELOS = ["balde"] + ["elo_%02d" % i for i in range(N)]; BASE = [b for b in OS if b not in ELOS]
IX = {b: i for i, b in enumerate(BASE)}; VIVO = [i for i, b in enumerate(BASE) if b in BS]; PAI = [IX.get(BS[b].parent.name, -1) if b in BS and BS[b].parent else -1 for b in BASE]; R0 = {b: np.array(BS[b].matrix_local) for b in BASE + ELOS if b in BS}; inv = np.linalg.inv
W = lambda v: np.array([v[1], -v[0], v[2]]); un = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9); GR = np.array([0, 0, -9.8]); PUNHO = np.array(C["punho"]); RAIO = C["raio"]; FUNDO = C["fundo"]
def fk(L, tr):
    G = {}
    for i in VIVO:
        p = PAI[i]; m = (R0[BASE[i]] if p < 0 else inv(R0[BASE[p]]) @ R0[BASE[i]]) @ L[i]; m = m if p < 0 else G[p] @ m
        if BASE[i] == "pelvis": m = m.copy(); m[:3, 3] += tr
        G[i] = m
    return G
def rigido(A): U, _, V = np.linalg.svd(A[:3, :3]); T = np.eye(4); T[:3, :3] = U @ V; T[:3, 3] = A[:3, 3]; return T
def punho(G): g = rigido(G[IX["hand_r"]]); r = R0["hand_r"]; return g[:3, :3] @ r[:3, :3].T @ (PUNHO - r[:3, 3]) + g[:3, 3]      # PUNHO já vem no tamanho final da mão
def chaves(nome, n):
    if nome in getattr(PZ, "CORRENTE", {}): full = K.expand([(int(round(2 * g + 1)), P, *e) for g, P, *e in PZ.CORRENTE[nome]]); return [K.sample(full, 1 + 2 * k) for k in range(n)]
    if nome not in M or "bal" not in M[nome][0][1]: return [dict(bw=0., cl=PZ.G["cl"], bal=PZ.G["bal"])] * n
    full = K.expand([(int(round(2 * g + 1)), P, *e) for g, P, *e in M[nome]]); R = [K.sample(full, 1 + 2 * k) for k in range(n)]; return [EXTRA[nome](1 + 2 * k, dict(P)) if nome in EXTRA else P for k, P in enumerate(R)]
CORPO = [("spine_01", "spine_03", .15), ("pelvis", "spine_01", .15), ("thigh_l", "calf_l", .10), ("calf_l", "foot_l", .085), ("thigh_r", "calf_r", .10), ("calf_r", "foot_r", .085)]
def fora(p, segs, r):
    """empurra o ponto para fora das cápsulas do corpo, para o lado da câmera quando ele está bem no meio"""
    for a, b, q in segs:
        d = b - a; u = np.clip((p - a) @ d / (d @ d), 0, 1); c = a + d * u; v = p - c; m = np.linalg.norm(v)
        if m < q + r: v = v + np.array([-.03, 0, 0]) if m < .06 else v; p = c + un(v) * (q + r)
    return p
SUB, DT = 24, 1 / 15 / 24; FOLHA = {}
def simula(nome, L, T):
    n = len(L); P = chaves(nome, n); G = [fk(L[k], T[k]) for k in range(n)]; H = [punho(g) for g in G]; laco = nome in LOOP; seg = [[(g[IX[a]][:3, 3], g[IX[b]][:3, 3], q) for a, b, q in CORPO] for g in G]
    b0 = W(P[0]["bal"]) if P[0].get("bw", 1.) > .5 else H[0] - np.array([.02, 0, P[0]["cl"]])
    if nome in ("getup", "rola") and "knockdown" in FIM: b0 = FIM["knockdown"][0].copy()
    m = 24; X = np.linspace(H[0], b0, m); X[:, 2] -= np.sin(np.linspace(0, math.pi, m)) * .05; V = np.zeros_like(X); inc = np.zeros(m); peso = np.r_[0., np.ones(m - 2), .05]; R = []; eixo = np.array([0., 0, 1])
    def passo(a, u, assenta=False):
        nonlocal X, V, eixo
        k0, k1 = (a, a) if assenta else (a - 1, a); mi = lambda A: np.asarray(A[k0]) * (1 - u) + np.asarray(A[k1]) * u; h = mi(H); q0, q1 = P[k0], P[k1]; f = lambda c: q0[c] * (1 - u) + q1[c] * u; w = q0.get("bw", 1.) * (1 - u) + q1.get("bw", 1.) * u; cl = max(.10, f("cl")); s = [(s0[0] * (1 - u) + s1[0] * u, s0[1] * (1 - u) + s1[1] * u, s0[2]) for s0, s1 in zip(seg[k0], seg[k1])]
        Y = X.copy(); V[:] = V * .994 + GR * DT; X = X + V * DT; alvo = W(np.array(q0["bal"]) * (1 - u) + np.array(q1["bal"]) * u); X[0] = h; pu = w if w > .999 else .12 * w * w; X[-1] = X[-1] * (1 - pu) + alvo * pu      # solto que volta ao lugar: puxa aos poucos
        esp = max(cl, w * 1.004 * np.linalg.norm(X[-1] - h)) / (m - 1)
        for _ in range(30):
            d = X[1:] - X[:-1]; r = np.linalg.norm(d, axis=1, keepdims=True); c = d * np.maximum(0, 1 - esp / np.maximum(r, 1e-6)); wi = peso.copy(); wi[-1] *= 1 - min(1, w * 1.001); a_, b_ = wi[:-1, None], wi[1:, None]; t = np.maximum(a_ + b_, 1e-6)
            for par in (0, 1): X[par:-1:2] += (c * a_ / t)[par::2]; X[par + 1::2] -= (c * b_ / t)[par::2]; d = X[1:] - X[:-1]; r = np.linalg.norm(d, axis=1, keepdims=True); c = d * np.maximum(0, 1 - esp / np.maximum(r, 1e-6))
        if w > .5 and np.linalg.norm(X[-1] - h) > cl: X = X + (h + (X[-1] - h) * np.linspace(0, 1, m)[:, None] - X) * .16 * w      # corrente puxada: estica, só com um resto de curva
        for j in range(2, m - 1): X[j] = fora(X[j], s, .012)
        if w < .5: g = X[-1] - eixo * .2; X[-1] += (fora(g, s, .105) - g) * .5
        X[1:, 2] = np.maximum(X[1:, 2], .012); X[-1, 2] = max(X[-1, 2], .10); V = (X - Y) / DT; v = np.linalg.norm(V, axis=1, keepdims=True); V *= np.minimum(1, 22 / np.maximum(v, 1e-6))
        if X[-1, 2] < .115: V[-1] *= .8      # raspa no chão
        rumo = un(X[-9] - X[-1]) if np.linalg.norm(X[-9] - X[-1]) > .03 else eixo; eixo = un(eixo + (rumo - eixo) * (.10 if w < .5 else .30))
    for _ in range(SUB * 8): passo(0, 0, True)
    def quadro(k):
        """alça e fundo fora do chão; elos por comprimento, a partir do balde"""
        e = eixo.copy(); p = X[-1].copy()
        if "be" in P[k] and P[k].get("bw", 1.) > .5: a, l = map(math.radians, P[k]["be"]); w = P[k].get("bew", 0.); e = un(e * (1 - w) + w * W((math.cos(a) * math.cos(l), math.cos(a) * math.sin(l), math.sin(a))))
        for _ in range(20):      # encostou no chão: apoia em vez de entrar nele
            z = min(p[2] - e[2] * s - RAIO * .9 * math.sqrt(max(0, 1 - e[2] ** 2)) for s in (FUNDO, .115))
            if z >= 0: break
            p[2] += min(.02, -z)
        Y = X.copy(); Y[-1] = p; return p, e, Y
    R.append(quadro(0)); ini = 1
    for volta in range(3 if laco else 1):
        if volta: R = []; ini = 0
        for k in range(ini, n):
            for s in range(1, SUB + 1):
                if k: passo(k, s / SUB)
                else: P.insert(0, P[-1]); H.insert(0, H[-1]); seg.insert(0, seg[-1]); passo(1, s / SUB); P.pop(0); H.pop(0); seg.pop(0)
            R.append(quadro(k))
    FIM[nome] = R[-1]; return R, H
FIM = {}
def monta(d):
    """giro que leva o elo parado (em pé) para a direção d"""
    z = np.array([0, 0, 1.]); v = np.cross(z, d); c = float(z @ d); k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + k + k @ k / max(1e-6, 1 + c) if c > -.9999 else np.diag([1., -1, -1])
ORDEM = ["idle", "crouch", "knockdown"]; NM = sorted([k[:-2] for k in Z if k.endswith("|L")], key=lambda a: ORDEM.index(a) if a in ORDEM else 9)
for nome in NM:
    if SO and nome not in SO + ORDEM: continue
    L, T = Z[nome + "|L"][:, [OS.index(b) for b in BASE]], Z[nome + "|T"]; R, H = simula(nome, L, T); n = len(L); E = np.tile(np.eye(4), (n, len(ELOS), 1, 1)); pal = []
    for k, (p, e, X) in enumerate(R):
        gp = fk(L[k], T[k])[IX["pelvis"]]; A = np.eye(4); A[:3, :3] = monta(e); A[:3, 3] = p - A[:3, :3] @ R0["balde"][:3, 3]; rp = R0["pelvis"]; E[k, 0] = inv(gp @ inv(rp) @ R0["balde"]) @ A @ R0["balde"]
        d = np.linalg.norm(X[1:] - X[:-1], axis=1)[::-1]; s = np.r_[0, np.cumsum(d)]; Y = X[::-1]; vivo = 0
        for i in range(N):
            u = ESP * (i + .5); some = u + ESP * .35 > s[-1]; u = min(u, s[-1]); q = lambda u: np.array([np.interp(u, s, Y[:, c]) for c in range(3)]); c = q(u); dd = un(q(min(s[-1], u + .02)) - q(max(0, u - .02))); r0 = R0[ELOS[i + 1]]; A = np.eye(4); A[:3, :3] = monta(dd); A[:3, 3] = c - A[:3, :3] @ r0[:3, 3]; E[k, i + 1] = inv(gp @ inv(rp) @ r0) @ A @ r0; vivo += not some
            if some: E[k, i + 1, :3, :3] *= 1e-4
        pal.append((X, p, e, fk(L[k], T[k])))
    Z[nome + "|L"] = np.concatenate([L, E], 1); FOLHA[nome] = pal; print("CORRENTE %-12s %2d quadros | balde %s" % (nome, n, " ".join("%.2f,%.2f" % (-r[0][1], r[0][2]) for r in R[:: max(1, n // 7)])))
if not SO: Z["ossos"] = np.array(BASE + ELOS); np.savez_compressed(sai, **Z)
else: np.savez_compressed(sai, ossos=np.array(BASE + ELOS), **{k: v for k, v in Z.items() if k[:-2] in SO + ORDEM})
if "folha" in OP:
    from PIL import Image, ImageDraw
    _, right, up = (np.array(list(x)) for x in K.view_dirs()); LG, AL, NC, ES = 230, 170, 10, 62; L_ = [(a, i, p[i:i + NC]) for a, p in FOLHA.items() for i in range(0, len(p), NC)]; im = Image.new("RGB", (LG * NC, AL * len(L_)), (24, 24, 32)); dr = ImageDraw.Draw(im)
    for li, (a, i0, pal) in enumerate(L_):
        for q, (X, p, e, G) in enumerate(pal):
            px = lambda v: (q * LG + float(v @ right) * ES + LG * .35, li * AL + AL - 12 - float(v @ up) * ES); J = lambda b: px(G[IX[b]][:3, 3]); dr.line([(q * LG, li * AL + AL - 12), (q * LG + LG - 6, li * AL + AL - 12)], fill=(60, 60, 80))
            for cad, cor, lg in ((("thigh_l", "calf_l", "foot_l", "ball_l"), (90, 110, 190), 4), (("upperarm_l", "lowerarm_l", "hand_l"), (110, 150, 230), 3), (("pelvis", "spine_02", "spine_03", "neck_01", "head"), (200, 200, 210), 6), (("thigh_r", "calf_r", "foot_r", "ball_r"), (220, 120, 70), 4), (("upperarm_r", "lowerarm_r", "hand_r"), (255, 170, 90), 3)): dr.line([J(b) for b in cad], fill=cor, width=lg)
            g = rigido(G[IX["lanca"]]); r = R0["lanca"]; f = CFG["lanca"]; m = lambda x: px(g[:3, :3] @ r[:3, :3].T @ (np.array(f["pc"]) * 0 + np.array(f["la"]) * x) + g[:3, 3]); dr.line([m(-.07), m(.29)], fill=(120, 240, 200), width=2)
            dr.line([px(x) for x in X], fill=(200, 200, 120), width=1); dr.line([px(p - e * .115), px(p - e * FUNDO)], fill=(255, 190, 60), width=12); x, y = J("head"); dr.ellipse((x - 7, y - 16, x + 7, y), fill=(230, 210, 200)); dr.text((q * LG + 4, li * AL + 3), "%s %d" % (a, i0 + q), fill=(180, 180, 190))
    im.save(OP["folha"])
print("CORRENTE OK", len(FOLHA))
