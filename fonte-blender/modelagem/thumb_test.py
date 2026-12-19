import bpy, sys, math
from mathutils import Quaternion, Vector
args=sys.argv[sys.argv.index("--")+1:]
t1x,t1z,t2x,t3x=map(float,args[:4]); out=args[4]
bpy.ops.wm.open_mainfile(filepath="out/bira_tex.blend")
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
R=lambda ax,a: Quaternion(ax,math.radians(a))
for side in "l":
    for f in ("index","middle","ring","pinky"):
        for k,a in ((1,75),(2,95),(3,60)):
            arm.pose.bones[f"{f}_0{k}_{side}"].rotation_quaternion=R((1,0,0),a)
    arm.pose.bones[f"thumb_01_{side}"].rotation_quaternion=R((1,0,0),t1x)@R((0,0,1),t1z)
    arm.pose.bones[f"thumb_02_{side}"].rotation_quaternion=R((1,0,0),t2x)
    arm.pose.bones[f"thumb_03_{side}"].rotation_quaternion=R((1,0,0),t3x)
for pb in arm.pose.bones: pb.rotation_mode="QUATERNION"
sc=bpy.context.scene
sc.render.engine="CYCLES"; sc.cycles.samples=8; sc.cycles.device="CPU"
sc.render.resolution_x=400; sc.render.resolution_y=400
hand=arm.matrix_world@arm.pose.bones["middle_01_l"].head
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera=cam
cam.location=hand+Vector((0.2,-0.35,0.05)); d=(hand-cam.location); cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); cam.data.lens=80
l=bpy.data.objects.new("l",bpy.data.lights.new("l","SUN")); sc.collection.objects.link(l); l.rotation_euler=(0.6,0.3,0.4); l.data.energy=4
sc.render.filepath=out; bpy.ops.render.render(write_still=True)
