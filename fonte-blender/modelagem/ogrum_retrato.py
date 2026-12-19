"""Retrato de busto do Ogrum para a UI pixel (cópia adaptada de ui_retrato.py).
uso: slot.sh bvenv/python ogrum_retrato.py -- <saida.png> [yaw] [frame] [acao]"""
import sys, bpy
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S

a = sys.argv[sys.argv.index("--") + 1:]
out = a[0]
yaw = float(a[1]) if len(a) > 1 else 34.0
frame = int(a[2]) if len(a) > 2 else 1
acao = a[3] if len(a) > 3 else "idle"
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/ogrum/o_final.blend")
arm = bpy.data.objects["Ogrum"]
for o in bpy.data.objects:
    if o.type == "MESH" and o.parent == arm: o.hide_render = False
S.CAM_YAW = yaw
S.CAM_PITCH = 4.0
cam, fo = S.setup_scene(dict(ss=1, spp=48, threads=2))
sc = bpy.context.scene
act = bpy.data.actions[acao]
arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
BR = float(a[4]) if len(a) > 4 else 1.7
for lay in act.layers:
    for st in lay.strips:
        for cb in st.channelbags:
            for fc in list(cb.fcurves):
                if fc.data_path == '["brilho"]': cb.fcurves.remove(fc)
arm["brilho"] = BR
HP = float(a[5]) if len(a) > 5 else 0.0
for lay in act.layers:
    for st in lay.strips:
        for cb in st.channelbags:
            for fc in list(cb.fcurves):
                if HP and fc.data_path.startswith('pose.bones["head"]'): cb.fcurves.remove(fc)
sc.frame_set(frame)
if HP:
    import mathutils, math
    pb = arm.pose.bones["head"]; pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = mathutils.Quaternion((1, 0, 0), math.radians(HP))
    bpy.context.view_layer.update()
# brasas dos olhos maiores (cada olho escalado no próprio centro)
import numpy as np
for o in bpy.data.objects:
    if o.name.startswith("Brasas") and o.type == "MESH":
        me = o.data; n = len(me.vertices); co = np.zeros(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        side = co[:, 0] > co[:, 0].mean()
        for m in (side, ~side):
            c = co[m].mean(0); co[m] = c + (co[m] - c) * 1.7
        me.vertices.foreach_set("co", co.ravel()); me.update()
P = arm.pose.bones
head = arm.matrix_world @ P["head"].head
d, right, up = S.view_dirs()
cam.data.ortho_scale = 1.15
cam.location = head + up * (-0.20) + right * (0.02) - d * 15
sc.render.resolution_x = sc.render.resolution_y = 512
sc.render.use_compositing = False
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "16"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RETRATO OK", out)
