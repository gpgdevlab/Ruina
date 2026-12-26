"""ASTER, o cartógrafo dos caminhos que não existem. A cabeça fica no centro de um astrolábio: máscara lisa e anéis de latão que giram sozinhos.
Túnica de marfim sem manga, calça larga presa no tornozelo e um par de meias-luas (a arma do baguazhang, o kung fu que luta andando em círculo).
Corpo do Kobar, sem a roupa dele. Os anéis têm osso próprio (anel_a, anel_b): quem os move é o aster_aneis.py, depois de assenta.py.
uso: python aster.py <kobar.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
ent, sai = sys.argv[1:3]; ESC = 1.18; abre(ent, "aster")
FICA = ["Corpo", "cabeca", "botal", "botar", "biqueiral", "biqueirar", "sola_fl", "sola_fr", "sola_tl", "sola_tr"]
tira(*[o.name for o in D if o.type == "MESH" and o.name not in FICA], exceto=FICA)
for m in list(bpy.data.materials):
    if m.name.startswith("kobar_"): m.name = "aster_" + m.name[6:]
bpy.context.view_layer.objects.active = M.arm; M.arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
for b in list(M.arm.data.edit_bones):
    if b.name.startswith(("pano_", "lanca", "arma", "mart", "manto", "solto")): M.arm.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode="OBJECT")
pel = mat("pele", (.42, .26, .18)); mar = mat("marfim", (.86, .82, .75)); mae = mat("marfim_e", (.60, .55, .55)); pet = mat("petroleo", (.12, .30, .37)); pee = mat("petroleo_e", (.07, .17, .25))
cal = mat("calca", (.12, .30, .37)); cor = mat("coral", (.88, .40, .33)); lat = mat("latao", (.80, .60, .25)); lae = mat("latao_e", (.42, .30, .16)); car = mat("cara", (.92, .88, .80))
esc = mat("escuro", (.03, .02, .03)); luz = mat("luz", (1., .85, .5), 1.); aco = mat("aco", (.70, .76, .80)); fio_ = mat("fio", (.95, .97, .98)); cou = mat("couro", (.30, .20, .14)); bot = mat("bota", (.66, .60, .56)); sol = mat("sola", (.2, .16, .18))
MATS = [pel, mar, cal, pee]
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 3
    if d[:4] in MAO or d[:5] in ("upper", "lower"): return 0
    if d[:5] in ("thigh", "calf_", "foot_", "pelvi", "ball_"): return 2
    return 1
pinta("Corpo", MATS, cor_corpo)
for n in ("botal", "botar", "biqueiral", "biqueirar", "sola_fl", "sola_fr", "sola_tl", "sola_tr"): D[n].data.materials.clear(); D[n].data.materials.append(sol if n[:4] == "sola" else bot)
D["cabeca"].data.materials.clear(); D["cabeca"].data.materials.append(pee); D["cabeca"].data.polygons.foreach_set("material_index", [0] * len(D["cabeca"].data.polygons))
PT = pele_de("Corpo"); C.corpo = BC = bvh("Corpo"); C.tr = so_tronco("Corpo"); BH = bvh("cabeca"); CC = V(0, -.070, 1.765)
# ---------------------------------------------------------------- máscara: uma casca lisa, sem nariz nem boca. Só a fenda do olho, acesa, e uma marca de rumo na testa
Z0, Z1, AZ = 1.612, 1.852, 80; ZZ, AA = np.linspace(Z1, Z0, 21), np.linspace(-AZ, AZ, 25); fecha = lambda a, v: math.radians(a * (1 - .32 * float(suave(.60, 1, v)) - .10 * float(suave(.15, 0, v)))); RR = []
for z in ZZ:
    v = (Z1 - z) / (Z1 - Z0); b = V(0, -.070, min(z, 1.86)); ln = []
    for a in AA: f = fecha(a, v); d = V(math.sin(f), -math.cos(f), 0); x = BH.ray_cast(Vector(b + d * .4), Vector(-d)); ln.append((np.array(x[0]) - b) @ d if x[0] is not None else .07)
    RR.append(ln)
RR = np.array(RR)
for _ in range(60): x_ = np.pad(RR, 1, mode="edge"); RR = (x_[:-2, 1:-1] + x_[2:, 1:-1] + x_[1:-1, :-2] + x_[1:-1, 2:]) / 4      # o rosto de gente some por baixo
def cara(a, v, e=0.): f = fecha(a, v); d = V(math.sin(f), -math.cos(f), 0); r = RR[int(round(min(20, max(0, v * 20)))), int(round(min(24, max(0, (a + AZ) / (2 * AZ) * 24))))]; return V(0, -.070, Z1 + (Z0 - Z1) * v) + d * (r + .020 + e + .010 * max(0, 1 - abs(a) / 26))
peca("mascara", fora_de(np.array([[cara(a, v) for a in AA] for v in np.linspace(0, 1, 21)]), CC, .012, 0, 1, 1), [car, mae], "head", True)
for s, n in ((-1, "r"), (1, "l")):      # fenda comprida e fina: o olho é luz, não globo
    peca("fenda_" + n, fora_de(np.array([[cara(s * a, v, .004) for a in np.linspace(10, 50, 9)] for v in (.425, .475, .525)]), CC, .006), esc, "head"); peca("olho_" + n, fora_de(np.array([[cara(s * a, v, .010) for a in np.linspace(16, 42, 7)] for v in (.455, .500)]), CC, .004), luz, "head")
peca("rumo", [(np.array([cara(0, .06, .012), cara(-13, .20, .010), cara(0, .34, .012), cara(13, .20, .010), cara(0, .20, .024)]), [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 4), (2, 1, 4), (3, 2, 4), (0, 3, 4)])], lat, "head")
peca("queixo", [(*tubo([cara(a, .985, .004) for a in np.linspace(-62, 62, 15)], [.0085], 6), 0), (*tubo([cara(a, .015, .004) for a in np.linspace(-62, 62, 15)], [.0085], 6), 0)], lat, "head", True)
# ---------------------------------------------------------------- o astrolábio: um anel de pé (preso no pescoço) e dois que giram dentro dele
def aro(c, n, R, r, k=44, ach=1.): n = un(n); u = un(np.cross(n, [.3, .1, 1])); v = np.cross(n, u); return tubo([np.asarray(c) + R * (u * math.cos(f) + v * math.sin(f)) for f in np.linspace(0, 2 * math.pi, k)], [r], 6, ach, n)
c = V(0, -.062, 1.752); osso_arma(c, "head", "anel_a"); osso_arma(c, "head", "anel_b")
peca("anel_fixo", [(*aro(c, (1, .16, .06), .194, .0125), 0), (*tubo([c + V(0, .05, -.180), c + V(0, .065, -.262)], [.017, .021], 7), 1), (*bola(c + V(0, .010, .196), (.020, .020, .024), 8, 6), 0)], [lat, lae], "head", True)
n_a, n_b = un((.10, .30, 1)), un((-.62, .22, 1)); lado = lambda n, g: (lambda u, v: u * math.cos(math.radians(g)) + v * math.sin(math.radians(g)))(un(np.cross(n, [1, 0, 0])), np.cross(n, un(np.cross(n, [1, 0, 0]))))
peca("anel_ma", [(*aro(c, n_a, .212, .0120), 0)] + [(*bola(c + .212 * lado(n_a, g), (.024,) * 3, 9, 7), 1) for g in (20, 200)], [lat, luz], "anel_a", True)
peca("anel_mb", [(*aro(c, n_b, .176, .0090), 0)] + [(*bola(c + .176 * lado(n_b, g), (.015,) * 3, 8, 6), 1) for g in (75, 255)], [lae, lat], "anel_b", True)
M.cfg["aneis"] = dict(c=c.tolist(), a=n_a.tolist(), b=n_b.tolist())
# ---------------------------------------------------------------- túnica sem manga, gola em duas voltas e braçadeiras de latão
casca("tunica", "Corpo", lambda P, o: np.isin(o.astype(str), ["spine_01", "spine_02", "spine_03", "pelvis", "clavicle_l", "clavicle_r"]) & (P[:, 2] > .96), .012, mar, apara=12); C.tr = so_tronco("Corpo", "tunica")
peca("cruza", tubo([tronco(a, z, .009) for a, z in ((-140, 1.49), (-132, 1.42), (-120, 1.35), (-106, 1.28), (-90, 1.21), (-72, 1.15), (-54, 1.10))], [.018], 6, .45), pet, PT, True)
peca("gola", [(*tubo([V(.105 * k * math.cos(f), -.032 + .098 * k * math.sin(f), z + .02 * math.sin(f)) for f in np.linspace(0, 2 * math.pi, 33)], [.026], 8, .9), i) for i, (k, z) in enumerate(((1.02, 1.548), (.86, 1.585)))], [pet, pee], {"spine_03": .55, "neck_01": .45}, True)
for l in "lr":
    G_, c_ = membro(BC, "lowerarm_" + l, .30, .92, -180, 180, .012, 25, 6); peca("braco" + l, fora_de(G_, c_, .009), lat, "lowerarm_" + l, True)
    for i, s in enumerate((.32, .60, .90)): anel_perna("friso%d%s" % (i, l), "lowerarm_" + l, s, s + .035, .022, lae)
# ---------------------------------------------------------------- calça larga: enche da coxa até a canela e fecha na barra de coral
for l in "lr":
    G = []; N = 29; ANG = np.radians(np.linspace(0, 360, N))
    for osso, ss in (("thigh_" + l, np.linspace(.02, .98, 9)), ("calf_" + l, np.linspace(.10, .70, 8))):
        for s in ss:
            q = (s if osso[0] == "t" else 1 + s) / 1.70; e = .012 + .066 * math.sin(math.pi * min(1, q * 1.02) ** 1.5) ** .8 * (1 + .10 * math.sin(s * 9)); r = membro(BC, osso, s, s + .001, -180, 180, e, N, 2)[0][0]; c0 = r.mean(0); G.append(c0 + (r - c0) * (1 + (.018 + .030 * math.sin(math.pi * q)) * np.sin(ANG * 6 + .6 + 1.2 * q))[:, None])
    G = np.array(G); peca("calca" + l, fora_de(G, G.mean(1, keepdims=True), .008), cal, PT, True); anel_perna("barra" + l, "calf_" + l, .67, .80, .016, cor)
BC2 = bvh("Corpo", "tunica", "calcal", "calcar")
AN = np.linspace(-180, 180, 41); cinta_ = lambda z0, z1, e, k=0.: np.array([[tronco(g_, z + k * math.cos(math.radians(g_)), e) for g_ in AN] for z in np.linspace(z1, z0, 4)]); CIN = {"pelvis": .5, "spine_01": .5}
for i, (z0, z1, e, k, m) in enumerate(((.985, 1.085, .020, .0, pee), (1.022, 1.048, .034, .0, lat))): peca("cinto%d" % i, fora_de(cinta_(z0, z1, e, k), V(0, -.03, 1.04), .013), m, CIN, True)
# ---------------------------------------------------------------- abas da túnica: só uma, atrás. Nada na frente, para a perna ficar livre
def COX(p): k = float(suave(1.0, .62, p[2])) * .75; e = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * e, "thigh_r": k * (1 - e)}
for nome, g0, g1, comp, NC, r0, mats in (("aba", 104, 206, .54, 7, .022, [mar, pet, mae]),):
    NL = 9; G = [[elipse(g_, 1.030 - comp * q, .146 + r0 + .085 * q, .134 + r0 + .085 * q, -.028) for g_ in np.linspace(g0, g1, NC)] for q in np.linspace(0, 1, NL)]
    pano(nome, G, "pelvis", COX, [1, .60, .16, .05, .015, .005, 0, 0, 0], folga=.014 + r0, vento=.6, bate=("tronco", "pernas"), peso=1.8, dobra=.12, dentro=.25, inercia=.20, macio=True); us = np.linspace(0, NC - 1, NC * 5 + 1); xs = us / (NC - 1); f3 = 1 - .16 * np.abs(2 * xs - 1) ** 1.6 if nome == "aba" else 1 - .20 * xs
    veste(nome, nome, np.tile(us, (36, 1)), np.linspace(0, 1, 36)[:, None] * f3 * (NL - 1), .010, mats, 0, 2, 1, desloca=.003, pinta_=lambda u, q, NC=NC, nome=nome: 1 if (nome == "aba" and (u < .45 or u > NC - 1.45)) or q > (NL - 1) * (.80 if nome == "aba" else .86) else 0)
# ---------------------------------------------------------------- as duas meias-luas: a de fora corta, a de dentro protege a mão; as quatro pontas passam uma da outra
def lua(c, f, l, n, R, a1, w, des, e=.013, curva=2.4):
    A = np.radians(np.linspace(-a1, a1, 27)); u = np.linspace(-1, 1, 27); P = []
    for a, x in zip(A, u): d = f * math.cos(a) + l * math.sin(a); b = w * max(.02, 1 - abs(x) ** curva); g_ = e * .5 * max(.1, 1 - abs(x) ** 4); p = c + f * des + d * R; P += [p + d * b * .50, p + d * b * .18 + n * g_, p - d * b * .50, p + d * b * .18 - n * g_]
    k4 = [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(26) for k in range(4)]; return np.array(P), [f_ for j, f_ in enumerate(k4) if j % 4 in (1, 2)], [f_ for j, f_ in enumerate(k4) if j % 4 in (0, 3)]
for l in "rl":
    pc, la, fr, pa = pega(l, ESC, (42, 125, 190)); o0 = h("hand_" + l); nome = "faca_" + l; osso_arma(o0 + (pc - o0) / ESC, "hand_" + l, nome); c0 = pc + solta(nome, l); n = un(np.cross(la, fr)); H = []
    for f, R, a1, w, des in ((fr, .200, 80, .050, -.072), (-fr, .165, 74, .036, -.052)): P, miolo, corte = lua(c0, f, la, n, R, a1, w, des); H += [(P, miolo, 0), (P, corte, 1)]
    H += [(*tubo([c0 - la * .118, c0 + la * .118], [.0165], 7), 2), (*tubo([c0 - la * .108, c0 - la * .086], [.023], 8), 3), (*tubo([c0 + la * .086, c0 + la * .108], [.023], 8), 3)]
    peca("faca" + l, H, [aco, fio_, cou, lat], nome); osso_arma(c0 + fr * .150, nome, "arma" if l == "r" else "arma_l")
M.cfg.update({"raios": {"thigh_": (.176, .176), "calf_": (.150, .125)}, "solta_do_braco": ["aba"], "vento": {"idle": [0, .7, .1], "victory": [0, .9, .1], "intro": [0, 1.2, .3]}}); salva(sai)
