import bpy,sys,re
from mathutils import Vector
cid=sys.argv[-1]; bpy.ops.wm.open_mainfile(filepath=f"corr/b2/{cid}.blend")
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones)
CORPO=re.compile(r"^(root|pelvis|spine_0\d|neck_01|head|(clavicle|upperarm|lowerarm|hand|thigh|calf|foot|ball)_[lr]|(thumb|index|middle|ring|pinky)_\d+_[lr]|.*twist.*)$")
ex=[b.name for b in arm.data.bones if not CORPO.match(b.name)]
print("EX",cid,ex)
for o in bpy.data.objects:
    if o.type!="MESH" or o.hide_render or o.parent!=arm: continue
    vg={g.index:g.name for g in o.vertex_groups}; d={}
    for v in o.data.vertices:
        if v.groups: n=vg[max(v.groups,key=lambda g:g.weight).group]; d[n]=d.get(n,0)+1
    e={k:v for k,v in d.items() if k in ex}
    if e or re.search("capa|manto|veu|tranca|rabo|ponta|cachecol|saia|aba|tabard|tunica|asas|lenco|sombra|cabelo|alga|cajado|adaga|martelo",o.name,re.I): print("  M",cid,o.name,len(o.data.vertices),"extra",e,"top",sorted(d,key=d.get)[-3:],"mods",[m.type for m in o.modifiers])
