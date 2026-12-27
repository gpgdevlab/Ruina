"""Monta o herói inteiro e grava assets/heroi.glb, já com os movimentos.

    python heroi.py [parte]      partes: roupa, cabeca, junta (sem nada: tudo)
"""
import sys, os, json, struct, pickle, bpy
import cena
from heroi_roupa import *
from heroi_cabeca import *
from pincel import pinta

AQUI = os.path.dirname(os.path.abspath(__file__)); SAIDA = f"{AQUI}/../assets"
AQUI = os.path.dirname(os.path.abspath(__file__)); TMP = os.environ.get("TRABALHO", f"{AQUI}/fontes/trabalho/heroi"); PH = os.environ.get("POLYHAVEN", f"{AQUI}/fontes/ph") + "/texturas"; os.makedirs(TMP, exist_ok=True)
SOLA = .020   # a malha sobe isso para a sola encostar no chão

# material: (textura de base, cor alvo em sRGB ou None para usar a original, contraste, tamanho, rugosidade extra, metal)
PANOS = {
    "sarja": ("rough_linen", (.240, .280, .360), 1.6, 512, 1., 0), "malha": ("rough_linen", (.115, .115, .125), 1.4, 512, .95, 0), "lenco": ("rough_linen", (.090, .500, .480), 1.8, 512, 1., 0),
    "couro": ("brown_leather", (.600, .330, .165), .8, 1024, .95, 0), "couro_escuro": ("brown_leather", (.245, .155, .115), .8, 1024, .85, 0), "casco": ("blue_metal_plate", None, 1., 1024, 1., .7),
}
LISOS = {"aco": ((.60, .63, .66), .30, 1.), "latao": ((.60, .42, .17), .34, 1.), "borracha": ((.016, .015, .015), .82, 0.), "cabo": ((.20, .115, .060), .70, 0.), "fita": ((.62, .06, .05), .8, 0.), "linha": ((.68, .58, .40), .8, 0.), "pelo": ((.014, .010, .008), .65, 0.)}


def panos():
    for n, (b, alvo_, ct, tam, _, _) in PANOS.items():
        a = np.asarray(Image.open(f"{PH}/{b}_cor.jpg").convert("RGB").resize((tam, tam), Image.LANCZOS), float) / 255
        if alvo_: l = lin(a) @ [.21, .72, .07]; a = srgb(lin(alvo_)[None, None] * np.clip((l / l.mean()), .2, 4)[..., None] ** ct)
        a = pinta(a, 7 * tam // 1024 + 2, 1.15); grava(a, f"{TMP}/{n}_cor.jpg")
        # relevo pela metade: a forma manda, o detalhe só acompanha
        for s in ("nor", "arm"): q = np.asarray(Image.open(f"{PH}/{b}_{s}.jpg").convert("RGB").resize((tam, tam), Image.LANCZOS), float) / 255; q = pinta(q, 3, 1, 1); grava(q * .5 + np.array([.5, .5, 1]) * .5 if s == "nor" else q, f"{TMP}/{n}_{s}.jpg")


def material(n):
    M = bpy.data.materials.new(n); M.use_nodes = True; t = M.node_tree; b = t.nodes["Principled BSDF"]
    if n in LISOS: c, r, m = LISOS[n]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = m; return M
    def img(s, cor=False): i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(f"{TMP}/{n}_{s}"); i.image.colorspace_settings.name = "sRGB" if cor else "Non-Color"; return i
    c = img("cor.png" if n == "cabelo" else "cor.jpg", True); t.links.new(c.outputs[0], b.inputs["Base Color"])
    if n == "olho": b.inputs["Roughness"].default_value = .06; return M
    k = t.nodes.new("ShaderNodeNormalMap"); t.links.new(img("nor.jpg").outputs[0], k.inputs[1]); t.links.new(k.outputs[0], b.inputs["Normal"])
    if n == "cabelo":
        b.inputs["Roughness"].default_value = .40; g = t.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = .42; t.links.new(c.outputs[1], g.inputs[0]); t.links.new(g.outputs[0], b.inputs["Alpha"]); return M
    s = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(img("arm.jpg").outputs[0], s.inputs[0]); t.links.new(s.outputs[1], b.inputs["Roughness"]); t.links.new(s.outputs[2], b.inputs["Metallic"]); return M


def tons(p):
    """Cor por vértice: fresta escura, quina gasta. Multiplica a textura no jogo."""
    n = normais(p.v, p.f); e = vizinhos(len(p.v), p.f); g = np.bincount(e.ravel(), minlength=len(p.v)); s = np.zeros_like(p.v); np.add.at(s, e[:, 0], p.v[e[:, 1]]); np.add.at(s, e[:, 1], p.v[e[:, 0]]); L = np.linalg.norm(p.v[e[:, 0]] - p.v[e[:, 1]], axis=1).mean()
    h = ((s / np.maximum(g, 1)[:, None] - p.v) * n).sum(1) / max(L, 1e-6)
    for _ in range(2): q = np.zeros(len(h)); np.add.at(q, e[:, 0], h[e[:, 1]]); np.add.at(q, e[:, 1], h[e[:, 0]]); h = h * .5 + q / np.maximum(g, 1) * .5
    f = {"couro": (3.4, 5.), "couro_escuro": (3.2, 6.), "sarja": (4., 2.6), "lenco": (3., 2.4), "casco": (2.4, 3.5), "malha": (2., 1.)}.get(p.mat, (0, 0)); c = 1 - np.clip(h * f[0], 0, .55) + np.clip(-h * f[1], 0, .55); return c


def armacao(D, pano=True):
    a = bpy.data.armatures.new("Armature"); o = bpy.data.objects.new("Armature", a); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT"); C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]]); J = dict(D["J"]); up = np.array([0, SOLA, 0])
    for i in range(4 if pano else 0):   # ossos da ponta do lenço, um pendurado no outro
        y = D["pano"][i + 1] - D["pano"][i]; y /= np.linalg.norm(y); x = np.array([1., 0, 0]); x -= y * (x @ y); x /= np.linalg.norm(x); J[f"pano_{i+1}"] = ("spine_03" if i == 0 else f"pano_{i}", np.stack([x, y, np.cross(x, y)], 1), D["pano"][i])
    for n, (pai, R, t) in J.items():
        b = a.edit_bones.new(n); b.head = (0, 0, 0); b.tail = (0, .06, 0); M = np.eye(4); M[:3, :3] = C @ R; M[:3, 3] = C @ (t + (up if n != "root" else 0)); b.matrix = Matrix(M.tolist())
    for n, (pai, _, _) in J.items():
        if pai: a.edit_bones[n].parent = a.edit_bones[pai]
    bpy.ops.object.mode_set(mode="OBJECT"); return o


def junta_tudo():
    D = pickle.load(open(f"{TMP}/roupa.pkl", "rb")); cab = pickle.load(open(f"{TMP}/cabeca.pkl", "rb")); os.makedirs(SAIDA, exist_ok=True); panos(); cena.limpa(); arm = armacao(D); nomes = D["nomes"]; por = {}
    # malha não aproveitada por baixo da roupa já ficou de fora; junta por material para desenhar em poucas chamadas
    for p in [*D["ps"], *cab]: por.setdefault(p.mat, []).append(p)
    for m, ps in por.items():
        v = np.concatenate([p.v for p in ps]) + [0, SOLA, 0]; f = []; k = 0
        for p in ps: f += [[i + k for i in q] for q in p.f]; k += len(p.v)
        o = cena.malha(m, v, f, np.concatenate([p.uv for p in ps])); o.data.materials.append(material(m)); k = 0; gs = {}
        for p in ps:
            if p.W is None:   # ponta do lenço: pesos nos ossos de pano
                t = p.pano; W = {"spine_03": np.clip(1 - t * 2, 0, 1)}; [W.__setitem__(f"pano_{i+1}", np.clip(1 - np.abs(t - i - .5), 0, 1) if i < 3 else np.clip(t - 2.5, 0, 1)) for i in range(4)]; W["pano_1"] = np.where(t < .5, np.clip(t * 2, 0, 1), W["pano_1"])
            else: ix = np.argsort(-p.W, 1)[:, :4]; Z = np.zeros_like(p.W); np.put_along_axis(Z, ix, np.take_along_axis(p.W, ix, 1), 1); Z[Z < .01] = 0; Z /= Z.sum(1, keepdims=True); W = {nomes[i]: Z[:, i] for i in np.nonzero(Z.any(0))[0]}
            for n, w in W.items():
                g = gs.get(n) or gs.setdefault(n, o.vertex_groups.new(name=n))
                for i in np.nonzero(w > 0)[0]: g.add([int(i) + k], float(w[i]), "REPLACE")
            k += len(p.v)
        if m not in ("cabeca", "maos", "olho", "cabelo", "pelo"):
            c = o.data.color_attributes.new("Cor", "FLOAT_COLOR", "POINT"); t = np.concatenate([tons(p) for p in ps]); c.data.foreach_set("color", np.stack([t, t, t, np.ones_like(t)], 1).astype(np.float32).ravel()); o.data.color_attributes.active_color = c
        if any(getattr(p, "caretas", None) for p in ps):
            o.shape_key_add(name="Basis"); nomes_c = next(p.caretas for p in ps if getattr(p, "caretas", None))
            for c in nomes_c: d = np.concatenate([getattr(p, "caretas", {}).get(c, np.zeros_like(p.v)) for p in ps]); sk = o.shape_key_add(name=c); sk.value = 0; sk.data.foreach_set("co", cena.yz(v + d).astype(np.float32).ravel())
        o.parent = arm; o.modifiers.new("a", "ARMATURE").object = arm
    n = sum(len(q) - 2 for ps in por.values() for p in ps for q in p.f); print("triângulos", n, "vértices", sum(len(p.v) for ps in por.values() for p in ps))
    bpy.ops.export_scene.gltf(filepath=f"{TMP}/base.glb", export_format="GLB", export_animations=False, export_yup=True, export_tangents=True, export_vertex_color="ACTIVE", export_morph=True, export_morph_normal=True, export_image_format="AUTO", export_skins=True, export_def_bones=False, export_rest_position_armature=True)


if __name__ == "__main__":
    os.makedirs(TMP, exist_ok=True); q = sys.argv[1] if len(sys.argv) > 1 else "tudo"
    if q in ("roupa", "tudo"): cena.limpa(); D = prepara(); roupa(D); pickle.dump({k: x for k, x in D.items() if k != "kd"}, open(f"{TMP}/roupa.pkl", "wb"))
    if q in ("cabeca", "tudo"): cena.limpa(); D = prepara(); pickle.dump(cabeca(D, TMP), open(f"{TMP}/cabeca.pkl", "wb"))
    if q in ("junta", "tudo"): junta_tudo(); import movimentos; movimentos.grava(f"{TMP}/base.glb", f"{SAIDA}/heroi.glb")
