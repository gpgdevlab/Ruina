"""O que Nyra e Sael têm em comum: o corpo por baixo da roupa. Rosto com olho e boca no lugar, mão, bota e formas que abraçam o corpo.
O rosto, o cabelo e as armas ficam em nyra_mensageira.py e sael_sentinela.py (hoje skins); a roupa de agora, em nyra.py e sael.py."""
from base import *
MAO = ("hand", "inde", "midd", "ring", "pink", "thum"); DEDO = lambda d: d[:4] in MAO and d[:4] != "hand" and d[-4:-2] in ("02", "03")
CR = V(0, -.045, 1.605); X_, Y_, Z_ = np.eye(3)
class C:
    """malhas de apoio para colar as peças"""
    corpo = None; tr = None
def corpo(cid, ent, escala_mao, fator={}):
    abre(ent, cid); tira(*[o.name for o in D if o.type == "MESH" and o.name not in ("Corpo", "botal", "botar")])
    apoio(escala_mao, fator)
def apoio(escala_mao, fator={}):
    """prepara o corpo já limpo: proporção, busto liso, malhas para colar as peças e tamanho da mão"""
    if fator: afina("Corpo", fator)
    alisa("Corpo", lambda P: (P[:, 1] < -.095) & (P[:, 2] > 1.17) & (P[:, 2] < 1.335) & (np.abs(P[:, 0]) < .135), 40)      # busto liso por baixo da roupa
    C.corpo = bvh("Corpo"); C.tr = so_tronco("Corpo"); C.R = Rosto("Corpo", eixo_y=-.045, z_olho=1.5705, tapa=.009); D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons))
    for l in "lr": M.cfg.setdefault("escala", {})["hand_" + l] = escala_mao
def so_tronco(*n):
    """superfície do tronco sem os braços (senão o raio bate no braço antes)"""
    P, F = [], []
    for x in n:
        o = D[x]; nm, W = matriz_pesos(o); d = np.array(nm)[W.argmax(1)]; ok = np.array([b[:5] in ("spine", "pelvi", "thigh", "clavi", "neck_") for b in d]) & (np.abs(pts(o)[:, 0]) < .19); k = len(P); P += [v.co[:] for v in o.data.vertices]; F += [tuple(i + k for i in f.vertices) for f in o.data.polygons if ok[list(f.vertices)].all()]
    return BVHTree.FromPolygons(P, F)
def tronco(g_, z, e, cy=-.03, b=None):
    """ponto na superfície do tronco. g_: -90 = frente, 90 = costas, 180 = lado da câmera"""
    f = math.radians(g_); d = V(math.cos(f), math.sin(f), 0); c = V(0, cy, z); q = (b or C.tr).ray_cast(Vector(c + d * .24), Vector(-d)); p = np.array(q[0]) if q[0] else c + d * .13; return p + d * e
def cinta(z0, z1, e, g0=-180, g1=180, n=41, k=3, b=None, cai=lambda g_: 0.):
    return np.array([[tronco(g_, z + cai(g_), e, b=b) for g_ in np.linspace(g0, g1, n)] for z in np.linspace(z1, z0, k)])
def caixa(c, ex, r, ch=.25):
    """caixa de cantos quebrados: ex = eixos (3 vetores), r = meias medidas"""
    ex = np.array([un(x) for x in ex]); P, F = [], []
    for s, k in ((-1, 1 - ch), (-.72, 1), (.72, 1), (1, 1 - ch)):
        n = len(P); P += [V(*c) + ex[0] * r[0] * a * k + ex[1] * r[1] * b * k + ex[2] * r[2] * s for a, b in ((1, .6), (.6, 1), (-.6, 1), (-1, .6), (-1, -.6), (-.6, -1), (.6, -1), (1, -.6))]
        if n: F += [(n - 8 + i, n - 8 + (i + 1) % 8, n + (i + 1) % 8, n + i) for i in range(8)]
    m = len(P) - 8; return np.array(P), F + [tuple(range(8))[::-1], tuple(m + i for i in range(8))]
def base_local(g_, z, e):
    """(ponto, lado, cima, fora) na superfície do tronco: para prender bolsa, fivela e emblema"""
    p = tronco(g_, z, e); q = tronco(g_ + 6, z, e); f = math.radians(g_); o = V(math.cos(f), math.sin(f), 0); l = un(q - p); o = un(o - l * (o @ l)); return p, l, Z_, o
def rosto(bra, iri, cil, sbr, som, boca, iris_z=0., boca_z=1.505):
    """olho grande de sprite, mas colado na pele. som = sombra da pálpebra"""
    R = C.R; am = lambda u: math.sin(math.pi * min(1, max(0, u)) ** .85) ** .7
    if som: R.remendo("sombra_", 10, 52, lambda u: .0205 * am(.12 + .8 * u) + .004 * u, lambda u: .004, .0014, som)
    R.remendo("olho_", 9, 44, lambda u: .0125 * am(u) + .003 * u, lambda u: -.0095 * am(u) + .002 * u, .0022, bra)
    R.remendo("iris_", 17, 31, lambda u: .0112 + iris_z, lambda u: -.0085 * math.sin(math.pi * (.18 + .64 * u)) ** .5 + iris_z, .0038, iri, 7)
    R.remendo("cilio_", 7, 53, lambda u: .0168 * am(.14 + .74 * u) + .0065 * u, lambda u: .0102 * am(.14 + .74 * u) + .005 * u, .0054, cil)
    R.remendo("sobrancelha_", 6, 56, lambda u: I(u, [0, .3, .7, 1], [.0255, .0300, .0350, .0300]), lambda u: I(u, [0, .3, .7, 1], [.0195, .0235, .0295, .0275]), .0055, sbr, 11)
    for l in (1, -1):
        G = lambda a, b: np.array([[R.cola(l * 15 * u, boca_z + (a(u) if v else b(u)), .0018) for u in np.linspace(0, 1, 6)] for v in (1, 0)]); s_ = "l" if l > 0 else "r"
        for nome, a, b in (("boca_c", lambda u: .0085 * (1 - u) ** .7, lambda u: .0006), ("boca_b", lambda u: -.0010, lambda u: -.0090 * (1 - u * u))): g = G(a, b); peca(nome + s_, placa(g if l < 0 else g[:, ::-1], .003), boca, "head")
def bota(couro, sola, metal, altura=.40):
    """tira os dedos da bota antiga e põe biqueira e sola"""
    for l in "lr":
        n = "bota" + l; D[n].data.materials.clear(); D[n].data.materials.append(couro); D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons)); D[n].data.update(); alisa(n, lambda P: (P[:, 1] < -.055) & (P[:, 2] < .09), 60); alisa(n, lambda P: P[:, 2] < altura, 4)
        b0, b1 = h("ball_" + l), t("ball_" + l); f_ = un((b1 - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z_, f_); cp = b0 * [1, 1, 0] + f_ * .010
        peca("biqueira" + l, [(*bola(cp + V(0, 0, .031), (.045, .076, .036), 12, 8, (e_, f_, Z_)), 0)], couro, "ball_" + l, True)
        F = h("foot_" + l) * [1, 1, 0]; q = lambda x, y, z: b0 * [1, 1, 0] + e_ * x + f_ * y + V(0, 0, z)
        for nome, oss, y0, y1, w0, w1 in (("sola_f", "ball_" + l, -.030, .092, .046, .034), ("sola_t", "foot_" + l, -.150, -.022, .036, .044)):
            ys = np.linspace(y0, y1, 7); W = I(ys, [y0, (y0 + y1) / 2, y1], [w0 * .86, max(w0, w1), w1 * .72]); P = [q(s * w, y, z) for z in (.018, -.012) for s, seq in ((1, zip(ys, W)), (-1, list(zip(ys, W))[::-1])) for y, w in seq]; m = 14
            peca(nome + l, (np.array(P), [(i, (i + 1) % m, m + (i + 1) % m, m + i)[::-1] for i in range(m)] + [tuple(range(m)), tuple(range(m, 2 * m))[::-1]]), sola, oss)
def anel_perna(nome, osso, s0, s1, e, m, B=None, borda=None, fundo=.75):
    G, c = membro(B or C.corpo, osso, s0, s1, -180, 180, e, 25, 4, perfil=[fundo, 1, 1, fundo]); return peca(nome, fora_de(G, c, .008, 0), m, pele_de("Corpo", mistura=({osso: 1.}, .5)))
def placa_membro(nome, osso, s0, s1, g0, g1, e, mats, B=None, frente=(0, -1, 0), esp=.010, perfil=None, nv=6, solto=None, liso=True):
    """proteção dura (joelheira, canela, cotovelo): acompanha um osso só"""
    G, c = membro(B or C.corpo, osso, s0, s1, g0, g1, e, 11, nv, frente, perfil); return peca(nome, fora_de(G, c, esp, 0, 0, 1 if isinstance(mats, list) and len(mats) > 1 else 0), mats, solto or osso, liso)
# ------------------------------------------------------------------ cabelo
def cranio(az, el, e=0.):
    """az: 0 = testa, 180 = nuca, negativo = lado da câmera; el = altura em graus"""
    a, q = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(q), -math.cos(a) * math.cos(q), math.sin(q)); x = C.corpo.ray_cast(Vector(CR + d * .3), Vector(-d)); return (np.array(x[0]) if x[0] else CR + d * .09) + d * e, d
LINHA = ([0, 25, 42, 55, 66, 76, 90, 105, 130, 180], [34, 36, 33, 22, 4, -15, -17, -15, -30, -40])      # raiz do cabelo: testa, têmpora, costeleta, atrás da orelha, nuca
def touca(m, e=.012, linha=LINHA):
    G = []
    for el in (90, 74, 60, 46, 32, 18, 4, -10, -24, -38):
        ln = []
        for az in range(-180, 181, 10): lim = I(abs(az), *linha); p, _ = cranio(az, max(el, lim), e if el > lim else .001); ln.append(p)
        G.append(ln)
    return peca("cabelo_b", fora_de(G, CR, .006), m, "head", True)
def penteado(m, raiz, azs, r=(.010, .021, .019, .010), e=.012, linha=LINHA, alto=0., chato=.55, nome="cabelo_p", brilho=(.25, .68)):
    """mechas penteadas da linha do cabelo até um ponto da cabeça (az, el), por cima do crânio"""
    H = []; _, d1 = cranio(*raiz)
    for i, az in enumerate(azs):
        el0 = I(abs(az), *linha); _, d0 = cranio(az, el0 + 2); w = math.acos(np.clip(d0 @ d1, -1, 1)); P = []
        for u in np.linspace(0, 1, 11):
            d = un((math.sin((1 - u) * w) * d0 + math.sin(u * w) * d1) / max(math.sin(w), 1e-3)) if w > .05 else d1; x = C.corpo.ray_cast(Vector(CR + d * .3), Vector(-d)); p = np.array(x[0]) if x[0] else CR + d * .09; P.append(CR + d * (max(np.linalg.norm(p - CR), .080) + e * (.4 + .6 * math.sin(math.pi * min(1, u * 1.3 + .1)) ** .5) + alto * math.sin(math.pi * u) * (.6 + .4 * (i % 2))))
        T = P[1] - P[0]; V_, F_, _, tm = feixe(P, r, 7, chato, np.cross(un(P[0] - CR), T), i, brilho); H += [(V_, [f for f, x in zip(F_, tm) if x == k], k) for k in (0, 1, 2)]
    return peca(nome, H, tons(m), "head", True)
CRANIO = (V(0, -.050, 1.592), .078)
def rabo(nome, raiz, m, comp, r=.019, n=15, onda=0., abre=.055, sobe=.050, prende=(1, .60, .15, .040, .018, .010, .007, .005), vento=.55, peso=1.2, semente=3):
    """rabo de cavalo: as mechas saem juntas do elástico, fazem a curva e caem com o próprio peso. onda = cacho; abre = largura no meio"""
    rg = np.random.default_rng(semente); p0, d = cranio(*raiz, .016); lado = V(1, 0, 0); cima = np.cross(d, lado); cima = cima * (1 if cima[2] > 0 else -1); H = []
    for i in range(n):
        f = i * 2.39996; q = math.sqrt((i + .5) / n); x, y = math.cos(f) * q, math.sin(f) * q; k = comp * (1 - .16 * q * rg.uniform(.3, 1.)); u = np.linspace(0, 1, 16)
        a = p0 + lado * x * .013 + cima * y * .013 - d * .010; b = a + d * sobe * 1.15 + cima * (.016 + .010 * y) + lado * x * .012
        c = V(p0[0] + x * abre, p0[1] + d[1] * sobe * 1.5 + .012 + y * .020, p0[2] - k * .45); e = V(p0[0] + x * abre * .45, p0[1] + d[1] * sobe * .9 + y * .012, p0[2] - k); P = cubica(a, b, c, e, 16)
        if onda: P = P + np.stack([np.sin(u * 9 + x * 2), np.cos(u * 8 + y * 2) * .7, 0 * u], 1) * (onda * u)[:, None]
        H.append((P, [r * .55, r * .85, r, r, r * .85, r * .55, .002], 6, .72, None))
    fios(nome, H, m, linhas=len(prende), prende=prende, bola_=CRANIO, vento=vento, peso=peso); return p0, d
