import bpy
N=r"C:\home\claude\v4\novos"; sc=bpy.context.scene; sc.sequence_editor_create(); s=sc.sequence_editor.strips.new_movie("v",N+r"\antes_e_depois_2.mp4",1,1); a=sc.sequence_editor.strips.new_sound("a",N+r"\antes_e_depois_2.mp4",2,1)
print("DUR",s.frame_final_duration,s.fps,"AUDIO",a.frame_final_duration); r=sc.render; r.resolution_x,r.resolution_y=1920,1080; r.resolution_percentage=40; r.use_sequencer=True; sc.view_settings.view_transform="Standard"; r.image_settings.file_format="PNG"
for k,f in enumerate((200,700,1500,2300,3200,3700,4500,5000)): sc.frame_set(f); r.filepath=N+r"\logs\cw2_%d.png"%k; bpy.ops.render.render(write_still=True)
