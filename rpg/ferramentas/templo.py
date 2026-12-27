"""O templo de VULKAR em Karvan, dentro do casco de uma nave caída. Grava assets/templo.glb e assets/templo.json.

O Eco não aparece: o que se vê é o que o povo inventou para ele. Medidas em metros, Y para cima; o altar fica em -Z.
"""
import json, os, sys, glob, bpy
from roupa import *
from pincel import pinta, abre
from PIL import Image
import cena

AQUI = os.path.dirname(os.path.abspath(__file__)); SAIDA = f"{AQUI}/../assets"; TMP = os.environ.get("TRABALHO_T", f"{AQUI}/fontes/trabalho/templo"); PH = os.environ.get("POLYHAVEN", f"{AQUI}/fontes/ph")
R = np.random.default_rng(11); LARG, ALT, Z0, Z1, VAO = 7.2, 11.5, -26., 16., 5.25   # meia largura, altura, altar, entrada, distância entre costelas
lin = lambda c: np.where(np.asarray(c) <= .04045, np.asarray(c) / 12.92, ((np.asarray(c) + .055) / 1.055) ** 2.4)

# superfícies: (textura, tinta que puxa a cor, quanto puxa, saturação)
SUP = {"placa": ("metal_plate_02", (.36, .33, .36), .45, 1.2), "costela": ("rust_coarse_01", (.42, .25, .20), .3, 1.15), "chao": ("metal_plate_02", (.30, .27, .33), .55, 1.15), "grade": ("metal_grate_rusty", (.38, .24, .18), .5, 1.1), "pintado": ("rusty_painted_metal", (.60, .20, .12), .25, 1.25), "verde": ("rusty_metal_grid", (.30, .52, .50), .3, 1.2), "zinco": ("corrugated_iron_02", (.34, .36, .44), .5, 1.2), "pedra": ("volcanic_herringbone_01", (.27, .25, .30), .5, 1.2)}
LISO = {"ferro": ((.09, .085, .10), .5, .9, 0), "bronze": ((.42, .22, .08), .38, 1, 0), "brasa": ((1, .32, .05), .9, 0, 14), "vela": ((1, .62, .25), .9, 0, 10), "pano": ((.30, .040, .030), .9, 0, 0), "corda": ((.16, .10, .06), .9, 0, 0), "cera": ((.72, .60, .42), .6, 0, 0), "vao": ((.35, .55, 1.), .9, 0, 5)}


def superficie(n):
    M = bpy.data.materials.new(n); M.use_nodes = True; t = M.node_tree; b = t.nodes["Principled BSDF"]
    if n == "metal": bpy.data.materials.remove(M); return metal_vivo()
    if n in LISO:
        c, r, m, e = LISO[n]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = m
        if e: b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = e
        return M
    tx, cor, k, sat = SUP[n]; a = pinta(abre(f"{PH}/texturas/{tx}_cor.jpg"), 8, sat, 1.15); l = a @ [.3, .59, .11]; a = a * (1 - k) + np.clip(np.array(cor) * (l / l.mean())[..., None], 0, 1) * k; Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f"{TMP}/{n}_cor.jpg", quality=92)
    q = pinta(abre(f"{PH}/texturas/{tx}_nor.jpg"), 3, 1, 1); Image.fromarray((np.clip(q * .75 + np.array([.5, .5, 1]) * .25, 0, 1) * 255).astype(np.uint8)).save(f"{TMP}/{n}_nor.jpg", quality=92); q = pinta(abre(f"{PH}/texturas/{tx}_arm.jpg"), 4, 1, 1.2); Image.fromarray((np.clip(q, 0, 1) * 255).astype(np.uint8)).save(f"{TMP}/{n}_arm.jpg", quality=92)
    def img(s, c): i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(f"{TMP}/{n}_{s}.jpg"); i.image.colorspace_settings.name = c; return i
    t.links.new(img("cor", "sRGB").outputs[0], b.inputs["Base Color"]); m = t.nodes.new("ShaderNodeNormalMap"); t.links.new(img("nor", "Non-Color").outputs[0], m.inputs[1]); t.links.new(m.outputs[0], b.inputs["Normal"]); s = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(img("arm", "Non-Color").outputs[0], s.inputs[0]); t.links.new(s.outputs[1], b.inputs["Roughness"]); t.links.new(s.outputs[2], b.inputs["Metallic"]); return M


def metal_vivo():
    """Metal derretido com crosta: quase tudo escuro, e a luz sai só pelas rachaduras."""
    N = 768; y, x = np.mgrid[0:N, 0:N] / N; pts = R.random((70, 2)); d1 = np.full((N, N), 9.); d2 = d1.copy(); q = R.random((6, 4)); ox = sum(.012 * np.sin(2 * np.pi * (round(a * 5 + 1) * x + round(b * 5 + 1) * y) + c * 6.3) for a, b, c, _ in q); oy = sum(.012 * np.cos(2 * np.pi * (round(b * 5 + 1) * x - round(a * 5 + 1) * y) + d * 6.3) for a, b, _, d in q)
    for px, py in pts: dx = np.abs(x + ox - px); dy = np.abs(y + oy - py); d = np.hypot(np.minimum(dx % 1, 1 - dx % 1), np.minimum(dy % 1, 1 - dy % 1)); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    k = np.exp(-(d2 - d1) / .012)[..., None]; g = np.exp(-(d2 - d1) / .035)[..., None]; a = np.array([.10, .018, .006]) + np.array([.85, .20, .03]) * g * .75 + np.array([.5, .55, .20]) * k; a = pinta(np.clip(a, 0, 1), 4, 1.1, 1.); Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f"{TMP}/metal.jpg", quality=92)
    M = bpy.data.materials.new("metal"); M.use_nodes = True; t = M.node_tree; b = t.nodes["Principled BSDF"]; i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(f"{TMP}/metal.jpg"); t.links.new(i.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 7; b.inputs["Base Color"].default_value = (.03, .02, .02, 1); b.inputs["Roughness"].default_value = .7; return M


def modelo(n, reduz=1.):
    """Traz um modelo da Poly Haven com a cor repintada. Devolve os objetos em modo de peça para copiar."""
    antes = set(bpy.data.objects); d = f"{TMP}/{n}"; os.makedirs(d, exist_ok=True); bpy.ops.import_scene.gltf(filepath=f"{PH}/modelos/{n}/{n}_1k.gltf" if os.path.exists(f"{PH}/modelos/{n}/{n}_1k.gltf") else f"{PH}/modelos/{n}/{n}.gltf"); os_ = [o for o in bpy.data.objects if o not in antes and o.type == "MESH"]
    for m in {s.material for o in os_ for s in o.material_slots if s.material}:
        for nd in m.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image and nd.image.colorspace_settings.name == "sRGB" and not nd.image.get("pintada"):
                i = nd.image; p = bpy.path.abspath(i.filepath); 
                if not os.path.exists(p): continue
                a = pinta(abre(p, 1024 if i.size[0] > 512 else None), 6, 1.3, 1.1); q = f"{d}/{os.path.basename(p)}"; Image.fromarray((a * 255).astype(np.uint8)).save(q, quality=92); nd.image = bpy.data.images.load(q); nd.image["pintada"] = 1
    for o in os_:
        if o.data.users > 1: o.data = o.data.copy()
        o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix(); o.modifiers.clear()
        if reduz < 1: m = o.modifiers.new("d", "DECIMATE"); m.ratio = reduz; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="d")
        o["molde"] = 1
    return os_


POS = []
def poe(moldes, p, giro=0., esc=1., eixo="Y", inclina=0.):
    """Copia um molde para (x, y, z) do jogo. As cópias dividem a malha: a placa de vídeo desenha todas juntas."""
    for m in moldes:
        o = bpy.data.objects.new(m.name + "_c", m.data); bpy.context.collection.objects.link(o); x = cena.yz(np.array(p)); o.matrix_world = Matrix.Translation(x.tolist()) @ Matrix.Rotation(giro, 4, "Z") @ Matrix.Rotation(inclina, 4, "X") @ Matrix.Scale(esc, 4)


PECAS = {}
def add(p):
    PECAS.setdefault(p.mat, []).append(p); return p
def bloco(c, t, mat, X=(1, 0, 0), Y=(0, 1, 0), ch=.02, uv=.35, seg=1): return add(caixa(np.array(c, float), t, X, Y, mat, ch, esc_uv=uv, seg=seg))


def arco(z, esp=.42, prof=.5, falha=None):
    """Costela do casco: perfil em ogiva, com a alma vazada como viga de nave."""
    t = np.linspace(-1, 1, 41); x = np.sign(t) * LARG * np.minimum(1, 1.12 * np.sin(np.clip(np.abs(t) * 1.62, 0, np.pi / 2)) ** .82); y = ALT * np.cos(np.clip(np.abs(t), 0, 1) * np.pi / 2) ** .62
    P = np.stack([x, y, np.full(41, z)], 1); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0], 0 * x], 1); k = np.ones(41, bool)
    if falha: k = (t < falha[0]) | (t > falha[1])
    segs = np.split(np.nonzero(k)[0], np.nonzero(np.diff(np.nonzero(k)[0]) > 1)[0] + 1)
    for s in segs:
        if len(s) < 2: continue
        for (a, b, c, d) in ((-prof / 2, prof / 2, .06, .12), (-prof / 2, prof / 2, esp, esp + .07)):   # duas abas
            V = np.stack([P[s] - N[s] * c + [0, 0, a], P[s] - N[s] * c + [0, 0, b], P[s] - N[s] * d + [0, 0, b], P[s] - N[s] * d + [0, 0, a]], 1); L = np.arange(len(s))[:, None] * .15; U = np.stack(np.broadcast_arrays(np.array([0, .2, .25, .45, .5])[None], L), -1); v, f, uv = grade(V, U, True); p = Peca("costela", v, f, uv, "costela")
            c_ = V.mean(1).repeat(4, 0)
            if ((normais(v, f) * (v - c_)).sum(1)).mean() < 0: p.f = [q[::-1] for q in p.f]; p.uv = p.uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)
            add(p)
        for i in s[1:-1:2]: q = P[i] - N[i] * (esp / 2 + .08); bloco(q, (.05, esp, prof * .55), "costela", X=T[i], Y=N[i], ch=.01)
    return P, N, t


def casco():
    """Chapas entre as costelas, com rasgos por onde entra a noite."""
    zs = np.arange(Z0 - 2.6, Z1 + 3, VAO); buracos = []
    for i, z in enumerate(zs): P, N, t = arco(z, falha={3: (-.16, .13), 5: (.18, .42)}.get(i))
    for i in range(len(zs) - 1):
        for a in range(0, 40, 4):
            m = a + 2; rasgo = {(1, 16), (2, 12), (3, 16), (3, 20), (4, 24), (5, 24), (5, 8), (6, 16), (6, 28), (2, 28), (4, 8)}
            if (i, a) in rasgo: buracos.append((P[m][:2] * [1, 1], (zs[i] + zs[i+1]) / 2, N[m][:2])); continue
            G = np.array([[P[k] * [1, 1, 0] + N[k] * (.02 + .10 * R.random()) + [0, 0, z] for k in range(a, min(a + 5, 41))] for z in np.linspace(zs[i], zs[i+1], 4)]); G += R.normal(size=G.shape) * .018; L = np.linalg.norm(np.diff(G[0], axis=0), axis=1).cumsum(); U = np.stack(np.broadcast_arrays(np.r_[0, L][None] * .22 + a * .1, np.linspace(0, VAO, 4)[:, None] * .22), -1); v, f, uv = grade(G, U); mat = R.choice(["placa", "placa", "costela", "pintado", "zinco", "verde"], p=[.35, .2, .2, .07, .1, .08])
            p = Peca("casco", v, f, uv, mat)
            if (normais(v, f) @ np.array([*N[m][:2], 0])).mean() > 0: p.f = [q[::-1] for q in p.f]; p.uv = p.uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)
            add(p)
            if R.random() < .35:   # remendo rebitado
                c = P[m] * [1, 1, 0] - N[m] * .07 + [0, 0, zs[i] + VAO * (.3 + .4 * R.random())]; T = P[m+1] - P[m-1]; bloco(c, (1.1 + R.random(), .05, 1. + R.random()), R.choice(["pintado", "placa", "zinco", "verde"]), X=T, Y=N[m])
        for lado in (-1, 1):   # longarinas e canos correndo pelas paredes
            for yy, r in ((2.4, .11), (2.75, .07), (6.2, .16)): add(tubo(np.array([[lado * (LARG - .55 - (.8 if yy > 5 else 0)), yy, zs[i] + s * VAO] for s in np.linspace(0, 1, 3)]), r, "verde" if r > .1 else "bronze", 10, tampa=False, esc_uv=.5))
    return buracos


def piso():
    comp = Z1 - Z0 + 6; zc = (Z0 + Z1) / 2; n = 14
    for lado in (-1, 1):
        for i in range(n): z = Z0 - 3 + comp * (i + .5) / n; bloco((lado * 4.55, -.10 + R.normal() * .004, z), (5.55, .2, comp / n - .03), "chao", ch=.018, uv=.24)
        bloco((lado * 1.78, -.02, zc), (.16, .22, comp), "costela", ch=.03)
    # canal do metal derretido, com grades por cima e pontes
    bloco((0, -.62, zc), (3.5, .05, comp), "metal", ch=0, uv=.36); 
    for lado in (-1, 1): bloco((lado * 1.72, -.35, zc), (.1, .6, comp), "costela", ch=0)
    z = Z0 + 3.4
    while z < Z1 + 2:
        for k in np.linspace(-1.5, 1.5, 9): bloco((k, -.03, z), (.07, .07, 1.62), "ferro", ch=.008)
        for k in np.linspace(-.75, .75, 6): bloco((0, -.05, z + k), (3.4, .05, .05), "ferro", ch=.006)
        z += 1.72


def altar():
    z = Z0 + .2
    for i, (l, p_, h) in enumerate(((10.2, 5.4, .26), (8.8, 4.4, .52), (7.4, 3.5, .78))): bloco((0, h - .13, z - p_ / 2 + 2.7), (l, .26, p_), "pedra", ch=.03, uv=.5)
    # bigorna-altar
    y = .78; bloco((0, y + .22, z), (1.9, .44, .95), "ferro", ch=.05); bloco((0, y + .62, z), (1.15, .40, .6), "ferro", ch=.05); bloco((0, y + .98, z), (2.5, .34, .85), "ferro", ch=.05); add(tubo(np.array([[1.2 + .75 * a, y + 1.02 + .06 * a, z] for a in np.linspace(0, 1, 6)]), np.linspace(.17, .03, 6), "ferro", 10))
    # o sinal que o povo fez: um martelo dentro da chama, de chapa recortada, aceso por trás
    zf = z - 2.35; cy = 5.3
    for k, (ra, m, e) in enumerate(((2.75, "bronze", .16), (2.38, "ferro", .10))): a = np.linspace(0, 2 * np.pi, 49)[:-1]; add(tubo(np.stack([ra * np.cos(a), cy + ra * np.sin(a), np.full(48, zf)], 1), e, m, 8, fechado=True, esc_uv=.6))
    for s in range(7):   # línguas de fogo em chapa
        a0 = np.pi / 2 + (s - 3) * .46; h = 1.55 + .75 * np.cos((s - 3) * .55); t = np.linspace(0, 1, 9); cx = np.cos(a0) * 1.55 * (1 - t * .25) + .22 * np.sin(t * 4 + s); yy = cy - 1.35 + np.sin(a0) * .55 + h * t * 1.45; w = .42 * np.sin(np.clip(t * .92 + .08, 0, 1) * np.pi) ** .8 * (1 - .55 * t); G = np.stack([np.stack([cx - w, yy, np.full(9, zf + .02)], 1), np.stack([cx + w, yy, np.full(9, zf + .02)], 1)]); v, f, uv = grade(G, np.stack(np.broadcast_arrays(t[None], np.array([0, .3])[:, None]), -1)); p = Peca("chama", v, f, uv, "brasa" if s % 2 else "bronze")
        if (normais(v, f) @ [0, 0, 1]).mean() < 0: p.f = [q[::-1] for q in p.f]
        add(espessura(p, .05))
    bloco((0, cy - .25, zf + .16), (.26, 2.9, .2), "ferro", ch=.04); bloco((0, cy + 1.12, zf + .18), (1.7, .72, .42), "ferro", ch=.09, seg=2); bloco((.98, cy + 1.12, zf + .18), (.3, .52, .34), "bronze", ch=.05)
    for s in (-1, 1): bloco((s * 1.6, 2.9, zf), (.22, 5.4, .22), "costela"); bloco((s * 3.6, 3.3, zf - .1), (.3, 6.6, .3), "costela")
    bloco((0, 3.6, zf - .55), (8.6, 7.4, .12), "placa", ch=.02, uv=.2)
    # anteparo que fecha o fundo da nave, em gomos de chapa
    for i in range(9):
        for k in range(6): bloco((-7.2 + i * 1.8, .95 + k * 2.0, zf - 1.2 + .05 * R.random()), (1.77, 1.97, .10), R.choice(["placa", "costela", "zinco", "placa"]), ch=.015, uv=.3)
    return [0, cy, zf]


def bandeira(x, y, z, l, h, giro=0):
    G = np.zeros((14, 9, 3)); 
    for i, a in enumerate(np.linspace(0, 1, 14)):
        for j, b in enumerate(np.linspace(-.5, .5, 9)): G[i, j] = [x + b * l, y - a * h - (.18 * abs(b) * 2 if a == 1 else 0) * -1, z + .06 * np.sin(b * 9 + a * 3 + x) * (.3 + a) + .05 * np.sin(a * 6 + z)]
    U = np.stack(np.broadcast_arrays(np.linspace(0, 1, 9)[None], np.linspace(0, 1, 14)[:, None]), -1); v, f, uv = grade(G, U); f2 = [q[::-1] for q in f]; add(Peca("b", v, f, uv, "pano")); add(Peca("b", v - [0, 0, .008], f2, uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2), "pano")); add(tubo(np.array([[x - l * .56, y + .03, z], [x + l * .56, y + .03, z]]), .035, "ferro", 6))


def monta():
    os.makedirs(TMP, exist_ok=True); cena.limpa(); cols = []; luz = []; bur = casco(); piso(); sinal = altar()
    est = modelo("gothic_statue", .3); mar = modelo("cross_pein_hammer", .25); lamp = modelo("Lantern_01", .12); fog = modelo("barrel_stove", .35); bar = modelo("Barrel_01", .6); bar3 = modelo("barrel_03"); cx = modelo("old_military_crate", .35); pipes = modelo("modular_industrial_pipes_01", .6); gru = modelo("overhead_crane", .22); mrt = modelo("ornate_war_hammer", .7); gas = modelo("propane_tank", .5)
    c0 = lambda ms: np.mean([np.array(b) for o in ms for b in o.bound_box], 0)
    for ms in (lamp, fog, bar, bar3, gas): c = c0(ms); [o.data.transform(Matrix.Translation((-c[0], -c[1], 0))) for o in ms]
    # caixote e castiçal vêm com várias peças lado a lado: usa uma
    cx = [o for o in cx if o.bound_box[0][0] > -1.2][:5] or cx
    # as duas imagens não combinam: cada família jurava que o rosto era de um jeito
    for s in (-1, 1): bloco((s * 3.75, .95, Z0 + .3), (1.5, 1.9, 1.5), "pedra", ch=.05, uv=.5); poe(est, (s * 3.75, 1.9, Z0 + .3), giro=np.pi * 0 + s * .25 * -1, esc=1.55); cols.append([s * 3.75, Z0 + .3, 1.15])
    # fogareiros ao longo da nave
    for z in (-19.5, -12., -4.5, 3., 10.5):
        for s in (-1, 1): poe(fog, (s * 2.75, 0, z), giro=R.random() * 6, esc=1.05); bloco((s * 2.75, .84, z), (.44, .06, .44), "brasa"); luz.append([s * 2.75, 1.25, z, 1.]); cols.append([s * 2.75, z, .42])
    # ex-votos: martelinhos pendurados por promessa
    for _ in range(330):
        x = R.uniform(-5.2, 5.2); z = R.uniform(Z0 + 3, Z1 - 2); teto = ALT * np.cos(min(abs(x) / LARG, .97) ** 1.2 * np.pi / 2) ** .62 - .5; y = R.uniform(3.6, 5.8) + .10 * x * x * .4
        if y > teto - .4: continue
        add(tubo(np.array([[x, y + .28, z], [x + R.normal() * .02, teto, z]]), .006, "corda", 3, tampa=False)); poe(mar, (x, y, z), giro=R.random() * 6.28, esc=1. + R.random() * .7)
    for x, z in ((-2.2, -20), (2.3, -15.4), (-2.6, -8.6), (2.5, -1.2), (-2.4, 5.9), (2.2, 12.4)): poe(lamp, (x, 3.05, z), esc=2.); add(tubo(np.array([[x, 3.62, z], [x, 9.4, z]]), .012, "ferro", 4)); luz.append([x, 3.2, z, .45])
    # velas aos montes no altar e ao pé das imagens
    for x, z in [(R.uniform(-3.4, 3.4), Z0 + R.uniform(1.6, 2.7)) for _ in range(46)] + [(s * 3.75 + R.uniform(-.9, .9), Z0 + 1.35 + R.uniform(0, .6)) for s in (-1, 1) for _ in range(12)]:
        h = R.uniform(.08, .34); y = .78 if z < Z0 + 2.45 else .52; y = .78 if abs(x) < 3.6 and z < Z0 + 2.85 else .52; add(tubo(np.array([[x, y, z], [x, y + h, z]]), R.uniform(.025, .045), "cera", 7)); add(tubo(np.array([[x, y + h + .005, z], [x + .004, y + h + .035, z], [x, y + h + .085, z]]), np.array([.010, .016, .002]), "vela", 5))
    for s in (-1, 1): poe(mrt, (s * .55, 1.93, Z0 + .22), giro=np.pi / 2 * 0, esc=1.6, inclina=0); luz.append([s * 2.4, 1.7, Z0 + 2.0, .55])
    # tralha da frota nos cantos
    for x, z, m, g in ((-5.6, -16, bar, 0), (-5.1, -15.3, bar3, 1), (-5.9, -14.9, bar, 2), (5.6, -8.2, bar3, 0), (5.2, -7.5, gas, 1), (5.9, -7.2, bar, 3), (-5.7, 1.2, bar, 1), (-5.2, .6, gas, 1), (5.7, 7.4, bar3, 2), (5.3, 8.1, bar, 2), (-5.8, 12.1, bar3, 0)): poe(m, (x, 0, z), giro=g); cols.append([x, z, .45])
    for x, z, g in ((5.6, -14.5, 1.5), (5.5, -13.1, 1.7), (-5.6, -6.6, 1.4), (-5.6, 6.4, 1.62), (5.6, 1.6, 1.5)):
        for k in range(2): poe(cx, (x, .0 + k * .47, z + k * .1), giro=g + k * .12, esc=1.5); cols.append([x, z, .85])
    for z in (-21.9, -11.4, -.9, 9.6):
        for s in (-1, 1): poe(pipes, (s * (LARG - 1.0), 0, z - .6), giro=s * -np.pi / 2, esc=1.7)
    poe(gru, (0, 7.1, 5.5), giro=0, esc=1.); poe(gru, (0, 7.6, -14), giro=0, esc=1.)
    for x, z in ((-3.6, -17.3), (3.6, -17.3), (-3.6, -6.8), (3.6, -6.8), (-3.6, 3.7), (3.6, 3.7)): bandeira(x, 7.0, z, 1.25, 3.2)
    # entrada desabada: o rasgo grande atrás do herói
    for _ in range(26): a = R.uniform(-1, 1); bloco((a * 6, R.uniform(.05, .9) * (1.2 - abs(a) * .3), Z1 + R.uniform(.5, 2.6)), (R.uniform(.5, 1.9), R.uniform(.06, .3), R.uniform(.5, 1.7)), R.choice(["placa", "costela", "pintado", "zinco"]), X=R.normal(size=3), Y=R.normal(size=3))
    for i in range(9):   # casco rasgado: a chapa sobe pelos lados e abre no meio, por onde se vê a noite
        for k in range(6):
            if k * 2.0 < 4.2 + 1.9 * abs(i - 4.4) + R.uniform(-1.2, 1.2): bloco((-7.2 + i * 1.8, .95 + k * 2.0, Z1 + 2.9 + .08 * R.random()), (1.77, 1.97, .10), R.choice(["placa", "costela", "zinco"]), Y=(R.normal() * .03, 1, R.normal() * .02), ch=.015, uv=.3)
    for m, ps in PECAS.items(): v = np.concatenate([p.v for p in ps]); ini = np.cumsum([0] + [len(p.v) for p in ps]); f = [[i + b for i in q] for p, b in zip(ps, ini) for q in p.f]; o = cena.malha("T_" + m, v, f, np.concatenate([p.uv for p in ps])); o.data.materials.append(superficie(m)); o.data.polygons.foreach_set("use_smooth", [len(q) > 4 or m in ("ferro", "bronze") for q in f] if m not in ("corda", "cera", "vela", "pano") else [True] * len(f)); o.data.set_sharp_from_angle(angle=.6)
    for o in [o for o in bpy.data.objects if o.get("molde")]: bpy.data.objects.remove(o)
    json.dump({"larg": LARG - 1.25, "z0": Z0 + 3.05, "z1": Z1 - .3, "obstaculos": [[round(float(x), 3) for x in c] for c in cols], "luzes": [[round(float(x), 3) for x in c] for c in luz], "rasgos": [[float(b[0][0]), float(b[0][1]), float(b[1]), float(b[2][0]), float(b[2][1])] for b in bur], "sinal": sinal}, open(f"{SAIDA}/templo.json", "w"))
    bpy.ops.export_scene.gltf(filepath=f"{SAIDA}/templo.glb", export_format="GLB", export_yup=True, export_tangents=False, export_animations=False, export_image_format="JPEG", export_jpeg_quality=88); print("templo", round(os.path.getsize(f"{SAIDA}/templo.glb") / 1e6, 1), "MB; objetos", len(bpy.data.objects), "triângulos", sum(len(q.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for q in o.data.polygons))


if __name__ == "__main__": monta()
