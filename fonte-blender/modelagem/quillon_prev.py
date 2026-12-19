"""Prévia Cycles do Quillon: quillon_prev.py -- blend out.png [az] [samples] [acao:frame] [res] [body|head|torso|legs]"""
import sys, bpy, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
blend, out = a[0], a[1]; az = float(a[2]) if len(a) > 2 else -35; spp = int(a[3]) if len(a) > 3 else 12
act = a[4] if len(a) > 4 and a[4] != "-" else None; res = int(a[5]) if len(a) > 5 else 600
mode = a[6] if len(a) > 6 else "body"
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
tgt = Vector((0, 0, 1.0)); dist = 4.8; lens = 50
if mode == "head": tgt = Vector((0, -0.03, 1.68)); dist = 1.3; lens = 70
if mode == "torso": tgt = Vector((0, 0, 1.30)); dist = 2.0; lens = 60
if mode == "legs": tgt = Vector((0, 0, 0.5)); dist = 2.4; lens = 60
azr = math.radians(az)
cam.location = tgt + Vector((math.sin(azr), -math.cos(azr), 0.12)) * dist
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
def light(loc, e, size, col=(1, 1, 1)):
    l = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA")); l.data.energy = e; l.data.size = size; l.data.color = col
    l.location = loc; sc.collection.objects.link(l); l.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light((2.5, -3, 3.2), 900, 2.5, (1, 0.93, 0.85)); light((-3, -1.8, 1.8), 300, 3, (0.6, 0.7, 1)); light((0.8, 3.5, 2.8), 1000, 1.5, (1, 0.6, 0.6))
w = bpy.data.worlds.new("W"); sc.world = w
w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
if act:
    nme, f = act.split(":"); ac = bpy.data.actions[nme]
    if arm.animation_data is None: arm.animation_data_create()
    arm.animation_data.action = ac; arm.animation_data.action_slot = ac.slots[0]; sc.frame_set(int(f))
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = spp; sc.cycles.use_denoising = True
sc.render.threads_mode = "FIXED"; sc.render.threads = 2
sc.render.resolution_x = res; sc.render.resolution_y = int(res * 1.25) if mode == "body" else res
sc.view_settings.view_transform = "AgX"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
