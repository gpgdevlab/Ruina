"""O Ídolo: o que os fiéis de Karvan montaram para ter um VULKAR que se pudesse ver. Grava assets/idolo.glb.

Usa o mesmo esqueleto do herói, então os mesmos movimentos servem. Só peças rígidas: cada uma pertence a um osso.
"""
import os, pickle, sys, bpy
import cena, movimentos
from heroi import armacao, TMP, SAIDA, SOLA, normais
from roupa import *
import templo
from templo import superficie

MOVS = {"parado": ("idle-subtle", 0, None), "andar": ("walk", 0, None), "pesado": ("two-handed-overhead-slam", 0, None), "giro": ("two-handed-horizontal-swing", 0, None), "apanha": ("hit-chest", 0, None), "derruba": ("hit-knockback", 0, None), "morre": ("death-a", 0, None), "ajoelha": ("death-a", 1.45, 2.75)}


def giro(c, perfil, eixo, mat, lados=20, uv=.6, nome="torno"):
    """Peça de torno: perfil [(distância ao longo do eixo, raio)]."""
    e = np.asarray(eixo, float); e /= np.linalg.norm(e); a = np.cross(e, [0, 0, 1.]) if abs(e[2]) < .9 else np.array([1., 0, 0]); a /= np.linalg.norm(a); b = np.cross(e, a); g = np.arange(lados) * 2 * np.pi / lados
    G = np.array([np.asarray(c) + e * h + r * (np.cos(g)[:, None] * a + np.sin(g)[:, None] * b) for h, r in perfil]); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(perfil), axis=0).T))]); U = np.stack(np.broadcast_arrays(np.arange(lados + 1)[None] / lados * 2 * np.pi * max(r for _, r in perfil) * uv, L[:, None] * uv), -1); v, f, u = grade(G, U, True); p = Peca(nome, v, f, u, mat)
    ce = G.mean(1).repeat(lados, 0)
    if ((normais(v, f) * (v - ce)).sum(1)).mean() < 0: p.f = [q[::-1] for q in p.f]; p.uv = p.uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)
    return p


def monta():
    D = pickle.load(open(f"{TMP}/roupa.pkl", "rb")); J = {n: j[2] for n, j in D["J"].items()}; ps = []; R = np.random.default_rng(4)
    def poe(p, **o): ps.append(fixa(p, D, **o)); return p
    X, Y, Z = np.eye(3); s1, s2, s3, nk, hd = (J[k] for k in ("spine_01", "spine_02", "spine_03", "neck_01", "head"))
    # ---- tronco: caldeira com a brasa aparecendo pela grelha
    c = s3 * [0, 1, 0] + [0, .02, .01]; poe(giro(c, [(-.20, .02), (-.20, .175), (-.17, .215), (.0, .245), (.16, .255), (.24, .215), (.29, .12), (.30, .02)], Y, "pintado", 24), spine_03=1)
    for h, r in ((-.17, .222), (-.02, .250), (.16, .262)): a = np.arange(32) * 2 * np.pi / 32; poe(tubo(np.stack([r * np.cos(a), np.full(32, c[1] + h), c[2] + r * np.sin(a)], 1), .013, "ferro", 6, fechado=True), spine_03=1)
    poe(caixa(c + [0, .03, .215], (.24, .22, .10), X, Y, "ferro", .015), spine_03=1); poe(caixa(c + [0, .03, .262], (.19, .17, .02), X, Y, "brasa", .004), spine_03=1)
    for k in np.linspace(-.08, .08, 5): poe(caixa(c + [k, .03, .278], (.014, .19, .016), X, Y, "ferro", .003), spine_03=1)
    poe(tubo(np.array([c + [-.12, .22, -.16], c + [-.13, .42, -.20], c + [-.13, .60, -.21]]), .042, "costela", 10), spine_03=1); poe(giro(c + [-.13, .58, -.21], [(0, .05), (.05, .062), (.06, .03)], Y, "ferro", 12), spine_03=1)
    # cintura: mola de canos, quadril de viga
    for i, (p, o) in enumerate(((s1, "spine_01"), (s2, "spine_02"))): poe(giro(p * [0, 1, 0] + [0, -.02, 0], [(-.05, .10), (-.03, .135), (.03, .135), (.05, .10)], Y, "ferro", 16), **{o: 1}); poe(giro(p * [0, 1, 0] + [0, .055, 0], [(-.03, .09), (.03, .09)], Y, "bronze", 14), **{o: 1})
    q = J["pelvis"] * [0, 1, 0]; poe(caixa(q + [0, -.01, 0], (.36, .15, .24), X, Y, "costela", .03), pelvis=1); poe(caixa(q + [0, -.10, .02], (.17, .16, .20), X, Y, "ferro", .03), pelvis=1)
    # saia de promessas: tiras de pano e martelinhos amarrados
    for k in range(11):
        a = (k / 10 - .5) * 4.6; p = q + [np.sin(a) * .20, -.05, np.cos(a) * .15]; o = np.array([np.sin(a), 0, np.cos(a)]); t = np.cross(Y, o); L = .34 + .16 * R.random(); w = .040 + .02 * R.random(); n = 7; G = np.array([[p + o * (.012 + .05 * (i / n) + .012 * np.sin(i * 1.3 + k)) - Y * L * i / n + t * w * b for b in (-1, 0, 1)] for i in range(n + 1)]); v, f, uv = grade(G, np.stack(np.broadcast_arrays(np.array([0, .5, 1])[None], np.linspace(0, 1, n + 1)[:, None]), -1)); p_ = Peca("tira", v, f, uv, "pano")
        if (normais(v, f) @ o).mean() < 0: p_.f = [x[::-1] for x in p_.f]
        poe(espessura(p_, .006), pelvis=.6, **{"thigh_l" if np.sin(a) > 0 else "thigh_r": .4})
        if k % 2: m = p + o * .06 - Y * (.12 + .1 * R.random()); poe(tubo(np.array([p, m]), .004, "corda", 4), pelvis=1); poe(tubo(np.array([m, m - Y * .13]), .009, "corda", 6), pelvis=1); poe(caixa(m, (.075, .030, .030), t, Y, "ferro", .005), pelvis=1)
    # ---- cabeça: sino com um rosto liso batido na chapa; cada um pinta do jeito que imagina
    h = hd * [0, 1, 1] + [0, .03, .0]; poe(giro(nk * [0, 1, 1] + [0, .0, 0], [(-.06, .085), (.12, .07)], Y, "ferro", 14), neck_01=1)
    poe(giro(h, [(-.08, .135), (-.06, .150), (.02, .135), (.12, .122), (.20, .085), (.235, .02)], Y, "bronze", 22), head=1)
    t = np.linspace(-1, 1, 9); G = np.array([[h + [.098 * x * np.sqrt(max(0, 1 - .55 * y ** 2 * (y < 0) - .25 * y ** 2 * (y > 0))), .055 + .155 * y, .118 + .045 * np.sqrt(1 - .8 * x * x) - .02 * y * y + .012 * np.exp(-(x / .16) ** 2) * (abs(y) < .55)] for x in t] for y in t]); v, f, uv = grade(G, np.stack(np.meshgrid(t, t), -1) * .1); m = Peca("mascara", v, f, uv, "cera")
    if (normais(v, f) @ Z).mean() < 0: m.f = [x[::-1] for x in m.f]
    poe(espessura(subdivide(m, 1), .008), head=1)
    for s in (-1, 1): poe(caixa(h + [s * .042, .075, .162], (.046, .011, .014), X + Y * .18 * s, Y, "brasa", .003), head=1)
    for y, w in ((-.045, .05),): poe(caixa(h + [0, y, .152], (w, .007, .012), X, Y, "ferro", .002), head=1)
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
            th = np.radians(np.linspace(-82, 82, 13)); G = np.array([np.stack([np.full(13, u[0] + s * (a_ - .06 + .16 * j)), u[1] + (r + .012 * j) * np.cos(th), u[2] + (r + .012 * j) * 1.05 * np.sin(th)], 1) for j in (0, .5, 1)]); v, f, uv = grade(G, np.stack(np.broadcast_arrays(np.linspace(0, .5, 13)[None], np.array([0, .1, .2])[:, None]), -1)); p = Peca("telha", v, f, uv, "pintado" if (k + (s > 0)) % 2 else "placa")
            if (normais(v, f) @ Y).mean() < 0: p.f = [x[::-1] for x in p.f]
            poe(espessura(p, .014, chanfro=.003), **{"upperarm" + l: .6, "clavicle" + l: .4})
        poe(giro(e, [(-.055, .02), (-.045, .05), (0, .068), (.045, .05), (.055, .02)], Z, "bronze", 14), **{"lowerarm" + l: 1}); L = np.linalg.norm(m - e); poe(giro(e, [(.03, .055), (.10, .082), (L - .06, .070), (L - .03, .05)], m - e, "costela", 14), **{"lowerarm" + l: 1})
        for t_ in (.32, .75): a = np.arange(20) * 2 * np.pi / 20; q_ = e + (m - e) * t_; poe(tubo(np.stack([np.full(20, q_[0]), q_[1] + .084 * np.cos(a), q_[2] + .084 * np.sin(a)], 1), .009, "bronze", 5, fechado=True), **{"lowerarm" + l: 1})
        poe(caixa(m + [s * .055, -.005, .005], (.105, .055, .105), X, Y, "ferro", .014), **{"hand" + l: 1})
        for d in ("index", "middle", "ring", "pinky", "thumb"):
            for i in (1, 2, 3): a = J[f"{d}_0{i}{l}"]; b = J.get(f"{d}_0{i+1}{l}", a + (a - J[f"{d}_0{i-1}{l}"]) * .8 if i == 3 else a); poe(tubo(np.array([a, b]), .0145, "ferro", 6), **{f"{d}_0{i}{l}": 1})
        t0, k0, f0 = J["thigh" + l], J["calf" + l], J["foot" + l]; o = {"thigh" + l: 1}; L = np.linalg.norm(k0 - t0); poe(giro(t0, [(-.07, .03), (-.05, .08), (.05, .10), (L * .55, .082), (L - .06, .062)], k0 - t0, "ferro", 14), **o); poe(caixa((t0 + k0) / 2 + [0, .02, .085], (.15, .27, .03), X, Y, "pintado" if s > 0 else "placa", .008), **o)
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
    os.makedirs(templo.TMP, exist_ok=True); D, ps = monta(); cena.limpa(); arm = armacao(D, pano=False); por = {}; [por.setdefault(p.mat, []).append(p) for p in ps]
    for m, qs in por.items():
        ini = np.cumsum([0] + [len(p.v) for p in qs]); o = cena.malha(m, np.concatenate([p.v for p in qs]) + [0, SOLA, 0], [[i + b for i in q] for p, b in zip(qs, ini) for q in p.f], np.concatenate([p.uv for p in qs])); o.data.materials.append(superficie(m)); o.data.set_sharp_from_angle(angle=.7); W = np.concatenate([p.W for p in qs])
        for k in np.nonzero(W.any(0))[0]:
            g = o.vertex_groups.new(name=D["nomes"][k]); [g.add([int(i)], float(W[i, k]), "REPLACE") for i in np.nonzero(W[:, k])[0]]
        o.parent = arm; o.modifiers.new("a", "ARMATURE").object = arm
    print("triângulos", sum(len(q) - 2 for p in ps for q in p.f)); bpy.ops.export_scene.gltf(filepath=f"{TMP}/idolo_base.glb", export_format="GLB", export_animations=False, export_yup=True, export_skins=True, export_def_bones=False, export_rest_position_armature=True, export_image_format="JPEG", export_jpeg_quality=88); movimentos.grava(f"{TMP}/idolo_base.glb", f"{SAIDA}/idolo.glb", MOVS)
