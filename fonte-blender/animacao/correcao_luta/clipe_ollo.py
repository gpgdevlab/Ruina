import bpy,os
N=r"C:\home\claude\v4\novos"; d=N+r"\vid_ollo6"; sc=bpy.context.scene; r=sc.render; r.resolution_x,r.resolution_y,r.resolution_percentage,r.fps=1440,810,100,60
sc.view_settings.view_transform="Standard"; sc.sequence_editor_create(); S=sc.sequence_editor.strips
a,b=150,1150; L=[f for f in sorted(os.listdir(d)) if f.endswith(".png")][a:b]
s=S.new_image("luta",os.path.join(d,L[0]),1,1,fit_method="ORIGINAL")
for f in L[1:]: s.elements.append(f)
s.frame_final_duration=len(L); s.transform.scale_x=s.transform.scale_y=3; s.transform.filter="NEAREST"
w=S.new_sound("som",d+r"\q.wav",2,1-a); w.frame_final_start=1; w.frame_final_end=1+len(L)
sc.frame_start,sc.frame_end=1,len(L); i=r.image_settings
try: i.media_type="VIDEO"
except Exception: pass
i.file_format="FFMPEG"; f=r.ffmpeg; f.format="MPEG4"; f.codec="H264"; f.constant_rate_factor="HIGH"; f.audio_codec="AAC"; f.audio_bitrate=192
r.use_sequencer=True; r.use_compositing=False; r.filepath=N+r"\ollo_ferroada.mp4"; r.use_file_extension=False
bpy.ops.render.render(animation=True); print("CLIPE OK",len(L))
