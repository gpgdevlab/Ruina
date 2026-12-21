"""OLLO, o dragão-azul: parceiro do Cássio. Lesma-do-mar pequena, corpo azul com faixa prateada e listra escura nas costas,
três pares de leques de 'dedos' com pontas escuras. Um osso por parte (animado em ollo2_anim.py). Frente = -y."""
import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
from varko_armas import ossos
k = Kit("ollo2", "iskra", "Body"); k.body.hide_render = True; k.pintar([k.mat("base", (.5, .5, .5))], lambda c, d: 0)
azu = k.mat("azul", (.20, .45, .85)); pra = k.mat("prata", (.70, .80, .92)); lis = k.mat("listra", (.04, .07, .22)); pon = k.mat("ponta", (.06, .10, .30)); esc = k.mat("escuro", (.02, .02, .05)); bri = k.mat("brilho", (1, 1, 1))
Z0 = .065; CAB, CAU = V(0, -.15, Z0 + .01), V(0, .20, Z0 - .01)
LEQ = [(-.105, .034, 1.15), (-.005, .040, 1.0), (.090, .032, .80)]        # (y da base, x da base, tamanho) de cada par
NOMES = ["o_corpo", "o_cab", "o_cauda"] + ["o_f%s%d" % (s, i) for s in "lr" for i in range(3)]
PIV = {"o_corpo": V(0, 0, Z0), "o_cab": CAB, "o_cauda": CAU}
for s, sx in (("l", 1), ("r", -1)):
    for i, (y, x, _) in enumerate(LEQ): PIV["o_f%s%d" % (s, i)] = V(sx * x, y, Z0 - .005)
ossos(k.arm, [(n, tuple(PIV[n]), tuple(PIV[n] + V(0, 0, .06)), None) for n in NOMES])
for n in NOMES: k.idx(n)
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
def pe_y(VV):
    W = np.zeros((len(VV), len(k.gn))); y = np.asarray(VV)[:, 1]; c = sm(-.06, -.15, y); t = sm(.10, .26, y)
    W[:, k.idx("o_cab")] = c; W[:, k.idx("o_cauda")] = t; W[:, k.idx("o_corpo")] = 1 - c - t; return W
def corpo(nome, geo, mats, idx=None):
    VV, FF = geo; return k.obj(nome, VV, FF, pe_y(VV), mats if isinstance(mats, list) else [mats], idx)
# corpo: gordinho no meio, cabeça arredondada, cauda fina
ys = np.linspace(.36, -.215, 30); R = np.interp(ys, [-.215, -.20, -.16, -.12, -.06, .02, .10, .18, .26, .36], [.014, .036, .040, .034, .040, .044, .036, .020, .010, .003])
zc = Z0 + .012 * np.cos((ys + .02) * 6) - .012 * sm(.12, .27, ys)
P_ = np.column_stack([np.zeros_like(ys), ys, zc]); VV, FF = tubo(P_, R, 16, .78, eixo=(0, 0, 1))
ang = np.tile(np.arange(16), 30) * 2 * math.pi / 16                     # anel começa em cima (eixo z): cima = faixa prateada, meio = listra
cima = np.cos(ang); yy = VV[:, 1]; lado_ = np.sin(ang)
idx = [(2 if (cima[list(f)].mean() > .62 and yy[list(f)].mean() > -.17) else 1 if cima[list(f)].mean() > .05 else 0) if len(f) == 4 else 0 for f in FF]
corpo("corpo", (VV, FF), [azu, pra, lis], idx)
corpo("listra", tubo(P_[2:29] + np.column_stack([np.zeros(27), np.zeros(27), R[2:29] * .78 + .001]), np.maximum(np.minimum(R[2:29] * .40, .016), .004), 6, .35, eixo=(1, 0, 0)), lis)
# rosto: dois olhos escuros com brilho, bem na frente da cabeça
for sx in (1, -1):
    e = V(sx * .022, -.192, Z0 + .026); corpo("olho%d" % sx, elips(e, (.014, .011, .015), None, 10, 7), esc); corpo("brilho%d" % sx, elips(e + V(sx * .004, -.008, .005), (.004, .003, .004), None, 6, 4), bri)
corpo("boca", tubo(curva(V(-.012, -.214, Z0 + .006), V(0, -.219, Z0 + .002), V(.012, -.214, Z0 + .006), 5), .0032, 5), esc)
# leques: dedos que saem do lado, abrem em leque e curvam a ponta para cima
for s, sx in (("l", 1), ("r", -1)):
    for i, (y0, x0, t) in enumerate(LEQ):
        b = V(sx * x0, y0, Z0 - .005); G = []; dbr = un(V(sx, (-.35, .10, .55)[i], .55)); c0 = b + dbr * .075 * t      # braço curto, depois a estrela de dedos
        G.append((*tubo(curva(b, b + dbr * .04 * t + V(0, 0, -.006), c0, 6), [.020 * t, .016 * t, .015 * t], 7), 0))
        G.append((*elips(c0, (.020 * t,) * 3, None, 8, 6), 0))
        ab = (V(0, -1, 0), V(sx, 0, 0), V(0, 1, 0))[i]; ab = un(ab * .55 + dbr * .45); nz = V(0, 0, 1); lado = un(np.cross(nz, ab))
        for j in range(9):
            a = math.radians(-82 + 20.5 * j); dd = un(ab * math.cos(a) + lado * math.sin(a) + nz * (.55 + .18 * math.cos(a)))
            L = (.115 + .035 * math.cos(a)) * t; tip = c0 + dd * L; meio = c0 + dd * L * .5 + un(np.cross(dd, nz)) * .012 * sx - nz * .010
            cv = curva(c0, meio, tip, 8); VV, FF = tubo(cv, [.0095 * t, .0085 * t, .0060 * t, .0018], 5)
            corte = 4 * 5; G.append((VV, [f for f in FF if min(f) < corte], 0)); G.append((VV, [f for f in FF if min(f) >= corte], 1))
        k.peca("leque_%s%d" % (s, i), G, [pra, pon], "o_f%s%d" % (s, i))
k.salvar(1.25)
