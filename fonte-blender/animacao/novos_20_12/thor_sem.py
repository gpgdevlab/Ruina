"""Duas saídas a partir de thor_final.blend: thor_sem.blend (sem o martelo) e martelo.blend (só o martelo, girando em 8 poses)."""
import bpy, math, os
from mathutils import Matrix, Vector, Quaternion
N = r"C:\home\claude\v4\novos" + "\\"; M = ("cabo", "cabeca_m", "veios")
bpy.ops.wm.open_mainfile(filepath=N + "thor_final.blend")
for o in list(bpy.data.objects):
    if o.name in M: bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=N + "thor_sem.blend", compress=True)
bpy.ops.wm.open_mainfile(filepath=N + "thor_final.blend")
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
c = [v.co.copy() for v in bpy.data.objects["cabeca_m"].data.vertices]; cen = sum(c, Vector()) / len(c)
for o in list(bpy.data.objects):
    if o.type == "MESH" and o.name not in M: bpy.data.objects.remove(o, do_unlink=True)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
b = arm.data.bones["mart"]; up = (b.tail_local - b.head_local).normalized(); hr, mr = arm.data.bones["hand_r"], arm.data.bones["middle_01_r"]
hd = (mr.tail_local - hr.head_local); hd = (hd - up * hd.dot(up)).normalized(); la = hd.cross(up)
A = Matrix((hd, la, up)).transposed(); B0 = Matrix((Vector((0, -1, 0)), Vector((0, -1, 0)).cross(Vector((0, 0, 1))), Vector((0, 0, 1)))).transposed()
act = bpy.data.actions.new("giro"); arm.animation_data_create(); arm.animation_data.action = act; pb = arm.pose.bones["mart"]; pb.rotation_mode = "QUATERNION"
for x in arm.pose.bones: x.matrix_basis.identity()
alvo = Vector((0, 0, 1.0))
for i in range(9):
    R = (Matrix.Rotation(-math.radians(45 * i), 3, "X") @ B0 @ A.transposed()).to_4x4()
    pb.matrix = Matrix.Translation(alvo) @ R @ Matrix.Translation(-cen) @ b.matrix_local; bpy.context.view_layer.update()
    for p in ("location", "rotation_quaternion"): pb.keyframe_insert(p, frame=1 + 2 * i)
if act.slots: arm.animation_data.action_slot = act.slots[0]
act["loop"] = True; act["chao"] = "livre"; act.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=N + "martelo.blend", compress=True); print("SEM OK", arm.scale[0])
