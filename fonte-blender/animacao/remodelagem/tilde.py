"""TILDE, a calígrafa da feira de Aureon. Senhora que pintou placa a vida inteira: a tinta tomou os braços e hoje sai deles, corta e não volta.
Túnica de açafrão sem manga, saia aberta na frente por cima da calça larga, coque atravessado por um pincel. Luta de mãos vazias: a tinta
solta só existe nos golpes (scripts/esp_tilde.gd), no modelo ela é pintura na pele. Corpo da Sael, sem a roupa dela.
uso: python tilde.py <sael_sentinela.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
ent, sai = sys.argv[1:3]; ESC = 1.20; corpo("tilde", ent, ESC, {"thigh": 1.05, "upperarm": 1.04})
bpy.context.view_layer.objects.active = M.arm; M.arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
for b in list(M.arm.data.edit_bones):
    if b.name.startswith(("pano_", "arma", "faca", "pistola", "solto")): M.arm.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode="OBJECT")
pel = mat("pele", (.60, .36, .24)); som = mat("sombra", (.42, .20, .15)); rug = mat("ruga", (.36, .17, .13)); cab = mat("cabelo", (.90, .90, .95)); aca = mat("acafrao", (.90, .50, .12)); ace = mat("acafrao_e", (.55, .26, .10)); cre = mat("creme", (.93, .88, .78))
ard = mat("ardosia", (.30, .34, .42)); tin = mat("tinta", (.08, .08, .20)); cou = mat("couro", (.20, .13, .09)); sol = mat("sola", (.10, .08, .10)); lat = mat("latao", (.80, .60, .25)); esc = mat("escuro", (.05, .04, .05))
pinta("Corpo", [pel, ard, aca], lambda c, d: 0 if d in ("head", "neck_01") or d[:4] in MAO or d[:5] in ("upper", "lower") else 2 if c[2] > 1.04 else 1)
# o corpo de base é jovem: peito liso por baixo da túnica, bochecha funda, maçã do rosto saltada e a pele caindo no queixo
alisa("Corpo", lambda P: (P[:, 1] < -.07) & (P[:, 2] > 1.10) & (P[:, 2] < 1.385) & (np.abs(P[:, 0]) < .150), 700)
P_ = pts(D["Corpo"]); d_ = P_ - V(0, -.045, 0); g_ = np.degrees(np.abs(np.arctan2(P_[:, 0], -d_[:, 1]))); cara = lambda g, z, lg, lz: np.exp(-((g_ - g) / lg) ** 2 - ((P_[:, 2] - z) / lz) ** 2) * (P_[:, 2] > 1.44)
e_ = -.0085 * cara(46, 1.522, 15, .013) + .0030 * cara(42, 1.549, 13, .007) + .0036 * cara(34, 1.487, 12, .008) - .0035 * cara(64, 1.583, 10, .012); n_ = np.stack([d_[:, 0], d_[:, 1], 0 * e_], 1); n_ /= np.linalg.norm(n_, axis=1)[:, None] + 1e-9
D["Corpo"].data.vertices.foreach_set("co", (P_ + n_ * e_[:, None] + V(0, 0, -.003) * cara(34, 1.487, 12, .008)[:, None]).ravel()); D["Corpo"].data.update(); C.corpo = bvh("Corpo"); C.tr = so_tronco("Corpo"); C.R = Rosto("Corpo", eixo_y=-.045, z_olho=1.5705, tapa=.009)
rosto(mat("olho", (.95, .95, .96)), mat("iris", (.16, .20, .40)), esc, mat("sobrancelha", (.80, .80, .85)), som, mat("boca", (.50, .25, .22))); bota(cou, sol, lat); R = C.R
# idade: vincos do nariz à boca, canto da boca, olheira, pé de galinha, testa e pescoço. No jogo viram sombra; no retrato e no desenho contam a história
RUGA = [(((15, 1.534), (21, 1.522), (26, 1.507), (25, 1.494)), 3.4), (((19, 1.500), (22, 1.493), (22, 1.485)), 2.2), (((14, 1.5555), (24, 1.5495), (36, 1.5500), (44, 1.5555)), 2.4), (((55, 1.576), (64, 1.583), (71, 1.584)), 2.0), (((55, 1.570), (65, 1.570), (73, 1.566)), 2.2), (((54, 1.564), (62, 1.557), (68, 1.549)), 2.0),
        (((3, 1.618), (18, 1.621), (34, 1.617), (46, 1.610)), 2.2), (((4, 1.631), (18, 1.634), (32, 1.630)), 1.8), (((5, 1.592), (6, 1.601), (4, 1.607)), 1.8), (((38, 1.530), (44, 1.519), (46, 1.506)), 2.0)]
for s in (1, -1): peca("vinco%d" % s, [(*tubo([R.cola(s * a, z, .0002) for a, z in L], [.0006] + [w * .001] * (len(L) - 2) + [.0006], 5), 0) for L, w in RUGA], rug, "head", True)
# ---------------------------------------------------------------- túnica sem manga, trespasse e gola alta
casca("tunica", "Corpo", lambda P, o: np.isin(o.astype(str), ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "pelvis"]) & (P[:, 2] > .98) & (P[:, 2] < 1.42) & (np.abs(P[:, 0]) < .158), .018, aca, apara=14); C.tr = so_tronco("Corpo", "tunica"); PT = pele_de("Corpo"); BC = C.corpo
peca("trespasse", [(*x[:2], 0) for x in fora_de(np.array([[tronco(-92 + a + (z - 1.2) * 170, z, .011) for a in (-11, 0, 11)] for z in np.linspace(1.405, 1.05, 12)]), V(0, -.03, 1.2), .010)], cre, PT, True)
peca("gola", fora_de(np.array([[elipse(a, 1.410 + .032 * v, .080, .077, -.022) + V(0, 0, .016 * math.sin(math.radians(a))) for a in np.linspace(-82, 262, 33)] for v in np.linspace(1, 0, 4)]), V(0, -.018, 1.42), .012), cre, {"spine_03": .6, "neck_01": .4}, True)
# ---------------------------------------------------------------- calça larga de ardósia com barra creme
for l in "lr":
    G = []; N = 27; ANG = np.radians(np.linspace(0, 360, N))
    for osso, ss in (("thigh_" + l, np.linspace(.02, .98, 9)), ("calf_" + l, np.linspace(.10, .66, 7))):
        for s in ss:
            q = (s if osso[0] == "t" else 1 + s) / 1.66; e = .012 + .034 * math.sin(math.pi * min(1, q * 1.02) ** 1.5) ** .8; r = membro(BC, osso, s, s + .001, -180, 180, e, N, 2)[0][0]; c0 = r.mean(0); G.append(c0 + (r - c0) * (1 + (.012 + .022 * math.sin(math.pi * q)) * np.sin(ANG * 5 + .6 + 1.2 * q))[:, None])
    G = np.array(G); peca("calca" + l, fora_de(G, G.mean(1, keepdims=True), .008), ard, PT, True); anel_perna("barra" + l, "calf_" + l, .63, .76, .015, cre)
AN = np.linspace(-180, 180, 41); cinta_ = lambda z0, z1, e: np.array([[tronco(g_, z, e) for g_ in AN] for z in np.linspace(z1, z0, 4)]); CIN = {"pelvis": .5, "spine_01": .5}
for i, (z0, z1, e, m) in enumerate(((.975, 1.075, .026, ard), (1.008, 1.034, .038, cre))): peca("cinto%d" % i, fora_de(cinta_(z0, z1, e), V(0, -.03, 1.03), .013), m, CIN, True)
# ---------------------------------------------------------------- saia: dá a volta por trás e abre na frente, para a perna ficar livre. A barra foi pintada por ela: uma pincelada só, grossa, que falha no fim
def COX(p): k = float(suave(1.0, .62, p[2])) * .75; e = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * e, "thigh_r": k * (1 - e)}
NC, NL, comp, r0 = 15, 10, .60, .024; G = [[elipse(g_, 1.030 - comp * q, .140 + r0 + .13 * q, .128 + r0 + .13 * q, -.028) for g_ in np.linspace(-14, 240, NC)] for q in np.linspace(0, 1, NL)]
pano("saia", G, "pelvis", COX, [1, .60, .16, .05, .015, .005, 0, 0, 0, 0], folga=.014 + r0, vento=.6, bate=("tronco", "pernas"), peso=1.7, dobra=.11, dentro=.25, inercia=.20, macio=True)
us = np.linspace(0, NC - 1, NC * 9 + 1); xs = us / (NC - 1); pt_ = 1 - .16 * np.abs(2 * xs - 1) ** 2.2
def cor_saia(u, q):
    v = q / (NL - 1) / (1 - .16 * abs(2 * u / (NC - 1) - 1) ** 2.2); x = u / (NC - 1); meio = .70 + .05 * math.sin(x * 7.5); larg = .085 * min(1, (1 - x) * 5) * (.35 + .65 * min(1, x * 6))      # onde passa a pincelada e com que largura
    if v > .945: return 1
    return 2 if .04 < x < .93 and abs(v - meio) < larg and not (x < .34 and int(v * 90) % 4 == 0) else 0
veste("saia", "saia", np.tile(us, (100, 1)), np.linspace(0, 1, 100)[:, None] * pt_ * (NL - 1), .010, [aca, cre, tin, ace], 0, 3, 1, desloca=.003, pinta_=cor_saia)
# ---------------------------------------------------------------- cabelo branco puxado para um coque só, com o pincel atravessado e dois fios soltos
touca(cab, .010); RZ = (180, 40); penteado(cab, RZ, [-164, -150, -136, -122, -109, -97, -86, -75, -65, -55, -46, -37, -28, -19, -10, -2, 7, 16, 25, 34, 44, 54, 65, 77, 90, 104, 119, 135, 152, 170], r=(.007, .0135, .013, .010), alto=.005, e=.010)
q0, d = cranio(*RZ, .012); d = un(d + V(0, 0, .20)); e1 = un(np.cross(d, X_)); e2 = np.cross(d, e1); H = []; TM = tons(cab)
c0, R_, al = q0 + d * .006, .064, .066; H.append((*bola(c0 + d * al * .46, (R_ * .93, R_ * .93, al * .56), 12, 8, (e1, e2, d)), 0))      # o coque é mecha enrolada em volta de si, não uma bola
for k in range(5):
    f0 = k * 2 * math.pi / 5; H.append((*tubo([c0 + d * al * (.02 + .98 * u) + (e1 * math.cos(f0 + 3.4 * u) + e2 * math.sin(f0 + 3.4 * u)) * R_ * math.sin(math.pi * (.20 + .72 * u)) ** .6 for u in np.linspace(0, 1, 22)], [.013, .0195, .018, .008], 6), (0, 2, 0, 1, 0)[k]))
peca("coque", H, TM, "head", True)
b0 = q0 + d * .036; bx = un(V(-.62, .62, .50)); pq = lambda s: b0 + bx * s      # o pincel sobe para trás, do lado da câmera
peca("pincel", [(*tubo([pq(-.175), pq(-.02), pq(.098)], [.0050, .0085, .0095], 7), 0), (*tubo([pq(.094), pq(.124)], [.0125, .0135], 8), 1), (*tubo([pq(.120), pq(.142), pq(.168), pq(.196)], [.0150, .0215, .0165, .0020], 9), 2)], [cou, lat, tin], "head", True)
H = []
for az, el, fx, fz, r in ((-62, 20, -.016, -.135, .0095), (60, 20, .016, -.125, .0095), (-70, 10, -.010, -.090, .0070)): p, dd = cranio(az, el, .008); b = p + V(fx, .006, fz); H.append((cubica(p - dd * .006, p + dd * .022 + V(0, -.004, -.02), b + dd * .014 + V(0, 0, .040), b, 9), [r * .6, r, r * .8, .002], 5, .6, None))
fios("fio_t", H, cab, linhas=5, prende=(1, .30, .11, .07, .045), bola_=(CR + V(0, -.012, -.010), .090), vento=.45)
# ---------------------------------------------------------------- a tinta: pinceladas largas ao longo do braço, tortas, com as cerdas separadas no fim
def pincelada(nome, osso, s0, s1, g0, onda, larg, m, cerdas=4):
    """fita colada na pele que corre no comprimento do osso. larg: meia largura em graus; nos últimos 35% a tinta racha em cerdas de comprimentos diferentes"""
    a, b = h(osso), t(osso); L = [(-1, 1, 1.)]; n = 26; H = []; ce = lambda x: g0 + onda * math.sin(x * 2.9); w = lambda x: larg * (.30 + .70 * min(1, x * 5) ** .6) * (1 - .30 * x)
    for v0, v1, u0, u1 in [(-1, 1, 0, .66)] + [(-1 + 2 * k / cerdas + .07, -1 + 2 * (k + 1) / cerdas - .07, .64, (1., .84, .96, .78)[k % 4]) for k in range(cerdas)]:
        u = np.linspace(u0, u1, n if u0 == 0 else 9); G = np.array([[membro(BC, osso, s0 + (s1 - s0) * x, s0 + (s1 - s0) * x + .001, ce(x) + w(x) * v, ce(x) + w(x) * v + 1, .0055, 2, 2)[0][0, 0] for x in u] for v in np.linspace(v0, v1, 7 if u0 == 0 else 3)])
        H += [(*x[:2], 0) for x in fora_de(G, np.array([[a + (b - a) * (s0 + (s1 - s0) * x) for x in u]] * len(G)), .004)]
    peca(nome, H, m, PT if osso[0] == "u" else osso, True)
for l in "lr":      # duas por osso, uma de cada lado: qualquer giro do braço mostra uma
    for i, (osso, s0, s1, g0, on, la_) in enumerate((("upperarm_", .20, .84, 78, 24, 46), ("upperarm_", .26, .80, -104, -26, 42), ("lowerarm_", .20, .94, 84, -34, 50), ("lowerarm_", .24, .98, -96, 30, 44))): pincelada("tinta%d%s" % (i, l), osso + l, s0, s1, g0, on, la_, tin)
peca("rosto_t", [(*x[:2], 0) for x in fora_de(np.array([[R.cola(-46 + v * 17, 1.541 + v * .028 + u * .0095 * (1 - abs(v) * .6), .0035) for u in np.linspace(-1, 1, 3)] for v in np.linspace(-1, 1, 9)]), V(0, -.045, 1.54), .004)], tin, "head", True)
M.cfg.update({"raios": {"quadril": (.128, .126), "barriga": (.120, .126), "peito": (.132, .102), "thigh_": (.150, .140), "calf_": (.128, .105), "foot_": (.060, .050), "upperarm_": (.060, .055), "lowerarm_": (.058, .050)}, "solta_do_braco": ["saia"], "vento": {"intro": [0, 1.3, .3], "victory": [0, 1.0, .2], "idle": [0, .7, .1]}}); perfil(0); salva(sai)
