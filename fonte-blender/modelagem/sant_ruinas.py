"""Camada intermediária do 'Santuário Partido': ruínas do templo (arco partido, colunatas, estátuas
guardiãs, cristais violeta, hera e musgo) no topo da ilha. Render com alfa, câmera em perspectiva casando
com o quad do Godot (32x10 m em z=-9, centro y=4.5; câmera do jogo ~16 m à frente, altura 1.45)."""
import bpy, bmesh, math, random, sys
sys.path.insert(0, "/home/ruina/work/scripts")
from sant_common import *
from sant_geo import *
import sant_estatua
from mathutils import Vector, Matrix, noise
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(args[0]) if args else 48
RX = int(args[1]) if len(args) > 1 else 4096
OUT = args[2] if len(args) > 2 else "/home/ruina/work/out/santuario/ruinas.png"
random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def out_of(m): return [n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"][0]

# ---------------- materiais ----------------
def mat_pedra(name, base=(0.56, 0.49, 0.43), musgo=0.55, entalhe=False, escala=1.0):
    m, Nd, L, b = new_mat(name)
    tc = N(Nd, "ShaderNodeTexCoord"); geo = N(Nd, "ShaderNodeNewGeometry")
    nz = N(Nd, "ShaderNodeTexNoise", Scale=1.2 * escala, Detail=8.0, Roughness=0.6); L(tc.outputs["Object"], nz.inputs["Vector"])
    fine = N(Nd, "ShaderNodeTexNoise", Scale=22.0, Detail=6.0); L(tc.outputs["Object"], fine.inputs["Vector"])
    col = mix_rgb(Nd, L, nz.outputs["Fac"], (base[0] * 0.62, base[1] * 0.6, base[2] * 0.62, 1), (*base, 1))
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", fine.outputs["Fac"], 0.5), col, (0.5, 0.5, 0.5, 1), "MULTIPLY")
    # líquen (pintas amareladas/verdes-azuladas)
    vor = N(Nd, "ShaderNodeTexVoronoi", Scale=7.0); L(tc.outputs["Object"], vor.inputs["Vector"])
    lq = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "LESS_THAN", vor.outputs["Distance"], 0.16), math_node(Nd, L, "GREATER_THAN", nz.outputs["Fac"], 0.55))
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", lq, 0.6), col, (0.62, 0.6, 0.38, 1))
    # sujeira nas frestas (AO)
    ao = N(Nd, "ShaderNodeAmbientOcclusion", Distance=0.25); ao.samples = 8
    col = mix_rgb(Nd, L, math_node(Nd, L, "SUBTRACT", 1.0, ao.outputs["AO"]), col, (0.08, 0.07, 0.07, 1))
    # escorridos verticais
    mpv = N(Nd, "ShaderNodeMapping"); L(tc.outputs["Object"], mpv.inputs["Vector"]); mpv.inputs["Scale"].default_value = (5.0, 5.0, 0.4)
    esc = N(Nd, "ShaderNodeTexNoise", Scale=2.0, Detail=3.0); L(mpv.outputs[0], esc.inputs["Vector"])
    escr = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.55, "From Max": 0.72, "To Max": 0.45}); L(esc.outputs["Fac"], escr.inputs["Value"])
    col = mix_rgb(Nd, L, escr.outputs["Result"], col, (0.25, 0.22, 0.22, 1), "MULTIPLY")
    # musgo: no que olha pra cima + ruído + frestas
    sepn = N(Nd, "ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sepn.inputs[0])
    mz = N(Nd, "ShaderNodeTexNoise", Scale=3.0, Detail=6.0); L(tc.outputs["Object"], mz.inputs["Vector"])
    up = math_node(Nd, L, "ADD", math_node(Nd, L, "MULTIPLY", sepn.outputs["Z"], 0.8), math_node(Nd, L, "MULTIPLY", mz.outputs["Fac"], 0.9))
    up = math_node(Nd, L, "ADD", up, math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "SUBTRACT", 1.0, ao.outputs["AO"]), 0.8))
    mm = N(Nd, "ShaderNodeMapRange", **{"From Min": 1.25 - musgo * 0.5, "From Max": 1.4 - musgo * 0.5}); L(up, mm.inputs["Value"])
    mcol = mix_rgb(Nd, L, mz.outputs["Fac"], (0.06, 0.13, 0.03, 1), (0.24, 0.33, 0.07, 1))
    col = mix_rgb(Nd, L, mm.outputs["Result"], col, mcol)
    L(col, b.inputs["Base Color"])
    rough = math_node(Nd, L, "ADD", 0.82, math_node(Nd, L, "MULTIPLY", mm.outputs["Result"], 0.15))
    L(rough, b.inputs["Roughness"])
    # relevo: erosão + (opcional) entalhes rúnicos em faixas
    h = math_node(Nd, L, "ADD", math_node(Nd, L, "MULTIPLY", fine.outputs["Fac"], 0.6), math_node(Nd, L, "MULTIPLY", nz.outputs["Fac"], 0.4))
    if entalhe:
        sepo = N(Nd, "ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sepo.inputs[0])
        v2 = N(Nd, "ShaderNodeTexVoronoi", Scale=5.5, _feature="DISTANCE_TO_EDGE", Randomness=0.85); L(tc.outputs["Object"], v2.inputs["Vector"])
        lin = math_node(Nd, L, "LESS_THAN", v2.outputs["Distance"], 0.045)
        wv = N(Nd, "ShaderNodeTexWave", Scale=1.6, Distortion=0.0, _bands_direction="Z", _wave_profile="SQUARE" if False else "SIN"); L(tc.outputs["Object"], wv.inputs["Vector"])
        faixa = math_node(Nd, L, "GREATER_THAN", wv.outputs["Fac"], 0.72)
        rune = math_node(Nd, L, "MULTIPLY", lin, faixa)
        borda = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "LESS_THAN", math_node(Nd, L, "ABSOLUTE", math_node(Nd, L, "SUBTRACT", wv.outputs["Fac"], 0.72)), 0.025), 1.0)
        cav = math_node(Nd, L, "MAXIMUM", rune, borda)
        h = math_node(Nd, L, "SUBTRACT", h, math_node(Nd, L, "MULTIPLY", cav, 1.2))
        L(mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", cav, 0.55), col, (0.1, 0.08, 0.1, 1)), b.inputs["Base Color"])
    bp = N(Nd, "ShaderNodeBump", Strength=0.55, Distance=0.02); L(h, bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m

M_PEDRA = mat_pedra("pedra")
M_ENTALHE = mat_pedra("pedra_entalhada", (0.6, 0.53, 0.47), 0.45, True)
M_ESCURA = mat_pedra("pedra_escura", (0.38, 0.33, 0.33), 0.7)
M_ESTATUA = mat_pedra("estatua", (0.5, 0.5, 0.5), 0.5, False, 2.0)

def mat_chao():
    m, Nd, L, b = new_mat("lajes")
    tc = N(Nd, "ShaderNodeTexCoord")
    br = N(Nd, "ShaderNodeTexBrick", Scale=1.0, **{"Mortar Size": 0.025, "Brick Width": 1.3, "Row Height": 0.9, "Bias": 0.0})
    br.offset = 0.5; br.squash_frequency = 1
    br.inputs["Color1"].default_value = (0.55, 0.49, 0.43, 1); br.inputs["Color2"].default_value = (0.42, 0.38, 0.35, 1)
    br.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1)
    mp = N(Nd, "ShaderNodeMapping"); L(tc.outputs["Object"], mp.inputs["Vector"])
    L(mp.outputs[0], br.inputs["Vector"])
    nz = N(Nd, "ShaderNodeTexNoise", Scale=1.0, Detail=8.0); L(tc.outputs["Object"], nz.inputs["Vector"])
    crk = N(Nd, "ShaderNodeTexVoronoi", Scale=1.3, _feature="DISTANCE_TO_EDGE"); L(tc.outputs["Object"], crk.inputs["Vector"])
    rach = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "LESS_THAN", crk.outputs["Distance"], 0.018), math_node(Nd, L, "GREATER_THAN", nz.outputs["Fac"], 0.5))
    junta = math_node(Nd, L, "MAXIMUM", math_node(Nd, L, "LESS_THAN", br.outputs["Fac"], 0.5), rach)
    pedra = mix_rgb(Nd, L, nz.outputs["Fac"], br.outputs["Color"], (0.3, 0.27, 0.27, 1), "MULTIPLY")
    mz = N(Nd, "ShaderNodeTexNoise", Scale=0.7, Detail=6.0); L(tc.outputs["Object"], mz.inputs["Vector"])
    mus = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.5, "From Max": 0.62}); L(mz.outputs["Fac"], mus.inputs["Value"])
    mcol = (0.12, 0.2, 0.05, 1)
    pedra = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", mus.outputs["Result"], 0.8), pedra, mcol)
    col = mix_rgb(Nd, L, junta, pedra, (0.1, 0.16, 0.05, 1))
    L(col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.9
    bp = N(Nd, "ShaderNodeBump", Strength=0.6, Distance=0.03); L(math_node(Nd, L, "SUBTRACT", nz.outputs["Fac"], junta), bp.inputs["Height"])
    L(bp.outputs["Normal"], b.inputs["Normal"])
    return m
M_CHAO = mat_chao()

def mat_cristal():
    m, Nd, L, b = new_mat("cristal")
    tc = N(Nd, "ShaderNodeTexCoord"); lw = N(Nd, "ShaderNodeLayerWeight", Blend=0.4)
    nz = N(Nd, "ShaderNodeTexNoise", Scale=4.0, Detail=4.0, Distortion=2.0); L(tc.outputs["Object"], nz.inputs["Vector"])
    veia = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.45, "From Max": 0.75}); L(nz.outputs["Fac"], veia.inputs["Value"])
    b.inputs["Base Color"].default_value = (0.35, 0.12, 0.75, 1)
    b.inputs["Roughness"].default_value = 0.12
    b.inputs["Coat Weight"].default_value = 0.6
    ecol = mix_rgb(Nd, L, veia.outputs["Result"], (0.36, 0.08, 0.95, 1), (0.85, 0.55, 1.0, 1))
    L(ecol, b.inputs["Emission Color"])
    L(math_node(Nd, L, "ADD", 1.1, math_node(Nd, L, "MULTIPLY", lw.outputs["Fresnel"], 3.5)), b.inputs["Emission Strength"])
    return m
M_CRISTAL = mat_cristal()

def simples(name, cor, rough=0.8, emis=None, es=0.0, sss=False):
    m, Nd, L, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*cor, 1); b.inputs["Roughness"].default_value = rough
    if emis: b.inputs["Emission Color"].default_value = (*emis, 1); b.inputs["Emission Strength"].default_value = es
    return m
def mat_folha():
    m, Nd, L, b = new_mat("folha")
    ob = N(Nd, "ShaderNodeObjectInfo")
    geo = N(Nd, "ShaderNodeNewGeometry")
    r = N(Nd, "ShaderNodeTexNoise", Scale=40.0); L(geo.outputs["Position"], r.inputs["Vector"])
    L(mix_rgb(Nd, L, r.outputs["Fac"], (0.04, 0.12, 0.02, 1), (0.2, 0.32, 0.06, 1)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Subsurface Weight"].default_value = 0.0
    return m
M_FOLHA = mat_folha()
M_RAMO = simples("ramo", (0.12, 0.08, 0.05), 0.9)
M_OCO = simples("oco", (0.01, 0.008, 0.012), 1.0)
M_OLHO = simples("olho", (0.6, 0.3, 1.0), 0.5, (0.7, 0.35, 1.0), 9.0)

def obj(name, bm, mat, smooth=True):
    return link_obj(name, bm, mat, smooth)

# ---------------- chão do topo da ilha (com borda quebrada atrás) ----------------
bm = bmesh.new()
X0, X1, Y0, Y1 = -19.0, 19.0, -4.0, 7.5
nx, ny = 190, 46
grid = {}
def borda_y(x):  # onde termina o platô
    return 5.6 + 1.2 * noise.noise(Vector((x * 0.18, 0.3, 0))) + 0.5 * noise.noise(Vector((x * 0.7, 1.1, 0)))
for j in range(ny + 1):
    for i in range(nx + 1):
        x = X0 + (X1 - X0) * i / nx; y = Y0 + (Y1 - Y0) * j / ny
        z = 0.0
        if y > 0.3: z = 0.06 * noise.noise(Vector((x * 0.8, y * 0.8, 0))) + 0.04 * noise.noise(Vector((x * 3, y * 3, 2)))
        if y > borda_y(x): continue
        grid[i, j] = bm.verts.new((x, y, z))
for j in range(ny):
    for i in range(nx):
        q = [grid.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
        if all(q): bm.faces.new(q)
# face do penhasco: extruda a borda pra baixo
bm.edges.ensure_lookup_table()
bnd = [e for e in bm.edges if e.is_boundary and all(v.co.y > 1.0 for v in e.verts)]
res = bmesh.ops.extrude_edge_only(bm, edges=bnd)
for v in [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]:
    v.co.z -= 3.0 + 1.5 * noise.noise(v.co * 0.6); v.co.y -= 0.4 + 0.3 * noise.noise(v.co * 1.3)
chao = obj("Chao", bm, M_CHAO, False)

# ---------------- arco central partido ----------------
pedra = bmesh.new(); entalhe = bmesh.new(); escura = bmesh.new()
AX, AY, AR, AW, AD = 0.0, 3.2, 2.1, 0.8, 1.0   # centro, raio interno, largura do aduela, profundidade
PIER_H = 3.8
for s in (-1, 1):
    px = AX + s * (AR + AW / 2)
    bloco(pedra, (AW + 0.45, AD + 0.45, 0.4), (px, AY, 0.2), seed=11 + s, amp=0.02)
    z = 0.4; k = 0
    while z < PIER_H - 0.01:
        h = 0.62 if k % 2 == 0 else 0.52
        h = min(h, PIER_H - z)
        tgt = entalhe if k in (2, 5) else pedra
        bloco(tgt, (AW + (0.06 if tgt is entalhe else 0), AD + (0.06 if tgt is entalhe else 0), h - 0.02), (px + random.uniform(-0.02, 0.02), AY, z + h / 2), (0, 0, random.uniform(-0.02, 0.02)), seed=20 + k + s * 50, amp=0.025)
        z += h; k += 1
    # impostas (capitel do pilar)
    bloco(entalhe, (AW + 0.35, AD + 0.3, 0.32), (px, AY, PIER_H + 0.16), seed=30 + s, amp=0.02)
SPRING = PIER_H + 0.32
NV = 15
for i in range(NV):
    a0 = math.pi * i / NV; a1 = math.pi * (i + 1) / NV
    if 0.62 * math.pi < a1 <= 0.86 * math.pi + 0.01 and i not in (): pass
    # lado direito (a perto de 0) partido: faltam as aduelas 0..4 exceto a de baixo
    if i in (1, 2, 3, 4): continue
    g = 0.012
    ri, ro = AR, AR + AW + (0.12 if i == NV // 2 else 0.0)
    cs = []
    for (r, a, y) in [(ri, a0 + g, AY - AD / 2), (ri, a1 - g, AY - AD / 2), (ri, a0 + g, AY + AD / 2), (ri, a1 - g, AY + AD / 2),
                      (ro, a0 + g, AY - AD / 2), (ro, a1 - g, AY - AD / 2), (ro, a0 + g, AY + AD / 2), (ro, a1 - g, AY + AD / 2)]:
        cs.append((AX + math.cos(math.pi - a if False else a) * r * (1 if True else 1), y, SPRING + math.sin(a) * r))
    # ordem do hexa: (u: ao longo do ângulo) (w: profundidade y) (t: raio)
    corners = [cs[0], cs[1], cs[2], cs[3], cs[4], cs[5], cs[6], cs[7]]
    sag = (0, 0, -0.04 if i == 5 else 0)
    corners = [tuple(Vector(c) + Vector(sag)) for c in corners]
    hexa(entalhe if i % 3 == 1 else pedra, corners, seed=40 + i, amp=0.02)
# muro acima do arco (tímpano em ruína) só no lado esquerdo, assentado no extradorso
RE = AR + AW
def extr(x): return SPRING + math.sqrt(max(0.0, RE * RE - x * x)) if abs(x) < RE else SPRING
for k in range(6):
    z0 = SPRING + k * 0.48; z1 = z0 + 0.46
    xa = AX - RE - 0.25 + (0.25 if k % 2 else 0); x1 = AX - 0.4 - k * 0.5 + random.uniform(-0.2, 0.2)
    xx = xa
    while xx < x1 - 0.15:
        w = min(random.uniform(0.6, 1.0), x1 - xx)
        e0, e1 = extr(xx) + 0.02, extr(xx + w) + 0.02
        if e0 >= z1 - 0.12 and e1 >= z1 - 0.12: xx += w; continue
        b0, b1 = max(z0, e0), max(z0, e1)
        y0, y1 = AY - AD * 0.45, AY + AD * 0.45
        cs = [(xx, y0, b0), (xx + w - 0.02, y0, b1), (xx, y1, b0), (xx + w - 0.02, y1, b1),
              (xx, y0, z1), (xx + w - 0.02, y0, z1), (xx, y1, z1), (xx + w - 0.02, y1, z1)]
        hexa(pedra, cs, seed=60 + k * 10 + int(xx * 10), amp=0.025)
        xx += w
# aduelas caídas no chão
for k, (x, y, rz) in enumerate([(2.9, 1.7, 0.5), (3.7, 2.4, -0.3), (1.9, 0.9, 1.2), (4.3, 1.1, 0.2), (3.1, 0.4, 2.0)]):
    bloco(pedra if k % 2 else entalhe, (0.95, 0.85, 0.55), (x, y, 0.22), (random.uniform(-0.3, 0.3), random.uniform(-0.25, 0.25), rz), seed=80 + k, amp=0.04)

# ---------------- colunatas ----------------
cols = [(-7.2, 2.6, 5.4, False), (-10.3, 3.2, 5.4, False), (-13.4, 3.8, 3.4, True), (-16.4, 4.2, 4.6, True),
        (7.8, 2.8, 3.6, True), (10.8, 3.3, 5.4, False), (13.8, 3.9, 5.4, False), (16.8, 4.3, 2.2, True)]
for k, (x, y, h, q) in enumerate(cols):
    coluna(pedra, x, y, h, 0.42, q, seed=100 + k)
# arquitraves sobre os pares inteiros
for (xa, ya), (xb, yb) in [((-7.2, 2.6), (-10.3, 3.2)), ((10.8, 3.3), (13.8, 3.9))]:
    top = 5.4 + 0.72
    cx, cy = (xa + xb) / 2, (ya + yb) / 2
    L_ = math.hypot(xb - xa, yb - ya) + 1.4
    ang = math.atan2(yb - ya, xb - xa)
    bloco(entalhe, (L_, 0.95, 0.62), (cx, cy, top + 0.31), (0, 0, ang), seed=150 + int(xa), amp=0.03, cuts=8)
    bloco(pedra, (L_ * 0.55, 0.9, 0.42), (cx - 0.4, cy, top + 0.62 + 0.21), (0, 0.02, ang), seed=160 + int(xa), amp=0.04, cuts=6)
# arquitrave caída e tambores tombados
bloco(entalhe, (2.6, 0.9, 0.6), (-12.0, 1.4, 0.3), (0, 0, 0.35), seed=170, amp=0.04, cuts=8)
for k, (x, y, rz) in enumerate([(8.8, 1.1, 0.4), (-14.6, 2.3, -0.8), (15.4, 2.0, 1.2)]):
    lathe(pedra, [(0.4, -0.45, 1), (0.4, 0.45, 1)], 32, Matrix.Translation((x, y, 0.38)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(1.5708, 4, "Y"), 16, 0.035, seed=180 + k)

# ---------------- muretas e degraus ----------------
for k, (x0, x1, y, h) in enumerate([(-6.0, -3.6, 4.6, 1.1), (3.6, 6.4, 4.6, 0.7), (-17.5, -14.8, 5.0, 0.9), (12.0, 15.0, 5.0, 1.3)]):
    xx = x0
    for row in range(int(h / 0.45) + 1):
        xx = x0 + (0.3 if row % 2 else 0)
        zz = row * 0.45
        while xx < x1 - random.uniform(0, 0.8) * (row / 3):
            w = random.uniform(0.6, 1.0)
            bloco(escura if random.random() < 0.3 else pedra, (w - 0.03, 0.6, 0.43), (xx + w / 2, y, zz + 0.22), (0, 0, random.uniform(-0.04, 0.04)), seed=200 + k * 50 + row * 7 + int(xx * 3), amp=0.03)
            xx += w
# degraus largos sob o arco
for k in range(2):
    bloco(pedra, (7.5 - k * 1.4, 2.6 - k * 0.6, 0.18), (0, AY - 0.4 + k * 0.2, 0.09 + k * 0.18), seed=230 + k, amp=0.02, cuts=8)
# entulho espalhado
for k in range(26):
    x = random.uniform(-17, 17); y = random.uniform(0.4, 5.0)
    if abs(x) < 1.8 and y > 1.5: continue
    s = random.uniform(0.15, 0.5)
    bloco(escura if k % 3 == 0 else pedra, (s * random.uniform(1, 1.8), s * random.uniform(0.8, 1.4), s * random.uniform(0.6, 1)), (x, y, s * 0.3),
          (random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4), random.uniform(0, 6)), seed=300 + k, amp=0.03)

# ---------------- pedestais + estátuas ----------------
estatuas = []
for k, (x, y) in enumerate([(-4.4, 1.6), (4.6, 1.6)]):
    bloco(entalhe, (1.45, 1.35, 0.95), (x, y, 0.48), seed=400 + k, amp=0.025, cuts=6)
    bloco(pedra, (1.7, 1.6, 0.2), (x, y, 0.1), seed=410 + k, amp=0.02)
    bloco(pedra, (1.55, 1.45, 0.14), (x, y, 1.0), seed=420 + k, amp=0.02)
    est, olhos = sant_estatua.construir("Estatua%d" % k, k, 7 + k)
    S = 2.2
    est.scale = (S, S, S); est.location = (x, y, 1.07); est.rotation_euler = (0, 0, math.radians(8 if x > 0 else -8))
    est.data.materials.append(M_ESTATUA)
    # material escuro dentro do capuz: faces mais internas da cabeça
    for o in olhos:
        o.data.materials.append(M_OCO if o.name.endswith("_oco") else M_OLHO); o.parent = est
    estatuas.append(est)
# uma estátua perdeu o braço da espada? — lasca na base da da direita
bloco(pedra, (0.5, 0.4, 0.3), (5.4, 1.0, 0.15), (0.3, 0.2, 0.9), seed=430, amp=0.04)

# ---------------- cristais ----------------
cr = bmesh.new()
cristal(cr, (-6.0, 1.3, 0.0), 9, 3.6, 0.42, 501)
cristal(cr, (9.4, 1.9, 0.0), 11, 4.4, 0.5, 502)
cristal(cr, (-2.1, 4.0, 0.0), 5, 1.4, 0.22, 503)
cristal(cr, (14.9, 4.6, 0.0), 6, 2.2, 0.3, 504)
cristal(cr, (-15.2, 5.1, 0.0), 7, 2.6, 0.32, 505)
cristal(cr, (-11.0, 3.0, 6.75), 4, 0.9, 0.16, 506, 0.9)   # cristal brotando da arquitrave
cristal(cr, (2.7, 4.0, 0.0), 4, 1.0, 0.18, 507)
# grande fragmento flutuante atrás do arco (coração do santuário) + lascas em órbita
fl = bmesh.new()
for sgn in (1, -1):
    seg = 6; rads = [0.55, 0.62, 0.5, 0.6, 0.52, 0.58]
    hh = 1.9 if sgn > 0 else 1.1
    anel = [fl.verts.new((0.0 + rads[j] * math.cos(j * 1.047), 6.4 + rads[j] * math.sin(j * 1.047) * 0.8, 5.0)) for j in range(seg)]
    tip = fl.verts.new((0.08 * sgn, 6.4, 5.0 + sgn * hh))
    for j in range(seg):
        jj = (j + 1) % seg
        fl.faces.new((anel[j], anel[jj], tip) if sgn > 0 else (anel[jj], anel[j], tip))
rnd = random.Random(9)
for k in range(7):
    a = k / 7 * math.tau
    cristal(fl, (math.cos(a) * 1.6, 6.4 + math.sin(a) * 0.6, 4.6 + math.sin(a * 2) * 0.5 + 0.15), 1, 0.45, 0.1, 520 + k, 0.0)
obj("CristalFlutuante", fl, M_CRISTAL, False)
lp = bpy.data.objects.new("LuzNucleo", bpy.data.lights.new("LuzNucleo", "POINT")); sc.collection.objects.link(lp)
lp.location = (0, 5.6, 5.0); lp.data.energy = 500; lp.data.color = (0.62, 0.32, 1.0); lp.data.shadow_soft_size = 0.8
obj("Cristais", cr, M_CRISTAL, False)
# luz violeta dos cristais (pontuais, mais limpas que só emissão)
for (x, y, z, e) in [(-6.0, 0.6, 1.4, 260), (9.4, 1.2, 1.7, 320), (-15.2, 4.6, 1.0, 120), (14.9, 4.0, 1.0, 120), (-2.1, 3.5, 0.6, 60)]:
    lp = bpy.data.objects.new("LuzCristal", bpy.data.lights.new("LuzCristal", "POINT")); sc.collection.objects.link(lp)
    lp.location = (x, y, z); lp.data.energy = e; lp.data.color = (0.62, 0.32, 1.0); lp.data.shadow_soft_size = 0.6

# ---------------- hera ----------------
fol = bmesh.new(); ram = bmesh.new()
for k in range(9):  # caindo do arco
    a = math.radians(random.uniform(95, 175))
    r = AR + AW * 0.5
    hera_pendurada(fol, ram, (AX + math.cos(a) * r, AY - AD / 2 - 0.05, SPRING + math.sin(a) * r - 0.1), random.uniform(1.0, 3.2), 600 + k)
for k in range(8):  # das arquitraves
    x = random.choice([random.uniform(-11.4, -6.4), random.uniform(10.2, 14.4)])
    y = 2.6 + (x + 7.2) / -3.1 * 0.6 if x < 0 else 3.3 + (x - 10.8) / 3.0 * 0.6
    hera_pendurada(fol, ram, (x, y - 0.5, 6.05), random.uniform(1.2, 3.6), 650 + k)
hera_parede(fol, ram, -AR - AW / 2, 0.3, AY - AD / 2 - 0.03, 3.6, 700)
hera_parede(fol, ram, AR + AW / 2, 0.3, AY - AD / 2 - 0.03, 1.8, 701)
hera_parede(fol, ram, -4.4, 0.1, 1.6 - 0.7, 0.9, 702, 0.9)
hera_parede(fol, ram, -10.3, 0.5, 3.2 - 0.45, 4.5, 703, 0.4)
hera_parede(fol, ram, 13.8, 0.5, 3.9 - 0.45, 3.0, 704, 0.4)
obj("Hera", fol, M_FOLHA, False); obj("Ramos", ram, M_RAMO, True)

obj("Pedra", pedra, M_PEDRA); obj("Entalhe", entalhe, M_ENTALHE); obj("PedraEscura", escura, M_ESCURA)

# ---------------- luz e câmera ----------------
sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); sc.collection.objects.link(sun)
d = Vector((0.452, 0.645, -0.616)).normalized()
sun.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
sun.data.energy = 4.0; sun.data.color = (1.0, 0.76, 0.55); sun.data.angle = math.radians(1.5)
w = bpy.data.worlds.new("W"); sc.world = w
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.55, 0.42, 0.7, 1); bg.inputs["Strength"].default_value = 0.65
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
D, W, H, CY, EYE = 16.0, 32.0, 10.0, 4.5, 1.45
cam.location = (0, -D, EYE); cam.rotation_euler = (math.radians(90), 0, 0)
cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36.0
cam.data.lens = 36.0 / 2 / (W / 2 / D); cam.data.shift_y = (CY - EYE) / W
setup_render(sc, SAMPLES, RX, int(RX * H / W), OUT, transparent=True)
bpy.ops.wm.save_as_mainfile(filepath="/home/ruina/work/out/santuario/ruinas.blend")
bpy.ops.render.render(write_still=True)
print("RENDER OK", OUT)
