"""CALYX, a alquimista de vidro. Fica o que é dela (casaco verde-petróleo, espartilho, bandoleira de frascos, máscara de filtros e o braço de vidro).
Muda: sai o capacete torto. Os óculos sobem para a testa e o olho aparece; cabelo loiro solto com as pontas tingidas de elixir; casaco longo em panos
independentes; e um tanque de elixir nas costas que alimenta o braço por uma mangueira.
uso: python calyx.py <calyx.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
from gigantes import lisa, fita, no
ent, sai = sys.argv[1:3]; ESC = 1.24; abre(ent, "calyx"); FR = ("frasco_mao", "clarao"); tira(*[o.name for o in D if o.type == "MESH" and o.name not in ("Body",) + FR]); irmas.CR = CR = V(0, -.050, 1.608); CRN = (V(0, -.052, 1.598), .086); rg = np.random.default_rng(21)
# ---------------------------------------------------------------- o corpo antigo não tinha o braço direito: refaz pelo espelho do esquerdo
o = D["Body"]; P0 = pts(o); nm, W0 = matriz_pesos(o); q = P0[:, 0] > -1e-4; ix = np.where(q)[0]; nv = {i: k for k, i in enumerate(ix)}; F0 = [[nv[v] for v in f.vertices] for f in o.data.polygons if q[list(f.vertices)].all()]; n = len(ix); meio = np.abs(P0[ix, 0]) < 1e-4; es = np.arange(n) + n; es[meio] = np.where(meio)[0]
troca = lambda b: b[:-1] + {"l": "r", "r": "l"}[b[-1]] if b[-2:] in ("_l", "_r") else b
Lp = [{nm[j]: float(W0[i, j]) for j in np.where(W0[i] > 1e-3)[0]} for i in ix]
for k in np.where(meio)[0]: a = Lp[k]; b = {troca(x): w for x, w in a.items()}; Lp[k] = {x: (a.get(x, 0) + b.get(x, 0)) / 2 for x in {*a, *b}}
VV = np.vstack([P0[ix], P0[ix] * [-1, 1, 1]]); FF = [tuple(f) for f in F0] + [tuple(int(es[v]) for v in f)[::-1] for f in F0]; LP = Lp + [{troca(x): w for x, w in a.items()} for a in Lp]; D.remove(o, do_unlink=True)
for m in list(bpy.data.materials): m.name = "antigo_" + m.name
pele = mat("pele", (.80, .60, .48)); cab = mat("cabelo", (.80, .62, .30)); pon = mat("ponta", (.95, .45, .08)); cas = mat("casaco", (.06, .26, .25)); fob = mat("forro", (.10, .08, .10)); cou = mat("couro", (.26, .15, .09)); lat = mat("latao", (.78, .52, .18)); vid = mat("vidro", (.45, .80, .62)); eli = mat("elixir", (1., .60, .08), 3.); cal = mat("calca", (.14, .13, .17)); lin = mat("linho", (.72, .66, .56))
bra = mat("olho", (.95, .95, .97)); iri = mat("iris", (.95, .55, .08)); esc = mat("escuro", (.03, .02, .03)); sbr = mat("sobrancelha", (.35, .22, .12))
o = peca("Corpo", (VV, FF), pele, "pelvis", True); o.vertex_groups.clear()
for x in sorted({b for w in LP for b in w}): o.vertex_groups.new(name=x)
for i, w in enumerate(LP):
    for b, k in w.items(): o.vertex_groups[b].add([i], k, "REPLACE")
o.data.validate(); usa = np.zeros(len(VV), bool); usa[[v for f in o.data.polygons for v in f.vertices]] = True; apaga("Corpo", ~usa)
apoio(ESC, {"thigh": 1.10, "upperarm": 1.12, "calf": 1.12, "lowerarm": 1.10}); C.R = Rosto("Corpo", eixo_y=-.050, z_olho=1.586, tapa=.009)
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 0
    if d[-1] == "r" and (d[:4] in MAO or d == "lowerarm_r"): return 2
    if d[:4] in MAO: return 0 if DEDO(d) else 3
    return 4 if d[:4] in ("thig", "calf", "foot", "ball", "pelv") else 1
pinta("Corpo", [pele, cas, vid, cou, cal], cor_corpo); rosto(bra, iri, esc, sbr, None, sbr); tira("boca_")
PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"; PT = pele_de("Corpo", mistura=({ES: 1.}, .3)); BA = pele_de("Corpo", mistura=({S1: .6, PE: .4}, .35))
# ---------------------------------------------------------------- máscara de filtros: cobre do nariz ao queixo e deixa o olho livre
R = C.R; mk = lambda az, z, e: R.cola(az, z, e); MZ = lambda az, v: I(v, [0, 1], [I(abs(az), [0, 20, 50, 74], [1.566, 1.556, 1.548, 1.545]), I(abs(az), [0, 30, 74], [1.480, 1.484, 1.505])])
G = lisa([[mk(az, MZ(az, v), .010 + .016 * math.sin(math.pi * v) * max(0, 1 - abs(az) / 60)) for az in np.linspace(-74, 74, 21)] for v in np.linspace(0, 1, 7)], 2); peca("mascara", fora_de(G, CR, .010), cou, "head", True); BM = bvh("mascara")
peca("mascara_b", tubo([mk(az, MZ(az, 0) - .002, .016) for az in np.linspace(-74, 74, 21)], [.0055], 6), lat, "head", True)
for s in (1, -1):
    p = mk(s * 33, 1.512, .022); d = un(V(s * .70, -.70, -.16)); peca("filtro%d" % s, [(*torno(p, d, [(-.012, .025), (.012, .026), (.016, .030), (.034, .030), (.038, .025)], 12), 0), (*torno(p + d * .036, d, [(-.002, .021), (.004, .018), (.006, .004)], 8), 1)], [lat, eli], "head", True)
    peca("tira_m%d" % s, tubo([mk(s * a, z, .008) for a, z in ((72, 1.525), (95, 1.535), (125, 1.545), (155, 1.548), (180, 1.548))], [.0075], 6, .5), cou, "head", True)
peca("valvula", torno(mk(0, 1.508, .024), V(0, -1, -.1), [(-.01, .015), (.008, .016), (.013, .010)], 8), lat, "head", True)
# ---------------------------------------------------------------- cabelo: repicado no queixo, com uma mecha comprida e as pontas cor de elixir
LN = ([0, 25, 42, 55, 66, 76, 90, 105, 130, 180], [32, 34, 31, 22, 6, -12, -14, -14, -28, -38]); touca(cab, .010, LN); penteado(cab, (150, 62), np.linspace(-120, 120, 27), (.011, .020, .020, .012), .014, linha=LN, alto=.010, chato=.6); H = []
for az, el, c, ab in [(a, 40, k, .5) for a, k in ((-62, .19), (-80, .22), (-98, .23), (62, .19), (80, .22), (98, .23))] + [(a, 28, k, 1.) for a, k in ((-70, .23), (-90, .26), (-112, .27), (-134, .27), (-156, .28), (178, .29), (156, .28), (134, .27), (112, .27), (90, .26), (70, .23))] + [(a, 8, k, .8) for a, k in ((-120, .22), (-145, .24), (-170, .25), (165, .25), (140, .24), (118, .22))]:
    p, d = cranio(az, el, .012); hz = un(V(d[0], d[1], 0)); k = c * rg.uniform(.92, 1.10); H.append((cubica(p - d * .004, p + d * .022 - Z_ * .030, p + hz * (.030 + .018 * ab) - Z_ * k * .62, p + hz * (.004 + .040 * ab) - Z_ * k, 12), [.012, .019, .021, .020, .015, .003], 7, .62, np.cross(hz, Z_)))
fios("cabelo_s", H, cab, linhas=5, prende=(1, .26, .080, .036, .022), bola_=CRN, vento=.65, peso=1.1, ponta=(pon, .70)); FRJ = []
for a, da, f in ((-38, -12, -2), (-26, -14, 4), (-12, -12, 8), (4, -10, 10), (20, 10, 6), (34, 14, -2)): FRJ.append(tubo([cranio(a, 46, .014)[0], cranio(a + da * .4, 30, .030)[0], cranio(a + da * .8, 16, .026)[0], cranio(a + da, f, .014)[0]], [.014, .019, .015, .003], 7, .6))
peca("franja", FRJ, cab, "head", True)
# ---------------------------------------------------------------- óculos de proteção erguidos na testa: lentes acesas com aro de latão
peca("tira_o", fora_de(lisa([[cranio(az, I(abs(az), [0, 60, 110, 180], [33, 32, 22, 14]) + k, .026)[0] for az in range(-180, 181, 10)] for k in (6, -6)], 3, True), CR, .010), cou, "head", True)
for s in (1, -1):
    p, d = cranio(s * 22, 35, .034); d = un(d + V(0, -.35, 0)); peca("lente%d" % s, [(*torno(p, d, [(-.024, .036), (.004, .039), (.016, .039), (.020, .034)], 16), 0), (*torno(p + d * .017, d, [(-.004, .031), (.003, .029), (.008, .017), (.010, .003)], 12), 1)], [lat, eli], "head", True)
p, d = cranio(0, 35, .046); peca("ponte", tubo([p - X_ * .014, p + d * .004, p + X_ * .014], [.008], 6), lat, "head", True)
# ---------------------------------------------------------------- casaco: tronco justo de couro, gola alta aberta, lapela com vivo de latão
casca("camisa", "Corpo", lambda P, o: np.isin(o, (ES, S2, "neck_01", "clavicle_l", "clavicle_r")) & (P[:, 2] > 1.26) & (P[:, 2] < 1.455) & (np.abs(P[:, 0]) < .12), .006, lin, apara=8)
G = lisa([[tronco(g_, z, .020 + .006 * math.sin(z * 60 + g_ * .05)) for g_ in np.linspace(-68, 248, 43)] for z in np.linspace(1.372, 1.070, 16)], 2); peca("casaco", fora_de(G, V(0, -.03, 1.22), .012, 0, 1, 2), [cas, fob, lat], PT, True)
casca("casaco_o", "Corpo", lambda P, o: (np.isin(o, (ES, "clavicle_l", "clavicle_r")) | (np.char.startswith(o.astype(str), "upperarm") & (np.abs(P[:, 0]) < .20))) & (P[:, 2] > 1.330) & (P[:, 2] < 1.450) & ((np.abs(P[:, 0]) > .058) | (P[:, 1] > -.02)), .018, cas, apara=10); BC = bvh("casaco", "casaco_o", "camisa", "Corpo")
GO = []
for v in np.linspace(0, 1, 5): GO.append([V(math.cos(math.radians(g_)) * (.080 + .034 * v), -.018 + math.sin(math.radians(g_)) * (.074 + .032 * v), 1.420 + .092 * v + .014 * math.sin(math.radians(g_)) - .040 * v * max(0, -math.sin(math.radians(g_)))) for g_ in np.linspace(-52, 232, 29)])
peca("gola", fora_de(lisa(GO, 1), V(0, -.018, 1.46), .011, 0, 1, 2), [cas, fob, lat], {ES: .72, "neck_01": .28}, True)
for s in (1, -1):
    LA = [[tronco(-90 + s * a, z, .036 - .006 * k) for k, a in enumerate(np.linspace(a0, a1, 5))] for z, a0, a1 in ((1.408, 24, 60), (1.372, 22, 64), (1.330, 20, 60), (1.285, 19, 48), (1.240, 18, 32), (1.200, 17, 21))]; peca("lapela%d" % s, fora_de(lisa(LA, 1), V(0, -.03, 1.3), .010, 0, 0, 1), [cas, lat], PT, True)
for i, z in enumerate((1.235, 1.190, 1.145)):
    for s in (1, -1): p, l_, c_, o_ = base_local(-90 + s * 25, z, .030); peca("botao%d%d" % (i, s), torno(p, o_, [(-.008, .010), (.004, .011), (.008, .004)], 8), lat, PT, True)
# ---------------------------------------------------------------- espartilho com fivelas e cinto de frascos
G = lisa([[tronco(g_, z + .014 * math.cos(math.radians(g_ + 90)) * (1 if z > 1.05 else -.6), .030) for g_ in np.linspace(-180, 180, 41)] for z in np.linspace(1.128, .962, 8)], 3, True); peca("corpete", fora_de(G, V(0, -.03, 1.05), .014, 0, 0, 1), [cou, lat], BA, True)
for i, z in enumerate((1.098, 1.052, 1.006)): peca("correia%d" % i, fora_de(lisa(cinta(z - .012, z + .012, .042), 3, True), V(0, -.03, z), .008), esc if i == 1 else cou, BA, True); p, l_, c_, o_ = base_local(-104, z, .054); peca("fivela%d" % i, [caixa(p, (l_, o_, c_), (.022, .007, .017), .3), caixa(p + o_ * .006, (l_, o_, c_), (.004, .005, .012), .3)], lat, BA, True)
def vidrinho(nome, p, ei, r, alt, w):
    """frasco: vidro com elixir aceso por dentro, rolha e aro"""
    e = un(ei); peca(nome, [(*torno(p, e, [(-alt / 2, r * .70), (-alt / 2 + r * .3, r), (alt * .22, r), (alt * .36, r * .55), (alt * .44, r * .55)], 10), 1), (*torno(p, e, [(alt * .40, r * .72), (alt * .47, r * .75), (alt * .52, r * .5)], 8), 0), (*torno(p, e, [(alt * .24, r * 1.06), (alt * .32, r * .85)], 10), 2)], [cou, eli, lat], w, True)
for i, (g_, k) in enumerate(((-150, 0), (-170, 1), (-190, 0), (-30, 1), (-10, 0))): p, l_, c_, o_ = base_local(g_, .952, .068); vidrinho("frasco_c%d" % i, p, c_ + o_ * .10, .020, .086 + .012 * k, {PE: .85, "thigh_l" if p[0] > 0 else "thigh_r": .15})
BA_ = [tronco(g_, z, .03) for g_, z in ((-150, 1.120), (-122, 1.185), (-98, 1.255), (-72, 1.320), (-50, 1.375), (-20, 1.415))]; fita("bandoleira", BA_, .021, cou, B=BC, e=.016, sub=5, esp=.010, pesos=PT, fina=(1, 1, 1, 1))
for i, (g_, z) in enumerate(((-136, 1.153), (-119, 1.196), (-103, 1.240), (-87, 1.283), (-72, 1.322))): p, l_, c_, o_ = base_local(g_, z, .050); vidrinho("frasco_b%d" % i, p, c_ + l_ * .55, .0165, .070, PT)
# ---------------------------------------------------------------- mangas: a esquerda até o punho; a direita termina na junta de latão do braço de vidro
casca("manga_l", "Corpo", lambda P, o: np.isin(o, ("upperarm_l", "lowerarm_l")) | ((o == "clavicle_l") & (P[:, 0] > .10)), lambda P: .013 + .007 * np.abs(np.sin(P[:, 2] * 55 + P[:, 0] * 20)), cas, apara=8); casca("manga_r", "Corpo", lambda P, o: (np.isin(o, ("upperarm_r",)) & (P[:, 2] > 1.275)) | ((o == "clavicle_r") & (P[:, 0] < -.10)), lambda P: .014 + .006 * np.abs(np.sin(P[:, 2] * 55 + P[:, 0] * 20)), cas, apara=8)
G, cc = membro(C.corpo, "lowerarm_l", .62, .98, -180, 180, .024, 21, 5, perfil=[.8, 1.1, 1.3, 1.6, 1.9]); peca("punho_l", fora_de(G, cc, .012, 0, 0, 1), [cou, lat], "lowerarm_l", True)
pega("l", ESC, (60, 140, 205)); ua, la_ = "upperarm_r", "lowerarm_r"
anel_perna("junta0", ua, .52, .62, .026, lat); anel_perna("junta1", ua, .62, .84, .012, vid); anel_perna("junta2", ua, .82, .96, .022, lat); p = h(la_); ax = un(np.cross(t(ua) - h(ua), t(la_) - h(la_))); peca("cotovelo", [(*bola(p, (.056, .056, .056), 14, 9), 1), (*torno(p - ax * .058, ax, [(0, .022), (.010, .036), (.106, .036), (.116, .022)], 12), 0)], [lat, vid], {ua: .5, la_: .5}, True)
G, cc = membro(C.corpo, la_, .12, .90, -180, 180, .016, 21, 8, perfil=[1.0, 1.4, 1.6, 1.5, 1.3, 1.1, .9, .8]); peca("vidro_a", fora_de(G, cc, .008), vid, la_, True); BV = bvh("vidro_a"); anel_perna("aro_v0", la_, .10, .19, .010, lat, BV); anel_perna("aro_v1", la_, .50, .56, .007, lat, BV); G, cc = membro(C.corpo, la_, .84, 1.0, -180, 180, .024, 21, 4, perfil=[.8, 1.2, 1.3, .9]); peca("punho_r", fora_de(G, cc, .012), lat, la_, True)
for i, g0 in enumerate((70, 160, -60)): fita("veia%d" % i, [no(la_, x, g0 + k, .10) for x, k in ((.20, 0), (.32, 12), (.44, -6), (.60, 10), (.80, 0))], .010 if i else .014, eli, B=BV, e=.004, sub=4, esp=.008, pesos=la_, fina=(.6, 1, .8, 1, .5))
fr, la, pa = eixos_mao("r"); K = [(*bola(h("%s_01_r" % f) - pa * .008, (.013, .013, .013), 8, 6), 0) for f in ("index", "middle", "ring", "pinky")]; o_ = h("hand_r"); m_ = (h("middle_01_r") + h("ring_01_r")) / 2; peca("nos_r", K + [(*caixa((o_ + m_) / 2 - pa * .024, (la, fr, pa), (.026, .032, .006), .4), 0), (*bola((o_ + m_) / 2 - pa * .031, (.013, .018, .006), 8, 6), 1)], [lat, eli], "hand_r", True)
M.cfg.setdefault("escala", {})["hand_r"] = ESC
# ---------------------------------------------------------------- tanque de elixir nas costas e a mangueira que alimenta o braço
TA, ex = V(-.030, .158, 1.275), un(V(-.10, .06, 1.)); peca("tanque", [(*torno(TA, ex, [(-.105, .040), (-.098, .056), (-.070, .058), (-.066, .050)], 14), 0), (*torno(TA, ex, [(-.070, .050), (.070, .050)], 14), 1), (*torno(TA, ex, [(.066, .050), (.070, .058), (.096, .056), (.110, .040), (.120, .018), (.140, .016)], 14), 0)] + [(*tubo([TA + ex * k + V(math.cos(a), math.sin(a), 0) * .056 for k in (-.075, .075)], [.006], 5), 0) for a in (-2.6, -.5, .6, 1.57, 2.5)], [lat, eli], {ES: 1.}, True)
for s in (1, -1): peca("alca%d" % s, tubo([TA + V(s * .035, -.030, .070), tronco(90 - s * 38, 1.385, .040), V(s * .105, -.020, 1.452), tronco(-90 + s * 52, 1.365, .040), tronco(-90 + s * 66, 1.250, .036), tronco(90 - s * 60, 1.200, .036), TA + V(s * .038, -.030, -.070)], [.011], 6, .6), cou, PT, True)
MA = cubica(TA + ex * .135, TA + V(-.050, .020, .190), V(-.215, .090, 1.405), h(ua) * .45 + t(ua) * .55 + V(-.020, .050, .010), 17); u_ = np.linspace(0, 1, 17)
peca("mangueira", [(*tubo(MA, [.0115], 8), 0)] + [(*torno(MA[i], un(MA[i + 1] - MA[i - 1]), [(-.008, .0155), (.008, .0155)], 8), 1) for i in (1, 8, 15)], [eli, lat], lambda p: (lambda k: {ES: 1 - k, ua: k})(float(suave(.15, .95, np.interp(np.argmin(np.linalg.norm(MA - p, axis=1)), np.arange(17), u_)))), True)
# ---------------------------------------------------------------- pernas: calça escura, bota alta de fivelas
casca("calcas", "Corpo", lambda P, o: (np.isin(o, (PE, "thigh_l", "thigh_r")) & (P[:, 2] < 1.0)) | (np.isin(o, ("calf_l", "calf_r")) & (P[:, 2] > .36)), lambda P: .008 + .005 * np.abs(np.sin(P[:, 2] * 60 + P[:, 0] * 22)), cal, apara=8)
for l in "lr": casca("bota" + l, "Corpo", lambda P, o, l=l: np.isin(o, ["foot_" + l, "ball_" + l]) | ((o == "calf_" + l) & (P[:, 2] < .430)), lambda P: I(P[:, 2], [0, .10, .30, .43], [.010, .012, .015, .022]), cou, apara=12)
bota(cou, esc, lat, .44); BT = bvh("Corpo", "calcas", "botal", "botar")
for l, s in (("l", 1), ("r", -1)):
    ca, th = "calf_" + l, "thigh_" + l; anel_perna("cano" + l, ca, .12, .21, .014, cou, BT); anel_perna("cano_b" + l, ca, .11, .135, .020, lat, BT)
    for i, x in enumerate((.32, .52, .72)): anel_perna("tira_b%d%s" % (i, l), ca, x, x + .055, .008, esc, BT); G, cc = membro(BT, ca, x, x + .055, 62, 92, .018, 4, 3); c0 = G.mean((0, 1)); w = c0 - cc.mean((0, 1)); peca("fiv_b%d%s" % (i, l), caixa(c0, (np.cross(Z_, w), w, Z_), (.017, .006, .016), .3), lat, ca, True)
    placa_membro("joelho" + l, ca, -.10, .13, -66, 66, .012, [cou, lat], B=BT, esp=.012, perfil=[.5, 1.3, 1.8, 1.8, 1.2, .6], solto={ca: .55, th: .45})
# ---------------------------------------------------------------- saia do casaco: panos soltos, um não puxa o outro
def coxas(p): k = float(1 - suave(.70, .95, p[2])) * .78; s = float(suave(-.07, .07, p[0])); return {PE: 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
for i, (g0, larg, comp, r0) in enumerate(((180, 31, .50, .004), (0, 31, .50, .004), (62, 30, .58, .018), (118, 30, .58, .010), (-140, 20, .47, .020), (-40, 20, .47, .020))):
    NL, NC = 9, 5; nome = "aba_%d" % i; G = [[elipse(g0 + larg * x * (1 + .16 * q), .985 - comp * q, .186 + r0 + .085 * q, .150 + r0 + .100 * q, -.022) for x in np.linspace(-1, 1, NC)] for q in np.linspace(0, 1, NL)]; pano(nome, G, PE, coxas, [1, .55, .16, .05, .012, 0, 0, 0, 0], folga=.024 + r0, vento=.9, bate=("tronco", "pernas"), peso=1.25, dobra=.10, dentro=.25); us = np.linspace(0, NC - 1, 29)
    veste(nome, nome, np.tile(us, (44, 1)), np.linspace(0, 1, 44)[:, None] * np.ones_like(us) * (NL - 1), .011, [cas, fob, lat], 0, 1, 2, pinta_=lambda u, q: 2 if .895 < q / 8 < .935 else 0)
M.cfg.update({"raios": {"quadril": (.150, .138), "barriga": (.132, .132), "peito": (.150, .122), "thigh_": (.118, .094), "calf_": (.088, .078), "foot_": (.066, .056), "upperarm_": (.076, .066), "lowerarm_": (.072, .064)}, "vento": {"idle": [0, .9, .1], "victory": [0, 1.6, .3], "intro": [0, 1.5, .3]}})
for n_ in FR:      # o frasco que surge na mão no especial continua o mesmo, só troca de cor
    o = D[n_]; ms = [cou, eli] if n_ == "frasco_mao" else [eli]; k = max(1, len(o.data.materials)); ix_ = [min(f.material_index, len(ms) - 1) for f in o.data.polygons]; o.data.materials.clear()
    for m in ms: o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", ix_ if k > 1 else [len(ms) - 1] * len(ix_)); o.data.update()
perfil(); salva(sai)
