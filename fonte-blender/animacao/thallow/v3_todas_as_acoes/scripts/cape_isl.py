import bpy,sys,numpy as np, bmesh
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/thallow/t_anim.blend")
for on in ['Thallow_Sombra','Thallow_Tiras']:
    o=bpy.data.objects[on]; me=o.data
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
    V=np.array([tuple(o.matrix_world@v.co) for v in me.vertices])
    print(on,'ilhas',len(isl))
    for c in sorted(isl,key=len,reverse=True)[:40]:
        P=V[c]; ext=P.max(0)-P.min(0)
        print('  n=%d c=%s ext=%s'%(len(c),P.mean(0).round(2),ext.round(3)))
