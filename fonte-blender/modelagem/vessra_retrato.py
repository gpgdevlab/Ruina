"""Retrato de busto do VESSRA para a UI pixel (cópia de ui_retrato.py com o blend dele).
uso: bvenv/python vessra_retrato.py -- <saida.png> [yaw] [frame] [acao]"""
import sys, bpy
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S

a = sys.argv[sys.argv.index("--") + 1:]
out = a[0]
yaw = float(a[1]) if len(a) > 1 else 38.0
frame = int(a[2]) if len(a) > 2 else 1
acao = a[3] if len(a) > 3 else "idle"
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/vessra/v_anim.blend")
arm = bpy.data.objects["Vessra"]
for o in bpy.data.objects:
    if o.type == "MESH" and o.parent == arm: o.hide_render = False
b = bpy.data.materials["vessra_ambar"].node_tree.nodes.get("Principled BSDF")
if b: b.inputs["Emission Strength"].default_value *= 1.6
# só no retrato: o osso da máscara ganha um pouco de luz própria para não virar cinza-azulado sob as luzes frias
mo = bpy.data.materials["vessra_veu"]; nt = mo.node_tree
bo = nt.nodes.get("Principled BSDF"); at = [n for n in nt.nodes if n.type == "ATTRIBUTE"][0]
nt.links.new(at.outputs["Color"], bo.inputs["Emission Color"]); bo.inputs["Emission Strength"].default_value = 0.35
for mn, k in (("vessra_lenco", (0.62, 0.48, 0.32)), ("vessra_tecido", (0.66, 0.54, 0.40))):
    nt_ = bpy.data.materials[mn].node_tree; bs_ = nt_.nodes.get("Principled BSDF"); at_ = [n for n in nt_.nodes if n.type == "ATTRIBUTE"][0]
    mx = nt_.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
    nt_.links.new(at_.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (*k, 1); nt_.links.new(mx.outputs[2], bs_.inputs["Base Color"])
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
cam.data.ortho_scale = 0.98
cam.location = head + up * (-0.06) + right * (-0.03) - d * 15
sc.render.resolution_x = sc.render.resolution_y = 512
sc.render.use_compositing = False
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "16"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RETRATO OK", out)
