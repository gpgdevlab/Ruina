"""Objetos soltos do mundo: o que se pega, bebe, quebra e empurra. Grava assets/coisas.glb e assets/icones/*.png.

Cada objeto é um nó com o nome usado em assets/regras/coisas.json, com a origem no meio dele (é o centro da física).
"""
import os, sys, numpy as np, bpy
import cena, templo, heroi, armas
from idolo import giro
from roupa import *
from templo import modelo, superficie

SAIDA = templo.SAIDA; X, Y, Z = np.eye(3); O = np.zeros(3)
CORES = {"vidro": ((.16, .30, .20), .12, 0), "bebida": ((.55, .30, .06), .2, 0), "rolha": ((.42, .27, .15), .9, 0), "barro": ((.58, .25, .13), .75, 0), "barro_claro": ((.80, .62, .42), .8, 0), "breu": ((.035, .028, .025), .3, 0), "lata": ((.52, .54, .58), .35, 1), "fita": ((.62, .06, .05), .8, 0), "rotulo": ((.82, .74, .56), .9, 0), "osso": ((.70, .60, .42), .5, 0), "brasa": ((.16, .05, .03), .6, 0)}


def pinta_mat(n):
    if n in CORES: c, r, m = CORES[n]; return cena.mat(n, c, r, m)
    if n in heroi.PANOS or n in heroi.LISOS: return heroi.material(n)
    return superficie(n)


def objeto(nome, ps):
    """Junta as peças num objeto só, com um material por grupo."""
    o = None; por = {}; [por.setdefault(p.mat, []).append(p) for p in ps]; objs = []
    for m, qs in por.items():
        ini = np.cumsum([0] + [len(p.v) for p in qs]); o = cena.malha(m, np.concatenate([p.v for p in qs]), [[i + b for i in q] for p, b in zip(qs, ini) for q in p.f], np.concatenate([p.uv for p in qs])); o.data.materials.append(bpy.data.materials.get(m) or pinta_mat(m)); o.data.set_sharp_from_angle(angle=.7); objs.append(o)
    bpy.ops.object.select_all(action="DESELECT"); [x.select_set(True) for x in objs]; bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = nome; o.data.name = nome; return o


def anel(y, r, e, mat, n=20): a = np.arange(n) * 2 * np.pi / n; return tubo(np.stack([r * np.cos(a), np.full(n, y), r * np.sin(a)], 1), e, mat, 6, fechado=True)


def alca(p, q, fora, e, mat): p, q, fora = map(np.asarray, (p, q, fora)); t = np.linspace(0, 1, 9)[:, None]; return tubo(p * (1 - t) + q * t + fora * np.sin(t * np.pi) ** .8, e, mat, 7)


def garrafa():   # 0,30 m de altura
    return objeto("garrafa", [giro(O, [(-.15, .002), (-.15, .040), (-.142, .046), (.02, .046), (.055, .038), (.080, .019), (.125, .016), (.127, .020), (.138, .020), (.140, .012)], Y, "vidro", 18), giro(O, [(-.10, .0468), (-.02, .0468)], Y, "rotulo", 18), giro(O, [(.136, .012), (.160, .013), (.161, .001)], Y, "rolha", 10), anel(.100, .0195, .004, "fita", 12)])


def moringa():   # jarro de barro com água, 0,34 m
    return objeto("moringa", [giro(O, [(-.17, .002), (-.17, .060), (-.13, .098), (-.05, .122), (.03, .112), (.08, .070), (.11, .036), (.145, .034), (.165, .046), (.170, .040), (.150, .026)], Y, "barro", 22), anel(-.01, .121, .006, "barro_claro"), anel(.045, .104, .005, "barro_claro"), alca([.034, .13, 0], [.108, .02, 0], [.075, .03, 0], .011, "barro")])


def botija():   # óleo de lamparina, 0,30 m, boca lacrada
    return objeto("botija", [giro(O, [(-.15, .002), (-.15, .088), (-.12, .108), (.03, .112), (.08, .088), (.10, .048), (.125, .046), (.13, .052)], Y, "barro_claro", 20), giro(O, [(-.09, .1115), (.0, .1135)], Y, "breu", 20), giro(O, [(.12, .054), (.142, .050), (.148, .002)], Y, "fita", 16), anel(.118, .054, .005, "corda"), alca([.05, .11, 0], [.108, .03, 0], [.05, .03, 0], .010, "barro_claro"), alca([-.05, .11, 0], [-.108, .03, 0], [-.05, .03, 0], .010, "barro_claro")])


def marmita():   # caldo, 0,13 m
    return objeto("marmita", [giro(O, [(-.065, .002), (-.065, .066), (-.058, .072), (.030, .072)], Y, "lata", 22), giro(O, [(.026, .076), (.044, .076), (.054, .060), (.057, .002)], Y, "lata", 22), giro(O, [(.056, .004), (.066, .012), (.075, .010), (.078, .001)], Y, "ferro", 10), alca([-.073, .02, 0], [.073, .02, 0], [0, .085, 0], .0035, "ferro"), giro(O, [(-.035, .0725), (-.005, .0725)], Y, "fita", 22)])


def martelinho():   # promessa que caiu do teto
    return objeto("martelinho", [giro([0, -.02, 0], [(-.09, .009), (-.085, .011), (.10, .009)], Y, "rolha", 8), caixa([0, .085, 0], (.105, .036, .036), X, Y, "ferro", .005), caixa([.058, .085, 0], (.018, .044, .044), X, Y, "bronze", .004), anel(.045, .0125, .005, "fita", 10), tubo(np.array([[.012, .045, .004], [.030, .02, .012], [.022, -.02, .016], [.034, -.05, .012]]), .0045, "fita", 5)])


def caixote():
    os_ = [o for o in modelo("old_military_crate", .35) if o.bound_box[0][0] > -9]; o = max(os_, key=lambda o: len(o.data.polygons)); v = np.array([x.co for x in o.data.vertices]); a, b = v.min(0), v.max(0); M = cena.Matrix.Translation((-(a + b) / 2).tolist()); o.data.transform(M); k = .62 / (b - a)[0]; o.data.transform(cena.Matrix.Scale(k, 4)); [bpy.data.objects.remove(x) for x in os_ if x is not o]; o.name = "caixote"; print("caixote", ((b - a) * k).round(3)); return o


def martelo(): return objeto("martelo", armas.martelo([-.16, 0, 0], X, Z))   # a arma, largada: a mesma forma que vai na mão


def laminas(): a = .13; return objeto("laminas", [p for s in (1, -1) for p in armas.lamina([-.18, s * .014, -s * .035], [np.cos(a), 0, s * np.sin(a)], [-s * np.sin(a), 0, np.cos(a)])])


def prego():   # torto de tanto alguém tentar tirar
    t = np.linspace(0, 1, 12); p = np.stack([-.075 + .15 * t, .012 * np.sin(t * 7) * t, .022 * np.sin(t * 3.4) * t], 1); return objeto("prego", [tubo(p, np.linspace(.0070, .0015, 12), "ferro", 6), giro(p[0], [(-.004, .002), (-.003, .016), (.003, .015), (.004, .004)], X, "ferro", 9), tubo(np.array([p[0] + [.012, .010 * np.cos(a), .012 * np.sin(a)] for a in np.linspace(0, 6.28, 9)]), .003, "fita", 5), tubo(np.array([p[0] + [.012 + .02 * k, .008 + .01 * np.sin(k * 3), .012 + .05 * k] for k in np.linspace(0, 1, 7)]), .003, "fita", 5)])


def guizo():   # rachado: por isso não toca
    a = np.linspace(-1.45, 1.45, 14); return objeto("guizo", [giro(O, [(.036 * np.sin(x), .036 * np.cos(x)) for x in a], Y, "bronze", 18), anel(0, .0365, .0035, "bronze", 18), caixa([0, -.026, 0], (.052, .012, .007), X, Y, "breu", .002), alca([-.010, .036, 0], [.010, .036, 0], [0, .016, 0], .0028, "bronze"), tubo(np.array([[.012 * np.sin(k * 6), .050 + .012 * np.cos(k * 6), .006 * k] for k in np.linspace(0, 1, 10)]), .0028, "fita", 5)])


def dente():   # ainda morno na raiz
    t = np.linspace(0, 1, 12); p = np.stack([-.055 + .11 * t, .034 * np.sin(t * 1.9) - .015, 0 * t], 1); return objeto("dente", [tubo(p, .016 * (1 - t) ** .7 * np.where(t < .12, .85, 1) + .0008, "osso", 9), tubo(p[:3] + [-.004, 0, 0], .0172, "brasa", 9)])


def fita():   # nó de fita vermelha, com as duas pontas soltas
    a = np.linspace(0, 6.28, 14); ps = [tubo(np.stack([s * (.024 + .022 * np.cos(a)), .004 * np.sin(a), .014 * np.sin(a)], 1), .0050, "fita", 6) for s in (1, -1)] + [caixa([0, 0, 0], (.016, .015, .016), X, Y, "fita", .004)]
    return objeto("fita", ps + [tubo(np.array([[s * .040 * k, -.004 * k, .008 + .045 * k + .006 * np.sin(k * 5)] for k in np.linspace(0, 1, 8)]), .0048, "fita", 6) for s in (1, -1)])


if __name__ == "__main__":
    os.makedirs(templo.TMP, exist_ok=True); os.makedirs(f"{SAIDA}/icones", exist_ok=True); cena.limpa(); os_ = [f() for f in (garrafa, moringa, botija, marmita, martelinho, caixote, martelo, laminas, prego, guizo, dente, fita)]
    for o in os_: o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0)
    bpy.ops.export_scene.gltf(filepath=f"{SAIDA}/coisas.glb", export_format="GLB", export_yup=True, export_animations=False, export_image_format="JPEG", export_jpeg_quality=85); print("coisas", round(os.path.getsize(f"{SAIDA}/coisas.glb") / 1e6, 2), "MB")
    cena.estudio(); bpy.context.scene.render.film_transparent = True; bpy.context.scene.render.image_settings.color_mode = "RGBA"
    for l in [x for x in bpy.data.objects if x.type == "LIGHT"]: l.location *= .35; l.data.energy *= .10; l.data.size *= .4
    for o in os_:
        for x in os_: x.hide_render = x is not o
        o.rotation_euler = {"martelo": (1.2, -.75, 0), "laminas": (1.2, -.75, 0), "prego": (.9, -.6, 0), "dente": (.2, -.5, 0), "fita": (1.0, 0, 0)}.get(o.name, (.0, {"martelinho": .6, "garrafa": .28}.get(o.name, 0), .5)); r = max(o.dimensions); cena.foto(f"{SAIDA}/icones/{o.name}.png", (0, -r * 3.0, r * 1.0), (0, 0, 0), 78, (128, 128), 24)
