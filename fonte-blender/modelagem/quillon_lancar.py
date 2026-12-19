"""Ponto de saída da engrenagem (centro da janela do peito) no quadro 'lancar' do special, em px relativos à origem."""
import bpy, sys, json
import numpy as np
from mathutils import Vector
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/quillon/anim.blend")
arm = bpy.data.objects["quillon"]; sc = bpy.context.scene
mk = json.load(open("/home/ruina/work/out/quillon/marks.json"))
act = bpy.data.actions["special"]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
d, right, up = S.view_dirs()
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm]
def minz():
    dg = bpy.context.evaluated_depsgraph_get(); m = 9
    for o in meshes:
        me = o.evaluated_get(dg).to_mesh(); m = min(m, min(v.co.z for v in me.vertices if True)); o.evaluated_get(dg).to_mesh_clear()
    return m
sc.frame_set(1); root = arm.matrix_world @ arm.pose.bones["pelvis"].head; root = Vector((root.x, root.y, 0))
L = act["evento"]["lancar"]; f = 1 + 2 * L
sc.frame_set(f)
pb = arm.pose.bones["spine_03"]
pw = Vector((0, -0.17, mk["win_c"][2]))
p = arm.matrix_world @ (pb.matrix @ pb.bone.matrix_local.inverted() @ pw)
z0 = minz()
rel = p - root; rel.z -= z0
print("LANCAR idx", L, "frente_px %.1f altura_px %.1f" % (rel.dot(right) * 63, rel.dot(up) * 63 + 0.0))
