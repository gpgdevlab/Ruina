"""QUIMERA, o Colosso de Cinco Feras: cinco feras-máquina, uma de cada mundo, encaixadas em volta de um estilhaço.
Tronco e cabeça = grifo de Aureon (marfim e ouro); braço direito = chifrudo de Karvan (vermelho, morde o cabo da espada);
braço esquerdo = lobo de Nocthera (gelo); perna direita = couraçado de Ossara (ocre); perna esquerda = leviatã de Selvara (verde).
Usa o esqueleto e as ações de outro lutador de espada; cada peça é rígida e presa a UM osso, como num robô de verdade.
uso: python quimera_build.py <modelos/vaelor.blend> <saida/quimera.blend>      (python com o bpy instalado)
"""
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector, Matrix

BASE, SAIDA = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=BASE)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
V = lambda *a: Vector(a)
H = lambda b: arm.data.bones[b].head_local.copy()
T = lambda b: arm.data.bones[b].tail_local.copy()

# a espada nova fica no mesmo lugar e no mesmo plano da antiga, senão os golpes prontos não batem
lam = bpy.data.objects["lamina"]; p = np.array([v.co[:] for v in lam.data.vertices]); cab = np.array([v.co[:] for v in bpy.data.objects["cabo"].data.vertices])
PEGA = Vector(cab.mean(0)); u_, s_, vt = np.linalg.svd(p - p.mean(0)); FIO = Vector(vt[0]); CHATO = Vector(vt[2])
if FIO.dot(Vector(p.mean(0)) - PEGA) < 0: FIO = -FIO
for o in [o for o in bpy.data.objects if o.type == "MESH"]: bpy.data.objects.remove(o, do_unlink=True)

# ================================================================ materiais (a cor final vem das rampas de pxchar_quimera.py)
MAT = {}
def mat(nome, cor, luz=0.0):
    m = bpy.data.materials.new("quimera_" + nome); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1); b.inputs["Roughness"].default_value = 0.5
    if luz: b.inputs["Emission Color"].default_value = (*cor, 1); b.inputs["Emission Strength"].default_value = luz
    MAT[nome] = m
for n, c in dict(marfim=(.85, .80, .70), ouro=(.85, .58, .16), aco=(.10, .11, .16), prata=(.55, .60, .70), vermelho=(.70, .12, .08),
                 gelo=(.20, .45, .60), ocre=(.82, .52, .14), verde=(.12, .48, .26)).items(): mat(n, c)
for n, c, l in [("cristal", (.70, .35, 1.0), 3.0), ("ambar", (1, .70, .15), 3.0), ("jade", (.3, 1, .6), 3.0), ("ciano", (.3, .95, 1), 3.0), ("energia", (.80, .55, 1), 3.0)]: mat(n, c, l)


# ================================================================ peças
class Eixo:
    """referencial de uma peça: f = para a frente dela, u = para cima dela, s = para o lado"""
    def __init__(s, o, f, u=V(0, 0, 1)):
        s.o, s.f = Vector(o), Vector(f).normalized(); s.u = (Vector(u) - s.f * Vector(u).dot(s.f)).normalized(); s.s = s.f.cross(s.u)
    def p(s, f, u, l=0.0): return s.o + s.f * f + s.u * u + s.s * l


def por(nome, osso, bm, m, chanfro=0.0):
    if chanfro: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=chanfro, segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); me.materials.append(MAT[m])
    o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); o.parent = arm
    g = o.vertex_groups.new(name=osso); g.add(range(len(me.vertices)), 1.0, "REPLACE")
    md = o.modifiers.new("arm", "ARMATURE"); md.object = arm
    return o


def perfil(nome, osso, e, pts, larg, m, ch=0.008, l=0.0, fino=1.0):
    """silhueta desenhada de lado (f, u) com espessura; fino < 1 estreita a ponta da frente"""
    bm = bmesh.new(); fs = [a for a, _ in pts]; f0, f1 = min(fs), max(fs)
    w = lambda f: larg * (1 + (fino - 1) * (f - f0) / max(1e-6, f1 - f0))
    a = [bm.verts.new(e.p(f, u, l + w(f))) for f, u in pts]; b = [bm.verts.new(e.p(f, u, l - w(f))) for f, u in pts]; n = len(pts)
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    return por(nome, osso, bm, m, ch)


def caixa(nome, osso, e, c, meio, m, ch=0.012, ponta=(1, 1)):
    """bloco: c e meio em (f, u, lado); ponta = escala (u, lado) da face da frente"""
    bm = bmesh.new(); vs = {}
    for a in (-1, 1):
        for b in (-1, 1):
            for d in (-1, 1):
                k = ponta if a > 0 else (1, 1); vs[a, b, d] = bm.verts.new(e.p(c[0] + a * meio[0], c[1] + b * meio[1] * k[0], c[2] + d * meio[2] * k[1]))
    for q in (((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)), ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)),
              ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)), ((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))): bm.faces.new([vs[k] for k in q])
    return por(nome, osso, bm, m, ch)


def tubo(nome, osso, a, b, r0, r1, m, n=10):
    bm = bmesh.new(); d = Vector(b) - Vector(a)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r0, radius2=max(r1, 1e-4), depth=d.length, matrix=Matrix.Translation((Vector(a) + Vector(b)) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
    return por(nome, osso, bm, m)


def bola(nome, osso, c, r, m):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(c)); return por(nome, osso, bm, m)


# ================================================================ TRONCO: o grifo de Aureon
tr = Eixo(H("spine_03") + V(0, 0, .06), V(0, -1, 0)); b3 = "spine_03"
caixa("peito", b3, tr, (.0, .075, 0), (.165, .135, .215), "marfim", .035, (.86, .80))
caixa("costas", b3, tr, (-.175, .09, 0), (.06, .12, .15), "aco", .02)
caixa("gola", b3, tr, (-.02, .222, 0), (.11, .030, .13), "aco", .012, (1, .7))
# a cara do grifo no peito: testa, bico e olhos; o estilhaço brilha na testa
perfil("grifo_testa", b3, tr, [(.12, .215), (.235, .195), (.300, .110), (.265, .055), (.12, .04)], .135, "marfim", .014, 0, .55)
perfil("grifo_bico", b3, tr, [(.13, .070), (.290, .078), (.395, .010), (.400, -.090), (.335, -.045), (.13, -.080)], .100, "ouro", .010, 0, .36)
perfil("grifo_boca", b3, tr, [(.13, -.070), (.300, -.055), (.300, -.105), (.13, -.130)], .080, "aco", .008, 0, .5)
for l in (-1, 1):
    caixa("grifo_olho%d" % l, b3, tr, (.225, .105, l * .100), (.040, .018, .020), "cristal", .004)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1, matrix=Matrix.Translation(tr.p(.225, .205)) @ Matrix.Diagonal((.056, .056, .072, 1))); por("estilhaco", b3, bm, "cristal")
# asas: três lâminas de cada lado, para cima e para trás
for l in (-1, 1):
    for i, (c, a) in enumerate([(.66, 34), (.58, 8), (.44, -20)]):
        d = V(l * .26, math.cos(math.radians(a)), math.sin(math.radians(a))); e = Eixo(tr.p(-.20, .15 - i * .05, l * .10), d, V(0, -.6, 1))
        perfil("asa%d_%d" % (l, i), b3, e, [(-.04, -.045), (.02, .062), (c * .66, .066), (c, -.014), (c * .55, -.060)], .014, "marfim", .004)
        perfil("asab%d_%d" % (l, i), b3, e, [(-.02, -.066), (.02, -.026), (c * .60, -.030), (c * .93, -.028), (c * .52, -.084)], .016, "ouro", .003)
# cintura: anéis de aço, depois a bacia
for i, (b, z, r) in enumerate([("spine_02", .055, .120), ("spine_02", .0, .108), ("spine_01", .035, .112)]):
    c = H(b) + V(0, -.012, z); tubo("cint%d" % i, b, c - V(0, 0, .026), c + V(0, 0, .026), r, r * 1.04, "prata" if i == 1 else "aco", 12)
pv = Eixo(H("pelvis") + V(0, -.012, .0), V(0, -1, 0))
caixa("bacia", "pelvis", pv, (0, .015, 0), (.115, .068, .155), "marfim", .022)
perfil("fivela", "pelvis", pv, [(.09, .085), (.150, .070), (.158, -.03), (.115, -.125), (.09, -.06)], .062, "ouro", .010)
caixa("fivela_luz", "pelvis", pv, (.156, .025, 0), (.010, .022, .026), "cristal", .004)
for l in (-1, 1): perfil("saia%d" % l, "thigh_" + ("l" if l > 0 else "r"), pv, [(-.10, .055), (.10, .055), (.115, -.055), (.02, -.150), (-.10, -.080)], .018, "marfim", .008, -l * .178)

# ================================================================ CABEÇA
hd = Eixo(H("head") + V(0, -.015, .035), V(0, -1, 0)); tubo("pescoco", "neck_01", H("neck_01") - V(0, 0, .05), T("neck_01"), .058, .052, "aco")
perfil("elmo", "head", hd, [(-.120, -.060), (-.130, .070), (-.075, .140), (.050, .145), (.120, .095), (.125, .045), (.03, .020), (.02, -.075), (-.06, -.095)], .104, "marfim", .022, 0, .84)
perfil("rosto", "head", hd, [(.0, .030), (.110, .030), (.122, -.045), (.095, -.110), (.0, -.095)], .078, "aco", .012, 0, .72)
perfil("queixo", "head", hd, [(.045, -.055), (.128, -.050), (.136, -.078), (.098, -.125), (.03, -.112)], .056, "prata", .008, 0, .7)
caixa("visor", "head", hd, (.066, .010, 0), (.064, .024, .098), "cristal", .005, (1, .76))
perfil("testeira", "head", hd, [(.02, .062), (.02, .112), (.110, .118), (.190, .062), (.120, .046)], .070, "ouro", .008, 0, .25)
perfil("crista", "head", hd, [(.125, .085), (.120, .150), (.02, .185), (-.18, .215), (-.10, .150), (.0, .135)], .013, "ouro", .004)
for l in (-1, 1):
    a = hd.p(-.030, .012, l * .095); tubo("disco%d" % l, "head", a, a + hd.s * l * .032, .052, .046, "prata", 10); tubo("disco_c%d" % l, "head", a, a + hd.s * l * .042, .026, .022, "cristal", 8)
    perfil("antena%d" % l, "head", hd, [(-.045, .040), (-.010, .045), (-.090, .190), (-.150, .235)], .010, "ouro", .003, l * .120)


# ================================================================ cabeças de fera (punhos e pés), desenhadas de perfil
def fera(nome, osso, e, k, cor, olho, tipo):
    q = lambda pts: [(a * k, b * k) for a, b in pts]; pf = lambda n, pts, w, m, ch=.007, l=0.0, fino=1.0: perfil(nome + n, osso, e, q(pts), w * k, m, ch * k, l * k, fino)
    pf("goela", [(-.06, -.050), (-.06, .02), (.12, .015), (.12, -.045)], .062, "aco")
    if tipo == "chifrudo":
        pf("cranio", [(-.13, -.055), (-.13, .085), (-.02, .125), (.075, .098), (.125, .062), (.205, .058), (.222, .015), (.195, -.012), (.03, -.012), (-.02, -.055)], .096, cor, .014, 0, .70)
        pf("queixo", [(-.07, -.045), (.02, -.040), (.165, -.036), (.180, -.062), (.120, -.098), (-.05, -.100)], .074, cor, .010, 0, .70)
        pf("chifre", [(.090, .070), (.185, .050), (.205, .140), (.180, .270), (.110, .170)], .030, "marfim", .006, 0, .6)
        pf("chifre2", [(-.02, .105), (.055, .095), (.055, .200), (-.005, .165)], .024, "marfim", .005)
        for l in (-1, 1): pf("aba%d" % l, [(-.145, -.03), (-.10, .10), (-.185, .175), (-.215, .03)], .014, "ouro", .004, l * .088)
    elif tipo == "lobo":
        pf("cranio", [(-.13, -.055), (-.13, .075), (-.02, .105), (.065, .080), (.215, .030), (.228, -.004), (.200, -.016), (.03, -.012), (-.02, -.055)], .090, cor, .012, 0, .50)
        pf("queixo", [(-.07, -.045), (.02, -.036), (.185, -.036), (.180, -.062), (.05, -.095), (-.05, -.098)], .064, cor, .009, 0, .55)
        for l in (-1, 1):
            pf("orelha%d" % l, [(-.055, .070), (.030, .085), (-.045, .215), (-.100, .130)], .018, cor, .005, l * .058)
            pf("juba%d" % l, [(-.10, -.070), (-.07, .070), (-.245, .115), (-.180, .035), (-.255, -.005), (-.180, -.040)], .014, "prata", .004, l * .086)
    elif tipo == "couracado":
        pf("cranio", [(-.15, -.080), (-.15, .080), (-.06, .110), (.05, .100), (.110, .062), (.200, .060), (.232, .020), (.228, -.030), (.02, -.030), (-.02, -.080)], .100, cor, .014, 0, .72)
        pf("queixo", [(-.10, -.060), (.02, -.058), (.185, -.058), (.180, -.088), (-.10, -.088)], .092, cor, .006, 0, .80)
        for i, (a, h) in enumerate([(-.125, .122), (-.065, .132), (-.005, .122), (.055, .102)]): pf("placa%d" % i, [(a - .022, h - .080), (a - .030, h), (a + .022, h + .006), (a + .034, h - .070)], .108 - i * .006, "aco", .006)
    elif tipo == "leviata":
        pf("cranio", [(-.15, -.080), (-.15, .070), (-.04, .105), (.055, .088), (.100, .042), (.225, .040), (.262, -.002), (.255, -.030), (.02, -.030), (-.02, -.080)], .088, cor, .012, 0, .58)
        pf("queixo", [(-.10, -.060), (.02, -.056), (.205, -.056), (.195, -.088), (-.10, -.088)], .078, cor, .006, 0, .62)
        pf("barbatana", [(-.13, .055), (.02, .075), (-.055, .150), (-.190, .215), (-.165, .120)], .012, "gelo", .004)
        for l in (-1, 1): pf("nadadeira%d" % l, [(-.09, -.045), (-.03, .040), (-.165, .085), (-.255, .045), (-.180, -.010)], .010, "gelo", .003, l * .094)
    alto = {"chifrudo": (.062, .070), "lobo": (.050, .055), "couracado": (.070, .052), "leviata": (.062, .052)}[tipo]
    for l in (-1, 1):
        caixa(nome + "olho%d" % l, osso, e, (alto[0] * k, alto[1] * k, l * .080 * k), (.034 * k, .019 * k, .016 * k), olho, .004 * k)
    if tipo in ("couracado", "leviata"):       # presas para fora da boca
        for a, b in ((.195, .070), (.125, .080)):
            for l in (-1, 1): tubo(nome + "presa%d%d" % (a * 1000, l), osso, e.p(a * k, -.018 * k, l * b * k * .92), e.p((a + .006) * k, -.082 * k, l * b * k * .98), .017 * k, .003, "marfim", 5)
    else:
        for i in range(3):
            for l in (-1, 1): tubo(nome + "dente%d%d" % (i, l), osso, e.p((.085 + i * .045) * k, .0, l * (.056 - i * .008) * k), e.p((.090 + i * .045) * k, -.046 * k, l * (.056 - i * .008) * k), .013 * k, .002, "marfim", 5)


# ================================================================ BRAÇOS
for s, l, cor, olho, tipo in [("r", -1, "vermelho", "ambar", "chifrudo"), ("l", 1, "gelo", "jade", "lobo")]:
    ub, lb, hb = "upperarm_" + s, "lowerarm_" + s, "hand_" + s; o, c, m = H(ub), H(lb), H(hb)
    bola("junta_o" + s, ub, o, .072, "aco"); tubo("braco" + s, ub, o.lerp(c, .12), c, .058, .052, "prata"); bola("cotovelo" + s, lb, c, .064, "aco")
    eo = Eixo(o + V(l * .035, 0, .035), V(0, -1, 0))                               # ombreira: concha com friso de ouro e ponta
    perfil("ombreira" + s, ub, eo, [(-.135, -.075), (-.145, .045), (-.06, .115), (.06, .115), (.145, .045), (.135, -.075), (.05, -.110), (-.05, -.110)], .076, cor, .026)
    perfil("ombro_fr" + s, ub, eo, [(-.150, -.090), (-.155, -.050), (.155, -.050), (.150, -.090), (.05, -.128), (-.05, -.128)], .082, "ouro", .008)
    caixa("ombro_luz" + s, ub, eo, (0, .030, l * .078), (.045, .018, .008), olho, .004)
    f = m - c; e = Eixo(c, f)                                                      # antebraço que engrossa até o punho
    caixa("ante" + s, lb, e, (f.length * .56, 0, 0), (f.length * .46, .068, .068), cor, .016, (1.36, 1.30))
    caixa("ante_fr" + s, lb, e, (f.length * .98, 0, 0), (.022, .100, .096), "ouro", .008); caixa("ante_ca" + s, lb, e, (f.length * .5, .074, 0), (.080, .016, .034), "prata", .006)
    fe = Eixo(m + e.f * .125, f)
    if s == "r": bola("munheca", hb, m + e.f * .02, .070, "aco"); fe = Eixo(m + e.f * .050 + FIO * .085, FIO * .85 + e.f * .15, V(0, 0, 1)); BOCA = fe.p(.09, -.026)
    fera("fera_" + s + "_", hb, fe, 1.16 if s == "r" else 1.08, cor, olho, tipo)

# ================================================================ PERNAS
for s, l, cor, olho, tipo in [("r", -1, "ocre", "ciano", "couracado"), ("l", 1, "verde", "ambar", "leviata")]:
    tb, cb, fb = "thigh_" + s, "calf_" + s, "foot_" + s; q, j, t = H(tb), H(cb), H(fb)
    bola("quadril" + s, tb, q, .080, "aco"); tubo("femur" + s, tb, q, j, .070, .060, "prata"); bola("joelho" + s, cb, j, .070, "aco")
    e = Eixo(q, j - q, V(0, -1, 0)); caixa("coxa" + s, tb, e, ((j - q).length * .50, .012, 0), (.135, .078, .082), cor, .020, (.86, .86))
    ec = Eixo(j, t - j, V(0, -1, 0)); L = (t - j).length
    caixa("canela" + s, cb, ec, (L * .56, -.004, 0), (L * .40, .078, .078), cor, .018, (1.30, 1.24))
    perfil("joelheira" + s, cb, ec, [(-.075, .040), (-.045, .110), (.060, .122), (.120, .085), (.06, .055)], .056, "prata", .010)
    caixa("canela_fr" + s, cb, ec, (L * .93, 0, 0), (.022, .106, .102), "prata", .008); caixa("canela_luz" + s, cb, ec, (L * .55, .090, 0), (.062, .010, .018), olho, .004)
    fera("fera_p" + s + "_", fb, Eixo(V(t.x, t.y - .035, .092), V(l * .10, -1, 0)), 1.06, cor, olho, tipo)

# ================================================================ ESPADA (na boca do chifrudo)
hb = "hand_r"; e = Eixo(BOCA, FIO, FIO.cross(CHATO))
tubo("esp_cabo", hb, e.p(-.05, 0), e.p(.12, 0), .020, .020, "aco", 8)
perfil("esp_guarda", hb, e, [(.09, -.075), (.135, -.082), (.160, 0), (.135, .082), (.09, .075)], .026, "ouro", .006)
perfil("esp_nucleo", hb, e, [(.13, -.030), (.80, -.024), (.87, 0), (.80, .024), (.13, .030)], .013, "prata", .003)
perfil("esp_fio", hb, e, [(.14, -.066), (.30, -.054), (.80, -.060), (.98, 0), (.80, .060), (.30, .054), (.14, .066)], .006, "energia", .002)
caixa("esp_gema", hb, e, (.118, 0, 0), (.026, .026, .032), "cristal", .006)
arm.scale = (1.06, 1.06, 1.06)      # um colosso: maior que os outros
arm.name = "Quimera"
bpy.ops.wm.save_as_mainfile(filepath=SAIDA, compress=True); print("OK", SAIDA, len([o for o in bpy.data.objects if o.type == "MESH"]), "pecas")
