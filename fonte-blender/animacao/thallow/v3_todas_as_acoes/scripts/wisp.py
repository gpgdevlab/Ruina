import bpy,numpy as np, bmesh
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/thallow/t_anim.blend")
o=bpy.data.objects['Thallow_Sombra']; me=o.data
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=np.zeros(len(bm.verts),bool); isl=[]
for v in bm.verts:
    if seen[v.index]: continue
    st=[v]; seen[v.index]=True; comp=[]
    while st:
        a=st.pop(); comp.append(a.index)
        for e in a.link_edges:
            b=e.other_vert(a)
            if not seen[b.index]: seen[b.index]=True; st.append(b)
    isl.append(comp)
V=np.array([tuple(v.co) for v in me.vertices])
for c in [c for c in isl if len(c)==397][9:11]:
    P=V[c]; m=P.mean(0); u,s,vt=np.linalg.svd(P-m); ax=vt[0]
    t=(P-m)@ax; r=np.linalg.norm((P-m)-np.outer(t,ax),axis=1)
    order=np.argsort(t)
    bins=np.linspace(t.min(),t.max(),12)
    print('len',round(t.max()-t.min(),3), [round(float(r[(t>=a)&(t<b)].max()) if ((t>=a)&(t<b)).any() else 0,3) for a,b in zip(bins,bins[1:])])
    # which end is near cape body? report end positions
    print(' ends', P[order[0]].round(2), P[order[-1]].round(2))
