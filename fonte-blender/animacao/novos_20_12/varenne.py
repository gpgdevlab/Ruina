"""Peças comuns às irmãs Varenne: aba de tecido com espessura, capuz e olhos."""
from kit import *

def aba(a0, a1, z0, z1, r0, r1, cy=0.0, e=.012, n=15, m=9, onda=.05):
    """tecido solto em volta do corpo, entre dois ângulos (0 = lado de longe, 90 = costas). Devolve (V, F, x médio)"""
    A = []
    for j in range(m):
        q = j / (m - 1)
        for i in range(n):
            t = math.radians(a0 + (a1 - a0) * i / (n - 1)); f = 1 + onda * q * math.sin(t * 8)
            A.append(V(math.cos(t) * np.interp(q, [0, 1], [r0[0], r1[0]]) * f, cy + math.sin(t) * np.interp(q, [0, 1], [r0[1], r1[1]]) * f, z0 + (z1 - z0) * q))
    A = np.array(A); o_ = A - V(0, cy, 0); o_[:, 2] = 0; o_ /= np.linalg.norm(o_, axis=1)[:, None]; A = A + o_ * e / 2; I = A - o_ * e
    G = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]; o = n * m
    F = [f[::-1] for f in G] + [tuple(x + o for x in f) for f in G]
    bd = [j * n for j in range(m)] + [(m - 1) * n + i for i in range(1, n)] + [j * n + n - 1 for j in range(m - 2, -1, -1)] + list(range(n - 2, 0, -1))
    F += [(a, b, b + o, a + o) for a, b in zip(bd, bd[1:] + bd[:1])]
    return np.vstack([A, I]), F, float(A[:, 0].mean())

def capuz(c, r, corte=-.35, e=.016):
    """casca de elipsoide aberta na frente (y < corte), com espessura e bico atrás"""
    P, F = elips(V(0, 0, 0), (1, 1, 1), None, 24, 14); bico = np.maximum(0, P[:, 1]) ** 3 * np.maximum(0, P[:, 2] + .2)
    F = [f for f in F if P[list(f), 1].mean() > corte + .30 * max(0, P[list(f), 2].mean())* -1]
    Q = P * np.asarray(r); Q[:, 1] += bico * .10; Q[:, 2] += bico * .03
    I = P * (np.asarray(r) - e); I[:, 1] += bico * .08; n = len(P)
    ar = {(a, b) for f in F for a, b in zip(f, f[1:] + f[:1])}; bd = [(a, b) for a, b in ar if (b, a) not in ar and np.linalg.norm(P[a] - P[b]) > 1e-6]
    return np.vstack([Q + c, I + c]), F + [tuple(x + n for x in f[::-1]) for f in F] + [(b, a, a + n, b + n) for a, b in bd]

def olhos(k, hc, bra, iri, esc, cab, z=.002):
    """olho de verdade nos dois lados: amêndoa branca, íris, risco de cílio e sobrancelha. Grandes de propósito: no boneco cada um tem 2 ou 3 pixels"""
    sup = lambda x, z, e: (lambda i: k.P[i] + k.N[i] * e)(k.kd.find(tuple(hc + V(x, -.13 + 1.1 * max(0, abs(x) - .03), z)))[1])
    for sx, n in ((1, "l"), (-1, "r")):
        k.peca("olho_" + n, tubo([sup(sx * x, z, .003) for x in (.020, .031, .044, .057, .066)], [.004, .011, .012, .009, .003], 6), bra, "head")
        c = sup(sx * .042, z, .011); k.peca("iris_" + n, elips(c, (.0115, .0115, .0135), None, 8, 6), iri, "head")
        k.peca("cilio_" + n, tubo([sup(sx * x, z + dz, .010) for x, dz in ((.018, .006), (.033, .014), (.051, .014), (.070, .005))], [.004, .005, .006, .004], 5), esc, "head")
        k.peca("sobr_" + n, tubo([sup(sx * x, z + dz, .007) for x, dz in ((.014, .028), (.034, .036), (.058, .030))], [.004, .006, .003], 5), cab, "head")

def cabeleira(k, cab, e):
    """couro cabeludo fechado: desce pela têmpora em costeleta, cobre a orelha e fecha a nuca até a gola"""
    k.casca("couro_cab", lambda P, d: (d == "head") & ((P[:, 2] > 1.645) | ((P[:, 2] > 1.600) & (P[:, 1] > -.098)) | ((P[:, 2] > 1.560) & (P[:, 1] > -.072)) | ((P[:, 2] > 1.47) & (P[:, 1] > -.040)))
            | (d == "neck_01") & (P[:, 1] > .0) & (P[:, 2] > 1.46), e, cab)

def uniforme(k, pele, base, det, met, cou):
    """uniforme das irmãs: malha colada com listra na lateral, faixa torta no peito, gola alta, ombreira só no lado de perto e meia aba no quadril"""
    pz = k.h("pelvis")[2]
    def cor(c, d):
        if d in ("head", "neck_01"): return 0
        if d[:4] in ("hand", "inde", "midd", "ring", "pink", "thum"): return 3
        if d[:5] in ("thigh", "calf_"):
            b = d[:-1] + d[-1]; a, t = k.h(b), k.t(b); q = np.clip((c[2] - a[2]) / (t[2] - a[2]), 0, 1); m = a + (t - a) * q
            return 2 if abs(c[1] - m[1]) < .020 and abs(c[0]) > abs(m[0]) + .02 else 1
        return 1
    k.pintar([pele, base, det, cou], cor)
    tr = lambda P, d: np.isin(d, ["spine_01", "spine_02", "spine_03", "pelvis"]) | arm(d, "clavicle")
    k.casca("corpete", lambda P, d: tr(P, d) & (P[:, 2] > pz + .03) & (P[:, 2] < 1.42), .011, base)
    lado = lambda P: P[:, 2] - 1.20 + .55 * (P[:, 0] + .02)            # faixa torta: sobe no ombro de longe, desce no quadril de perto
    k.casca("faixa", lambda P, d: tr(P, d) & (np.abs(lado(P)) < .055) & (P[:, 2] > pz + .03), .019, det)
    cola = lambda p, off: k.P[k.kd.find(tuple(p))[1]] + k.N[k.kd.find(tuple(p))[1]] * off
    for sg in (1, -1): k.peca("friso%d" % sg, tubo(np.array([cola(V(x, -.3, 1.20 - .55 * (x + .02) + sg * .062), .020) for x in np.linspace(-.13, .12, 9)]), .009, 5), met)
    k.peca("gola", [anel(V(0, 0, z), (0, -.12, 1), r, .015, 6, 20, -62, 242, ref=(1, 0, 0)) for z, r in ((1.415, .080), (1.440, .080), (1.465, .083), (1.488, .088))], base, "spine_03")
    k.peca("gola_b", anel(V(0, .002, 1.504), (0, -.12, 1), .092, .010, 5, 20, -62, 242, ref=(1, 0, 0)), met, "spine_03")
    u = k.h("upperarm_r"); k.peca("ombreira", [(*elips(u + V(-.012 - .016 * i, 0, .030 - .036 * i), (.078 - .004 * i, .086 - .004 * i, .040), None, 12, 7), i % 2) for i in range(3)], [met, det], "upperarm_r")
    A, F, _ = aba(100, 232, pz + .055, pz - .215, (.158, .122), (.212, .200), -.012, .012, n=13, m=6, onda=.03); k.peca("meia_aba", (A, F), base, {"pelvis": .40, "thigh_r": .60})
    A, F, _ = aba(100, 232, pz - .185, pz - .225, (.212, .198), (.218, .206), -.012, .018, n=13, m=3, onda=.03); k.peca("meia_aba_b", (A, F), det, {"pelvis": .40, "thigh_r": .60})
    k.peca("cinto", anel(V(0, -.014, pz + .055), (0, .10, 1), .152, .017, 7, 26, sy=.80, ref=(1, 0, 0)), cou, "pelvis")
    for s in "lr":
        k.casca("manga" + s, lambda P, d, s=s: np.isin(d, ["upperarm_" + s, "lowerarm_" + s]), .008, base)
        k.casca("bota" + s, lambda P, d, s=s: np.isin(d, ["foot_" + s, "ball_" + s, "calf_" + s]) & (P[:, 2] < .40 + .5 * np.maximum(0, -P[:, 1] - .02)), lambda P: .013 + .010 * (P[:, 2] < .035), cou)
        a, c = k.h("calf_" + s), k.t("calf_" + s); L = c - a; k.peca("cano" + s, anel(a + L * .20 + V(0, .008, 0), un(L + V(0, .10, 0)), .063, .011, 6, 18), met, "calf_" + s)
    return pz, cola
