"""O figurino do herói: gibão de couro, calça, botas, luvas, cinto, ombreira de casco e lenço."""
import time
from heroi_forma import *
from roupa import *


def prepara():
    D = forma(); D["corpo"] = [f for (f, _), g in zip(D["faces"], D["grupos"]) if g == "body"]; D["corpo_uv"] = [u for (_, u), g in zip(D["faces"], D["grupos"]) if g == "body"]
    dom = np.array([D["W"][q].sum(0).argmax() for q in D["corpo"]]); D["osso"] = np.array(D["nomes"])[dom]; D["centro"] = np.array([D["v"][q].mean(0) for q in D["corpo"]]); D["n"] = normais(D["v"], D["corpo"]); return D


def tem(D, *nomes): return np.array([any(o.startswith(n) for n in nomes) for o in D["osso"]])
def suav(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def roupa(D, rapido=False):
    """Devolve a lista de peças vestidas, já com pesos."""
    J = {n: j[2] for n, j in D["J"].items()}; C = D["centro"]; Q = 8 if rapido else 34; ps = []; t0 = time.time()
    def diz(*a): print(f"[{time.time()-t0:5.1f}s]", *a, flush=True)
    ycint = J["pelvis"][1] + .045; punho = J["hand_l"][0] - .035; bota = J["calf_l"][1] - .13
    corpo = Peca("corpo", D["v"], D["corpo"], [[0, 0]], "")
    tronco = tem(D, "spine", "pelvis", "clavicle", "neck")

    # ---- calça
    p = recorta(D, tem(D, "thigh", "calf", "pelvis", "spine_01") & (C[:, 1] > bota - .06) & (C[:, 1] < ycint + .03), "calca", "sarja", 9)
    n = normais(p.v, p.f); y = p.v[:, 1]; folga = .010 + .026 * suav(y, bota - .05, bota + .08) * (1 - .80 * suav(y, .62, .95)); p.v = alisa(p.v + n * folga[:, None], p.f, 6)
    p = subdivide(p, 1 if rapido else 2); y = p.v[:, 1]; preso = np.maximum(suav(y, ycint - .06, ycint), 1 - suav(y, bota - .05, bota - .01))
    p = caimento(p, corpo, preso, sobra=.055, quadros=Q, massa=.35, dobra=.35, gravidade=.8, semente=1); calca = pesa(p, D); ps.append(calca); diz("calça", len(p.v))

    # ---- camisa justa de gola alta
    p = recorta(D, tronco & (C[:, 1] > ycint - .02) & (C[:, 1] < J["neck_01"][1] + .055) & (np.abs(C[:, 0]) < J["upperarm_l"][0] + .02), "camisa", "malha", 9)
    p.v = alisa(p.v, p.f, 5) + normais(p.v, p.f) * .0055; camisa = pesa(espessura(subdivide(p, 1), .0018), D); ps.append(camisa)

    # ---- gibão: curto, aberto no peito, com manga até o punho
    p = recorta(D, (tronco | tem(D, "upperarm", "lowerarm")) & (C[:, 1] > ycint + .015) & (C[:, 1] < J["neck_01"][1] + .012) & (np.abs(C[:, 0]) < punho + .03), "gibao", "couro", 6)
    # abertura em V: dois cortes inclinados na frente
    yb, yt = ycint + .04, J["neck_01"][1]; xb, xt = .030, .088; inc = np.arctan2(xt - xb, yt - yb)
    pl = [((s * xb, yb, 0), (s * np.cos(inc), -np.sin(inc), 0)) for s in (1, -1)] + [((0, yb, 0), (0, 1, 0)), ((punho, 0, 0), (1, 0, 0)), ((-punho, 0, 0), (1, 0, 0))]
    p = corta(p, pl)
    p = tira(p, lambda c: (c[:, 1] < yb) & (np.abs(c[:, 0]) < .3) | (np.abs(c[:, 0]) > punho) | (c[:, 2] > -.0) & (np.abs(c[:, 0]) < xb + (c[:, 1] - yb) * np.tan(inc)))
    n = normais(p.v, p.f); ax = np.abs(p.v[:, 0]); y = p.v[:, 1]
    folga = np.where(ax > .2, .015 + .008 * np.sin(np.clip((ax - .2) / (punho - .2), 0, 1) * np.pi), .020); q = alisa(p.v, p.f, 4) + n * folga[:, None]; p.v = alisa(q, p.f, 3)
    p = subdivide(p, 1); ax = np.abs(p.v[:, 0]); y = p.v[:, 1]; z = p.v[:, 2]
    borda = np.zeros(len(p.v)); [borda.__setitem__(l, 1.) for l in p.limites()]; frente = (z > 0) & (ax < xb + (y - yb) * np.tan(inc) + .015)
    preso = np.maximum.reduce([borda * .9, suav(y, yt - .05, yt) * (ax < .16) * .8, frente * .8, suav(ax, punho - .02, punho) * .6])
    p = caimento(p, corpo, preso, sobra=.055, quadros=Q, massa=.6, dobra=6., tensao=30, folga=.010, gravidade=.35, semente=3); p.nome = "gibao"
    lim = p.limites(); casca = p; gibao = pesa(espessura(p, .0035), D); ps.append(gibao); diz("gibão", len(gibao.v), [len(l) for l in lim])

    # debrum e pesponto claro nas bordas: a assinatura do gibão de vaqueiro
    nn = normais(casca.v, casca.f)
    for l in lim:
        P, F = casca.v[l], nn[l]
        if len(P) < 12: continue
        P = np.concatenate([P, P[:1]]); F = np.concatenate([F, F[:1]])
        for _ in range(3): P[1:-1] = P[1:-1] * .5 + (P[2:] + P[:-2]) * .25
        ps.append(pesa(tubo(P + F * .002, .0042, "couro_escuro", lados=6, tampa=False, nome="debrum"), D, 0))
        # para dentro da borda: média dos vizinhos que não são borda
        t = np.gradient(P, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); d = np.cross(F, t); viz = casca.v.mean(0)
        bv = BVHTree.FromPolygons(casca.v.tolist(), casca.f)
        d *= np.sign(np.mean([(bv.find_nearest(Vector(a + b * .02))[3] or 1) - (bv.find_nearest(Vector(a - b * .02))[3] or 1) for a, b in zip(P[::5], d[::5])]) * -1 or 1)
        for rec in (.013, .021):
            I, O = [], []
            for a, b in zip(P, d):
                h, no, _, dist = bv.find_nearest(Vector(a + b * rec))
                if dist < .006: I.append(h); O.append(no)
            if len(I) > 8: ps.append(pesa(pesponto(np.array(I), np.array(O) , folga=.0037), D, 0))
    diz("costuras")

    # gola em pé
    alto = lim[int(np.argmax([casca.v[l][:, 1].max() for l in lim]))]; P = casca.v[alto]; k = P[:, 1] > yt - .03; P = P[k]; ang = np.arctan2(P[:, 0], -(P[:, 2] - J["neck_01"][2])); P = P[np.argsort(ang)]; P, _ = reamostra(P, 44, False)
    for _ in range(4): P[1:-1] = P[1:-1] * .5 + (P[2:] + P[:-2]) * .25
    ce = np.array([0, 0, J["neck_01"][2] - .005]); r = (P - ce) * [1, 0, 1]; r /= np.linalg.norm(r, axis=1, keepdims=True); tt = np.linspace(-1, 1, 44); alt = .042 * (1 - .35 * np.abs(tt) ** 4)
    G = np.array([P - [0, .008, 0] + r * .006, P + r * .024 + np.array([0, 1, 0]) * alt[:, None] * .30, P + r * .035 + np.array([0, 1, 0]) * alt[:, None] * .65, P + r * .046 + np.array([0, 1, 0]) * alt[:, None]])
    U = np.stack(np.broadcast_arrays(np.linspace(0, 1.2, 44)[None], np.array([0, .1, .2, .3])[:, None]), -1); g = Peca("gola", *grade(G, U), "couro_escuro"); gola = pesa(espessura(subdivide(g, 1), .0045), D, so=["spine_03", "neck_01", "clavicle_l", "clavicle_r"]); ps.append(gola)
    ps.append(pesa(pesponto(G[3] * .85 + G[2] * .15 + r * .0035, r), D, 0, so=["spine_03", "neck_01", "clavicle_l", "clavicle_r"]))

    # ---- punhos e luvas
    for l, s in (("_l", 1), ("_r", -1)):
        c = J["hand" + l]; f = lambda P, s=s: P[:, 0] * s > .3
        for dx, w, e, m in ((-.055, .042, .004, "couro_escuro"), (.004, .024, .003, "couro_escuro")):
            b = cinta("punho", [gibao, corpo], c + [s * dx, 0, 0], [s, 0, 0], w, e, m, folga=.002 if dx < 0 else .004, m=40, perto=f); ps.append(pesa(b, D, 1))
            if dx < 0: ps.append(pesa(pesponto(np.concatenate([b.linha, b.linha[:1]]) + b.dir * .015, np.concatenate([b.fora, b.fora[:1]])), D, 0)); ps.append(pesa(pesponto(np.concatenate([b.linha, b.linha[:1]]) - b.dir * .015, np.concatenate([b.fora, b.fora[:1]])), D, 0))
        dedo = np.array([J[f"{d}_02{l}"][0] * s for d in ("index", "middle", "ring", "pinky")]).min() - .012
        g = recorta(D, tem(D, "hand" + l, *[f"{d}_01{l}" for d in ("index", "middle", "ring", "pinky", "thumb")]) & (C[:, 0] * s < dedo + .02), "luva", "couro_escuro", 14)
        g = corta(g, [((s * dedo, 0, 0), (s, 0, 0))]); g = tira(g, lambda c, s=s: c[:, 0] * s > dedo); g.v = g.v + normais(g.v, g.f) * .0016; ps.append(pesa(espessura(g, .0014), D, 1))
    diz("punhos e luvas")

    # ---- cinto, coldres e correia do facão
    ci = cinta("cinto", [calca, camisa], [0, ycint, 0], [0, 1, .06], .046, .0045, "couro_escuro", m=80, perto=lambda P: np.abs(P[:, 0]) < .3); ps.append(pesa(ci, D, 1, so=["pelvis", "spine_01"]))
    ci2 = cinta("cinto2", [calca, camisa], [0, ycint - .055, 0], [.16, 1, .05], .030, .004, "couro", folga=.006, m=80, perto=lambda P: np.abs(P[:, 0]) < .3); ps.append(pesa(ci2, D, 1, so=["pelvis", "spine_01"]))
    def fivela(c, X, Y, w, h, mat="latao"):
        c = np.asarray(c, float); X, Y = np.asarray(X) / np.linalg.norm(X), np.asarray(Y) / np.linalg.norm(Y); pts = [c + X * w * a + Y * h * b for a, b in ((-.5, -.4), (-.5, .4), (-.4, .5), (.4, .5), (.5, .4), (.5, -.4), (.4, -.5), (-.4, -.5))]; return junta("fivela", [tubo(np.array(pts), .0032, mat, lados=6, fechado=True), tubo(np.array([c - X * w * .05, c + X * w * .52]), .0024, mat, lados=6)])
    i = int(np.argmax(ci.linha[:, 2])); ps.append(fixa(fivela(ci.linha[i] + ci.fora[i] * .003, [1, 0, 0], [0, 1, 0], .050, .058), D, pelvis=1))
    for ang, dim, m in ((105, (.075, .095, .034), "couro"), (140, (.060, .075, .030), "couro_escuro"), (-118, (.085, .105, .036), "couro")):
        a = np.radians(ang); d = np.array([np.sin(a), 0, np.cos(a)]); i = int(np.argmax((ci2.linha - ci2.linha.mean(0)) @ d)); o = ci2.fora[i] * [1, 0, 1]; o /= np.linalg.norm(o); X = np.cross([0, 1, 0], o); c = ci2.linha[i] + o * dim[2] * .5 - np.array([0, dim[1] * .32, 0]); perna = "thigh_l" if ang > 0 else "thigh_r"
        b = [caixa(c, dim, X, [0, 1, 0], m, .008), caixa(c + o * .003 + [0, dim[1] * .27, 0], (dim[0] * 1.06, dim[1] * .50, dim[2] * 1.12), X, [0, 1, 0], m, .008), caixa(c + o * (dim[2] * .60) + [0, dim[1] * .06, 0], (.014, .018, .004), X, [0, 1, 0], "latao", .0015)]
        ps += [fixa(x, D, pelvis=.75, **{perna: .25}) for x in b]
    ct = cinta("correia", [gibao, camisa], [0, J["spine_03"][1] + .06, 0], [.80, 1, 0], .040, .0045, "couro_escuro", folga=.004, m=96, perto=lambda P: (np.abs(P[:, 0]) < .20) & (P[:, 1] < J["neck_01"][1] + .06)); ps.append(pesa(ct, D, 2, so=["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"]))
    for lado in (.0145, -.0145): ps.append(pesa(pesponto(np.concatenate([ct.linha, ct.linha[:1]]) + ct.dir * lado, np.concatenate([ct.fora, ct.fora[:1]])), D, 0, so=["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"]))
    i = int(np.argmax(ct.linha[:, 2] - np.abs(ct.linha[:, 0] - .02) * 2)); T = np.roll(ct.linha, -1, 0)[i] - ct.linha[i]; ps.append(fixa(fivela(ct.linha[i] + ct.fora[i] * .003, T, ct.dir, .045, .052), D, spine_03=.6, spine_02=.4)); diz("cintos")

    # ---- botas: a forma do pé sem os dedos, cano, tiras e solado
    for l, s in (("_l", 1), ("_r", -1)):
        sel = tem(D, "foot" + l, "ball" + l, "calf" + l) & (C[:, 1] < bota); g = recorta(D, sel, "bota", "couro_escuro"); g.v = alisa(g.v, g.f, 2) + normais(g.v, g.f) * (.012 + .010 * suav(g.v[:, 1], .10, .2))[:, None]
        # o bico cobre todos os dedos: junta o contorno convexo da ponta do pé
        o = para_bpy(g); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
        z0 = J["ball" + l][2] - .035; pt = [x for x in b.verts if -x.co.y > z0 and x.co.z < .115]; h = bmesh.new(); [h.verts.new(x.co) for x in pt]; bmesh.ops.convex_hull(h, input=h.verts[:]); mh = bpy.data.meshes.new("h"); h.to_mesh(mh); b.from_mesh(mh); h.free(); b.to_mesh(o.data); b.free()
        r = o.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = .0062; sm = o.modifiers.new("s", "SMOOTH"); sm.iterations = 9; sm.factor = .5; g = de_bpy(o, "bota", "couro_escuro"); bpy.data.objects.remove(o)
        g.v[:, 1] = np.maximum(g.v[:, 1], .002)
        # rugas onde a bota dobra, no peito do pé e no tornozelo
        n = normais(g.v, g.f); k = np.exp(-((g.v[:, 1] - .10) / .035) ** 2); g.v += n * (np.sin(g.v[:, 1] * 420 + np.sin(g.v[:, 0] * 90) * 1.5 + g.v[:, 2] * 60) * .0022 * k)[:, None]
        n = normais(g.v, g.f); uv = []
        for q in g.f:
            kx = np.argmax(np.abs(n[q].mean(0))); uv += [np.delete(g.v[i], kx) * 4 for i in q]
        g.uv = np.array(uv); g = tira(g, lambda c: c[:, 1] > bota - .012); bt = pesa(g, D, 2, so=["foot" + l, "ball" + l, "calf" + l]); ps.append(bt)
        ps.append(pesa(cinta("cano", [bt, calca], [s * J["calf_l"][0], bota - .012, 0], [0, 1, -.12], .030, .005, "couro", m=40, perto=lambda P, s=s: P[:, 0] * s > .01), D, 1, so=["calf" + l]))
        for yy, inc_ in ((.135, .5), (.215, .1), (.285, .0)):
            b_ = cinta("tira", [bt], [s * J["foot_l"][0], yy, J["foot_l"][2] + .01], [0, 1, inc_], .024, .0035, "couro", m=40, perto=lambda P, s=s: (P[:, 0] * s > .01)); ps.append(pesa(b_, D, 1, so=["foot" + l, "calf" + l])); i = int(np.argmax(b_.linha[:, 0] * s + b_.linha[:, 2] * .5)); ps.append(pesa(fivela(b_.linha[i] + b_.fora[i] * .002, np.cross(b_.dir, b_.fora[i]), b_.dir, .026, .030), D, 0, so=["foot" + l, "calf" + l]))
        # solado
        B = bt.v[bt.v[:, 1] < .022]; H, _ = secao([Peca("", np.concatenate([B * [1, 0, 1] + [0, .5, 0], B * [1, 0, 1] - [0, .5, 0]]), [[i, i, i + len(B)] for i in range(len(B))], [[0, 0]], "")], [0, 0, 0], [0, 1, 0]); H, _ = reamostra(H, 48); ce = H.mean(0); u = H - ce; u /= np.linalg.norm(u, axis=1, keepdims=True); an = []
        for yy, f in ((.024, .000), (.022, .006), (-.004, .007), (-.010, .007), (-.020, .003)): x = H + u * f; x[:, 1] = yy; an.append(x)
        an = np.array(an); arco = np.exp(-((an[..., 2] - (J["foot" + l][2] + .055)) / .022) ** 2); an[..., 1] = np.where(an[..., 1] < -.005, an[..., 1] + arco * .010, an[..., 1])
        U = np.stack(np.broadcast_arrays(np.arange(49)[None] * .05, np.arange(5)[:, None] * .05), -1); v, f, uv = grade(an, U, True); ini = len(v) - 48; f = [q[::-1] for q in f]; f.append(list(range(ini, ini + 48))); uv = np.concatenate([uv, an[-1][:, [0, 2]] * 5])
        so_ = Peca("sola", v, f, uv, "borracha")
        if normais(v, f)[2 * 48:3 * 48] .dot([0, 0, 0]).sum() == 0 and ((normais(v, f)[96:144] * u).sum(1).mean() < 0): so_.f = [q[::-1] for q in so_.f]
        ps.append(pesa(so_, D, 1, so=["foot" + l, "ball" + l]))
    diz("botas")

    # ---- ombreira: três chapas do casco, rebitadas
    o = J["upperarm_l"]; c = np.array([o[0] + .015, o[1] - .005, o[2]])
    for k, (x0, x1, r0, r1, a0) in enumerate(((-.055, .070, .100, .107, 78), (.045, .125, .100, .098, 74), (.100, .175, .093, .088, 68))):
        ss, th = np.linspace(0, 1, 9), np.radians(np.linspace(-a0, a0, 22)); G = np.zeros((9, 22, 3))
        for i, t in enumerate(ss):
            rr = (r0 + (r1 - r0) * t) - .020 * (1 - t) ** 3 * (k == 0); G[i] = np.stack([np.full(22, c[0] + x0 + (x1 - x0) * t), c[1] + rr * np.cos(th) * 1.0, c[2] + rr * 1.06 * np.sin(th)], 1)
        U = np.stack(np.broadcast_arrays(np.linspace(0, .34, 22)[None] + k * .4, np.linspace(0, .16, 9)[:, None] + k * .3), -1); v, f, uv = grade(G, U); q = Peca("ombreira", v, f, uv, "casco")
        if (normais(q.v, q.f) @ [0, 1, 0]).mean() < 0: q.f = [a[::-1] for a in q.f]
        w = {"clavicle_l": (.55, .30, .12)[k], "upperarm_l": (.45, .70, .88)[k]}; ps.append(fixa(espessura(q, .0045, chanfro=.0012), D, **w))
        for t_, lin in ((.86, 1),):
            for a in np.radians(np.linspace(-a0 + 9, a0 - 9, 7)):
                rr = r0 + (r1 - r0) * t_ + .0045; d_ = np.array([0, np.cos(a), 1.06 * np.sin(a)]); x = c + [x0 + (x1 - x0) * t_, 0, 0] + d_ * rr; ps.append(fixa(caixa(x, (.0095, .0095, .005), [1, 0, 0], np.cross(d_, [1, 0, 0]), "latao", .002, nome="rebite"), D, **w))
    ps.append(fixa(cinta("alca", [gibao], c + [.085, 0, 0], [1, 0, 0], .022, .0035, "couro_escuro", folga=.003, m=40, perto=lambda P: (P[:, 0] > .2)), D, upperarm_l=1.)); diz("ombreira")

    # ---- lenço: três voltas de pano dobrado e uma ponta solta nas costas
    ce = np.array([0, J["neck_01"][1] + .004, J["neck_01"][2] + .006]); R = np.random.default_rng(5); lenco = []
    for k, (dy, rx, rz, gr, cai) in enumerate(((.040, .080, .084, .022, .018), (.012, .098, .102, .028, .036), (-.012, .112, .112, .024, .058))):
        m, nl = 72, 20; ph = np.arange(m) * 2 * np.pi / m; fr = np.exp(-(((ph - np.pi / 2 + np.pi) % (2 * np.pi) - np.pi) / 1.0) ** 2); f1, f2 = R.random(2) * 6
        L = ce + np.stack([rx * np.cos(ph), dy - cai * fr + .006 * np.sin(2 * ph + f1), rz * np.sin(ph) + .012 * fr], 1); th = np.arange(nl) * 2 * np.pi / nl; V = np.zeros((m + 1, nl, 3)); rad = np.stack([np.cos(ph), 0 * ph, np.sin(ph)], 1)
        dob = 1 + .16 * np.sin(5 * th[None] + 2.2 * np.sin(ph * 2 + f1)[:, None] + f2) + .10 * np.sin(8 * th[None] - 3 * np.sin(ph + f2)[:, None]) + .05 * np.sin(ph * 13 + f1)[:, None] * np.cos(th)[None]
        for i in range(m): V[i] = L[i] + (rad[i][None] * np.cos(th)[:, None] * .78 + np.array([0, 1, 0]) * np.sin(th)[:, None] * 1.05) * (gr * dob[i])[:, None]
        V[m] = V[0]; U = np.stack(np.broadcast_arrays(np.arange(nl + 1)[None] / nl * .5, np.arange(m + 1)[:, None] / m * 2.2), -1); v, f, uv = grade(V, U, True); q = Peca("lenco", v, f, uv, "lenco")
        if (normais(q.v[:nl * m], [a for a in q.f if max(a) < nl * m]) * (q.v[:nl * m] - np.repeat(L, nl, 0))).sum(1).mean() < 0: q.f = [a[::-1] for a in q.f]
        lenco.append(q)
    q = junta("lenco", lenco); ps.append(pesa(subdivide(q, 1), D, 2, so=["spine_03", "neck_01", "clavicle_l", "clavicle_r"]))
    # a ponta tem ossos próprios (pano_1..4) para balançar de verdade no jogo
    n = 22; t = np.linspace(0, 1, n); costas = lambda y: D["v"][np.argsort(np.abs(D["v"][:, 1] - y) + np.abs(D["v"][:, 0]) + (D["v"][:, 2] > 0) * 9)[0], 2]
    y0 = ce[1] - .005; comp = .46; W_ = []; V = np.zeros((n, 11, 3)); eixo = np.stack([.035 + .02 * t, y0 - comp * t, [costas(max(y0 - comp * a, ycint)) - .062 - .02 * np.sin(a * 2.5) for a in t]], 1)
    for i, a in enumerate(t):
        x = np.linspace(-1, 1, 11); lg = .042 + .030 * a; V[i] = eixo[i] + np.stack([x * lg, -.035 * (a > .97) * np.abs(x), .010 * np.sin(x * 5.5 + a * 2.5) * (1.1 - .4 * a) + .004 * np.sin(x * 11 + a * 7)], 1)
    U = np.stack(np.broadcast_arrays(np.linspace(0, .35, 11)[None], np.linspace(0, 1.4, n)[:, None]), -1); q = Peca("ponta", *grade(V, U), "lenco"); q = espessura(subdivide(q, 1), .0025); D["pano"] = np.array([eixo[int(round(i * (n - 1) / 4))] for i in range(5)])
    s_ = np.clip((y0 - q.v[:, 1]) / comp, 0, 1) * 4; q.W = None; q.pano = s_; ps.append(q); diz("lenço")
    D["ps"] = ps; return ps
