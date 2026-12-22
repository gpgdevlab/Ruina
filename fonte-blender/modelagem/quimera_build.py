"""QUIMERA: feras-máquina de mundos diferentes encaixadas em volta de um estilhaço.
Tronco, cabeça e asas = grifo de Aureon (marfim e ouro). Os braços e as pernas mudam conforme a opção (OPCOES, abaixo);
a pantera é a da Savana da Aurora Roxa, de Selvara. Quem está no braço direito segura a espada na boca.
Usa o esqueleto e as ações de outro lutador de espada; cada peça é rígida e presa a UM osso, como num robô de verdade.
uso: python quimera_build.py <modelos/vaelor.blend> <saida/quimera.blend> <A|B|C>      (python com o bpy instalado)
"""
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector, Matrix

BASE, SAIDA, OPC = sys.argv[-3:]
# (fera, cor, luz dos olhos) de: braço direito (o da espada), braço esquerdo, perna direita, perna esquerda
PANTERA, GRIFO = ("pantera", "noite", "magenta"), ("grifo", "marfim", "cristal")
OPCOES = {
    "A": [PANTERA, PANTERA, GRIFO, GRIFO],                                                                       # só pantera e grifo
    "B": [PANTERA, ("touro", "vermelho", "ambar"), ("lobo", "gelo", "jade"), ("naja", "ocre", "ciano")],         # cinco feras
    "C": [("dragao", "vermelho", "ambar"), PANTERA, PANTERA, PANTERA],                                           # dragão, pantera e grifo
}[OPC]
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
                 gelo=(.20, .45, .60), noite=(.10, .08, .20), ocre=(.82, .52, .14), verde=(.12, .48, .26)).items(): mat(n, c)
for n, c, l in [("cristal", (.70, .35, 1.0), 3.0), ("ambar", (1, .70, .15), 3.0), ("jade", (.3, 1, .6), 3.0), ("ciano", (.3, .95, 1), 3.0), ("energia", (.80, .55, 1), 3.0), ("magenta", (1, .25, .8), 3.0)]: mat(n, c, l)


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


# ================================================================ cabeças de fera, desenhadas de perfil (punhos e canelas)
def fera(nome, osso, e, k, cor, olho, tipo):
    q = lambda pts: [(a * k, b * k) for a, b in pts]
    pf = lambda n, pts, w, m, ch=.007, l=0.0, fino=1.0: perfil(nome + n, osso, e, q(pts), w * k, m, ch * k, l * k, fino)
    par = lambda n, pts, w, m, ch, l: [pf(n + str(x), pts, w, m, ch, l * x) for x in (-1, 1)]
    pf("goela", [(-.06, -.055), (-.06, .02), (.13, .015), (.13, -.050)], .060, "aco")
    olho_, presas = (.060, .058, .082), [(.150, .046, .070), (.105, .056, .040)]
    if tipo == "pantera":        # crânio redondo, focinho curto, orelha redonda, presas grandes; só o olho brilha
        pf("cranio", [(-.140, -.060), (-.155, .035), (-.105, .110), (-.010, .128), (.060, .100), (.098, .056), (.170, .048), (.196, .018), (.188, -.018), (.03, -.012), (-.02, -.060)], .100, cor, .022, 0, .66)
        pf("focinho", [(.150, .052), (.200, .034), (.206, .008), (.165, .012)], .034, "aco", .005)
        pf("queixo", [(-.08, -.050), (.02, -.048), (.150, -.050), (.160, -.074), (.100, -.108), (-.05, -.112)], .076, cor, .014, 0, .66)
        par("orelha", [(-.110, .080), (-.135, .175), (-.085, .225), (-.025, .180), (-.010, .095)], .024, cor, .008, .066)
        par("risco", [(-.150, -.030), (-.060, .000), (-.060, -.014), (-.140, -.046)], .006, olho, .002, .100)
        olho_, presas = (.048, .062, .084), [(.158, .040, .092), (.090, .060, .046)]
    elif tipo == "dragao":       # focinho longo, narina alta, chifres para trás e gola de espinhos
        pf("cranio", [(-.150, -.060), (-.150, .070), (-.030, .118), (.060, .086), (.190, .058), (.245, .082), (.280, .040), (.268, -.012), (.03, -.012), (-.02, -.060)], .098, cor, .013, 0, .56)
        pf("queixo", [(-.08, -.048), (.02, -.044), (.235, -.044), (.225, -.072), (.090, -.100), (.050, -.165), (.0, -.108), (-.06, -.108)], .072, cor, .009, 0, .60)
        par("chifre", [(-.030, .095), (.030, .112), (-.080, .200), (-.290, .250), (-.150, .150)], .018, "ouro", .005, .058)
        par("gola", [(-.110, -.080), (-.080, .080), (-.250, .130), (-.170, .050), (-.280, .010), (-.175, -.020), (-.235, -.090)], .013, "ouro", .004, .094)
        pf("crista", [(.050, .085), (.100, .070), (.080, .140), (.010, .165), (-.020, .110)], .012, "ouro", .004); olho_, presas = (.052, .062, .082), [(.225, .046, .066), (.160, .056, .040), (.100, .062, .040)]
    elif tipo == "touro":        # testa larga, focinho quadrado com argola e chifres grandes para a frente
        pf("cranio", [(-.140, -.060), (-.150, .085), (-.030, .135), (.070, .105), (.150, .050), (.215, .046), (.222, -.030), (.03, -.030), (-.02, -.060)], .108, cor, .018, 0, .70)
        pf("queixo", [(-.08, -.052), (.02, -.052), (.190, -.052), (.180, -.092), (-.05, -.108)], .082, cor, .012, 0, .72)
        par("chifre", [(-.060, .090), (.0, .070), (.105, .110), (.200, .205), (.225, .320), (.140, .215), (.010, .170)], .024, "marfim", .008, .118)
        pf("argola", [(.205, .004), (.250, -.010), (.250, -.070), (.215, -.076), (.232, -.052), (.232, -.022)], .030, "ouro", .004); olho_, presas = (.070, .068, .092), []
    elif tipo == "lobo":
        pf("cranio", [(-.13, -.055), (-.14, .070), (-.03, .112), (.055, .090), (.100, .046), (.215, .034), (.236, .004), (.215, -.016), (.03, -.012), (-.02, -.055)], .092, cor, .013, 0, .50)
        pf("queixo", [(-.07, -.045), (.02, -.040), (.185, -.040), (.180, -.066), (.05, -.098), (-.05, -.100)], .064, cor, .009, 0, .55)
        par("orelha", [(-.055, .080), (.020, .095), (-.045, .235), (-.100, .140)], .018, cor, .005, .058)
        par("juba", [(-.10, -.090), (-.06, .080), (-.245, .125), (-.180, .035), (-.265, -.005), (-.180, -.045)], .014, "prata", .004, .088); olho_ = (.052, .056, .076)
    elif tipo == "naja":         # capuz aberto e presas finas
        pf("cranio", [(-.12, -.045), (-.12, .050), (-.02, .088), (.080, .066), (.190, .026), (.204, -.006), (.185, -.020), (.03, -.014)], .080, cor, .014, 0, .60)
        pf("queixo", [(-.08, -.040), (.02, -.046), (.160, -.046), (.150, -.068), (-.06, -.084)], .066, cor, .008, 0, .60)
        caixa(nome + "capuz", osso, e, (-.115 * k, -.010 * k, 0), (.020 * k, .165 * k, .150 * k), cor, .030 * k); caixa(nome + "capuz_f", osso, e, (-.092 * k, -.030 * k, 0), (.006 * k, .110 * k, .100 * k), "aco", .020 * k)
        olho_, presas = (.066, .040, .066), [(.150, .040, .105)]
    elif tipo == "grifo":        # o mesmo bico do peito, menor
        pf("cranio", [(-.13, -.050), (-.14, .060), (-.03, .110), (.070, .085), (.110, .020), (.03, -.012), (-.02, -.050)], .084, cor, .014, 0, .70)
        pf("bico", [(.050, .072), (.150, .062), (.225, .0), (.228, -.075), (.180, -.040), (.050, -.020)], .056, "ouro", .008, 0, .40); pf("queixo", [(-.07, -.040), (.150, -.046), (.120, -.078), (-.05, -.090)], .050, "ouro", .007, 0, .6)
        par("penas", [(-.08, -.050), (-.05, .080), (-.235, .150), (-.180, .070), (-.260, .040), (-.180, .0)], .014, "ouro", .004, .078); olho_, presas = (.040, .052, .070), []
    for l in (-1, 1):
        caixa(nome + "olho%d" % l, osso, e, (olho_[0] * k, olho_[1] * k, l * olho_[2] * k), (.034 * k, (.013 if tipo == "pantera" else .018) * k, .014 * k), olho, .004 * k)
        for i, (a, b, c) in enumerate(presas): tubo(nome + "presa%d%d" % (i, l), osso, e.p(a * k, -.004 * k, l * b * k), e.p((a + .010) * k, -c * k, l * b * k), .016 * k, .002, "marfim", 5)


def pata(nome, osso, bola_, e, k, cor, garra, ave=False):
    """pé de bicho: peito do pé, três dedos e uma garra em cada"""
    q = lambda pts: [(a * k, b * k) for a, b in pts]
    perfil(nome + "pe", osso, e, q([(-.110, -.088), (-.125, -.020), (-.070, .070), (.040, .060), (.125, -.010), (.135, -.088)]), .078 * k, cor, .016 * k, 0, 1.12)
    for i, l in enumerate((-.070, 0, .070)):
        x = .02 if l == 0 else 0
        perfil(nome + "dedo%d" % i, bola_, e, q([(.085, -.088), (.090, -.018), (.150 + x, .004), (.205 + x, -.030), (.215 + x, -.088)]), .032 * k, "ouro" if ave else cor, .010 * k, l * k)
        perfil(nome + "garra%d" % i, bola_, e, q([(.190 + x, -.035), (.235 + x, -.030), (.285 + x, -.088), (.215 + x, -.078)]), .014 * k, garra, .003 * k, l * k, .4)
    perfil(nome + "espora", osso, e, q([(-.105, -.030), (-.110, -.075), (-.190, -.088), (-.150, -.045)]), .016 * k, garra, .003 * k)


# ================================================================ BRAÇOS
ESCURAS = ("noite",)          # nas feras escuras o friso é claro, para a peça não sumir no contorno
for s, l, (tipo, cor, olho) in [("r", -1, OPCOES[0]), ("l", 1, OPCOES[1])]:
    ub, lb, hb = "upperarm_" + s, "lowerarm_" + s, "hand_" + s; o, c, m = H(ub), H(lb), H(hb)
    bola("junta_o" + s, ub, o, .072, "aco"); tubo("braco" + s, ub, o.lerp(c, .12), c, .058, .052, "prata"); bola("cotovelo" + s, lb, c, .064, "aco")
    eo = Eixo(o + V(l * .035, 0, .035), V(0, -1, 0))                               # ombreira: concha com friso de ouro e ponta
    perfil("ombreira" + s, ub, eo, [(-.135, -.075), (-.145, .045), (-.06, .115), (.06, .115), (.145, .045), (.135, -.075), (.05, -.110), (-.05, -.110)], .076, cor, .026)
    perfil("ombro_fr" + s, ub, eo, [(-.150, -.090), (-.155, -.050), (.155, -.050), (.150, -.090), (.05, -.128), (-.05, -.128)], .082, "ouro", .008)
    caixa("ombro_luz" + s, ub, eo, (0, .030, l * .078), (.045, .018, .008), olho, .004)
    f = m - c; e = Eixo(c, f)                                                      # antebraço que engrossa até o punho
    caixa("ante" + s, lb, e, (f.length * .56, 0, 0), (f.length * .46, .068, .068), cor, .016, (1.36, 1.30))
    caixa("ante_fr" + s, lb, e, (f.length * .98, 0, 0), (.022, .100, .096), "ouro", .008); caixa("ante_ca" + s, lb, e, (f.length * .5, .074, 0), (.080, .016, .034), "ouro" if cor in ESCURAS else "prata", .006)
    fe = Eixo(m + e.f * .125, f)
    if s == "r": bola("munheca", hb, m + e.f * .02, .070, "aco"); fe = Eixo(m + e.f * .050 + FIO * .085, FIO * .85 + e.f * .15, V(0, 0, 1)); BOCA = fe.p(.09, -.026)
    fera("fera_" + s + "_", hb, fe, 1.16 if s == "r" else 1.08, cor, olho, tipo)

# ================================================================ PERNAS
for s, l, (tipo, cor, olho) in [("r", -1, OPCOES[2]), ("l", 1, OPCOES[3])]:
    tb, cb, fb = "thigh_" + s, "calf_" + s, "foot_" + s; q, j, t = H(tb), H(cb), H(fb)
    bola("quadril" + s, tb, q, .080, "aco"); tubo("femur" + s, tb, q, j, .070, .060, "prata"); bola("joelho" + s, cb, j, .070, "aco")
    e = Eixo(q, j - q, V(0, -1, 0)); caixa("coxa" + s, tb, e, ((j - q).length * .50, .012, 0), (.150, .088, .090), cor, .024, (.84, .84))
    caixa("coxa_fr" + s, tb, e, ((j - q).length * .74, .012, 0), (.016, .084, .086), "ouro", .006)
    ec = Eixo(j, t - j, V(0, -1, 0)); L = (t - j).length
    caixa("canela" + s, cb, ec, (L * .52, -.012, 0), (L * .42, .080, .080), cor, .020, (1.22, 1.20))
    caixa("canela_fr" + s, cb, ec, (L * .93, -.006, 0), (.020, .100, .098), "ouro", .008)
    fera("fera_p" + s + "_", cb, Eixo(j + V(l * .015, -.075, -.045), V(l * .06, -1, .10)), .86, cor, olho, tipo)      # a cabeça olha para a frente, no joelho
    pata("pata" + s, fb, "ball_" + s, Eixo(V(t.x, t.y - .020, .092), V(l * .10, -1, 0)), 1.08, cor, "ouro" if cor in ESCURAS else ("aco" if tipo == "grifo" else "marfim"), tipo == "grifo")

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
