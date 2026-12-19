"""Luas do palco 2D como sprites (fundo transparente): esfera com crateras e terminador suave."""
import bpy, bmesh, math, sys
sys.path.insert(0, "/home/ruina/work/scripts")
from sant_common import *
from mathutils import Vector
OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/home/ruina/work/out/sant2d"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def lua(nome, base, luz, seed):
    m, Nd, L, b = new_mat(nome); Nd.remove(b)
    tc = N(Nd, "ShaderNodeTexCoord")
    mp = N(Nd, "ShaderNodeMapping"); L(tc.outputs["Object"], mp.inputs["Vector"]); mp.inputs["Location"].default_value = (seed, seed * 2, 0)
    cr = N(Nd, "ShaderNodeTexVoronoi", Scale=3.0, Randomness=0.9); L(mp.outputs[0], cr.inputs["Vector"])
    cr2 = N(Nd, "ShaderNodeTexVoronoi", Scale=9.0, Randomness=1.0); L(mp.outputs[0], cr2.inputs["Vector"])
    mares = N(Nd, "ShaderNodeTexNoise", Scale=1.2, Detail=6.0, Roughness=0.6); L(mp.outputs[0], mares.inputs["Vector"])
    fino = N(Nd, "ShaderNodeTexNoise", Scale=14.0, Detail=6.0); L(mp.outputs[0], fino.inputs["Vector"])
    col = mix_rgb(Nd, L, N(Nd, "ShaderNodeMapRange", **{"From Min": 0.45, "From Max": 0.6}).outputs[0], (*base, 1), (*[x * 0.62 for x in base], 1))
    mr = [n for n in Nd if n.type == "MAP_RANGE"][-1]; L(mares.outputs["Fac"], mr.inputs["Value"])
    anel = math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "LESS_THAN", cr.outputs["Distance"], 0.22), math_node(Nd, L, "GREATER_THAN", cr.outputs["Distance"], 0.16))
    fundo = math_node(Nd, L, "LESS_THAN", cr.outputs["Distance"], 0.16)
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", fundo, 0.3), col, (*[x * 0.5 for x in base], 1))
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", anel, 0.35), col, (1, 1, 1, 1))
    col = mix_rgb(Nd, L, math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "LESS_THAN", cr2.outputs["Distance"], 0.1), 0.25), col, (*[x * 0.55 for x in base], 1))
    col = mix_rgb(Nd, L, 0.25, col, mix_rgb(Nd, L, fino.outputs["Fac"], (0.7, 0.7, 0.7), (1.2, 1.2, 1.2)), "MULTIPLY")
    geo = N(Nd, "ShaderNodeNewGeometry")
    dp = N(Nd, "ShaderNodeVectorMath", _operation="DOT_PRODUCT"); L(geo.outputs["Normal"], dp.inputs[0]); dp.inputs[1].default_value = luz
    lit = N(Nd, "ShaderNodeMapRange", **{"From Min": -0.3, "From Max": 0.45, "To Min": 0.05, "To Max": 1.0}); L(dp.outputs["Value"], lit.inputs["Value"])
    lw = N(Nd, "ShaderNodeLayerWeight", Blend=0.3)
    limbo = math_node(Nd, L, "SUBTRACT", 1.0, math_node(Nd, L, "MULTIPLY", lw.outputs["Facing"], 0.25))
    em = N(Nd, "ShaderNodeEmission"); L(col, em.inputs["Color"])
    L(math_node(Nd, L, "MULTIPLY", math_node(Nd, L, "MULTIPLY", lit.outputs["Result"], limbo), 1.7), em.inputs["Strength"])
    L(em.outputs[0], [n for n in Nd if n.type == "OUTPUT_MATERIAL"][0].inputs["Surface"])
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=1.0)
    return link_obj(nome, bm, m)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 2.08; cam.location = (0, -10, 0); cam.rotation_euler = (math.radians(90), 0, 0)
for nome, base, luz, seed in [("lua_grande", (0.98, 0.9, 0.82), Vector((-0.55, -0.8, -0.1)).normalized(), 1.0),
                              ("lua_menor", (0.75, 0.9, 1.0), Vector((-0.8, -0.35, 0.2)).normalized(), 5.0)]:
    for o in list(sc.objects):
        if o.type == "MESH": bpy.data.objects.remove(o)
    lua(nome, base, luz, seed)
    setup_render(sc, 32, 256, 256, OUT + "/" + nome + ".png", transparent=True)
    bpy.ops.render.render(write_still=True)
