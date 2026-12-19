"""Fundo distante 2D do 'Santuário Partido' (versão do jogo 2D): céu de entardecer, nuvens, mar de nuvens e
ilhas flutuantes, SEM as luas (viram sprites próprios, posicionados pelo Godot). Câmera com a mesma
distância focal da câmera virtual do palco 2D (F = 252 px/m * 7.6 m), horizonte na linha y=418.4 do mundo 2D.
Saídas: ceu.png (faixa x -1250..1250, y -600..470 do mundo) e lua_grande.png / lua_menor.png."""
import bpy, bmesh, math, random, sys
sys.path.insert(0, "/home/ruina/work/scripts")
from sant_common import *
from mathutils import Vector, noise
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(args[0]) if args else 24
RX = int(args[1]) if len(args) > 1 else 4096
OUTDIR = args[2] if len(args) > 2 else "/home/ruina/work/out/sant2d"
OUT = OUTDIR + "/ceu.png"
random.seed(5)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
EYE = 1.45
SUN_DIR = Vector((-0.62, 0.78, 0.07)).normalized()   # sol baixo, à esquerda, atrás das ilhas
HAZE = (1.0, 0.52, 0.36)      # cor do horizonte

# ---------------- céu (world) ----------------
w = bpy.data.worlds.new("Ceu"); sc.world = w
Nd = w.node_tree.nodes; L = w.node_tree.links.new
bg = Nd["Background"]
tc = N(Nd, "ShaderNodeTexCoord")
sep = N(Nd, "ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sep.inputs[0])  # world generated = direção
# elevação: z da direção
elev = math_node(Nd, L, "MAXIMUM", sep.outputs["Z"], -0.2)
gr = ramp(Nd, [(0.0, (1.0, 0.5, 0.3)), (0.035, (0.95, 0.38, 0.32)), (0.1, (0.6, 0.2, 0.4)),
               (0.22, (0.24, 0.1, 0.33)), (0.5, (0.06, 0.04, 0.15))])
L(elev, gr.inputs[0])
# brilho do sol: proximidade da direção ao sol
dp = N(Nd, "ShaderNodeVectorMath", _operation="DOT_PRODUCT"); L(tc.outputs["Generated"], dp.inputs[0])
dp.inputs[1].default_value = SUN_DIR
glow = math_node(Nd, L, "POWER", math_node(Nd, L, "MAXIMUM", dp.outputs["Value"], 0.0), 18.0)
glow2 = math_node(Nd, L, "POWER", math_node(Nd, L, "MAXIMUM", dp.outputs["Value"], 0.0), 3.0)
c1 = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", glow2, 0.45), gr.outputs["Color"], (1.0, 0.62, 0.32), "ADD")
c2 = mix_rgb(Nd, L, glow, c1, (1.0, 0.85, 0.55), "ADD")
# estrelas lá no alto
vor = N(Nd, "ShaderNodeTexVoronoi", Scale=420.0, _feature="F1"); L(tc.outputs["Generated"], vor.inputs["Vector"])
st = math_node(Nd, L, "LESS_THAN", vor.outputs["Distance"], 0.045)
stm = math_node(Nd, L, "MULTIPLY", st, math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "SUBTRACT", elev, 0.16, True), 4.0, True))
c3 = mix_rgb(Nd, L, stm, c2, (0.9, 0.85, 1.0), "ADD")
L(c3, bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.0

def haze_mix(m, Nd, L, shader_out, near=40.0, far=900.0, col=HAZE, strength=1.0):
    """Perspectiva atmosférica: mistura com a cor do horizonte pela distância à câmera."""
    cam = N(Nd, "ShaderNodeCameraData")
    f = N(Nd, "ShaderNodeMapRange", **{"From Min": near, "From Max": far, "To Min": 0.0, "To Max": 0.8})
    L(cam.outputs["View Distance"], f.inputs["Value"])
    em = N(Nd, "ShaderNodeEmission", Color=(*col, 1), Strength=strength)
    ms = Nd.new("ShaderNodeMixShader"); L(f.outputs["Result"], ms.inputs[0])
    L(shader_out, ms.inputs[1]); L(em.outputs[0], ms.inputs[2])
    return ms.outputs[0]

def out_of(m):
    return [n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"][0]

# ---------------- luas ----------------
def lua(name, d, dist, raio, base, luz):
    m, Nd, L, b = new_mat(name)
    Nd.remove(b)
    tc = N(Nd, "ShaderNodeTexCoord")
    cr = N(Nd, "ShaderNodeTexVoronoi", Scale=0.12, Randomness=0.9); L(tc.outputs["Object"], cr.inputs["Vector"])
    nz = N(Nd, "ShaderNodeTexNoise", Scale=0.05, Detail=8.0); L(tc.outputs["Object"], nz.inputs["Vector"])
    crat = math_node(Nd, L, "SMOOTH_MIN" if False else "MINIMUM", math_node(Nd, L, "MULTIPLY", cr.outputs["Distance"], 2.2), 1.0)
    col = mix_rgb(Nd, L, nz.outputs["Fac"], (*[x * 0.45 for x in base], 1), (*base, 1))
    col = mix_rgb(Nd, L, math_node(Nd, L, "SUBTRACT", 1.0, crat), col, (*[x * 0.7 for x in base], 1))
    # terminador: lado iluminado pelo sol (vem de baixo/esquerda)
    geo = N(Nd, "ShaderNodeNewGeometry")
    dp = N(Nd, "ShaderNodeVectorMath", _operation="DOT_PRODUCT"); L(geo.outputs["Normal"], dp.inputs[0])
    dp.inputs[1].default_value = luz
    lit = N(Nd, "ShaderNodeMapRange", **{"From Min": -0.25, "From Max": 0.35, "To Min": 0.08, "To Max": 1.0})
    L(dp.outputs["Value"], lit.inputs["Value"])
    # borda levemente avermelhada (atmosfera)
    em = N(Nd, "ShaderNodeEmission"); L(mix_rgb(Nd, L, lit.outputs["Result"], (0.0, 0.0, 0.0), col, "MULTIPLY") if False else col, em.inputs["Color"])
    strength = math_node(Nd, L, "MULTIPLY", lit.outputs["Result"], 3.4)
    L(strength, em.inputs["Strength"])
    L(em.outputs[0], out_of(m).inputs["Surface"])
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=raio)
    ob = link_obj(name, bm, m)
    ob.location = Vector((0, 0, EYE)) + d.normalized() * dist
    # halo
    hm, hN, hL, hb = new_mat(name + "_halo"); hN.remove(hb)
    hm.blend_method = "BLEND"
    geo = N(hN, "ShaderNodeLayerWeight", Blend=0.5)
    fac = math_node(hN, hL, "POWER", math_node(hN, hL, "SUBTRACT", 1.0, geo.outputs["Facing"]), 4.0)
    fac = math_node(hN, hL, "MULTIPLY", fac, 0.35)
    em = N(hN, "ShaderNodeEmission", Color=(*base, 1), Strength=1.0)
    tr = N(hN, "ShaderNodeBsdfTransparent")
    ms = hN.new("ShaderNodeMixShader"); hL(fac, ms.inputs[0]); hL(tr.outputs[0], ms.inputs[1]); hL(em.outputs[0], ms.inputs[2])
    addm = hN.new("ShaderNodeAddShader"); hL(tr.outputs[0], addm.inputs[0]); hL(em.outputs[0], addm.inputs[1])
    hL(ms.outputs[0], out_of(hm).inputs["Surface"])
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=raio * 2.6)
    h = link_obj(name + "_halo", bm, hm); h.location = ob.location
    return ob

def dirv(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
LUAS = [lua("LuaGrande", dirv(0, 80.0), 900, 68, (0.98, 0.9, 0.82), Vector((-0.55, -0.8, -0.1)).normalized()),
        lua("LuaMenor", dirv(0, 80.0), 900, 22, (0.72, 0.9, 1.0), Vector((-0.75, -0.6, -0.1)).normalized())]
LUAS[1].location.x += 400
for o in bpy.data.objects:
    if o.name.startswith("Lua"): o.hide_render = True

# ---------------- nuvens (cartões com ruído) ----------------
def mat_nuvem(name, lit, shade, dens=1.0, haze=0.0):
    m, Nd, L, b = new_mat(name); Nd.remove(b); m.blend_method = "BLEND"
    tc = N(Nd, "ShaderNodeTexCoord")
    mp = N(Nd, "ShaderNodeMapping"); L(tc.outputs["Generated"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (5.0, 1.0, 1.6)
    nz = N(Nd, "ShaderNodeTexNoise", Scale=2.2, Detail=10.0, Roughness=0.62, Distortion=0.25); L(mp.outputs[0], nz.inputs["Vector"])
    sep = N(Nd, "ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sep.inputs[0])
    # máscara elíptica: borda de baixo mais reta
    gx = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "SUBTRACT", sep.outputs["X"], 0.5), 2.0)
    gz = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "SUBTRACT", sep.outputs["Z"], 0.35), 2.0)
    gz = math_node(Nd, L, "MULTIPLY", gz, math_node(Nd, L, "ADD", math_node(Nd, L, "LESS_THAN", gz, 0.0), 0.5))  # embaixo achata
    r = math_node(Nd, L, "SQRT", math_node(Nd, L, "ADD", math_node(Nd, L, "POWER", gx, 2.0), math_node(Nd, L, "POWER", gz, 2.0)))
    mask = math_node(Nd, L, "SUBTRACT", 1.0, r, True)
    d = math_node(Nd, L, "SUBTRACT", math_node(Nd, L, "ADD", nz.outputs["Fac"], math_node(Nd, L, "MULTIPLY", mask, 0.7)), 0.82)
    alpha = math_node(Nd, L, "MULTIPLY", d, 5.0 * dens, True)
    # cor: base sombreada, topo/borda acesa; ruído pra volume
    shadef = math_node(Nd, L, "ADD", math_node(Nd, L, "MULTIPLY", sep.outputs["Z"], 0.9), math_node(Nd, L, "MULTIPLY", nz.outputs["Fac"], 0.5))
    shadef = math_node(Nd, L, "SUBTRACT", shadef, 0.35, True)
    col = mix_rgb(Nd, L, shadef, (*shade, 1), (*lit, 1))
    rim = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "SUBTRACT", 1.0, math_node(Nd, L, "MULTIPLY", d, 6.0, True)), alpha)
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", rim, 0.7), col, (1.0, 0.72, 0.45), "ADD")
    em = N(Nd, "ShaderNodeEmission", Strength=1.0); L(col, em.inputs["Color"])
    tr = N(Nd, "ShaderNodeBsdfTransparent")
    ms = Nd.new("ShaderNodeMixShader"); L(alpha, ms.inputs[0]); L(tr.outputs[0], ms.inputs[1]); L(em.outputs[0], ms.inputs[2])
    L(ms.outputs[0], out_of(m).inputs["Surface"])
    return m

def cartao(name, mat, c, w, h, seed):
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(c) + Vector((x * w, 0, z * h))) for x, z in ((-0.5, 0), (0.5, 0), (0.5, 1), (-0.5, 1))]
    f = bm.faces.new(vs)
    ob = link_obj(name, bm, mat, smooth=False)
    # gira pra encarar a câmera
    v = ob.location
    ob.data.transform(Matrix.Translation(-Vector(c)))
    ob.location = c
    dirc = (Vector(c) - Vector((0, 0, EYE))); ang = math.atan2(dirc.x, dirc.y)
    ob.rotation_euler = (0, 0, -ang)
    mp = [n for n in mat.node_tree.nodes if n.type == "MAPPING"][0]
    return ob
from mathutils import Matrix
nuvens = []
for i, (az, el, dist, w, h, lit, shade) in enumerate([
        (-30, 2.5, 700, 520, 90, (1.0, 0.66, 0.45), (0.62, 0.3, 0.42)),
        (-8, 7.5, 800, 380, 70, (1.0, 0.58, 0.48), (0.48, 0.22, 0.4)),
        (24, 4.0, 750, 600, 85, (0.98, 0.55, 0.5), (0.42, 0.2, 0.4)),
        (8, 14.0, 850, 700, 70, (0.88, 0.45, 0.55), (0.26, 0.13, 0.33)),
        (-38, 12.0, 820, 500, 80, (0.95, 0.55, 0.48), (0.3, 0.14, 0.35)),
        (34, 16.5, 880, 520, 60, (0.7, 0.38, 0.55), (0.18, 0.1, 0.28)),
        (-15, 0.8, 520, 420, 45, (1.0, 0.7, 0.5), (0.75, 0.38, 0.42)),
        (15, 1.2, 560, 380, 40, (1.0, 0.62, 0.5), (0.7, 0.33, 0.42))]):
    m = mat_nuvem("nuvem%d" % i, lit, shade)
    mp = [n for n in m.node_tree.nodes if n.type == "MAPPING"][0]; mp.inputs["Location"].default_value = (i * 3.7, i * 1.3, i * 2.1)
    d = dirv(az, el)
    cartao("Nuvem%d" % i, m, Vector((0, 0, EYE)) + d * dist - Vector((0, 0, h * 0.35)), w, h, i)

# ---------------- mar de nuvens lá embaixo ----------------
m, Nd, L, b = new_mat("mar_nuvens"); Nd.remove(b)
tc = N(Nd, "ShaderNodeTexCoord")
def puff_at(offset):
    mp = N(Nd, "ShaderNodeMapping"); L(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (0.010, 0.016, 0.010); mp.inputs["Location"].default_value = offset
    nz = N(Nd, "ShaderNodeTexNoise", Scale=1.0, Detail=8.0, Roughness=0.6, Distortion=0.2); L(mp.outputs[0], nz.inputs["Vector"])
    vo = N(Nd, "ShaderNodeTexVoronoi", Scale=1.4, _feature="F1"); L(mp.outputs[0], vo.inputs["Vector"])
    return math_node(Nd, L, "ADD", math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "SUBTRACT", 1.0, vo.outputs["Distance"]), 0.7), nz.outputs["Fac"])
p0 = puff_at((0, 0, 0)); p1 = puff_at((0.12, -0.18, 0))   # amostra deslocada na direção do sol
lit = N(Nd, "ShaderNodeMapRange", **{"From Min": -0.08, "From Max": 0.12}); L(math_node(Nd, L, "SUBTRACT", p0, p1), lit.inputs["Value"])
dens = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.6, "From Max": 1.2}); L(p0, dens.inputs["Value"])
col = mix_rgb(Nd, L, dens.outputs["Result"], (0.16, 0.07, 0.2), (0.42, 0.24, 0.4))
col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", lit.outputs["Result"], dens.outputs["Result"]), col, (1.0, 0.7, 0.55))
em = N(Nd, "ShaderNodeEmission", Strength=1.0); L(col, em.inputs["Color"])
L(haze_mix(m, Nd, L, em.outputs[0], 350, 2600, HAZE, 0.95), out_of(m).inputs["Surface"])
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=2500)
mar = link_obj("MarNuvens", bm, m, False); mar.location = (0, 2400, -70)
# bancos de nuvem abaixo do horizonte (cartões em camadas, os de perto mais escuros e altos)
rb = random.Random(4)
for i in range(16):
    dist = rb.uniform(260, 1400); el = -rb.uniform(1.2, 7.5) * (600 / dist) ** 0.5
    az = rb.uniform(-50, 50); w = rb.uniform(350, 900) * dist / 800; h = w * rb.uniform(0.14, 0.22)
    t = min(1.0, dist / 1400)
    lit = (1.0, 0.66 + 0.08 * t, 0.55 + 0.05 * t); shade = (0.32 + 0.3 * t, 0.15 + 0.2 * t, 0.3 + 0.15 * t)
    mm = mat_nuvem("banco%d" % i, lit, shade, 1.3)
    mpp = [n for n in mm.node_tree.nodes if n.type == "MAPPING"][0]; mpp.inputs["Location"].default_value = (i * 5.1, i * 2.7, i * 1.9)
    d = dirv(az, el)
    cartao("Banco%d" % i, mm, Vector((0, 0, EYE)) + d * dist - Vector((0, 0, h * 0.55)), w, h, i)

# ---------------- ilhas flutuantes ----------------
def mat_ilha(name):
    m, Nd, L, b = new_mat(name)
    tc = N(Nd, "ShaderNodeTexCoord"); geo = N(Nd, "ShaderNodeNewGeometry")
    sepn = N(Nd, "ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sepn.inputs[0])
    # rocha em estratos
    mpz = N(Nd, "ShaderNodeMapping"); L(tc.outputs["Object"], mpz.inputs["Vector"]); mpz.inputs["Scale"].default_value = (0.08, 0.08, 0.6)
    st = N(Nd, "ShaderNodeTexNoise", Scale=1.5, Detail=6.0, Distortion=1.5); L(mpz.outputs[0], st.inputs["Vector"])
    rock = mix_rgb(Nd, L, st.outputs["Fac"], (0.08, 0.05, 0.07), (0.42, 0.27, 0.22))
    grass_n = N(Nd, "ShaderNodeTexNoise", Scale=0.15, Detail=6.0); L(tc.outputs["Object"], grass_n.inputs["Vector"])
    grass = mix_rgb(Nd, L, grass_n.outputs["Fac"], (0.12, 0.2, 0.06), (0.35, 0.36, 0.1))
    up = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.55, "From Max": 0.8}); L(sepn.outputs["Z"], up.inputs["Value"])
    L(mix_rgb(Nd, L, up.outputs["Result"], rock, grass), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    bp = N(Nd, "ShaderNodeBump", Strength=0.6); L(st.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    L(haze_mix(m, Nd, L, b.outputs[0], 120, 1500, HAZE, 0.92), out_of(m).inputs["Surface"])
    return m

def mat_agua():
    m, Nd, L, b = new_mat("cachoeira"); Nd.remove(b); m.blend_method = "BLEND"
    tc = N(Nd, "ShaderNodeTexCoord")
    sep = N(Nd, "ShaderNodeSeparateXYZ"); L(tc.outputs["UV"], sep.inputs[0])
    mp = N(Nd, "ShaderNodeMapping"); L(tc.outputs["UV"], mp.inputs["Vector"]); mp.inputs["Scale"].default_value = (14.0, 0.8, 1.0)
    nz = N(Nd, "ShaderNodeTexNoise", Scale=4.0, Detail=6.0); L(mp.outputs[0], nz.inputs["Vector"])
    streak = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.35, "From Max": 0.65}); L(nz.outputs["Fac"], streak.inputs["Value"])
    edge = math_node(Nd, L, "SUBTRACT", 1.0, math_node(Nd, L, "POWER", math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "ABSOLUTE", math_node(Nd, L, "SUBTRACT", sep.outputs["X"], 0.5)), 2.0), 3.0))
    fade = math_node(Nd, L, "POWER", sep.outputs["Y"], 2.2)  # UV.y = 1 no topo, 0 embaixo
    a = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "MULTIPLY", streak.outputs["Result"], edge), fade)
    a = math_node(Nd, L, "ADD", a, math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "MULTIPLY", edge, math_node(Nd, L, "SUBTRACT", 1.0, sep.outputs["Y"])), 0.25))  # névoa embaixo
    a = math_node(Nd, L, "MINIMUM", a, 0.95)
    col = mix_rgb(Nd, L, streak.outputs["Result"], (0.75, 0.62, 0.78), (1.0, 0.93, 0.9))
    em = N(Nd, "ShaderNodeEmission", Strength=1.1); L(col, em.inputs["Color"])
    tr = N(Nd, "ShaderNodeBsdfTransparent")
    ms = Nd.new("ShaderNodeMixShader"); L(a, ms.inputs[0]); L(tr.outputs[0], ms.inputs[1]); L(em.outputs[0], ms.inputs[2])
    L(ms.outputs[0], out_of(m).inputs["Surface"])
    return m
M_AGUA = mat_agua()
M_COPA = None

def ilha(name, c, R, prof, seed, quedas=1, arvores=8, ruina=True):
    # 2D: ilhas 1.6x mais longe (mesma direção, menores na tela) e um pouco mais altas
    c = Vector(c) * 1.6; c.z += 0.03 * Vector((c.x, c.y, 0)).length
    m = mat_ilha(name + "_mat")
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    off = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    for v in bm.verts:
        x, y, z = v.co
        hd = Vector((x, y, 0)); hl = hd.length or 1e-6; hd /= hl
        ang_n = 1.0 + 0.22 * noise.noise(hd * 2.0 + off) + 0.08 * noise.noise(hd * 6.0 + off)
        if z >= 0:
            rr = R * ang_n * min(1.0, hl * 1.05)
            zz = R * 0.06 * z + 1.2 * fbm(Vector((x, y, 0)) * 3 + off, 3)
        else:
            t = -z
            sulco = 1.0 + 0.38 * noise.noise(Vector((hd.x * 4.5, hd.y * 4.5, t * 2.5)) + off) + 0.15 * noise.noise(Vector((hd.x * 12, hd.y * 12, t * 5)) + off)
            rr = R * ang_n * sulco * (1 - t) ** 1.25 * (0.95 + 0.1 * hl)
            zz = -prof * t ** 1.1 * (1.0 + 0.3 * noise.noise(hd * 3 + off))
            if t < 0.12: rr *= 1.0 + (0.12 - t) * 1.2  # beirada do platô
        p = Vector((hd.x * rr, hd.y * rr, zz))
        p += Vector((noise.noise(p * 0.08 + off), noise.noise(p * 0.08 + off + Vector((5, 0, 0))), 0)) * R * 0.1 * (1 if z < 0 else 0.3)
        v.co = p
    # estalactites secundárias penduradas
    for k in range(random.randint(3, 6)):
        a = random.uniform(0, math.tau); rr = R * random.uniform(0.3, 0.7)
        L_ = prof * random.uniform(0.35, 0.8); r0 = R * random.uniform(0.12, 0.25)
        mtx = Matrix.Translation(Vector((math.cos(a) * rr, math.sin(a) * rr, -L_ / 2 - prof * 0.05)))
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.0, radius2=r0, depth=L_, matrix=mtx)
        for v in res["verts"]:
            v.co += Vector((noise.noise(v.co * 0.2 + off), noise.noise(v.co * 0.2 + off + Vector((9, 0, 0))), 0)) * r0 * 0.5
    ob = link_obj(name, bm, m); ob.location = c
    # cachoeiras: tira vertical caindo de um ponto da borda
    for k in range(quedas):
        a = math.radians(random.uniform(-150, -30)) if k == 0 else math.radians(random.uniform(-160, -20))
        r0 = R * 0.95
        top = Vector(c) + Vector((math.cos(a) * r0, math.sin(a) * r0 * 0.6 - R * 0.3, 0.4))
        H = prof * random.uniform(1.3, 2.0); Wd = R * random.uniform(0.1, 0.18)
        bmw = bmesh.new(); uv = bmw.loops.layers.uv.new()
        segs = 10; rows = []
        for i in range(segs + 1):
            t = i / segs
            # cai em arco (sai pra frente e desce)
            p = top + Vector((0, -R * 0.12 * math.sqrt(t), -H * t))
            rows.append((bmw.verts.new(p + Vector((-Wd / 2 * (1 + t), 0, 0))), bmw.verts.new(p + Vector((Wd / 2 * (1 + t), 0, 0)))))
        for i in range(segs):
            f = bmw.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
            for lo, (u, vv) in zip(f.loops, ((0, 1 - i / segs), (1, 1 - i / segs), (1, 1 - (i + 1) / segs), (0, 1 - (i + 1) / segs))):
                lo[uv].uv = (u, vv)
        link_obj(name + "_queda%d" % k, bmw, M_AGUA, False)
    # árvores (copas irregulares) e restos de colunas no topo
    global M_COPA
    if M_COPA is None:
        M_COPA, Nd, L, b = new_mat("copa")
        b.inputs["Base Color"].default_value = (0.1, 0.16, 0.05, 1); b.inputs["Roughness"].default_value = 0.9
        L(haze_mix(M_COPA, Nd, L, b.outputs[0], 60, 1100, HAZE, 0.92), out_of(M_COPA).inputs["Surface"])
    bmt = bmesh.new()
    for i in range(arvores):
        a = random.uniform(0, math.tau); r = R * random.uniform(0.1, 0.75)
        base = Vector((math.cos(a) * r, math.sin(a) * r, 0.5))
        s = R * random.uniform(0.07, 0.13)
        for j in range(3):
            mtx = Matrix.Translation(base + Vector((random.uniform(-s, s) * 0.5, random.uniform(-s, s) * 0.5, s * (1.2 + j * 0.5))))
            bmesh.ops.create_icosphere(bmt, subdivisions=2, radius=s * (1 - j * 0.2), matrix=mtx)
    for v in bmt.verts: v.co += v.co.normalized() * 0.0 + Vector((noise.noise(v.co * 0.5), noise.noise(v.co * 0.5 + Vector((3, 3, 3))), noise.noise(v.co * 0.5 + Vector((7, 1, 2))))) * R * 0.03
    t = link_obj(name + "_arvores", bmt, M_COPA); t.location = c
    if ruina:
        bmr = bmesh.new()
        for i in range(random.randint(3, 6)):
            x = random.uniform(-R * 0.4, R * 0.4); h = R * random.uniform(0.12, 0.35)
            bmesh.ops.create_cone(bmr, cap_ends=True, segments=10, radius1=R * 0.035, radius2=R * 0.032, depth=h,
                                  matrix=Matrix.Translation(Vector((x, R * 0.2 + random.uniform(-2, 2), h / 2))))
        rm, Nd, L, b = new_mat(name + "_ruina")
        b.inputs["Base Color"].default_value = (0.55, 0.45, 0.42, 1)
        L(haze_mix(rm, Nd, L, b.outputs[0], 60, 1100, HAZE, 0.92), out_of(rm).inputs["Surface"])
        r_ = link_obj(name + "_ruina", bmr, rm); r_.location = c
    return ob

ilha("IlhaA", (-95, 210, 22), 24, 55, 1, quedas=2, arvores=10)
ilha("IlhaB", (105, 330, 48), 36, 85, 2, quedas=2, arvores=14)
ilha("IlhaC", (-230, 520, 70), 50, 110, 3, quedas=1, arvores=12)
ilha("IlhaD", (28, 135, -14), 9, 22, 4, quedas=1, arvores=4, ruina=False)
ilha("IlhaE", (190, 200, 12), 16, 40, 5, quedas=1, arvores=6)
ilha("IlhaF", (-30, 650, 95), 30, 60, 6, quedas=1, arvores=6, ruina=False)
ilha("IlhaG", (-140, 160, -30), 11, 25, 7, quedas=1, arvores=4, ruina=False)

# ---------------- luz (sol baixo, quente) ----------------
sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); sc.collection.objects.link(sun)
sun.rotation_euler = (-SUN_DIR).to_track_quat("-Z", "Y").to_euler()
sun.data.energy = 3.0; sun.data.color = (1.0, 0.62, 0.38); sun.data.angle = math.radians(2)
# luz de preenchimento violeta vinda de cima/frente
fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN")); sc.collection.objects.link(fill)
fill.rotation_euler = Vector((0.3, 0.5, -0.8)).to_track_quat("-Z", "Y").to_euler()
fill.data.energy = 1.5; fill.data.color = (0.85, 0.55, 0.9)

# ---------------- câmera ----------------
F = 252.0 * 7.6             # px por unidade de tangente (igual à câmera virtual do palco 2D)
YH = 418.4                  # linha do horizonte no mundo 2D
X0, X1, Y0, Y1 = -1250, 1250, -600, 470
W_PX, H_PX = X1 - X0, Y1 - Y0
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, 0, EYE); cam.rotation_euler = (math.radians(90), 0, 0)
cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36.0
cam.data.lens = 36.0 * F / W_PX
cam.data.shift_y = (YH - (Y0 + Y1) / 2) / W_PX
cam.data.clip_end = 5000
setup_render(sc, SAMPLES, W_PX, H_PX, OUT)
bpy.ops.wm.save_as_mainfile(filepath=OUTDIR + "/ceu.blend")
if "--sem-ceu" not in args:
    bpy.ops.render.render(write_still=True)
    print("RENDER OK", OUT)
# ---------------- luas como sprites ----------------
for o in bpy.data.objects:
    o.hide_render = not o.name.startswith("Lua") or o.name.endswith("_halo")
sc.render.film_transparent = True
sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
for ob, nome in zip(LUAS, ("lua_grande", "lua_menor")):
    r = max(ob.dimensions) / 2
    c2 = bpy.data.objects.new("CamLua", bpy.data.cameras.new("CamLua")); sc.collection.objects.link(c2)
    c2.data.type = "ORTHO"; c2.data.ortho_scale = r * 2.06; c2.data.clip_end = 5000
    c2.location = ob.location - Vector((0, 1, 0)) * 300; c2.rotation_euler = (math.radians(90), 0, 0)
    sc.camera = c2
    setup_render(sc, max(16, SAMPLES), 256, 256, OUTDIR + "/" + nome + ".png", transparent=True)
    bpy.ops.render.render(write_still=True)
    print("LUA OK", nome)
