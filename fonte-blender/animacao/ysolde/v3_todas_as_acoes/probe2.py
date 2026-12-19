import bpy,sys,numpy as np, bmesh
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/ysolde/anim.blend")
arm=bpy.data.objects["Armature"]
for b in ("pelvis","thigh_l","calf_l","thigh_r","calf_r","spine_01"):
    B=arm.data.bones[b]; print(b, tuple(round(x,3) for x in B.head_local), tuple(round(x,3) for x in B.tail_local))
for on in ("Armor","Body"):
    ob=bpy.data.objects[on]; me=ob.data
    gi={g.index:g.name for g in ob.vertex_groups}
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    # islands
    isl=[-1]*len(bm.verts); k=0
    for v in bm.verts:
        if isl[v.index]>=0: continue
        st=[v]; isl[v.index]=k
        while st:
            u=st.pop()
            for e in u.link_edges:
                w=e.other_vert(u)
                if isl[w.index]<0: isl[w.index]=k; st.append(w)
        k+=1
    print(on,"verts",len(me.vertices),"islands",k, "mats",[m.name for m in me.materials])
    stats={}
    for v in me.vertices:
        ws={gi[g.group]:g.weight for g in v.groups if g.weight>0.01}
        th=ws.get("thigh_l",0)+ws.get("thigh_r",0)
        if th>0.5 and v.co.z>0.45:
            s=stats.setdefault(isl[v.index],[0,9,-9,set(),[]]); s[0]+=1; s[1]=min(s[1],v.co.z); s[2]=max(s[2],v.co.z)
            s[3].add(max(ws,key=ws.get)); s[4].append(ws.get("pelvis",0))
            s.append(me.polygons and 0)
    for i,s in sorted(stats.items(),key=lambda x:-x[1][0])[:40]:
        print(on,"isl",i,"n",s[0],"z %.2f-%.2f"%(s[1],s[2]),s[3],"pelvis_w %.2f"%np.mean(s[4]))
