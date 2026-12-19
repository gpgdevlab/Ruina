"""Texturas do Bira: atributos por vértice + bake (Cycles) da cor base da pele e da calça."""
import sys, bpy, math
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/bira_geo.blend")
body = bpy.data.objects["Body"]; pants = bpy.data.objects["Pants"]
OUT = "/home/ruina/work/out/tex/"
import os; os.makedirs(OUT, exist_ok=True)
verts, uvs, faces = L.read_obj()
arm = bpy.data.objects["Armature"]
# posições das juntas = cabeças dos ossos / juntas do MH (recalcula a partir da malha original deslocada)
minz = None
def bone_head(n): return arm.data.bones[n].head_local
eyeL = None
# olhos: centro dos objetos Eye
def ocenter(name):
    o = bpy.data.objects[name]
    return o.matrix_world @ (sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices))
eL = ocenter("Eye_l"); eR = ocenter("Eye_r")
print("eyes", eL, eR)
head = bone_head("head")
mouth_z = eL.z - 0.072; mouth_y = eL.y - 0.012
def smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
me = body.data
att = me.color_attributes.new("masks", "FLOAT_COLOR", "POINT")  # R=sobrancelha G=barba B=couro cabeludo
for v in me.vertices:
    p = v.co; brow = 0.0
    for e in (eL, eR):
        sgn = 1 if e.x > 0 else -1
        if p.y > e.y + 0.012 or abs(p.x - e.x) > 0.035 or abs(p.z - e.z) > 0.04: continue
        best = 9
        for k in range(21):
            u = -1 + 2 * k / 20
            bx = e.x + sgn * (0.019 * u + 0.002); bz = e.z + 0.0185 + 0.004 * (1 - u * u) - 0.002 * u
            thick = 0.0052 - 0.0022 * (u + 1) / 2
            d = math.hypot(p.x - bx, p.z - bz) / thick
            best = min(best, d)
        brow = max(brow, 1 - smooth(0.6, 1.15, best))
    beard = 0.0
    front = p.y < head.y - 0.02
    if front:
        ax = abs(p.x)
        goatee = (1 - smooth(0.014, 0.022, ax)) * smooth(mouth_z - 0.075, mouth_z - 0.06, p.z) * (1 - smooth(mouth_z - 0.016, mouth_z - 0.009, p.z))
        must = (1 - smooth(0.022, 0.03, ax)) * smooth(mouth_z + 0.004, mouth_z + 0.008, p.z) * (1 - smooth(mouth_z + 0.016, mouth_z + 0.021, p.z))
        stub = smooth(mouth_z - 0.1, mouth_z - 0.08, p.z) * (1 - smooth(mouth_z + 0.005, mouth_z + 0.03, p.z)) * 0.32 * (1 - smooth(0.055, 0.07, ax))
        beard = max(goatee, must * 0.95, stub)
    scalp = 0.0
    rel = p - head
    if rel.length < 0.2 and p.z > eL.z - 0.075:
        top = smooth(eL.z + 0.04, eL.z + 0.055, p.z) * (1 if (p.y > eL.y + 0.03 or p.z > eL.z + 0.085) else 0)
        # laterais e nuca: degradê curto
        behind_ear = p.y > eL.y + 0.055
        side = smooth(eL.z - 0.005, eL.z + 0.03, p.z) * (smooth(0.062, 0.07, abs(p.x)) if p.y > eL.y + 0.045 else 0)
        nape = smooth(eL.z - 0.075, eL.z - 0.02, p.z) * smooth(head.y + 0.03, head.y + 0.06, p.y)
        scalp = max(top, side * 0.75, nape * 0.75)
    att.data[v.index].color = (brow, beard, scalp, 1)

def n(nt, t, **kw):
    x = nt.nodes.new(t)
    for k, v in kw.items(): setattr(x, k, v)
    return x
def bake_mat(name, img_name, size, build):
    img = bpy.data.images.new(img_name, size, size, alpha=False, float_buffer=False)
    m = bpy.data.materials.new(name); nt = m.node_tree
    for x in list(nt.nodes): nt.nodes.remove(x)
    outp = n(nt, "ShaderNodeOutputMaterial")
    em = n(nt, "ShaderNodeEmission")
    nt.links.new(em.outputs[0], outp.inputs[0])
    col = build(nt)
    nt.links.new(col, em.inputs[0])
    tex = n(nt, "ShaderNodeTexImage"); tex.image = img; nt.nodes.active = tex
    return m, img
def mix(nt, a, b, fac):
    mx = n(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MIX")
    nt.links.new(fac, mx.inputs[0]) if not isinstance(fac, float) else None
    if isinstance(fac, float): mx.inputs[0].default_value = fac
    for i, src in ((6, a), (7, b)):
        if isinstance(src, tuple): mx.inputs[i].default_value = src
        else: nt.links.new(src, mx.inputs[i])
    return mx.outputs[2]
def mul(nt, a, b, mode="MULTIPLY", clamp=True):
    m = n(nt, "ShaderNodeMath", operation=mode, use_clamp=clamp)
    for i, s in enumerate((a, b)):
        if isinstance(s, float): m.inputs[i].default_value = s
        else: nt.links.new(s, m.inputs[i])
    return m.outputs[0]
def mask_img(nt, fname):
    t = n(nt, "ShaderNodeTexImage"); t.image = bpy.data.images.load(f"{L.DATA}/textures/{fname}")
    t.image.colorspace_settings.name = "Non-Color"; return t.outputs[0]

def skin(nt):
    attr = n(nt, "ShaderNodeAttribute", attribute_name="masks")
    sep = n(nt, "ShaderNodeSeparateColor"); nt.links.new(attr.outputs[0], sep.inputs[0])
    tc = n(nt, "ShaderNodeTexCoord")
    nz = n(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18; nz.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], nz.inputs[0])
    nz2 = n(nt, "ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 260; nz2.inputs["Detail"].default_value = 2
    nt.links.new(tc.outputs["Object"], nz2.inputs[0])
    base = mix(nt, (0.115, 0.058, 0.034, 1), (0.085, 0.040, 0.024, 1), nz.outputs[0])
    base = mix(nt, base, (0.13, 0.055, 0.04, 1), mul(nt, nz2.outputs[0], 0.25))  # leve variação avermelhada (poros)
    ao = n(nt, "ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.04
    aof = n(nt, "ShaderNodeMath", operation="POWER"); nt.links.new(ao.outputs["AO"], aof.inputs[0]); aof.inputs[1].default_value = 0.8
    base = mix(nt, (0.04, 0.018, 0.012, 1), base, aof.outputs[0])
    base = mix(nt, base, (0.072, 0.030, 0.028, 1), mask_img(nt, "mpfb_lips.jpg"))
    base = mix(nt, base, (0.30, 0.19, 0.15, 1), mask_img(nt, "mpfb_fingernails.jpg"))
    base = mix(nt, base, (0.30, 0.19, 0.15, 1), mask_img(nt, "mpfb_toenails.jpg"))
    base = mix(nt, base, (0.07, 0.034, 0.022, 1), mul(nt, mask_img(nt, "mpfb_eyelids.jpg"), 0.6))
    # fios: ruído esticado
    hn = n(nt, "ShaderNodeTexNoise"); hn.inputs["Scale"].default_value = 900; hn.inputs["Detail"].default_value = 1
    nt.links.new(tc.outputs["Object"], hn.inputs[0])
    hair_tex = n(nt, "ShaderNodeMath", operation="GREATER_THAN"); nt.links.new(hn.outputs[0], hair_tex.inputs[0]); hair_tex.inputs[1].default_value = 0.47
    dark = (0.008, 0.006, 0.005, 1)
    base = mix(nt, base, dark, mul(nt, sep.outputs[0], mul(nt, hair_tex.outputs[0], 0.35, "ADD")))
    base = mix(nt, base, dark, mul(nt, sep.outputs[1], mul(nt, hair_tex.outputs[0], 0.25, "ADD")))
    base = mix(nt, base, (0.012, 0.009, 0.008, 1), mul(nt, sep.outputs[2], mul(nt, hair_tex.outputs[0], 0.45, "ADD")))
    return base

def cloth(nt):
    tc = n(nt, "ShaderNodeTexCoord")
    w1 = n(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="X"); w1.inputs["Scale"].default_value = 900
    w2 = n(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="Y"); w2.inputs["Scale"].default_value = 900
    for w in (w1, w2): nt.links.new(tc.outputs["UV"], w.inputs[0])
    weave = mul(nt, w1.outputs[1], w2.outputs[1], "ADD")
    base = mix(nt, (0.78, 0.76, 0.70, 1), (0.70, 0.68, 0.62, 1), mul(nt, weave, 0.5))
    sep = n(nt, "ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nz = n(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7; nz.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], nz.inputs[0])
    # poeira/terra da roda perto da barra e nos joelhos
    low = n(nt, "ShaderNodeMapRange"); low.inputs[1].default_value = 0.35; low.inputs[2].default_value = 0.08
    nt.links.new(sep.outputs[2], low.inputs[0])
    dust = mul(nt, low.outputs[0], nz.outputs[0])
    base = mix(nt, base, (0.38, 0.30, 0.22, 1), mul(nt, dust, 0.9))
    ao = n(nt, "ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.03
    base = mix(nt, (0.30, 0.29, 0.27, 1), base, ao.outputs["AO"])
    return base

sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.device = "CPU"
sc.render.bake.margin = 16
# UV cilíndrico pra calça (trama alinhada com a perna)
zs = [v.co.z for v in pants.data.vertices]; z0, z1 = min(zs), max(zs)
uvl = pants.data.uv_layers.active
for poly in pants.data.polygons:
    cx = 0.11 if poly.center.x > 0 else -0.11
    us = []
    for li in poly.loop_indices:
        co = pants.data.vertices[pants.data.loops[li].vertex_index].co
        th = (math.atan2(co.y, co.x - cx) / (2 * math.pi)) % 1.0
        us.append([th, co.z])
    # evita costura atravessando o polígono
    if max(u[0] for u in us) - min(u[0] for u in us) > 0.5:
        for u in us:
            if u[0] < 0.5: u[0] += 1.0
    for li, (th, z) in zip(poly.loop_indices, us):
        uvl.data[li].uv = ((0.0 if cx > 0 else 0.5) + th * 0.47, 0.02 + 0.96 * (z - z0) / (z1 - z0))
for ob, (mname, iname, size, fn) in ((body, ("bake_skin", "skin_albedo", 2048, skin)), (pants, ("bake_cloth", "pants_albedo", 1024, cloth))):
    m, img = bake_mat(mname, iname, size, fn)
    ob.data.materials.clear(); ob.data.materials.append(m)
    for o in bpy.data.objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    hidden = [o for o in bpy.data.objects if o.type == "MESH" and o is not ob and not o.hide_render]
    for o in hidden: o.hide_render = True  # sem AO de colar/fitas na pele
    bpy.ops.object.bake(type="EMIT")
    for o in hidden: o.hide_render = False
    img.filepath_raw = OUT + iname + ".png"; img.file_format = "PNG"; img.save()
    print("baked", iname)
bpy.ops.wm.save_as_mainfile(filepath="/home/ruina/work/out/bira_tex.blend")
