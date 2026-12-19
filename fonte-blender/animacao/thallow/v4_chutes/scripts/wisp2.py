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
cape=max([c for c in isl if len(c)<5000 and len(c)>2000],key=len); C=V[cape]
print('cape',len(cape), C.min(0).round(2), C.max(0).round(2))
for c in [c for c in isl if len(c)==397]:
    P=V[c]; m=P.mean(0); _,_,vt=np.linalg.svd(P-m); ax=vt[0]; t=(P-m)@ax
    e0=P[t.argmin()]; e1=P[t.argmax()]
    d0=np.linalg.norm(C-e0,axis=1).min(); d1=np.linalg.norm(C-e1,axis=1).min()
    dm=min(np.linalg.norm(C-p,axis=1).min() for p in P[::20])
    print('wisp c=%s d_ends=%.3f %.3f minDist=%.3f'%(m.round(2),d0,d1,dm))
# cape corner thinness: cape vertices with y>0.6
sel=C[:,1]>0.75; print('cape far verts',sel.sum(), C[sel].min(0).round(2), C[sel].max(0).round(2))
