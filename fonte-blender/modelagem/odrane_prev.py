"""Prévia 3D rápida do Odrane (Cycles, poucas amostras). uso: odrane_prev.py -- blend saida.png [acao] [quadro] [vistas]
vistas: lista de yaw em graus separada por vírgula (0 = frente, -90 = lado da câmera do jogo)."""
import sys, math, bpy
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
blend, out = a[0], a[1]
act = a[2] if len(a) > 2 and a[2] != "-" else None
fr = int(a[3]) if len(a) > 3 else 1
views = [float(x) for x in (a[4] if len(a) > 4 else "0,-70,-110,180").split(",")]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
if act:
    A = bpy.data.actions[act]; arm.animation_data_create(); arm.animation_data.action = A
    arm.animation_data.action_slot = A.slots[0]
sc.frame_set(fr)
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
# materiais provisórios (se ainda não tiver)
def tmpmat():
    m = bpy.data.materials.get("_prev") or bpy.data.materials.new("_prev")
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    c = nt.nodes.new("ShaderNodeAttribute"); c.attribute_name = "cor"; nt.links.new(c.outputs["Color"], b.inputs["Base Color"])
    e = nt.nodes.new("ShaderNodeAttribute"); e.attribute_name = "emi"; nt.links.new(e.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 2.0; b.inputs["Roughness"].default_value = 0.6
    return m
for o in bpy.data.objects:
    if o.type == "MESH" and not o.data.materials: o.data.materials.append(tmpmat())
w = bpy.data.worlds.new("w"); sc.world = w; w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.25, 0.32, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
ld = bpy.data.lights.new("k", "SUN"); ld.energy = 3.5; lo = bpy.data.objects.new("k", ld); sc.collection.objects.link(lo)
lo.rotation_euler = (math.radians(50), 0, math.radians(-40))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 2.3
r = sc.render; r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 12; sc.cycles.use_denoising = False
r.threads_mode = "FIXED"; r.threads = 2; r.resolution_x = 420; r.resolution_y = 560; r.film_transparent = False
sc.view_settings.view_transform = "Standard"
import os
tiles = []
for i, yw in enumerate(views):
    y = math.radians(yw)
    d = Vector((math.sin(y), -math.cos(y), 0))     # 0: câmera na frente (-Y)
    cam.location = Vector((0, 0, 1.0)) + d * 6 + Vector((0, 0, 0.3))
    cam.rotation_euler = (-(d) + Vector((0, 0, -0.05))).to_track_quat("-Z", "Y").to_euler()
    fn = out.replace(".png", "_%d.png" % i); r.filepath = fn
    bpy.ops.render.render(write_still=True); tiles.append(fn)
from PIL import Image
ims = [Image.open(f) for f in tiles]
W = sum(i.size[0] for i in ims); im = Image.new("RGB", (W, ims[0].size[1]))
x = 0
for t in ims: im.paste(t, (x, 0)); x += t.size[0]
im.save(out)
for f in tiles: os.remove(f)
print("PREV", out)
