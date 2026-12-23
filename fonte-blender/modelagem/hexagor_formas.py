"""As skins do HEXAGOR que mudam o robô inteiro: outras seis feras no mesmo esqueleto, com as mesmas poses e a mesma espada em comprimento.
Lado de fora de uma peça = l positivo no eixo dela. Cada forma diz como são tronco, cabeça, braço, perna, costas e espada; hexagor_build.py diz onde cada osso está.
As cores (CORES) são trocadas na hora de pintar, por cima das rampas de pxchar_hexagor.py."""
import math, bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
def liga(g):
    """traz as ferramentas de hexagor_build.py (perfil, caixa, tubo, bola...) para cá"""
    globals().update({k: g[k] for k in ("V", "H", "T", "Eixo", "perfil", "caixa", "tubo", "bola", "por", "tr", "pv", "hd")}); globals()["B"] = g


# ================================================================ ferramentas a mais: tudo que é curvo
def cano(nome, osso, pts, raios, m, n=8, chato=1.0):
    """tubo por uma linha de pontos; raios = um por ponto; chato < 1 achata"""
    P = [Vector(p) for p in pts]; bm = bmesh.new(); an = []; ref = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        ref = (ref - d * ref.dot(d)).normalized() if ref else d.orthogonal().normalized(); b = d.cross(ref)
        an.append([bm.verts.new(p + (ref * math.cos(math.tau * k / n) * chato + b * math.sin(math.tau * k / n)) * max(raios[i], 1e-3)) for k in range(n)])
    for a, b in zip(an, an[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); return por(nome, osso, bm, m)
def ovo(nome, osso, e, c, r, m):
    """casca redonda: c e r em (f, u, lado)"""
    R = Matrix(((e.f.x, e.u.x, e.s.x), (e.f.y, e.u.y, e.s.y), (e.f.z, e.u.z, e.s.z))).to_4x4(); bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1, matrix=Matrix.Translation(e.p(*c)) @ R @ Matrix.Diagonal((*r, 1))); return por(nome, osso, bm, m)
def longo(nome, osso, a, b, r, m="marfim"):
    """osso comprido, com as pontas grossas"""
    a, b = Vector(a), Vector(b); return cano(nome, osso, [a.lerp(b, t) for t in (0, .07, .2, .5, .8, .93, 1)], [r * k for k in (1.2, 1.75, 1.05, .9, 1.05, 1.75, 1.2)], m)
class Cabeca:
    """cabeça de fera desenhada de lado, na escala k"""
    def __init__(s, nome, osso, e, k): s.n, s.o, s.e, s.k = nome, osso, e, k
    def pf(s, n, pts, w, m, ch=.007, l=0.0, fino=1.0): return perfil(s.n + n, s.o, s.e, [(a * s.k, b * s.k) for a, b in pts], w * s.k, m, ch * s.k, l * s.k, fino)
    def par(s, n, pts, w, m, ch, l): [s.pf(n + str(x), pts, w, m, ch, l * x) for x in (-1, 1)]
    def ovo(s, n, c, r, m): return ovo(s.n + n, s.o, s.e, [a * s.k for a in c], [a * s.k for a in r], m)
    def cano(s, nome, pts, r, m, **a): return cano(s.n + nome, s.o, [s.e.p(*[x * s.k for x in p]) for p in pts], [x * s.k for x in r], m, **a)
    def furo(s, n, f, u, r, l, m="aco"): return tubo(s.n + n, s.o, s.e.p(f * s.k, u * s.k, -l * s.k), s.e.p(f * s.k, u * s.k, l * s.k), r * s.k, r * s.k, m, 10)
    def dente(s, n, f, u, l, c, r=.014, m="marfim"): [tubo(s.n + n + str(x), s.o, s.e.p(f * s.k, u * s.k, l * x * s.k), s.e.p((f + .008) * s.k, (u - c) * s.k, l * x * s.k), r * s.k, .002, m, 5) for x in (-1, 1)]
def fita(i):
    """linha do meio de cada fita das costas: a mesma do caudalume, porque os ossos são os mesmos. Devolve (eixo, lado, pontos)"""
    l, sobe, comp = [(-.075, .16, .80), (0, -.10, .95), (.075, -.40, .82)][i]; e = Eixo(H("spine_01") + V(0, .10, .10), V(0, 1, 0))
    c = [(comp * u, sobe * u * u * .9 + math.sin(u * 5.2 + i * .5) * .060 * u) for u in np.linspace(0, 1, 11)]; B["FITAS"].append((i, [e.p(a, b, l) for a, b in c], comp)); return e, l, c
def raios(n, osso, e, D, pele, m=("vermelho",), r=.024, lado=0.0):
    """leque de raios com a pele recortada entre eles; D = [(graus, comprimento)]"""
    pt = lambda a, c: (math.cos(math.radians(a)) * c, math.sin(math.radians(a)) * c); borda = []
    for i, (a, c) in enumerate(D):
        borda.append(pt(a, c * .95)); cano("%s_r%d" % (n, i), osso, [e.p(0, 0, lado), e.p(*pt(a + 4, c * .5), lado), e.p(*pt(a, c), lado)], [r, r * .72, .004], m[i % len(m)], 6)
        if pele and i < len(D) - 1: borda.append(pt((a + D[i + 1][0]) / 2, min(c, D[i + 1][1]) * .72))
    if pele: perfil(n + "_p", osso, e, [(-.02, 0)] + borda, .006, pele, 0, lado)
def leque(l, i, c, a): d = V(l * .26, math.cos(math.radians(a)), math.sin(math.radians(a))); return Eixo(tr.p(-.20, .15 - i * .05, l * .10), d, V(0, -.6, 1))      # eixo de uma asa


# ================================================================ FÓSSIL: as seis feras só em osso, presas por âmbar
class Fossil:
    FERAS = [("sabre", "marfim", "ambar"), ("chifrudo", "marfim", "ambar"), ("tirano", "marfim", "ambar"), ("bisao", "marfim", "ambar"), ("espinhas", "marfim", "ambar")]
    CORES = {"marfim": "4a3430 86685a c4a684 eedcb4 fffbe6", "ouro": "2e1c1c 5a3a30 8a6248 bc9468 e8ca98", "prata": "34262a 64504c 947c6a c0aa8a e8dab4", "aco": "120c14 201620 32242c 4a383c 74605c",
             "cristal": "a83c08 f08a1c ffd860", "ambar": "a83c08 f08a1c ffd860", "energia": "d06010 ffb030 fff0a8"}
    def cranio(X, nome, osso, e, k, tipo):
        c = Cabeca(nome, osso, e, k); orb = (.030, .064, .050, .092)
        c.pf("nuca", [(-.13, -.05), (-.13, .04), (.05, .02), (.05, -.045)], .046, "aco")
        if tipo == "sabre":
            c.pf("cranio", [(-.150, -.030), (-.165, .050), (-.095, .128), (.020, .134), (.085, .086), (.170, .078), (.205, .032), (.185, -.012), (.020, -.015), (-.030, -.050)], .084, "marfim", .018, 0, .70); c.dente("sabre", .150, .010, .064, .185, .021); c.furo("nariz", .172, .042, .024, .070)
            c.pf("queixo", [(-.100, -.045), (-.020, -.052), (.130, -.056), (.135, -.084), (.020, -.086), (-.080, -.125)], .056, "marfim", .010, 0, .7)
        elif tipo == "chifrudo":
            c.pf("cranio", [(-.140, -.040), (-.150, .075), (-.050, .122), (.070, .112), (.180, .092), (.222, .040), (.210, -.015), (.020, -.018), (-.030, -.050)], .090, "marfim", .016, 0, .72); c.furo("nariz", .175, .046, .026, .080)
            for l in (-1, 1): c.cano("chifre%d" % l, [(.010, .095, .055 * l), (.030, .170, .085 * l), (.085, .240, .090 * l), (.165, .275, .080 * l)], [.034, .030, .020, .004], "ouro")
            c.pf("queixo", [(-.090, -.048), (.020, -.050), (.200, -.052), (.200, -.080), (.030, -.094), (-.060, -.118)], .070, "marfim", .010, 0, .7)
            for i, f in enumerate((.190, .135, .080)): c.dente("d%d" % i, f, -.008, .058, .042, .016)
        elif tipo == "tirano":
            c.pf("cranio", [(-.150, -.040), (-.155, .085), (-.060, .130), (.050, .118), (.120, .090), (.260, .078), (.300, .035), (.285, -.020), (.020, -.020), (-.030, -.050)], .088, "marfim", .016, 0, .62); c.furo("vao", .150, .030, .036, .080); orb = (.000, .066, .048, .096)
            c.pf("queixo", [(-.090, -.048), (.020, -.052), (.265, -.056), (.255, -.088), (.030, -.104), (-.070, -.130)], .068, "marfim", .010, 0, .60)
            for i, (f, h) in enumerate([(.262, .055), (.205, .070), (.150, .056), (.095, .044)]): c.dente("d%d" % i, f, -.010, .050 + i * .008, h, .018)
        else:        # bisão
            c.pf("cranio", [(-.140, -.050), (-.145, .070), (-.040, .124), (.070, .100), (.190, .056), (.262, .018), (.245, -.022), (.020, -.022)], .092, "marfim", .018, 0, .50); c.furo("nariz", .195, .016, .024, .064); orb = (.022, .056, .046, .094)
            for l in (-1, 1): c.cano("chifre%d" % l, [(-.050, .080, .070 * l), (-.060, .110, .160 * l), (-.010, .180, .205 * l), (.070, .250, .185 * l), (.120, .285, .150 * l)], [.044, .042, .032, .018, .003], "ouro")
            c.pf("queixo", [(-.090, -.050), (.020, -.052), (.215, -.046), (.205, -.070), (.030, -.092), (-.060, -.112)], .060, "marfim", .010, 0, .55)
        c.par("zigoma", [(-.110, -.006), (-.090, .026), (.070, .022), (.050, -.012)], .010, "ouro", .003, .096); c.furo("orbita", *orb); c.furo("olho", orb[0] + .010, orb[1] - .004, .023, orb[3] + .006, "ambar")
    def tronco(X):
        for i, z in enumerate(np.linspace(1.065, 1.56, 9)):
            b = "pelvis" if z < 1.07 else "spine_01" if z < 1.15 else "spine_02" if z < 1.25 else "spine_03"; e = Eixo(V(0, .035, z), V(0, -1, 0)); caixa("vert%d" % i, b, e, (0, 0, 0), (.040, .023, .052), "prata", .010); perfil("vesp%d" % i, b, e, [(-.02, .02), (-.02, -.016), (-.125, .010), (-.110, .034)], .012, "marfim", .003)
        b = "spine_03"; ovo("vao", b, tr, (-.02, .05, 0), (.105, .165, .150), "aco"); ovo("coracao", b, tr, (.055, .050, 0), (.090, .090, .115), "cristal")
        for i, (u, w) in enumerate([(.165, .170), (.080, .212), (-.005, .205), (-.090, .165)]):      # costelas: dão a volta e descem na frente
            for l in (-1, 1): cano("costela%d_%d" % (i, l), b, [tr.p(-.12, u + .035, l * .03), tr.p(-.13, u + .040, l * w * .62), tr.p(-.02, u + .020, l * w), tr.p(.095, u - .010, l * w * .86), tr.p(.155, u - .030, l * w * .42), tr.p(.168, u - .030, l * .02)], [.020, .022, .023, .023, .021, .018], "marfim", 6)
        perfil("esterno", b, tr, [(.150, .185), (.195, .160), (.190, -.080), (.165, -.160), (.150, -.100)], .024, "ouro", .006)
        for l in (-1, 1): cano("clavicula%d" % l, b, [tr.p(.150, .175, l * .03), tr.p(.110, .215, l * .12), tr.p(.01, .220, l * .215)], [.018, .021, .026], "marfim")
        for l in (-1, 1):      # asas: só os dedos, sem pele
            for i, (c, a) in enumerate([(.70, 52), (.72, 28), (.62, 4), (.46, -20)]):
                e = leque(l, i * .7, c, a); cano("asa%d_%d" % (l, i), b, [e.p(-.03, 0), e.p(c * .30, .055), e.p(c * .42, .060), e.p(c * .75, .025), e.p(c, -.075)], [.028, .021, .027, .016, .003], "marfim" if i % 2 == 0 else "ouro", 6)
            ovo("asa_no%d" % l, b, tr, (-.195, .130, -l * .10), (.045, .060, .040), "ambar")
        caixa("sacro", "pelvis", pv, (-.03, .0, 0), (.045, .070, .060), "prata", .014); ovo("bacia_luz", "pelvis", pv, (.03, .0, 0), (.055, .050, .070), "cristal")
        for l in (-1, 1): perfil("iliaco%d" % l, "pelvis", pv, [(-.110, .080), (-.020, .118), (.090, .090), (.120, .030), (.070, .0), (.085, -.075), (.030, -.120), (-.020, -.040), (-.080, .0)], .022, "marfim", .008, l * .105)
    def cabeca(X):
        for i in range(3): caixa("pesc%d" % i, "neck_01", Eixo(H("neck_01") + V(0, .012, -.015 + i * .042), V(0, -1, 0)), (0, 0, 0), (.036, .016, .040), "prata", .008)
        X.rosto(Cabeca("cab_", "head", hd, 1.12))
    def rosto(X, c):
        c.pf("cranio", [(-.120, -.040), (-.140, .060), (-.080, .135), (.020, .150), (.100, .118), (.130, .062), (.100, .006), (.020, -.004), (-.020, -.060)], .092, "marfim", .022, 0, .74)
        c.pf("bico", [(.080, .110), (.175, .090), (.245, .025), (.258, -.070), (.205, -.022), (.090, -.006)], .052, "ouro", .010, 0, .36); c.pf("queixo", [(-.030, -.030), (.170, -.044), (.150, -.076), (.0, -.100), (-.050, -.080)], .054, "marfim", .010, 0, .5)
        c.pf("vela", [(.060, .130), (.0, .175), (-.150, .260), (-.340, .300), (-.200, .180), (-.120, .070)], .018, "ouro", .005); c.furo("orbita", .040, .064, .054, .096); c.furo("olho", .050, .060, .027, .102, "cristal"); c.furo("narina", .160, .052, .012, .040)
    # as feras inteiras da abertura (transforma.py)
    CARA = ()
    def pata(X, n, a, b, ea, eb, alt, r):
        longo(n + "coxa", a, ea.o, eb.o, r * .80); bola(n + "junta", b, eb.o, r * 1.05, "ambar"); longo(n + "canela", b, eb.p(0, -.02), eb.p(.005, -alt * .42), r * .62, "ouro")
        for l in (-1, 0, 1): perfil(n + "garra%d" % l, b, eb, [(-.020, -alt * .40), (.050, -alt * .385), (.120, -alt * .48), (-.020, -alt * .48)], .009, "marfim", .003, l * .030)
    def gomo(X, n, b, e, comp, r0, r1, j):
        r = max(r0, .026) * .80; caixa(n, b, e, (-comp * .5, 0, 0), (comp * .36, r * .8, r * .9), "marfim", .006); perfil(n + "e", b, e, [(-comp * .7, r * .5), (-comp * .3, r * .5), (-comp * .9, r * 2.3)], .010, "ouro", .002)
    def leme(X, n, b, e, c): raios(n, b, Eixo(e.p(-c * .7, 0), -e.f, e.u), [(48, .24), (16, .30), (-16, .30), (-48, .24)], None, ("marfim", "ouro"), .020)
    def asa(X, n, b, e): raios(n, b, Eixo(e.p(-.02, .02), e.u - e.f * .45, e.f), [(34, .46), (8, .62), (-16, .60), (-40, .44)], None, ("marfim", "ouro"), .026)
    def crista(X, n, b, e):
        for i, (f, h) in enumerate([(.42, .15), (.32, .20), (.21, .20), (.10, .16)]): cano(n + str(i), b, [e.p(f, .04), e.p(f - .02, .06 + h * .6), e.p(f - .07, .06 + h)], [.020, .014, .003], "ouro", 6)
    def dorso(X, n, b, e):
        ovo(n + "_a", b, e, (0, .01, 0), (.17, .050, .050), "ambar")
        for i in range(4): f = -.15 + i * .10; [cano(n + "_c%d%d" % (i, l), b, [e.p(f, .075, 0), e.p(f + .01, .060, l * .070), e.p(f + .02, -.010, l * .088), e.p(f + .035, -.075, l * .050)], [.017, .018, .017, .006], "marfim", 6) for l in (-1, 1)]
    def ave(X, b, e): X.dorso("ext_cau_corpo", b, Eixo(e.p(.12, .02), e.f, e.u)); X.rosto(Cabeca("ext_cauh_", b, Eixo(e.p(.38, .10), e.f), .86))
    def braco(X, s, l, o, c, m, eo, e, L, fe):
        ub, lb, hb = "upperarm_" + s, "lowerarm_" + s, "hand_" + s; bola("junta_o" + s, ub, o, .070, "ambar"); longo("umero" + s, ub, o.lerp(c, .10), c, .040); bola("cotovelo" + s, lb, c, .056, "ambar")
        perfil("escapula" + s, ub, eo, [(-.090, -.040), (-.190, .120), (-.085, .060), (-.060, .200), (.000, .075), (.070, .165), (.075, .040), (.085, -.030), (.010, -.080)], .040, "marfim", .012)
        for i, u in enumerate((.040, -.040)): longo("radio%d%s" % (i, s), lb, e.p(.02, u * .8), e.p(L * .98, u * 1.25), .026, "marfim" if i == 0 else "ouro")
        bola("munheca" + s, hb, m + e.f * .02, .056, "ambar"); X.cranio("fera_" + s + "_", hb, fe, 1.16 if s == "r" else 1.12, X.FERAS[0 if s == "r" else 1][0])
    def perna(X, s, l, q, j, t, e, ec, L, pe):
        tb, cb, fb = "thigh_" + s, "calf_" + s, "foot_" + s; bola("quadril" + s, tb, q, .072, "ambar"); longo("femur" + s, tb, q, j, .052); bola("joelho" + s, cb, j, .062, "ambar"); ovo("patela" + s, cb, ec, (.01, .070, 0), (.062, .032, .050), "marfim")
        for i, (u, x) in enumerate([(.026, .030), (-.030, -.026)]): longo("tibia%d%s" % (i, s), cb, ec.p(.03, u, x), ec.p(L * .96, u * 1.2, x * 1.2), .033 if i == 0 else .023, "marfim" if i == 0 else "ouro")
        perfil("espora" + s, cb, ec, [(L * .40, -.045), (L * .30, -.150), (L * .62, -.050)], .014, "ouro", .003); bola("tornoz" + s, fb, t + V(0, 0, .02), .056, "ambar"); B["CHAO"] = True; X.cranio("fera_p" + s + "_", fb, pe, 1.14, X.FERAS[2 if s == "r" else 3][0]); B["CHAO"] = False
    def costas(X):
        for i in range(3):      # três caudas de vértebras
            e, l, c = fita(i)
            for j in range(10):
                (f, u), (f2, u2) = c[j], c[j + 1]; r = .046 * (1 - j * .066); ej = Eixo(e.p((f + f2) / 2, (u + u2) / 2, l), e.p(f2, u2, l) - e.p(f, u, l)); caixa("cst_fita%d_v%d" % (i, j), "spine_01", ej, (0, 0, 0), ((f2 - f) * .36, r * .72, r * .80), "marfim", .006); perfil("cst_fita%d_e%d" % (i, j), "spine_01", ej, [(-.020, r * .5), (.022, r * .5), (.052, r * 1.75)], .009, "ouro", .002)
            f, u = c[-1]; perfil("cst_ponta%d" % i, "spine_01", e, [(f - .02, u - .030), (f - .02, u + .030), (f + .19, u + .030)], .020, "ambar", .004, l)
    def espada(X):
        b, e = "hand_r", B["ES"]; tubo("esp_cabo", b, e.p(-.05, 0), e.p(.12, 0), .022, .022, "aco", 8); perfil("esp_guarda", b, e, [(.08, -.095), (.125, -.050), (.150, 0), (.125, .050), (.08, .095), (.105, 0)], .030, "ouro", .006)
        perfil("esp_osso", b, e, [(.12, -.036), (.30, -.044), (.62, -.040), (.84, -.026), (.95, .004), (.82, .030), (.55, .040), (.30, .034), (.12, .036)], .016, "marfim", .005)
        serra = [(.15 + i * .105 + d, h) for i in range(7) for d, h in ((0, .046), (.030, .082 - i * .004), (.085, .046))]; perfil("esp_fio", b, e, [(.14, -.052)] + [(f, -h) for f, h in serra] + [(.98, 0)] + serra[::-1] + [(.14, .052)], .006, "energia", .002)


# ================================================================ ENXAME: casca de besouro, chifre, asa de membrana e cauda de escorpião
class Enxame:
    FERAS = [("louva", "marfim", "rubi"), ("lucano", "marfim", "rubi"), ("formiga", "marfim", "rubi"), ("escaravelho", "marfim", "rubi"), ("ferroes", "marfim", "rubi")]
    CORES = {"marfim": "161a48 24468c 1e86a0 48c8a8 d8ffcc", "ouro": "4c2410 984c14 d88c20 f8cc50 fff4b0", "prata": "1c1a34 34345c 545888 8488b4 c4c8e4", "aco": "0c0a1c 181430 28224a 3e3868 6c669c", "neve": "7c9cc8 b4d4ec f0ffff",
             "cristal": "700c28 c41c38 ff4a50", "rubi": "700c28 c41c38 ff4a50", "energia": "b01840 ff3c50 ff6a5c", "gelo": "4a5c94 7098c0 98ccd8 c4f0e4 f4fff8", "noite": "120e30 241c58 443480 6c58b0 a898e0"}
    def inseto(X, nome, osso, e, k, tipo):
        c = Cabeca(nome, osso, e, k)
        if tipo == "louva":
            c.pf("cranio", [(-.120, -.050), (-.140, .050), (-.050, .118), (.070, .100), (.180, .020), (.190, -.018), (.030, -.030)], .080, "marfim", .018, 0, .45); [c.ovo("olho%d" % l, (.020, .078, .078 * l), (.066, .062, .040), "rubi") for l in (-1, 1)]
            for l in (-1, 1): c.cano("antena%d" % l, [(.060, .110, .030 * l), (.020, .210, .060 * l), (-.120, .270, .080 * l), (-.260, .250, .090 * l)], [.014, .012, .011, .009], "ouro", n=6)
            c.pf("queixo", [(-.060, -.046), (.140, -.044), (.090, -.082), (-.040, -.096)], .054, "ouro", .010, 0, .6)
        elif tipo == "lucano":       # as pinças são a boca
            c.ovo("cranio", (-.040, .012, 0), (.135, .112, .118), "marfim"); c.pf("testa", [(-.020, .080), (.075, .082), (.100, .030), (.040, .018)], .092, "noite", .012, 0, .8); [c.ovo("olho%d" % l, (.025, .030, .102 * l), (.034, .030, .024), "rubi") for l in (-1, 1)]
            c.pf("pinca", [(.040, .080), (.130, .150), (.265, .135), (.350, .030), (.345, .005), (.270, .066), (.240, .020), (.215, .080), (.130, .078), (.060, .020)], .036, "ouro", .010, 0, .7); c.pf("queixo", [(.030, -.080), (.120, -.140), (.250, -.120), (.330, -.030), (.325, -.010), (.255, -.060), (.225, -.020), (.200, -.072), (.120, -.074), (.050, -.024)], .036, "ouro", .010, 0, .7)
        elif tipo == "formiga":
            c.ovo("cranio", (-.010, .040, 0), (.160, .100, .108), "marfim"); [c.ovo("olho%d" % l, (.050, .068, .086 * l), (.042, .038, .030), "rubi") for l in (-1, 1)]
            c.pf("pinca", [(.110, .060), (.200, .070), (.285, .010), (.280, -.012), (.200, .020), (.110, .0)], .046, "ouro", .010, 0, .6); c.pf("queixo", [(.040, -.030), (.200, -.030), (.275, -.024), (.265, -.050), (.170, -.082), (.030, -.088)], .050, "ouro", .010, 0, .6)
            for l in (-1, 1): c.cano("antena%d" % l, [(.080, .110, .040 * l), (.090, .230, .080 * l), (.180, .235, .100 * l), (.290, .180, .105 * l)], [.016, .015, .015, .018], "noite", n=6)
        else:                        # escaravelho: pá na frente e chifre para cima
            c.ovo("cranio", (-.030, .045, 0), (.165, .105, .130), "marfim"); [c.ovo("olho%d" % l, (.060, .050, .098 * l), (.034, .032, .026), "rubi") for l in (-1, 1)]; c.cano("chifre", [(.070, .090, 0), (.170, .120, 0), (.235, .200, 0), (.225, .300, 0)], [.046, .036, .024, .005], "ouro")
            c.pf("pa", [(.100, .045), (.200, .030), (.265, -.004), (.255, -.026), (.100, -.020)], .100, "noite", .010, 0, .75); c.pf("queixo", [(-.060, -.050), (.200, -.044), (.190, -.074), (-.040, -.092)], .078, "ouro", .010, 0, .7)
    def tronco(X):
        b = "spine_03"; ovo("torax", b, tr, (-.020, .095, 0), (.175, .165, .235), "marfim"); perfil("quilha", b, tr, [(.050, .270), (.150, .225), (.180, .120), (.130, .100), (-.02, .24)], .030, "ouro", .010)
        for i, (u, w) in enumerate([(.020, .150), (-.050, .130), (-.115, .108)]): caixa("ventre%d" % i, b, tr, (.040, u, 0), (.135 - i * .012, .028, w), "ouro" if i == 1 else "noite", .014, (.9, .75))
        perfil("nucleo", b, tr, [(.130, .150), (.205, .085), (.205, .045), (.130, -.010)], .062, "cristal", .012, 0, .5)
        for i, (bn, z, r) in enumerate([("spine_02", .045, .086), ("spine_02", -.010, .074), ("spine_01", .035, .078)]): p = H(bn) + V(0, -.006, z); tubo("cint%d" % i, bn, p - V(0, 0, .024), p + V(0, 0, .024), r, r * 1.10, "aco" if i % 2 == 0 else "prata", 12)
        for l in (-1, 1):
            for i, (c, a) in enumerate([(.86, 40), (.74, 10)]):      # membranas, com nervura
                e = leque(l, i, c, a); perfil("asa%d_%d" % (l, i), b, e, [(-.02, -.02), (c * .30, .060), (c * .75, .092), (c, .040), (c * .92, -.030), (c * .45, -.050)], .005, "gelo", 0)
                cano("asav%d_%d" % (l, i), b, [e.p(-.03, -.010), e.p(c * .34, .062), e.p(c * .76, .092), e.p(c, .042)], [.017, .015, .012, .007], "noite", 6); cano("asan%d_%d" % (l, i), b, [e.p(.0, -.015), e.p(c * .45, .010), e.p(c * .88, .018)], [.013, .012, .010], "noite", 6)
            e = leque(l, -.4, .5, 66); perfil("elitro%d" % l, b, e, [(-.05, -.070), (.02, .080), (.25, .125), (.46, .070), (.53, -.010), (.40, -.075), (.18, -.100)], .030, "marfim", .020); perfil("elitro_f%d" % l, b, e, [(-.03, -.090), (.18, -.122), (.41, -.096), (.545, -.014), (.40, -.066), (.18, -.092)], .034, "ouro", .006)
        ovo("bacia", "pelvis", pv, (0, .010, 0), (.120, .085, .150), "marfim"); perfil("fivela", "pelvis", pv, [(.09, .070), (.150, .050), (.140, -.060), (.10, -.110), (.08, -.05)], .050, "ouro", .010); caixa("fivela_luz", "pelvis", pv, (.146, .010, 0), (.010, .024, .026), "cristal", .004)
        for l in (-1, 1): ovo("saia%d" % l, "thigh_" + ("l" if l > 0 else "r"), pv, (.0, -.040, -l * .165), (.115, .120, .040), "marfim"); ovo("saia_f%d" % l, "thigh_" + ("l" if l > 0 else "r"), pv, (.0, -.075, -l * .160), (.122, .100, .034), "ouro")
    def cabeca(X):
        tubo("pescoco", "neck_01", H("neck_01") - V(0, 0, .05), T("neck_01"), .056, .050, "aco"); X.rosto(Cabeca("cab_", "head", hd, 1.10))
    def rosto(X, c):
        c.ovo("elmo", (-.020, .050, 0), (.130, .105, .108), "marfim"); c.pf("rosto", [(.020, .030), (.115, .030), (.120, -.050), (.080, -.105), (-.010, -.090)], .070, "noite", .014, 0, .7); [c.ovo("olho%d" % l, (.075, .012, .074 * l), (.050, .040, .036), "cristal") for l in (-1, 1)]; [c.ovo("brilho%d" % l, (.100, .030, .096 * l), (.016, .013, .014), "neve") for l in (-1, 1)]
        c.cano("chifre", [(.050, .110, 0), (.165, .140, 0), (.250, .230, 0), (.265, .340, 0)], [.050, .040, .030, .022], "ouro"); c.pf("forca", [(.245, .315), (.175, .400), (.200, .415), (.268, .365), (.325, .425), (.350, .405), (.290, .315)], .018, "ouro", .005)
        c.cano("chifre2", [(-.060, .130, 0), (-.040, .205, 0), (.020, .260, 0)], [.034, .024, .004], "ouro"); c.par("mandibula", [(.060, -.050), (.140, -.040), (.190, -.100), (.170, -.160), (.150, -.105), (.060, -.100)], .016, "ouro", .005, .052)
    CARA = ("quilha", "nucleo")
    def pata(X, n, a, b, ea, eb, alt, r):
        cano(n + "coxa", a, [ea.p(0, .04), ea.p(-.02, -alt * .20), eb.o], [r * .75, r * .95, r * .55], "marfim", 8); bola(n + "junta", b, eb.o, r * .72, "noite"); cano(n + "canela", b, [eb.o, eb.p(-.015, -alt * .22), eb.p(.010, -alt * .44)], [r * .5, r * .55, r * .40], "noite", 6)
        for i in range(2): perfil(n + "esp%d" % i, b, eb, [(-.005, -alt * (.08 + i * .14)), (-.005, -alt * (.17 + i * .14)), (-.085, -alt * (.17 + i * .14))], .010, "ouro", .002)
        perfil(n + "gancho", b, eb, [(-.020, -alt * .40), (.030, -alt * .40), (.120, -alt * .48), (-.010, -alt * .48)], r * .7, "ouro", .004)
    def gomo(X, n, b, e, comp, r0, r1, j): ovo(n, b, e, (-comp * .5, 0, 0), (comp * .62, max(r0, .034), max(r0, .034)), "marfim" if j % 2 == 0 else "noite")
    def leme(X, n, b, e, c): cano(n, b, [e.p(-c * .7, 0), e.p(-c * 1.3, .03), e.p(-c * 1.9, .13), e.p(-c * 1.7, .24)], [.044, .040, .026, .003], "rubi", 6)
    def asa(X, n, b, e):
        q = Eixo(e.p(-.02, .02), e.u - e.f * .45, e.f)
        for i, (c, g) in enumerate([(.66, 6), (.50, -34)]): a = math.radians(g); ei = Eixo(q.o, q.f * math.cos(a) + q.u * math.sin(a), q.u); perfil(n + "m%d" % i, b, ei, [(-.02, -.02), (c * .30, .060), (c * .75, .085), (c, .035), (c * .90, -.030), (c * .45, -.050)], .005, "gelo", 0); cano(n + "v%d" % i, b, [ei.p(-.02, 0), ei.p(c * .35, .060), ei.p(c * .76, .085), ei.p(c, .037)], [.016, .014, .011, .006], "noite", 6)
    def crista(X, n, b, e): [cano(n + str(i), b, [e.p(f, .05), e.p(f, .06 + h * .6), e.p(f + .05, .07 + h)], [.030, .022, .003], "ouro", 6) for i, (f, h) in enumerate([(.40, .10), (.26, .13), (.12, .10)])]
    def dorso(X, n, b, e): ovo(n, b, e, (-.02, .03, 0), (.24, .092, .090), "marfim"); ovo(n + "_f", b, e, (-.02, .0, 0), (.245, .075, .094), "ouro")
    def ave(X, b, e): ovo("ext_cau_corpo", b, e, (.14, .02, 0), (.20, .105, .100), "marfim"); [tubo("ext_cau_anel%d" % i, b, e.p(.05 + i * .09, .02), e.p(.075 + i * .09, .02), .106, .106, "ouro", 12) for i in range(3)]; X.inseto("ext_cauh_", b, Eixo(e.p(.38, .06), e.f), .96, "louva")
    def braco(X, s, l, o, c, m, eo, e, L, fe):
        ub, lb, hb = "upperarm_" + s, "lowerarm_" + s, "hand_" + s; bola("junta_o" + s, ub, o, .066, "aco"); tubo("braco" + s, ub, o.lerp(c, .12), c, .046, .040, "prata"); bola("cotovelo" + s, lb, c, .056, "noite")
        ovo("ombreira" + s, ub, eo, (0, .015, l * .020), (.160, .125, .095), "marfim"); ovo("ombro_fr" + s, ub, eo, (0, -.030, l * .012), (.166, .096, .098), "ouro"); cano("ombro_ch" + s, ub, [eo.p(-.02, .11, l * .03), eo.p(-.05, .20, l * .06), eo.p(-.02, .285, l * .08)], [.038, .024, .004], "ouro"); caixa("ombro_luz" + s, ub, eo, (.03, .040, l * .112), (.050, .018, .010), "rubi", .004)
        cano("ante" + s, lb, [e.p(L * t, 0) for t in (.04, .30, .62, .95)], [.040, .070, .086, .072], "marfim"); cano("ante_a" + s, lb, [e.p(L * t, 0) for t in (.90, 1.0)], [.090, .086], "ouro")
        for i in range(3): perfil("espinho%d%s" % (i, s), lb, e, [(L * (.22 + i * .24), .050), (L * (.42 + i * .24), .062), (L * (.24 + i * .24), .150)], .014, "ouro", .003)
        if s == "r": bola("munheca", hb, m + e.f * .02, .062, "aco")
        X.inseto("fera_" + s + "_", hb, fe, 1.14 if s == "r" else 1.06, X.FERAS[0 if s == "r" else 1][0])
    def perna(X, s, l, q, j, t, e, ec, L, pe):
        tb, cb, fb = "thigh_" + s, "calf_" + s, "foot_" + s; C = (j - q).length; bola("quadril" + s, tb, q, .074, "aco"); cano("coxa" + s, tb, [e.p(C * k, .010) for k in (.08, .30, .55, .80, 1.0)], [.066, .108, .096, .062, .050], "marfim", 10); bola("joelho" + s, cb, j, .064, "noite")
        cano("canela" + s, cb, [ec.p(L * k, 0) for k in (.04, .40, .75, 1.0)], [.048, .056, .076, .084], "noite", 10); perfil("placa" + s, cb, ec, [(-.080, .035), (-.060, .110), (.040, .125), (L * .70, .098), (L * .92, .060), (L * .50, .050)], .058, "marfim", .014); caixa("canela_luz" + s, cb, ec, (L * .38, .116, 0), (.070, .010, .018), "rubi", .004)
        for i in range(3): perfil("espinho_p%d%s" % (i, s), cb, ec, [(L * (.18 + i * .22), -.040), (L * (.36 + i * .22), -.050), (L * (.30 + i * .22), -.135)], .014, "ouro", .003)
        B["CHAO"] = True; X.inseto("fera_p" + s + "_", fb, pe, 1.12, X.FERAS[2 if s == "r" else 3][0]); B["CHAO"] = False
    def costas(X):
        for i in range(3):      # três caudas de escorpião
            e, l, c = fita(i)
            for j in range(10):
                (f, u), (f2, u2) = c[j], c[j + 1]; r = .050 * (1 - j * .050); ej = Eixo(e.p((f + f2) / 2, (u + u2) / 2, l), e.p(f2, u2, l) - e.p(f, u, l)); ovo("cst_fita%d_g%d" % (i, j), "spine_01", ej, (0, 0, 0), ((f2 - f) * .60, r, r), "marfim" if j % 2 == 0 else "noite")
            f, u = c[-1]; ek = Eixo(e.p(f, u, l), e.f, e.u); ovo("cst_ponta%d_b" % i, "spine_01", ek, (.030, .006, 0), (.056, .046, .044), "ouro"); cano("cst_ponta%d_f" % i, "spine_01", [ek.p(.060, .020), ek.p(.115, .055), ek.p(.150, .030), ek.p(.160, -.030)], [.028, .024, .016, .002], "rubi", 6)
    def espada(X):
        b, e = "hand_r", B["ES"]; tubo("esp_cabo", b, e.p(-.05, 0), e.p(.12, 0), .022, .022, "aco", 8); ovo("esp_guarda", b, e, (.120, 0, 0), (.040, .088, .040), "ouro"); caixa("esp_gema", b, e, (.150, 0, 0), (.026, .026, .040), "cristal", .006)
        perfil("esp_nucleo", b, e, [(.13, -.034), (.45, -.018), (.80, -.022), (.90, .010), (.70, .036), (.35, .040), (.13, .034)], .013, "marfim", .003)
        garras = [(.24, .058), (.27, .100), (.33, .060), (.46, .062), (.49, .104), (.55, .064), (.68, .062), (.71, .098), (.77, .056)]; perfil("esp_fio", b, e, [(.14, -.060), (.40, -.040), (.80, -.050), (.98, 0)] + garras[::-1] + [(.14, .060)], .006, "energia", .002)


# ================================================================ MARÉ: casco de tartaruga, nadadeiras em leque, tentáculos, pinça e o espadarte que é a própria espada
class Mare:
    FERAS = [("espadarte", "mar", "ciano"), ("caranguejo", "vermelho", "ciano"), ("tubarao", "mar", "ciano"), ("tamboril", "vermelho", "ciano"), ("tentaculos", "vermelho", "ciano")]
    CORES = {"mar": "0a2038 104868 14808c 3cc0b0 b0f4d8", "vermelho": "481030 98203c e0483c ff8860 ffd0a0", "marfim": "5c5064 a08c94 dcc8b8 fcf0dc ffffff", "ouro": "402c18 80602c bc9840 ecd478 fffac8", "gelo": "7c2038 d0503c f8a868 ffe0a8 fffbe8",
             "prata": "142c40 2c5468 548490 88b8b8 d4f0e8", "aco": "081020 101e34 1c3450 2e5070 5c88a0", "cristal": "2090c0 70e8f8 f0ffff", "ciano": "2090c0 70e8f8 f0ffff", "energia": "30a0d0 98f4ff ffffff"}
    def peixe(X, nome, osso, e, k, tipo):
        c = Cabeca(nome, osso, e, k)
        if tipo == "espadarte":      # o bico dele é a espada
            c.pf("cranio", [(-.200, -.070), (-.220, .040), (-.110, .118), (.020, .108), (.110, .060), (.220, .016), (.220, -.014), (.030, -.020), (-.020, -.070)], .084, "mar", .018, 0, .36); c.pf("queixo", [(-.110, -.050), (.020, -.040), (.150, -.036), (.060, -.070), (-.080, -.112)], .068, "marfim", .010, 0, .4)
            c.pf("vela", [(.030, .095), (.010, .240), (-.050, .175), (-.090, .270), (-.140, .180), (-.210, .230), (-.190, .060)], .012, "gelo", .003); c.par("barb", [(-.080, -.030), (-.040, .000), (-.200, -.120), (-.170, -.030)], .012, "gelo", .003, .088); [c.ovo("olho%d" % l, (.045, .046, .066 * l), (.032, .030, .018), "ciano") for l in (-1, 1)]
        elif tipo == "caranguejo":   # a pinça é a boca
            c.ovo("base", (-.050, .0, 0), (.130, .130, .110), "vermelho"); c.pf("dedo", [(-.020, .110), (.080, .180), (.220, .160), (.330, .040), (.330, .0), (.250, .040), (.215, .016), (.180, .046), (.140, .018), (.060, .020)], .066, "vermelho", .016, 0, .5)
            c.pf("queixo", [(-.010, -.100), (.090, -.140), (.220, -.110), (.310, -.024), (.300, -.004), (.225, -.030), (.190, -.006), (.155, -.036), (.115, -.010), (.050, -.014)], .054, "vermelho", .014, 0, .5)
            for i, (f, u) in enumerate([(.050, .150), (.140, .165), (-.080, .110)]): c.dente("no%d" % i, f, u - .02, .030, -.050, .020, "marfim")
            c.par("luz", [(-.060, .030), (-.010, .040), (.0, .010), (-.050, -.004)], .010, "ciano", .003, .104)
        elif tipo == "tubarao":
            c.pf("cranio", [(-.200, -.050), (-.200, .070), (-.060, .116), (.090, .104), (.220, .066), (.310, .034), (.290, .006), (.160, -.012), (.020, -.012)], .094, "mar", .018, 0, .42); c.pf("gengiva", [(-.040, .012), (.215, .012), (.200, -.016), (-.040, -.020)], .078, "vermelho", .006, 0, .6); c.pf("queixo", [(-.150, -.050), (.020, -.050), (.200, -.044), (.185, -.076), (.050, -.110), (-.140, -.116)], .078, "marfim", .012, 0, .55)
            c.pf("vela", [(.020, .100), (-.070, .290), (-.140, .275), (-.120, .080)], .020, "mar", .006); c.par("barb", [(-.120, -.010), (-.050, .010), (-.230, -.060), (-.200, .060)], .012, "gelo", .003, .096); [c.ovo("olho%d" % l, (.105, .064, .070 * l), (.026, .026, .018), "ciano") for l in (-1, 1)]
            for i, (f, h) in enumerate([(.200, .056), (.150, .062), (.098, .056), (.045, .046)]): c.dente("d%d" % i, f, .0, .046 + i * .012, h, .020)
        else:                        # tamboril: boca enorme e a isca acesa
            c.ovo("cranio", (-.040, .070, 0), (.170, .120, .130), "vermelho"); c.pf("labio", [(.030, .070), (.180, .060), (.215, .014), (.200, -.012), (.020, -.010)], .108, "vermelho", .014, 0, .75); c.pf("queixo", [(-.120, -.040), (.020, -.040), (.235, -.030), (.250, -.062), (.120, -.100), (-.080, -.110)], .112, "vermelho", .016, 0, .75)
            for i, (f, h) in enumerate([(.200, .062), (.145, .076), (.090, .056)]): c.dente("d%d" % i, f, .004, .082 + i * .010, h, .017)
            c.cano("vara", [(.020, .175, 0), (.060, .290, 0), (.160, .330, 0), (.235, .290, 0)], [.018, .014, .012, .010], "gelo", n=6); c.ovo("isca", (.250, .262, 0), (.036, .036, .036), "ciano"); [c.ovo("olho%d" % l, (.075, .110, .100 * l), (.034, .034, .022), "ciano") for l in (-1, 1)]
            c.par("barb", [(-.120, .010), (-.090, .070), (-.270, .150), (-.230, .060), (-.280, .010)], .012, "gelo", .003, .118)
    def tronco(X):
        b = "spine_03"; ovo("casco", b, tr, (-.095, .070, 0), (.190, .225, .245), "mar"); ovo("casco_b", b, tr, (-.050, .060, 0), (.150, .238, .258), "ouro")
        for i, (u, w) in enumerate([(.165, .110), (.075, .135), (-.015, .125), (-.100, .095)]):
            for l in (-1, 1): caixa("plastrao%d_%d" % (i, l), b, tr, (.060, u, l * w * .56), (.120 - abs(i - 1) * .012, .038, w * .50), "marfim", .012, (.9, .86))
        ovo("perola", b, tr, (.180, .085, 0), (.052, .056, .056), "cristal"); caixa("perola_aro", b, tr, (.165, .085, 0), (.030, .074, .074), "ouro", .020)
        for i, (f, u) in enumerate([(-.255, .180), (-.285, .070), (-.255, -.040)]): perfil("casco_e%d" % i, b, tr, [(f + .040, u + .045), (f + .040, u - .045), (f - .070, u + .020)], .034, "ouro", .006)
        for l in (-1, 1):      # nadadeiras em leque: raios e a pele recortada entre eles
            e = leque(l, 0, 0, 20); A = [(math.radians(a), c) for a, c in [(62, .52), (38, .74), (14, .78), (-10, .70), (-34, .50)]]; pt = lambda a, c: (math.cos(a) * c, math.sin(a) * c); borda = []
            for i, (a, c) in enumerate(A):
                borda.append(pt(a, c * .93))
                if i < 4: borda.append(pt((a + A[i + 1][0]) / 2, min(c, A[i + 1][1]) * .74))
                cano("asar%d_%d" % (l, i), b, [e.p(0, 0), e.p(*pt(a, c * .5)), e.p(*pt(a, c))], [.024, .018, .005], "vermelho" if i % 2 == 0 else "marfim", 6)
            perfil("asa%d" % l, b, e, [(-.02, 0)] + borda, .006, "gelo", 0)
        for i, (bn, z, r) in enumerate([("spine_02", .055, .118), ("spine_02", .0, .108), ("spine_01", .035, .112)]): p = H(bn) + V(0, -.012, z); tubo("cint%d" % i, bn, p - V(0, 0, .026), p + V(0, 0, .026), r, r * 1.04, "prata" if i == 1 else "aco", 12)
        ovo("bacia", "pelvis", pv, (0, .010, 0), (.125, .085, .160), "vermelho"); perfil("fivela", "pelvis", pv, [(.09, .080), (.150, .060), (.150, -.040), (.110, -.130), (.08, -.06)], .056, "ouro", .010); caixa("fivela_luz", "pelvis", pv, (.150, .020, 0), (.010, .022, .026), "cristal", .004)
        for l in (-1, 1): perfil("saia%d" % l, "thigh_" + ("l" if l > 0 else "r"), pv, [(-.130, .050), (.120, .050), (.130, -.080), (.085, -.040), (.050, -.160), (.0, -.070), (-.045, -.190), (-.080, -.080), (-.140, -.150)], .018, "vermelho" if l > 0 else "mar", .006, -l * .176)
    def cabeca(X):
        tubo("pescoco", "neck_01", H("neck_01") - V(0, 0, .05), T("neck_01"), .062, .056, "aco"); X.rosto(Cabeca("cab_", "head", hd, 1.10))
    def rosto(X, c):
        c.pf("elmo", [(-.130, -.070), (-.150, .060), (-.080, .138), (.050, .140), (.160, .092), (.215, .050), (.190, .022), (.040, .020), (.0, -.075)], .102, "mar", .022, 0, .60); c.pf("rosto", [(-.020, .030), (.110, .030), (.105, -.070), (.0, -.080)], .076, "aco", .012, 0, .8)
        c.pf("queixo", [(-.080, -.060), (.030, -.070), (.150, -.054), (.165, -.080), (.080, -.128), (-.050, -.125)], .082, "marfim", .012, 0, .6); c.par("olho", [(.030, .048), (.110, .042), (.100, .014), (.040, .016)], .018, "cristal", .004, .084)
        for i, f in enumerate((.165, .120, .075)): c.dente("d%d" % i, f, .022, .046 + i * .010, .042, .016)
        c.pf("dorsal", [(.040, .125), (-.020, .230), (-.110, .330), (-.120, .220), (-.150, .080)], .018, "mar", .006); c.cano("vara", [(.070, .130, 0), (.110, .240, 0), (.200, .285, 0), (.275, .240, 0)], [.018, .014, .012, .010], "ouro", n=6); c.ovo("isca", (.290, .208, 0), (.040, .040, .040), "cristal")
        c.par("guelra", [(-.090, .040), (-.070, .040), (-.080, -.040), (-.100, -.040)], .008, "vermelho", .002, .102)
    CARA, VOA = ("perola",), {"pantera": .10, "brasenho": .30}      # VOA: aqui ninguém pisa no chão, todos nadam no ar
    cor = lambda X, n: "vermelho" if n[4:7] in ("aur", "bra", "cau") else "mar"
    def pata(X, n, a, b, ea, eb, alt, r):      # nadadeira em vez de perna
        perfil(n + "nad", a, ea, [(.060, .030), (.030, -alt * .30), (-.070, -alt * .58), (-.200, -alt * .66), (-.130, -alt * .38), (-.150, -alt * .24), (-.060, .020)], .012, "gelo", .003); perfil(n + "raio", a, ea, [(.050, .030), (.020, -alt * .28), (-.080, -alt * .55), (-.020, -alt * .26), (.0, .030)], .018, X.cor(n), .004)
    def gomo(X, n, b, e, comp, r0, r1, j): cano(n, b, [e.p(.01, 0), e.p(-comp * 1.02, 0)], [max(r0, .034) * 1.25, max(r1, .026) * 1.25], X.cor(n), 10); perfil(n + "e", b, e, [(-comp * .1, r0 * .9), (-comp * .8, r0 * .9), (-comp * 1.0, r0 * .9 + .075)], .010, "gelo", .002)
    def leme(X, n, b, e, c): raios(n, b, Eixo(e.p(-c * .8, 0), -e.f, e.u), [(56, .34), (30, .30), (0, .17), (-30, .30), (-56, .34)], "gelo", (X.cor(n),), .024)
    def asa(X, n, b, e): raios(n, b, Eixo(e.p(-.02, .02), e.u - e.f * .5, e.f), [(36, .40), (10, .56), (-16, .54), (-42, .38)], "gelo", (X.cor(n), "marfim"), .022)
    def crista(X, n, b, e): perfil(n, b, e, [(.40, .05), (.24, .30), (.12, .34), (.14, .20), (.0, .24), (-.04, .05)], .016, "gelo", .004)
    def dorso(X, n, b, e): cano(n, b, [e.p(f, .0) for f in (-.22, -.10, .06, .20)], [.070, .100, .100, .070], "mar", 10); perfil(n + "_b", b, e, [(-.20, -.055), (.18, -.055), (.14, -.112), (-.14, -.112)], .060, "marfim", .012)
    def ave(X, b, e):      # polvo: as fitas são os braços dele
        ovo("ext_cau_corpo", b, e, (.16, .10, 0), (.20, .165, .145), "vermelho"); ovo("ext_cau_manto", b, e, (.02, .0, 0), (.13, .100, .110), "vermelho")
        for l in (-1, 1): ovo("ext_cau_olho%d" % l, b, e, (.09, -.005, l * .100), (.052, .046, .034), "ciano"); perfil("ext_cau_iris%d" % l, b, e, [(.060, -.014), (.120, -.014), (.120, .004), (.060, .004)], .006, "aco", 0, l * .136)
        for i, (f, u, r) in enumerate([(.24, .16, .030), (.16, .21, .024), (.28, .06, .022)]): [ovo("ext_cau_pinta%d%d" % (i, l), b, e, (f, u, l * (.115 - i * .012)), (r, r, .016), "marfim") for l in (-1, 1)]
    def braco(X, s, l, o, c, m, eo, e, L, fe):
        ub, lb, hb = "upperarm_" + s, "lowerarm_" + s, "hand_" + s; bola("junta_o" + s, ub, o, .072, "aco"); tubo("braco" + s, ub, o.lerp(c, .12), c, .058, .052, "prata"); bola("cotovelo" + s, lb, c, .064, "aco")
        a = eo.p(-.005, .010, -l * .045); z = eo.p(-.005, .010, l * .070); tubo("ombreira" + s, ub, a, z, .150, .118, "marfim", 14)      # ombreira: concha de náutilo, com a espiral de lado
        cano("espiral" + s, ub, [eo.p(-.005 + math.cos(k * .62 + .4) * (.120 - k * .0085), .010 + math.sin(k * .62 + .4) * (.120 - k * .0085), l * (.066 + k * .002)) for k in range(13)], [.022 - k * .0008 for k in range(13)], "vermelho", 6); perfil("ombro_b" + s, ub, eo, [(.080, .110), (.190, .060), (.200, -.060), (.120, -.110)], .070, "marfim", .014)
        ant = "mar" if s == "r" else "vermelho"; cano("ante" + s, lb, [e.p(L * t, 0) for t in (.06, .35, .70, .98)], [.058, .072, .090, .096], ant, 10); perfil("ante_n" + s, lb, e, [(L * .20, .060), (L * .30, .170), (L * .52, .110), (L * .62, .190), (L * .88, .090)], .012, "gelo", .003)
        if s == "r": bola("munheca", hb, m + e.f * .02, .070, "aco")
        X.peixe("fera_" + s + "_", hb, fe, 1.14 if s == "r" else 1.10, X.FERAS[0 if s == "r" else 1][0])
    def perna(X, s, l, q, j, t, e, ec, L, pe):
        tb, cb, fb = "thigh_" + s, "calf_" + s, "foot_" + s; C = (j - q).length; cor = "mar" if s == "r" else "vermelho"; bola("quadril" + s, tb, q, .080, "aco"); cano("coxa" + s, tb, [e.p(C * k, .008) for k in (.05, .35, .70, .98)], [.074, .098, .084, .062], cor, 10); bola("joelho" + s, cb, j, .070, "aco")
        for i in range(3): caixa("escama%d%s" % (i, s), tb, e, (C * (.30 + i * .20), .082 - i * .010, 0), (.046, .018, .062), "marfim", .008)
        cano("canela" + s, cb, [ec.p(L * k, 0) for k in (.08, .40, .75, .98)], [.066, .084, .098, .090], cor, 10); ovo("joelheira" + s, cb, ec, (.010, .075, 0), (.085, .045, .062), "marfim"); perfil("barbatana" + s, cb, ec, [(L * .15, -.060), (L * .30, -.230), (L * .48, -.140), (L * .62, -.220), (L * .92, -.070)], .012, "gelo", .003); caixa("canela_luz" + s, cb, ec, (L * .56, .100, 0), (.062, .010, .018), "ciano", .004)
        B["CHAO"] = True; X.peixe("fera_p" + s + "_", fb, pe, 1.10, X.FERAS[2 if s == "r" else 3][0]); B["CHAO"] = False
    def costas(X):
        for i in range(3):      # três tentáculos com ventosas
            e, l, c = fita(i); cano("cst_fita%d" % i, "spine_01", [e.p(f, u, l) for f, u in c], [.058 * (1 - .60 * k / 10) for k in range(11)], "vermelho")
            for j in range(1, 10): f, u = c[j]; r = .058 * (1 - .06 * j); caixa("cst_fita%d_v%d" % (i, j), "spine_01", e, (f, u - r * .92, l), (.024, .012, r * .62), "marfim", .004)
            f, u = c[-1]; ek = Eixo(e.p(f, u, l), e.f, e.u); cano("cst_ponta%d" % i, "spine_01", [ek.p(-.01, 0), ek.p(.080, .020), ek.p(.140, .075), ek.p(.120, .135), ek.p(.065, .130), ek.p(.060, .090)], [.026, .024, .021, .018, .014, .006], "vermelho", 6)
    def espada(X):      # o bico do espadarte
        b, e = "hand_r", B["ES"]; tubo("esp_cabo", b, e.p(-.05, 0), e.p(.12, 0), .024, .024, "mar", 8); perfil("esp_guarda", b, e, [(.06, -.060), (.160, -.040), (.190, 0), (.160, .040), (.06, .060)], .030, "mar", .008)
        perfil("esp_nucleo", b, e, [(.13, -.034), (.80, -.014), (.92, 0), (.80, .014), (.13, .034)], .016, "marfim", .004); perfil("esp_fio", b, e, [(.16, -.066), (.45, -.050), (.80, -.036), (.98, 0), (.80, .036), (.45, .050), (.16, .066)], .006, "energia", .002)


# ================================================================ HIDRA: um bicho só, com seis cabeças de dragão
class Hidra:
    FERAS = [("chifre_longo", "vermelho", "ambar"), ("coroa", "vermelho", "ambar"), ("serrote", "vermelho", "ambar"), ("quilha", "vermelho", "ambar"), ("serpentes", "vermelho", "ambar")]
    CORES = {"vermelho": "2c0a20 6c1430 b0243c e85040 ffa870", "ouro": "4c2814 94581c d09430 f4d06c fffac8", "marfim": "5c4030 a88058 dcc08c fcecc0 ffffee", "noite": "100c18 20182c 342844 504064 88789c", "roxo": "220c2c 4c1844 7c2c58 b0506c e88c84", "prata": "241c2c 463a4c 70606c a09090 dcd0c4",
             "aco": "0e0a14 1a1422 2a2034 40324a 6c5c74", "cristal": "c03408 ff9420 fff08c", "ambar": "c03408 ff9420 fff08c", "energia": "e04808 ffa428 fff4a0"}
    def dragao(X, nome, osso, e, k, tipo, ponta=False):
        c = Cabeca(nome, osso, e, k); c.pf("goela", [(-.06, -.055), (-.06, .02), (.13, .015), (.13, -.050)], .056, "ambar")
        c.pf("cranio", [(-.150, -.060), (-.155, .060), (-.050, .118), (.050, .092), (.110, .062), (.200, .068), (.262, .074), (.295, .030), (.280, -.014), (.030, -.014), (-.020, -.060)], .094, "vermelho", .015, 0, .54); c.pf("queixo", [(-.080, -.048), (.020, -.046), (.255, -.046), (.240, -.076), (.090, -.104), (-.060, -.112)], .070, "noite", .010, 0, .56)
        c.par("sobrolho", [(-.030, .100), (.060, .098), (.115, .056), (.060, .070), (-.020, .076)], .018, "ouro", .005, .070); [caixa(nome + "olho%d" % l, osso, e, (.056 * k, .058 * k, l * .080 * k), (.034 * k, .017 * k, .016 * k), "ambar", .004 * k) for l in (-1, 1)]
        for i, (f, h) in enumerate([(.250, .052), (.195, .062), (.140, .046), (.085, .040)]): c.dente("d%d" % i, f, -.006, .042 + i * .009, h, .016)
        if tipo == "chifre_longo": [c.cano("chifre%d" % l, [(-.050, .095, .056 * l), (-.150, .160, .080 * l), (-.290, .180, .090 * l), (-.400, .270, .080 * l)], [.034, .028, .018, .003], "ouro") for l in (-1, 1)]
        elif tipo == "coroa":
            for i, (a, h) in enumerate([(.010, .120), (-.050, .165), (-.110, .150), (-.150, .090)]): c.par("coroa%d" % i, [(a - .022, .085 - i * .012), (a + .026, .092 - i * .012), (a - .040 - i * .018, .092 + h)], .014, "ouro", .003, .062)
        elif tipo == "serrote": [c.pf("serra%d" % i, [(f - .040, u), (f + .030, u), (f - .040, u + h)], .014, "ouro", .003) for i, (f, u, h) in enumerate([(.160, .062, .050), (.070, .085, .080), (-.020, .108, .110), (-.110, .090, .120)])]; [c.cano("chifre%d" % l, [(-.060, .080, .070 * l), (-.140, .100, .120 * l), (-.220, .180, .140 * l)], [.030, .022, .003], "ouro") for l in (-1, 1)]
        elif tipo == "quilha": [c.cano("chifre%d" % l, [(.000, .100, .060 * l), (.010, .190, .085 * l), (.080, .260, .085 * l), (.170, .270, .070 * l)], [.032, .026, .017, .003], "ouro") for l in (-1, 1)]; c.par("gola", [(-.110, -.080), (-.080, .070), (-.260, .130), (-.180, .040), (-.290, .0), (-.180, -.030), (-.240, -.100)], .013, "roxo", .004, .094)
    def tronco(X):
        b = "spine_03"; caixa("peito", b, tr, (-.02, .075, 0), (.160, .145, .215), "vermelho", .045, (.88, .84)); perfil("goelao", b, tr, [(.08, .150), (.190, .140), (.195, .0), (.08, -.030)], .125, "aco", .012, 0, .85); ovo("fogo", b, tr, (.140, .062, 0), (.080, .056, .100), "cristal")
        perfil("beico", b, tr, [(.06, .230), (.200, .215), (.262, .165), (.245, .115), (.06, .120)], .150, "vermelho", .016, 0, .60); perfil("beico_b", b, tr, [(.06, .010), (.225, .000), (.215, -.050), (.150, -.095), (.06, -.080)], .130, "vermelho", .016, 0, .66)
        for l in (-1, 1):
            for i, (f, x, h) in enumerate([(.225, .040, .070), (.200, .080, .058), (.150, .115, .050)]): tubo("presa%d_%d" % (i, l), b, tr.p(f, .122, l * x), tr.p(f + .006, .122 - h, l * x * .97), .022, .002, "marfim", 5); tubo("presb%d_%d" % (i, l), b, tr.p(f - .012, .000, l * x), tr.p(f - .006, h * .8, l * x), .020, .002, "marfim", 5)
            caixa("olho_p%d" % l, b, tr, (.170, .196, l * .110), (.042, .016, .022), "cristal", .004)
        for l in (-1, 1):      # asa de morcego: dedos e a pele recortada
            e = leque(l, 0, 0, 24); D = [(math.radians(a), c) for a, c in [(58, .62), (34, .86), (6, .80), (-22, .62)]]; pt = lambda a, c: (math.cos(a) * c, math.sin(a) * c); borda = []
            for i, (a, c) in enumerate(D):
                borda.append(pt(a, c * .96)); cano("asad%d_%d" % (l, i), b, [e.p(0, 0), e.p(*pt(a + .10, c * .5)), e.p(*pt(a, c))], [.028, .020, .004], "vermelho", 6)
                if i < 3: borda.append(pt((a + D[i + 1][0]) / 2, min(c, D[i + 1][1]) * .70))
            perfil("asa%d" % l, b, e, [(-.02, 0)] + borda, .006, "roxo", 0); perfil("asag%d" % l, b, e, [(pt(*D[0])[0] - .02, pt(*D[0])[1] - .03), (pt(*D[0])[0] + .02, pt(*D[0])[1] - .03), (pt(*D[0])[0] + .03, pt(*D[0])[1] + .11)], .014, "ouro", .003)
        for i, (bn, z, r) in enumerate([("spine_02", .055, .122), ("spine_02", .0, .112), ("spine_01", .035, .114)]): p = H(bn) + V(0, -.012, z); tubo("cint%d" % i, bn, p - V(0, 0, .024), p + V(0, 0, .024), r * .94, r * 1.06, "ouro" if i == 1 else "noite", 12)
        caixa("bacia", "pelvis", pv, (0, .015, 0), (.115, .068, .155), "vermelho", .026); perfil("fivela", "pelvis", pv, [(.09, .085), (.150, .070), (.158, -.03), (.115, -.150), (.09, -.06)], .062, "ouro", .010); caixa("fivela_luz", "pelvis", pv, (.156, .025, 0), (.010, .022, .026), "cristal", .004)
        for l in (-1, 1):
            for i in range(3): perfil("saia%d_%d" % (l, i), "thigh_" + ("l" if l > 0 else "r"), pv, [(-.115 + i * .01, .055 - i * .060), (.115 - i * .01, .055 - i * .060), (.095 - i * .02, -.030 - i * .060), (.0, -.080 - i * .055), (-.095 + i * .02, -.030 - i * .060)], .026 - i * .006, "vermelho" if i % 2 == 0 else "ouro", .006, -l * .172)
    def cabeca(X):
        tubo("pescoco", "neck_01", H("neck_01") - V(0, 0, .05), T("neck_01"), .062, .056, "noite"); X.rosto(Cabeca("cab_", "head", hd, 1.0))
    def rosto(X, c):
        e = c.e; X.dragao(c.n + "d_", c.o, Eixo(e.p(-.015 * c.k, .030 * c.k), e.f - e.u * .10, e.u), .98 * c.k, "chifre_longo")
        c.pf("crista", [(.040, .130), (-.010, .240), (-.060, .160), (-.120, .270), (-.140, .120)], .014, "ouro", .004); c.par("gola", [(-.100, -.090), (-.060, .060), (-.190, .060), (-.150, .0), (-.220, -.040), (-.150, -.060), (-.180, -.130)], .012, "roxo", .003, .098)
    CARA = ("goelao", "beico", "fogo", "presa", "presb", "olho_p")
    def pata(X, n, a, b, ea, eb, alt, r):
        cano(n + "coxa", a, [ea.p(.0, .06), ea.p(-.01, -alt * .18), eb.o], [r * 1.2, r * 1.35, r * .75], "vermelho", 8); cano(n + "canela", b, [eb.p(0, .02), eb.p(-.02, -alt * .22), eb.p(0, -alt * .42)], [r * .8, r * .70, r * .85], "vermelho", 8); perfil(n + "esp", b, eb, [(-.02, .03), (-.02, -.06), (-.12, .04)], .012, "ouro", .003)
        for l in (-1, 0, 1): perfil(n + "garra%d" % l, b, eb, [(-.030, -alt * .38), (.060, -alt * .39), (.130, -alt * .48), (-.030, -alt * .48)], .012, "ouro", .003, l * .032)
    def gomo(X, n, b, e, comp, r0, r1, j): cano(n, b, [e.p(.01, 0), e.p(-comp * 1.02, 0)], [max(r0, .034) * 1.15, max(r1, .024) * 1.15], "vermelho", 8); perfil(n + "e", b, e, [(-comp * .2, r0 * .8), (-comp * .8, r0 * .8), (-comp * .9, r0 * .8 + .070)], .012, "ouro", .003)
    def leme(X, n, b, e, c): perfil(n, b, e, [(-c * .7, .025), (-c * 1.1, .100), (-c * 2.0, .0), (-c * 1.1, -.100), (-c * .7, -.025)], .020, "ouro", .006)
    def asa(X, n, b, e): raios(n, b, Eixo(e.p(-.02, .02), e.u - e.f * .5, e.f), [(40, .46), (12, .68), (-16, .64), (-44, .42)], "roxo", ("vermelho",), .026)
    def crista(X, n, b, e): [perfil(n + str(i), b, e, [(f + .05, .06), (f - .05, .06), (f - .08, .08 + h)], .014, "ouro", .003) for i, (f, h) in enumerate([(.42, .12), (.31, .15), (.20, .15), (.09, .12)])]
    def dorso(X, n, b, e): cano(n, b, [e.p(f, .0) for f in (-.22, -.10, .06, .20)], [.070, .092, .092, .074], "vermelho", 10); perfil(n + "_b", b, e, [(-.20, -.050), (.18, -.050), (.14, -.104), (-.14, -.104)], .056, "ouro", .012)
    def ave(X, b, e): cano("ext_cau_corpo", b, [e.p(f, u) for f, u in ((-.08, .0), (.06, .02), (.20, .03), (.34, .08))], [.080, .112, .104, .070], "vermelho", 10); perfil("ext_cau_ventre", b, e, [(-.06, -.06), (.24, -.05), (.20, -.105), (-.02, -.115)], .060, "ouro", .010); X.dragao("ext_cauh_", b, Eixo(e.p(.44, .12), e.f), .90, "coroa")
    def braco(X, s, l, o, c, m, eo, e, L, fe):
        ub, lb, hb = "upperarm_" + s, "lowerarm_" + s, "hand_" + s; bola("junta_o" + s, ub, o, .072, "aco"); tubo("braco" + s, ub, o.lerp(c, .12), c, .058, .052, "noite"); bola("cotovelo" + s, lb, c, .064, "aco")
        for i in range(3): perfil("ombreira%d%s" % (i, s), ub, eo, [(-.160 + i * .012, -.030 - i * .055), (-.130, .100 - i * .070), (.0, .130 - i * .065), (.130, .090 - i * .070), (.165 - i * .012, -.030 - i * .055), (.0, -.060 - i * .050)], .086 - i * .008, "vermelho" if i % 2 == 0 else "ouro", .016)
        for i, (f, h) in enumerate([(-.090, .110), (.0, .140), (.085, .100)]): cano("ombro_e%d%s" % (i, s), ub, [eo.p(f, .080, l * .02), eo.p(f - .030, .110 + h * .5, l * .05), eo.p(f - .080, .105 + h, l * .07)], [.030, .020, .003], "ouro", 6)
        cano("ante" + s, lb, [e.p(L * t, 0) for t in (.06, .35, .70, .98)], [.056, .074, .092, .100], "vermelho", 10); caixa("ante_v" + s, lb, e, (L * .56, -.070, 0), (L * .40, .026, .052), "ouro", .010)
        for i in range(3): perfil("espinho%d%s" % (i, s), lb, e, [(L * (.20 + i * .24), .055), (L * (.44 + i * .24), .070), (L * (.16 + i * .24), .145)], .013, "ouro", .003)
        if s == "r": bola("munheca", hb, m + e.f * .02, .070, "aco")
        X.dragao("fera_" + s + "_", hb, fe, 1.12 if s == "r" else 1.08, X.FERAS[0 if s == "r" else 1][0])
    def perna(X, s, l, q, j, t, e, ec, L, pe):
        tb, cb, fb = "thigh_" + s, "calf_" + s, "foot_" + s; C = (j - q).length; bola("quadril" + s, tb, q, .080, "aco"); cano("coxa" + s, tb, [e.p(C * k, .008) for k in (.05, .35, .70, .98)], [.078, .104, .088, .062], "vermelho", 10); bola("joelho" + s, cb, j, .070, "aco")
        for i in range(3): caixa("ventre%d%s" % (i, s), cb, ec, (L * (.34 + i * .20), .082 + i * .008, 0), (.032, .018, .056), "ouro", .008)
        cano("canela" + s, cb, [ec.p(L * k, 0) for k in (.08, .40, .75, .98)], [.066, .086, .100, .094], "vermelho", 10); perfil("joelheira" + s, cb, ec, [(-.120, .120), (-.060, .050), (.090, .070), (.070, .120), (-.020, .135)], .050, "ouro", .010)
        for i in range(2): perfil("espora%d%s" % (i, s), cb, ec, [(L * (.24 + i * .30), -.070), (L * (.50 + i * .30), -.080), (L * (.18 + i * .30), -.185)], .014, "ouro", .003)
        B["CHAO"] = True; X.dragao("fera_p" + s + "_", fb, pe, 1.08, X.FERAS[2 if s == "r" else 3][0]); B["CHAO"] = False
    def costas(X):
        for i in range(3):      # três pescoços de serpente
            e, l, c = fita(i); cano("cst_fita%d" % i, "spine_01", [e.p(f, u, l) for f, u in c], [.052 * (1 - .30 * k / 10) for k in range(11)], "vermelho")
            for j in range(1, 10, 2): f, u = c[j]; perfil("cst_fita%d_e%d" % (i, j), "spine_01", e, [(f - .040, u + .030), (f + .040, u + .030), (f - .010, u + .095)], .012, "ouro", .003, l)
            f, u = c[-1]; cb = Cabeca("cst_ponta%d_" % i, "spine_01", Eixo(e.p(f + .03, u, l), e.f, e.u), .62); cb.pf("cranio", [(-.100, -.050), (-.110, .050), (-.020, .096), (.080, .070), (.220, .050), (.240, .0), (.020, -.004)], .084, "vermelho", .014, 0, .6); cb.pf("queixo", [(-.080, -.040), (.020, -.044), (.200, -.060), (.180, -.095), (-.040, -.100)], .066, "ouro", .010, 0, .6)
            cb.furo("olho", .050, .044, .024, .086, "ambar"); cb.dente("d", .185, .0, .040, .055, .018); cb.par("chifre", [(-.060, .070), (.0, .088), (-.190, .180)], .014, "ouro", .003, .050)
    def espada(X):      # lâmina de fogo, ondulada
        b, e = "hand_r", B["ES"]; tubo("esp_cabo", b, e.p(-.05, 0), e.p(.12, 0), .022, .022, "aco", 8); perfil("esp_guarda", b, e, [(.06, -.120), (.120, -.060), (.170, 0), (.120, .060), (.06, .120), (.100, 0)], .028, "ouro", .006)
        on = [(.14 + .70 * k / 14, .052 * (1 - k * .022) + .016 * math.sin(k * 1.6)) for k in range(15)]; perfil("esp_fio", b, e, [(f, -h) for f, h in on] + [(.98, 0)] + [(f, h * 1.0 + .012 * math.cos(i * 1.6)) for i, (f, h) in enumerate(on)][::-1], .006, "energia", .002)
        perfil("esp_nucleo", b, e, [(.13, -.026), (.80, -.014), (.88, 0), (.80, .014), (.13, .026)], .013, "noite", .003)


FORMAS = {"fossil": Fossil(), "enxame": Enxame(), "mare": Mare(), "hidra": Hidra()}
