"""Sprites do Morrowen. uso: bvenv/python sprite_morrowen.py -- --out DIR [opções de sprite_common]"""
import sys, bpy
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S

opt = S.parse_args()
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/morrowen/m_final.blend")
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
for o in bpy.data.objects:
    if o.type == "MESH": o.hide_render = False
# seiva e olhos um pouco mais fortes no sprite (o brilho é desenhado no pós-processo)
for mn, k in (("morrowen_casca", 1.8), ("morrowen_adereco", 1.6), ("morrowen_olhos", 1.6)):
    b = bpy.data.materials[mn].node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Strength"].default_value *= k
# mesmos clipes da Ysolde: limita o giro do tronco no direto e no chute circular
S.limit_twist(arm, "cross", lim_p=-34, lim_c=-24, support=None)
S.limit_twist(arm, "kick_round", lim_p=-34, lim_c=-26, support="thigh_l")
style = dict(sat=1.1, contrast=1.06, glow_gain=1.3, zthr=0.05, ncos=0.5, crease=0.45, w_sil=2)
S.render_actions("morrowen", arm, opt, style)
print("SPRITES OK")
