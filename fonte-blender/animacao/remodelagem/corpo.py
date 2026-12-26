"""Forma do corpo vestido para o tecido encostar. Em volta de cada osso guarda uma tabela de raios (ao longo do osso x ângulo) medida na malha de verdade:
armadura, joelheira e músculo contam, coisa que um cilindro liso não via. O pano é checado em pontos espalhados por ele inteiro, não só nos nós da grade."""
import math
import numpy as np
try:
    from numba import njit
except ImportError:
    def njit(*a, **k): return lambda f: f
NT = 24; PASSO = .028
ELOS = [("pelvis", "spine_01"), ("spine_01", "spine_02"), ("spine_02", "spine_03"), ("spine_03", "neck_01"), ("neck_01", "head"), ("head", None)] + [(a + l, (b + l) if b else None) for l in "lr" for a, b in (("clavicle_", "upperarm_"), ("upperarm_", "lowerarm_"), ("lowerarm_", "hand_"), ("hand_", "middle_01_"), ("thigh_", "calf_"), ("calf_", "foot_"), ("foot_", "ball_"))]
GRUPO = lambda b: "bracos" if b.startswith(("upperarm", "lowerarm", "hand")) else "pernas" if b.startswith(("thigh", "calf", "foot")) else "cabeca" if b in ("head", "neck_01") else "tronco"
FORA = ("wing", "arma", "i_", "coroa", "antena", "asa", "cauda"); ROSTO = ("olho", "iris", "cilio", "sobrancelha", "boca", "palpebra", "sombra", "pupila")
def mede(bpy, arm, escala, ossos=(), haste=None, pendura=()):
    """devolve [{osso, o, d, e1, e2 (em repouso), s0, s1, tab, cap, rmax, grupo}] a partir das malhas duras do modelo.
    pendura: ossos de peça pesada que não está na mão (o balde do Zahrak), mas que também empurra o pano"""
    BS = arm.data.bones; nomes = [a for a, _ in ELOS if a in BS]; PT = {b: [] for b in nomes}; MAO = {"hand_l": [], "hand_r": []}; AR = {}
    def arma(n):
        """arma presa na mão: (osso que o jogo anima e carrega ela, quanto a malha foi deslocada por causa da mão maior)"""
        if n in pendura: return n, n, (0., 0., 0.)
        b = BS.get(n); c = []
        while b is not None and not b.name.startswith(("hand_", "lowerarm_")): c.append(b); b = b.parent
        if b is None or not c or any(x.name.startswith(("index", "middle", "ring", "pinky", "thumb", "pano_", "hand_")) for x in c): return None
        topo = c[-1]; e = escala.get(topo.name); d = (np.array(topo.head_local) - np.array(b.head_local)) * (1 - 1 / e) if e else np.zeros(3); vivo = next((x.name for x in c if x.name in ossos), b.name); return ("_haste" if haste in [x.name for x in c] else vivo), topo.name, tuple(d)
    def dono(n):
        b = BS.get(n)
        while b is not None and b.name not in PT:
            if b.name.startswith(FORA): return None
            b = b.parent
        return b.name if b is not None else None
    for o in bpy.data.objects:
        if o.type != "MESH" or o.parent != arm or o.get("solto") or o.name.startswith(ROSTO) or not o.vertex_groups or not len(o.data.vertices): continue
        me = o.data; P = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3); alvo = {g.index: dono(g.name) for g in o.vertex_groups}; D = []
        for v in me.vertices:
            g = max(v.groups, key=lambda g: g.weight, default=None); D.append(alvo.get(g.group) if g else None)
        D = np.array([x or "" for x in D]); C = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get("center", C); ini = np.zeros(len(me.polygons), int); me.polygons.foreach_get("loop_start", ini); vi = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", vi); DC = D[vi[ini]] if len(ini) else D[:0]
        av = {g.index: arma(g.name) for g in o.vertex_groups}
        for v in me.vertices if any(av.values()) else ():
            g = max(v.groups, key=lambda g: g.weight, default=None); a = av.get(g.group) if g else None
            if a: AR.setdefault(a[:2], []).append(P[v.index] - a[2])
        for l in "lr":
            G = {g.index for g in o.vertex_groups if g.name == "hand_" + l}; m = [v.index for v in me.vertices if any(g.group in G and g.weight > .5 for g in v.groups)]
            if m: MAO["hand_" + l].append(P[m])
        for b in PT:
            if (D == b).any(): PT[b] += [P[D == b], C.reshape(-1, 3)[DC == b]]
    R = []
    for b, f in ELOS:
        if b not in PT: continue
        o = np.array(BS[b].head_local); q = np.array(BS[f].head_local if f and f in BS else BS[b].tail_local); d = q - o; L = np.linalg.norm(d); d = d / L; e1 = np.cross(d, [0, 1., 0] if abs(d[1]) < .8 else [1., 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); k = escala.get(b, 1.)
        if b.startswith("hand"):      # punho fechado (a malha em repouso está de mão aberta), mas a manopla e a pulseira contam como são
            tab = np.full((5, NT), .046 * k); v = np.vstack(MAO[b] or [np.zeros((0, 3))]) - o; s = v @ d; r = np.hypot(v @ e1, v @ e2)
            for i in range(2):
                z = r[(s > -.05 + .05 * i) & (s <= .05 * i) & (r < .13)]
                if len(z) > 20: tab[i] = np.maximum(tab[i], np.percentile(z, 85) * k)
            R.append(dict(osso=b, o=o, d=d, e1=e1, e2=e2, s0=-.05 * k, s1=L * k * 1.5, tab=tab, cap=.03 * k, alto=0., grupo="bracos")); continue
        if not PT[b]: continue
        v = np.vstack(PT[b]) - o; s = v @ d; x, y = v @ e1, v @ e2; r = np.hypot(x, y); lim = .32 if GRUPO(b) in ("tronco", "cabeca") else .19; m = r < lim; s, x, y, r = s[m], x[m], y[m], r[m]
        if len(s) < 30: continue
        s0, s1 = np.percentile(s, [1, 99]); nu = max(3, int(math.ceil((s1 - s0) / PASSO))); iu = np.clip(((s - s0) / (s1 - s0) * nu).astype(int), 0, nu - 1); it = (np.floor((np.arctan2(y, x) / (2 * math.pi)) % 1 * NT)).astype(int) % NT; tab = np.full((nu, NT), np.nan); ch = iu * NT + it; od = np.argsort(ch); u, i0 = np.unique(ch[od], return_index=True)
        for c, z in zip(u, np.split(r[od], i0[1:])): tab[c // NT, c % NT] = np.percentile(z, 95)
        for _ in range(200):      # onde não há malha, copia a vizinhança
            n = np.isnan(tab)
            if not n.any(): break
            z = np.stack([np.roll(tab, 1, 1), np.roll(tab, -1, 1), np.vstack([tab[1:], tab[-1:]]), np.vstack([tab[:1], tab[:-1]])]); ok = ~np.isnan(z); q_ = np.where(ok, z, 0).sum(0) / np.maximum(1, ok.sum(0)); tab = np.where(n & ok.any(0), q_, tab)
        z = np.pad(tab, ((1, 1), (0, 0)), mode="edge"); z = .5 * z[1:-1] + .25 * (z[2:] + z[:-2]); z = .5 * z + .25 * (np.roll(z, 1, 1) + np.roll(z, -1, 1)); tab = np.maximum(tab, z); alto = min(.09, .8 * tab[0].mean()) if b.startswith(("thigh", "upperarm")) else 0.; R.append(dict(osso=b, o=o, d=d, e1=e1, e2=e2, s0=s0, s1=s1, tab=tab, cap=min(.05, .5 * tab[[0, -1]].mean()), alto=alto, grupo=GRUPO(b)))      # alto: na virilha e no ombro a malha se comprime ao dobrar, então o começo do osso é arredondado para dentro
    for (b, topo), v in AR.items():      # arma: o eixo é o lado mais comprido dela
        v = np.array(v)
        if len(v) < 8: continue
        o = v.mean(0); d = np.linalg.svd(v - o, full_matrices=False)[2][0]; e1 = np.cross(d, [0, 1., 0] if abs(d[1]) < .8 else [1., 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); s = (v - o) @ d; r = np.hypot((v - o) @ e1, (v - o) @ e2); s0, s1 = s.min(), s.max()
        if s1 - s0 < .12: continue
        nu = max(3, int(math.ceil((s1 - s0) / .035))); iu = np.clip(((s - s0) / (s1 - s0) * nu).astype(int), 0, nu - 1); z = np.array([np.percentile(r[iu == i], 90) if (iu == i).any() else np.nan for i in range(nu)]); k = np.arange(nu); z = np.interp(k, k[~np.isnan(z)], z[~np.isnan(z)]); R.append(dict(osso=b, o=o, d=d, e1=e1, e2=e2, s0=s0, s1=s1, tab=np.repeat(np.clip(z, .008, .13 if b in pendura else .09)[:, None], NT, 1), cap=.02, alto=0., grupo="arma"))
    n = max(len(x["tab"]) for x in R); T = np.zeros((len(R), n, NT))
    for i, x in enumerate(R): T[i, :len(x["tab"])] = x["tab"]; x["rmax"] = x["tab"].max()
    C = dict(R=R, T=T, NU=np.array([len(x["tab"]) for x in R]), S=np.array([[x["s0"], x["s1"], x["cap"], x["rmax"], x["alto"]] for x in R]), F=np.array([[x["o"], x["d"], x["e1"], x["e2"]] for x in R])); return C
def posa(C, e, IP):
    """eixos de cada osso na pose e (matrizes rígidas repouso -> pose)"""
    F = np.empty_like(C["F"])
    for i, x in enumerate(C["R"]): m = e[x["osso"]] @ IP[x["osso"]]; F[i, 0] = m[:3, :3] @ C["F"][i, 0] + m[:3, 3]; F[i, 1:] = C["F"][i, 1:] @ m[:3, :3].T
    return F
def amostras(nl, nc, G, fecha, fio, vao=.024):
    """pontos espalhados pelo pano: cada um pertence a 4 nós, com os pesos da posição dele na célula"""
    ID, BE = [], []
    if fio:
        for i in range(nc):
            for j in range(nl):
                k = 1 if j == nl - 1 else max(1, int(math.ceil(np.linalg.norm(G[j + 1, i] - G[j, i]) / vao)))
                for a in range(k): t = a / k; ID.append([j * nc + i, min(nl - 1, j + 1) * nc + i, j * nc + i, j * nc + i]); BE.append([1 - t, t, 0, 0])
        return np.array(ID), np.array(BE, float)
    dl = np.linalg.norm(np.diff(G, axis=0), axis=-1).mean(); dc = np.linalg.norm(np.diff(G, axis=1), axis=-1).max(1).mean(); kl, kc = max(1, int(math.ceil(dl / vao))), max(1, int(math.ceil(dc / vao))); mc = nc if fecha else nc - 1
    for u in range((nl - 1) * kl + 1):
        for v in range(mc * kc + (0 if fecha else 1)):
            j, i = min(u // kl, nl - 2), min(v // kc, mc - 1); a, b = u / kl - j, v / kc - i; i2 = (i + 1) % nc; ID.append([j * nc + i, j * nc + i2, (j + 1) * nc + i, (j + 1) * nc + i2]); BE.append([(1 - a) * (1 - b), (1 - a) * b, a * (1 - b), a * b])
    return np.array(ID), np.array(BE, float)
@njit(cache=False)
def raio(T, NU, S, b, s, px, py):
    """distância da superfície ao osso b naquela altura e direção (bilinear); -1 fora das pontas"""
    s0, s1, cap = S[b, 0], S[b, 1], S[b, 2]
    if s < s0 - cap or s > s1 + cap: return -1.
    k = 1.; nt = T.shape[2]
    if S[b, 4] > 0:
        if s < s0: return -1.
        if s < s0 + S[b, 4]: k = math.sqrt(max(0., 1 - ((s0 + S[b, 4] - s) / S[b, 4]) ** 2))
    elif s < s0: k = math.sqrt(max(0., 1 - ((s0 - s) / cap) ** 2))
    if s > s1: k = math.sqrt(max(0., 1 - ((s - s1) / cap) ** 2))
    u = min(max((s - s0) / (s1 - s0) * NU[b] - .5, 0.), NU[b] - 1.); i = min(int(u), NU[b] - 2); u -= i; t = (math.atan2(py, px) / 6.283185307179586) % 1. * nt - .5
    if t < 0: t += nt
    j = int(t) % nt; t -= int(t); j2 = (j + 1) % nt
    return k * ((1 - u) * ((1 - t) * T[b, i, j] + t * T[b, i, j2]) + u * ((1 - t) * T[b, i + 1, j] + t * T[b, i + 1, j2]))
@njit(cache=False)
def bate(y, w, ID, BE, F, T, NU, S, MG, NO, COBRE, cap, alto):
    """empurra para fora do corpo cada ponto do pano que entrou, repartindo entre os nós. MG: folga de cada ponto para cada osso (< -1 = não bate).
    NO: lado de fora do pano; COBRE[b] = 1: o pano tem que ficar por cima desse osso, então sai pelo lado certo mesmo que tenha cruzado (só até o nó `alto`: a ponta solta pode virar do avesso)"""
    tocou = 0
    for q in range(len(ID)):
        i0, i1, i2, i3 = ID[q, 0], ID[q, 1], ID[q, 2], ID[q, 3]; b0, b1, b2, b3 = BE[q, 0], BE[q, 1], BE[q, 2], BE[q, 3]; den = b0 * b0 * w[i0] + b1 * b1 * w[i1] + b2 * b2 * w[i2] + b3 * b3 * w[i3]
        if den < 1e-4: continue
        for b in range(len(F)):
            g = MG[q, b]
            if g < -1: continue
            x = b0 * y[i0, 0] + b1 * y[i1, 0] + b2 * y[i2, 0] + b3 * y[i3, 0] - F[b, 0, 0]; yy = b0 * y[i0, 1] + b1 * y[i1, 1] + b2 * y[i2, 1] + b3 * y[i3, 1] - F[b, 0, 1]; z = b0 * y[i0, 2] + b1 * y[i1, 2] + b2 * y[i2, 2] + b3 * y[i3, 2] - F[b, 0, 2]
            s = x * F[b, 1, 0] + yy * F[b, 1, 1] + z * F[b, 1, 2]
            if s < S[b, 0] - S[b, 2] or s > S[b, 1] + S[b, 2]: continue
            px = x * F[b, 2, 0] + yy * F[b, 2, 1] + z * F[b, 2, 2]; py = x * F[b, 3, 0] + yy * F[b, 3, 1] + z * F[b, 3, 2]; ro = math.sqrt(px * px + py * py)
            if ro > S[b, 3] + g: continue
            r = raio(T, NU, S, b, s, px, py)
            if r < 0: continue
            r += g; pen = r - ro
            if pen <= 0: continue
            ro = max(ro, 1e-5); nx = (px * F[b, 2, 0] + py * F[b, 3, 0]) / ro; ny = (px * F[b, 2, 1] + py * F[b, 3, 1]) / ro; nz = (px * F[b, 2, 2] + py * F[b, 3, 2]) / ro
            if COBRE[b] and i0 < alto:
                ox, oy, oz = NO[i0, 0] * COBRE[b], NO[i0, 1] * COBRE[b], NO[i0, 2] * COBRE[b]      # -1: a coisa fica por fora do pano (arma na frente da saia)
                if nx * ox + ny * oy + nz * oz < .1:
                    a = ox * F[b, 2, 0] + oy * F[b, 2, 1] + oz * F[b, 2, 2]; c = ox * F[b, 3, 0] + oy * F[b, 3, 1] + oz * F[b, 3, 2]; h = a * a + c * c
                    if h > .15: pq = px * a + py * c; pen = (-pq + math.sqrt(max(0., pq * pq + h * (r * r - ro * ro)))) / h; nx, ny, nz = ox, oy, oz
            pen = min(pen, cap) / den; tocou += 1
            for i, p in ((i0, b0), (i1, b1), (i2, b2), (i3, b3)):
                k = p * w[i] * pen
                if k: y[i, 0] += nx * k; y[i, 1] += ny * k; y[i, 2] += nz * k
    return tocou
def folgas(C, p, X, ID, BE, folga, ligados):
    """folga de cada ponto para cada osso. O que já nasce encostado ou por baixo de uma peça (barra presa sob o cinto) continua como nasceu. Também diz que braços o pano cobre"""
    n, nb = len(ID), len(C["R"]); MG = np.full((n, nb), -9.); P = np.einsum("qk,qkc->qc", BE, X[ID]); nl, nc = p["nl"], p["nc"]; de = (BE * (ID // nc)).sum(1) / max(1, nl - 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X.reshape(nl, nc, 3), axis=0), axis=-1).mean(1))]); perto = np.interp(de, np.linspace(0, 1, nl), L); COBRE = np.zeros(nb, np.int64); F = C["F"]
    for b, x in enumerate(C["R"]):
        if x["grupo"] not in ligados: continue
        v = P - F[b, 0]; s, px, py = v @ F[b, 1], v @ F[b, 2], v @ F[b, 3]; r = np.array([raio(C["T"], C["NU"], C["S"], b, a, c, d) for a, c, d in zip(s, px, py)]); sob = np.where(r > 0, np.hypot(px, py) - r, 1.); braco = x["grupo"] != "tronco"; y = None; m = np.full(n, folga); y = sob < folga
        if braco: COBRE[b] = int(x["grupo"] == "bracos" and (y & (de > .12)).sum() > 3); y = y & (de < .25)
        m[y] = np.maximum(sob[y], -.06); MG[:, b] = m - (np.maximum(0, .08 - perto) * .6 if braco else np.maximum(0, .04 - perto) * .5)      # junto da costura quem manda é a costura
    return MG, COBRE
# ---- pano com pano: cada camada fica do lado em que nasceu
@njit(cache=False)
def perto(XA, XB, NN, lim):
    """ponto de B mais próximo de cada ponto de A (-1 = longe)"""
    for a in range(len(XA)):
        m, k = lim * lim, -1
        for b in range(len(XB)):
            dx = XA[a, 0] - XB[b, 0]
            if dx > lim or dx < -lim: continue
            dy, dz = XA[a, 1] - XB[b, 1], XA[a, 2] - XB[b, 2]; d = dx * dx + dy * dy + dz * dz
            if d < m: m, k = d, b
        NN[a] = k
@njit(cache=False)
def separa(ya, wa, IA, BA, yb, wb, IB, BB, NB, NN, lado, esp, lateral):
    """afasta as duas camadas onde a de fora passou para dentro (meio a meio), só no miolo: na beirada elas podem se soltar"""
    for a in range(len(IA)):
        b = NN[a]
        if b < 0: continue
        d0 = d1 = d2 = 0.; ia, ib = IA[a], IB[b]; ca, cb = BA[a], BB[b]; n0 = n1 = n2 = 0.
        for k in range(4):
            i, j = ia[k], ib[k]; d0 += ca[k] * ya[i, 0] - cb[k] * yb[j, 0]; d1 += ca[k] * ya[i, 1] - cb[k] * yb[j, 1]; d2 += ca[k] * ya[i, 2] - cb[k] * yb[j, 2]; n0 += cb[k] * NB[j, 0]; n1 += cb[k] * NB[j, 1]; n2 += cb[k] * NB[j, 2]
        l = math.sqrt(n0 * n0 + n1 * n1 + n2 * n2)
        if l < 1e-6: continue
        n0, n1, n2 = n0 / l * lado, n1 / l * lado, n2 / l * lado; h = d0 * n0 + d1 * n1 + d2 * n2
        if h >= esp or h < -.05: continue
        if math.sqrt(max(0., d0 * d0 + d1 * d1 + d2 * d2 - h * h)) > lateral: continue
        den = 0.
        for k in range(4): den += ca[k] * ca[k] * wa[ia[k]] + cb[k] * cb[k] * wb[ib[k]]
        if den < 1e-4: continue
        p = min(esp - h, .012) / den
        for k in range(4):
            u, v = p * ca[k] * wa[ia[k]], p * cb[k] * wb[ib[k]]; i, j = ia[k], ib[k]; ya[i, 0] += n0 * u; ya[i, 1] += n1 * u; ya[i, 2] += n2 * u; yb[j, 0] -= n0 * v; yb[j, 1] -= n1 * v; yb[j, 2] -= n2 * v
def camadas(PANOS, normais):
    """pares de panos vizinhos e qual deles fica por fora (medido no modelo em repouso)"""
    L = [p for p in PANOS if not p["fio"]]; R = []; X = {p["nome"]: np.einsum("qk,qkc->qc", p["BE"], p["G"].reshape(-1, 3)[p["ID"]]) for p in L}; N = {p["nome"]: normais(p["G"], p["fecha"]).reshape(-1, 3) * p["sinal"] for p in L}
    for i, a in enumerate(L):
        for b in L[i + 1:]:
            xa, xb = X[a["nome"]], X[b["nome"]]; NN = np.full(len(xa), -1, np.int64); perto(xa, xb, NN, .12); m = NN >= 0
            if m.sum() < 3: continue
            nb = np.einsum("qk,qkc->qc", b["BE"], N[b["nome"]][b["ID"]]); h = ((xa[m] - xb[NN[m]]) * nb[NN[m]]).sum(1); s = float(np.median(h)); R.append(dict(a=a["nome"], b=b["nome"], lado=1. if s > .001 else -1. if s < -.001 else (1. if a["folga"] > b["folga"] else -1.), NN=NN))
    return R
