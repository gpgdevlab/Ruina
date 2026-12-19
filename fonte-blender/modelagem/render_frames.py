# renderiza quadros específicos: -- acao:frame acao:frame ...  (saída out/clips/frames.png)
import sys, bpy, math
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:]
az_deg = -60
if args and args[0].startswith("az="): az_deg = float(args.pop(0)[3:])
exec(open("/home/ruina/work/scripts/render_clips.py").read().split("arm = [o for o")[0].replace("args = sys.argv", "_a = sys.argv"))
sc.render.resolution_x = 420; sc.render.resolution_y = 560; sc.cycles.samples = 16; sc.cycles.use_denoising = True
az = math.radians(az_deg); tgt = Vector((0, 0, 0.95))
cam.location = tgt + Vector((math.sin(az), -math.cos(az), 0.08)) * 3.6
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
from PIL import Image, ImageDraw
ims = []
for a in args:
    n, f = a.split(":"); act = bpy.data.actions[n]
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    sc.frame_set(int(f)); sc.render.filepath = "/tmp/_f.png"; bpy.ops.render.render(write_still=True)
    im = Image.open("/tmp/_f.png").convert("RGB"); ImageDraw.Draw(im).text((4, 4), a, fill=(255, 255, 0)); ims.append(im)
S = Image.new("RGB", (420 * min(4, len(ims)), 560 * ((len(ims) + 3) // 4)))
for i, im in enumerate(ims): S.paste(im, ((i % 4) * 420, (i // 4) * 560))
S.save("/home/ruina/work/out/clips/frames.png")
