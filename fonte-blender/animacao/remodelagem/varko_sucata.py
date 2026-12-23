"""Cabeça gigante de sucata da Bocarra, no bicho de cada skin do VARKO. Aproveita o monte de lixo do modelo do lobo e troca a cabeça; a ação
"bocarra" é a mesma (19 quadros a 15 fps: o lixo se junta 0-4, abre a boca 5-7, avança 8, FECHA 9, segura 10-11, desaba 12-18), então a
mordida acerta no mesmo lugar e no mesmo tempo. Cada peça tem um osso só dela, para voar solta.
uso: python varko_sucata.py <modelos/sucatao.blend> <saida.blend> rinoceronte|crocodilo"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
from varko_bichos import espinho
from mathutils import Quaternion, Matrix
ent, sai, bicho = sys.argv[1:4]; abre(ent, "sucatao"); rng = np.random.default_rng(5); arm = M.arm
tira(*[o.name for o in D if o.type == "MESH" and o.name not in ("Corpo", "base", "pescoco")], exceto=("base", "pescoco"))
aco, fer, lona, cin, bor, pano_, oss, bra, pre = (bpy.data.materials.get("sucatao_" + c) or mat(c, (.5, .5, .5)) for c in ("aco", "ferrugem", "lona", "cinza", "borracha", "pano", "osso", "brasa", "preto"))
MT = [aco, fer, lona, cin, bor, pano_, oss, bra, pre]; AC, FE, LO, CI, BO, PA, OS, BR, PR = range(9)
rot = lambda g: (V(1, 0, 0), V(0, math.cos(math.radians(g)), math.sin(math.radians(g))), V(0, -math.sin(math.radians(g)), math.cos(math.radians(g))))
H = V(0, -.05, 1.35); J = H + V(0, .10, -.26); au, ad = rot(-16), rot(30)      # crânio de focinho erguido, mandíbula aberta
P = lambda y, z, x=0, e=au, o=H: o + e[0] * x + e[1] * y + e[2] * z
Q = lambda y, z, x=0: P(y, z, x, ad, J)
cx = lambda c, r, e=au, m=AC: (*caixa(c, e, r, .16), m)
def aro(c, n, R, r, ns=7, nt=18):
    n = un(n); a = un(np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0])); b = np.cross(n, a); VV = [np.asarray(c) + (a * math.cos(u) + b * math.sin(u)) * (R + r * math.cos(v)) + n * r * math.sin(v) for u in np.arange(nt) * 2 * math.pi / nt for v in np.arange(ns) * 2 * math.pi / ns]
    return np.array(VV), [(i * ns + j, ((i + 1) % nt) * ns + j, ((i + 1) % nt) * ns + (j + 1) % ns, i * ns + (j + 1) % ns) for i in range(nt) for j in range(ns)]
def farol(y, z, x, r):
    for s in (1, -1): c = P(y, z, s * x); peca("aro%d" % s, aro(c, (1, 0, 0), r, r * .30), bor, "Root"); peca("farol%d" % s, bola(c, (.035, r * .84, r * .84), 12, 8), bra, "Root")
def dentes(cima, baixo, m, faz): peca("presas", [faz(1, *k, s) for s in (1, -1) for k in cima], m, "Root"); peca("presas_b", [faz(0, *k, s) for s in (1, -1) for k in baixo], m, "Root")
def lingua(): peca("lingua", tubo(cubica(Q(-.1, .10), Q(-.35, .20), Q(-.55, .20), Q(-.76, .08), 8), [.11, .12, .10, .04], 7, .35, (1, 0, 0)), pano_, "Root")
rebites = lambda L: peca("parafusos", [bola(P(y, z, s * x), (.020, .028, .028), 7, 5) for s in (1, -1) for y, z, x in L], bor, "Root")
if bicho == "rinoceronte":
    peca("cranio", [cx(P(.12, .10), (.36, .38, .29), m=LO), cx(P(-.10, .30), (.27, .30, .07), rot(-8), AC), cx(P(.30, .36), (.29, .20, .08), rot(-26), LO)], MT, "Root")
    peca("focinho", [cx(P(-.50, .04), (.29, .36, .23), m=LO), cx(P(-.84, .01), (.27, .10, .21), m=AC), cx(P(-.60, .29), (.19, .26, .06), m=FE), cx(P(-.55, -.17), (.27, .34, .035), m=BO)], MT, "Root")
    peca("chapas", [cx(P(y, z, s * x), (.018, w, a), rot(g), m) for s in (1, -1) for y, z, x, w, a, g, m in ((.16, -.02, .375, .22, .16, -24, AC), (-.36, -.02, .300, .15, .13, -10, FE), (-.66, .02, .300, .10, .13, -20, AC))] + [cx(P(-.86, .06, s * .16), (.050, .035, .040), m=BO) for s in (1, -1)] + [cx(P(-.10, .245, s * .37), (.07, .17, .035), rot(-2), FE) for s in (1, -1)], MT, "Root")
    farol(-.12, .13, .37, .088); rebites(((-.44, .06, .32), (-.28, -.08, .32), (.02, -.12, .40), (.30, .08, .40), (-.60, .10, .32), (-.72, -.06, .32)))
    for nome, K, r in (("chifre", (P(-.60, .30), P(-.80, .48), P(-1.00, .72), P(-.84, 1.04)), [.18, .165, .125, .075, .006]), ("chifre_b", (P(-.16, .34), P(-.26, .46), P(-.32, .58), P(-.24, .74)), [.115, .095, .060, .006])):      # escapamento, cone laranja e a ponta em brasa
        C_ = cubica(*K, 19); R = I(np.linspace(0, 1, 19), np.linspace(0, 1, len(r)), r); d = un(C_[1] - C_[0]); peca(nome, [(*tubo(C_[:7], R[:7], 9), FE), (*tubo(C_[6:12], R[6:12] * .92, 9), PA), (*tubo(C_[11:], R[11:] * .88, 9), BR), (*torno(C_[0], d, [(-.02, R[0]), (-.015, R[0] * 1.18), (.02, R[0] * 1.16), (.03, R[0])], 10), CI)], MT, "Root")
    for s in (1, -1): b = P(.36, .40, s * .24); o = un(V(s * .35, .25, 1.)); peca("orelha%d" % s, [(*tubo([b, b + o * .10, b + o * .26, b + o * .36], [.050, .105, .090, .012], 8, .55, X_), LO), (*tubo([b + o * .08 - V(0, .045, 0), b + o * .18 - V(0, .050, 0), b + o * .29 - V(0, .030, 0)], [.030, .060, .010], 7, .4, X_), PA)], MT, "Root")
    peca("mandibula", [cx(Q(-.38, -.04), (.25, .42, .09), ad, AC), cx(Q(-.30, -.15), (.18, .30, .05), ad, FE), cx(Q(-.02, .02), (.29, .16, .17), ad, LO), cx(Q(-.78, .00), (.22, .06, .11), ad, FE), (*aro(Q(-.02, .02, -.30), (1, 0, 0), .11, .035), BO)], MT, "Root"); lingua()
    dentes([(y, .19) for y in (-.80, -.66, -.52, -.38)], [(y, .18) for y in (-.72, -.58, -.44, -.30)], oss, lambda c, y, x, s: caixa(P(y, -.24, s * x) if c else Q(y, .10, s * x), au if c else ad, (.055, .056, .070), .2))      # dente de herbívoro: bloco quadrado
    G = []      # gola de gomos: placas brancas em leque atrás da cabeça
    for y, r, w in ((.50, .43, .095), (.70, .47, .095), (.90, .45, .085)):
        for a in range(-50, 231, 28): f = math.radians(a); n_ = au[0] * math.cos(f) + au[2] * math.sin(f); l_ = np.cross(au[1], n_); c = P(y, -.04) + n_ * r; e_ = un(au[1] + n_ * .30); G.append((*caixa(c, (l_, e_, np.cross(l_, e_)), (.120, w, .032), .2), LO)); G.append((*caixa(P(y - .10, -.04) + n_ * (r + .012), (l_, au[1], n_), (.112, .030, .034), .2), PA))
    peca("escamas", G, MT, "Root")
else:
    peca("cranio", [cx(P(.14, .05), (.37, .36, .19), m=FE), cx(P(.26, .22), (.27, .24, .07), m=LO), cx(P(-.24, .12), (.30, .20, .11), m=FE)], MT, "Root")
    peca("focinho", [cx(P(-.54, .05), (.23, .36, .095), m=FE), cx(P(-.88, .06), (.19, .16, .085), m=FE), cx(P(-1.02, .08), (.22, .11, .115), m=AC), cx(P(-.48, .155), (.10, .30, .022), m=LO)] + [(*bola(P(-1.02, .20, s * .10), (.062, .072, .050), 9, 6), FE) for s in (1, -1)] + [(*bola(P(-1.06, .225, s * .10), (.028, .030, .026), 7, 5), PR) for s in (1, -1)], MT, "Root")
    peca("chapas", [cx(P(y, z, s * x), (.018, w, a), rot(g), m) for s in (1, -1) for y, z, x, w, a, g, m in ((.18, .02, .375, .20, .13, -4, AC), (-.40, .06, .270, .13, .07, -18, LO), (-.74, .06, .225, .11, .06, -14, AC))], MT, "Root")
    for s in (1, -1): c = P(-.06, .30, s * .22); peca("sobr%d" % s, [(*bola(c, (.135, .19, .125), 10, 7), FE), (*espinho(c + au[2] * .10 + au[1] * .03, au[1], au[2], .07, .10, .16, .4), BO)], MT, "Root"); q = c + X_ * s * .115 - au[1] * .02; peca("aro%d" % s, aro(q, (1, 0, 0), .090, .026), bor, "Root"); peca("farol%d" % s, [(*bola(q, (.040, .078, .078), 12, 8), BR), (*bola(q + X_ * s * .034, (.014, .018, .064), 7, 6), PR)], MT, "Root")      # olho de réptil no alto: farol com a fenda
    rebites(((-.34, .10, .29), (-.48, .02, .29), (.02, .08, .39), (.30, -.04, .39), (-.68, .09, .235), (-.82, .04, .235)))
    peca("escamas_f", [(*espinho(P(y, .175 if y > -.8 else .14, s * .055), au[1], au[2], .055, .040, .060, .3), BO) for s in (1, -1) for y in (-.30, -.44, -.58, -.72)], MT, "Root")
    peca("mandibula", [cx(Q(-.44, -.03), (.21, .46, .070), ad, FE), cx(Q(-.86, -.02), (.17, .14, .065), ad, FE), cx(Q(-.40, -.11), (.15, .40, .045), ad, CI), cx(Q(-.02, .02), (.30, .16, .17), ad, AC), (*aro(Q(-.02, .02, -.31), (1, 0, 0), .11, .035), BO)], MT, "Root"); lingua()
    dentes([(-1.04, .27, .17), (-.90, .16, .165), (-.76, .25, .19), (-.62, .16, .20), (-.48, .23, .21), (-.34, .17, .22)], [(-.92, .25, .135), (-.78, .16, .155), (-.64, .23, .175), (-.50, .15, .185), (-.36, .20, .19)], oss, lambda c, y, L, x, s: tubo([P(y, -.01, s * x), P(y - .02, -.01 - L, s * x * .98)] if c else [Q(y, .02, s * x), Q(y - .02, .02 + L, s * x)], [.060, .046, .004], 6))
    G = [(*aro(V(0, .24, .98), (0, -.45, 1), .43, .105, 8, 20), BO), (*aro(V(0, .42, .66), (0, -.35, 1), .50, .105, 8, 20), BO)]      # dois pneus no pescoço e a crista de escamas descendo as costas
    for y, z, a, w in ((.44, 1.62, 1.00, .10), (.60, 1.44, .75, .12), (.72, 1.20, .45, .13), (.84, .94, .30, .13), (.96, .68, .25, .13)):
        for s in (1, -1): G.append((*espinho((s * .14, y, z), V(0, .5, -1), V(s * .25, 1, a), .25, .080, .115, .7), BO if w > .11 else FE))
    peca("escamas", G, MT, "Root")
# ---------------------------------------------------------------- um osso por pedaço e a ação bocarra (a do lobo, sucatao_anim.py)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
bpy.context.view_layer.objects.active = arm; arm.hide_set(False); arm.hide_viewport = False; bpy.ops.object.mode_set(mode="EDIT")
for b in [b for b in arm.data.edit_bones if b.name.startswith("s_")]: arm.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode="OBJECT")
def comps(me):
    pai = list(range(len(me.vertices)))
    def r(i):
        while pai[i] != i: pai[i] = pai[pai[i]]; i = pai[i]
        return i
    for e in me.edges: pai[r(e.vertices[0])] = r(e.vertices[1])
    d = {}
    for i in range(len(pai)): d.setdefault(r(i), []).append(i)
    return list(d.values())
ped = []      # (osso, centro, tipo)
for o in [o for o in D if o.type == "MESH" and o.name != "Corpo" and o.parent == arm]:
    co = pts(o); o.vertex_groups.clear(); nome = o.name
    if nome in ("pescoco", "base"): gr = [(ids, "ent") for ids in comps(o.data)]
    elif nome == "escamas": cs = comps(o.data); gr = [([i for c in cs[k::6] for i in c], "cab" if bicho == "rinoceronte" else "ent") for k in range(6)] if bicho == "rinoceronte" else [(c, "ent") for c in cs]
    else: gr = [(range(len(co)), "queixo" if nome in ("mandibula", "lingua", "presas_b") else "cab")]
    for j, (ids, tp) in enumerate(gr): b = "s_%s_%d" % (nome, j); ids = [int(i) for i in ids]; o.vertex_groups.new(name=b).add(ids, 1., "REPLACE"); ped.append((b, co[ids].mean(0), tp))
bpy.ops.object.mode_set(mode="EDIT")
for b, c, _ in ped: e = arm.data.edit_bones.new(b); e.head = tuple(c); e.tail = (c[0], c[1], c[2] + .1); e.use_deform = True
bpy.ops.object.mode_set(mode="OBJECT"); H, J = Vector(H), Vector(J)
def lerp(k, g):
    if g <= k[0][0]: return k[0][1]
    for (a, x), (b, y) in zip(k, k[1:]):
        if a <= g <= b: u = (g - a) / (b - a); return tuple(p + (q - p) * u for p, q in zip(x, y))
    return k[-1][1]
#        g: (frente, cima, inclinação (+ = focinho desce), fecha a boca em graus, escala)
FECHA = {"rinoceronte": -7, "crocodilo": 0}[bicho]      # dente em bloco encosta antes
CAB = [(0, (-.35, -1.15, 25, 30, .55)), (1, (-.30, -.95, 22, 34, .65)), (2, (-.22, -.50, 12, 38, .85)), (3, (-.12, -.12, 0, 38, 1.0)), (4, (-.08, .04, -6, 30, 1.0)), (5, (-.16, .10, -14, 4, 1.0)),
       (6, (-.24, .14, -19, -10, 1.0)), (7, (-.27, .13, -20, -14, 1.0)), (8, (.16, -.02, -4, -10, 1.0)), (9, (.60, -.34, 12, 43 + FECHA, 1.0)), (10, (.64, -.38, 15, 41 + FECHA, 1.0)), (11, (.62, -.36, 13, 43 + FECHA, 1.0)), (12, (.56, -.38, 14, 34, 1.0)), (18, (.50, -.45, 22, 20, 1.0))]
act = bpy.data.actions.new("bocarra"); arm.animation_data_create(); arm.animation_data.action = act; PB = arm.pose.bones; NQ = 19; rd = {b: rng.uniform(0, 1, 6) for b, *_ in ped}
pel = PB["pelvis"]; pel.keyframe_insert("location", frame=1); pel.keyframe_insert("location", frame=2 * NQ - 1)
for q in range(NQ):
    f = 2 * q + 1; df, du, inc, fe, esc = lerp(CAB, q); A0 = Matrix.Translation(H + Vector((0, -df, du))) @ Matrix.Rotation(math.radians(inc), 4, "X") @ Matrix.Scale(esc, 4) @ Matrix.Translation(-H)
    MQ = A0 @ Matrix.Translation(J) @ Matrix.Rotation(math.radians(-fe), 4, "X") @ Matrix.Translation(-J)
    for b, c, tp in ped:
        r = rd[b]; c = Vector(c); g = -(r[0] * .5)
        if tp == "ent":      # pescoço: monta de baixo para cima e acompanha a cabeça conforme a altura
            k = min(1.0, max(0.0, (q - 2.6 * c.z / 1.2 + 1.0 + g) / 1.2)); w = max(0.0, min(1.0, (c.z - .10) / 1.0)) ** 1.4; alvo = c + Vector((0, -df * w, du * w * .8)); chao = Vector((c.x + (r[1] - .5) * .3, c.y + (r[2] - .5) * 1.3, .07))
            p = chao.lerp(alvo, k) + Vector((0, 0, math.sin(math.pi * k) * .22)); s = .55 + .45 * k if q or k else .5; p.z = max(.10 + .10 * r[5], p.z); R = Quaternion(Vector((r[1] - .5, r[2] - .5, r[3] - .5)), (1 - k) * 4.0)
        else:
            A = A0 if tp == "cab" else MQ; k = min(1.0, max(0.0, (q + .6 - r[0] * 1.2) / 2.6)); p = A @ c; R = A.to_quaternion(); s = esc
            if k < 1: p = p + Vector(((r[1] - .5) * .5, (r[2] - .5) * .9, (r[3] - .7) * .5)) * (1 - k); p.z = max(.12, p.z); R = Quaternion((r[1] - .5, r[2] - .5, r[4] - .5), (1 - k) * 2.5) @ R
        if q > 11:      # desaba: cada pedaço cai no seu tempo, quica e some
            u = max(0.0, (q - 11.3 - r[4] * 1.6)) / 15.0; v = Vector(((r[1] - .5) * .8, -(r[2] - .35) * 2.2, .6 + r[3] * 1.2)); z = p.z + v.z * u - 7.5 * u * u; p = Vector((p.x + v.x * u, p.y + v.y * u, max(.07, z)))
            R = Quaternion(Vector((r[5] - .5, r[1] - .5, r[2] - .5)), u * 9) @ R; s *= max(0.0, 1 - max(0.0, q - 13.5 - r[3] * 1.5) / 3.2) * (1 - .25 * min(1, u * 5))
        R0 = arm.data.bones[b].matrix_local; X = Matrix.Translation(p) @ R.normalized().to_matrix().to_4x4() @ Matrix.Scale(max(s, 1e-4), 4) @ Matrix.Translation(-c); pb = PB[b]; pb.rotation_mode = "QUATERNION"; pb.location, pb.rotation_quaternion, pb.scale = (R0.inverted() @ X @ R0).decompose()
        for d in ("location", "rotation_quaternion", "scale"): pb.keyframe_insert(d, frame=f, group=b)
for k in list(act.keys()): del act[k]
act["chao"] = "livre"; act["evento"] = {"abre": 5, "morde": 9, "desaba": 12}; act.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sai), compress=True); print("SUCATA OK", len(ped), "pedaços")
