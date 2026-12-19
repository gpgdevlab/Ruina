import bpy, sys, math
from mathutils import Quaternion, Vector
sign=float(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath="out/bira_tex.blend")
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
def curl(sign):
    d={}
    for side in "lr":
        for f in ("index","middle","ring","pinky"):
            for k,a in ((1,75),(2,95),(3,60)):
                d[f"{f}_0{k}_{side}"]=Quaternion((1,0,0),math.radians(sign*a))
        d[f"thumb_02_{side}"]=Quaternion((0,0,1),math.radians(sign*25 if side=="l" else -sign*25))
        d[f"thumb_03_{side}"]=Quaternion((1,0,0),math.radians(sign*45))
    return d
for bn,q in curl(sign).items():
    pb=arm.pose.bones[bn]; pb.rotation_mode="QUATERNION"; pb.rotation_quaternion=q
sc=bpy.context.scene
sc.render.engine="CYCLES"; sc.cycles.samples=8; sc.cycles.device="CPU"; sc.render.resolution_x=600; sc.render.resolution_y=600
hand=arm.matrix_world@arm.pose.bones["middle_01_l"].head
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera=cam
cam.location=hand+Vector((0.25,-0.45,0.0)); 
d=(hand-cam.location); cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
cam.data.lens=60
l=bpy.data.objects.new("l",bpy.data.lights.new("l","SUN")); sc.collection.objects.link(l); l.rotation_euler=(0.6,0.3,0.4); l.data.energy=4
sc.render.filepath=f"out/test/fist_{int(sign)}.png"; bpy.ops.render.render(write_still=True)
