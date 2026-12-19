import sys, bpy, math
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
L.apply_targets(verts, [
 (T+"universal-male-young-averagemuscle-averageweight.target.gz", 0.45),
 (T+"universal-male-young-maxmuscle-averageweight.target.gz", 0.55),
 (T+"african-male-young.target.gz", 0.85),
 (T+"caucasian-male-young.target.gz", 0.15),
 (T+"height/male-young-maxmuscle-averageweight-maxheight.target.gz", 0.25),
 (T+"proportions/male-young-maxmuscle-averageweight-idealproportions.target.gz", 0.8),
])
body = L.build_mesh("Body", verts, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
L.apply_weights(body, arm)
L.tpose_as_rest(arm, [body])
for p in body.data.polygons: p.use_smooth = True
sub = body.modifiers.new("Sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
# clay material
mat = bpy.data.materials.new("clay"); mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35,0.22,0.15,1)
body.data.materials.append(mat)
sc = bpy.context.scene
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam)
cam.location = (0, -5.2, 0.95); cam.rotation_euler = (math.radians(90), 0, 0); cam.data.lens = 50
sc.camera = cam
for loc, e in [((3,-3,4), 800), ((-4,-2,2), 300), ((0,4,3), 600)]:
    l = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA")); l.data.energy = e; l.data.size = 3
    l.location = loc; sc.collection.objects.link(l)
    d = Vector((0,0,1)) - Vector(loc); l.rotation_euler = d.to_track_quat('-Z','Y').to_euler()
sc.world = bpy.data.worlds.new("W"); sc.world.color = (0.05,0.05,0.06)
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.device = "CPU"
sc.render.resolution_x = 900; sc.render.resolution_y = 900
sc.render.filepath = "/home/ruina/work/out/body_test.png"
print("height", max(v.co.z for v in body.data.vertices), "bones", len(arm.data.bones))
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath="/home/ruina/work/out/body_test.blend")
