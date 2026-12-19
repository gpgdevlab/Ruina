"""Sprites da Ysolde. uso: bvenv/python sprite_ysolde.py -- --out DIR [opções de sprite_common]"""
import sys, bpy, numpy as np
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S

opt = S.parse_args()
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/ysolde/anim.blend")
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
body = bpy.data.objects["Body"]; armor = bpy.data.objects["Armor"]


def group_mask(ob, names):
    idx = {vg.index for vg in ob.vertex_groups if vg.name in names}
    m = np.zeros(len(ob.data.vertices), np.float32); tot = np.zeros_like(m)
    for v in ob.data.vertices:
        for g in v.groups:
            tot[v.index] += g.weight
            if g.group in idx: m[v.index] += g.weight
    return m / np.maximum(tot, 1e-6)


FEET = {"foot_l", "foot_r", "ball_l", "ball_r"}
# (b) escarpes: o tecido escuro do corpo aparecia nas frestas entre as lâminas (parecia sandália).
#     Debaixo das lâminas o "pé" vira aço azul-escuro, e o ouro das lâminas fica mais velho/escuro.
mb = group_mask(body, FEET)
at = body.data.attributes.new("pe_mask", "FLOAT", "POINT"); at.data.foreach_set("value", mb)
gib = body.data.materials[0]; nt = gib.node_tree; bs = nt.nodes["Principled BSDF"]
attr = nt.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "pe_mask"
mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.25; mr.inputs[2].default_value = 0.6
nt.links.new(attr.outputs["Fac"], mr.inputs[0])
def mix_input(sock_name, val, dtype="RGBA"):
    sock = bs.inputs[sock_name]
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    nt.links.new(mr.outputs[0], mx.inputs["Factor"])
    A = mx.inputs[6] if dtype == "RGBA" else mx.inputs[2]; B = mx.inputs[7] if dtype == "RGBA" else mx.inputs[3]
    if sock.is_linked:
        nt.links.new(sock.links[0].from_socket, A)
    else:
        A.default_value = sock.default_value
    B.default_value = val
    nt.links.new(mx.outputs[2] if dtype == "RGBA" else mx.outputs[0], sock)
mix_input("Base Color", (0.035, 0.05, 0.10, 1))
mix_input("Metallic", 0.85, "FLOAT"); mix_input("Roughness", 0.38, "FLOAT")

ma = group_mask(armor, FEET)
gold = bpy.data.materials["armadura_ouro"]
dark = gold.copy(); dark.name = "armadura_ouro_escarpe"
b = dark.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.62, 0.40, 0.17, 1); b.inputs["Roughness"].default_value = 0.42
armor.data.materials.append(dark); di = len(armor.data.materials) - 1
gi = list(armor.data.materials).index(gold)
n = 0
for p in armor.data.polygons:
    if p.material_index == gi and min(ma[v] for v in p.vertices) > 0.6:
        p.material_index = di; n += 1
print("escarpe: faces de ouro escurecidas", n)

# (a) direto e chute circular: limita o giro do tronco/pelve (costas não viram para a câmera)
S.limit_twist(arm, "cross", lim_p=-34, lim_c=-24, support=None)
S.limit_twist(arm, "kick_round", lim_p=-34, lim_c=-26, support="thigh_l")

style = dict(sat=1.12, contrast=1.06, glow_gain=1.0, zthr=0.05, ncos=0.5, crease=0.5, w_sil=2)
S.render_actions("ysolde", arm, opt, style)
print("SPRITES OK")
