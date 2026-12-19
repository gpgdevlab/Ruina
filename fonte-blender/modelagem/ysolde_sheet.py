"""Folha de quadros: ysolde_sheet.py -- out.png az acao:frame ..."""
import sys, bpy, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
out, az = a[0], float(a[1]); items = a[2:]
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/ysolde/anim.blend")
sc = bpy.context.scene
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
tgt = Vector((0, 0, 1.0)); azr = math.radians(az)
cam.location = tgt + Vector((math.sin(azr), -math.cos(azr), 0.1)) * float(__import__("os").environ.get("DIST", "5.2"))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 45
def light(loc, e, size, col=(1, 1, 1)):
    l = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA")); l.data.energy = e; l.data.size = size; l.data.color = col
    l.location = loc; sc.collection.objects.link(l); l.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light((2.5, -3, 3.2), 900, 2.5, (1, 0.93, 0.85)); light((-3, -1.8, 1.8), 300, 3, (0.6, 0.7, 1)); light((0.8, 3.5, 2.8), 1200, 1.5, (0.8, 0.6, 1.0))
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
sc.render.engine = "CYCLES"; sc.cycles.samples = 10; sc.cycles.use_denoising = True
sc.render.threads_mode = "FIXED"; sc.render.threads = 2
sc.render.resolution_x = 380; sc.render.resolution_y = 500
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
if arm.animation_data is None: arm.animation_data_create()
from PIL import Image, ImageDraw
ims = []
for it in items:
    nme, f = it.split(":"); ac = bpy.data.actions[nme]
    arm.animation_data.action = ac; arm.animation_data.action_slot = ac.slots[0]; sc.frame_set(int(f))
    sc.render.filepath = "/tmp/_ys.png"; bpy.ops.render.render(write_still=True)
    im = Image.open("/tmp/_ys.png").convert("RGB"); ImageDraw.Draw(im).text((6, 6), it, fill=(255, 230, 0)); ims.append(im)
cols = min(4, len(ims)); rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (380 * cols, 500 * rows))
for i, im in enumerate(ims): S.paste(im, ((i % cols) * 380, (i // cols) * 500))
S.save(out); print("SHEET", out)
