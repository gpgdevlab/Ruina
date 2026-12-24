"""TISNE, a mancha viva do sol: corpo todo escuro, sem roupa nem raio pintado. Só o olho em fenda e a coroa (o contorno) são acesos.
O cabelo é a mesma tinta das manchas que ele atira: bolas fundidas na raiz que se partem em pingos na ponta e ondulam sozinhas.
uso: python tisne.py <tisne.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gigantes import *
ent, sai = sys.argv[1:3]; rg = np.random.default_rng(5); prepara("tisne", ent, 1.16, {"upperarm": .94, "lowerarm": .92, "thigh": .95, "calf": .94})
man = mat("mancha", (.035, .028, .06)); tin = mat("bruma", (.09, .06, .16)); sol = mat("sol", (1., .72, .18), 4.); D["Corpo"].data.materials.clear(); D["Corpo"].data.materials.append(man)
# rosto liso, de máscara: testa, nariz e o olho aceso
alisa("Corpo", lambda P: (P[:, 2] > 1.625) & (P[:, 2] < 1.80) & (P[:, 1] < -.02), 60); alisa("Corpo", lambda P: (P[:, 2] > 1.69) & (P[:, 2] < 1.79) & (np.abs(P[:, 0]) > .066), 60); apoia()
fenda_olho((sol, man), t=(8, 54), alto=.0135, sobe=.016, fundo=False)
for l in "lr":      # punho fechado, de nós marcados
    pc, la, fr, pa = pega(l, 1.16, (62, 154, 220)); do = -pa; pega(l, 1.16, (10, 38, 62), so_em=["victory"])      # só na comemoração a mão abre: punho erguido vira outra coisa
    for f in ("index", "middle", "ring", "pinky"): b = f + "_01_" + l; peca("no_%s%s" % (f, l), bola(h(b) + do * .006, (.0120, .0120, .0125), 8, 6, (la, un(t(b) - h(b)), do)), man, {"hand_" + l: .5, b: .5}, True)
# ---------------------------------------------------------------- tinta viva
def tinta(a, d, e, r, onda=.10, fase=0., pingos=2):
    """língua de mancha: corpo único cheio de calombos que se parte em pingos na ponta. Cada pingo segue um ponto só do fio, por isso continua redondo quando ele chicoteia"""
    L = np.linalg.norm(e - a); u = np.linspace(0, 1, 15)[:, None]; l = un(np.cross(un(e - a), X_)); p = cubica(a - d * .014, a + d * L * .22, a * .42 + e * .58 + d * L * .16, e, 15) + l * L * onda * np.sin(u * 5.0 + fase) * u; em_ = lambda q: V(*[I(q, u[:, 0], p[:, k]) for k in range(3)])
    fim = .64; qs = np.linspace(0, fim, 19); x = qs / fim; R = r * I(x, [0, .15, .55, .85, 1], [.90, 1.08, .86, .50, .16]) * (1 + .16 * np.sin(x * 13 + fase) * np.minimum(1, x * 4)); P, F = tubo([em_(q) for q in qs], [1.], 11, .92); c = np.repeat([em_(q) for q in qs], 11, 0); P = c + (P - c) * np.repeat(R, 11)[:, None]
    VV, FF, uu = list(P), list(F), list(np.repeat(qs, 11))
    for q, k in zip((.79, 1.), (.44, .32)[:pingos]): w = max(.028, r * k); P, F = bola(em_(q), (w, w, w), 10, 7); m = len(VV); VV += list(P); FF += [tuple(i + m for i in f) for f in F]; uu += [q] * len(P)
    return dict(p=p, V=np.array(VV), F=FF, u=uu)
VIVA = dict(vento=.85, peso=.9, cai=.7)
H = []      # cabelo: sobe da testa e escorre para trás, como a mancha que ele atira
for lx, L in ((0., ((0, 44, 70, .270, .062), (0, 72, 50, .400, .078), (180, 72, 30, .500, .084), (180, 38, 10, .450, .074))), (.50, ((44, 46, 48, .320, .060), (110, 50, 24, .430, .072), (150, 24, 0, .350, .060)))):
    for s in (1, -1) if lx else (1,):
        for k, (az, el, g_, C_, r) in enumerate(L):
            a, d = cranio(s * az, el, 0.); f = math.radians(g_ + rg.uniform(-5, 5)); H.append(tinta(a, d, CR + un(V(s * lx, math.cos(f), math.sin(f))) * C_ * rg.uniform(.94, 1.10), r, .045, k * 1.7 + s * .8 + lx * 3))
fios("cabelo", H, tin, prende=(1, .36, .22, .150, .110), bola_=CRANIO, onda=.050, **VIVA)
LT = lambda az: I(abs(az), [0, 40, 70, 95, 130, 180], [27, 25, 14, 10, -4, -16]) + 4 * math.sin(math.radians(az) * 7)      # a tinta escorre na testa: borda ondulada
peca("cabelo_b", fora_de(np.array([[cranio(az, max(el, LT(az)), .016 if el > LT(az) + 6 else .002)[0] for az in range(-180, 181, 10)] for el in (90, 74, 58, 44, 32, 20, 8, -6, -18)]), CR, .006), tin, "head", True)
def mancha(nome, osso, L, onda=.030, tam=1.):
    """tam: encolhe a língua inteira em volta da raiz. A do cotovelo, no tamanho cheio, tinha a grossura e o comprimento de um antebraço: nos golpes parecia que o braço se dividia em dois"""
    pe = lambda f, a: dict(f, p=a + (f["p"] - a) * tam, V=a + (f["V"] - a) * tam)
    fios(nome, [pe(tinta(a, un(d), a + un(V(d[0], 1., alto)) * c, r, .12, k * 2.1), a) for k, (a, d, c, r, alto) in enumerate(L)], man, osso=osso, linhas=4, prende=(1, .16, .070, .040), onda=onda, **VIVA)
mancha("man_costas", "spine_03", [(tronco(g_, z, -.014), V(x, .75, .62), c, r, .5) for g_, z, x, c, r in ((112, 1.470, -.30, .37, .064), (70, 1.470, .30, .33, .060))])
for l, s in (("l", 1), ("r", -1)): mancha("man_a" + l, "lowerarm_" + l, [(h("lowerarm_" + l) + V(0, .015, 0), V(s * .20, .85, .30), .275, .050, .30)], .022, .60); mancha("man_c" + l, "calf_" + l, [(no("calf_" + l, .24, 178, .030), V(s * .12, .90, .35), .265, .050, .35)], .022, .72)
M.cfg.update({"raios": {"quadril": (.135, .135), "barriga": (.135, .150), "peito": (.165, .115), "thigh_": (.110, .085), "calf_": (.080, .062), "foot_": (.062, .052), "upperarm_": (.070, .060), "lowerarm_": (.062, .052)},
    "vento": {"idle": [0, 1.2, .5], "intro": [0, 1.6, .5], "victory": [0, 1.6, .6], "jump_planar": [0, 1.0, 3.0], "eclipse": [0, [.6, -1.0, -1.6, 2.6, 1.2], [.4, .8, 1.2, 2.0, .4]], "crouch": [0, 1.1, .5]}}); salva(sai)
