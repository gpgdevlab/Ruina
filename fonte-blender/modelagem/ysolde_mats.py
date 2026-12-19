"""Materiais PBR finais (Principled + texturas assadas) em geo.blend -> mats.blend"""
import bpy
OUT = "/home/ruina/work/out/ysolde/"; TEX = OUT + "tex/"
bpy.ops.wm.open_mainfile(filepath=OUT + "geo.blend")
def img(name, nonc=False):
    i = bpy.data.images.load(TEX + name + ".png")
    if nonc: i.colorspace_settings.name = "Non-Color"
    return i
def tnode(nt, im, loc):
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; t.location = loc; return t
def setup(mat, base, orm=None, nrm=None, emit=None, rough=0.5, metal=0.0, estr=4.0):
    nt = mat.node_tree
    b = nt.nodes.get("Principled BSDF")
    for nd in list(nt.nodes):
        if nd.type not in ("BSDF_PRINCIPLED", "OUTPUT_MATERIAL"): nt.nodes.remove(nd)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if isinstance(base, tuple): b.inputs["Base Color"].default_value = base
    else: nt.links.new(tnode(nt, base, (-600, 300)).outputs[0], b.inputs["Base Color"])
    if orm:
        t = tnode(nt, orm, (-800, 0)); sp = nt.nodes.new("ShaderNodeSeparateColor"); sp.location = (-500, 0)
        nt.links.new(t.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[1], b.inputs["Roughness"]); nt.links.new(sp.outputs[2], b.inputs["Metallic"])
    if nrm:
        t = tnode(nt, nrm, (-800, -300)); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.location = (-500, -300)
        nt.links.new(t.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if emit:
        t = tnode(nt, emit, (-600, -600)); nt.links.new(t.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = estr
armor = bpy.data.objects["Armor"]; body = bpy.data.objects["Body"]
ms = bpy.data.materials["armadura_aco"]; mg = bpy.data.materials["armadura_ouro"]
setup(ms, img("armor_base"), img("armor_orm", True), img("armor_normal", True), img("armor_emit"), estr=3.5)
setup(mg, (1.0, 0.74, 0.32, 1), rough=0.3, metal=1.0)
mb = bpy.data.materials.get("gibao") or bpy.data.materials.new("gibao")
body.data.materials.clear(); body.data.materials.append(mb)
setup(mb, img("gibao_base"), nrm=img("gibao_normal", True), rough=0.88, metal=0.0)
for mm in (ms, mg, mb): mm.use_backface_culling = True
bpy.ops.wm.save_as_mainfile(filepath=OUT + "mats.blend")
print("MATS OK")
