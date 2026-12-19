"""Cópia do animY (ações da rodada arcade). Sprites da Ysolde. uso: bvenv/python sprite_ysolde.py -- --out DIR [opções de sprite_common]"""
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

style = dict(sat=1.12, contrast=1.06, glow_gain=1.0, zthr=0.05, ncos=0.5, crease=0.5, w_sil=2)
# CORREÇÃO (só nesta cópia): o Body tem ~5800 vértices soltos (ajudantes do MakeHuman, sem faces; 8 deles na origem
# presos à pelve). Eles não aparecem no render, mas o sprite_common.mesh_points os usava para "pés no chão" e para o
# recorte -> nas poses baixas o personagem flutuava (agachada: +0,46 m). Aqui só contam vértices que pertencem a faces.
_USED = {}
def _mesh_points(objs):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in objs:
        if o.name not in _USED:
            u = np.zeros(len(o.data.vertices), bool)
            for p in o.data.polygons: u[list(p.vertices)] = True
            _USED[o.name] = u
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)[_USED[o.name]]; M = np.array(oe.matrix_world, np.float32)
        pts.append(co @ M[:3, :3].T + M[:3, 3]); oe.to_mesh_clear()
    return np.concatenate(pts, 0)
S.mesh_points = _mesh_points
S.LOOP.add("crouch")
AIR = {"jump", "jump_kick", "jump_punch"}     # no ar: sem "pés no chão" (a pose já traz a altura certa)
allacts = opt["actions"]
grp = [[x for x in allacts if x not in AIR], [x for x in allacts if x in AIR]]
for k, g in enumerate(grp):
    if not g: continue
    o2 = dict(opt); o2["actions"] = g
    S.render_actions("ysolde", arm, o2, style, ground=(k == 0))
import json
for an in allacts:
    ev = bpy.data.actions[an].get("evento")
    if ev is not None:
        mp = opt["out"] + "/meta/%s.json" % an
        m = json.load(open(mp)); m["evento"] = {k: int(v) for k, v in dict(ev).items()}
        json.dump(m, open(mp, "w"), indent=1); print("EVENTO", an, m["evento"])
print("SPRITES OK")
