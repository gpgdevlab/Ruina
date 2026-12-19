"""Palco 2D do 'Santuário Partido': monta numa cena só as ruínas (de sant_ruinas.py, sem o chão antigo, com
alas laterais novas) e um pátio de lajes antigas em geometria (lajes chanfradas e lascadas, rachadas, faltando,
musgo e terra nas juntas, círculo rúnico embutido) e renderiza duas camadas para o Godot:
  chao.png    câmera virtual em perspectiva (sant2d_const), x -1600..1600, y 436..820 do mundo 2D em 1.25x, alfa além da borda
  ruinas.png  câmera ortográfica levemente inclinada, x -1300..1300, y 100..480 do mundo 2D, em 1.5x (alfa)
Uso: python sant2d_palco.py -- SAMPLES OUTDIR [prev] [so_chao|so_ruinas]"""
import bpy, bmesh, math, random, sys
sys.path.insert(0, "/home/ruina/work/scripts")
from mathutils import Vector, Matrix, noise
from sant2d_const import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(args[0]) if args else 32
OUTDIR = args[1] if len(args) > 1 else "/home/ruina/work/out/sant2d"
PREV = "prev" in args
# ---------------- ruínas (reaproveita sant_ruinas.py sem chão/câmera/render) ----------------
src = open("/home/ruina/work/scripts/sant_ruinas.py").read()
a = src.index("# ---------------- chão do topo da ilha"); b = src.index("# ---------------- arco central partido")
src = src[:a] + src[b:]
src = src[:src.index("# ---------------- luz e câmera")]
sys.argv = ["x"]
ns = {"__name__": "sant_ruinas_2d"}
exec(compile(src, "sant_ruinas", "exec"), ns)
sc = bpy.context.scene
from sant_common import *
from sant_geo import *
M_PEDRA, M_ENTALHE, M_ESCURA, M_CRISTAL = ns["M_PEDRA"], ns["M_ENTALHE"], ns["M_ESCURA"], ns["M_CRISTAL"]
M_FOLHA, M_RAMO = ns["M_FOLHA"], ns["M_RAMO"]

# alas laterais (|x| 19..33) para a camada cobrir a folga de parallax
random.seed(21)
pedra = bmesh.new(); entalhe = bmesh.new(); escura = bmesh.new(); cr = bmesh.new()
fol = bmesh.new(); ram = bmesh.new()
def muro(dest, x0, x1, y, h, seed, rot=0.0):
    rnd = random.Random(seed)
    for row in range(int(h / 0.45) + 1):
        xx = x0 + (0.3 if row % 2 else 0); zz = row * 0.45
        lim = x1 - rnd.uniform(0, 1.6) * row / 2
        while xx < lim:
            w = rnd.uniform(0.6, 1.05)
            bloco(escura if rnd.random() < 0.3 else dest, (w - 0.03, 0.62, 0.43), (xx + w / 2, y + (xx - x0) * rot, zz + 0.22),
                  (0, 0, rnd.uniform(-0.04, 0.04) + math.atan(rot)), seed=seed * 7 + row * 13 + int(xx * 3), amp=0.025)
            xx += w
# esquerda
muro(pedra, -27.5, -21.2, 3.6, 2.0, 901)
coluna(pedra, -19.8, 2.4, 2.9, 0.42, True, 902)
coluna(pedra, -23.6, 1.5, 4.6, 0.42, False, 903)
coluna(pedra, -29.6, 4.4, 1.7, 0.42, True, 904)
coluna(pedra, -32.4, 3.0, 3.6, 0.4, True, 905)
bloco(entalhe, (2.4, 0.9, 0.6), (-25.8, 1.0, 0.3), (0.05, 0, -0.3), seed=906, amp=0.03, cuts=8)
bloco(pedra, (1.0, 0.8, 0.6), (-21.8, 0.9, 0.3), (0, 0, 0.4), seed=907, amp=0.03)
bloco(pedra, (0.7, 0.6, 0.5), (-28.3, 1.9, 0.25), (0, 0.1, 1.1), seed=908, amp=0.03)
cristal(cr, (-24.6, 2.4, 0.0), 8, 2.6, 0.36, 909)
cristal(cr, (-31.0, 3.8, 0.0), 5, 1.4, 0.24, 910)
hera_parede(fol, ram, -23.6, 0.4, 1.5 - 0.45, 3.6, 911, 0.4)
hera_parede(fol, ram, -24.5, 0.6, 3.6 - 0.33, 1.3, 912, 0.8)
# direita
for k in range(3):   # plataforma em degraus de um altar destruído
    bloco(entalhe if k == 1 else pedra, (4.2 - k * 1.1, 2.4 - k * 0.5, 0.32), (23.6, 2.6 + k * 0.15, 0.16 + k * 0.32), seed=920 + k, amp=0.02, cuts=6)
bloco(entalhe, (1.2, 1.1, 1.1), (23.6, 2.9, 1.5), (0, 0, 0.1), seed=924, amp=0.03, cuts=6)
coluna(pedra, 26.8, 2.2, 5.0, 0.42, False, 925)
coluna(pedra, 29.9, 2.8, 2.4, 0.42, True, 926)
# arquitrave caída escorada entre a coluna inteira e o chão
bloco(entalhe, (3.6, 0.85, 0.6), (28.6, 1.4, 2.6), (0, -0.62, 0.15), seed=927, amp=0.03, cuts=8)
muro(pedra, 30.8, 33.5, 4.4, 1.3, 928)
muro(escura, 19.6, 21.8, 4.8, 0.9, 929)
bloco(pedra, (0.9, 0.7, 0.55), (21.0, 1.0, 0.27), (0, 0, 0.7), seed=930, amp=0.03)
cristal(cr, (25.2, 1.2, 0.0), 9, 3.0, 0.4, 931)
cristal(cr, (32.0, 3.6, 0.0), 6, 1.6, 0.26, 932)
for k in range(5):
    hera_pendurada(fol, ram, (26.8 + random.uniform(-0.5, 0.5), 2.2 - 0.5, 5.6), random.uniform(1.0, 2.8), 940 + k)
hera_parede(fol, ram, 29.9, 0.3, 2.8 - 0.45, 2.2, 946, 0.4)
link_obj("AlaPedra", pedra, M_PEDRA); link_obj("AlaEntalhe", entalhe, M_ENTALHE); link_obj("AlaEscura", escura, M_ESCURA)
link_obj("AlaCristais", cr, M_CRISTAL, False); link_obj("AlaHera", fol, M_FOLHA, False); link_obj("AlaRamos", ram, M_RAMO)
for (x, y, z, e) in [(-24.6, 1.8, 1.2, 200), (25.2, 0.6, 1.4, 240)]:
    lp = bpy.data.objects.new("LuzCristal", bpy.data.lights.new("LuzCristal", "POINT")); sc.collection.objects.link(lp)
    lp.location = (x, y, z); lp.data.energy = e; lp.data.color = (0.62, 0.32, 1.0); lp.data.shadow_soft_size = 0.6
RUINAS = [o for o in sc.objects]
for o in RUINAS:
    if o.parent is None: o.location.y += Y_RUINAS

# ---------------- pátio de lajes ----------------
def borda(x):   # onde o platô termina (y), atrás das ruínas
    return Y_RUINAS + 7.2 + 1.4 * noise.noise(Vector((x * 0.07, 0.3, 0))) + 0.5 * noise.noise(Vector((x * 0.35, 1.7, 0)))
def xmax(y): return 1.62 * (y + D) + 4.0
Y_INI = -5.9
CX, CY = CIRC_C

bm = bmesh.new()
L_RND = bm.faces.layers.float.new("rnd")
L_GASTO = bm.faces.layers.float.new("gasto")

def inset_pts(pts, c):
    n = len(pts); out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        e1 = (p1 - p0).normalized(); e2 = (p2 - p1).normalized()
        n1 = Vector((-e1.y, e1.x)); n2 = Vector((-e2.y, e2.x))   # para dentro (polígono anti-horário)
        bis = (n1 + n2); bl = bis.length
        if bl < 1e-4: bis = n1
        else: bis /= bl
        k = max(0.4, bis.dot(n1))
        out.append(p1 + bis * (c / k))
    return out

def area2(pts):
    return sum(pts[i - 1].x * pts[i].y - pts[i].x * pts[i - 1].y for i in range(len(pts))) / 2

def laje(poly, ztop, rnd, mat=0, passo=0.14, cham=0.018, lasca=1.0, tilt=(0.0, 0.0), gasto=0.0, fundo=-0.09):
    pts = [Vector(p) for p in poly]
    if area2(pts) < 0: pts.reverse()
    # subdivide o contorno
    sub = []
    for i in range(len(pts)):
        p, q = pts[i], pts[(i + 1) % len(pts)]
        n = max(1, int((q - p).length / passo))
        for k in range(n): sub.append(p.lerp(q, k / n))
    c0 = sum(sub, Vector((0, 0))) / len(sub)
    off = Vector((rnd * 37.1, rnd * 11.3, 0))
    chips = []
    for p in sub:
        n1 = noise.noise(Vector((p.x * 2.6, p.y * 2.6, 0)) + off)
        n2 = noise.noise(Vector((p.x * 7.0, p.y * 7.0, 3)) + off)
        chips.append(lasca * (max(0.0, n1 - 0.25) * 0.16 + max(0.0, n2 - 0.4) * 0.05))
    inner = inset_pts(sub, cham)
    inner = [ip + (c0 - ip).normalized() * ch * 0.8 for ip, ch in zip(inner, chips)]
    def zt(p): return ztop + (p.x - c0.x) * tilt[0] + (p.y - c0.y) * tilt[1]
    vi = [bm.verts.new((p.x, p.y, zt(p))) for p in inner]
    vo = [bm.verts.new((p.x, p.y, zt(p) - cham * 0.9 - ch * 0.35)) for p, ch in zip(sub, chips)]
    vb = [bm.verts.new((p.x, p.y, fundo)) for p in sub]
    fs = []
    try: fs.append(bm.faces.new(vi))
    except ValueError: pass
    n = len(sub)
    for i in range(n):
        j = (i + 1) % n
        for f in ((vi[i], vo[i], vo[j], vi[j]), (vo[i], vb[i], vb[j], vo[j])):
            try: fs.append(bm.faces.new(f))
            except ValueError: pass
    for f in fs:
        f[L_RND] = rnd; f[L_GASTO] = gasto; f.material_index = mat

def clip(poly, pnt, nrm):   # Sutherland-Hodgman com um semiplano (mantém dot(p-pnt, nrm) >= 0)
    out = []
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]
        da, db = (a - pnt).dot(nrm), (b - pnt).dot(nrm)
        if db >= 0:
            if da < 0: out.append(a + (b - a) * (da / (da - db)))
            out.append(b)
        elif da >= 0: out.append(a + (b - a) * (da / (da - db)))
    return out

rng = random.Random(5)
buracos = []        # centros de lajes faltando (recebem tufos e lascas)
nlajes = 0
y = Y_INI
while True:
    h = rng.uniform(0.78, 1.22)
    y0, y1 = y, y + h
    if y0 > Y_RUINAS + 9: break
    xm = xmax(y1)
    x = -xm + rng.uniform(-0.8, 0)
    longe = y0 > 22
    while x < xm:
        w = rng.uniform(0.85, 1.85) * (1.15 if longe else 1.0)
        g = rng.uniform(0.022, 0.045)
        q = [Vector((x + g / 2, y0 + g / 2)), Vector((x + w - g / 2, y0 + g / 2)), Vector((x + w - g / 2, y1 - g / 2)), Vector((x + g / 2, y1 - g / 2))]
        q = [p + Vector((rng.uniform(-0.012, 0.012), rng.uniform(-0.012, 0.012))) for p in q]
        x += w
        cx_, cy_ = (q[0].x + q[2].x) / 2, (q[0].y + q[2].y) / 2
        if any(p.y > borda(p.x) - 0.25 for p in q): continue
        if any(math.hypot(p.x - CX, p.y - CY) < CIRC_R + 0.22 for p in q): continue
        dcirc = math.hypot(cx_ - CX, cy_ - CY)
        falta = 0.035 + (0.25 if dcirc < CIRC_R + 1.6 else 0) + (0.12 if cy_ > borda(cx_) - 2.5 else 0)
        if rng.random() < falta:
            buracos.append((cx_, cy_, w, h)); continue
        rnd = rng.random()
        zt = rng.uniform(-0.012, 0.01)
        tilt = (rng.uniform(-0.012, 0.012), rng.uniform(-0.012, 0.012))
        passo = 0.14 if cy_ < 14 else 0.3
        gasto = rng.random()
        if rng.random() < 0.2:   # laje partida em dois
            ang = rng.uniform(0, math.pi); nrm = Vector((math.cos(ang), math.sin(ang)))
            pnt = Vector((cx_, cy_)) + nrm * rng.uniform(-0.15, 0.15)
            for s in (1, -1):
                pp = clip(q, pnt + nrm * s * rng.uniform(0.008, 0.02), nrm * s)
                if len(pp) >= 3 and abs(area2(pp)) > 0.04:
                    laje(pp, zt - (0.012 if s < 0 else 0), rnd, 0, passo, tilt=(tilt[0] + rng.uniform(-0.01, 0.01), tilt[1] + rng.uniform(-0.01, 0.01)), gasto=gasto)
        else:
            laje(q, zt, rnd, 0, passo, tilt=tilt, gasto=gasto)
        nlajes += 1
    y = y1
# círculo rúnico: anéis de pedra em setores + medalhão
def setor(r0, r1, a0, a1, gap=0.012):
    n = max(3, int((a1 - a0) * r1 / 0.12))
    out = [Vector((CX + (r1 - gap) * math.cos(a0 + (a1 - a0) * k / n + gap / r1), CY + (r1 - gap) * math.sin(a0 + (a1 - a0) * k / n + gap / r1))) for k in range(n + 1)]
    out = [Vector((CX + (r1 - gap) * math.cos(a0 + gap / r1 + (a1 - a0 - 2 * gap / r1) * k / n), CY + (r1 - gap) * math.sin(a0 + gap / r1 + (a1 - a0 - 2 * gap / r1) * k / n))) for k in range(n + 1)]
    inn = [Vector((CX + (r0 + gap) * math.cos(a0 + gap / r0 + (a1 - a0 - 2 * gap / r0) * k / n), CY + (r0 + gap) * math.sin(a0 + gap / r0 + (a1 - a0 - 2 * gap / r0) * k / n))) for k in range(n + 1)]
    return list(reversed(out)) + inn   # ordem horária -> laje() corrige
for (r0, r1, nseg, a_off) in [(2.96, CIRC_R, 22, 0.05), (2.04, 2.96, 14, 0.13), (1.06, 2.04, 9, 0.3)]:
    for k in range(nseg):
        a0 = a_off + 2 * math.pi * k / nseg; a1 = a_off + 2 * math.pi * (k + 1) / nseg
        laje(setor(r0, r1, a0, a1), rng.uniform(-0.004, 0.012), rng.random(), 1, 0.12, 0.014, 0.6,
             tilt=(rng.uniform(-0.006, 0.006), rng.uniform(-0.006, 0.006)), gasto=rng.random())
laje([Vector((CX + 1.045 * math.cos(2 * math.pi * k / 64), CY + 1.045 * math.sin(2 * math.pi * k / 64))) for k in range(64)],
     0.012, 0.5, 1, 0.12, 0.014, 0.4, gasto=0.3)
chao = link_obj("Lajes", bm, None, False)
print("lajes:", nlajes)

# solo (terra/musgo) sob tudo, até a borda do platô
bs = bmesh.new()
NX, NY = 500, 70
rows = []
for j in range(NY + 1):
    t = j / NY
    row = []
    for i in range(NX + 1):
        xx = -110 + 220 * i / NX
        yy = Y_INI - 0.5 + t * (borda(xx) - Y_INI + 0.5)
        zz = -0.035 + 0.02 * noise.noise(Vector((xx * 0.9, yy * 0.9, 5)))
        if j == NY: zz -= 0.05
        row.append(bs.verts.new((xx, yy, zz)))
    rows.append(row)
for j in range(NY):
    for i in range(NX):
        bs.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
# beirada: cai um pouco além da borda (some no horizonte)
last = rows[-1]; drop = [bs.verts.new((v.co.x, v.co.y + 0.6, v.co.z - 1.5)) for v in last]
for i in range(NX): bs.faces.new((last[i], last[i + 1], drop[i + 1], drop[i]))
solo = link_obj("Solo", bs, None, True)

# tufos de capim (borda do platô, buracos, algumas juntas perto) e lascas de pedra
bg_ = bmesh.new(); bl = bmesh.new()
L_LR = bl.faces.layers.float.new("rnd")
def tufo(c, alt, n, rnd):
    for k in range(n):
        a = rnd.uniform(0, math.tau); r = rnd.uniform(0, 0.06)
        base = Vector((c.x + r * math.cos(a), c.y + r * math.sin(a), c.z - 0.01))
        hh = alt * rnd.uniform(0.5, 1.0); lean = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * hh * 0.35
        w = 0.012 + 0.01 * rnd.random(); side = Vector((math.cos(a + 1.57), math.sin(a + 1.57), 0)) * w
        v0 = bg_.verts.new(base - side); v1 = bg_.verts.new(base + side)
        v2 = bg_.verts.new(base + lean * 0.5 + Vector((0, 0, hh * 0.55)) + side * 0.6); v3 = bg_.verts.new(base + lean * 0.5 + Vector((0, 0, hh * 0.55)) - side * 0.6)
        v4 = bg_.verts.new(base + lean + Vector((0, 0, hh)))
        bg_.faces.new((v0, v1, v2, v3)); bg_.faces.new((v3, v2, v4))
def lasca(c, s, rnd):
    pts = [Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1) * 0.8, rnd.uniform(0, 0.7))) * s for _ in range(9)]
    pts += [Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * s for _ in range(3)]
    tmp = bmesh.new()
    for p in pts: tmp.verts.new(p)
    bmesh.ops.convex_hull(tmp, input=tmp.verts[:])
    rz = rnd.uniform(0, 6.28); R = Matrix.Rotation(rz, 3, "Z")
    vmap = {}
    for v in tmp.verts: vmap[v] = bl.verts.new(Vector(c) + R @ v.co)
    rv = rnd.random()
    for f in tmp.faces:
        try:
            nf = bl.faces.new([vmap[v] for v in f.verts]); nf[L_LR] = rv
        except ValueError: pass
    tmp.free()
rt = random.Random(8)
xx = -100.0
while xx < 100:
    yb = borda(xx) - rt.uniform(0.0, 0.5)
    tufo(Vector((xx, yb, -0.03)), rt.uniform(0.15, 0.5), rt.randint(3, 7), rt)
    xx += rt.uniform(0.08, 0.3)
for (cx_, cy_, w, h) in buracos:
    for k in range(rt.randint(2, 6)):
        tufo(Vector((cx_ + rt.uniform(-w, w) * 0.4, cy_ + rt.uniform(-h, h) * 0.4, -0.03)), rt.uniform(0.08, 0.22), rt.randint(3, 6), rt)
    for k in range(rt.randint(1, 5)):
        lasca(Vector((cx_ + rt.uniform(-w, w) * 0.45, cy_ + rt.uniform(-h, h) * 0.45, -0.04)), rt.uniform(0.04, 0.14), rt)
for k in range(220):   # tufos nas juntas na faixa próxima
    tufo(Vector((rt.uniform(-14, 14), rt.uniform(-5.5, 9), -0.02)), rt.uniform(0.05, 0.12), rt.randint(2, 4), rt)
for k in range(700):   # lascas e cascalho espalhados (mais perto do círculo e das ruínas)
    if k < 250:
        a = rt.uniform(0, math.tau); r = CIRC_R + abs(rt.gauss(0.5, 0.8))
        c = Vector((CX + r * math.cos(a), CY + r * math.sin(a), 0.0))
    elif k < 450:
        c = Vector((rt.uniform(-34, 34), Y_RUINAS + rt.uniform(-2.5, 4.0), 0.0))
    else:
        c = Vector((rt.uniform(-20, 20), rt.uniform(-5.5, 30), 0.0))
    lasca(c, rt.uniform(0.02, 0.08), rt)
grama = link_obj("Capim", bg_, None, False); lascas = link_obj("Lascas", bl, None, False)

# ---------------- materiais do pátio ----------------
IMG = bpy.data.images.load(OUTDIR + "/runas_mandala.png"); IMG.colorspace_settings.name = "Non-Color"
def mat_laje(name, anel=False):
    m, Nd, L, b = new_mat(name)
    tc = N(Nd, "ShaderNodeTexCoord")
    at = N(Nd, "ShaderNodeAttribute", _attribute_name="rnd")
    ag = N(Nd, "ShaderNodeAttribute", _attribute_name="gasto")
    r = at.outputs["Fac"]
    if anel:   # ardósia azul-acinzentada, mais lisa
        pal = ramp(Nd, [(0.0, (0.15, 0.15, 0.15)), (0.5, (0.19, 0.185, 0.18)), (1.0, (0.13, 0.135, 0.14))])
    else:      # arenito quente / cinza rosado / cinza frio
        pal = ramp(Nd, [(0.0, (0.30, 0.24, 0.19)), (0.25, (0.38, 0.30, 0.22)), (0.5, (0.27, 0.235, 0.22)), (0.75, (0.21, 0.205, 0.215)), (1.0, (0.34, 0.27, 0.2))])
    L(r, pal.inputs[0])
    off = N(Nd, "ShaderNodeMapping"); L(tc.outputs["Object"], off.inputs["Vector"])
    cmb = N(Nd, "ShaderNodeCombineXYZ"); L(math_node(Nd, L, "MULTIPLY", r, 31.0), cmb.inputs["X"]); L(math_node(Nd, L, "MULTIPLY", r, 17.0), cmb.inputs["Y"])
    L(cmb.outputs[0], off.inputs["Location"])
    P0 = off.outputs[0]
    # coordenadas distorcidas (tudo fica menos 'procedural')
    dn = N(Nd, "ShaderNodeTexNoise", Scale=2.5, Detail=3.0); L(P0, dn.inputs["Vector"])
    dv = N(Nd, "ShaderNodeVectorMath", _operation="MULTIPLY_ADD"); L(dn.outputs["Color"], dv.inputs[0]); dv.inputs[1].default_value = (0.12, 0.12, 0.12); L(P0, dv.inputs[2])
    P = dv.outputs[0]
    n1 = N(Nd, "ShaderNodeTexNoise", Scale=0.9, Detail=6.0, Roughness=0.6); L(P, n1.inputs["Vector"])
    n2 = N(Nd, "ShaderNodeTexNoise", Scale=5.0, Detail=8.0, Roughness=0.65); L(P, n2.inputs["Vector"])
    n3 = N(Nd, "ShaderNodeTexNoise", Scale=40.0, Detail=6.0, Roughness=0.7); L(P, n3.inputs["Vector"])
    v1 = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.3, "From Max": 0.7, "To Min": 0.55, "To Max": 1.35}); L(n1.outputs["Fac"], v1.inputs["Value"])
    v2 = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.3, "From Max": 0.7, "To Min": 0.55, "To Max": 1.45}); L(n2.outputs["Fac"], v2.inputs["Value"])
    v3 = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.35, "From Max": 0.65, "To Min": 0.65, "To Max": 1.3}); L(n3.outputs["Fac"], v3.inputs["Value"])
    lum = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "MULTIPLY", v1.outputs["Result"], v2.outputs["Result"]), v3.outputs["Result"])
    col = mix_rgb(Nd, L, 1.0, pal.outputs["Color"], N(Nd, "ShaderNodeCombineColor").outputs[0], "MULTIPLY")
    cc = [n for n in Nd if n.type == "COMBINE_COLOR"][-1]
    for k in ("Red", "Green", "Blue"): L(lum, cc.inputs[k])
    # manchas ocre e acinzentadas dentro da laje
    st = N(Nd, "ShaderNodeTexNoise", Scale=1.7, Detail=5.0); L(P, st.inputs["Vector"])
    stm = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.55, "From Max": 0.75, "To Max": 0.5}); L(st.outputs["Fac"], stm.inputs["Value"])
    col = mix_rgb(Nd, L, stm.outputs["Result"], col, (0.42, 0.28, 0.14, 1) if not anel else (0.25, 0.25, 0.3, 1), "MIX")
    # pontilhado do grão
    sp = N(Nd, "ShaderNodeTexVoronoi", Scale=90.0, Randomness=1.0); L(P, sp.inputs["Vector"])
    spd = math_node(Nd, L, "LESS_THAN", sp.outputs["Distance"], 0.16)
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", spd, 0.45), col, (0.06, 0.05, 0.05, 1))
    # picadinhos de erosão
    pit = N(Nd, "ShaderNodeTexVoronoi", Scale=11.0); L(P, pit.inputs["Vector"])
    pitm = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "LESS_THAN", pit.outputs["Distance"], 0.1), math_node(Nd, L, "GREATER_THAN", n2.outputs["Fac"], 0.5))
    # rachaduras finas e ramificadas
    ck = N(Nd, "ShaderNodeTexVoronoi", Scale=1.1, _feature="DISTANCE_TO_EDGE", Randomness=1.0); L(P, ck.inputs["Vector"])
    ckn = N(Nd, "ShaderNodeTexNoise", Scale=0.7, Detail=3.0); L(P0, ckn.inputs["Vector"])
    ckw = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "SUBTRACT", ckn.outputs["Fac"], 0.5), 0.03, True)
    rach = math_node(Nd, L, "LESS_THAN", ck.outputs["Distance"], ckw)
    halo = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "LESS_THAN", ck.outputs["Distance"], math_node(Nd, L, "MULTIPLY", ckw, 3.0)), 0.35)
    sulco = None
    if anel:
        sep = N(Nd, "ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
        u = math_node(Nd, L, "DIVIDE", math_node(Nd, L, "ADD", math_node(Nd, L, "SUBTRACT", sep.outputs["X"], CIRC_C[0]), MANDALA_EXT), 2 * MANDALA_EXT)
        v = math_node(Nd, L, "DIVIDE", math_node(Nd, L, "ADD", math_node(Nd, L, "SUBTRACT", sep.outputs["Y"], CIRC_C[1]), MANDALA_EXT), 2 * MANDALA_EXT)
        uv = N(Nd, "ShaderNodeCombineXYZ"); L(u, uv.inputs["X"]); L(v, uv.inputs["Y"])
        it = N(Nd, "ShaderNodeTexImage"); it.image = IMG; it.extension = "CLIP"; it.interpolation = "Cubic"; L(uv.outputs[0], it.inputs["Vector"])
        wn = N(Nd, "ShaderNodeTexNoise", Scale=1.1, Detail=5.0); L(tc.outputs["Object"], wn.inputs["Vector"])
        vivo = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.32, "From Max": 0.55, "To Min": 0.35, "To Max": 1.0}); L(wn.outputs["Fac"], vivo.inputs["Value"])
        sulco = math_node(Nd, L, "MULTIPLY", it.outputs["Color"], vivo.outputs["Result"])
        fundo_sulco = mix_rgb(Nd, L, n2.outputs["Fac"], (0.03, 0.02, 0.04, 1), (0.2, 0.09, 0.32, 1))
        col = mix_rgb(Nd, L, sulco, col, fundo_sulco)
    # sujeira nas bordas (AO) e musgo saindo das juntas
    ao = N(Nd, "ShaderNodeAmbientOcclusion", Distance=0.1); ao.samples = 6
    cav = math_node(Nd, L, "SUBTRACT", 1.0, ao.outputs["AO"])
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", cav, 1.3, True), col, (0.04, 0.035, 0.03, 1))
    mz = N(Nd, "ShaderNodeTexNoise", Scale=1.4, Detail=8.0, Roughness=0.7); L(P, mz.inputs["Vector"])
    mus = math_node(Nd, L, "ADD", math_node(Nd, L, "MULTIPLY", cav, 1.8), math_node(Nd, L, "MULTIPLY", mz.outputs["Fac"], 1.0))
    mus = math_node(Nd, L, "ADD", mus, math_node(Nd, L, "MULTIPLY", ag.outputs["Fac"], 0.22 if not anel else 0.05))
    mr = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.86, "From Max": 1.0}); L(mus, mr.inputs["Value"])
    mcol = mix_rgb(Nd, L, n3.outputs["Fac"], (0.035, 0.06, 0.02, 1), (0.13, 0.17, 0.04, 1))
    col = mix_rgb(Nd, L, mr.outputs["Result"], col, mcol)
    lv = N(Nd, "ShaderNodeTexVoronoi", Scale=6.0); L(P, lv.inputs["Vector"])
    lq = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "LESS_THAN", lv.outputs["Distance"], 0.12), math_node(Nd, L, "GREATER_THAN", mz.outputs["Fac"], 0.57))
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", lq, 0.5), col, (0.48, 0.46, 0.3, 1))
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", pitm, 0.6), col, (0.05, 0.04, 0.04, 1))
    col = mix_rgb(Nd, L, halo, col, (0.08, 0.06, 0.05, 1))
    col = mix_rgb(Nd, L, rach, col, (0.02, 0.015, 0.015, 1))
    bigd = N(Nd, "ShaderNodeTexNoise", Scale=0.15, Detail=5.0, Roughness=0.6); L(tc.outputs["Object"], bigd.inputs["Vector"])
    bdm = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.45, "From Max": 0.72, "To Max": 0.5}); L(bigd.outputs["Fac"], bdm.inputs["Value"])
    col = mix_rgb(Nd, L, bdm.outputs["Result"], col, (0.07, 0.06, 0.055, 1), "MIX")
    L(col, b.inputs["Base Color"])
    L(math_node(Nd, L, "ADD", 0.62 if anel else 0.78, math_node(Nd, L, "MULTIPLY", mr.outputs["Result"], 0.2)), b.inputs["Roughness"])
    hgt = math_node(Nd, L, "ADD", math_node(Nd, L, "MULTIPLY", n2.outputs["Fac"], 0.6), math_node(Nd, L, "MULTIPLY", n3.outputs["Fac"], 0.35))
    hgt = math_node(Nd, L, "SUBTRACT", hgt, math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "MAXIMUM", rach, pitm), 0.5))
    if sulco is not None: hgt = math_node(Nd, L, "SUBTRACT", hgt, math_node(Nd, L, "MULTIPLY", sulco, 0.9))
    bp = N(Nd, "ShaderNodeBump", Strength=0.75, Distance=0.012); L(hgt, bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Specular IOR Level"].default_value = 0.22 if anel else 0.12   # sem brilho rasante lilás do céu
    return m
M_LAJE = mat_laje("laje"); M_ANEL = mat_laje("anel_runico", True)
chao.data.materials.append(M_LAJE); chao.data.materials.append(M_ANEL)
lascas.data.materials.append(M_LAJE)

def mat_solo():
    m, Nd, L, b = new_mat("solo")
    tc = N(Nd, "ShaderNodeTexCoord")
    nz = N(Nd, "ShaderNodeTexNoise", Scale=2.0, Detail=8.0); L(tc.outputs["Object"], nz.inputs["Vector"])
    big = N(Nd, "ShaderNodeTexNoise", Scale=0.25, Detail=4.0); L(tc.outputs["Object"], big.inputs["Vector"])
    vo = N(Nd, "ShaderNodeTexVoronoi", Scale=30.0); L(tc.outputs["Object"], vo.inputs["Vector"])
    terra = mix_rgb(Nd, L, nz.outputs["Fac"], (0.04, 0.03, 0.025, 1), (0.12, 0.085, 0.06, 1))
    terra = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "LESS_THAN", vo.outputs["Distance"], 0.25), 0.6), terra, (0.38, 0.34, 0.31, 1))
    musgo = mix_rgb(Nd, L, nz.outputs["Fac"], (0.03, 0.055, 0.02, 1), (0.1, 0.15, 0.04, 1))
    mm = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.42, "From Max": 0.6}); L(math_node(Nd, L, "ADD", math_node(Nd, L, "MULTIPLY", big.outputs["Fac"], 0.7), math_node(Nd, L, "MULTIPLY", nz.outputs["Fac"], 0.3)), mm.inputs["Value"])
    L(mix_rgb(Nd, L, mm.outputs["Result"], terra, musgo), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95; b.inputs["Specular IOR Level"].default_value = 0.1
    bp = N(Nd, "ShaderNodeBump", Strength=0.8, Distance=0.03); L(nz.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m
solo.data.materials.append(mat_solo())
def mat_capim():
    m, Nd, L, b = new_mat("capim")
    geo = N(Nd, "ShaderNodeNewGeometry")
    nz = N(Nd, "ShaderNodeTexNoise", Scale=3.0); L(geo.outputs["Position"], nz.inputs["Vector"])
    L(mix_rgb(Nd, L, nz.outputs["Fac"], (0.05, 0.09, 0.025, 1), (0.2, 0.24, 0.08, 1)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    return m
grama.data.materials.append(mat_capim())
PATIO = [chao, solo, grama, lascas]

# ---------------- luz ----------------
sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); sc.collection.objects.link(sun)
dsun = Vector((0.452, 0.645, -0.616)).normalized()
sun.rotation_euler = dsun.to_track_quat("-Z", "Y").to_euler()
sun.data.energy = 4.0; sun.data.color = (1.0, 0.8, 0.62); sun.data.angle = math.radians(1.5)
rim = bpy.data.objects.new("Contra", bpy.data.lights.new("Contra", "SUN")); sc.collection.objects.link(rim)
rim.rotation_euler = Vector((-0.2, -0.75, -0.45)).normalized().to_track_quat("-Z", "Y").to_euler()
rim.data.energy = 0.6; rim.data.color = (0.62, 0.42, 1.0); rim.data.angle = math.radians(4)
w = bpy.data.worlds.new("W"); sc.world = w
bgn = w.node_tree.nodes["Background"]; bgn.inputs["Color"].default_value = (0.55, 0.42, 0.7, 1); bgn.inputs["Strength"].default_value = 0.45

bpy.ops.wm.save_as_mainfile(filepath=OUTDIR + "/palco.blend")
pct = 25 if PREV else 100

# ---------------- render: chão ----------------
if "so_ruinas" not in args:
    for o in RUINAS:
        o.visible_camera = False; o.visible_glossy = False
    for o in PATIO:
        o.hide_render = False
    X0, X1, Y0, Y1 = -1600, 1600, 436, 820
    Wp, Hp = X1 - X0, Y1 - Y0
    ESC_CHAO = 1.25
    cam = bpy.data.objects.new("CamChao", bpy.data.cameras.new("CamChao")); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (0, -D, EYE); cam.rotation_euler = (math.radians(90), 0, 0)
    cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36.0; cam.data.lens = 36.0 * F / Wp
    cam.data.shift_y = (YH - (Y0 + Y1) / 2) / Wp
    cam.data.clip_start = 0.5; cam.data.clip_end = 400
    setup_render(sc, SAMPLES, int(Wp * ESC_CHAO), int(Hp * ESC_CHAO), OUTDIR + ("/chao_prev.png" if PREV else "/chao.png"), transparent=True)
    sc.render.resolution_percentage = pct
    if "crop" in args:
        sc.render.resolution_percentage = 100
        sc.render.use_border = True; sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_max_x = 0.39, 0.61
        sc.render.border_min_y, sc.render.border_max_y = 0.0, 1.0
        sc.render.filepath = OUTDIR + "/chao_crop.png"
        if "nodn" in args: sc.cycles.use_denoising = False
    bpy.ops.render.render(write_still=True)
    print("CHAO OK")
# ---------------- render: ruínas ----------------
if "so_chao" not in args:
    for o in RUINAS:
        o.visible_camera = o.type != "LIGHT"; o.visible_glossy = True
    for o in PATIO:
        o.hide_render = True
    s_r = PXM * F_RUINAS
    X0, X1, Y0, Y1 = -1300, 1300, 100, 480
    Y_ref = D_RUINAS_REF - D
    yb = y_chao_de_f(F_RUINAS)
    z_ref = (yb - (Y0 + Y1) / 2) / s_r
    th = math.asin(EYE_PX * D / D_RUINAS_REF ** 2 / s_r)
    cam = bpy.data.objects.new("CamRuinas", bpy.data.cameras.new("CamRuinas")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = (X1 - X0) / s_r; cam.data.sensor_fit = "HORIZONTAL"
    dvec = Vector((0, math.cos(th), -math.sin(th)))
    cam.location = Vector((0, Y_ref, z_ref)) - dvec * 150; cam.rotation_euler = (math.radians(90) - th, 0, 0)
    cam.data.clip_end = 400
    setup_render(sc, SAMPLES, int((X1 - X0) * 1.5), int((Y1 - Y0) * 1.5), OUTDIR + ("/ruinas_prev.png" if PREV else "/ruinas.png"), transparent=True)
    sc.render.resolution_percentage = pct
    bpy.ops.render.render(write_still=True)
    print("RUINAS OK")
