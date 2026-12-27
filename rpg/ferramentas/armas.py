"""As armas. Grava assets/armas.glb: cada nó já está no espaço do osso da mão, é só pendurar.

Todas saem de `forma(o, X, F)`: o = meio do punho, X = para onde a arma aponta, F = para onde vai o fio.
`coisas.py` usa as mesmas formas para as que estão largadas no templo.
"""
import os, sys, pickle, numpy as np, bpy
import cena
from roupa import *
from idolo import giro


def eixos(o, X, F): X, F = np.asarray(X, float), np.asarray(F, float); T = np.cross(X, F); return X, F, T, lambda s, w=0, t=0: np.asarray(o, float) + X * s + F * w + T * t


def chapa(pt, T, s, costa, fio, es, onde_fio, face, borda):
    """Lâmina de chapa: as duas faces, o fio desbastado e as costas."""
    ps = []; cor = costa + (fio - costa) * onde_fio
    def faixa(w0, t0, w1, t1, mat, vira):
        G = np.stack([np.array([pt(s[i], w0[i], t0) for i in range(len(s))]), np.array([pt(s[i], w1[i], t1) for i in range(len(s))])]); U = np.stack([np.stack([s * 1.3, w0 * 1.3], 1), np.stack([s * 1.3, w1 * 1.3], 1)]); v, f, uv = grade(G, U); q = Peca("lamina", v, f, uv, mat)
        if vira: avesso(q)
        ps.append(q)
    for sg in (1, -1): faixa(costa, sg * es, cor, sg * es, face, sg > 0); faixa(cor, sg * es, fio, sg * .0004, borda, sg > 0)
    faixa(costa, -es, costa, es, borda, False); n = normais(ps[0].v, ps[0].f)
    if n.mean(0) @ T < 0: [avesso(q) for q in ps]
    return ps


def avesso(q): q.f = [x[::-1] for x in q.f]; q.uv = q.uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)


def cabo(pt, a, b, r, mat="couro_escuro", n=24): return tubo(np.array([pt(x) for x in np.linspace(a, b, n)]), r + .0016 * (np.arange(n) % 2), mat, 10)


def facao(o, X, F):
    """Chapa de casco de nave cortada, com o fio aberto na esmerilhadeira."""
    X, F, T, pt = eixos(o, X, F); s = np.r_[np.linspace(.085, .62, 14), np.linspace(.66, .93, 16)]; u = (s - s[0]) / (s[-1] - s[0]); k = np.ones(3) / 3
    costa = np.interp(u, [0, .70, .86, 1], [-.034, -.040, -.038, .060]); fio = np.interp(u, [0, .06, .15, .78, .92, 1], [.026, .034, .050, .098, .098, .066]); fio[1:-1] = np.convolve(fio, k, "valid"); costa[1:-1] = np.convolve(costa, k, "valid"); ps = chapa(pt, T, s, costa, fio, .0055, .66, "casco", "aco")
    # solda, rebites e a chapa dobrada que protege a mão
    ps += [caixa(pt(.088, .002), (.022, .078, .022), X, F, "latao", .005), caixa(pt(.12, -.002), (.050, .048, .016), X, F, "couro_escuro", .003)]
    for a, b in ((.108, .010), (.108, -.014), (.134, .010), (.134, -.014), (.55, -.018), (.60, -.018), (.65, -.018)): ps.append(caixa(pt(a, b), (.010, .010, .021 if a < .2 else .0145), X, F, "latao", .0025))
    ps += [cabo(pt, -.085, .080, .0135), caixa(pt(-.095, .002), (.028, .042, .030), X, F, "latao", .007)]
    return ps + [tubo(np.array([pt(-.105 - .02 * a, .004 + .05 * a, .004 - .10 * a) for a in np.linspace(0, 1, 6)]), np.linspace(.007, .012, 6), "lenco", 6)]


def martelo(o, X, F):
    """Martelo de forja de duas mãos. A cabeça é a peça que os fiéis põem em todo altar, só que esta trabalhou de verdade."""
    X, F, T, pt = eixos(o, X, F); c = .60; ps = [tubo(np.array([pt(x) for x in np.linspace(-.34, c + .02, 14)]), .0165 + .002 * np.cos(np.linspace(0, 6, 14)), "cabo", 10), cabo(pt, -.09, .10, .0195), cabo(pt, -.32, -.16, .0190), giro(pt(-.345), [(-.022, .002), (-.020, .020), (.004, .026), (.016, .020)], X, "latao", 12)]
    # o miolo, as duas faces de bater e as cintas que seguram tudo
    ps += [caixa(pt(c), (.150, .200, .135), X, F, "casco", .016), caixa(pt(c, .148), (.172, .100, .156), X, F, "aco", .020), caixa(pt(c, .205), (.140, .022, .126), X, F, "aco", .010)]
    ps += [caixa(pt(c, -.125), (.140, .060, .118), X, F, "casco", .014), caixa(pt(c, -.178), (.070, .070, .110), X, F, "aco", .016)]
    ps += [caixa(pt(c, w), (.182, .022, .166), X, F, "latao", .005) for w in (.090, -.086)] + [caixa(pt(c + .092), (.030, .060, .060), X, F, "latao", .008), caixa(pt(c - .088), (.040, .052, .052), X, F, "latao", .008)]
    # a chama gravada dos dois lados, em latão: três línguas, a do meio maior
    for sg in (1, -1):
        for w, h, l in ((0, .085, .016), (-.026, .052, .012), (.026, .056, .012)): ps.append(tubo(np.array([pt(c - .052 + h * a, w + .010 * np.sin(a * 5 + w * 40) * a, sg * .0665) for a in np.linspace(0, 1, 7)]), l * np.array([.55, .85, 1, .85, .6, .35, .08]) * .75, "latao", 6))
        for w in (-.066, .066): ps += [caixa(pt(c + a, w, sg * .066), (.013, .013, .012), X, F, "latao", .003) for a in (-.05, .05)]
    return ps + [tubo(np.array([pt(-.13 - .03 * a, .018 + .02 * np.sin(a * 3), .02 + .13 * a) for a in np.linspace(0, 1, 7)]), np.linspace(.006, .012, 7), "fita", 6)]


def lamina(o, X, F):
    """Lâmina curta, com uma canaleta funda no meio: o que se despeja nela fica."""
    X, F, T, pt = eixos(o, X, F); s = np.linspace(.060, .455, 22); u = (s - s[0]) / (s[-1] - s[0]); cur = .030 * u ** 2
    costa = cur + np.interp(u, [0, .55, .85, 1], [-.021, -.026, -.016, .012]); fio = cur + np.interp(u, [0, .10, .30, .75, 1], [.018, .022, .034, .030, .014]); ps = chapa(pt, T, s, costa, fio, .0045, .58, "casco", "aco")
    for sg in (1, -1): ps.append(tubo(np.array([pt(.085 + .27 * a, .030 * (.05 + .68 * a) ** 2 - .006, sg * .0040) for a in np.linspace(0, 1, 9)]), np.array([.2, .8, 1, 1, 1, 1, 1, .8, .1]) * .0042, "latao", 6))
    ps += [caixa(pt(.058, .002), (.014, .070, .024), X, F, "latao", .005), cabo(pt, -.062, .055, .0125, n=18), giro(pt(-.072), [(-.012, .002), (-.010, .012), (.004, .017), (.014, .013)], X, "latao", 10)]
    return ps + [tubo(np.array([pt(-.080 - .02 * a, .002 + .03 * a, .07 * a) for a in np.linspace(0, 1, 6)]), np.linspace(.005, .009, 6), "lenco", 6)]


def punho(D, l):
    """Punho fechado: no meio da palma, com a arma saindo do lado do polegar e o fio para a frente dos nós dos dedos."""
    m, h = D["J"][f"middle_01_{l}"][2], D["J"][f"hand_{l}"][2]; x = 1 if l == "r" else -1
    return np.array([m[0] + .006 * x, m[1] - .030, (m[2] + h[2]) / 2]), np.array([0, 0, 1.]), np.array([-1. * x, 0, 0])


def no_osso(D, l, ps):
    _, R, t = D["J"][f"hand_{l}"]
    for p in ps: p.v = (p.v - t) @ R
    return ps


if __name__ == "__main__":
    import heroi; from coisas import objeto
    D = pickle.load(open(f"{heroi.TMP}/roupa.pkl", "rb")); cena.limpa(); feitas = []
    for nome, f, l, pe, ponta in (("facao", facao, "r", .26, .93), ("martelo", martelo, "r", .46, .72), ("lamina_d", lamina, "r", .08, .455), ("lamina_e", lamina, "l", .08, .455)):
        o, X, F = punho(D, l); feitas.append(objeto(nome, no_osso(D, l, f(o, X, F)))); _, R, t = D["J"][f"hand_{l}"]; w = {"facao": .055, "martelo": .10}.get(nome, .012)
        print(nome, "pe", ((o + X * pe + F * w - t) @ R).round(3).tolist(), "ponta", ((o + X * ponta + F * w - t) @ R).round(3).tolist())
    bpy.ops.export_scene.gltf(filepath=f"{heroi.SAIDA}/armas.glb", export_format="GLB", export_yup=True, export_animations=False, export_image_format="JPEG", export_jpeg_quality=85); print("armas", round(os.path.getsize(f"{heroi.SAIDA}/armas.glb") / 1e6, 2), "MB")
