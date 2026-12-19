import sys, bpy, math
from mathutils import Vector
blend, out, mode = sys.argv[-3], sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
def mat(name, col, rough=0.5, sss=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = rough
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (0.6, 0.25, 0.12)
    return m
M = {"Body": mat("skin", (0.13, 0.06, 0.035, 1), 0.42, 0.25), "Pants": mat("cloth", (0.8, 0.79, 0.75, 1), 0.85),
     "Corda": mat("corda", (0.75, 0.55, 0.05, 1), 0.7), "Hair": mat("hair", (0.012, 0.009, 0.008, 1), 0.55),
     "Guia": mat("guia", (0.5, 0.02, 0.02, 1), 0.2), "Fitas": mat("fita", (0.05, 0.25, 0.6, 1), 0.6), "PantsTrim": mat("cloth", (0.8, 0.79, 0.75, 1), 0.85), "Eye_l": mat("eye", (0.8, 0.8, 0.78, 1), 0.1), "Eye_r": mat("eye", (0.8, 0.8, 0.78, 1), 0.1)}
for o in bpy.data.objects:
    if o.type == "MESH" and not o.data.materials and o.name in M: o.data.materials.append(M[o.name])
    if o.type == "MESH" and o.name in ("Body", "Pants") and not any(m.type == "SUBSURF" for m in o.modifiers):
        s = o.modifiers.new("Sub", "SUBSURF"); s.levels = 1; s.render_levels = 2
    if o.type == "MESH" and o.name == "Pants" and not any(m.type == "SOLIDIFY" for m in o.modifiers):
        so = o.modifiers.new("Sol", "SOLIDIFY"); so.thickness = 0.004
        o.modifiers.move(len(o.modifiers) - 1, 1)
sc = bpy.context.scene
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
tgt = Vector((0, 0, 0.95)); dist = 4.2; lens = 50
if mode == "head": tgt = Vector((0, 0, 1.74)); dist = 1.3; lens = 70
if mode == "34": tgt = Vector((0, 0, 1.0)); dist = 4.0
az = {"front": 0, "34": -35, "head": -25, "side": -90}[mode]
cam.location = tgt + Vector((math.sin(math.radians(az)), -math.cos(math.radians(az)), 0.08)) * dist
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
def light(loc, e, size, col=(1, 1, 1)):
    l = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA")); l.data.energy = e; l.data.size = size; l.data.color = col
    l.location = loc; sc.collection.objects.link(l); l.rotation_euler = (Vector((0, 0, 1.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light((2.5, -3, 3), 700, 2, (1, 0.93, 0.85)); light((-3, -1.5, 1.5), 180, 3, (0.7, 0.8, 1)); light((0.5, 3.5, 2.5), 900, 1.5, (1, 0.6, 0.35))
sc.world = bpy.data.worlds.new("W"); sc.world.color = (0.03, 0.03, 0.035)
sc.render.engine = "CYCLES"; sc.cycles.samples = int(sys.argv[-4]) if len(sys.argv) > 5 and sys.argv[-4].isdigit() else 32
sc.render.resolution_x = 800 if mode != "head" else 700; sc.render.resolution_y = 1000 if mode != "head" else 700
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
