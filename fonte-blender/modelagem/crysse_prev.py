"""Prévia Cycles da Crysse (cópia de morrowen_prev.py). uso: crysse_prev.py -- blend out.png modo [samples] [esconder] [acao:frame]
modos: front 34 head back side"""
import sys, bpy, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
blend, out, mode = a[0], a[1], a[2]
spp = int(a[3]) if len(a) > 3 else 16
hide = a[4].split(",") if len(a) > 4 and a[4] else []
pose = a[5] if len(a) > 5 else None
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
for o in bpy.data.objects:
    if o.name in hide: o.hide_render = True
def attr_mat():
    m = bpy.data.materials.new("prev_attr"); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    for nm, inp in (("c_base", "Base Color"), ("c_emit", "Emission Color")):
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = nm; nt.links.new(at.outputs[0], b.inputs[inp])
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "c_rough"; nt.links.new(at.outputs["Fac"], b.inputs["Roughness"])
    b.inputs["Emission Strength"].default_value = 3.0
    return m
for o in bpy.data.objects:
    if o.type == "MESH" and "c_base" in o.data.color_attributes and not o.data.materials:
        o.data.materials.append(attr_mat())
    elif o.type == "MESH" and not o.data.materials:
        m = bpy.data.materials.new("g"); m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.25, 0.2, 0.15, 1)
        o.data.materials.append(m)
if pose:
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    n, f = pose.split(":"); act = bpy.data.actions[n]
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]; sc.frame_set(int(f))
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
tgt = Vector((0, 0, 1.0)); dist = 4.6; lens = 50; rx, ry = 800, 1000
if mode == "head": tgt = Vector((0, -0.05, 1.70)); dist = 1.35; lens = 70; rx, ry = 700, 700
if mode == "torso": tgt = Vector((0, 0, 1.35)); dist = 2.2; lens = 50; rx, ry = 800, 800
az = {"front": 0, "34": -35, "head": -25, "side": -90, "sidecam": -90, "back34": 145, "back": 180, "torso": -30, "headf": 0, "feet": -30}.get(mode, 0)
if mode == "feet": tgt = Vector((0, -0.05, 0.1)); dist = 1.1; lens = 50; rx, ry = 800, 600
if mode == "headf": tgt = Vector((0, -0.05, 1.75)); dist = 1.2; lens = 70; rx, ry = 700, 700
cam.location = tgt + Vector((math.sin(math.radians(az)), -math.cos(math.radians(az)), 0.10)) * dist
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
def light(loc, e, size, col=(1, 1, 1)):
    l = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA")); l.data.energy = e; l.data.size = size; l.data.color = col
    l.location = loc; sc.collection.objects.link(l); l.rotation_euler = (Vector((0, 0, 1.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light((2.5, -3, 3.2), 600, 2, (1, 0.93, 0.85)); light((-3, -1.5, 1.8), 150, 3, (0.7, 0.8, 1)); light((0.5, 3.5, 2.8), 500, 1.5, (0.7, 0.85, 1.0))
sc.world = bpy.data.worlds.new("W"); sc.world.color = (0.03, 0.035, 0.03)
sc.render.engine = "CYCLES"; sc.cycles.samples = spp; sc.cycles.use_denoising = True
sc.render.threads_mode = "FIXED"; sc.render.threads = 2
sc.render.resolution_x = rx; sc.render.resolution_y = ry
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
