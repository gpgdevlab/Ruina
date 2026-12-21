import bpy,os
N=r"C:\home\claude\v4\novos"; sc=bpy.context.scene; r=sc.render; r.resolution_x,r.resolution_y,r.resolution_percentage,r.fps=1920,1080,100,60
sc.view_settings.view_transform="Standard"; sc.sequence_editor_create(); S=sc.sequence_editor.strips; t=1
d=N+r"\tmp_v3"; L=[f for f in sorted(os.listdir(d)) if f.endswith(".png")]; L=[f for f in L for _ in (0,1)]
s=S.new_image("comp",os.path.join(d,L[0]),1,t,fit_method="ORIGINAL")
for f in L[1:]: s.elements.append(f)
s.frame_final_duration=len(L); t+=len(L)
d=N+r"\vid_luta2"; a,b=112,1010; L=[f for f in sorted(os.listdir(d)) if f.endswith(".png")][a:b]
s=S.new_image("luta",os.path.join(d,L[0]),1,t,fit_method="ORIGINAL")
for f in L[1:]: s.elements.append(f)
s.frame_final_duration=len(L); s.transform.scale_x=s.transform.scale_y=4; s.transform.filter="NEAREST"
if os.path.exists(d+r"\q.wav"):
    w=S.new_sound("som",d+r"\q.wav",2,t-a); w.frame_final_start=t; w.frame_final_end=t+len(L)
t+=len(L); sc.frame_start,sc.frame_end=1,t-1; i=r.image_settings
try: i.media_type="VIDEO"
except Exception as e: print(e)
i.file_format="FFMPEG"; f=r.ffmpeg; f.format="MPEG4"; f.codec="H264"; f.constant_rate_factor="HIGH"; f.gopsize=60; f.audio_codec="AAC"; f.audio_bitrate=192
r.use_sequencer=True; r.use_compositing=False; r.filepath=N+r"\antes_e_depois_2.mp4"; r.use_file_extension=False
bpy.ops.render.render(animation=True); print("VIDEO OK",t-1)
