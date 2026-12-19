"""Retrato de busto do SOLENNAR (cópia adaptada de crysse_retrato.py).
uso: bvenv/python solennar_retrato.py -- <saida.png> [yaw] [frame] [acao] [H] [dy]
Grava <saida.png> (cor) e <saida>_glow.png (só a emissão: fendas violeta, coroa)."""
import sys, bpy
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S

a = sys.argv[sys.argv.index("--") + 1:]
out = a[0]
yaw = float(a[1]) if len(a) > 1 else 34.0
frame = int(a[2]) if len(a) > 2 else 1
acao = a[3] if len(a) > 3 else "idle"
H = float(a[4]) if len(a) > 4 else 0.86
dy = float(a[5]) if len(a) > 5 else -0.10
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/solennar/s_final.blend")
arm = bpy.data.objects["Solennar"]
def _tint(mn, rgb, em=None):
    """a luz forte da cena de retrato lava os tons: escurece só na memória (o .blend não é salvo)."""
    m = bpy.data.materials.get(mn)
    if not m: return
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; sk = b.inputs["Base Color"]
    if sk.is_linked:
        src = sk.links[0].from_socket
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0; mx.inputs[7].default_value = (*rgb, 1)
        nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], sk)
    else:
        c = sk.default_value; sk.default_value = (c[0] * rgb[0], c[1] * rgb[1], c[2] * rgb[2], 1)
    if em is not None:
        inp = b.inputs["Emission Strength"]
        if m.node_tree.animation_data:
            for fc in list(m.node_tree.animation_data.drivers): m.node_tree.animation_data.drivers.remove(fc)
        inp.default_value = em
_tint("solennar_manto", (0.26, 0.26, 0.34)); _tint("solennar_mascara", (0.42, 0.40, 0.54))
_tint("solennar_cristal", (0.8, 0.7, 1.0), em=2.2); _tint("solennar_obsidiana", (0.8, 0.8, 0.9), em=0.9)
bpy.data.materials["solennar_obsidiana"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.32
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
cen = head + up * dy + right * (-0.03)
cam.data.ortho_scale = H
cam.location = cen - d * 15
sc.render.resolution_x = sc.render.resolution_y = 512
sc.render.use_compositing = False
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "16"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RETRATO OK", out)
# 2º passe: tudo preto, só a emissão
for m in bpy.data.materials:
    if not m.use_nodes or "Principled BSDF" not in m.node_tree.nodes: continue
    b = m.node_tree.nodes["Principled BSDF"]
    for l in list(b.inputs["Base Color"].links): m.node_tree.links.remove(l)
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Specular IOR Level"].default_value = 0.0
    b.inputs["Coat Weight"].default_value = 0.0
    b.inputs["Metallic"].default_value = 0.0
for l in [o for o in bpy.data.objects if o.type == "LIGHT"]: l.hide_render = True
sc.world = None
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
sc.cycles.samples = 16
sc.render.filepath = out.replace(".png", "_glow.png")
bpy.ops.render.render(write_still=True)
print("GLOW OK", sc.render.filepath)
