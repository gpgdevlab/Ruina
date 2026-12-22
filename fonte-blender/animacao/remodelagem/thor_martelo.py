"""O martelo do Thor à parte. uso: python thor_martelo.py <thor pronto.blend> <sem.blend> <martelo.blend>
sem.blend: o mesmo Thor de mãos vazias (o jogo troca a folha enquanto o martelo voa). martelo.blend: só o martelo, 8 poses de 45 graus."""
import bpy, math, sys, os
from mathutils import Matrix, Vector
ent, sem, mar = map(os.path.abspath, sys.argv[1:4]); O = lambda: bpy.data.objects
bpy.ops.wm.open_mainfile(filepath=ent); O().remove(O()["martelo"], do_unlink=True); bpy.ops.wm.save_as_mainfile(filepath=sem, compress=True)
bpy.ops.wm.open_mainfile(filepath=ent); m = O()["martelo"]; arm = m.parent; cen, hd, up = (Vector(m[k]) for k in ("centro", "eixo", "cima")); la = hd.cross(up)
for o in list(O()):
    if o.type == "MESH" and o != m: O().remove(o, do_unlink=True)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
A = Matrix((hd, la, up)).transposed(); B0 = Matrix((Vector((0, -1, 0)), Vector((-1, 0, 0)), Vector((0, 0, 1)))).transposed(); b = arm.data.bones["mart"]
act = bpy.data.actions.new("giro"); arm.animation_data.action = act; pb = arm.pose.bones["mart"]; pb.rotation_mode = "QUATERNION"
for x in arm.pose.bones: x.matrix_basis.identity()
for i in range(8):      # no sentido da ida
    R = (Matrix.Rotation(math.radians(45 * i), 3, "X") @ B0 @ A.transposed()).to_4x4(); pb.matrix = Matrix.Translation((0, 0, 1)) @ R @ Matrix.Translation(-cen) @ b.matrix_local; bpy.context.view_layer.update()
    for p in ("location", "rotation_quaternion"): pb.keyframe_insert(p, frame=1 + 2 * i)
if act.slots: arm.animation_data.action_slot = act.slots[0]
act["chao"] = "livre"; act["origem_zero"] = 1; act.use_fake_user = True; bpy.ops.wm.save_as_mainfile(filepath=mar, compress=True); print("MARTELO OK")
