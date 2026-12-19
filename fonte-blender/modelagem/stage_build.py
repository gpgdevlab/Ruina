# Cenário: fachada de sobrados do Recife Antigo (Rua do Bom Jesus), renderizada de frente
# em projeção ortográfica pra virar o fundo do palco no Godot.
import bpy, bmesh, math, random, sys
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(args[0]) if args else 64
RES = int(args[1]) if len(args) > 1 else 4096
OUT = args[2] if len(args) > 2 else "/home/ruina/work/out/stage/fachada.png"
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------- materiais ----------------
def node_mat(name):
    m = bpy.data.materials.new(name); nt = m.node_tree
    return m, nt, nt.nodes["Principled BSDF"]

def reboco(name, cor):
    """Reboco pintado: variação de cor, sujeira subindo do chão e escorridos de chuva."""
    m, nt, b = node_mat(name); N = nt.nodes; Lk = nt.links.new
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 8
    Lk(tc.outputs["Object"], nz.inputs["Vector"])
    # escorridos: ruído esticado na vertical
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (6.0, 6.0, 0.35)
    Lk(tc.outputs["Object"], mp.inputs["Vector"])
    st = N.new("ShaderNodeTexNoise"); st.inputs["Scale"].default_value = 3.0; st.inputs["Detail"].default_value = 4
    Lk(mp.outputs["Vector"], st.inputs["Vector"])
    sr = N.new("ShaderNodeMapRange"); sr.inputs["From Min"].default_value = 0.55; sr.inputs["From Max"].default_value = 0.75
    Lk(st.outputs["Fac"], sr.inputs["Value"])
    # sujeira de baixo: altura (z do objeto) de 0 a 1.4 m
    sep = N.new("ShaderNodeSeparateXYZ"); Lk(tc.outputs["Object"], sep.inputs["Vector"])
    gr = N.new("ShaderNodeMapRange"); gr.inputs["From Min"].default_value = 0.0; gr.inputs["From Max"].default_value = 1.6
    gr.inputs["To Min"].default_value = 1.0; gr.inputs["To Max"].default_value = 0.0
    Lk(sep.outputs["Z"], gr.inputs["Value"])
    c1 = N.new("ShaderNodeMix"); c1.data_type = "RGBA"; c1.blend_type = "MULTIPLY"
    c1.inputs["A"].default_value = (*cor, 1); Lk(nz.outputs["Fac"], c1.inputs["Factor"])
    c1.inputs["B"].default_value = (0.82, 0.8, 0.76, 1)
    c2 = N.new("ShaderNodeMix"); c2.data_type = "RGBA"; c2.blend_type = "MULTIPLY"
    Lk(c1.outputs["Result"], c2.inputs["A"]); c2.inputs["B"].default_value = (0.55, 0.5, 0.45, 1)
    mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
    Lk(sr.outputs["Result"], mx.inputs[0]); Lk(gr.outputs["Result"], mx.inputs[1])
    m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = 0.85
    Lk(mx.outputs[0], m2.inputs[0]); Lk(m2.outputs[0], c2.inputs["Factor"])
    Lk(c2.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.92
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15
    fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 60; Lk(tc.outputs["Object"], fine.inputs["Vector"])
    Lk(fine.outputs["Fac"], bp.inputs["Height"]); Lk(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def simples(name, cor, rough=0.6, metal=0.0, emis=None, e_str=0.0):
    m, nt, b = node_mat(name)
    b.inputs["Base Color"].default_value = (*cor, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1); b.inputs["Emission Strength"].default_value = e_str
    return m

def madeira(name, cor):
    m, nt, b = node_mat(name); N = nt.nodes; Lk = nt.links.new
    tc = N.new("ShaderNodeTexCoord")
    w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"
    w.inputs["Scale"].default_value = 18; w.inputs["Distortion"].default_value = 6; w.inputs["Detail"].default_value = 3
    Lk(tc.outputs["Object"], w.inputs["Vector"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*cor, 1); mix.inputs["B"].default_value = (cor[0] * 0.6, cor[1] * 0.6, cor[2] * 0.6, 1)
    mr = N.new("ShaderNodeMath"); mr.operation = "MULTIPLY"; mr.inputs[1].default_value = 0.45
    Lk(w.outputs["Fac"], mr.inputs[0]); Lk(mr.outputs[0], mix.inputs["Factor"])
    Lk(mix.outputs["Result"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.7
    return m

CORES = [(0.95, 0.32, 0.42), (0.98, 0.7, 0.1), (0.16, 0.5, 0.85), (0.2, 0.68, 0.45),
         (0.93, 0.42, 0.12), (0.55, 0.3, 0.72), (0.98, 0.84, 0.45), (0.85, 0.16, 0.18), (0.1, 0.62, 0.66)]
MADEIRAS = [(0.12, 0.32, 0.2), (0.1, 0.22, 0.42), (0.35, 0.16, 0.08), (0.55, 0.12, 0.1)]
M_TRIM = reboco("friso", (0.93, 0.9, 0.84))
M_PEDRA = reboco("pedra", (0.52, 0.5, 0.47))
M_FERRO = simples("ferro", (0.03, 0.03, 0.035), 0.45, 0.7)
M_ESCURO = simples("interior", (0.012, 0.009, 0.007), 0.9, 0.0, (1.0, 0.55, 0.25), 0.02)
M_VIDRO = simples("vidro", (0.02, 0.025, 0.03), 0.08, 0.0)
M_LUZ = simples("lampiao", (1, 0.9, 0.7), 0.3, 0.0, (1.0, 0.72, 0.38), 25.0)
M_TELHA = reboco("telha", (0.6, 0.28, 0.16))

# ---------------- geometria acumulada por material ----------------
BM = {}
def bm_for(mat):
    if mat.name not in BM: BM[mat.name] = (bmesh.new(), mat)
    return BM[mat.name][0]

def caixa(mat, x0, x1, y0, y1, z0, z1):
    """y negativo = pra frente (lado da câmera)."""
    bm = bm_for(mat)
    vs = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    idx = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for f in idx: bm.faces.new([vs[i] for i in f])

def cilindro(mat, x, y, z0, z1, r, seg=8):
    bm = bm_for(mat)
    ring0 = [bm.verts.new((x + r * math.cos(a), y + r * math.sin(a), z0)) for a in [i * 2 * math.pi / seg for i in range(seg)]]
    ring1 = [bm.verts.new((v.co.x, v.co.y, z1)) for v in ring0]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
    bm.faces.new(list(reversed(ring0))); bm.faces.new(ring1)

def esfera(mat, c, r):
    bm = bm_for(mat)
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=r, matrix=__import__("mathutils").Matrix.Translation(c))

def timpano(mat, xa, xb, zs, z1, y0, y1, seg=12):
    """Pedaço de parede acima de um arco: retângulo menos meio círculo."""
    bm = bm_for(mat)
    r = (xb - xa) / 2; cx = (xa + xb) / 2
    pts = [(xa, zs)] + [(cx - r * math.cos(math.pi * i / seg), zs + r * math.sin(math.pi * i / seg)) for i in range(1, seg)] + [(xb, zs), (xb, z1), (xa, z1)]
    front = [bm.verts.new((x, y0, z)) for x, z in pts]
    back = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(list(reversed(front))); bm.faces.new(back)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))

PAREDE_Y0, PAREDE_Y1 = 0.0, 0.35

def parede_com_vaos(mat, x0, x1, z0, z1, vaos):
    """Preenche a faixa [x0,x1]x[z0,z1] deixando os vãos (xa,xb,za,zb,arco)."""
    vaos = sorted(vaos)
    xs = [x0] + [v for a in vaos for v in (a[0], a[1])] + [x1]
    for i in range(0, len(xs), 2):  # colunas entre vãos
        if xs[i + 1] - xs[i] > 1e-3: caixa(mat, xs[i], xs[i + 1], PAREDE_Y0, PAREDE_Y1, z0, z1)
    for (xa, xb, za, zb, arco) in vaos:
        if za > z0: caixa(mat, xa, xb, PAREDE_Y0, PAREDE_Y1, z0, za)
        topo = zb + ((xb - xa) / 2 if arco else 0)
        if arco: timpano(mat, xa, xb, zb, min(z1, topo + 0.25) if topo + 0.25 < z1 else z1, PAREDE_Y0, PAREDE_Y1)
        if arco and topo + 0.25 < z1: caixa(mat, xa, xb, PAREDE_Y0, PAREDE_Y1, topo + 0.25, z1)
        if not arco and zb < z1: caixa(mat, xa, xb, PAREDE_Y0, PAREDE_Y1, zb, z1)

def moldura(xa, xb, za, zb, arco, larg=0.11, sai=0.035):
    caixa(M_TRIM, xa - larg, xa, -sai, 0.01, za, zb)
    caixa(M_TRIM, xb, xb + larg, -sai, 0.01, za, zb)
    if arco:
        r = (xb - xa) / 2; cx = (xa + xb) / 2; seg = 10
        for i in range(seg):
            a0 = math.pi * i / seg; a1 = math.pi * (i + 1) / seg
            for (a, b) in ((a0, a1),):
                p0 = (cx - (r + larg / 2) * math.cos(a), zb + (r + larg / 2) * math.sin(a))
                p1 = (cx - (r + larg / 2) * math.cos(b), zb + (r + larg / 2) * math.sin(b))
                xm, zm = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
                L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 2 + 0.01
                caixa(M_TRIM, xm - L, xm + L, -sai, 0.01, zm - larg / 2, zm + larg / 2)
        # pedra-chave
        caixa(M_TRIM, cx - 0.09, cx + 0.09, -sai - 0.03, 0.01, zb + r - 0.05, zb + r + larg + 0.12)
    else:
        caixa(M_TRIM, xa - larg, xb + larg, -sai - 0.02, 0.01, zb, zb + larg + 0.04)
        caixa(M_TRIM, xa - larg - 0.06, xb + larg + 0.06, -sai - 0.06, 0.01, zb + larg + 0.04, zb + larg + 0.1)

def porta(xa, xb, za, zb, arco, cor_madeira, aberta=False):
    y = 0.22
    topo = zb + ((xb - xa) / 2 if arco else 0)
    if aberta:
        caixa(M_ESCURO, xa - 0.3, xb + 0.3, y + 1.5, y + 1.6, za, topo + 0.3)  # fundo do salão
        caixa(M_ESCURO, xa - 0.3, xb + 0.3, y + 0.05, y + 1.6, topo, topo + 0.3)  # teto
        caixa(M_ESCURO, xa - 0.3, xa, y + 0.05, y + 1.6, za, topo); caixa(M_ESCURO, xb, xb + 0.3, y + 0.05, y + 1.6, za, topo)
        return
    mad = madeira("porta_%d" % random.randrange(9999), cor_madeira)
    caixa(mad, xa, xb, y, y + 0.06, za, zb)
    meio = (xa + xb) / 2
    # almofadas da porta
    for (a, b) in ((xa + 0.1, meio - 0.05), (meio + 0.05, xb - 0.1)):
        for (c, d) in ((za + 0.2, za + (zb - za) * 0.42), (za + (zb - za) * 0.5, zb - 0.15)):
            caixa(mad, a, b, y - 0.03, y, c, d)
    caixa(M_ESCURO, meio - 0.008, meio + 0.008, y - 0.035, y, za, zb)
    if arco:  # bandeira de vidro em leque
        caixa(M_VIDRO, xa, xb, y + 0.02, y + 0.05, zb, topo)
        cx = meio; r = (xb - xa) / 2
        for k in range(1, 6):
            a = math.pi * k / 6
            L = r; ex, ez = cx - L * math.cos(a) * 0.5, zb + L * math.sin(a) * 0.5
            ang = a
            bm = bm_for(M_TRIM)
            p0 = Vector((cx, y - 0.005, zb)); p1 = Vector((cx - r * math.cos(ang), y - 0.005, zb + r * math.sin(ang)))
            d = (p1 - p0).normalized(); n = Vector((-d.z, 0, d.x)) * 0.015
            vs = [bm.verts.new(p) for p in (p0 - n, p1 - n, p1 + n, p0 + n)]
            bm.faces.new(vs)
        caixa(M_TRIM, xa, xb, y - 0.02, y, zb - 0.03, zb + 0.03)

def janela_sacada(xa, xb, za, zb, cor_madeira, varanda=True):
    y = 0.2
    mad = madeira("venez_%d" % random.randrange(9999), cor_madeira)
    meio = (xa + xb) / 2
    aberta = random.random() < 0.3
    for (a, b, lado) in ((xa, meio, 0), (meio, xb, 1)):
        if aberta and lado == 0:
            caixa(M_ESCURO, a, b, y + 0.05, y + 0.1, za, zb); continue
        caixa(mad, a, b, y, y + 0.05, za, zb)
        # venezianas: ripas inclinadas
        n = int((zb - za - 0.3) / 0.07)
        for k in range(n):
            z = za + 0.15 + k * 0.07
            caixa(mad, a + 0.07, b - 0.07, y - 0.03, y, z, z + 0.035)
        caixa(mad, a, b, y - 0.035, y, za, za + 0.12)
        caixa(mad, a, b, y - 0.035, y, zb - 0.12, zb)
        caixa(mad, a, a + 0.07, y - 0.035, y, za, zb); caixa(mad, b - 0.07, b, y - 0.035, y, za, zb)
    caixa(M_VIDRO, xa, xb, y + 0.03, y + 0.06, zb, zb + 0.35)  # bandeira
    caixa(M_TRIM, xa, xb, y - 0.02, y, zb, zb + 0.04)
    if varanda:
        frente = -0.55
        caixa(M_PEDRA, xa - 0.35, xb + 0.35, frente, 0.05, za - 0.12, za)
        caixa(M_TRIM, xa - 0.38, xb + 0.38, frente - 0.03, 0.05, za - 0.2, za - 0.12)
        # grade de ferro
        caixa(M_FERRO, xa - 0.32, xb + 0.32, frente + 0.02, frente + 0.06, za + 0.95, za + 1.0)
        caixa(M_FERRO, xa - 0.32, xb + 0.32, frente + 0.02, frente + 0.06, za + 0.05, za + 0.09)
        nb = int((xb - xa + 0.64) / 0.11)
        for k in range(nb + 1):
            x = xa - 0.32 + k * (xb - xa + 0.64) / nb
            cilindro(M_FERRO, x, frente + 0.04, za, za + 0.95, 0.009, 6)
        for k in range(nb):  # arabescos simples: anéis no meio
            x = xa - 0.32 + (k + 0.5) * (xb - xa + 0.64) / nb
            caixa(M_FERRO, x - 0.035, x + 0.035, frente + 0.03, frente + 0.05, za + 0.5, za + 0.52)
            caixa(M_FERRO, x - 0.035, x + 0.035, frente + 0.03, frente + 0.05, za + 0.62, za + 0.64)
        for x in (xa - 0.32, xb + 0.32):  # laterais
            for t in range(5):
                cilindro(M_FERRO, x, frente + 0.04 + t * 0.12, za, za + 0.97, 0.009, 6)
            caixa(M_FERRO, x - 0.01, x + 0.01, frente, 0.05, za + 0.95, za + 1.0)
        if random.random() < 0.45: vaso(xa - 0.15, frente + 0.2, za)
        if random.random() < 0.3: vaso(xb + 0.15, frente + 0.2, za)
        # mísulas embaixo da sacada
        for x in (xa - 0.25, xb + 0.25):
            caixa(M_TRIM, x - 0.06, x + 0.06, frente + 0.15, 0.05, za - 0.45, za - 0.2)
            caixa(M_TRIM, x - 0.05, x + 0.05, -0.2, 0.05, za - 0.65, za - 0.45)
    else:
        caixa(M_TRIM, xa - 0.18, xb + 0.18, -0.12, 0.05, za - 0.1, za)

def lampiao(x, z):
    caixa(M_FERRO, x - 0.025, x + 0.025, -0.55, 0.0, z + 0.32, z + 0.36)  # braço
    caixa(M_FERRO, x - 0.06, x + 0.06, -0.02, 0.02, z + 0.2, z + 0.45)
    cx = -0.6
    caixa(M_FERRO, x - 0.13, x + 0.13, cx - 0.13, cx + 0.13, z + 0.28, z + 0.32)
    caixa(M_LUZ, x - 0.1, x + 0.1, cx - 0.1, cx + 0.1, z - 0.05, z + 0.28)
    for dx in (-0.11, 0.11):
        for dy in (-0.11, 0.11):
            caixa(M_FERRO, x + dx - 0.012, x + dx + 0.012, cx + dy - 0.012, cx + dy + 0.012, z - 0.08, z + 0.3)
    caixa(M_FERRO, x - 0.12, x + 0.12, cx - 0.12, cx + 0.12, z - 0.1, z - 0.05)
    caixa(M_FERRO, x - 0.05, x + 0.05, cx - 0.05, cx + 0.05, z + 0.32, z + 0.42)

def sobrado(x0, x1, andares, cor, mad):
    W = x1 - x0
    m = reboco("reboco_%d" % int(x0 * 10), cor)
    alt_terreo, alt_andar = 4.0, 3.5
    n_vaos = max(2, int(W / 1.65))
    passo = W / n_vaos
    larg = min(1.15, passo * 0.62)
    z = 0.0
    alturas = [alt_terreo] + [alt_andar] * (andares - 1)
    abertas = random.sample(range(n_vaos), k=1)
    for i, h in enumerate(alturas):
        vaos = []
        for k in range(n_vaos):
            cx = x0 + passo * (k + 0.5); xa, xb = cx - larg / 2, cx + larg / 2
            if i == 0:
                za, zb, arco = 0.5 if k not in abertas else 0.0, 2.75, True
                if k in abertas: za = 0.0
                vaos.append((xa, xb, za, zb, arco))
            else:
                vaos.append((xa, xb, z + 0.35, z + 2.55, False))
        parede_com_vaos(m, x0, x1, z, z + h, vaos)
        for (xa, xb, za, zb, arco) in vaos:
            moldura(xa, xb, za, zb, arco)
            if i == 0:
                porta(xa, xb, max(za, 0.0), zb, arco, mad, aberta=(za == 0.0))
                if za > 0: caixa(M_PEDRA, xa - 0.05, xb + 0.05, -0.12, 0.3, 0.0, za)  # degrau
            else:
                janela_sacada(xa, xb, za, zb, mad, varanda=(i == 1 or random.random() < 0.5))
        z += h
        # cornija entre andares
        for (sai, a, b) in ((0.06, 0.0, 0.14), (0.12, 0.14, 0.22), (0.2, 0.22, 0.3)):
            caixa(M_TRIM, x0, x1, -sai, 0.05, z - 0.3 + a, z - 0.3 + b)
    # cimalha e platibanda
    caixa(M_TRIM, x0 - 0.02, x1 + 0.02, -0.32, 0.05, z, z + 0.18)
    caixa(m, x0, x1, PAREDE_Y0, PAREDE_Y1, z + 0.18, z + 1.0)
    # painéis rebaixados na platibanda (balaústres)
    nb = int(W / 0.22)
    for k in range(nb):
        x = x0 + 0.35 + k * (W - 0.7) / max(1, nb - 1)
        if abs(((x - x0) % passo) - passo / 2) < larg / 2:
            cilindro(M_TRIM, x, -0.1, z + 0.28, z + 0.82, 0.045, 8)
    caixa(M_TRIM, x0, x1, -0.14, 0.05, z + 0.82, z + 0.95)
    caixa(M_TRIM, x0, x1, -0.14, 0.05, z + 0.18, z + 0.28)
    # pilastras e pinhas
    for x in (x0, x1):
        caixa(M_TRIM, x - 0.2 if x == x1 else x, x if x == x1 else x + 0.2, -0.08, 0.05, 0.5, z + 1.05)
        cilindro(M_TRIM, x + (0.1 if x == x0 else -0.1), -0.05, z + 1.05, z + 1.2, 0.08, 8)
        esfera(M_TRIM, Vector((x + (0.1 if x == x0 else -0.1), -0.05, z + 1.35)), 0.13)
    # frontão no meio em alguns
    if random.random() < 0.5:
        cx = (x0 + x1) / 2
        bm = bm_for(m)
        pts = [(cx - 1.3, z + 1.0), (cx + 1.3, z + 1.0), (cx, z + 1.8)]
        f = [bm.verts.new((x, 0.0, zz)) for x, zz in pts]; bk = [bm.verts.new((x, 0.3, zz)) for x, zz in pts]
        bm.faces.new(list(reversed(f))); bm.faces.new(bk)
        for i in range(3):
            j = (i + 1) % 3; bm.faces.new((f[i], f[j], bk[j], bk[i]))
        esfera(M_TRIM, Vector((cx, -0.05, z + 1.4)), 0.12)
    # embasamento de pedra
    caixa(M_PEDRA, x0, x1, -0.04, 0.05, 0.0, 0.5)
    # telhado aparecendo atrás
    caixa(M_TELHA, x0 + 0.1, x1 - 0.1, 0.4, 6.0, z + 0.9, z + 1.6)
    return z

LETREIROS = ["BAR DO GÊ", "FREVO & CIA", "ARMAZÉM 1922", "CAFÉ BOM JESUS", "MERCEARIA", "ATELIÊ MANGUE", "BOTECO", "SORVETERIA"]
random.shuffle(LETREIROS)
M_LETRA = simples("letra", (0.95, 0.92, 0.85), 0.5)
M_LETRA_ESC = simples("letra_esc", (0.06, 0.05, 0.05), 0.5)
PLACAS = [(0.08, 0.2, 0.32), (0.45, 0.08, 0.08), (0.12, 0.3, 0.15), (0.92, 0.8, 0.5), (0.05, 0.05, 0.06)]
def placa(x0, x1, texto):
    if not texto: return
    cor = random.choice(PLACAS); escura = sum(cor) < 1.2
    cx = (x0 + x1) / 2; w = min(x1 - x0 - 0.9, 0.24 * len(texto) + 0.6)
    caixa(simples("placa_%d" % random.randrange(9999), cor, 0.55), cx - w / 2, cx + w / 2, -0.1, 0.0, 3.25, 3.72)
    caixa(M_TRIM, cx - w / 2 - 0.04, cx + w / 2 + 0.04, -0.08, 0.0, 3.21, 3.25)
    cu = bpy.data.curves.new("txt", "FONT"); cu.body = texto; cu.size = 0.34; cu.extrude = 0.012
    cu.align_x = "CENTER"; cu.align_y = "CENTER"
    t = bpy.data.objects.new("txt", cu); sc.collection.objects.link(t)
    t.location = (cx, -0.115, 3.48); t.rotation_euler = (math.radians(90), 0, 0)
    t.data.materials.append(M_LETRA if escura else M_LETRA_ESC)

def vaso(x, y, z):
    cilindro(M_TELHA, x, y, z, z + 0.22, 0.11, 10)
    M_FOLHA = bpy.data.materials.get("folha") or simples("folha", (0.08, 0.3, 0.06), 0.7)
    for k in range(7):
        c = Vector((x + random.uniform(-0.15, 0.15), y + random.uniform(-0.1, 0.1), z + 0.3 + random.uniform(0, 0.25)))
        esfera(M_FOLHA, c, random.uniform(0.09, 0.16))

ultima = None
# fileira de sobrados de -13 a 13 m
x = -13.5
while x < 13.5:
    W = random.choice([4.2, 4.8, 5.4, 6.0, 3.6])
    andares = random.choice([2, 3, 3, 2])
    cor = random.choice([c for c in CORES if c != ultima]); ultima = cor
    sobrado(x, x + W, andares, cor, random.choice(MADEIRAS))
    if random.random() < 0.6: placa(x, x + W, LETREIROS.pop(0) if LETREIROS else "")
    lampiao(x + W - 0.3 if random.random() < 0.5 else x + 0.3, 3.1)
    x += W

# calçada e meio-fio (só pra fechar a base da imagem)
caixa(M_PEDRA, -14, 14, -2.0, 0.0, -0.2, 0.0)

for name, (bm, mat) in BM.items():
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); me.materials.append(mat)

# ---------------- luz e câmera ----------------
sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); sc.collection.objects.link(sun)
d = Vector((0.452, 0.645, -0.616)).normalized()
sun.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
sun.data.energy = 4.2; sun.data.color = (1.0, 0.86, 0.7); sun.data.angle = math.radians(1.5)
w = bpy.data.worlds.new("W"); sc.world = w
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.45, 0.55, 0.75, 1); bg.inputs["Strength"].default_value = 0.7
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 26.0
cam.location = (0, -40, 6.5); cam.rotation_euler = (math.radians(90), 0, 0)
sc.render.engine = "CYCLES"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x = RES; sc.render.resolution_y = RES // 2
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Base Contrast"
sc.render.image_settings.color_mode = "RGBA"
sc.render.filepath = OUT
bpy.ops.wm.save_as_mainfile(filepath="/home/ruina/work/out/stage/fachada.blend")
bpy.ops.render.render(write_still=True)
print("RENDER OK", OUT)
