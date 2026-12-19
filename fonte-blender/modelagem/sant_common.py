"""Utilitários comuns do cenário 'O Santuário Partido' (nós de material, malhas por bmesh)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise

def nodes(mat):
    nt = mat.node_tree
    return nt.nodes, nt.links.new

def new_mat(name):
    m = bpy.data.materials.new(name)
    return m, m.node_tree.nodes, m.node_tree.links.new, m.node_tree.nodes["Principled BSDF"]

def N(Nd, kind, **inp):
    n = Nd.new(kind)
    for k, v in inp.items():
        if k.startswith("_"): setattr(n, k[1:], v)
        else: n.inputs[k].default_value = v
    return n

def ramp(Nd, stops, interp="LINEAR"):
    r = Nd.new("ShaderNodeValToRGB"); cr = r.color_ramp; cr.interpolation = interp
    while len(cr.elements) < len(stops): cr.elements.new(0.5)
    for el, (p, c) in zip(cr.elements, stops):
        el.position = p; el.color = c if len(c) == 4 else (*c, 1)
    return r

def math_node(Nd, L, op, a, b=None, clamp=False):
    m = Nd.new("ShaderNodeMath"); m.operation = op; m.use_clamp = clamp
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): m.inputs[i].default_value = x
        else: L(x, m.inputs[i])
    return m.outputs[0]

def mix_rgb(Nd, L, fac, a, b, blend="MIX"):
    m = Nd.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = blend
    for sock, x in ((m.inputs["Factor"], fac), (m.inputs["A"], a), (m.inputs["B"], b)):
        if isinstance(x, (int, float)): sock.default_value = x
        elif isinstance(x, tuple): sock.default_value = x if len(x) == 4 else (*x, 1)
        else: L(x, sock)
    return m.outputs["Result"]

def link_obj(name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    return ob

def fbm(p, oct=4, lac=2.0, gain=0.5):
    a, f, s = 1.0, 1.0, 0.0
    for _ in range(oct):
        s += a * noise.noise(p * f); a *= gain; f *= lac
    return s

def setup_render(sc, samples, rx, ry, out, threads=2, transparent=False):
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.device = "CPU"
    sc.render.threads_mode = "FIXED"; sc.render.threads = threads
    sc.render.film_transparent = transparent
    sc.render.resolution_x = rx; sc.render.resolution_y = ry; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = -1.0
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    sc.render.filepath = out
    sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 16
