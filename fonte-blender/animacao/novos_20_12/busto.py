"""busto dos retratos a partir do blend final da v4: blender -b --python busto.py -- <id> <saida.png> <yaw> <escala> <dy> <dx>"""
import sys,bpy
sys.path.insert(0,r"C:\home\claude\v4\novos\pipeline"); import sprite_common as S
a=sys.argv[sys.argv.index("--")+1:]; cid,out=a[0],a[1]; yaw,esc,dy,dx=map(float,a[2:6])
bpy.ops.wm.open_mainfile(filepath=r"C:\home\claude\v4\novos\%s_final.blend" % cid)
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
for o in bpy.data.objects:
    if o.type=="MESH": o.hide_render=False
S.CAM_YAW=yaw; S.CAM_PITCH=4.0; cam,fo=S.setup_scene(dict(ss=1,spp=48,threads=4)); sc=bpy.context.scene
act=bpy.data.actions["idle"]; arm.animation_data_create(); arm.animation_data.action=act; arm.animation_data.action_slot=act.slots[0]; sc.frame_set(1)
head=arm.matrix_world@arm.pose.bones["head"].head; d,right,up=S.view_dirs()
cam.data.ortho_scale=esc; cam.location=head+up*dy+right*dx-d*15; r=sc.render
r.resolution_x=r.resolution_y=512; r.use_compositing=False; r.image_settings.file_format="PNG"; r.image_settings.color_mode="RGBA"; r.image_settings.color_depth="16"; r.filepath=out
bpy.ops.render.render(write_still=True); print("RETRATO OK",out)
