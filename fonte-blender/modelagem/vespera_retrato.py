"""Retrato de busto da Vespera (render 512x512 16-bit). uso: bvenv/python vespera_retrato.py -- <saida.png> [yaw] [frame] [acao] [ortho] [dx] [dz] [exposicao]"""
import sys, bpy
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S

a = sys.argv[sys.argv.index("--") + 1:]
out = a[0]
yaw = float(a[1]) if len(a) > 1 else 38.0
frame = int(a[2]) if len(a) > 2 else 1
acao = a[3] if len(a) > 3 else "idle"
ortho = float(a[4]) if len(a) > 4 else 1.0
dx = float(a[5]) if len(a) > 5 else -0.03
dz = float(a[6]) if len(a) > 6 else -0.02
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/vespera/v_final.blend")
arm = bpy.data.objects["Vespera"]
for mn, k in (("vespera_quitina", 1.7), ("vespera_penugem", 1.3)):
    m = bpy.data.materials.get(mn)
    if m:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Emission Strength"].default_value *= k
            if n.type == "EMISSION":
                n.inputs["Strength"].default_value *= k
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
cam.data.ortho_scale = ortho
cen = head + up * dz + right * dx
cam.location = cen - d * 15
sc.render.resolution_x = sc.render.resolution_y = 512
sc.view_settings.exposure = float(a[7]) if len(a) > 7 else -0.5
sc.render.use_compositing = False
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "16"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RETRATO OK", out)
