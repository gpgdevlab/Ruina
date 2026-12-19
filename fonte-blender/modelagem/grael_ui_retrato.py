"""Render de busto do GRAEL para os retratos pixel (cópia adaptada de ui_retrato.py).
uso: bvenv/python grael_ui_retrato.py -- <saida.png> [yaw] [frame] [acao]"""
import sys, bpy
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S

a = sys.argv[sys.argv.index("--") + 1:]
out = a[0]
yaw = float(a[1]) if len(a) > 1 else 38.0
frame = int(a[2]) if len(a) > 2 else 1
acao = a[3] if len(a) > 3 else "idle"
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/grael/g_final.blend")
arm = bpy.data.objects["Grael"]
for o in bpy.data.objects:
    if o.type == "MESH": o.hide_render = False
m = bpy.data.materials.get("grael_espectro")
if m:
    for n in m.node_tree.nodes:
        if n.type == "EMISSION": n.inputs["Strength"].default_value *= 1.6
        if n.type == "BSDF_PRINCIPLED": n.inputs["Emission Strength"].default_value *= 1.6
S.CAM_YAW = yaw
S.CAM_PITCH = 4.0
cam, fo = S.setup_scene(dict(ss=1, spp=48, threads=2))
sc = bpy.context.scene
act = bpy.data.actions[acao]
arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
sc.frame_set(frame)
P = arm.pose.bones
head = arm.matrix_world @ P["head"].head
d, right, up = S.view_dirs()
cen = head + up * (-0.10) + right * (-0.02)
cam.data.ortho_scale = 1.05
cam.location = cen - d * 15
sc.render.resolution_x = sc.render.resolution_y = 512
sc.render.use_compositing = False
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "16"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RETRATO OK", out)
