"""Prévia iluminada do Thallow (Cycles, poucas amostras).
uso: slot.sh bvenv/python thallow_prev.py -- <blend> <saida.png> [acao] [frame] [modo: corpo|cabeca]"""
import sys, math, bpy
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
blend, out = a[0], a[1]
acao = a[2] if len(a) > 2 else ""
frame = int(a[3]) if len(a) > 3 else 1
modo = a[4] if len(a) > 4 else "corpo"
bpy.ops.wm.open_mainfile(filepath=blend)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
if acao and acao in bpy.data.actions:
    act = bpy.data.actions[acao]
    arm.animation_data_create(); arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
sc = bpy.context.scene; sc.frame_set(frame)
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.device = "CPU"
r.threads_mode = "FIXED"; r.threads = 2; r.film_transparent = False
sc.cycles.use_denoising = False
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.24, 0.3, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
def sun(rot, e, col=(1, 1, 1)):
    l = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); l.data.energy = e; l.data.color = col
    l.rotation_euler = [math.radians(x) for x in rot]; sc.collection.objects.link(l)
sun((50, 0, -120), 3.5, (1, 0.9, 0.8)); sun((60, 0, 60), 1.5, (0.6, 0.6, 1.0))
views = [(20, 6), (-90, 4), (90, 4), (180, 6)] if modo == "corpo" else [(20, 4), (-60, 4), (-90, 2), (160, 4)]
H = 2.05 if modo == "corpo" else (0.42 if modo == "cabeca" else 0.6)
P = arm.pose.bones
cen = arm.matrix_world @ (P["head"].head if modo == "cabeca" else P["pelvis"].head)
if modo == "corpo": cen = Vector((cen.x, cen.y, 0.95))
elif modo == "cabeca": cen = cen + Vector((0, 0, 0.06))
else: cen = Vector((0, 0, 0.2))
import os
tiles = []
for i, (yaw, pit) in enumerate(views):
    y, p = math.radians(yaw), math.radians(pit)
    d = Vector((math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), -math.sin(p)))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"; cam.data.ortho_scale = H
    cam.location = cen - d * 10; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    r.resolution_x = 420 if modo == "corpo" else 360; r.resolution_y = 520 if modo == "corpo" else 360
    fn = out + "_%d.png" % i; r.filepath = fn
    bpy.ops.render.render(write_still=True); tiles.append(fn)
from PIL import Image
ims = [Image.open(f) for f in tiles]
W = sum(im.size[0] for im in ims); Hh = ims[0].size[1]
sheet = Image.new("RGB", (W, Hh))
x = 0
for im in ims: sheet.paste(im.convert("RGB"), (x, 0)); x += im.size[0]
sheet.save(out)
for f in tiles: os.remove(f)
print("PREV OK", out)
