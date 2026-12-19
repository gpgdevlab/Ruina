"""Folha de quadros: morrowen_sheet.py -- saida.png az acao:frame ..."""
import sys, bpy, math
from mathutils import Vector
from PIL import Image, ImageDraw
a = sys.argv[sys.argv.index("--") + 1:]
out, az = a[0], math.radians(float(a[1])); items = a[2:]
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/morrowen/m_final.blend")
sc = bpy.context.scene
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
import os
tgt = Vector((0, 0, float(os.environ.get('TZ_', '1.0'))))
cam.location = tgt + Vector((math.sin(az), -math.cos(az), 0.08)) * float(os.environ.get('DIST', '4.4'))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 45
def light(loc, e, size, col=(1, 1, 1)):
    l = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA")); l.data.energy = e; l.data.size = size; l.data.color = col
    l.location = loc; sc.collection.objects.link(l); l.rotation_euler = (Vector((0, 0, 1.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light((2.5, -3, 3.2), 600, 2, (1, 0.93, 0.85)); light((-3, -1.5, 1.8), 150, 3, (0.7, 0.8, 1)); light((0.5, 3.5, 2.8), 500, 1.5, (0.8, 1.0, 0.6))
sc.world = bpy.data.worlds.new("W"); sc.world.color = (0.05, 0.05, 0.05)
sc.render.engine = "CYCLES"; sc.cycles.samples = 10; sc.cycles.use_denoising = True
sc.render.threads_mode = "FIXED"; sc.render.threads = 2
sc.render.resolution_x = 420; sc.render.resolution_y = 560
sc.view_settings.view_transform = "AgX"
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
ims = []
for it in items:
    n, f = it.split(":"); act = bpy.data.actions[n]
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    sc.frame_set(int(f)); sc.render.filepath = "/tmp/_mw.png"; bpy.ops.render.render(write_still=True)
    im = Image.open("/tmp/_mw.png").convert("RGB"); ImageDraw.Draw(im).text((6, 6), it, fill=(255, 255, 0)); ims.append(im)
cols = min(4, len(ims))
S = Image.new("RGB", (420 * cols, 560 * ((len(ims) + cols - 1) // cols)))
for i, im in enumerate(ims): S.paste(im, ((i % cols) * 420, (i // cols) * 560))
S.save(out)
