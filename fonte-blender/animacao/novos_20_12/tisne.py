"""TISNE, a mancha do sol: corpo inteiro de mancha, SEM NENHUMA ROUPA nem adereço (pedido do usuário, 20/12).
Corpo masculino (base do Morrowen, alisado e afinado): ombro largo, quadril estreito, peito plano."""
import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
k = Kit("tisne", "morrowen", "Morrowen_Corpo"); rng = np.random.default_rng(5)
k.lisa(5)
k.inflar({"clavicle": .016, "upperarm": .004, "lowerarm": .002, "thigh": -.008, "calf": -.004, "spine_01": -.014, "spine_02": -.006, "pelvis": -.012, "neck": -.004})
# ombros para fora, quadril para dentro
z = k.P[:, 2]; tr = np.isin(k.dom, ["spine_01", "spine_02", "pelvis"])
k.P[tr, 0] *= np.interp(z[tr], [.95, 1.08, 1.18, 1.30], [.92, .88, .90, 1.0]); k.upd()
# ossos só da bruma (encolhem quando ele está deitado: golpes_tisne.depois)
bpy.context.view_layer.objects.active = k.arm; bpy.ops.object.mode_set(mode="EDIT"); eb = k.arm.data.edit_bones
for b, pai, c in [("bruma_costas", "spine_03", V(0, .03, 1.46))] + [("bruma_" + s, "hand_" + s, k.h("hand_" + s)) for s in "lr"]:
    n = eb.new(b); n.head = tuple(c); n.tail = tuple(c + V(0, .06, 0)); n.parent = eb[pai]
bpy.ops.object.mode_set(mode="OBJECT")
man = k.mat("mancha", (.02, .015, .03)); bru = k.mat("bruma", (.10, .06, .18)); sol = k.mat("sol", (1, .62, .08), 3.0)
k.pintar([man], lambda c, d: 0)
def pele(p, off=.003):
    i = k.kd.find(tuple(p))[1]; return k.P[i] + k.N[i] * off, k.N[i]
# ECLIPSE: disco escuro com coroa acesa, no peito virado para o lado de perto, e outro igual do lado de longe (costas viradas: aparece na escápula)
for nm, c, R in (("peito", V(-.085, -.25, 1.415), .066), ("escapula", V(-.10, .25, 1.43), .056)):
    p, q = pele(c); q = un(q * V(1, 1, .4)); lado = un(np.cross(q, [0, 0, 1])); cima = np.cross(lado, q)
    k.peca("coroa_" + nm, anel(p + q * .006, q, R, .0125, 6, 22), sol)
    k.peca("raios_" + nm, [elips(p + q * .008 + (lado * math.cos(a) + cima * math.sin(a)) * R * 1.42, (.011, .011, .011), None, 6, 4) for a in np.linspace(0, 2 * math.pi, 7)[:-1] + .3], sol)
# RACHADURAS: poucas e grossas, uma por parte do corpo, em zigue-zague
k.risco("r1", [V(-.10, -.25, 1.33), V(-.07, -.25, 1.28), V(-.12, -.25, 1.23), V(-.08, -.25, 1.17), V(-.12, -.22, 1.11), V(-.09, -.2, 1.06)], .010, sol)
k.risco("r3", [V(-.3, -.04, 1.33), V(-.3, .00, 1.27), V(-.3, -.05, 1.21), V(-.3, -.01, 1.15)], .009, sol)
k.risco("r4", [V(-.1, -.06, 1.66), V(-.11, -.03, 1.63), V(-.1, -.05, 1.59)], .008, sol)
k.risco("r5", [V(-.04, .25, 1.34), V(-.07, .25, 1.28), V(-.03, .25, 1.21), V(-.06, .25, 1.14)], .009, sol)
for s, sx in (("l", 1), ("r", -1)):
    for b, pts in (("upperarm_", ((.25, 0), (.45, .05), (.62, -.01), (.85, .04))), ("lowerarm_", ((.12, .03), (.35, -.01), (.58, .04), (.85, 0)))):
        a, c = k.h(b + s), k.t(b + s); k.risco("r" + b + s, [a + (c - a) * q + V(sx * o, -.06, .06) for q, o in pts], .009, sol)
    a, c = k.h("thigh_" + s), k.t("thigh_" + s)
    k.risco("rt" + s, [a + (c - a) * q + V(sx * .3, o, 0) for q, o in ((.34, .07), (.44, -.05), (.54, .06), (.68, -.06))], .010, sol)
    k.risco("rt2" + s, [a + (c - a) * q + V(sx * .3, o, 0) for q, o in ((.44, -.05), (.40, -.12), (.46, -.17))], .008, sol)
    a, c = k.h("calf_" + s), k.t("calf_" + s)
    k.risco("rc" + s, [a + (c - a) * q + V(sx * .3, o, 0) for q, o in ((.22, .05), (.34, -.04), (.50, .05))], .009, sol)
# CABEÇA: rosto escuro limpo, olhos acesos em fenda que dão a volta na têmpora (aparecem de perfil), cabelo de chama para trás
hc = V(0, -.065, 1.765)
for sx in (1, -1):
    pts = [pele(V(sx * x, y, zz), .004)[0] for x, y, zz in ((.030, -.20, 1.735), (.052, -.18, 1.742), (.072, -.145, 1.756))]
    k.peca("olho%d" % sx, tubo(np.array(pts), [.008, .015, .013, .004], 6), sol, "head")
def linha_cabelo(u):     # só atrás da testa: alto do crânio e nuca; têmpora, orelha e rosto ficam à mostra
    return (u[2] > .55 and u[1] > -.55) or (u[1] > .40 and u[2] > -.45)
us = em_volta(rng, 24, linha_cabelo)
k.peca("cabelo", mechas(rng, [hc + u * V(.066, .098, .086) + V(0, .010, .004) for u in us], [un(u * .5 + V(0, 1.0, .40)) for u in us], .19, .032, V(0, .05, .38), .28), [bru, sol], "head")
topo = [hc + V(x, y, .080) for x, y in ((0, -.070), (-.032, -.045), (.032, -.045), (0, -.01), (-.03, .03), (.03, .03))]   # topete: a chama sobe da testa
k.peca("topete", mechas(rng, topo, [V(0, .75, 1)] * 6, .19, .034, V(0, .35, .10), .30), [bru, sol], "head")
# BRUMA: o corpo se desfaz em línguas (matéria dele, não pano): poucas e grossas, para não virar ruído
def linguas(nome, osso, pts, dirs, L, r, sobe): k.peca(nome, mechas(rng, pts, dirs, L, r, V(0, .25, sobe), .34), [man, bru], osso)
XZ = ((-.15, 1.52), (-.06, 1.46), (.06, 1.50), (.15, 1.47), (0, 1.38))
linguas("lcostas", "bruma_costas", [pele(V(x, .3, z), -.01)[0] for x, z in XZ], [V(x * 1.5, 1, .25) for x, _ in XZ], .21, .046, .60)
for s in "lr":
    a, c = k.h("lowerarm_" + s), k.t("lowerarm_" + s); e = un(c - a)
    linguas("lbraco" + s, "lowerarm_" + s, [a + (c - a) * q + V(0, .035, .015) for q in (.25, .62)], [V(0, .9, .35) - e * 1.1] * 2, .15, .032, .15)
    a, c = k.h("calf_" + s), k.t("calf_" + s)
    linguas("lperna" + s, "calf_" + s, [a + (c - a) * q + V(0, .050, 0) for q in (.22, .50)], [V(0, 1, .35)] * 2, .15, .036, .40)
# manchas soltas: acompanham os punhos (atrás da mão, no sentido do cotovelo) e as costas
for j, (b, n) in enumerate((("hand_r", 4), ("hand_l", 4), ("spine_03", 5))):
    g = []; s = b[-1]
    for i in range(n):
        u = un(rng.normal(0, 1, 3))
        if j < 2:
            e = un(k.t(b) - k.h("lowerarm_" + s)); u = un(u - e * np.dot(u, e)); c = k.t(b) - e * rng.uniform(-.04, .16) + u * rng.uniform(.095, .14)
        else: c = u * V(.22, .12, .20) + V(0, .33, 1.52)
        g.append(elips(c, np.full(3, [.028, .018, .023, .015, .02][i]), None, 8, 6))
    k.peca("manchas%d" % j, g, man, "bruma_costas" if j == 2 else "bruma_" + s)
k.salvar()
