"""THOR refeito pela referência que o dono do jogo escolheu: cabelo e barba ruivos ao vento, manto de pele com broche, capa de couro
cru rasgada, túnica preta de barra vermelha, cinturão com fivela dourada, saiote de tiras e martelo de ferro com ouro.
O que estava errado: íris fora do olho, trança solta no ar, capa feito tábua e armadura de escamas que não era dele.
uso: python thor.py <thor.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import *
ent, sai = sys.argv[1:3]; abre(ent, "thor"); rg = np.random.default_rng(3)
tira("cabelo_b", "mecha", "lado", "tranca", "bigode", "ponta", "argola", "fio", "olho", "iris", "cilio", "sobrancelha", "saia", "cinto", "no", "pendao", "bracel", "luva", "runa", "dorso", "bocal", "tira", "manto", "gola", "chifre", "broche", "cabo", "cabeca_m", "veios", "escamas", *["barba%d" % i for i in range(15)])
MAG = {"upperarm": .88, "lowerarm": .70, "spine_03": .94, "spine_02": .90, "spine_01": .91, "pelvis": .92, "thigh": .92, "calf": .92, "clavicle": .96}
for n in ("Corpo", "tunica_c", "botal", "botar"): afina(n, MAG)
pele = mat("pele", (.80, .54, .42)); cab = mat("cabelo", (.70, .18, .05)); bar = mat("barba", (.55, .12, .04)); pelo = mat("pelo", (.24, .16, .09)); pele_ = mat("pelo_e", (.10, .06, .04)); ponta = mat("pelo_c", (.45, .32, .18)); capa = mat("capa", (.30, .20, .11)); forro = mat("forro", (.16, .10, .06))
tun = mat("tunica", (.03, .03, .04)); ver = mat("barra", (.45, .05, .03)); cou = mat("couro", (.20, .11, .06)); cor = mat("correia", (.32, .18, .09)); our = mat("ouro", (.85, .60, .20)); bro = mat("bronze", (.42, .27, .11)); fer = mat("ferro", (.12, .13, .16))
cal = mat("calca", (.58, .52, .42)); bot = mat("bota", (.16, .09, .06)); luz = mat("raio", (.35, .75, 1.), 3.); esc = mat("escuro", (.05, .02, .02)); bra = mat("olho", (.95, .95, .95)); iri = mat("iris", (.10, .40, .80)); sbr = mat("sobrancelha", (.45, .10, .03))
mao = ("hand", "inde", "midd", "ring", "pink", "thum"); pinta("Corpo", [pele, cal, cou, tun], lambda c, d: 0 if d in ("head", "neck_01") or d[:8] in ("upperarm", "lowerarm") or d[-4:-2] in ("01", "02", "03") and d[:4] in mao else 2 if d[:4] in mao else 1 if d[:5] in ("thigh", "calf_", "foot_", "ball_") else 3)
for n in ("botal", "botar"): D[n].data.materials[0] = bot
D["barba"].data.materials[0] = bar; D["tunica_c"].data.materials[0] = tun
for n in ("botal", "botar"): alisa(n, lambda P: (P[:, 1] < -.095) & (P[:, 2] < .10), 60); alisa(n, lambda P: P[:, 2] < .40, 6)
for n, l in (("botal", "l"), ("botar", "r")):
    P = pts(n); b0 = h("ball_" + l) * [1, 1, 0]; f_ = un((t("ball_" + l) - h("foot_" + l)) * [1, 1, 0]); k = suave(-.03, .03, (P - b0) @ f_)[:, None] * (P[:, 2:] < .12); P += (b0 + f_ * .010 + V(0, 0, .036) - P) * .34 * k; D[n].data.vertices.foreach_set("co", P.astype(np.float32).ravel())
for n in ("cabeca", "barba", "tunica_c", "Corpo"): D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons))
# ---------------------------------------------------------------- rosto: testa pesada, olho estreito e claro lá no fundo
R = Rosto("cabeca", eixo_y=-.070, z_olho=1.7425); am = lambda u: math.sin(math.pi * min(1, max(0, u)) ** .8) ** .7
R.remendo("olho_", 11, 46, lambda u: .0085 * am(u) + .002 * u, lambda u: -.0105 * am(u) + .002 * u, .0022, bra)
R.remendo("iris_", 18, 34, lambda u: .0082, lambda u: -.0098 * math.sin(math.pi * (.18 + .64 * u)) ** .5, .0040, iri, 7)
R.remendo("cilio_", 9, 52, lambda u: .0125 * am(.15 + .75 * u) + .002 * u, lambda u: .0072 * am(.15 + .75 * u) + .002 * u, .0056, esc)
R.remendo("sobrancelha_", 4, 60, lambda u: I(u, [0, .25, .65, 1], [.0250, .0330, .0400, .0300]), lambda u: I(u, [0, .25, .65, 1], [.0070, .0125, .0205, .0225]), .0125, sbr, 11)
# ---------------------------------------------------------------- cabelo: labaredas puxadas para trás pelo vento
CR = V(0, -.070, 1.765); B_ = bvh("cabeca")
def couro_cab(az, el):
    a, e = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); q = B_.ray_cast(Vector(CR + d * .4), Vector(-d)); return np.array(q[0]), d
P = [couro_cab(az, el) for el in (18, 30, 42, 54, 66, 78, 90) for az in range(0, 360, 12)]; G = []
for el in (90, 76, 62, 50, 40, 28, 14, 0, -12):
    ln = []
    for az in range(-180, 181, 12):
        lim = I(abs(az), [0, 25, 45, 60, 72, 84, 100, 180], [35, 45, 43, 30, 2, -14, -6, -14]); p, d = couro_cab(az, max(el, lim)); ln.append(p + d * (.014 if el > lim else -.004))
    G.append(ln)
peca("cabelo_b", placa(np.array(G), .006), cab, "head", True); H = []
def chama(th, lx, C, r):
    """labareda: nasce mais à frente e aponta para th (graus acima da linha para trás). Em leque, para cada ponta aparecer sozinha na silhueta"""
    th += rg.uniform(-4, 4); C *= rg.uniform(.92, 1.10); w = lambda g_, k: V(lx * k, math.cos(math.radians(g_)), math.sin(math.radians(g_))); d = un(w(min(th + 52, 138), 1)); q = B_.ray_cast(Vector(CR + d * .4), Vector(-d)); a = np.array(q[0])
    H.append((cubica(a - d * .004, a + d * .060, CR + w(th + 24, .62) * C * .84, CR + w(th, .45) * C, 10), [r * .6, r, r * .88, r * .45, .0020], 7, .72, None))
for lx, A in ((0, (70, 50, 30, 10, -10)), (.36, (61, 40, 20, 0, -20)), (-.36, (61, 40, 20, 0, -20)), (.80, (48, 24, 4, -16, -34)), (-.80, (50, 27, 5, -15, -34))):
    for th in A: chama(th, lx, I(th, [-34, 0, 70], [.180, .236, .284]), I(abs(lx), [0, .8], [.031, .025]))
for az, x, z in ((-16, -.030, -.044), (-30, -.030, -.040), (10, .014, -.036)):      # fios que caem na testa
    a, d = couro_cab(az, 46); H.append((cubica(a, a + d * .034 + V(x * .2, 0, .020), a + d * .040 + V(x * .7, 0, -.006), a + d * .010 + V(x, -.012, z), 8), [.012, .015, .010, .002], 6, .7, None))
CRANIO = (V(0, -.075, 1.755), .088); fios("cabelo", H, cab, prende=(1, .14, .050, .028, .020), bola_=CRANIO, vento=.6, solto=.6)
# barba cheia, em pontas, e bigode; nada de trança
H = []
for fila, (z, n, ab, c, r, fr) in enumerate(((1.706, 9, 92, .082, .024, .003), (1.684, 10, 84, .104, .027, .010), (1.664, 8, 62, .112, .028, .016))):
    for i in range(n):
        g_ = -ab + 2 * ab * (i + rg.uniform(-.25, .25)) / (n - 1); zz = z + .034 * (abs(g_) / 90) ** 2; a = R.cola(g_, zz, .0); f = math.radians(g_); d = V(math.sin(f), -math.cos(f), 0); k = (1 - .38 * abs(g_) / 90) * rg.uniform(.80, 1.18); lad = rg.uniform(-.010, .010)
        H.append((cubica(a + V(0, 0, .010), a + d * (fr + .006) + V(0, 0, -.020 * k), a + d * (fr + .004) + V(lad * .4, 0, -c * .62 * k), a + d * (fr * .2 + .006) + V(-.30 * a[0] + lad, 0, -c * k), 9), [r * .30, r * .80, r, r * .70, .0025], 6, .62, np.cross(d, V(0, 0, 1))))
fios("barba_f", H, bar, linhas=4, prende=(1, .30, .070, .035), vento=.45); H = []
for s in (1, -1): H.append(tubo(cubica(R.cola(s * 1, 1.697, .007), R.cola(s * 12, 1.700, .015), R.cola(s * 26, 1.690, .015), R.cola(s * 36, 1.660, .015), 8), [.007, .012, .010, .003], 6, .9))
peca("bigode_p", H, bar, "head", True)
# ---------------------------------------------------------------- túnica: manga curta e barra vermelha
for s, l in ((1, "l"), (-1, "r")):
    a, c = h("upperarm_" + l), t("upperarm_" + l); L = np.linalg.norm(c - a); d = (c - a) / L; no = lambda P, a=a, d=d: (P - a) @ d
    casca("manga" + l, "Corpo", lambda P, o: ((o == "upperarm_" + l) | (o == "clavicle_" + l)) & (no(P) > L * .20) & (no(P) < L * .56), .014, tun); casca("manga_b" + l, "Corpo", lambda P, o: (o == "upperarm_" + l) & (no(P) > L * .47) & (no(P) < L * .62), .021, ver)
T_ = bvh("Corpo", "tunica_c")
def tronco(g_, z, e, cy=-.03):
    f = math.radians(g_); d = V(math.cos(f), math.sin(f), 0); c = V(0, cy, z); q = T_.ray_cast(Vector(c + d * .29), Vector(-d)); p = np.array(q[0]) if q[0] else c + d * .15; return p + d * e
CIN = {"pelvis": .6, "spine_01": .4}; AN = np.linspace(-180, 180, 41)
cinta = lambda z0, z1, e, n=4: np.array([[tronco(g_, z, e) for g_ in AN] for z in np.linspace(z1, z0, n)])
peca("cinto", placa(cinta(1.000, 1.092, .020), .014), cou, CIN); peca("cinto_b", placa(cinta(1.086, 1.100, .026, 2), .012) + placa(cinta(.996, 1.010, .026, 2), .012), ver, CIN)
peca("tiracolo", [tubo([tronco(g_, z, .016) for g_, z in ((-150, 1.15), (-122, 1.21), (-90, 1.27), (-62, 1.33), (-40, 1.38))], [.017], 6, .5)], cor, pele_de("Corpo", mistura=({"spine_03": 1.}, .3)))
f0 = tronco(-90, 1.045, .030); X_, Z_ = V(1, 0, 0), V(0, 0, 1); q_ = lambda x, z, y=0.: f0 + V(x, -y + abs(x) * .35, z); vol = lambda s: tubo([q_(s * (.044 + r_ * math.cos(a)), .030 + r_ * math.sin(a), .012) for a, r_ in zip(np.linspace(-1.2, 7.2, 22), np.linspace(.040, .008, 22))], [.0095, .0095, .0060], 6)
peca("fivela", [bola(q_(0, -.004, .004), (.060, .016, .064), 12, 8), vol(1), vol(-1)] + [tubo([q_(x, .040, .016), q_(x * .8, -.030, .018), q_(x * .4, -.074, .012)], [.0085, .0085, .005], 6) for x in (-.034, 0, .034)] + [bola(q_(s * .098, -.004, -.004), (.015, .012, .017), 8, 6) for s in (1, -1)], our, CIN, True)
# ---------------------------------------------------------------- braçadeiras de bronze com aros de ouro; luva de couro com os dedos de fora
Z0 = V(0, 0, 1)
for s, l in ((1, "l"), (-1, "r")):
    a, c = h("lowerarm_" + l), t("lowerarm_" + l); L = c - a; n = np.linalg.norm(L); d = L / n; ref = np.cross(d, V(0, 0, 1))
    pt = [(*torno(a, d, [(.038, .054), (.042, .071), (.110, .070), (.190, .060), (n * .93, .055), (n * .945, .044)], 12, ref), 0)]
    for z, r, w in ((.046, .077, .012), (.118, .074, .006), (n * .87, .062, .012)): pt.append((*torno(a, d, [(z - w, r - .012), (z - w * .7, r), (z + w * .7, r), (z + w, r - .012)], 12, ref), 1))
    e1 = un(ref); e2 = np.cross(d, e1)
    for k in range(5): f = 2 * math.pi * k / 5; o = e1 * math.cos(f) + e2 * math.sin(f); pt += [(*bola(a + d * .083 + o * .068, (.017, .017, .010), 8, 6, (d, np.cross(o, d), o)), 1), (*tubo([a + d * x + o * r for x, r in ((.128, .070), (.160, .067), (n * .80, .061))], [.0050, .0075, .0050], 5), 1)]
    peca("bracadeira" + l, pt, [bro, our], "lowerarm_" + l)
    b0, b1 = h("ball_" + l), t("ball_" + l); f_ = un((b1 - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z0, f_); cp = b0 * [1, 1, 0] + f_ * .018 + V(0, 0, .040)
    peca("biqueira" + l, [(*bola(cp, (.053, .088, .043), 12, 8, (e_, f_, Z0)), 0), (*tubo([cp + f_ * x + V(0, 0, -.026) for x in (-.045, 0, .05, .088)], [.040, .048, .050, .030], 8, .34, e_), 1)], [bot, cou], "ball_" + l, True)
    a, c = h("calf_" + l), t("calf_" + l); L = c - a; n = np.linalg.norm(L); d = L / n; pe = V(0, .012, 0); Bt = bvh("bota" + l)
    peca("cano" + l, [(*torno(a + pe, d, [(.090, .066), (.094, .088), (.150, .086), (.160, .070)], 14), 0)] + [(*torno(a + pe * .6 + d * x, un(d + V(0, .12 * k, 0)), [(-.010, .060), (-.007, .074 - .008 * j), (.007, .074 - .008 * j), (.010, .060)], 14), 1) for j, (x, k) in enumerate(((.205, 1), (.262, -1), (.318, 1)))], [cor, cou], "calf_" + l)
for l in "lr":      # mão de quem martela: nós marcados, dorso de couro com costura e punho da luva
    a = h("hand_" + l); fr = un(t("middle_01_" + l) - a); la = un(h("index_01_" + l) - h("pinky_01_" + l)); la = un(la - fr * (la @ fr)); do = np.cross(fr, la); do = do * np.sign(((pts("Corpo")[[v.index for v in D["Corpo"].data.vertices if any(D["Corpo"].vertex_groups[g.group].name == "hand_" + l and g.weight > .8 for g in v.groups)]].mean(0) - h("middle_01_" + l)) @ do) or 1)
    for f in ("index", "middle", "ring", "pinky"): b = h(f + "_01_" + l); peca("no_%s_%s" % (f, l), [bola(b + do * s, (.0125, .0115, .0125), 8, 6, (la, do, fr)) for s in (.007,)], pele, {"hand_" + l: .5, f + "_01_" + l: .5}, True)
    peca("punho_" + l, torno(a, fr, [(-.030, .034), (-.026, .044), (.004, .043), (.008, .034)], 12, la), cor, "hand_" + l)
# ---------------------------------------------------------------- manto de pele nos ombros, fechado por um broche do lado da câmera
S_ = [0, .35, .7, 1.]; TB = {"x": [.100, .205, .325, .415], "yt": [.085, .125, .170, .200], "yf": [.095, .150, .222, .262], "zl": [1.640, 1.630, 1.560, 1.440], "zt": [1.655, 1.610, 1.510, 1.405], "zf": [1.590, 1.545, 1.470, 1.395]}
def ombro(g_, s):
    f = math.radians(g_); c, q = math.cos(f), math.sin(f); v = lambda k: I(s, S_, TB[k]); fb = "t" if q > 0 else "f"; return V(c * v("x"), -.020 + q * v("y" + fb), v("zl") * c * c + v("z" + fb) * q * q)
CO_ = bvh("Corpo", "tunica_c", "mangal", "mangar", "manga_bl", "manga_br")
def fora(p, e):
    for _ in range(3):
        q, n, _, dd = CO_.find_nearest(Vector(p)); q, n = np.array(q), np.array(n); s = (p - q) @ n
        if s >= e or dd > .12: break
        p = q + n * e
    return p
GM = np.array([[fora(ombro(g_, s), .034) for g_ in np.linspace(-180, 180, 49)] for s in np.linspace(0, 1, 11)])
for _ in range(4): Q = GM.copy(); Q[1:-1, 1:-1] = (GM[:-2, 1:-1] + GM[2:, 1:-1] + GM[1:-1, :-2] + GM[1:-1, 2:]) / 4; Q[1:-1, 0] = Q[1:-1, -1] = (GM[:-2, 0] + GM[2:, 0] + GM[1:-1, 1] + GM[1:-1, -2]) / 4; GM = Q
GM[1:] = np.array([[fora(p, .030) for p in l] for l in GM[1:]]); peca("nuca", placa(np.array([GM[0], GM[0] * [.55, .62, 1] + V(0, -.010, -.004)]), .008), pele_, {"spine_03": .5, "neck_01": .5})
P0 = pele_de("Corpo", n=24, mistura=({"spine_03": 1.}, .06))
def PM(p):      # atrás o manto fica nas costas: sem isso ele virava um chifre quando o braço ia para trás
    w = dict(P0(p)); k = .72 * float(suave(-.04, .10, p[1]))
    for l in "lr": x = w.get("upperarm_" + l, 0) * k; w["upperarm_" + l] = w.get("upperarm_" + l, 0) - x; w["spine_03"] = w.get("spine_03", 0) + x * .5; w["clavicle_" + l] = w.get("clavicle_" + l, 0) + x * .5
    return w
peca("manto", placa(GM, .012, 0), pele_, PM, True); NM = normais(GM, False); NM *= np.sign((NM * (GM - GM.mean((0, 1)))).sum()); H = []
for s, n, c, r, k in ((1.0, 40, .100, .027, 0), (.80, 36, .105, .028, 0), (.58, 31, .100, .027, 1), (.36, 25, .088, .025, 0), (.14, 19, .070, .022, 1)):
    for i in range(n):
        u = ((i + rg.uniform(.2, .8)) / n) * 48; q = s * 10; a, b = int(q) if q < 10 else 9, int(u); p = GM[a, b] * (1 - q + a) + GM[a + 1, b] * (q - a) if a < 10 else GM[10, b]; nn = NM[min(10, int(round(q))), b]; ds = un(GM[min(10, a + 1), b] - GM[max(0, a - 1), b]); ds = un(ds + V(0, .18, -.25)); m = rg.uniform(.82, 1.22)
        H.append((*tubo([p - ds * .020 + nn * .002, p + ds * c * .25 * m + nn * .020, p + ds * c * .65 * m + nn * .024, p + ds * c * m + nn * rg.uniform(.004, .022)], [r * .7, r, r * .75, .003], 5, .62), (k + (rg.random() < .30)) % 2))
for i in range(70):      # reforço em cima dos ombros, onde a pele esticava lisa
    a, b = int(rg.integers(3, 9)), int((rg.choice([0, 24]) + rg.integers(-6, 7)) % 48); p, nn = GM[a, b], NM[a, b]; ds = un(un(GM[a + 1, b] - GM[a - 1, b]) + V(0, .18, -.25)); c = rg.uniform(.075, .105); r = .026
    H.append((*tubo([p - ds * .02 + nn * .004, p + ds * c * .25 + nn * .024, p + ds * c * .65 + nn * .026, p + ds * c + nn * .012], [r * .7, r, r * .75, .003], 5, .62), int(rg.random() < .4)))
peca("manto_p", H, [pelo, ponta], PM, True)
pb = ombro(249, .72); nb = un(pb - V(0, -.02, 1.42)); pb = fora(pb, .02) + nb * .040; e1 = un(np.cross(nb, Z_)); e2 = np.cross(nb, e1)
peca("broche", [(*torno(pb, nb, [(-.030, .040), (.004, .045), (.010, .040), (.010, .028), (.004, .026)], 14), 0), (*tubo([pb + nb * .010 - e1 * .034, pb + nb * .010 + e1 * .034], [.007], 6), 0), (*tubo([pb + nb * .010 - e2 * .034, pb + nb * .010 + e2 * .034], [.007], 6), 0), (*bola(pb + nb * .012, (.012, .012, .012), 8, 6), 0)], our, {"spine_03": 1.}, True)
# ---------------------------------------------------------------- panos: capa de couro cru, saiote de tiras e avental comprido
OMB = lambda p: {"spine_03": .72, "clavicle_l": .28 * float(suave(-.12, .12, p[0])), "clavicle_r": .28 * float(1 - suave(-.12, .12, p[0]))}
NL, NC = 13, 15; G = [[elipse(g_, 1.475 - 1.035 * q, I(q, [0, .25, 1], [.268, .345, .45]) * (1 + .05 * q * math.sin(math.radians(g_) * 9)), I(q, [0, .25, 1], [.165, .215, .36]) * (1 + .09 * q * math.sin(math.radians(g_) * 9)), -.010) for g_ in np.linspace(18, 162, NC)] for q in np.linspace(0, 1, NL)]
pano("capa", G, "spine_03", OMB, [1, 1, .10, .015] + [0] * 9, folga=.030, vento=1.0, bate=("tronco", "pernas", "bracos"), peso=2.0, dobra=.10, dentro=.30, inercia=.16)
us = np.linspace(0, NC - 1, 71); fim = 1 - .035 * np.abs(np.sin(us * 1.9)) - .02 * np.abs(np.sin(us * 5.3 + 1))
for c, w, f in zip(np.linspace(.5, 13.6, 10) + rg.uniform(-.4, .4, 10), rg.uniform(.35, .75, 10), rg.uniform(.05, .20, 10)): fim -= f * np.clip(1 - np.abs(us - c) / w, 0, 1)
v = np.linspace(0, 1, 46)[:, None]; risco = lambda u, q: 1 if math.sin(u * 5.1 + 1.3 * math.sin(q * .9)) > .80 and math.sin(q * 1.7 + u * 2.3) > -.35 else 0
veste("capa", "capa", np.tile(us, (46, 1)), v * fim * (NL - 1), .012, [capa, pele_, forro], 0, 2, 0, pinta_=risco)
H = []
CX = lambda q: I(q, [0, 1], [.232, .315]); CYr = lambda q: I(q, [0, 1], [.185, .275]); NC2, NL2 = 24, 6
G = [[elipse(-90 + 360 * i / NC2, 1.030 - .340 * q, CX(q) * (1 + .05 * q * math.sin(i * math.pi / 2)), CYr(q) * (1 + .05 * q * math.sin(i * math.pi / 2)), -.030) for i in range(NC2 + 1)] for q in np.linspace(0, 1, NL2)]      # aberta na frente (o avental cobre): tubo fechado o joelho alto furava
def coxas(topo, base_, forca):
    def f(p): k = float(1 - suave(base_, topo, p[2])) * forca; s = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
    return f
pano("saia", G, "pelvis", coxas(1.03, .84, .92), [1, .30, .06, .03, .02, .02], folga=.030, vento=.55, bate=("tronco", "pernas"), peso=1.8, dobra=.30, dentro=2.)
veste("saia", "saia", np.tile(np.linspace(0, NC2, 65), (15, 1)), np.tile(np.linspace(0, NL2 - 1, 15)[:, None], (1, 65)), .009, [tun, ver], 0, 0, 1, desloca=-.010, pinta_=lambda u, q: 1 if q > 4.35 else 0)
n = 13
for i in range(n):
    c = (i + .5) * NC2 / n; w = NC2 / n * .43; cp = 3.35 + .55 * (i % 2); qs = np.linspace(0, cp, 9); lg = I(qs, [0, cp - .6, cp], [w, w * 1.05, w * .55])
    veste("saia", "tira_%d" % i, c + lg[:, None] * np.linspace(-1, 1, 5), np.tile(qs[:, None], (1, 5)), .012, [cor, cou, our], i % 3 == 1, 1, 1, desloca=.012, pinta_=lambda u, q, i=i, cp=cp: 2 if cp - .95 < q < cp - .45 else int(i % 3 == 1))
G = [[tronco(-90 + g_ * (1 + .12 * q), 1.020, .040) * V(1, 1, 0) + V(0, -.030 * q, 1.020 - .530 * q) for g_ in np.linspace(-52, 14, 5)] for q in np.linspace(0, 1, 9)]
pano("avental", G, "pelvis", coxas(1.03, .80, .85), [1, .22, .04, .01, 0, 0, 0, 0, 0], folga=.044, vento=.8, bate=("tronco", "pernas"), peso=1.6, dobra=.16, dentro=.45)
us = np.linspace(0, 4, 19); fim = 1 - .10 * np.abs(us - 1.6) / 2.4 - .03 * np.abs(np.sin(us * 4.1)); veste("avental", "avental", np.tile(us, (24, 1)), np.linspace(0, 1, 24)[:, None] * fim * 8, .012, [cor, cou], 0, 1, 1, pinta_=lambda u, q: 1 if u < .30 or u > 3.70 else 0)
M.cfg.update({"solta_do_braco": ["saia", "avental"], "solta_da_mao": ["capa"], "raios": {"quadril": (.175, .175), "barriga": (.165, .175), "peito": (.185, .130), "thigh_": (.158, .104), "calf_": (.098, .090), "foot_": (.078, .062), "upperarm_": (.088, .080), "lowerarm_": (.090, .078)},
    "vento": {"crava": [0, 1.4, [-3, -2, 3, 2, 0]], "ergue": [0, 1.4, 1.2], "agarra": [0, [1, 3, 1.5], 0], "special": [0, [1, 2.6, 1.6], 0], "victory": [0, 2.3, .3], "intro": [0, 2.3, .3], "idle": [0, 1.35, .1]}})
# ---------------------------------------------------------------- martelo: ferro escuro, tampas e volutas de ouro, cabo curto trançado
M.cfg.setdefault("escala", {})["hand_l"] = 1.26; pc, up, hd, _ = pega("r", 1.26); up0 = up; h0 = h("hand_r"); a0 = un(t("middle_01_r") - h0); velho = un(V(0, 0, 1) - a0 * a0[2])
print("cabo girou %.0f graus em relação ao antigo" % math.degrees(math.acos(min(1, up @ velho)))); up = un(up * .8 + velho * .2); hd = un(hd - up * (hd @ up)); la = np.cross(hd, up); c0 = pc + solta("mart", "r"); Q = lambda x, y, z: c0 + hd * x + la * y + up * z; hz = .235; cc = Q(0, 0, hz)
pt = [(*torno(cc, hd, [(-.104, .050), (-.100, .066), (-.050, .071), (0, .073), (.050, .071), (.100, .066), (.104, .050)], 8, up), 0)]
for s in (1, -1): pt += [(*torno(cc, hd * s, [(.092, .060), (.096, .080), (.122, .083), (.128, .076), (.146, .070), (.152, .052)], 8, up), 1), (*torno(cc, hd * s, [(.150, .050), (.160, .038)], 8, up), 0)]
for s in (1, -1):      # volutas dos dois lados
    for k in (1, -1): pt.append((*tubo([cc + la * s * .070 + hd * (k * (.050 + r * math.cos(a))) + up * (r * math.sin(a)) for a, r in zip(np.linspace(0, 8, 20), np.linspace(.034, .007, 20))], [.0075, .0075, .005], 5), 1))
    pt.append((*bola(cc + la * s * .070, (.016, .010, .022), 8, 6, (hd, la, up)), 2))
pt += [(*torno(Q(0, 0, hz - .078), up, [(-.016, .020), (-.012, .031), (.008, .034), (.012, .022)], 10), 1), (*torno(Q(0, 0, hz + .068), up, [(0, .034), (.012, .030), (.022, .012)], 10), 1), (*tubo([Q(0, 0, -.115), Q(0, 0, hz - .07)], [.0185], 8), 3)]
pt += [(*torno(Q(0, 0, z), up, [(-.007, .015), (-.004, .0225), (.004, .0225), (.007, .015)], 8), 4) for z in np.arange(-.100, .150, .030)] + [(*bola(Q(0, 0, -.130), (.028, .028, .022), 10, 7), 1)]
mt = peca("martelo", pt, [fer, our, luz, cou, cor], "mart"); mt["centro"], mt["eixo"], mt["cima"] = list(cc), list(hd), list(up)      # usados pelo thor_martelo.py
fr_, la_, _ = eixos_mao("r"); ex_ = np.cross(la_, fr_)      # o pulso joga o martelo para a frente no golpe baixo e no aéreo (antes ele ficava escondido atrás da bota)
torce_em("hand_r", ex_, "crouch_kick", [0, 0, 0, 0, 18, 40, 54, 58, 50, 30, 12, 0]); torce_em("hand_r", ex_, "jump_punch", [0, 0, 0, 0, 0, -8, -22, -34, -44, -38])
osso_arma(cc + hd * .06, "mart")      # quem acerta é a cabeça do martelo
perfil(.012); salva(sai)
