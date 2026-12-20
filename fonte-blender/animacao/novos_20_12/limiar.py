import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
k = Kit("limiar", "morrowen", "Morrowen_Corpo"); k.lisa(7)
k.inflar({"upperarm": .022, "lowerarm": .012, "clavicle": .026, "spine_03": .018, "thigh": .016, "calf": .012, "neck": .014})
ouro = k.mat("ouro", (.80, .52, .12)); obs = k.mat("obsidiana", (.03, .03, .06)); salto = k.mat("salto", (.30, .85, 1.0), 3.0)
pz = k.h("pelvis")[2]
# fenda de obsidiana do ombro ao quadril; mãos e pés também de obsidiana
def faixa(P): return P[2] - (1.40 + P[0] * 1.25) + .012 * math.sin(P[0] * 60) + .010 * math.sin(P[1] * 70)
def cor(c, d):
    if d[:4] in ("hand", "inde", "midd", "ring", "pink", "thum", "foot", "ball"): return 1
    if d[:8] == "lowerarm": return int(np.linalg.norm(c - k.t(d)) < .10 + .03 * math.sin(c[0] * 90 + c[2] * 70))
    if d[:4] == "calf": return int(c[2] < .22 + .04 * math.sin(c[0] * 80 + c[1] * 60))
    if d[:8] == "upperarm" or d[:5] == "thigh":      # veios que sobem pelos membros
        return int(abs(math.sin(c[2] * 11 + c[0] * 9 + 1.2 * math.sin(c[1] * 22))) < .16)
    if d[:5] == "spine" or d[:4] == "clav" or d == "pelvis": return int(abs(faixa(c)) < .050)
    return 0
k.pintar([ouro, obs], cor)
for lado in (-.4, .4):      # luz no meio da fenda, na frente e nas costas
    q = []
    for j, x in enumerate(np.linspace(-.17, .17, 15)):
        i = k.kd.find((x, lado, 1.40 + x * 1.25 + (.016 if j % 2 else -.016)))[1]; q.append(k.P[i] + k.N[i] * .004)
    k.peca("fenda%d" % (lado > 0), tubo(np.array(q), [.004, .010, .012, .010, .004], 5), salto, "auto")
# cintura: placas penduradas
k.casca("cinto", lambda P, d: np.isin(d, ["pelvis", "spine_01"]) & (P[:, 2] > pz - .005) & (P[:, 2] < pz + .055), .020, obs)
k.casca("sunga", lambda P, d: ((d == "pelvis") | arm(d, "thigh")) & (P[:, 2] > pz - .16) & (P[:, 2] < pz), .012, obs)
for i, (x, y, L, s) in enumerate(((0, -.175, .34, None), (-.17, -.07, .26, "r"), (.17, -.07, .26, "l"), (-.17, .06, .26, "r"), (.17, .06, .26, "l"), (0, .115, .34, None))):
    c = V(x, y, pz - L / 2); o = un(V(x, y + .02, 0)); tg = np.cross(V(0, 0, 1), o); z = un(V(0, 0, 1) - o * .12); w = {"pelvis": .5, "thigh_" + s: .5} if s else "pelvis"
    k.peca("placa%d" % i, placa([c + tg * a + z * b for a, b in ((-.055, L / 2), (.055, L / 2), (.062, -L * .2), (0, -L / 2), (-.062, -L * .2))], .020), ouro if s else obs, w)
    k.peca("placal%d" % i, placa([c + o * .012 + tg * a + z * b for a, b in ((-.018, L * .30), (.018, L * .30), (.020, -L * .10), (0, -L * .28), (-.020, -L * .10))], .014), obs if s else salto, w)
for s, sx in (("l", 1), ("r", -1)):      # anéis de salto flutuando nos antebraços
    a, b = k.h("lowerarm_" + s), k.t("lowerarm_" + s); n = un(b - a) + V(.2, 0, .2)
    k.peca("anel" + s, anel(a + (b - a) * .45, n, .110, .016, 6, 26, 25, 335), ouro, "lowerarm_" + s)
    k.peca("anel_l" + s, anel(a + (b - a) * .45, n, .092, .007, 5, 26, 25, 335), salto, "lowerarm_" + s)
    u = k.h("upperarm_" + s)
    k.peca("ombro" + s, elips(u + V(sx * .012, 0, .030), (.100, .105, .062)), ouro, "upperarm_" + s)
    k.peca("ombro_b" + s, anel(u + V(sx * .030, 0, .002), V(sx * .6, 0, 1), .104, .012, 6, 24), obs, "upperarm_" + s)
# cabeça: rosto liso de ídolo e o ARCO PARTIDO, dois chifres que quase fecham um portal
hc = V(0, -.055, 1.755)
for sx in (1, -1):
    k.peca("olho%d" % sx, elips(hc + V(sx * .050, -.106, .0), (.020, .024, .012)), salto, "head")
# dois chifres em lua crescente no plano do perfil: um nasce na testa, outro na nuca; quase fecham um círculo
c0 = hc + V(0, .020, .225); R = .165
for lado in (-1, 1):
    q = np.array([c0 + V(0, lado * math.sin(math.radians(t)) * R, -math.cos(math.radians(t)) * R) for t in np.linspace(8, 152, 16)])
    k.peca("chifre%d" % lado, tubo(q, [.040, .046, .042, .032, .018, .004], 8, 1.0), ouro, "head")
    k.peca("chifre_v%d" % lado, tubo(c0 + (q[3:-2] - c0) * .80 + V(-.012, 0, 0), [.004, .010, .009, .003], 5), salto, "head")
k.casca("calota", lambda P, d: (d == "head") & (P[:, 2] > 1.80), .012, obs)
k.peca("testa", placa([hc + V(-.025, -.112, .075), hc + V(.025, -.112, .075), hc + V(0, -.125, .020)], .016), salto, "head")
k.peca("nucleo_arco", elips(c0, (.034, .034, .050), None, 4, 2), salto, "head")
k.salvar(1.05)
