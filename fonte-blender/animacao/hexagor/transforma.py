"""A TRANSFORMAÇÃO do HEXAGOR (abertura da partida): as seis feras-máquina chegam inteiras, viram peças e se encaixam.
As feras usam as MESMAS peças do lutador (a cabeça da pantera é a mão da espada, a do abissal é o pé...). O que é só do
bicho (patas, cauda, asas, barbatanas) nasce aqui e se dobra para dentro na hora do encaixe. A cena termina na pose do
quadro FIM_INTRO da "intro", e o jogo continua a entrada dali.
uso: python transforma.py <hexagor_build.py> <vaelor.blend> <hexagor_final.blend> <saida.blend> [skin de hexagor_formas.py]      (python com o bpy instalado)"""
import sys, os, re, math, runpy
BUILD, VAELOR, FINAL, SAIDA = sys.argv[1:5]; SKIN = sys.argv[5] if len(sys.argv) > 5 else ""
import bpy
from mathutils import Vector, Matrix, Quaternion
FIM_INTRO = 12          # quadro da intro em que todas as peças já estão no lugar
N = 60                  # quadros da cena (15 por segundo)

# ---------------------------------------------------------------- onde cada osso termina
bpy.ops.wm.open_mainfile(filepath=FINAL); arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
act = bpy.data.actions["intro"]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]; bpy.context.scene.frame_set(1 + 2 * FIM_INTRO)
FIM = {b.name: (b.matrix @ b.bone.matrix_local.inverted()).copy() for b in arm.pose.bones}

# ---------------------------------------------------------------- o lutador de novo, agora com as partes de bicho
sys.argv = ["x", VAELOR, SAIDA, SKIN or "pantera,aurilo,abissal,brasenho,caudalume"]
G = runpy.run_path(BUILD); FORMA = G["FORMA"]; arm = G["arm"]; H, V, Eixo, perfil, caixa, tubo, fera = (G[k] for k in ("H", "V", "Eixo", "perfil", "caixa", "tubo", "fera"))
EXT = {}            # osso novo -> eixo da dobradiça (posição, frente e cima, na posição de descanso)
def osso(nome, e): EXT[nome] = e; return nome
def prende(prefixos, nome):
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(prefixos)]:
        o.vertex_groups.clear(); o.vertex_groups.new(name=nome).add(range(len(o.data.vertices)), 1.0, "REPLACE")
def pata(nome, e, f, l, alt, cor, luz, garra, r=.036):
    """pata de dois ossos que desce até a altura "alt" abaixo do eixo do corpo"""
    a, b = e.p(f, -.02, l), e.p(f, -.02 - alt * .52, l); ea = Eixo(a, e.f, e.u); eb = Eixo(b, e.f, e.u); osso(nome + "a", ea); osso(nome + "b", eb)
    if FORMA: return FORMA.pata(nome, nome + "a", nome + "b", ea, eb, alt, r)
    perfil(nome + "coxa", nome + "a", ea, [(-.062, .070), (.070, .070), (.046, -alt * .34), (.030, -alt * .55), (-.030, -alt * .55), (-.052, -alt * .24)], r * 1.15, cor, .010)
    tubo(nome + "junta", nome + "b", eb.p(0, 0, -.044), eb.p(0, 0, .044), .034, .034, "prata", 8); perfil(nome + "canela", nome + "b", eb, [(-.034, .02), (.030, .02), (.024, -alt * .36), (-.022, -alt * .36)], r * .84, "aco", .006)
    perfil(nome + "pe", nome + "b", eb, [(-.044, -alt * .33), (.050, -alt * .33), (.098, -alt * .43), (.098, -alt * .48), (-.044, -alt * .48)], r * 1.25, cor, .008); caixa(nome + "garra", nome + "b", eb, (.098, -alt * .458, 0), (.018, .010, r), garra, .003)
def cauda(nome, e, n, comp, r0, r1, cor, luz):
    """cauda de n gomos para trás; devolve o eixo do último"""
    for j in range(n):
        ej = Eixo(e.p(-comp * j, 0), e.f, e.u); osso(nome + str(j), ej); a, b = r0 + (r1 - r0) * j / n, r0 + (r1 - r0) * (j + 1) / n
        if FORMA: FORMA.gomo(nome + "g%d" % j, nome + str(j), ej, comp, a, b, j); continue
        tubo(nome + "g%d" % j, nome + str(j), ej.p(0, 0), ej.p(-comp * .92, 0), a, b, cor, 8)
        if luz: caixa(nome + "l%d" % j, nome + str(j), ej, (-comp * .45, a * .96, 0), (comp * .20, .008, .010), luz, .002)
    return ej, nome + str(n - 1), comp
def asa(nome, e, pts, cor, friso):
    """par de asas de lâmina, uma de cada lado; bate girando no eixo do corpo"""
    for l, s in ((-1, "r"), (1, "l")):
        ea = Eixo(e.p(0, 0, l * .07), e.f, (e.u + e.s * l * .55)); osso(nome + s, ea)
        if FORMA: FORMA.asa(nome + s, nome + s, ea); continue
        perfil(nome + "m" + s, nome + s, ea, pts, .010, cor, .003)
        perfil(nome + "f" + s, nome + s, ea, [pts[0], *pts[1:len(pts) // 2 + 1], *[(a - .030, b - .022) for a, b in pts[1:len(pts) // 2 + 1][::-1]]], .015, friso, .003)

SEG = {}            # fera -> [(osso, eixo de descanso, posição dele ao longo do corpo)]
def membro(nome, a, b, c, ec, avanca, u):
    A, B, C = H(a), H(b), H(c); La, Lb = (B - A).length, (C - B).length; ea, eb = Eixo(A, B - A, u), Eixo(B, C - B, u); x = -(La + Lb) * .55; SEG[nome] = [(a, ea, x), (b, eb, x + La), (c, ec, x + La + Lb + avanca)]; return ea, eb, La, Lb
m = H("hand_r"); er = (m - H("lowerarm_r")).normalized(); FIO = G["FIO"]
ea, eb, La, Lb = membro("pantera", "upperarm_r", "lowerarm_r", "hand_r", Eixo(m + er * .050 + FIO * .085, FIO * .85 + er * .15, V(0, 0, 1)), .10, V(0, 0, 1))
osso("ext_pan", eb)
if FORMA: FORMA.dorso("ext_pan_dorso", "ext_pan", eb)
else: caixa("ext_pan_dorso", "ext_pan", eb, (-.02, .02, 0), (.20, .070, .074), "noite", .020); [caixa("ext_pan_risco%d" % l, "ext_pan", eb, (-.02, .03, l * .076), (.13, .010, .006), "magenta", .002) for l in (-1, 1)]
for i, (e, f, l) in enumerate([(eb, Lb * .72, .075), (eb, Lb * .72, -.075), (ea, .02, .075), (ea, .02, -.075)]): pata("ext_pan%d" % i, e, f, l, .40, "noite", "magenta", "magenta")
cauda("ext_panc", Eixo(ea.p(-.10, .04), ea.f, ea.u), 4, .11, .026, .012, "noite", "magenta")

_, _, eo, _ = G["DOBRAS"]["boca_l"]; ea, eb, La, Lb = membro("aurilo", "upperarm_l", "lowerarm_l", "hand_l", eo, .125, V(0, 0, 1))
e, b, c = cauda("ext_aurc", Eixo(ea.p(-.08, 0), ea.f, ea.u), 5, .13, .070, .020, "ardosia", "faisca")
if FORMA: FORMA.leme("ext_aur_leme", b, e, c)
else: perfil("ext_aur_leme", b, e, [(-c * .7, .0), (-c * 1.2, .110), (-c * 2.0, .150), (-c * 1.5, .0), (-c * 2.0, -.120), (-c * 1.2, -.080)], .010, "ouro", .003)
asa("ext_aura_", Eixo(eb.p(.02, .05), eb.f, eb.u), [(.10, .0), (.16, .20), (.02, .40), (-.30, .62), (-.20, .40), (-.30, .32), (-.16, .20), (-.20, .10), (-.10, .0)], "marfim", "ouro")

_, _, eo, _ = G["DOBRAS"]["boca_pr"]; ea, eb, La, Lb = membro("abissal", "thigh_r", "calf_r", "foot_r", eo, .06, V(0, -1, 0))
e, b, c = cauda("ext_abic", Eixo(ea.p(-.06, 0), ea.f, ea.u), 3, .14, .100, .036, "abismo", "ciano"); osso("ext_abi", ea)
if FORMA: FORMA.leme("ext_abi_leme", b, e, c); FORMA.crista("ext_abi_vela", "ext_abi", ea)
else: perfil("ext_abi_leme", b, e, [(-c * .6, .03), (-c * 1.4, .17), (-c * 2.5, .25), (-c * 1.7, .0), (-c * 2.3, -.18), (-c * 1.3, -.12), (-c * .6, -.03)], .012, "gelo", .004)
asa("ext_abib_", Eixo(eb.p(.10, -.05), eb.f, -eb.u), [(.10, .0), (.08, .16), (-.12, .34), (-.36, .40), (-.24, .22), (-.18, .0)], "gelo", "abismo")
if not FORMA: perfil("ext_abi_vela", "ext_abi", ea, [(.30, .07), (.20, .22), (.02, .27), (.08, .16), (-.06, .06)], .012, "gelo", .004)

_, _, eo, _ = G["DOBRAS"]["boca_pl"]; ea, eb, La, Lb = membro("brasenho", "thigh_l", "calf_l", "foot_l", eo, .06, V(0, -1, 0))
for i, (e, f, l) in enumerate([(eb, Lb * .80, .080), (eb, Lb * .80, -.080), (ea, .06, .080), (ea, .06, -.080)]): pata("ext_bra%d" % i, e, f, l, .46, "basalto", "lava", "lava", .038)
osso("ext_bra", ea); FORMA.crista("ext_bra_cr", "ext_bra", ea) if FORMA else [perfil("ext_bra_cr%d" % i, "ext_bra", ea, [(f + .05, .06), (f + .01, .08 + h * .4), (f - .13, .09 + h), (f - .05, .05)], .020, "lava", .004) for i, (f, h) in enumerate([(.44, .16), (.32, .13), (.20, .11), (.08, .10)])]
e, b, c = cauda("ext_brac", Eixo(ea.p(-.08, .03), ea.f, ea.u), 2, .10, .030, .024, "basalto", None)
if FORMA: FORMA.leme("ext_bra_fogo", b, e, c)
else: perfil("ext_bra_fogo", b, e, [(-c * .6, -.03), (-c * 1.2, -.05), (-c * 2.6, .06), (-c * 1.8, .05), (-c * 2.4, .17), (-c * 1.1, .07), (-c * .6, .04)], .024, "lava", .005)

# o grifo é o tronco deitado: a cara do peito vai para a frente do pescoço
tr = G["tr"]; ET = Eixo(H("spine_02"), V(0, 0, 1), V(0, 1, 0)); EC = Eixo(tr.p(.10, .07), V(0, -1, 0)); NUCA = Eixo(H("neck_01") + V(0, .0, .06), V(0, 0, 1), V(0, 1, 0)); osso("cara", EC); osso("ext_gri", EC); prende(FORMA.CARA if FORMA else ("grifo_", "estilhaco"), "cara")
if FORMA: FORMA.dorso("ext_gri_nuca", "ext_gri", Eixo(EC.p(-.12, .0), EC.f, EC.u)); FORMA.rosto(G["hexagor_formas"].Cabeca("ext_gri_c_", "ext_gri", Eixo(EC.p(.10, .06), EC.f, EC.u), 1.45))
else: perfil("ext_gri_cranio", "ext_gri", EC, [(-.15, -.10), (-.17, .08), (-.06, .16), (.06, .15), (.10, .0), (.06, -.12)], .115, "marfim", .022); [perfil("ext_gri_pena%d%d" % (i, l), "ext_gri", EC, [(-.02, .06 - i * .07), (-.05, .15 - i * .07), (-.24 - i * .02, .24 - i * .12), (-.16, .09 - i * .09)], .012, "ouro", .003, l * .10) for i in range(3) for l in (-1, 1)]
for l in (-1, 1):
    osso("asa_" + ("l" if l > 0 else "r"), Eixo(tr.p(-.20, .10, l * .10), V(0, 0, 1), V(0, 1, 0)))
    for o in [o.name for o in bpy.data.objects if re.fullmatch(r"(asa[a-z]?|asa_no|elitro|elitro_f)%d(_\d+)?" % l, o.name)]: prende((o,), "asa_" + ("l" if l > 0 else "r"))
for i, (p, l) in enumerate([(H("spine_03") + V(0, -.05, .10), .12), (H("spine_03") + V(0, -.05, .10), -.12), (H("pelvis") + V(0, -.02, .0), .11), (H("pelvis") + V(0, -.02, .0), -.11)]): pata("ext_gri%d" % i, Eixo(p, V(0, 0, 1), V(0, 1, 0)), 0, l, .42, "ouro" if i < 2 else "marfim", "cristal", "aco", .044)
e, b, c = cauda("ext_gric", Eixo(H("pelvis") + V(0, .02, -.08), V(0, 0, 1), V(0, 1, 0)), 4, .12, .024, .016, "marfim", None)
if FORMA: FORMA.leme("ext_gri_tufo", b, e, c)
else: perfil("ext_gri_tufo", b, e, [(-c * .7, .0), (-c, .05), (-c * 1.9, .0), (-c, -.05)], .030, "ouro", .006)

# o caudalume é o encaixe das costas: as fitas são a cauda dele
EB_ = Eixo(H("spine_01") + V(0, .10, .10), V(0, -1, 0)); osso("cst", EB_); prende(("cst_base", "cst_luz"), "cst"); osso("ext_cau", EB_)
if FORMA: FORMA.ave("ext_cau", EB_)
else: perfil("ext_cau_corpo", "ext_cau", EB_, [(-.05, -.05), (-.06, .06), (.10, .11), (.26, .10), (.34, .04), (.26, -.06), (.10, -.09)], .070, "ameixa", .020); fera("ext_cauh_", "ext_cau", Eixo(EB_.p(.38, .09), EB_.f), .92, "ameixa", "magenta", "caudalume")
asa("ext_caua_", Eixo(EB_.p(.12, .06), EB_.f, EB_.u), [(.12, .0), (.20, .22), (.04, .46), (-.26, .70), (-.18, .46), (-.30, .34), (-.16, .20), (-.12, .0)], "ameixa", "magenta")

# ---------------------------------------------------------------- todos os ossos soltos: cada um recebe a sua matriz pronta
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT"); EB = arm.data.edit_bones
for b in EB: b.use_connect = False
for b in EB: b.parent = None
for n, e in EXT.items(): b = EB.get(n) or EB.new(n); b.head = e.o; b.tail = e.o + e.f * .08; b.align_roll(e.u)
bpy.ops.object.mode_set(mode="OBJECT"); REST = {b.name: b.matrix_local.copy() for b in arm.data.bones}; PB = arm.pose.bones
for pb in PB: pb.rotation_mode = "QUATERNION"
if arm.animation_data: arm.animation_data.action = None
act = bpy.data.actions.new("transforma"); act["chao"] = "livre"; act["origem_fim"] = 1; arm.animation_data_create().action = act

# ---------------------------------------------------------------- contas
def M(e): return Matrix(((e.f.x, e.u.x, e.s.x, e.o.x), (e.f.y, e.u.y, e.s.y, e.o.y), (e.f.z, e.u.z, e.s.z, e.o.z), (0, 0, 0, 1)))
def gira(e, a, eixo="s", k=1.0): R = Matrix.Rotation(a, 4, getattr(e, eixo)); return Matrix.Translation(e.o) @ R @ Matrix.Scale(max(k, .001), 4) @ Matrix.Translation(-e.o)
def entre(e, A, B, k):
    """da posição A para a B, girando a peça em volta do próprio eixo"""
    a, b = A @ M(e), B @ M(e); q = a.to_quaternion().slerp(b.to_quaternion(), k); return Matrix.Translation(a.translation.lerp(b.translation, k)) @ q.to_matrix().to_4x4() @ M(e).inverted()
suave = lambda x: (lambda x: x * x * (3 - 2 * x))(max(0.0, min(1.0, x)))
def caminho(K, g):
    if g <= K[0][0]: return K[0][1]
    for (x, a), (y, b) in zip(K, K[1:]):
        if g <= y: k = suave((g - x) / (y - x)) if b[-1] else (g - x) / (y - x); return tuple(p + (q - p) * k for p, q in zip(a, b))
    return K[-1][1]
def corpo(f, u, l, yaw, pitch, _=1):
    """referencial do bicho: f = frente do lutador, l = lado de longe; yaw 180 = olhando para trás"""
    a, b = math.radians(yaw), math.radians(pitch); d = V(math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)); return M(Eixo(V(l, -f, u), d, V(0, 0, 1)))

# caminho: (quadro, (frente, altura, lado, giro, inclinação, 1 = chega freando)); encaixe: (começa a dobrar, encaixou)
CENA = {
    "grifo":     ([(0, (-3.3, 2.7, 0, 0, -26, 0)), (9, (-.5, 1.62, 0, 0, -8, 1)), (14, (.0, 1.50, 0, 0, 6, 1)), (20, (.0, 1.56, 0, 0, 0, 1))], (20, 27)),
    "abissal":   ([(4, (-3.7, 1.35, -.5, 0, 6, 0)), (17, (-1.55, 1.12, -.5, 0, 0, 1)), (27, (-1.30, 1.16, -.4, 0, 4, 1))], (27, 32)),
    "brasenho":  ([(0, (6.3, .48, .35, 180, 0, 0)), (15, (1.10, .48, .35, 180, 0, 1)), (30, (1.00, .48, .35, 180, 0, 1))], (30, 35)),
    "aurilo":    ([(3, (6.4, 2.6, .6, 180, -12, 0)), (18, (1.15, 2.28, .6, 180, -4, 1)), (33, (1.05, 2.22, .6, 180, 4, 1))], (33, 38)),
    "pantera":   ([(0, (-4.0, .43, -.4, 0, 0, 0)), (13, (-1.95, .43, -.4, 0, 0, 1)), (36, (-1.75, .43, -.4, 0, 0, 1))], (36, 42)),
    "caudalume": ([(8, (-3.6, 2.7, 0, 0, -16, 0)), (22, (-1.50, 2.30, 0, 0, -4, 1)), (40, (-1.30, 2.18, 0, 0, 0, 1))], (40, 45))}
VOA = getattr(FORMA, "VOA", {})      # feras que nadam no ar: as duas que correriam no chão sobem um pouco
for b, sobe in VOA.items(): CENA[b] = ([(g, (f, u + sobe, *r)) for g, (f, u, *r) in CENA[b][0]], CENA[b][1])
CABECA = (46, 49)
RUGE = {"grifo": (13, 19), "abissal": (18, 25), "brasenho": (16, 28), "aurilo": (19, 31), "pantera": (15, 33)}
def abre(b, g, m=36): a, z = RUGE[b]; return math.radians(m) * suave((g - a) / 2) * suave((z - g) / 3)
def patas(X, nome, base, g, parado, dobra, some, corre=1.5):
    for i in range(4):
        fase = g * corre + (0, .7, 3.3, 4.0)[i]; k = 1 - parado; a = (.72 * math.sin(fase)) * k + (.10 if i < 2 else -.12) * parado; b = (-.55 + .55 * math.cos(fase)) * k * (1 if i > 1 else .8) + (-.10 if i < 2 else .16) * parado
        a += (-1.45 if i < 2 else 1.45) * dobra; b += (-1.2 if i < 2 else 1.2) * dobra; pai = base[i]; A = pai @ gira(EXT[nome + str(i) + "a"], a, k=some); X[nome + str(i) + "a"] = A; X[nome + str(i) + "b"] = A @ gira(EXT[nome + str(i) + "b"], b)
def rabo(X, nome, n, base, g, amp, vel, some, sobe=0.0):
    P = base
    for j in range(n): P = P @ gira(EXT[nome + str(j)], amp * (.4 + .3 * j) * math.sin(g * vel - j * .9) - sobe, k=some if j == 0 else 1.0); X[nome + str(j)] = P
def asas(X, nome, base, g, amp, meio, vel, fecha, some):
    for s, sg in (("r", 1), ("l", -1)): X[nome + s] = base @ gira(EXT[nome + s], sg * ((meio + amp * math.sin(g * vel)) * (1 - fecha) - .5 * fecha), "f", some)

for g in range(N):
    X = {n: m.copy() for n, m in FIM.items()}
    for b, (K, (t0, t1)) in CENA.items():
        P = corpo(*caminho(K, g)); boia = Matrix.Translation(V(0, 0, 0 if b in ("pantera", "brasenho") and b not in VOA else .035 * math.sin(g * .42 + len(b)))); P = boia @ P
        k = suave((g - t0 - 1) / (t1 - t0 - 1)); dobra = suave((g - t0) / 3); some = 1 - suave((g - t0 - 2) / 2); fora = g < K[0][0]; pr = suave((g - K[1][0] + 3) / 3)
        if b == "grifo":
            B = P @ M(ET).inverted()
            for n in ("pelvis", "spine_01", "spine_02", "spine_03"): X[n] = entre(ET, B, FIM[n], k)
            BC = B @ M(NUCA) @ M(EC).inverted(); X["cara"] = entre(EC, BC, FIM["spine_03"], suave((g - t0 - 2) / (t1 - t0 - 2))); X["ext_gri"] = X["cara"] @ gira(EC, 0, k=some)
            for s, sg in (("r", 1), ("l", -1)): X["asa_" + s] = X["spine_03"] @ gira(EXT["asa_" + s], sg * (.35 + .62 * math.sin(g * .95)) * (1 - k), "f")
            patas(X, "ext_gri", [X["spine_03"]] * 2 + [X["pelvis"]] * 2, g, 1.0, dobra * .9 + .35 * (1 - dobra), some); rabo(X, "ext_gric", 4, X["pelvis"], g, .22, .5, some, .10)
            continue
        if b == "caudalume":
            B = P @ M(EB_).inverted(); X["cst"] = entre(EB_, B, FIM["spine_01"], k) @ gira(EB_, 0, k=.001 if fora else 1); X["ext_cau"] = X["cst"] @ gira(EB_, 0, k=some); asas(X, "ext_caua_", X["cst"], g, .75, .15, .9, dobra, some)
            for i in range(3):
                Q = B
                for j in range(4):
                    n = "fita%d_%d" % (i, j); o = REST[n].translation; Q = Q @ Matrix.Translation(o) @ Matrix.Rotation(.20 * math.sin(g * .6 - j * 1.1 + i), 4, "X") @ Matrix.Translation(-o); e = Eixo(o, REST[n].to_quaternion() @ V(0, 1, 0), V(1, 0, 0)); X[n] = entre(e, Q, FIM[n], k)
                    if fora: X[n] = X[n] @ Matrix.Translation(o) @ Matrix.Scale(.001, 4) @ Matrix.Translation(-o)
            continue
        seg = SEG[b]; T = []
        for i, (n, e, x) in enumerate(seg):
            sobe = .06 if i == 2 and b in ("pantera", "brasenho") else 0.0; B = P @ Matrix.Translation(V(x, sobe, 0)) @ M(e).inverted()
            if i == 0: X[n] = entre(e, B, FIM[n], k)
            else: X[n] = X[ant] @ entre(e, Bant.inverted() @ B, FIM[ant].inverted() @ FIM[n], k)      # dobra pela junta: o membro nunca se solta
            T.append(X[n]); ant, Bant = n, B
        if fora: T = [m @ gira(seg[0][1], 0, k=.001) for m in T]; X.update({s[0]: m for s, m in zip(seg, T)})
        bo = {"aurilo": "boca_l", "abissal": "boca_pr", "brasenho": "boca_pl"}.get(b)
        if bo: _, o, e, _ = G["DOBRAS"][bo]; X[bo] = T[2] @ gira(Eixo(o, e.f, e.u), -abre(b, g))
        if b == "pantera": X["ext_pan"] = T[1] @ gira(EXT["ext_pan"], 0, k=some); patas(X, "ext_pan", [T[1], T[1], T[0], T[0]], g, pr, dobra, some); rabo(X, "ext_panc", 4, T[0], g, .22, .5, some, .30); X["arma"] = T[2]
        if b == "brasenho": X["ext_bra"] = T[0] @ gira(EXT["ext_bra"], 0, k=some); patas(X, "ext_bra", [T[1], T[1], T[0], T[0]], g, pr, dobra, some); rabo(X, "ext_brac", 2, T[0], g, .3, .9, some, .3)
        if b == "aurilo": rabo(X, "ext_aurc", 5, T[0], g, .30, .55, some); asas(X, "ext_aura_", T[1], g, .7, .1, .8, dobra, some)
        if b == "abissal": X["ext_abi"] = T[0] @ gira(EXT["ext_abi"], 0, k=some); rabo(X, "ext_abic", 3, T[0], g, .20, .4, some); asas(X, "ext_abib_", T[1], g, .35, .2, .35, dobra, some)
    c = suave((g - CABECA[0]) / (CABECA[1] - CABECA[0]))
    for n in ("head", "neck_01"): e = Eixo(H("neck_01"), V(0, 0, 1), V(0, 1, 0)); X[n] = FIM["spine_03"] @ Matrix.Translation(V(0, 0, -.22 * (1 - c))) @ gira(e, 0, k=c) if c < 1 else FIM[n]
    for pb in PB:
        B = REST[pb.name].inverted() @ X.get(pb.name, Matrix.Identity(4)) @ REST[pb.name]; pb.location, pb.rotation_quaternion, pb.scale = B.decompose()
        for canal in ("location", "rotation_quaternion", "scale"): pb.keyframe_insert(canal, frame=1 + 2 * g, group=pb.name)
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 1 + 2 * (N - 1)
bpy.ops.wm.save_as_mainfile(filepath=SAIDA, compress=True); print("TRANSFORMA OK", N, "quadros", len(PB), "ossos")
