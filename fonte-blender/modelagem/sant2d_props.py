"""Sprites de adereços do palco 2D do 'Santuário Partido': blocos de pedra talhada (arestas vivas, lascados por
planos de corte, frisos rúnicos gravados), arquitrave partida, toco e tambor de coluna canelada, entulho anguloso,
aglomerados de cristal (com camada de emissão separada) e silhuetas baixas de primeiro plano.
Render ortográfico (inclinação de ~3°), mesma luz do palco, sombra de contato por shadow catcher, fundo transparente.
Saídas em OUTDIR/props: <nome>.png, <nome>_emis.png (cristais) e props.json (px_por_metro, origem do chão em px).
Uso: python sant2d_props.py -- SAMPLES OUTDIR [nome ...]"""
import bpy, bmesh, math, random, sys, json, os
sys.path.insert(0, "/home/ruina/work/scripts")
from mathutils import Vector, Matrix, noise
from sant_common import *
from sant_geo import lathe, coluna, cristal, folha
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(args[0]) if args else 48
OUTDIR = (args[1] if len(args) > 1 else "/home/ruina/work/out/sant2d") + "/props"
SO = set(args[2:])
os.makedirs(OUTDIR, exist_ok=True)
PPM = 220.0
TILT = math.radians(3.0)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------- friso rúnico (imagem) ----------------
from PIL import Image, ImageDraw
def friso_png(path):
    W, H = 2048, 256
    img = Image.new("L", (W, H), 0); d = ImageDraw.Draw(img)
    d.rectangle((0, 18, W, 30), fill=255); d.rectangle((0, H - 30, W, H - 18), fill=255)
    r = random.Random(3); x = 30
    while x < W - 60:
        cx = x + 34
        if r.random() < 0.18:   # losango
            d.polygon([(cx, 70), (cx + 22, 128), (cx, 186), (cx - 22, 128)], outline=255, width=9); x += 80; continue
        col = cx + r.choice((-18, 0, 18))
        d.line((col, 58, col, 198), fill=255, width=11)
        for _ in range(r.randint(1, 3)):
            y0 = r.choice((58, 100, 140)); s = r.choice((-1, 1))
            d.line((col, y0, col + s * 30, y0 + r.choice((-30, 30, 40))), fill=255, width=10)
        if r.random() < 0.3: d.ellipse((col + 14, 150, col + 36, 172), outline=255, width=8)
        x += 72 + r.randint(0, 20)
    img.save(path); return path
FRISO = bpy.data.images.load(friso_png(OUTDIR + "/_friso.png")); FRISO.colorspace_settings.name = "Non-Color"

# ---------------- materiais ----------------
def mat_pedra(name, base=(0.34, 0.28, 0.23), musgo=0.5, friso=None, fresca=False):
    """friso: (eixo_u, u0, u1, z0, z1) — grava a faixa rúnica na face frontal (-Y) entre z0 e z1."""
    m, Nd, L, b = new_mat(name)
    tc = N(Nd, "ShaderNodeTexCoord"); geo = N(Nd, "ShaderNodeNewGeometry")
    P = tc.outputs["Object"]
    n1 = N(Nd, "ShaderNodeTexNoise", Scale=1.3, Detail=6.0); L(P, n1.inputs["Vector"])
    n2 = N(Nd, "ShaderNodeTexNoise", Scale=7.0, Detail=8.0, Roughness=0.65); L(P, n2.inputs["Vector"])
    n3 = N(Nd, "ShaderNodeTexNoise", Scale=45.0, Detail=5.0); L(P, n3.inputs["Vector"])
    v = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "ADD", 0.45, n1.outputs["Fac"]), math_node(Nd, L, "ADD", 0.45, n2.outputs["Fac"]))
    v = math_node(Nd, L, "MULTIPLY", v, math_node(Nd, L, "ADD", 0.55, math_node(Nd, L, "MULTIPLY", n3.outputs["Fac"], 0.9)))
    cc = N(Nd, "ShaderNodeCombineColor")
    for k in ("Red", "Green", "Blue"): L(v, cc.inputs[k])
    col = mix_rgb(Nd, L, 1.0, (*base, 1), cc.outputs[0], "MULTIPLY")
    if fresca: col = mix_rgb(Nd, L, 0.35, col, (0.55, 0.46, 0.36, 1))
    sp = N(Nd, "ShaderNodeTexVoronoi", Scale=80.0); L(P, sp.inputs["Vector"])
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "LESS_THAN", sp.outputs["Distance"], 0.15), 0.4), col, (0.05, 0.04, 0.04, 1))
    # escorridos verticais escuros
    mpv = N(Nd, "ShaderNodeMapping"); L(P, mpv.inputs["Vector"]); mpv.inputs["Scale"].default_value = (6.0, 6.0, 0.5)
    esc = N(Nd, "ShaderNodeTexNoise", Scale=2.0, Detail=3.0); L(mpv.outputs[0], esc.inputs["Vector"])
    escr = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.55, "From Max": 0.75, "To Max": 0.5}); L(esc.outputs["Fac"], escr.inputs["Value"])
    col = mix_rgb(Nd, L, escr.outputs["Result"], col, (0.25, 0.22, 0.22, 1), "MULTIPLY")
    # aresta gasta mais clara (pointiness)
    pe = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.52, "From Max": 0.6, "To Max": 0.35}); L(geo.outputs["Pointiness"], pe.inputs["Value"])
    col = mix_rgb(Nd, L, pe.outputs["Result"], col, (0.62, 0.55, 0.47, 1))
    ao = N(Nd, "ShaderNodeAmbientOcclusion", Distance=0.2); ao.samples = 8
    cav = math_node(Nd, L, "SUBTRACT", 1.0, ao.outputs["AO"])
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", cav, 1.2, True), col, (0.05, 0.04, 0.035, 1))
    h = math_node(Nd, L, "ADD", math_node(Nd, L, "MULTIPLY", n2.outputs["Fac"], 0.6), math_node(Nd, L, "MULTIPLY", n3.outputs["Fac"], 0.3))
    if friso:
        eixo, u0, u1, z0, z1 = friso
        sep = N(Nd, "ShaderNodeSeparateXYZ"); L(P, sep.inputs[0])
        sepn = N(Nd, "ShaderNodeSeparateXYZ"); L(tc.outputs["Normal"], sepn.inputs[0])
        u = math_node(Nd, L, "DIVIDE", math_node(Nd, L, "SUBTRACT", sep.outputs[eixo], u0), u1 - u0)
        vv = math_node(Nd, L, "DIVIDE", math_node(Nd, L, "SUBTRACT", sep.outputs["Z"], z0), z1 - z0)
        uv = N(Nd, "ShaderNodeCombineXYZ"); L(u, uv.inputs["X"]); L(vv, uv.inputs["Y"])
        it = N(Nd, "ShaderNodeTexImage"); it.image = FRISO; it.extension = "CLIP"; L(uv.outputs[0], it.inputs["Vector"])
        frente = math_node(Nd, L, "LESS_THAN", sepn.outputs["Y"], -0.6)
        wn = N(Nd, "ShaderNodeTexNoise", Scale=2.0, Detail=4.0); L(P, wn.inputs["Vector"])
        vivo = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.3, "From Max": 0.55, "To Min": 0.2}); L(wn.outputs["Fac"], vivo.inputs["Value"])
        sul = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "MULTIPLY", it.outputs["Color"], frente), vivo.outputs["Result"])
        col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", sul, 0.85), col, (0.05, 0.035, 0.06, 1))
        h = math_node(Nd, L, "SUBTRACT", h, math_node(Nd, L, "MULTIPLY", sul, 1.2))
    # musgo no que olha pra cima
    sepn2 = N(Nd, "ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sepn2.inputs[0])
    mz = N(Nd, "ShaderNodeTexNoise", Scale=3.0, Detail=7.0); L(P, mz.inputs["Vector"])
    up = math_node(Nd, L, "ADD", math_node(Nd, L, "MULTIPLY", sepn2.outputs["Z"], 0.8), math_node(Nd, L, "MULTIPLY", mz.outputs["Fac"], 0.9))
    up = math_node(Nd, L, "ADD", up, math_node(Nd, L, "MULTIPLY", cav, 0.8))
    mm = N(Nd, "ShaderNodeMapRange", **{"From Min": 1.3 - musgo * 0.5, "From Max": 1.45 - musgo * 0.5}); L(up, mm.inputs["Value"])
    mcol = mix_rgb(Nd, L, n3.outputs["Fac"], (0.04, 0.08, 0.02, 1), (0.16, 0.22, 0.05, 1))
    col = mix_rgb(Nd, L, mm.outputs["Result"], col, mcol)
    zb = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.0, "From Max": 0.3, "To Min": 0.75, "To Max": 0.0})
    L(geo.outputs["Position"], (sepw := N(Nd, "ShaderNodeSeparateXYZ")).inputs[0]); L(sepw.outputs["Z"], zb.inputs["Value"])
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", zb.outputs["Result"], math_node(Nd, L, "ADD", 0.5, mz.outputs["Fac"])), col, (0.06, 0.07, 0.03, 1))
    L(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85; b.inputs["Specular IOR Level"].default_value = 0.25
    bp = N(Nd, "ShaderNodeBump", Strength=0.6, Distance=0.015); L(h, bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def mat_cristal(emis_only=False):
    m, Nd, L, b = new_mat("cristal" + ("_emis" if emis_only else ""))
    tc = N(Nd, "ShaderNodeTexCoord"); lw = N(Nd, "ShaderNodeLayerWeight", Blend=0.35)
    sep = N(Nd, "ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    alt = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.0, "From Max": 1.4}); L(sep.outputs["Z"], alt.inputs["Value"])
    # veios internos (ondas distorcidas) + nuvem leitosa
    dn = N(Nd, "ShaderNodeTexNoise", Scale=2.0, Detail=3.0); L(tc.outputs["Object"], dn.inputs["Vector"])
    dv = N(Nd, "ShaderNodeVectorMath", _operation="MULTIPLY_ADD"); L(dn.outputs["Color"], dv.inputs[0]); dv.inputs[1].default_value = (0.25, 0.25, 0.25); L(tc.outputs["Object"], dv.inputs[2])
    wv = N(Nd, "ShaderNodeTexVoronoi", Scale=3.5, _feature="DISTANCE_TO_EDGE"); L(dv.outputs[0], wv.inputs["Vector"])
    veio = N(Nd, "ShaderNodeMapRange", **{"From Min": 0.05, "From Max": 0.0}); L(wv.outputs["Distance"], veio.inputs["Value"])
    nz = N(Nd, "ShaderNodeTexNoise", Scale=3.0, Detail=5.0, Distortion=1.5); L(tc.outputs["Object"], nz.inputs["Vector"])
    g = ramp(Nd, [(0.0, (0.10, 0.02, 0.28)), (0.45, (0.38, 0.1, 0.85)), (0.85, (0.72, 0.5, 1.0)), (1.0, (0.95, 0.85, 1.0))])
    t = math_node(Nd, L, "ADD", math_node(Nd, L, "MULTIPLY", alt.outputs["Result"], 0.7), math_node(Nd, L, "MULTIPLY", nz.outputs["Fac"], 0.3))
    t = math_node(Nd, L, "ADD", t, math_node(Nd, L, "MULTIPLY", veio.outputs["Result"], 0.35))
    L(t, g.inputs[0])
    borda = math_node(Nd, L, "POWER", lw.outputs["Fresnel"], 1.5)
    ecol = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", borda, 0.6), g.outputs["Color"], (0.85, 0.75, 1.0, 1))
    forca = math_node(Nd, L, "ADD", math_node(Nd, L, "MULTIPLY", alt.outputs["Result"], 1.2), math_node(Nd, L, "MULTIPLY", borda, 2.5))
    forca = math_node(Nd, L, "ADD", forca, math_node(Nd, L, "ADD", 0.35, math_node(Nd, L, "MULTIPLY", veio.outputs["Result"], 1.5)))
    if emis_only:
        Nd.remove(b); em = N(Nd, "ShaderNodeEmission"); L(ecol, em.inputs["Color"]); L(forca, em.inputs["Strength"])
        L(em.outputs[0], [n for n in Nd if n.type == "OUTPUT_MATERIAL"][0].inputs["Surface"])
        return m
    L(mix_rgb(Nd, L, 0.5, g.outputs["Color"], (0.05, 0.02, 0.1, 1)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.08; b.inputs["Coat Weight"].default_value = 0.8
    b.inputs["Specular IOR Level"].default_value = 0.8
    L(ecol, b.inputs["Emission Color"]); L(math_node(Nd, L, "MULTIPLY", forca, 0.55), b.inputs["Emission Strength"])
    return m
M_CRIS = mat_cristal(); M_CRIS_E = mat_cristal(True)
M_HOLD = bpy.data.materials.new("hold")
_hn = M_HOLD.node_tree.nodes; _hn.remove(_hn["Principled BSDF"])
M_HOLD.node_tree.links.new(_hn.new("ShaderNodeHoldout").outputs[0], [n for n in _hn if n.type == "OUTPUT_MATERIAL"][0].inputs["Surface"])
def mat_sombra_fp():   # silhueta de primeiro plano: quase preta, só o recorte violeta pega
    m, Nd, L, b = new_mat("silhueta")
    b.inputs["Base Color"].default_value = (0.02, 0.018, 0.025, 1); b.inputs["Roughness"].default_value = 0.7
    return m
M_FP = mat_sombra_fp()
M_FOLHA, Nd, Lk, bb = new_mat("folha")
bb.inputs["Base Color"].default_value = (0.05, 0.09, 0.03, 1); bb.inputs["Roughness"].default_value = 0.6

# ---------------- geometria ----------------
def bloco_talhado(size, seed, lascas=5, b=0.012, cuts=3, quebra=None):
    rnd = random.Random(seed)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 0.5], offset=b, segments=2, affect="EDGES", profile=0.6)
    def corte(co, no):
        res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
        bnd = [e for e in bm.edges if e.is_boundary]
        if bnd:
            r2 = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
            for f in r2["faces"]: f.material_index = 1
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    for k in range(lascas):   # lascas: cortes planos perto de cantos e arestas
        sx, sy, sz = rnd.choice((-1, 1)), rnd.choice((-1, 1)), rnd.choice((-1, 1, 1))
        c = Vector((sx * hx, sy * hy, sz * hz))
        tipo = rnd.random()
        if tipo < 0.5:   # canto
            no = Vector((sx * rnd.uniform(0.5, 1), sy * rnd.uniform(0.5, 1), sz * rnd.uniform(0.5, 1))).normalized()
            dpt = rnd.uniform(0.06, 0.22) * min(size) / 0.6
        else:            # aresta
            ax = rnd.choice((0, 1, 2)); cv = list(c); cv[ax] = rnd.uniform(-0.4, 0.4) * size[ax]; c = Vector(cv)
            nv = [sx, sy, sz]; nv[ax] = rnd.uniform(-0.2, 0.2); no = Vector(nv).normalized()
            dpt = rnd.uniform(0.03, 0.1) * min(size) / 0.6
        corte(c - no * dpt * 1.0, no)
    if quebra:   # ponta partida: vários cortes irregulares numa extremidade
        for k in range(4):
            no = Vector((1, rnd.uniform(-0.6, 0.6), rnd.uniform(-0.7, 0.7))).normalized()
            corte(Vector((hx - quebra * rnd.uniform(0.2, 1.0), 0, 0)), no)
    # microdesgaste
    off = Vector((seed * 1.7, seed * 0.3, seed * 2.9))
    for v in bm.verts:
        v.co += Vector((noise.noise(v.co * 9 + off), noise.noise(v.co * 9 + off + Vector((3, 0, 0))), noise.noise(v.co * 9 + off + Vector((0, 5, 0))))) * 0.004
    return bm

def faz(nome, bm, mats, smooth=False, loc=(0, 0, 0), rot=(0, 0, 0)):
    ob = link_obj(nome, bm, None, smooth)
    for m in mats: ob.data.materials.append(m)
    ob.location = loc; ob.rotation_euler = rot
    return ob

def apoia(ob):   # baixa até tocar o chão
    bpy.context.view_layer.update()
    zmin = min((ob.matrix_world @ v.co).z for v in ob.data.vertices)
    ob.location.z -= zmin

def bm_cristais(n, alt, raio, seed, abertura=0.55):
    bm = bmesh.new(); cristal(bm, (0, 0, 0.1), n, alt, raio, seed, abertura); return bm

def tufos(dest_bm, c, area, n, alt, seed):
    rnd = random.Random(seed)
    for k in range(n):
        base = Vector((c[0] + rnd.uniform(-area[0], area[0]), c[1] + rnd.uniform(-area[1], area[1]), 0))
        for j in range(rnd.randint(3, 7)):
            a = rnd.uniform(0, math.tau); hh = alt * rnd.uniform(0.4, 1.0)
            lean = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * hh * 0.4
            side = Vector((math.cos(a), math.sin(a), 0)) * 0.012
            b0 = base + Vector((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 0))
            vs = [dest_bm.verts.new(b0 - side), dest_bm.verts.new(b0 + side), dest_bm.verts.new(b0 + lean + Vector((0, 0, hh)))]
            dest_bm.faces.new(vs)

M_P1 = mat_pedra("pedra_a", (0.34, 0.28, 0.23), 0.55)
M_P2 = mat_pedra("pedra_b", (0.27, 0.25, 0.25), 0.7)
M_LASCA = mat_pedra("lasca", (0.42, 0.35, 0.28), 0.0, fresca=True)

PROPS = {}
def prop(nome, fn, emis=False):
    PROPS[nome] = (fn, emis)

def p_bloco_a():
    bm = bloco_talhado((1.3, 0.9, 0.72), 11, 11, quebra=0.15)
    o = faz("bloco_a", bm, [mat_pedra("pa_friso", (0.33, 0.28, 0.24), 0.5, ("X", -0.65, 0.65, -0.12, 0.2)), M_LASCA], rot=(0.03, 0.0, math.radians(24)))
    apoia(o); return [o]
def p_arquitrave():
    bm = bloco_talhado((2.7, 0.82, 0.62), 21, 12, quebra=0.45)
    o = faz("arquitrave", bm, [mat_pedra("arq_friso", (0.31, 0.27, 0.25), 0.6, ("X", -1.35, 1.35, -0.2, 0.18)), M_LASCA], rot=(0.04, 0.03, math.radians(-8)))
    apoia(o); return [o]
def p_pilha():
    a = faz("pilha_a", bloco_talhado((1.1, 0.8, 0.55), 31, 5), [M_P2, M_LASCA], rot=(0, 0, math.radians(6))); apoia(a)
    b = faz("pilha_b", bloco_talhado((0.8, 0.6, 0.45), 32, 5), [M_P1, M_LASCA], loc=(0.12, 0.05, 0.53), rot=(0.06, -0.1, math.radians(-21)))
    c = faz("pilha_c", bloco_talhado((0.5, 0.42, 0.36), 33, 4), [M_P1, M_LASCA], loc=(-0.85, -0.2, 0.0), rot=(0.25, 0.1, 0.8)); apoia(c)
    return [a, b, c]
def p_toco():
    bm = bmesh.new(); coluna(bm, 0, 0, 1.5, 0.36, True, 41)
    o = faz("toco", bm, [M_P1], smooth=True); return [o]
def p_tambor():
    bm = bmesh.new()
    lathe(bm, [(0.35, -0.4, 1), (0.355, 0.0, 1), (0.35, 0.4, 1)], 40, Matrix.Rotation(1.5708, 4, "Y"), 18, 0.035, 51)
    o = faz("tambor", bm, [M_P2], smooth=True, rot=(0, 0, math.radians(-25))); apoia(o)
    c = faz("tambor_lasca", bloco_talhado((0.32, 0.26, 0.2), 52, 4), [M_LASCA, M_LASCA], loc=(0.75, -0.25, 0), rot=(0.3, 0.2, 1.3)); apoia(c)
    return [o, c]
def p_entulho():
    obs = []
    rnd = random.Random(61)
    for k in range(9):
        s = rnd.uniform(0.18, 0.45)
        o = faz("ent%d" % k, bloco_talhado((s * rnd.uniform(1, 1.7), s * rnd.uniform(0.8, 1.3), s * rnd.uniform(0.5, 0.9)), 62 + k, 4, cuts=2),
                [M_P1 if k % 2 else M_P2, M_LASCA], loc=(rnd.uniform(-0.9, 0.9), rnd.uniform(-0.4, 0.4), 0), rot=(rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(0, 6)))
        apoia(o); o.location.z -= s * 0.12; obs.append(o)
    return obs
def p_cristal(nome, n, alt, raio, seed, base_s):
    def fn():
        cr = faz(nome, bm_cristais(n, alt, raio, seed), [M_CRIS])
        cr["cristal"] = True
        b = faz(nome + "_base", bloco_talhado(base_s, seed + 5, 5, cuts=2), [M_P2, M_LASCA], loc=(0.05, 0.1, 0), rot=(0.1, -0.08, 0.6)); apoia(b); b.location.z -= base_s[2] * 0.35
        r = []
        rnd = random.Random(seed)
        for k in range(4):
            s = rnd.uniform(0.1, 0.22)
            o = faz(nome + "_l%d" % k, bloco_talhado((s, s * 0.8, s * 0.6), seed + 20 + k, 3, cuts=1), [M_LASCA, M_LASCA],
                    loc=(rnd.uniform(-0.7, 0.7) * raio * 3, rnd.uniform(-0.5, 0.3), 0), rot=(rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(0, 6)))
            apoia(o); r.append(o)
        return [cr, b] + r
    return fn
prop("bloco_a", p_bloco_a); prop("arquitrave", p_arquitrave); prop("pilha", p_pilha); prop("toco", p_toco)
prop("tambor", p_tambor); prop("entulho", p_entulho)
prop("cristal_a", p_cristal("cristal_a", 9, 1.8, 0.28, 11, (0.9, 0.7, 0.4)), True)
prop("cristal_b", p_cristal("cristal_b", 6, 1.05, 0.18, 12, (0.6, 0.5, 0.3)), True)
prop("cristal_c", p_cristal("cristal_c", 5, 0.6, 0.12, 13, (0.4, 0.35, 0.22)), True)
def p_frente(nome, seed, larg):
    def fn():
        rnd = random.Random(seed)
        obs = []
        for k in range(rnd.randint(2, 4)):   # cacos de laje e blocos baixos
            s = rnd.uniform(0.25, 0.6)
            o = faz("%s_b%d" % (nome, k), bloco_talhado((s * 1.6, s, s * rnd.uniform(0.25, 0.45)), seed + k, 4, cuts=2), [M_FP, M_FP],
                    loc=(rnd.uniform(-larg, larg) * 0.45, rnd.uniform(-0.2, 0.3), 0), rot=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 6)))
            apoia(o); obs.append(o)
        fol = bmesh.new()
        for k in range(int(larg * 160)):   # hera rasteira e folhas
            c = Vector((rnd.uniform(-larg / 2, larg / 2), rnd.uniform(-0.3, 0.3), rnd.uniform(0.0, 0.14) * rnd.random()))
            folha(fol, c, rnd.uniform(0.05, 0.11), rnd)
        tufos(fol, (0, 0), (larg / 2, 0.3), int(larg * 14), 0.3, seed + 9)
        obs.append(faz(nome + "_folhas", fol, [M_FP]))
        return obs
    return fn
for k, l in enumerate((2.2, 1.6, 2.6)):
    prop("frente_%d" % k, p_frente("frente_%d" % k, 700 + k * 10, l))

# ---------------- luz, chão de sombra, câmera ----------------
sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); sc.collection.objects.link(sun)
DSUN = Vector((0.452, 0.645, -0.616)).normalized()
sun.rotation_euler = DSUN.to_track_quat("-Z", "Y").to_euler()
sun.data.energy = 4.0; sun.data.color = (1.0, 0.8, 0.62); sun.data.angle = math.radians(1.5)
rim = bpy.data.objects.new("Contra", bpy.data.lights.new("Contra", "SUN")); sc.collection.objects.link(rim)
rim.rotation_euler = Vector((-0.2, -0.75, -0.45)).normalized().to_track_quat("-Z", "Y").to_euler()
rim.data.energy = 1.2; rim.data.color = (0.62, 0.42, 1.0); rim.data.angle = math.radians(4)
w = bpy.data.worlds.new("W"); sc.world = w
bgn = w.node_tree.nodes["Background"]; bgn.inputs["Color"].default_value = (0.55, 0.42, 0.7, 1); bgn.inputs["Strength"].default_value = 0.45
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=8)
piso = link_obj("Piso", bm, None, False); piso.is_shadow_catcher = True
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.sensor_fit = "AUTO"
cam.rotation_euler = (math.radians(90) - TILT, 0, 0)
bpy.context.view_layer.update()

meta = {"px_por_metro": PPM, "inclinacao_graus": math.degrees(TILT), "props": {}}
mp = OUTDIR + "/props.json"
if os.path.exists(mp):
    try: meta["props"] = json.load(open(mp))["props"]
    except Exception: pass
for nome, (fn, emis) in PROPS.items():
    if SO and nome not in SO: continue
    obs = fn()
    bpy.context.view_layer.update()
    R = cam.rotation_euler.to_matrix(); Ri = R.inverted()
    pts = []
    for o in obs:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co; pts.append(p)
            if p.z > 0.02: pts.append(p + DSUN * (p.z / -DSUN.z))   # alcance da sombra
    loc = [Ri @ p for p in pts]
    x0, x1 = min(q.x for q in loc) - 0.06, max(q.x for q in loc) + 0.06
    y0, y1 = min(q.y for q in loc) - 0.06, max(q.y for q in loc) + 0.15
    wpx, hpx = int(math.ceil((x1 - x0) * PPM)), int(math.ceil((y1 - y0) * PPM))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cam.data.ortho_scale = max(wpx, hpx) / PPM
    cam.location = R @ Vector((cx, cy, 30.0))
    origem = Ri @ Vector((0, 0, 0))
    ox = (origem.x - cx) * PPM + wpx / 2; oy = hpx / 2 - (origem.y - cy) * PPM
    meta["props"][nome] = {"tam": [wpx, hpx], "origem": [round(ox, 1), round(oy, 1)], "emissao": emis}
    setup_render(sc, SAMPLES, wpx, hpx, OUTDIR + "/" + nome + ".png", transparent=True)
    piso.hide_render = nome.startswith("frente")
    bpy.ops.render.render(write_still=True)
    if emis:   # camada de emissão: pedras viram holdout, cristais só emissão, sem luz/céu
        orig = {o: list(o.data.materials) for o in obs}
        for o in obs:
            for i in range(len(o.data.materials)):
                o.data.materials[i] = M_CRIS_E if o.get("cristal") else M_HOLD
        piso.hide_render = True; bgn.inputs["Strength"].default_value = 0.0
        sun.hide_render = rim.hide_render = True
        sc.cycles.samples = 16; sc.render.filepath = OUTDIR + "/" + nome + "_emis.png"
        bpy.ops.render.render(write_still=True)
        for o, ms in orig.items():
            for i, m in enumerate(ms): o.data.materials[i] = m
        piso.hide_render = False; bgn.inputs["Strength"].default_value = 0.45; sun.hide_render = rim.hide_render = False
    for o in obs: o.hide_render = True
    print("PROP OK", nome, wpx, hpx)
json.dump(meta, open(mp, "w"), indent=1)
print("OK")
