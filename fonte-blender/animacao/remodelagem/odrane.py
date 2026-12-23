"""ODRANE, o mergulhador do abismo. Ficam o escafandro, o coral, as cracas, o tanque e o metal antigos.
Muda: luva do tamanho certo, arpão comprido que é o que acerta o soco, algas que balançam como se ele ainda estivesse no fundo do mar
e um avental de lona rasgado com física no lugar das folhas duras da cintura.
uso: python odrane.py <odrane.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
ent, sai = sys.argv[1:3]; ESC = 1.42; abre(ent, "odrane"); D["Traje"].name = "Corpo"; tira("Algas", "Arpao"); irmas.CR = CR = V(0, -.005, 1.632); CRN = (V(0, -.005, 1.632), .205); PE, S1, ES = "pelvis", "spine_01", "spine_03"
def alivia(nome, quanto):
    """menos vértices onde a armadura esconde: a cor pintada e os pesos continuam"""
    o = D[nome]; m = o.modifiers.new("menos", "DECIMATE"); m.ratio = quanto; bpy.context.view_layer.objects.active = o; o.hide_set(False); bpy.ops.object.modifier_move_to_index(modifier="menos", index=0); bpy.ops.object.modifier_apply(modifier="menos")
for n, q in (("Corpo", .28), ("Peitoral", .45), ("Bota_l", .30), ("Bota_r", .30)): alivia(n, q)
P = pts("Coral"); k = CR + V(0, 0, 0); r = np.linalg.norm(P - k, axis=1, keepdims=True); base_ = np.array([P[np.linalg.norm(P - p, axis=1) < .045][np.linalg.norm(P[np.linalg.norm(P - p, axis=1) < .045] - k, axis=1).argmin()] for p in P]); P = base_ + (P - base_) * 1.55; D["Coral"].data.vertices.foreach_set("co", P.astype(np.float32).ravel()); D["Coral"].data.update()      # coral maior: fino, ele parecia sangue no sprite
C.corpo = bvh("Corpo")
def solda(nome, de, para):
    """a armadura do pulso acompanha o antebraço: se seguisse a mão, crescia junto com a luva"""
    o = D[nome]; a = o.vertex_groups.get(de)
    if not a: return
    b = o.vertex_groups.get(para) or o.vertex_groups.new(name=para); L = [(v.index, g.weight) for v in o.data.vertices for g in v.groups if g.group == a.index]
    for i, w in L: b.add([i], w, "ADD")
    o.vertex_groups.remove(a)
for l in "lr":
    M.cfg.setdefault("escala", {})["hand_" + l] = ESC
    for n in [o.name for o in D if o.type == "MESH" and o.name != "Corpo"]: solda(n, "hand_" + l, "lowerarm_" + l)
lon = mat("lona", (.24, .20, .16)); fob = mat("forro", (.10, .10, .11)); alg = mat("alga", (.24, .34, .14)); alp = mat("alga_p", (.44, .62, .24)); fer = mat("ferro", (.16, .21, .26)); lam = mat("lamina", (.62, .72, .76)); luz = mat("luz", (.30, .92, .80), 4.); cor = mat("corda", (.50, .40, .26))
# ---------------------------------------------------------------- arpão: haste, ponta com farpas e o cabo de volta para o lançador
o0 = h("arpao"); a0, a1 = h("lowerarm_l"), t("lowerarm_l"); d = un(a1 - a0); e1 = un(np.cross(d, Z_)); e2 = np.cross(e1, d); o0 = o0 + un(o0 - a0 - d * ((o0 - a0) @ d)) * .012; pt = o0 + d * .370
peca("arpao_n", [(*tubo([o0 - d * .10, o0 + d * .285], [.0115, .0105], 7), 0), (*tubo([pt - d * .115, pt - d * .080, pt - d * .040, pt], [.012, .030, .021, .001], 6, .42, e1), 1)] + [(*tubo([pt - d * .070 + s * e * .012, pt - d * .088 + s * e * .030, pt - d * .128 + s * e * .050], [.011, .009, .001], 5), 1) for e in (e1, e2) for s in (1, -1)]
     + [(*torno(o0 + d * x, d, [(-.010, .015), (-.006, .021), (.006, .021), (.010, .015)], 9), 2) for x in (.060, .200)] + [(*tubo([o0 + d * (.225 + .010 * k) + (e1 * math.cos(k * 1.3) + e2 * math.sin(k * 1.3)) * .013 for k in range(7)], [.0045], 5), 3)], [fer, lam, luz, cor], "arpao")
osso_arma(pt - d * .045, "arpao", "arma_l"); peca("mola", [tubo([o0 - d * .10 + (e1 * math.cos(k * .9) + e2 * math.sin(k * .9)) * .022 + d * .010 * k for k in range(13)], [.0050], 5)], lam, "arpao")
for l in "lr": anel_perna("punho" + l, "lowerarm_" + l, .80, .99, .034, cor); anel_perna("punho_b" + l, "lowerarm_" + l, .84, .92, .042, fer)
# ---------------------------------------------------------------- avental de lona rasgada, com a barra salgada
def rasga(us, n, f0, f1, sem):
    g = np.random.default_rng(sem); f = 1 - .03 * np.abs(np.sin(us * 3.1))
    for c, w, k in zip(np.linspace(us[0] + .2, us[-1] - .2, n) + g.uniform(-.15, .15, n), g.uniform(.14, .40, n), g.uniform(f0, f1, n)): f = f - k * np.clip(1 - np.abs(us - c) / w, 0, 1) ** .8
    return f
coxas = lambda p: (lambda k, x: {PE: 1 - k, "thigh_l": k * x, "thigh_r": k * (1 - x)})(.45 * float(suave(.90, .52, p[2])), float(suave(-.10, .10, p[0]))); US = np.linspace(0, 4, 41)
for i, (nome, g0, larg, comp, sem) in enumerate((("lona_f", -90, 30, .50, 31), ("lona_t", 90, 40, .56, 32), ("lona_r", 182, 26, .40, 33))):
    NL, NC = 9, 5; G = [[elipse(g0 + larg * x * (1 - .06 * q), .915 - comp * q, .240 + .062 * q, .206 + .075 * q, -.030) for x in np.linspace(-1, 1, NC)] for q in np.linspace(0, 1, NL)]; pano(nome, G, PE, coxas, [1, .55, .16, .05, .012, 0, 0, 0, 0], folga=.030, vento=.8, bate=("tronco", "pernas"), peso=1.5, dobra=.10, dentro=.25)
    f = rasga(US, 5, .08, .30, sem); veste(nome, nome, np.tile(US, (50, 1)), np.linspace(0, 1, 50)[:, None] * f * (NL - 1), .013, [lon, fob, alg], 0, 1, 0, pinta_=lambda u, q, f=f: 2 if q / 8 / max(.3, float(I(u, US, f))) > .86 else 0)
CI = {PE: .85, S1: .15}; peca("corda_c", [tubo([elipse(g_, .935 + .010 * math.sin(math.radians(g_ * 9 + k * 120)), .236 + .008 * math.cos(math.radians(g_ * 9 + k * 120)), .204 + .008 * math.cos(math.radians(g_ * 9 + k * 120)), -.030) for g_ in np.linspace(-180, 180, 97)], [.0105], 6) for k in range(3)], cor, CI, True)
# ---------------------------------------------------------------- algas: presas no cinto, no ombro e no alto do capacete, sempre boiando
def folha_alga(a, sai_, L, w, cur=0.): lado = np.cross(Z_, sai_); return (cubica(a, a + sai_ * .045 - Z_ * L * .28, a + sai_ * .080 - Z_ * L * .64 + lado * cur, a + sai_ * .120 - Z_ * L - lado * cur, 14), [w * .5, w, w * 1.1, w * .95, w * .6, .002], 6, .24, lado)
ALG = [folha_alga(elipse(g_, .93, .246, .214, -.03), un(elipse(g_, 0, 1, 1, 0) * [1, 1, 0]), L, w, cur) for g_, L, w, cur in ((-160, .46, .026, .03), (-146, .34, .022, -.02), (-128, .40, .024, .02), (-52, .42, .024, -.03), (-34, .32, .022, .02), (28, .44, .025, .02), (52, .34, .022, -.02), (128, .38, .024, .02), (150, .48, .026, -.03), (168, .36, .022, .02))]
fios("alga_c", ALG, alg, osso=PE, linhas=7, prende=(1, .06, .014, .006, .004, .003, .002), vento=1.1, peso=.75, onda=.040, cai=1.1, ponta=(alp, .66), bate=("pernas",), folga=.018)
fios("alga_o", [folha_alga(V(x, y, z), un(V(sx, sy, 0)), L, w, c_) for x, y, z, sx, sy, L, w, c_ in ((-.330, .02, 1.500, -1, .2, .34, .024, .02), (-.290, .10, 1.505, -.6, .8, .42, .026, -.03), (-.250, -.09, 1.515, -.6, -.8, .28, .022, .02), (.300, .08, 1.500, .7, .7, .36, .024, .02))], alg, osso=ES, linhas=6, prende=(1, .10, .022, .009, .005, .004), vento=1.1, peso=.75, onda=.036, cai=1.1, ponta=(alp, .66))
fios("alga_h", [(cubica(V(x, y, z), V(x * 1.15, y + .06, z + .05), V(x * 1.3, y + .16, z - .02), V(x * 1.5, y + .24, z - L), 12), [w * .6, w, w, w * .7, .002], 6, .26, X_) for x, y, z, L, w in ((-.050, .100, 1.800, .22, .020), (.045, .120, 1.785, .30, .022), (-.120, .080, 1.765, .26, .020))], alg, osso="head", linhas=6, prende=(1, .20, .05, .018, .010, .008), bola_=CRN, vento=1.0, peso=.8, onda=.040, cai=.9, ponta=(alp, .62))
M.cfg.update({"raios": {"quadril": (.205, .190), "barriga": (.190, .200), "peito": (.215, .170), "thigh_": (.140, .118), "calf_": (.112, .100), "foot_": (.092, .080), "upperarm_": (.100, .090), "lowerarm_": (.090, .085)}, "vento": {"idle": [0, .8, .1], "victory": [0, 1.4, .3], "intro": [0, 1.4, .3]}}); salva(sai)
