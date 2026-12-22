"""QUIMERA: feras-máquina de mundos diferentes encaixadas em volta de um estilhaço.
Tronco, cabeça e asas = grifo de Aureon (marfim e ouro). Os braços e as pernas mudam conforme a opção (OPCOES, abaixo);
a pantera é a da Savana da Aurora Roxa, de Selvara. Quem está no braço direito segura a espada na boca.
Usa o esqueleto e as ações de outro lutador de espada; cada peça é rígida e presa a UM osso, como num robô de verdade.
uso: python quimera_build.py <modelos/vaelor.blend> <saida/quimera.blend> <opção>      (python com o bpy instalado)
opção = A, B, C ou quatro nomes do CATALOGO: braço direito, braço esquerdo, perna direita, perna esquerda (ex.: pantera,touro,magma,magma)
"""
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector, Matrix

BASE, SAIDA, OPC = sys.argv[-3:]
# (fera, cor, luz dos olhos) de: braço direito (o da espada), braço esquerdo, perna direita, perna esquerda
CATALOGO = {n: (n, c, o) for n, c, o in [
    ("grifo", "marfim", "cristal"), ("pantera", "noite", "magenta"), ("dragao", "vermelho", "ambar"), ("touro", "vermelho", "ambar"), ("lobo", "gelo", "jade"),
    ("naja", "ocre", "ciano"), ("leviata", "verde", "ambar"), ("escorpiao", "roxo", "jade"),                      # seres
    ("galhardo", "madeira", "jade"), ("nuvarraia", "mar", "ambar"), ("trovonho", "bronze", "faisca"), ("geludo", "pelo", "jade"),           # a fauna dos palcos (cenarios/gerar_fauna.py)
    ("avesso", "bruma", "ciano"), ("auries", "la", "faisca"), ("fornalho", "basalto", "lava"),
    ("magma", "basalto", "lava"), ("geada", "gelo", "neve"), ("raio", "prata", "faisca"), ("ruina", "aco", "cristal"), ("raiz", "madeira", "jade"), ("corda", "bronze", "rubi")]}      # elementos
ELEMENTOS = ("magma", "geada", "raio", "ruina", "raiz", "corda")
OPCOES = [CATALOGO[n] for n in {"A": "pantera,pantera,grifo,grifo", "B": "pantera,touro,lobo,naja", "C": "dragao,pantera,pantera,pantera"}.get(OPC, OPC).split(",")]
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
                 gelo=(.20, .45, .60), noite=(.10, .08, .20), roxo=(.45, .15, .55), basalto=(.14, .11, .12), madeira=(.35, .20, .10), bronze=(.60, .36, .14), mar=(.16, .42, .44), pelo=(.40, .52, .52), bruma=(.24, .34, .42), la=(.90, .78, .70), ocre=(.82, .52, .14), verde=(.12, .48, .26)).items(): mat(n, c)
for n, c, l in [("cristal", (.70, .35, 1.0), 3.0), ("ambar", (1, .70, .15), 3.0), ("jade", (.3, 1, .6), 3.0), ("ciano", (.3, .95, 1), 3.0), ("energia", (.80, .55, 1), 3.0), ("magenta", (1, .25, .8), 3.0), ("lava", (1, .35, .05), 3.0), ("neve", (.8, .97, 1), 3.0), ("faisca", (1, .95, .3), 3.0), ("rubi", (1, .15, .25), 3.0)]: mat(n, c, l)


# ================================================================ peças
class Eixo:
    """referencial de uma peça: f = para a frente dela, u = para cima dela, s = para o lado"""
    def __init__(s, o, f, u=V(0, 0, 1)):
        s.o, s.f = Vector(o), Vector(f).normalized(); s.u = (Vector(u) - s.f * Vector(u).dot(s.f)).normalized(); s.s = s.f.cross(s.u)
    def p(s, f, u, l=0.0): return s.o + s.f * f + s.u * u + s.s * l


CHAO = False      # ligado nos pés: nada passa do chão, e a peça ganha sola reta
def por(nome, osso, bm, m, chanfro=0.0):
    if chanfro: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=chanfro, segments=1, affect="EDGES", clamp_overlap=True)
    if CHAO:
        for v in bm.verts: v.co.z = max(v.co.z, .004)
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
    elif tipo == "leviata":      # focinho comprido, nadadeiras e uma vela nas costas
        pf("cranio", [(-.150, -.060), (-.150, .070), (-.040, .108), (.055, .088), (.110, .046), (.250, .036), (.275, .004), (.262, -.022), (.03, -.014), (-.02, -.060)], .092, cor, .013, 0, .52)
        pf("queixo", [(-.08, -.048), (.02, -.046), (.225, -.046), (.215, -.072), (-.05, -.104)], .070, cor, .009, 0, .55)
        pf("vela", [(.040, .075), (-.010, .190), (-.070, .150), (-.130, .235), (-.170, .150), (-.250, .190), (-.150, .040)], .012, "gelo", .004)
        par("nadadeira", [(-.090, -.060), (-.040, .040), (-.200, .110), (-.180, .040), (-.285, .020), (-.190, -.030)], .011, "gelo", .003, .096); olho_, presas = (.066, .056, .078), [(.215, .042, .044), (.165, .046, .050), (.110, .046, .056)]
    elif tipo == "escorpiao":    # pinça: a boca é a garra que abre
        pf("base", [(-.150, -.090), (-.160, .060), (-.080, .115), (.040, .105), (.070, .0), (.030, -.100), (-.080, -.120)], .094, cor, .022)
        pf("garra_c", [(-.020, .100), (.080, .150), (.210, .120), (.300, .010), (.210, .050), (.100, .058), (.020, .020)], .058, cor, .012, 0, .45)
        pf("garra_b", [(-.020, -.100), (.080, -.125), (.190, -.095), (.262, -.010), (.180, -.040), (.090, -.045), (.020, -.010)], .050, cor, .010, 0, .45)
        for i, a in enumerate((-.120, -.060, .0)): pf("placa%d" % i, [(a - .012, .070), (a - .020, .135), (a + .020, .140), (a + .022, .070)], .060, "aco", .005)
        olho_, presas = (-.020, .045, .096), []
    elif tipo == "galhardo":     # cervo de madeira viva: focinho fino e galhada em folha dourada
        pf("cranio", [(-.140, -.055), (-.140, .060), (-.030, .098), (.055, .076), (.190, .036), (.232, .010), (.222, -.022), (.03, -.014), (-.02, -.055)], .080, cor, .013, 0, .52)
        pf("queixo", [(-.08, -.045), (.02, -.044), (.190, -.044), (.180, -.068), (-.05, -.092)], .058, cor, .008, 0, .55)
        for l in (-1, 1):
            G = [(-.020, .085, .045), (-.060, .190, .085), (-.150, .270, .110), (.050, .270, .100), (-.250, .290, .120), (-.130, .360, .115), (.020, .365, .100), (.130, .310, .110)]
            for i, (a, b) in enumerate([(0, 1), (1, 2), (1, 3), (2, 4), (2, 5), (3, 6), (3, 7)]): A, B = G[a], G[b]; tubo(nome + "galho%d%d" % (i, l), osso, e.p(A[0] * k, A[1] * k, A[2] * k * l), e.p(B[0] * k, B[1] * k, B[2] * k * l), .021 * k, .014 * k, cor, 6)
            for i in (4, 5, 6, 7): f, u, z_ = G[i]; perfil(nome + "folha%d%d" % (i, l), osso, e, q([(f - .062, u - .012), (f - .030, u + .040), (f + .030, u + .042), (f + .064, u - .004), (f, u - .034)]), .034 * k, "ouro", .010 * k, z_ * k * l)
        par("orelha", [(-.060, .060), (-.030, .085), (-.170, .110)], .012, cor, .004, .084); olho_, presas = (.060, .044, .070), []
    elif tipo == "nuvarraia":    # arraia: cabeça chata, lobos ao lado da boca e as asas abertas para os lados
        pf("cranio", [(-.200, -.030), (-.150, .055), (-.020, .088), (.110, .066), (.200, .018), (.200, -.028), (-.02, -.050)], .100, cor, .014, 0, .74)
        pf("barriga", [(-.160, -.040), (.180, -.034), (.150, -.078), (-.120, -.086)], .088, "marfim", .008, 0, .7)
        par("lobo", [(.120, .030), (.215, .034), (.300, .000), (.292, -.040), (.200, -.034), (.120, -.030)], .024, cor, .006, .070)
        for l in (-1, 1):
            bm = bmesh.new(); A = [(.120, .010, .085), (.020, .060, .190), (-.130, .150, .285), (-.250, .175, .300), (-.170, .050, .175), (-.150, .0, .085)]
            a = [bm.verts.new(e.p(f * k, (u + .010) * k, z_ * k * l)) for f, u, z_ in A]; b = [bm.verts.new(e.p(f * k, (u - .010) * k, z_ * k * l)) for f, u, z_ in A]; bm.faces.new(a); bm.faces.new(b[::-1])
            for i in range(6): bm.faces.new((a[i], b[i], b[(i + 1) % 6], a[(i + 1) % 6]))
            por(nome + "asa%d" % l, osso, bm, cor)
        pf("vela", [(.0, .080), (-.080, .200), (-.230, .235), (-.150, .060)], .012, cor, .004); par("lampada", [(-.110, .030), (-.050, .050), (-.040, .026), (-.100, .006)], .008, olho, .002, .098); olho_, presas = (.090, .040, .084), []
    elif tipo == "trovonho":     # carapaça em placas e o chifre para-raios, com a carga correndo nele
        pf("cranio", [(-.150, -.070), (-.160, .070), (-.050, .115), (.050, .092), (.120, .062), (.195, .050), (.215, .0), (.195, -.028), (.03, -.026), (-.02, -.070)], .106, cor, .018, 0, .68)
        pf("queixo", [(-.08, -.055), (.02, -.052), (.175, -.052), (.160, -.090), (-.05, -.108)], .082, cor, .011, 0, .68)
        pf("chifre", [(.105, .055), (.200, .044), (.290, .105), (.335, .220), (.325, .345), (.268, .235), (.205, .155), (.120, .110)], .036, "marfim", .010, 0, .45)
        pf("carga", [(.195, .100), (.258, .150), (.292, .225), (.318, .330), (.300, .215), (.262, .130), (.205, .075)], .040, olho, .003, 0, .62); pf("chifre2", [(.010, .095), (.075, .080), (.078, .180)], .024, "marfim", .006)
        for i, (a, h) in enumerate([(-.150, .118), (-.085, .138), (-.020, .130)]): pf("placa%d" % i, [(a - .020, h - .150), (a - .040, h - .010), (a + .022, h + .014), (a + .040, h - .140)], .118 - i * .006, "ouro" if i == 1 else cor, .008)
        olho_, presas = (.066, .050, .092), []
    elif tipo == "geludo":       # pelo em mechas, neve na testa e duas presas de gelo curvas
        pf("cranio", [(-.150, -.080), (-.160, .080), (-.060, .145), (.060, .120), (.130, .060), (.170, .010), (.160, -.040), (.03, -.040), (-.02, -.080)], .112, cor, .024, 0, .72)
        pf("neve", [(-.110, .115), (-.050, .165), (.050, .145), (.095, .095), (.040, .100), (-.040, .118)], .080, "neve", .010)
        for i, (a, b) in enumerate([(-.150, .088), (-.090, .100), (-.030, .108)]): par("mecha%d" % i, [(a, .070 + i * .012), (a + .075, .080 + i * .010), (a + .050, -.040), (a + .022, -.112 + i * .014), (a + .006, -.050)], .014, "prata" if i == 1 else cor, .005, b)
        pf("barba", [(.020, -.035), (.150, -.035), (.110, -.085), (.080, -.060), (.055, -.110), (.030, -.066)], .060, cor, .006)
        for l in (-1, 1):
            P = [(.090, -.010, .100), (.190, -.066, .125), (.300, -.040, .118), (.350, .060, .090), (.330, .140, .066)]
            for i in range(4): tubo(nome + "presa%d%d" % (i, l), osso, e.p(*[c * k * (l if j == 2 else 1) for j, c in enumerate(P[i])]), e.p(*[c * k * (l if j == 2 else 1) for j, c in enumerate(P[i + 1])]), (.036 - i * .008) * k, (.030 - i * .008) * k, "gelo" if i == 0 else "neve", 7)
        olho_, presas = (.070, .040, .098), []
    elif tipo == "avesso":       # morcego: focinho curto, orelhas enormes, quatro olhos e a asa dobrada atrás
        pf("cranio", [(-.140, -.060), (-.150, .050), (-.080, .110), (.020, .114), (.090, .072), (.150, .046), (.168, .004), (.155, -.022), (.03, -.014), (-.02, -.060)], .094, cor, .020, 0, .66)
        pf("queixo", [(-.08, -.050), (.02, -.048), (.130, -.050), (.120, -.080), (-.05, -.104)], .070, cor, .010, 0, .66)
        par("orelha", [(-.090, .080), (.030, .100), (.010, .220), (-.080, .350), (-.110, .200)], .016, cor, .005, .064); par("orelha_l", [(-.066, .110), (.004, .118), (-.010, .210), (-.070, .290), (-.082, .190)], .006, olho, .002, .080)
        par("asa", [(-.080, -.070), (-.060, .070), (-.180, .160), (-.330, .170), (-.250, .090), (-.300, .030), (-.210, .000), (-.230, -.070)], .010, "prata", .003, .100); olho_, presas = (.050, .064, .082), [(.140, .044, .076), (.095, .050, .036)]
        for l in (-1, 1): caixa(nome + "olho_b%d" % l, osso, e, (.094 * k, .026 * k, l * .072 * k), (.018 * k, .011 * k, .012 * k), olho, .003 * k)
    elif tipo == "auries":       # carneiro: chifre em espiral de cada lado e o disco do sol na nuca
        pf("cranio", [(-.130, -.060), (-.140, .070), (-.040, .115), (.060, .086), (.150, .036), (.200, .014), (.202, -.022), (.03, -.018), (-.02, -.060)], .088, cor, .018, 0, .60)
        pf("queixo", [(-.08, -.048), (.02, -.046), (.170, -.046), (.160, -.072), (-.05, -.098)], .064, cor, .010, 0, .60)
        for l in (-1, 1):
            P = [(-.045 + math.cos(a) * (.128 - i * .0075), .020 + math.sin(a) * (.128 - i * .0075), .100 + .040 * i / 13) for i, a in enumerate([1.2 + 2 * math.pi * 1.15 * j / 13 for j in range(14)])]
            for i in range(13): tubo(nome + "chifre%d%d" % (i, l), osso, e.p(P[i][0] * k, P[i][1] * k, P[i][2] * k * l), e.p(P[i + 1][0] * k, P[i + 1][1] * k, P[i + 1][2] * k * l), (.042 - i * .0020) * k, (.040 - i * .0020) * k, "ouro", 7)
        R = [(-.060 + math.cos(math.pi * i / 10) * rr, .150 + math.sin(math.pi * i / 10) * rr) for i in range(1, 20) for rr in ((.150 if i % 2 else .096),)]; pf("sol", R, .014, "ouro", 0); tubo(nome + "sol_d", osso, e.p(-.060 * k, .150 * k, -.026 * k), e.p(-.060 * k, .150 * k, .026 * k), .072 * k, .072 * k, olho, 12)
        for i, (f, u) in enumerate([(-.150, .060), (-.165, .0), (-.150, -.060), (-.110, .105)]):
            for l in (-1, 1): bola(nome + "la%d%d" % (i, l), osso, e.p(f * k, u * k, l * .050 * k), .052 * k, cor)
        olho_, presas = (.078, .036, .066), []
    elif tipo == "fornalho":     # tartaruga: bico de pedra e o casco rachado de lava, com a boca da forja acesa
        pf("cranio", [(-.060, -.050), (-.060, .055), (.040, .080), (.120, .060), (.205, .030), (.235, -.030), (.215, -.074), (.185, -.030), (.03, -.026)], .074, "bronze", .013, 0, .62)
        pf("queixo", [(-.05, -.050), (.02, -.046), (.165, -.044), (.140, -.080), (-.05, -.092)], .062, "bronze", .009, 0, .62); bola(nome + "brasa", osso, e.p(-.085 * k, .035 * k), .138 * k, olho)
        for i, (f, u, l_, a, b, c) in enumerate([(-.085, .150, .0, .058, .045, .070), (.020, .110, .0, .044, .042, .082), (-.185, .100, .0, .044, .052, .082)] + [(f, u, z_ * l, a, b, .030) for l in (-1, 1) for f, u, z_, a, b in ((-.025, .042, .125, .050, .040), (-.140, .046, .125, .052, .042), (-.085, -.046, .130, .064, .038), (-.200, -.040, .095, .040, .040))]):
            caixa(nome + "placa%d" % i, osso, e, (f * k, u * k, l_ * k), (a * k, b * k, c * k), cor, .014 * k)
        tubo(nome + "forja", osso, e.p(-.085 * k, .170 * k), e.p(-.085 * k, .235 * k), .062 * k, .050 * k, "bronze", 8); tubo(nome + "forja_l", osso, e.p(-.085 * k, .232 * k), e.p(-.085 * k, .252 * k), .044 * k, .036 * k, olho, 8); olho_, presas = (.090, .030, .068), []
    elif tipo == "grifo":        # o mesmo bico do peito, menor
        pf("cranio", [(-.13, -.050), (-.14, .060), (-.03, .110), (.070, .085), (.110, .020), (.03, -.012), (-.02, -.050)], .084, cor, .014, 0, .70)
        pf("bico", [(.050, .072), (.150, .062), (.225, .0), (.228, -.075), (.180, -.040), (.050, -.020)], .056, "ouro", .008, 0, .40); pf("queixo", [(-.07, -.040), (.150, -.046), (.120, -.078), (-.05, -.090)], .050, "ouro", .007, 0, .6)
        par("penas", [(-.08, -.050), (-.05, .080), (-.235, .150), (-.180, .070), (-.260, .040), (-.180, .0)], .014, "ouro", .004, .078); olho_, presas = (.040, .052, .070), []
    for l in (-1, 1):
        caixa(nome + "olho%d" % l, osso, e, (olho_[0] * k, olho_[1] * k, l * olho_[2] * k), (.034 * k, (.013 if tipo == "pantera" else .018) * k, .014 * k), olho, .004 * k)
        for i, (a, b, c) in enumerate(presas): tubo(nome + "presa%d%d" % (i, l), osso, e.p(a * k, -.004 * k, l * b * k), e.p((a + .010) * k, -c * k, l * b * k), .016 * k, .002, "marfim", 5)


def elemento(nome, osso, e, k, cor, luz, tipo):
    """punho (ou joelho) feito de um elemento, sem rosto: a forma é que diz o que ele é"""
    q = lambda pts: [(a * k, b * k) for a, b in pts]; pt = lambda f, u, l=0.0: e.p(f * k, u * k, l * k)
    if tipo == "magma":          # pedras soltas presas por lava
        bola(nome + "nucleo", osso, pt(.02, 0), .108 * k, luz)
        for i, (f, u, l, a, b, c) in enumerate([(.105, .062, .050, .070, .056, .052), (.110, .058, -.056, .064, .060, .050), (.115, -.062, .050, .062, .050, .052), (.108, -.064, -.054, .068, .050, .050), (-.060, .078, .0, .078, .050, .092), (-.060, -.076, .0, .078, .046, .088), (-.055, 0, .094, .070, .052, .030), (-.055, 0, -.094, .070, .052, .030)]):
            caixa(nome + "pedra%d" % i, osso, e, (f * k, u * k, l * k), (a * k, b * k, c * k), cor, .022 * k, (.78, .82))
    elif tipo in ("geada", "ruina"):     # cristais: a geada é um ouriço para a frente, o estilhaço da Ruína é uma ponta só, com lascas em volta
        bola(nome + "nucleo", osso, pt(-.02, 0), .098 * k, cor)
        pts = [((.30, 0, 0), .062), ((.22, .15, .05), .044), ((.22, -.12, -.06), .042), ((.19, .05, .14), .040), ((.19, .04, -.14), .040), ((.02, .235, 0), .040), ((-.10, .185, .05), .034), ((.06, -.185, .02), .036)] if tipo == "geada" else \
              [((.36, .01, 0), .092), ((.12, .225, .03), .038), ((.13, -.190, -.03), .036), ((-.12, .200, 0), .032)]
        for i, (f, rr) in enumerate(pts):
            a, b = pt(0, 0), pt(*f); m = a.lerp(b, .55); g = luz if tipo == "ruina" or i in (0, 3, 4, 5) else "gelo"
            tubo(nome + "cr%d" % i, osso, a, m, rr * k * .72, rr * k, g, 6); tubo(nome + "cp%d" % i, osso, m, b, rr * k, .002, g, 6)
        if tipo == "ruina": tubo(nome + "aro", osso, pt(.02, 0), pt(.075, 0), .118 * k, .112 * k, "ouro", 8)
    elif tipo == "raio":         # bobina: anéis e dois polos com a faísca no meio
        tubo(nome + "eixo", osso, pt(-.12, 0), pt(.12, 0), .074 * k, .066 * k, "aco", 10)
        for i, f in enumerate((-.090, -.020, .050)): tubo(nome + "anel%d" % i, osso, pt(f, 0), pt(f + .034, 0), .112 * k, .112 * k, "ouro" if i == 1 else cor, 12)
        for l in (-1, 1): perfil(nome + "polo%d" % l, osso, e, q([(.080, .040 * l), (.080, .105 * l), (.190, .120 * l), (.285, .050 * l), (.190, .066 * l), (.130, .050 * l)]), .030 * k, cor, .008 * k)
        perfil(nome + "faisca", osso, e, q([(.110, .030), (.190, .040), (.175, .006), (.300, .012), (.200, -.046), (.212, -.008), (.110, -.020)]), .020 * k, luz, .003 * k)
        perfil(nome + "chispa", osso, e, q([(-.05, .105), (.02, .250), (-.01, .185), (.07, .215), (.0, .105)]), .014 * k, luz, .003 * k)
    elif tipo == "raiz":         # punho de madeira torcida, galhos e folhas, seiva acesa
        bola(nome + "no", osso, pt(-.01, 0), .112 * k, cor)
        for i, (a, b, rr) in enumerate([((-.02, .06, .05), (.23, .045, .055), .046), ((-.02, .06, -.05), (.23, .050, -.050), .046), ((-.02, -.05, .05), (.21, -.055, .050), .044), ((-.02, -.05, -.05), (.21, -.050, -.055), .044), ((-.04, .08, .02), (.05, .235, .02), .030), ((-.08, .08, -.03), (-.13, .220, -.05), .026), ((.02, .150, .02), (-.05, .250, .04), .018)]):
            tubo(nome + "galho%d" % i, osso, pt(*a), pt(*b), rr * k, rr * k * .55, cor, 6)
        for i, (f, u, l) in enumerate([(.060, .235, .02), (-.050, .255, .04), (-.135, .225, -.05), (.005, .190, .07)]):
            perfil(nome + "folha%d" % i, osso, e, q([(f - .070, u - .010), (f - .010, u + .050), (f + .070, u + .010), (f, u - .036)]), .022 * k, "verde", .006 * k, l * k)
        for l in (-1, 1): caixa(nome + "seiva%d" % l, osso, e, (.0, .0, l * .108 * k), (.060 * k, .016 * k, .010 * k), luz, .004 * k)
    elif tipo == "corda":        # engrenagens de relógio, com rubi no eixo
        caixa(nome + "caixa", osso, e, (-.01 * k, 0, 0), (.120 * k, .086 * k, .074 * k), cor, .020 * k)
        for l in (-1, 1):
            R, n = .150, 10; pts = [(.03 + math.cos(a) * rr, math.sin(a) * rr) for i in range(n) for a, rr in ((2 * math.pi * (i - .22) / n, R), (2 * math.pi * (i + .22) / n, R), (2 * math.pi * (i + .30) / n, R * .78), (2 * math.pi * (i + .70) / n, R * .78))]
            perfil(nome + "roda%d" % l, osso, e, q(pts), .012 * k, "ouro", 0, l * .092 * k); tubo(nome + "eixo%d" % l, osso, pt(.03, 0, l * .10), pt(.03, 0, l * .122), .048 * k, .040 * k, luz, 8)
        for u in (-.045, .045): caixa(nome + "dedo%d" % (u * 1000), osso, e, (.165 * k, u * k, 0), (.060 * k, .034 * k, .070 * k), "prata", .010 * k)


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
    (elemento if tipo in ELEMENTOS else fera)("fera_" + s + "_", hb, fe, 1.16 if s == "r" else 1.08, cor, olho, tipo)

# ================================================================ PERNAS
for s, l, (tipo, cor, olho) in [("r", -1, OPCOES[2]), ("l", 1, OPCOES[3])]:
    tb, cb, fb = "thigh_" + s, "calf_" + s, "foot_" + s; q, j, t = H(tb), H(cb), H(fb)
    bola("quadril" + s, tb, q, .080, "aco"); tubo("femur" + s, tb, q, j, .070, .060, "prata"); bola("joelho" + s, cb, j, .070, "aco")
    e = Eixo(q, j - q, V(0, -1, 0)); caixa("coxa" + s, tb, e, ((j - q).length * .50, .012, 0), (.140, .082, .086), cor, .022, (.86, .86))
    ec = Eixo(j, t - j, V(0, -1, 0)); L = (t - j).length
    caixa("canela" + s, cb, ec, (L * .56, -.004, 0), (L * .40, .078, .078), cor, .018, (1.30, 1.24))
    perfil("joelheira" + s, cb, ec, [(-.075, .040), (-.045, .110), (.060, .122), (.120, .085), (.06, .055)], .056, "ouro" if cor in ESCURAS else "prata", .010)
    caixa("canela_fr" + s, cb, ec, (L * .93, 0, 0), (.022, .106, .102), "ouro", .008); caixa("canela_luz" + s, cb, ec, (L * .55, .092, 0), (.062, .010, .018), olho, .004)
    CHAO = True; pe = Eixo(V(t.x, t.y - .035, .102), V(l * .10, -1, 0))                 # o pé É a cabeça da fera
    if tipo in ELEMENTOS: caixa("calcanhar" + s, fb, pe, (-.035, -.020, 0), (.110, .080, .084), cor, .020); elemento("fera_p" + s + "_", fb, Eixo(pe.p(.06, 0), pe.f), 1.10, cor, olho, tipo)
    else: fera("fera_p" + s + "_", fb, pe, 1.12, cor, olho, tipo)
    CHAO = False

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
