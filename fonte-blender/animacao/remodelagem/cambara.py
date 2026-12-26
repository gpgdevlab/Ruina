"""CAMBARA, das asas de pétala (Selvara, Planalto das Cascatas). Mora nos degraus das cascatas e desce de um para o outro planando: o elmo liso de creme e a
viseira escura são contra o vento e a água. Nas costas, cinco pétalas compridas. É com elas que luta: as mãos ficam na guarda e a pétala é que chega no rival.
Corpo da Sael, sem a roupa dela. Cada pétala é reta com o esqueleto parado e tem cinco ossos (petala<p>_<1..5>): a pose e a física delas saem do cambara_petalas.py.
uso: python cambara.py <sael.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
ent, sai = sys.argv[1:3]; ESC = 1.20; corpo("cambara", ent, ESC, {"thigh": 1.05, "upperarm": 1.06})
bpy.context.view_layer.objects.active = M.arm; M.arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
for b in list(M.arm.data.edit_bones):
    if b.name.startswith(("pano_", "arma", "faca", "pistola", "solto")): M.arm.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode="OBJECT")
ard = mat("ardosia", (.30, .34, .42)); cre = mat("creme", (.93, .88, .78)); bre = mat("breu", (.08, .08, .16)); cou = mat("couro", (.20, .13, .09)); sol = mat("sola", (.10, .08, .10)); mos = mat("mostarda", (.80, .56, .18)); lat = mat("latao", (.80, .60, .25))
cor = mat("coral", (.88, .40, .33)); coe = mat("coral_e", (.55, .20, .24)); ner = mat("nervura", (.95, .80, .66))
# macacão liso, sem rosto: a cabeça toda fica dentro do elmo
pinta("Corpo", [ard, cre, cou], lambda c, d: 1 if d[:4] in MAO else 2 if d[:4] in ("foot", "ball") else 0)
alisa("Corpo", lambda P: (P[:, 1] < -.07) & (P[:, 2] > 1.10) & (P[:, 2] < 1.385) & (np.abs(P[:, 0]) < .150), 700)
C.corpo = BC = bvh("Corpo"); C.tr = so_tronco("Corpo"); bota(cou, sol, lat)
# ---------------------------------------------------------------- elmo de vento: casca lisa, viseira de lado a lado e três pétalas pequenas na nuca
cz = lambda az, el, e: cranio(az, el, e)[0]
peca("elmo", fora_de(np.array([[cz(az, el, .030) for az in range(-180, 181, 9)] for el in (90, 76, 62, 48, 34, 20, 6, -8, -22, -34)]), CR, .012), cre, "head", True)
peca("viseira", fora_de(np.array([[cz(az, el + 3 * math.cos(math.radians(az * 2)), .045) for az in np.linspace(-105, 105, 27)] for el in np.linspace(12, -14, 5)]), CR, .010), bre, "head", True)
for k, el in (("a", 16.5), ("b", -18.5)): peca("aro" + k, (*tubo([cz(az, el + 3 * math.cos(math.radians(az * 2)), .046) for az in np.linspace(-108, 108, 31)], [.004] + [.0065] * 5 + [.004], 6),), cou, "head", True)      # a borracha que segura a viseira
H = []
for i, (el, L, c_) in enumerate(((62, .30, 1), (84, .26, 0), (40, .24, 0))):
    for s in (-1, 1):
        p = cz(150 * s, el, .028); d = un(V(s * .10, .92, .45 - .25 * i)); H += [(*x[:2], c_) for x in placa(np.array([[p + d * L * u + V(0, -.35, .9) * x * .055 * math.sin(math.pi * min(1, .15 + .85 * u)) + V(0, 0, -.05 * u * u) for x in (-1, 0, 1)] for u in np.linspace(0, 1, 8)]), .014)]
peca("crista", H, [cor, cre], "head", True)
# ---------------------------------------------------------------- colete, tiras do arreio das pétalas, cintos e faixas
casca("colete", "Corpo", lambda P, o: np.isin(o.astype(str), ("spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "pelvis")) & (P[:, 2] > 1.03) & (P[:, 2] < 1.425) & (np.abs(P[:, 0]) < .152), .018, cre, apara=14); C.tr = so_tronco("Corpo", "colete"); PT = pele_de("Corpo")
peca("gola", fora_de(np.array([[elipse(a, 1.408 + .036 * v, .082, .079, -.022) + V(0, 0, .012 * math.sin(math.radians(a))) for a in np.linspace(-180, 180, 35)] for v in np.linspace(1, 0, 4)]), V(0, -.018, 1.42), .012), ard, {"spine_03": .6, "neck_01": .4}, True)
for s in (-1, 1): peca("tira%d" % s, fora_de(np.array([[tronco(-90 + s * (14 + 34 * (z - 1.0) / .42) + x * 6, z, .012) for x in (-1, 0, 1)] for z in np.linspace(1.41, 1.0, 14)]), V(0, -.03, 1.2), .012), cou, PT, True)
AN = np.linspace(-180, 180, 41); CIN = {"pelvis": .5, "spine_01": .5}
for i, (z0, z1, e, m) in enumerate(((.960, 1.040, .026, cou), (.985, 1.012, .038, mos))): peca("cinto%d" % i, fora_de(np.array([[tronco(g_, z, e) for g_ in AN] for z in np.linspace(z1, z0, 4)]), V(0, -.03, 1.0), .013), m, CIN, True)
for l in "lr":
    for i in range(4): anel_perna("faixa%d%s" % (i, l), "calf_" + l, .12 + .16 * i, .25 + .16 * i, .012 + .003 * (i % 2), cre)
    for i in range(3): anel_perna("pulso%d%s" % (i, l), "lowerarm_" + l, .34 + .20 * i, .52 + .20 * i, .012 + .003 * (i % 2), cre)
# ---------------------------------------------------------------- as cinco pétalas. Ângulo no plano do corpo (0 frente, 90 alto, 180 costas), comprimento, meia largura, para que lado sai da raiz (+ longe da câmera) e cor
PET = [(78, .66, .165, .085, 1), (238, .72, .165, .070, 1), (112, .82, .195, .035, 0), (205, .84, .195, -.030, 0), (158, .90, .220, -.075, 0)]; NS = 5
f_, l_, u_ = V(0, -1, 0), V(1, 0, 0), V(0, 0, 1); B0 = h("spine_03") - f_ * .115 + u_ * .05; larg = lambda u: max(0., math.sin(math.pi * min(1, .06 + .94 * u) ** 1.25)) ** .75; INFO = []
bpy.context.view_layer.objects.active = M.arm; bpy.ops.object.mode_set(mode="EDIT"); EB = M.arm.data.edit_bones
for i, (an, L, w, lz, c_) in enumerate(PET):
    a = math.radians(an); d = f_ * math.cos(a) + u_ * math.sin(a); o = B0 + l_ * lz + d * .02; INFO.append(dict(o=o.tolist(), d=d.tolist(), L=L, w=w, lado=1 if i < 3 else -1, larg=[larg(k / NS) * w for k in range(NS + 1)]))
    for k in range(NS): b = EB.new("petala%d_%d" % (i, k + 1)); b.head = tuple(o + d * L * k / NS); b.tail = tuple(o + d * L * (k + 1) / NS); b.parent = EB["spine_03"]; b.use_connect = False; b.align_roll(tuple(-l_))      # eixo Z do osso = o lado da câmera
bpy.ops.object.mode_set(mode="OBJECT")
for i, (an, L, w, lz, c_) in enumerate(PET):
    o, d = np.array(INFO[i]["o"]), np.array(INFO[i]["d"]); n = -l_; s = np.cross(n, d); q = []; N = 21; U = np.linspace(0, 1, N); nerv = lambda u: o + d * L * u
    R = np.array([[nerv(u) + s * w * larg(u) * x * (1 + .035 * math.sin(u * 19 + 2 * i)) + n * (.045 * (1 - x * x) - .012) * min(1, u * 5) for x in np.linspace(-1, 1, 9)] for u in U]); g_ = placa(R, .013); q += [(*x[:2], m_) for x, m_ in zip(g_, (0, 1, 2))]
    q.append((*tubo([nerv(u) + n * (.044 * min(1, u * 5)) for u in np.linspace(0, .97, 14)], [.017, .013, .010, .004], 6), 2)); q += [(*tubo(R[:, j], [.010, .0125, .0125, .006], 5), 2) for j in (0, -1)]
    for j in (4, 8, 12, 15):      # os veios saem da nervura e sobem para a beirada
        for z in (1, -1): q.append((*tubo([nerv(U[j]) + n * .044, R[min(N - 1, j + 1), 4 + 2 * z] + n * .013, R[min(N - 1, j + 3), 4 + 3 * z] + n * .012], [.0085, .0075, .006], 5), 1))
    def peso(p, o=o, d=d, L=L, i=i):
        x = min(NS - 1e-6, max(0., float((np.asarray(p) - o) @ d) / L * NS)); w_ = {}
        for k in range(NS): v = max(0., 1 - abs(x - k - .5)) if .5 < x < NS - .5 else float(k == (0 if x <= .5 else NS - 1)); w_["petala%d_%d" % (i, k + 1)] = v
        return {b: v for b, v in w_.items() if v > 1e-4}
    peca("petala%d" % i, q, [(cor, coe)[c_], coe, ner], peso, True)
peca("miolo", [(*bola(B0 - f_ * .005, (.085, .060, .085), 12, 8), 0), (*bola(B0 - f_ * .045, (.045, .035, .045), 9, 6), 1)], [coe, mos], "spine_03", True)      # de onde elas saem
osso_arma(np.array(INFO[4]["o"]) + np.array(INFO[4]["d"]) * PET[4][1] * .93, "spine_03", "arma"); osso_arma(np.array(INFO[2]["o"]) + np.array(INFO[2]["d"]) * PET[2][1] * .93, "spine_03", "arma_l")
M.cfg["petalas"] = INFO
M.cfg.update({"raios": {"quadril": (.118, .112), "barriga": (.120, .120), "peito": (.136, .106), "thigh_": (.092, .080), "calf_": (.078, .070), "foot_": (.062, .052), "upperarm_": (.060, .055), "lowerarm_": (.060, .052)}}); perfil(0); salva(sai)
