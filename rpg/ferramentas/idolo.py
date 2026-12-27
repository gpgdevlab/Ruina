"""O Ídolo: o que os fiéis de Karvan montaram para ter um VULKAR que se pudesse ver. Grava assets/idolo.glb.

Usa o mesmo esqueleto do herói, então os mesmos movimentos servem. Só peças rígidas: cada uma pertence a um osso.
"""
import os, pickle, sys, bpy
import cena, movimentos
from heroi import armacao, TMP, SAIDA, SOLA, normais
from roupa import *
import templo
from templo import superficie, pinta, Image, SUP, TMP as TT
from PIL import ImageDraw, ImageFilter
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

SUP["latao"] = ("metal_plate_02", (.46, .24, .075), .62, 1.25); SUP["aco"] = ("metal_plate_02", (.25, .22, .25), .5, 1.15)
SUP["casco"] = ("rusty_painted_metal", (.40, .065, .035), .42, 1.45)

MOVS = {"parado": ("idle-subtle", 0, None), "andar": ("walk", 0, None), "pesado": ("two-handed-overhead-slam", 0, None), "giro": ("two-handed-horizontal-swing", 0, None), "apanha": ("hit-chest", 0, None), "derruba": ("hit-knockback", 0, None), "morre": ("death-a", 0, None), "ajoelha": ("death-a", 1.45, 2.75)}


def giro(c, perfil, eixo, mat, lados=20, uv=.6, nome="torno"):
    """Peça de torno: perfil [(distância ao longo do eixo, raio)]."""
    e = np.asarray(eixo, float); e /= np.linalg.norm(e); a = np.cross(e, [0, 0, 1.]) if abs(e[2]) < .9 else np.array([1., 0, 0]); a /= np.linalg.norm(a); b = np.cross(e, a); g = np.arange(lados) * 2 * np.pi / lados
    G = np.array([np.asarray(c) + e * h + r * (np.cos(g)[:, None] * a + np.sin(g)[:, None] * b) for h, r in perfil]); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(perfil), axis=0).T))]); U = np.stack(np.broadcast_arrays(np.arange(lados + 1)[None] / lados * 2 * np.pi * max(r for _, r in perfil) * uv, L[:, None] * uv), -1); v, f, u = grade(G, U, True); p = Peca(nome, v, f, u, mat)
    ce = G.mean(1).repeat(lados, 0)
    if ((normais(v, f) * (v - ce)).sum(1)).mean() < 0: p.f = [q[::-1] for q in p.f]; p.uv = p.uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)
    return p


def ruido(n, passos, semente):
    """Manchas de 0 a 1, da maior para a menor."""
    R = np.random.default_rng(semente); a = sum(np.asarray(Image.fromarray((R.random((p, p)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), float) / 255 / 2 ** i for i, p in enumerate(passos)); return (a - a.min()) / (a.max() - a.min())


def promessas(n=512):
    """Quatro tiras lado a lado, do mesmo pano das bandeiras do templo: vermelho gasto, divisa em ocre, martelo na barra."""
    a = np.zeros((n * 2, n, 3)); w = n // 4; H = n * 2; m1 = np.asarray(Image.fromarray((ruido(H, (6, 20, 70), 5) * 255).astype(np.uint8)).resize((n, H)), float) / 255; m2 = ruido(H, (40, 200), 6)[:, :n]; VERM, OCRE, CARVAO = (.42, .070, .050), (.72, .47, .18), (.13, .075, .070)
    for k, (cor, risco, topo) in enumerate(((VERM, OCRE, .12), (CARVAO, OCRE, .30), (VERM, CARVAO, .20), ((.33, .050, .042), OCRE, .42))):
        i = Image.new("L", (w * 2, H * 2), 0); d = ImageDraw.Draw(i); W, c = w * 2, w; [d.line([x, 0, x, H * 2], fill=255, width=6) for x in (18, W - 18)]
        for j in range(4 + k % 2): y = H * 2 * (topo + j * .062); d.line([(c - W * .24, y), (c, y + W * .13), (c + W * .24, y)], fill=255, width=13)
        y = H * 2 * .70; d.rectangle([c - W * .27, y, c + W * .27, y + W * .20], fill=255); d.rectangle([c - W * .045, y, c + W * .045, y + W * .62], fill=255)
        t = np.asarray(i.resize((w, H), Image.LANCZOS), float)[..., None] / 255; z = slice(k * w, (k + 1) * w); t = t * np.clip(1.5 * m1[:, z] - .15, .15, .95)[..., None]; a[:, z] = np.array(cor) * (1 - t) + np.array(risco) * t; u = abs(np.linspace(-1, 1, w)); a[:, z] *= (1 - .45 * np.clip((u - .84) / .16, 0, 1))[None, :, None]
    a *= (.62 + .62 * m1)[..., None] * (.86 + .28 * m2)[..., None]; a *= (1 - .75 * np.clip((np.linspace(0, 1, H)[:, None] + .25 * (m1 - .5) - .76) / .22, 0, 1))[..., None]; return Image.fromarray((np.clip(pinta(a, 3, 1.1, 1.05), 0, 1) * 255).astype(np.uint8))


def material(n):
    if n != "promessa": return superficie(n)
    M = bpy.data.materials.new(n); M.use_nodes = True; t = M.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .95; promessas().save(f"{TT}/promessa.jpg", quality=90); x = t.nodes.new("ShaderNodeTexImage"); x.image = bpy.data.images.load(f"{TT}/promessa.jpg"); t.links.new(x.outputs[0], b.inputs["Base Color"]); return M


# ---- o rosto: chapa batida e rebitada, como o resto dele. Nada é desenhado: olho e boca são o vão por onde se vê a fornalha
LX, LY = .106, .160
def face(x, y):
    """Quanto o rosto avança em cada ponto; x e y de -1 a 1."""
    u = abs(x); g = lambda a, c, l: np.exp(-((a - c) / l) ** 2); return .112 + .050 * np.sqrt(max(0, 1 - .85 * min(1, x * x))) - .024 * y * y + .012 * max(0, 1 - u / .55) + .010 * g(y, -.14, .20) * g(u, .58, .20)
def ponto(h, x, y, z=0.): return h + [LX * x * np.sqrt(max(0, 1 - .55 * y * y * (y < 0) - .22 * y * y * (y > 0))), .055 + LY * y, face(x, y) + z]


def chapa(h, borda, z, mat, esp=.009, relevo=lambda x, y: 0., passo=.075, chanfro=.0028):
    """Recorta uma chapa pelo contorno e molda no rosto."""
    B = np.asarray(borda, float); P = np.concatenate([a + (b - a) * np.linspace(0, 1, max(1, int(np.ceil(np.linalg.norm(b - a) / passo))) + 1)[:-1, None] for a, b in zip(B, np.roll(B, -1, 0))]); n = len(P); A, C = P, np.roll(P, -1, 0)
    def dentro(q): t = (A[:, 1] > q[1]) != (C[:, 1] > q[1]); return (t & (q[0] < (C[:, 0] - A[:, 0]) * (q[1] - A[:, 1]) / np.where(C[:, 1] == A[:, 1], 1, C[:, 1] - A[:, 1]) + A[:, 0])).sum() % 2 == 1
    longe = lambda q: np.linalg.norm(P - q, axis=1).min() > passo * .55; m = [np.array([x, y]) for x in np.arange(B[:, 0].min(), B[:, 0].max(), passo) for y in np.arange(B[:, 1].min(), B[:, 1].max(), passo)]; m = [q for q in m if dentro(q) and longe(q)]
    v, _, f, *_ = delaunay_2d_cdt([Vector(q) for q in np.concatenate([P, m]).tolist()] if m else [Vector(q) for q in P.tolist()], [(i, (i + 1) % n) for i in range(n)], [], 0, 1e-6); v = np.array([list(q) for q in v]); f = [q for q in f if dentro(v[q].mean(0))]
    V = np.array([ponto(h, x, y, z + relevo(x, y)) for x, y in v]); p = Peca("chapa", V, f, np.concatenate([v[q] * [LX, LY] * 3 for q in f]), mat)
    if normais(V, p.f)[:, 2].mean() < 0: p.f = [q[::-1] for q in p.f]; p.uv = p.uv.reshape(-1, 3, 2)[:, ::-1].reshape(-1, 2)
    return espessura(p, esp, chanfro=chanfro)


def rosto(poe, h, qual):
    """Cada imagem foi montada por gente diferente: a primeira saiu severa, a segunda saiu triste."""
    ps = []; po = lambda p: ps.append(poe(p, head=1)); esp = lambda q: [(-x, y) for x, y in q[::-1]]; g = lambda a, c, l: np.exp(-((a - c) / l) ** 2)
    baixo, cima = (((.99, .36), (.62, .33), (.24, .13), (.125, .03)), ((.99, .27), (.64, .13), (.27, -.03), (.215, -.10))) if qual == 0 else (((.99, .12), (.64, .22), (.27, .37), (.130, .33)), ((.99, .02), (.64, .05), (.30, .17), (.215, .13)))
    # testa e nasal numa chapa só, dobrada em cima do olho
    meia = [(.52, 1.02), (.86, .82), (.99, .60), *baixo, (.135, -.10), (.185, -.26)]; sob = lambda x, y: .013 * g(y, np.interp(abs(x), [q[0] for q in baixo[::-1]], [q[1] for q in baixo[::-1]]) + .05, .11) * (abs(x) > .10) + .028 * np.clip((.40 - y) / .60, 0, 1) * g(x, 0, .13) + .011 * max(0, 1 - abs(x) / .16) * np.clip((y - .1) / .5, 0, 1)
    po(chapa(h, [*meia, (0, -.335), *esp(meia)], .010, "latao", relevo=sob))
    fundo = [(.235, -.28), (.06, -.385), (.05, -.43), (.37, -.45), (.33, -.80), (.42, -1.0), (.70, -.90), (.92, -.55), (1.0, -.20)]
    if qual == 0: lados = [[*cima, *fundo]]
    else:   # a emenda abriu embaixo do olho, e por ali desce o fogo: é o choro dela
        lados = [[cima[1], *cima[2:], *fundo[:6], (.52, -.97), (.555, -.60), (.575, -.25)], [cima[0], (.70, .045), (.635, -.25), (.615, -.60), (.585, -.95), *fundo[6:]]]
    for l in lados: po(chapa(h, l, .002, "aco")); po(chapa(h, esp(l), .002, "aco"))
    po(chapa(h, [(.40, -.80), (.33, -1.06), (-.33, -1.06), (-.40, -.80)], .011, "latao"))
    # grelha da boca: em pé na severa, deitada na triste
    if qual == 0:
        for x in np.linspace(-.27, .27, 6): po(tubo(np.array([ponto(h, x, y, .004) for y in np.linspace(-.40, -.84, 5)]), .0050, "ferro", 6))
    else:
        for y in (-.53, -.62, -.71): po(tubo(np.array([ponto(h, x, y - .05 * x * x * 4, .004) for x in np.linspace(-.38, .38, 7)]), .0058, "ferro", 6))
    # atrás: o fogo onde há vão, ferro no resto
    po(chapa(h, [(.80, -.95), (.80, .9), (-.80, .9), (-.80, -.95)], -.026, "ferro", .004)); quad = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for q in (quad(.12, .84, -.12, .42), quad(-.84, -.12, -.12, .42), quad(-.37, .37, -.82, -.43), *([quad(.50, .70, -.97, -.10), quad(-.70, -.50, -.97, -.10)] if qual else [])): po(chapa(h, q, -.014, "brasa", .003, chanfro=0))
    for x, y in ((.80, .74), (.50, .88), (.90, .47), (.28, .50), (.90, -.10), (.86, -.45), (.60, -.82), (.30, -.92)):
        for s in (-1, 1): z = .019 + sob(s * x, y) if y > .4 else .021 if x == .30 else .011; po(rebite(lambda p, **o: p, ponto(h, s * x, y, z), [s * x * .8, y * .3, 1], .0062))
    for p in ps: p.grupo = f"rosto{qual}_"


def sombra(ps, raios=28, longe=.30):
    """Quanto de céu cada ponto enxerga: nos cantos a fuligem junta, e isso vai gravado na cor do vértice."""
    ce = [p for p in ps if getattr(p, "grupo", "rosto0_") == "rosto0_"]; ini = np.cumsum([0] + [len(p.v) for p in ce]); V = np.concatenate([p.v for p in ce]); F = [[int(i + b) for i in q] for p, b in zip(ce, ini) for q in p.f]; arv = BVHTree.FromPolygons([Vector(v) for v in V.tolist()], F); R = np.random.default_rng(1); fora = []
    k = np.arange(raios) + .5; ph = np.arccos(1 - 2 * k / raios); th = np.pi * (1 + 5 ** .5) * k; E = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1)
    for p in ps:
        N = normais(p.v, p.f); c = np.ones((len(p.v), 4))
        if p.mat not in ("brasa", "vela"):
            for i, (v, n) in enumerate(zip(p.v, N)):
                d = E + n * 1.02; d /= np.linalg.norm(d, axis=1)[:, None]; o = Vector((v + n * .005).tolist()); oc = 0.
                for q in d: h = arv.ray_cast(o, Vector(q.tolist()), longe); oc += (1 - h[3] / longe) ** .6 if h[3] is not None else 0
                oc /= raios; k_ = np.clip(1 - 1.25 * oc, .12, 1); pe = np.clip((.42 - v[1]) / .40, 0, 1); c[i, :3] = (k_ ** np.array([1.0, 1.12, 1.18])) * (1 - pe * np.array([.22, .40, .50])) * (.90 + .10 * np.sin(v @ [31, 17, 23]) * np.sin(v @ [-13, 29, 11]))
        fora.append(c)
    return fora


def rebite(poe, p, n, r, **o): n = np.asarray(n, float); return poe(giro(p, [(-r * .4, r), (r * .25, r * .86), (r * .62, r * .45), (r * .72, r * .05)], n / np.linalg.norm(n), "bronze", 7), **o)


TIRAS = 11


def monta():
    D = pickle.load(open(f"{TMP}/roupa.pkl", "rb")); J = {n: j[2] for n, j in D["J"].items()}; D["nomes"] = [*D["nomes"], *(f"tira_{k}" for k in range(TIRAS))]; ps = []; R = np.random.default_rng(4)
    def poe(p, **o): ps.append(fixa(p, D, **o)); return p
    X, Y, Z = np.eye(3); s1, s2, s3, nk, hd = (J[k] for k in ("spine_01", "spine_02", "spine_03", "neck_01", "head"))
    # ---- tronco: caldeira com a brasa aparecendo pela grelha
    c = s3 * [0, 1, 0] + [0, .02, .01]; poe(giro(c, [(-.20, .02), (-.20, .175), (-.17, .215), (.0, .245), (.16, .255), (.24, .215), (.29, .12), (.30, .02)], Y, "casco", 24), spine_03=1)
    for h, r in ((-.17, .222), (-.02, .250), (.16, .262)): a = np.arange(32) * 2 * np.pi / 32; poe(tubo(np.stack([r * np.cos(a), np.full(32, c[1] + h), c[2] + r * np.sin(a)], 1), .013, "ferro", 6, fechado=True), spine_03=1); [rebite(poe, [(r + .010) * np.cos(b), c[1] + h, c[2] + (r + .010) * np.sin(b)], [np.cos(b), 0, np.sin(b)], .011, spine_03=1) for b in a[::2]]
    # escorridos de cera do peito: as velas dos ombros pingam aqui
    for b, l in ((.55, .16), (.80, .10), (1.95, .07), (2.35, .19), (2.65, .11)): T = np.linspace(0, 1, 6); rr = np.interp(.235 - l * T, [-.17, 0, .16, .24], [.215, .245, .255, .215]); poe(tubo(np.stack([rr * np.cos(b), c[1] + .235 - l * T, c[2] + rr * np.sin(b)], 1), np.array([.016, .012, .008, .007, .009, .003]), "cera", 6), spine_03=1)
    poe(caixa(c + [0, .03, .215], (.24, .22, .10), X, Y, "ferro", .015), spine_03=1); poe(caixa(c + [0, .03, .262], (.19, .17, .02), X, Y, "brasa", .004), spine_03=1)
    for k in np.linspace(-.08, .08, 5): poe(caixa(c + [k, .03, .278], (.014, .19, .016), X, Y, "ferro", .003), spine_03=1)
    poe(tubo(np.array([c + [-.12, .22, -.16], c + [-.13, .42, -.20], c + [-.13, .60, -.21]]), .042, "costela", 10), spine_03=1); poe(giro(c + [-.13, .58, -.21], [(0, .05), (.05, .062), (.06, .03)], Y, "ferro", 12), spine_03=1)
    # cintura: mola de canos, quadril de viga
    for i, (p, o) in enumerate(((s1, "spine_01"), (s2, "spine_02"))): poe(giro(p * [0, 1, 0] + [0, -.02, 0], [(-.05, .10), (-.03, .135), (.03, .135), (.05, .10)], Y, "ferro", 16), **{o: 1}); poe(giro(p * [0, 1, 0] + [0, .055, 0], [(-.03, .09), (.03, .09)], Y, "bronze", 14), **{o: 1})
    q = J["pelvis"] * [0, 1, 0]; poe(caixa(q + [0, -.01, 0], (.36, .15, .24), X, Y, "costela", .03), pelvis=1); poe(caixa(q + [0, -.10, .02], (.17, .16, .20), X, Y, "ferro", .03), pelvis=1)
    # saia de promessas: tiras de pano e martelinhos amarrados. Cada tira tem um osso só dela, e quem balança é o jogo
    for k in range(TIRAS):
        a = (k / (TIRAS - 1) - .5) * 4.6; p = q + [np.sin(a) * .20, -.05, np.cos(a) * .15]; o = np.array([np.sin(a), 0, np.cos(a)]); t = np.cross(Y, o); L = .34 + .18 * R.random(); w = .046 + .020 * R.random(); n = 9; osso = f"tira_{k}"; D["J"][osso] = ("pelvis", np.stack([t, Y, o], 1), p)
        G = np.array([[p + o * (.012 + .05 * (i / n) + .012 * np.sin(i * 1.3 + k) + .006 * b * b) - Y * (L * i / n + (.022 * np.sin(b * 5 + k * 2) if i == n else 0)) + t * w * b * (1 - .10 * i / n) for b in np.linspace(-1, 1, 5)] for i in range(n + 1)]); v, f, uv = grade(G, np.stack(np.broadcast_arrays((np.linspace(.02, .98, 5)[None] + (k * 3 + k // 4) % 4) / 4, 1 - np.linspace(0, 1, n + 1)[:, None]), -1)); p_ = Peca("tira", v, f, uv, "promessa")
        if (normais(v, f) @ o).mean() < 0: p_.f = [x[::-1] for x in p_.f]
        poe(espessura(p_, .006), **{osso: 1})
        if k % 2: m = p + o * .06 - Y * (.12 + .1 * R.random()); poe(tubo(np.array([p, m]), .004, "corda", 4), **{osso: 1}); poe(tubo(np.array([m, m - Y * .13]), .009, "corda", 6), **{osso: 1}); poe(caixa(m, (.075, .030, .030), t, Y, "ferro", .005), **{osso: 1})
    # ---- cabeça: sino com um rosto de chapa rebitada por cima
    h = hd * [0, 1, 1] + [0, .03, .0]; poe(giro(nk * [0, 1, 1] + [0, .0, 0], [(-.06, .085), (.12, .07)], Y, "ferro", 14), neck_01=1)
    poe(giro(h, [(-.08, .135), (-.06, .150), (.02, .135), (.12, .122), (.20, .085), (.235, .02)], Y, "bronze", 22), head=1)
    rosto(poe, h, 0); rosto(poe, h, 1)
    # velas acesas no alto do sino, e a cera que desceu pela testa durante anos
    for k, (x, z, hh) in enumerate(((-.05, .02, .07), (.0, -.02, .11), (.055, .01, .05), (.02, .05, .035))): p = h + [x, .205, z]; poe(giro(p, [(-.03, .036), (-.012, .030), (.0, .022), (hh * .3, .0165), (hh * .85, .0150), (hh, .0165), (hh - .004, .008), (hh - .004, .001)], Y, "cera", 12), head=1); poe(tubo(np.array([p + Y * (hh + .003), p + Y * (hh + .022), p + Y * (hh + .050)]), np.array([.006, .010, .001]), "vela", 5), head=1)
    for x, l in ((-.50, .34), (-.30, .16), (.20, .24), (.46, .44), (.66, .20)): T = np.linspace(0, 1, 8); f = 1.03 - .55 * max(0, abs(x) - .5); poe(tubo(np.array([ponto(h, x + .025 * np.sin(k * 5 + x * 9), f - l * k, .021 ) for k in T]), np.array([.004, .010, .0085, .0060, .0048, .0048, .0068, .0025]), "cera", 8), head=1)
    # auréola de chapa com sete línguas de fogo
    a = np.arange(40) * 2 * np.pi / 40; ce = h + [0, .09, -.12]; poe(tubo(ce + np.stack([.30 * np.cos(a), .30 * np.sin(a), 0 * a], 1), .013, "bronze", 6, fechado=True), head=1); poe(tubo(ce + np.stack([.235 * np.cos(a), .235 * np.sin(a), 0 * a], 1), .008, "ferro", 6, fechado=True), head=1)
    for k in range(9):
        b = np.pi / 2 + (k - 4) * .40; d = np.array([np.cos(b), np.sin(b), 0]); l_ = np.cross(Z, d); T = np.linspace(0, 1, 6); L = .17 if k % 2 == 0 else .10; w = .035 * np.sin(np.clip(T * .85 + .15, 0, 1) * np.pi) ** .7; cv = ce + d * .30 + d * (T * L)[:, None] + l_ * (.025 * np.sin(T * 4))[:, None]; G = np.stack([cv - l_ * w[:, None], cv + l_ * w[:, None]]); v, f, uv = grade(G, np.stack(np.broadcast_arrays(T[None], np.array([0, .2])[:, None]), -1)); p = Peca("lingua", v, f, uv, "bronze")
        if (normais(v, f) @ Z).mean() < 0: p.f = [x[::-1] for x in p.f]
        poe(espessura(p, .008), head=1)
    # ---- braços e pernas de cano, chapa por cima
    for l, s in (("_l", 1), ("_r", -1)):
        u, e, m = J["upperarm" + l], J["lowerarm" + l], J["hand" + l]; o = {"upperarm" + l: 1}; poe(giro(J["clavicle" + l] + (u - J["clavicle" + l]) * .55, [(-.09, .06), (.10, .055)], u - J["clavicle" + l], "ferro", 12), **{"clavicle" + l: 1}); poe(giro(u, [(-.085, .02), (-.07, .06), (0, .085), (.07, .06), (.085, .02)], X, "bronze", 16), **o); poe(giro(u, [(.05, .05), (np.linalg.norm(e - u) - .04, .046)], e - u, "ferro", 12), **o)
        for k, (a_, r) in enumerate(((.0, .150), (.10, .128))):   # ombreira em duas telhas
            th = np.radians(np.linspace(-82, 82, 13)); G = np.array([np.stack([np.full(13, u[0] + s * (a_ - .06 + .16 * j)), u[1] + (r + .012 * j) * np.cos(th), u[2] + (r + .012 * j) * 1.05 * np.sin(th)], 1) for j in (0, .5, 1)]); v, f, uv = grade(G, np.stack(np.broadcast_arrays(np.linspace(0, .5, 13)[None], np.array([0, .1, .2])[:, None]), -1)); p = Peca("telha", v, f, uv, "casco" if (k + (s > 0)) % 2 else "placa")
            if (normais(v, f) @ Y).mean() < 0: p.f = [x[::-1] for x in p.f]
            poe(espessura(p, .014, chanfro=.003), **{"upperarm" + l: .6, "clavicle" + l: .4})
            for b in np.radians((-62, -30, 0, 30, 62)): n_ = np.array([0, np.cos(b), np.sin(b)]); rebite(poe, u + X * s * (a_ + .085) + n_ * (r + .024), n_, .010, **{"upperarm" + l: .6, "clavicle" + l: .4})
        poe(giro(e, [(-.055, .02), (-.045, .05), (0, .068), (.045, .05), (.055, .02)], Z, "bronze", 14), **{"lowerarm" + l: 1}); L = np.linalg.norm(m - e); poe(giro(e, [(.03, .055), (.10, .082), (L - .06, .070), (L - .03, .05)], m - e, "costela", 14), **{"lowerarm" + l: 1})
        for t_ in (.32, .75): a = np.arange(20) * 2 * np.pi / 20; q_ = e + (m - e) * t_; poe(tubo(np.stack([np.full(20, q_[0]), q_[1] + .084 * np.cos(a), q_[2] + .084 * np.sin(a)], 1), .009, "bronze", 5, fechado=True), **{"lowerarm" + l: 1})
        poe(caixa(m + [s * .055, -.005, .005], (.105, .055, .105), X, Y, "ferro", .014), **{"hand" + l: 1})
        for d in ("index", "middle", "ring", "pinky", "thumb"):
            for i in (1, 2, 3): a = J[f"{d}_0{i}{l}"]; b = J.get(f"{d}_0{i+1}{l}", a + (a - J[f"{d}_0{i-1}{l}"]) * .8 if i == 3 else a); poe(tubo(np.array([a, b]), .0145, "ferro", 6), **{f"{d}_0{i}{l}": 1})
        t0, k0, f0 = J["thigh" + l], J["calf" + l], J["foot" + l]; o = {"thigh" + l: 1}; L = np.linalg.norm(k0 - t0); poe(giro(t0, [(-.07, .03), (-.05, .08), (.05, .10), (L * .55, .082), (L - .06, .062)], k0 - t0, "ferro", 14), **o); poe(caixa((t0 + k0) / 2 + [0, .02, .085], (.15, .27, .03), X, Y, "casco" if s > 0 else "placa", .008), **o)
        poe(giro(k0, [(-.06, .02), (-.05, .06), (0, .078), (.05, .06), (.06, .02)], X, "bronze", 14), **{"calf" + l: 1}); o = {"calf" + l: 1}; L = np.linalg.norm(f0 - k0); poe(giro(k0, [(.03, .06), (.12, .088), (L * .6, .075), (L - .02, .055)], f0 - k0, "costela", 14), **o); poe(caixa(k0 + (f0 - k0) * .45 + [0, 0, .082], (.14, .30, .03), X, Y, "placa", .008), **o); poe(caixa(k0 + [0, .0, .085], (.13, .13, .04), X, Y, "bronze", .02), **o)
        b0 = J["ball" + l]; poe(caixa(np.array([f0[0], .058, f0[2] + .02]), (.13, .10, .20), X, Y, "ferro", .02), **{"foot" + l: 1}); poe(caixa(np.array([b0[0], .035, b0[2] + .035]), (.15, .075, .14), X, Y, "costela", .02), **{"ball" + l: 1})
    # velas derretidas nos ombros: já faz tempo que rezam para ele
    for s in (-1, 1):
        for k in range(5):
            a = J["clavicle_l" if s > 0 else "clavicle_r"]; p = np.array([s * (.10 + .025 * k + .01 * R.random()), c[1] + .235 - .02 * k + .01, c[2] - .07 + .13 * R.random()]); hh = .04 + .09 * R.random(); poe(giro(p, [(-.03, .036), (.0, .028), (hh * .4, .020), (hh, .017), (hh, .001)], Y, "cera", 8), spine_03=1); poe(tubo(np.array([p + Y * (hh + .004), p + Y * (hh + .026), p + Y * (hh + .058)]), np.array([.007, .011, .001]), "vela", 5), spine_03=1)
    # ---- martelo: bloco de motor na ponta de um eixo
    m, w = J["middle_01_r"], J["hand_r"]; o = np.array([m[0] + .006, m[1] - .030, (m[2] + w[2]) / 2]); F = -X; pt = lambda a, b=0, c_=0: o + Z * a + F * b + np.cross(Z, F) * c_
    poe(tubo(np.array([pt(a) for a in np.linspace(-.32, .92, 12)]), .021, "costela", 10), hand_r=1)
    for a in (-.30, .0, .10, .74): poe(giro(pt(a), [(-.018, .022), (-.012, .031), (.012, .031), (.018, .022)], Z, "bronze", 12), hand_r=1)
    poe(caixa(pt(.90), (.34, .20, .20), F, Z, "ferro", .022, seg=2), hand_r=1)
    for b in (-.185, .185): poe(caixa(pt(.90, b), (.055, .225, .225), F, Z, "bronze", .02), hand_r=1)
    for b in (-.07, .0, .07): poe(caixa(pt(.90, b), (.022, .215, .215), F, Z, "costela", .004), hand_r=1)
    poe(caixa(pt(1.02), (.09, .05, .09), F, Z, "brasa", .01), hand_r=1)
    return D, ps


if __name__ == "__main__":
    os.makedirs(templo.TMP, exist_ok=True); D, ps = monta(); cena.limpa(); arm = armacao(D, pano=False); CO = {id(p): c for p, c in zip(ps, sombra(ps))}; por = {}; [por.setdefault((getattr(p, "grupo", ""), p.mat), []).append(p) for p in ps]; MT = {}
    for (gr, m), qs in por.items():
        ini = np.cumsum([0] + [len(p.v) for p in qs]); o = cena.malha(gr + m, np.concatenate([p.v for p in qs]) + [0, SOLA, 0], [[i + b for i in q] for p, b in zip(qs, ini) for q in p.f], np.concatenate([p.uv for p in qs])); MT[m] = MT.get(m) or material(m); o.data.materials.append(MT[m]); C = np.concatenate([CO[id(p)] for p in qs]); at = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", C.astype(np.float32).ravel()); o.data.color_attributes.active_color = at; o.data.set_sharp_from_angle(angle=.7); W = np.concatenate([p.W for p in qs])
        for k in np.nonzero(W.any(0))[0]:
            g = o.vertex_groups.new(name=D["nomes"][k]); [g.add([int(i)], float(W[i, k]), "REPLACE") for i in np.nonzero(W[:, k])[0]]
        o.parent = arm; o.modifiers.new("a", "ARMATURE").object = arm
    print("triângulos", sum(len(q) - 2 for p in ps for q in p.f)); bpy.ops.export_scene.gltf(filepath=f"{TMP}/idolo_base.glb", export_format="GLB", export_animations=False, export_yup=True, export_skins=True, export_def_bones=False, export_rest_position_armature=True, export_vertex_color="ACTIVE", export_image_format="JPEG", export_jpeg_quality=88); movimentos.grava(f"{TMP}/idolo_base.glb", f"{SAIDA}/idolo.glb", MOVS)
