import sys
sys.argv=[sys.argv[0],"--","--only","none"]
exec(open("/root/anim4/ogrum/scripts/o_anim4.py").read().replace("\nmain()\n","\n"))
bpy.ops.wm.open_mainfile(filepath="/root/anim3/ogrum/anim_v3.blend")
arm=bpy.data.objects["Ogrum"]; rig=Rig(arm)
print("LEN",rig.len)
b,l,H=rig.solve(ST)
for k in ("pelvis","thigh_l","thigh_r","upperarm_l","upperarm_r","hand_l","hand_r","head","spine_03"):
    print(k,[round(x,3) for x in C(H[k])])
