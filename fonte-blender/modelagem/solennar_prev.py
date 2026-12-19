"""Prévia rápida do Solennar (cópia de ogrum_prev.py) (Cycles CPU, poucas amostras). uso:
slot.sh bvenv/python solennar_prev.py -- BLEND OUT.png [acao:frame] [res] [ortho] [centro_z] [escala_arm]
Mostra 3 vistas: frente, 3/4 do lado da câmera do jogo e perfil (câmera do jogo)."""
import sys, bpy, math
from mathutils import Vector
sys.path.insert(0, "/home/ruina/work/scripts")
a = sys.argv[sys.argv.index("--") + 1:]
blend, out = a[0], a[1]
pose = a[2] if len(a) > 2 and a[2] != "-" else None
res = int(a[3]) if len(a) > 3 else 520
ORTHO = float(a[4]) if len(a) > 4 else 2.3
CZ = float(a[5]) if len(a) > 5 else 1.0
ARS = float(a[6]) if len(a) > 6 else 1.0
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]


def attr_mat(name, estr=6.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes["Principled BSDF"]
    a1 = nt.nodes.new("ShaderNodeAttribute"); a1.attribute_name = "c_base"
    a2 = nt.nodes.new("ShaderNodeAttribute"); a2.attribute_name = "c_emit"
    nt.links.new(a1.outputs["Color"], bs.inputs["Base Color"])
    nt.links.new(a2.outputs["Color"], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = estr
    bs.inputs["Roughness"].default_value = 0.7
    return m


for o in bpy.data.objects:
    if o.type == "MESH" and not o.data.materials:
        o.data.materials.append(attr_mat("prev_" + o.name))
if pose:
    an, fr = pose.split(":")
    act = bpy.data.actions[an]
    arm.animation_data_create(); arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    sc.frame_set(int(fr))
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
w = bpy.data.worlds.new("w"); sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.07, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 1.0


def light(loc, e, col=(1, 1, 1), size=2.0):
    ld = bpy.data.lights.new("L", "AREA"); ld.energy = e; ld.size = size; ld.color = col
    ob = bpy.data.objects.new("L", ld); sc.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


light((-3, -3, 4), 900, (1, 0.92, 0.85)); light((3, 2, 2.5), 400, (0.6, 0.7, 1.0)); light((0, -4, 1), 200)
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = ORTHO; arm.scale = (ARS, ARS, ARS)
r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = False
r.threads_mode = "FIXED"; r.threads = 2; r.resolution_x = res; r.resolution_y = int(res * 1.1)
r.film_transparent = False
sc.view_settings.view_transform = "Standard"
views = [(0, -1, 0), (-0.75, -0.65, 0.05), (-math.cos(math.radians(20)), -math.sin(math.radians(20)), 0.1)]
import os
paths = []
for i, v in enumerate(views):
    d = Vector(v).normalized()
    cam.location = Vector((0, 0, CZ)) + d * 8
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    p = out.replace(".png", "_%d.png" % i); r.filepath = p
    bpy.ops.render.render(write_still=True); paths.append(p)
from PIL import Image
ims = [Image.open(p) for p in paths]
W = sum(i.size[0] for i in ims); H = ims[0].size[1]
sh = Image.new("RGB", (W, H)); x = 0
for im in ims: sh.paste(im, (x, 0)); x += im.size[0]
sh.save(out)
for p in paths: os.remove(p)
print("PREV", out)
