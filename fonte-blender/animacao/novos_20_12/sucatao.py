import sys; sys.path.insert(0, r"C:\home\claude\\v4\\novos")
from kit import *
# cabeça gigante de lobo feita de sucata (especial 1 do Varko): sai do chão e morde para a frente (-Y)
k = Kit("sucatao", "iskra", "Body"); rng = np.random.default_rng(21); k.body.hide_render = True
aco = k.mat("aco", (.45, .47, .5)); ferr = k.mat("ferrugem", (.55, .20, .06)); borr = k.mat("borracha", (.04, .04, .045)); osso = k.mat("osso", (.78, .70, .55)); olho = k.mat("brasa", (1, .16, .03), 4.0)
lona = k.mat("lona", (.28, .30, .14)); pano = k.mat("pano", (.55, .07, .05)); cinza = k.mat("cinza", (.42, .4, .45)); branco = k.mat("branco", (.85, .85, .85)); preto = k.mat("preto", (.04, .035, .05))
M = [aco, ferr, lona, cinza, borr, pano]
def rot(a): c, s = math.cos(a), math.sin(a); return (V(1, 0, 0), V(0, c, s), V(0, -s, c))
def entulho(p0, p1, w0, w1, n, tam, nome):
    """monte de chapas, caixas, canos e pneus ao longo de um eixo"""
    g = []
    for i in range(n):
        t = rng.uniform(0, 1); c = p0 + (p1 - p0) * t; w = w0 + (w1 - w0) * t; f = rng.uniform(0, 2 * math.pi); d, a, b = base3(p1 - p0)
        c = c + (a * math.cos(f) + b * math.sin(f)) * w * rng.uniform(.6, 1.0); q = tam * rng.uniform(.6, 1.35); e = base3(rng.normal(0, 1, 3)); tp = rng.random(); m = int(rng.choice([0, 0, 1, 1, 1, 2, 3, 3, 4, 5], 1)[0])
        if tp < .55: g.append((*caixa(c, V(1.0, .72, .28) * q, e), m))
        elif tp < .75: g.append((*tubo([c - e[0] * q * 1.5, c + e[0] * q * 1.5], q * .24, 7), m))
        elif tp < .90: g.append((*anel(c, e[0], q * .85, q * .30, 7, 14), 4))
        else: g.append((*elips(c, V(.55, .55, .55) * q, None, 7, 5), m))
    k.peca(nome, g, M, "Root")
entulho(V(0, .75, .05), V(0, .20, 1.05), .50, .34, 120, .13, "pescoco"); entulho(V(0, .55, .05), V(0, -.15, .10), .60, .50, 60, .12, "base")
H = V(0, -.05, 1.35); au = rot(math.radians(-16)); ad = rot(math.radians(30))
P = lambda y, z, x=0, e=au, o=H: o + e[0] * x + e[1] * y + e[2] * z
k.peca("cranio", [(*caixa(P(.12, .10), (.36, .38, .25), au), 0), (*caixa(P(-.20, .22), (.30, .20, .12), au), 1), (*caixa(P(.30, .26), (.26, .24, .10), au), 2)], M, "Root")
k.peca("focinho", [(*caixa(P(-.62, .08), (.23, .46, .14), au), 1), (*caixa(P(-.55, .22), (.12, .42, .045), au), 0), (*caixa(P(-1.06, .11), (.15, .07, .11), au), 4)], M, "Root")
k.peca("chapas", [(*caixa(P(y, z, sx * .245), (.016, .15, .085), rot(math.radians(r))), m) for sx in (1, -1) for y, z, r, m in ((-.34, .12, -8, 0), (-.62, .06, -22, 3), (-.86, .10, -12, 0), (.06, .22, 8, 1), (.22, -.05, 30, 3))], M, "Root")
k.peca("parafusos", [elips(P(y, z, sx * .268), (.018, .026, .026), None, 8, 6) for sx in (1, -1) for y, z in ((-.40, .16), (-.28, .08), (-.68, .10), (-.56, .03), (-.92, .13), (.0, .27))], borr, "Root")
J = H + V(0, .10, -.26); Q = lambda y, z, x=0: P(y, z, x, ad, J)
k.peca("mandibula", [(*caixa(Q(-.48, -.04), (.20, .52, .075), ad), 0), (*caixa(Q(-.30, -.13), (.15, .34, .06), ad), 1), (*caixa(Q(-.02, .02), (.27, .16, .17), ad), 3), (*anel(Q(-.02, .02, -.28), (1, 0, 0), .11, .035, 7, 16), 4)], M, "Root")
pr = [tubo([P(y, -.02, sx * .19), P(y - .03, -.02 - L, sx * .18)], [.062, .050, .004], 6) for sx in (1, -1) for y, L in ((-.98, .30), (-.80, .20), (-.64, .23), (-.48, .18), (-.32, .20))]
pr += [tubo([Q(y, .02, sx * .165), Q(y - .02, .02 + L, sx * .16)], [.056, .044, .004], 6) for sx in (1, -1) for y, L in ((-.94, .26), (-.76, .17), (-.58, .20), (-.40, .16))]
k.peca("presas", pr, osso, "Root"); k.peca("lingua", tubo(curva(Q(-.1, .10), Q(-.45, .20), Q(-.82, .08), 8), [.11, .12, .10, .04], 7, .35, eixo=(1, 0, 0)), pano, "Root")
for sx in (1, -1):      # olho = farol de caminhão
    c = P(-.10, .12, sx * .37); k.peca("aro%d" % sx, anel(c, (1, 0, 0), .115, .034, 7, 20), borr, "Root"); k.peca("farol%d" % sx, elips(c, (.035, .095, .095)), olho, "Root")
    k.peca("sobr%d" % sx, caixa(P(-.12, .25, sx * .36), (.06, .18, .035), rot(math.radians(6))), aco, "Root")
    k.peca("orelha%d" % sx, placa([P(.10, .30, sx * .16), P(.42, .30, sx * .30), P(.50, .78, sx * .34)], .05), ferr, "Root"); k.peca("orelhaB%d" % sx, placa([P(.18, .32, sx * .20), P(.36, .32, sx * .28), P(.44, .62, sx * .31)], .07), preto, "Root")
us = [rng.uniform(0, 1) for _ in range(46)]
k.peca("juba", mechas(rng, [P(.35 + .15 * u, .30 - .75 * abs(math.sin(i * 1.7)), .34 * math.cos(i * 2.3)) for i, u in enumerate(us)], [un(V(rng.normal(0, .5), 1.0, rng.uniform(-.1, .9))) for _ in us], .50, .085, V(0, .1, -.35), .28), [branco, preto], "Root")
k.salvar()
