# Exporta o Bira (malha + esqueleto + animações) para glTF binário
import sys, bpy
out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/bira_anim.blend")
TEX = "/home/ruina/work/out/tex/"
KEEP = {"idle", "walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round",
        "hit_high", "hit_low", "block", "knockdown", "getup", "jump", "victory", "crouch"}
for a in list(bpy.data.actions):
    if a.name not in KEEP: bpy.data.actions.remove(a)
def pmat(name, col=(0.8, 0.8, 0.8), tex=None, rough=0.5):
    m = bpy.data.materials.new(name); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    if tex:
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(TEX + tex)
        nt.links.new(n.outputs["Color"], b.inputs["Base Color"])
    return m
MATS = {
    "Body": [pmat("skin", tex="skin_albedo.png", rough=0.45)],
    "Pants": [pmat("abada", tex="pants_albedo.png", rough=0.9)],
    "PantsTrim": [pmat("abada_barra", (0.78, 0.77, 0.72), rough=0.9)],
    "Corda": [pmat("corda", (0.78, 0.56, 0.06), rough=0.8)],
    "Hair": [pmat("cabelo", (0.012, 0.009, 0.008), rough=0.6)],
    "Fitas": [pmat("fitas", (0.05, 0.28, 0.65), rough=0.6)],
    "Guia": [pmat("conta_vermelha", (0.5, 0.02, 0.02), rough=0.15), pmat("conta_branca", (0.85, 0.83, 0.78), rough=0.15)],
    "Eye_l": [pmat("olho", tex="eye.png", rough=0.08)],
}
MATS["Eye_r"] = MATS["Eye_l"]
for o in bpy.data.objects:
    if o.type != "MESH": continue
    o.data.materials.clear()
    for m in MATS[o.name]: o.data.materials.append(m)
    if o.name == "Guia":
        bead = o.data.attributes["bead"].data
        for p in o.data.polygons: p.material_index = 1 if bead[p.vertices[0]].value > 0.5 else 0
    if o.name == "Body":
        bpy.context.view_layer.objects.active = o
        s = o.modifiers.new("Sub", "SUBSURF"); s.levels = 1
        o.modifiers.move(len(o.modifiers) - 1, 0)
        bpy.ops.object.modifier_apply(modifier="Sub")
for o in bpy.data.objects: o.select_set(o.type in ("MESH", "ARMATURE"))
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
arm.name = "Bira"
if arm.animation_data: arm.animation_data.action = None
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True,
                          export_animations=True, export_animation_mode="ACTIONS",
                          export_skins=True, export_apply=False, export_force_sampling=True,
                          export_def_bones=False, export_optimize_animation_size=True)
print("EXPORTED", out)
