"""Ajudas para montar malhas no Blender (bpy) e tirar retratos rápidos."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix

def yz(p):
    """Do eixo do jogo (Y para cima, frente +Z) para o do Blender (Z para cima, frente -Y)."""
    p = np.asarray(p, float); return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)

def limpa(): bpy.ops.wm.read_factory_settings(use_empty=True)

def malha(nome, v, faces, uv=None, col=None):
    m = bpy.data.meshes.new(nome); m.from_pydata(yz(v).tolist(), [], faces); m.update()
    if uv is not None:
        l = m.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    o = bpy.data.objects.new(nome, m); bpy.context.collection.objects.link(o); m.polygons.foreach_set("use_smooth", [True] * len(m.polygons)); return o

def mat(nome, cor=(.5, .5, .5), rug=.6, metal=0., **k):
    M = bpy.data.materials.new(nome); M.use_nodes = True; b = M.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1); b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = metal
    for a, x in k.items(): b.inputs[a].default_value = x
    return M

def estudio():
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.32, .36, .45, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .5
    for p, e, c, s in (((-2.2, -3, 3.2), 260, (1, .9, .78), 1.2), ((2.6, 1.6, 2.6), 320, (.6, .75, 1), 1.), ((2.5, -2.5, 1.2), 50, (1, .8, .7), 2.)):
        L = bpy.data.lights.new("l", "AREA"); L.energy = e; L.color = c; L.size = s; o = bpy.data.objects.new("l", L); o.location = p
        o.rotation_euler = (Vector((0, 0, 1.2)) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(o)

def foto(arq, olho, alvo, lente=60, tam=(640, 800), amostras=24):
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = amostras; s.cycles.use_denoising = False
    try: s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    s.view_settings.view_transform = "AgX"; s.render.resolution_x, s.render.resolution_y = tam
    c = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if c.name not in s.collection.objects: s.collection.objects.link(c)
    c.data.lens = lente; c.location = olho; c.rotation_euler = (Vector(alvo) - Vector(olho)).to_track_quat("-Z", "Y").to_euler(); s.camera = c; s.render.filepath = arq; bpy.ops.render.render(write_still=True)
