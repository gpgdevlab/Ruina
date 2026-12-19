"""Prévia sombreada do Grael (Cycles, poucas amostras). uso: bvenv/python grael_prev.py -- blend saida.png [acao frame] [yaw...]"""
import sys, math, bpy
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
blend, out = a[0], a[1]
act = a[2] if len(a) > 2 else ""
fr = int(a[3]) if len(a) > 3 else 1
yaws = [float(x) for x in a[4].split(",")] if len(a) > 4 else [20, 70, 160]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
if act:
    A = bpy.data.actions[act]; arm.animation_data_create(); arm.animation_data.action = A
    arm.animation_data.action_slot = A.slots[0]
sc.frame_set(fr)
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.25, 0.3, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
ld = bpy.data.lights.new("K", "SUN"); ld.energy = 3.5
lo = bpy.data.objects.new("K", ld); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(50), 0, math.radians(-60))
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 2.3
r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = False
r.threads_mode = "FIXED"; r.threads = 2; r.resolution_x = 520; r.resolution_y = 600; r.film_transparent = False
import os
from PIL import Image
ims = []
for i, yw in enumerate(yaws):
    y = math.radians(yw); d = Vector((math.cos(y), math.sin(y), -0.1)).normalized()
    cam.location = Vector((0, 0, 1.05)) - d * 10
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    r.filepath = "/tmp/grael_prev_%d.png" % i
    bpy.ops.render.render(write_still=True); ims.append(Image.open(r.filepath).convert("RGB"))
W = sum(im.size[0] for im in ims); out_im = Image.new("RGB", (W, ims[0].size[1]))
x = 0
for im in ims: out_im.paste(im, (x, 0)); x += im.size[0]
out_im.save(out)
print("PREV OK", out)
