# Renderiza 8 quadros de cada animação: out/clips/<nome>.png e uma folha geral
import sys, bpy, math, os
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
blend = "/home/ruina/work/out/bira_anim.blend"
bpy.ops.wm.open_mainfile(filepath=blend)
def mat(name, col, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = rough
    return m
M = {"Body": mat("p_skin", (0.13, 0.06, 0.035, 1), 0.45), "Pants": mat("p_cloth", (0.8, 0.79, 0.75, 1), 0.85),
     "Corda": mat("p_corda", (0.75, 0.55, 0.05, 1)), "Hair": mat("p_hair", (0.012, 0.009, 0.008, 1)),
     "Guia": mat("p_guia", (0.5, 0.02, 0.02, 1), 0.2), "Fitas": mat("p_fita", (0.05, 0.25, 0.6, 1)),
     "PantsTrim": mat("p_cloth", (0.8, 0.79, 0.75, 1)), "Eye_l": mat("p_eye", (0.8, 0.8, 0.78, 1)), "Eye_r": mat("p_eye", (0.8, 0.8, 0.78, 1))}
for o in bpy.data.objects:
    if o.type == "MESH" and o.name in M:
        o.data.materials.clear(); o.data.materials.append(M[o.name])
sc = bpy.context.scene
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
tgt = Vector((0, 0, 0.95)); az = math.radians(-60)
cam.location = tgt + Vector((math.sin(az), -math.cos(az), 0.1)) * 5.0
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 40
l = bpy.data.objects.new("L", bpy.data.lights.new("L", "SUN")); l.data.energy = 3.5; sc.collection.objects.link(l); l.rotation_euler = (0.7, 0.2, -0.6)
sc.world = bpy.data.worlds.new("W"); sc.world.color = (0.12, 0.12, 0.13)
sc.render.engine = "CYCLES"; sc.cycles.samples = 6; sc.cycles.use_denoising = False
sc.render.resolution_x = 240; sc.render.resolution_y = 320
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
os.makedirs("/home/ruina/work/out/clips", exist_ok=True)
from PIL import Image, ImageDraw
rows = []
for act in bpy.data.actions:
    if args and act.name not in args: continue
    arm.animation_data.action = act
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    n = int(act.frame_range[1]); frames = [1 + round(k * (n - 1) / 7) for k in range(8)]
    ims = []
    for f in frames:
        sc.frame_set(f); sc.render.filepath = "/tmp/_f.png"; bpy.ops.render.render(write_still=True)
        im = Image.open("/tmp/_f.png").convert("RGB"); ImageDraw.Draw(im).text((4, 4), f"{act.name} {f}", fill=(255, 255, 0)); ims.append(im)
    row = Image.new("RGB", (240 * 8, 320))
    for i, im in enumerate(ims): row.paste(im, (i * 240, 0))
    row.save(f"/home/ruina/work/out/clips/{act.name}.png"); rows.append(row)
    print("ROW", act.name, frames)
