"""Exporta o Morrowen (malha + rig + animações) para .glb. uso: morrowen_export.py -- saida.glb"""
import sys, bpy
out = sys.argv[sys.argv.index("--") + 1]
OUT = "/home/ruina/work/out/morrowen/"; TEX = OUT + "tex/"
bpy.ops.wm.open_mainfile(filepath=OUT + "m_anim.blend")
KEEP = {"idle", "walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round",
        "hit_high", "hit_low", "block", "knockdown", "victory"}
for a in list(bpy.data.actions):
    if a.name not in KEEP: bpy.data.actions.remove(a)
def img(name, cs="sRGB"):
    i = bpy.data.images.load(TEX + name); i.colorspace_settings.name = cs; return i
def pbr(name, prefix, emis_strength=1.0, double=False):
    m = bpy.data.materials.new(name); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(prefix + "_base.png"); nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(prefix + "_rough.png", "Non-Color"); nt.links.new(t.outputs["Color"], b.inputs["Roughness"])
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(prefix + "_normal.png", "Non-Color")
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(t.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(prefix + "_emit.png"); nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = emis_strength
    b.inputs["Metallic"].default_value = 0.0
    m.use_backface_culling = not double
    return m
casca = pbr("morrowen_casca", "body", 2.0)
adereco = pbr("morrowen_adereco", "atlas", 2.0, double=False)
olhos = bpy.data.materials.new("morrowen_olhos"); b = olhos.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.55, 1.0, 0.25, 1); b.inputs["Roughness"].default_value = 0.2
b.inputs["Emission Color"].default_value = (0.6, 1.0, 0.22, 1); b.inputs["Emission Strength"].default_value = 6.0
for o in bpy.data.objects: o.hide_render = False; o.hide_viewport = False
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
body = bpy.data.objects["BodyLow"]; body.name = "Morrowen_Corpo"
body.data.materials.clear(); body.data.materials.append(casca)
props = [o for o in bpy.data.objects if o.type == "MESH" and o is not body]
for o in props:
    o.data.materials.clear(); o.data.materials.append(olhos if o.name.startswith("Eye") else adereco)
for o in bpy.data.objects: o.select_set(False)
for o in props: o.select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects["Crown"]
bpy.ops.object.join()
adorn = bpy.context.object; adorn.name = "Morrowen_Adornos"
# folhas viram duas faces de verdade (o jogo força cull_back em todos os materiais)
import bmesh
bm = bmesh.new(); bm.from_mesh(adorn.data); uvl = bm.loops.layers.uv.active
leafs = [f for f in bm.faces if all(l[uvl].uv.x >= 0.8 for l in f.loops)]
dup = bmesh.ops.duplicate(bm, geom=leafs)
nf = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)]
bmesh.ops.reverse_faces(bm, faces=nf)
bm.normal_update()
for v in {v for f in nf for v in f.verts}: v.co -= v.normal * 0.0006
bm.to_mesh(adorn.data); bm.free()
print("folhas duplicadas", len(leafs))
for a in ("tag", "lw"):
    if a in adorn.data.attributes: adorn.data.attributes.remove(adorn.data.attributes[a])
for a in list(body.data.color_attributes): body.data.color_attributes.remove(a)
for o in bpy.data.objects: o.select_set(o.type in ("MESH", "ARMATURE"))
arm.name = "Morrowen"
if arm.animation_data: arm.animation_data.action = None
if "--blend" in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=OUT + "m_final.blend")
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True,
                          export_animations=True, export_animation_mode="ACTIONS",
                          export_skins=True, export_apply=False, export_force_sampling=True,
                          export_def_bones=False, export_optimize_animation_size=True,
                          export_image_format=("JPEG" if "--jpeg" in sys.argv else "AUTO"), export_jpeg_quality=90)
print("EXPORTED", out)
