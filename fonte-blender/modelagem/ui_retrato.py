"""Retratos de busto para a UI pixel (uiPixel). uso: bvenv/python ui_retrato.py -- <id> <saida.png> [yaw] [frame] [acao]"""
import sys, math, bpy
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
cid, out = a[0], a[1]
yaw = float(a[2]) if len(a) > 2 else 38.0
frame = int(a[3]) if len(a) > 3 else 1
acao = a[4] if len(a) > 4 else "idle"
blend = {"ysolde": "/home/ruina/work/out/ysolde/anim.blend", "morrowen": "/home/ruina/work/out/morrowen/m_final.blend"}[cid]
bpy.ops.wm.open_mainfile(filepath=blend)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
if cid == "morrowen":
    for o in bpy.data.objects:
        if o.type == "MESH": o.hide_render = False
    for mn, k in (("morrowen_casca", 1.8), ("morrowen_adereco", 1.6), ("morrowen_olhos", 2.0)):
        if mn in bpy.data.materials:
            b = bpy.data.materials[mn].node_tree.nodes["Principled BSDF"]
            b.inputs["Emission Strength"].default_value *= k
S.CAM_YAW = yaw
S.CAM_PITCH = 4.0
opt = dict(ss=1, spp=48, threads=2)
cam, fo = S.setup_scene(opt)
sc = bpy.context.scene
act = bpy.data.actions[acao]
arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
sc.frame_set(frame)
P = arm.pose.bones
head = arm.matrix_world @ P["head"].head
neck = arm.matrix_world @ P["neck_01"].head
d, right, up = S.view_dirs()
# centro do busto: um pouco abaixo da cabeça, deslocado para trás (o rosto olha para a direita)
H = 0.92 if cid == "ysolde" else 1.08
cen = head + up * (-0.09 if cid == "ysolde" else -0.05) + right * (0.0 if cid == "ysolde" else -0.02)
cam.data.ortho_scale = H
cam.location = cen - d * 15
sc.render.resolution_x = sc.render.resolution_y = 512
sc.render.use_compositing = False
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "16"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RETRATO OK", out)
