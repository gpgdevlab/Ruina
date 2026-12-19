import sys, bpy, math
sys.path.insert(0, "/home/ruina/work/scripts")
import retarget as R
clip, f0, f1 = sys.argv[-3], int(sys.argv[-2]), int(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/body_test.blend")
tgt = bpy.data.objects["Armature"]
src = R.import_bvh(clip)
act = R.retarget(src, tgt, f0, f1, name="test")
src.hide_render = True
sc = bpy.context.scene
sc.render.resolution_x = 320; sc.render.resolution_y = 400; sc.cycles.samples = 6
cam = sc.camera; cam.location = (-3.5, -4.5, 0.6); cam.rotation_euler = (math.radians(88), 0, math.radians(-38)); cam.data.lens = 40
n = int(act.frame_range[1])
import os
os.makedirs("/home/ruina/work/out/seq", exist_ok=True)
frames = [1 + int(k * (n - 1) / 7) for k in range(8)]
tgt.animation_data.action = act
for k, f in enumerate(frames):
    sc.frame_set(f)
    sc.render.filepath = f"/home/ruina/work/out/seq/f{k}.png"
    bpy.ops.render.render(write_still=True)
print("FRAMES", frames)
