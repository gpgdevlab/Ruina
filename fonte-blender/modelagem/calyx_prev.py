"""Prévia rápida do modelo da Calyx (Cycles, poucas amostras). uso: python calyx_prev.py -- blend saida.png [acao frame]"""
import sys, bpy, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bl, outp = a[0], a[1]
bpy.ops.wm.open_mainfile(filepath=bl)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
if len(a) > 3:
    act = bpy.data.actions[a[2]]
    arm.animation_data_create(); arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(a[3]))
else:
    for n in ("frasco", "brilho"):
        if n in arm.pose.bones: arm.pose.bones[n].scale = (0.001, 0.001, 0.001)
sc = bpy.context.scene
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = False
sc.render.threads_mode = "FIXED"; sc.render.threads = 2
sc.render.resolution_x = 1200; sc.render.resolution_y = 900; sc.render.film_transparent = False
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.22, 0.3, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
def light(loc, e):
    ld = bpy.data.lights.new("l", "SUN"); ld.energy = e; ob = bpy.data.objects.new("l", ld); sc.collection.objects.link(ob)
    ob.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light((-3, -3, 4), 3.0); light((3, 2, 2), 1.5)
import os
from PIL import Image
views = [(-160, 8), (-110, 6), (-20, 6), (160, 6)]  # ângulos (graus em torno de Z, a partir de -Y)
tiles = []
for i, (yaw, pit) in enumerate(views):
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"; cam.data.ortho_scale = float(os.environ.get("OS", "2.0"))
    y = math.radians(yaw)
    d = Vector((math.sin(y), -math.cos(y), 0.0))   # yaw=0 -> câmera na frente (-Y)
    cam.location = Vector((0, 0, float(os.environ.get("CZ", "0.95")))) + d * 6 + Vector((0, 0, 6 * math.sin(math.radians(pit))))
    cam.rotation_euler = (Vector((0, 0, float(os.environ.get("CZ", "0.95")))) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam; sc.render.resolution_x = 600; sc.render.resolution_y = 900
    p = "/tmp/calyx_prev_%d.png" % i; sc.render.filepath = p
    bpy.ops.render.render(write_still=True); tiles.append(Image.open(p).convert("RGB"))
W = sum(t.size[0] for t in tiles); im = Image.new("RGB", (W, 900))
x = 0
for t in tiles: im.paste(t, (x, 0)); x += t.size[0]
im.save(outp); print("PREV", outp)
