"""Retrato de busto da CRYSSE (cópia de ui_retrato.py). uso: bvenv/python crysse_retrato.py -- crysse <saida.png> [yaw] [frame] [acao] [H] [dy]"""
import sys, math, bpy
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
cid, out = a[0], a[1]
yaw = float(a[2]) if len(a) > 2 else 38.0
frame = int(a[3]) if len(a) > 3 else 1
acao = a[4] if len(a) > 4 else "idle"
blend = "/home/ruina/work/out/crysse/anim.blend"
bpy.ops.wm.open_mainfile(filepath=blend)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
def _tint(mn, rgb):
    m = bpy.data.materials.get(mn)
    if not m: return
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; sk = b.inputs["Base Color"]
    if not sk.is_linked: return
    src = sk.links[0].from_socket
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0; mx.inputs[7].default_value = (*rgb, 1)
    nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], sk)
# a luz forte da cena de retrato lava o azul-marinho: escurece o tecido e tinge o cristal (só na memória)
_tint("crysse_tecido", (0.30, 0.36, 0.50)); _tint("crysse_cristal", (0.55, 0.78, 1.0)); _tint("crysse_mascara", (0.62, 0.74, 0.92))
# fendas: brilho baixo no retrato para o ciano não estourar em branco (o conversor pixel precisa achar a cor)
bpy.data.materials["crysse_mascara"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.6
if False:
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
H = float(a[5]) if len(a) > 5 else 1.02
cen = head + up * (float(a[6]) if len(a) > 6 else -0.03) + right * (-0.02)
cam.data.ortho_scale = H
cam.location = cen - d * 15
sc.render.resolution_x = sc.render.resolution_y = 512
sc.render.use_compositing = False
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "16"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RETRATO OK", out)
# ---- segundo passe: mapa só das fendas dos olhos (tudo preto, só a emissão da máscara) -> <saida>_glow.png
blk = bpy.data.materials.new("crysse_preto"); blk.use_nodes = True
bb = blk.node_tree.nodes["Principled BSDF"]; bb.inputs["Base Color"].default_value = (0, 0, 0, 1)
bb.inputs["Specular IOR Level"].default_value = 0.0; bb.inputs["Roughness"].default_value = 1.0
mm = bpy.data.materials["crysse_mascara"]; mb = mm.node_tree.nodes["Principled BSDF"]
for l in list(mb.inputs["Base Color"].links): mm.node_tree.links.remove(l)
mb.inputs["Base Color"].default_value = (0, 0, 0, 1); mb.inputs["Specular IOR Level"].default_value = 0.0
mb.inputs["Coat Weight"].default_value = 0.0; mb.inputs["Emission Strength"].default_value = 4.0
for o in bpy.data.objects:
    if o.type != "MESH": continue
    for sl_ in o.material_slots:
        if sl_.material is not mm: sl_.material = blk
for l in [o for o in bpy.data.objects if o.type == "LIGHT"]: l.hide_render = True
sc.world = None
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
sc.cycles.samples = 16
sc.render.filepath = out.replace(".png", "_glow.png")
bpy.ops.render.render(write_still=True)
print("GLOW OK", sc.render.filepath)
