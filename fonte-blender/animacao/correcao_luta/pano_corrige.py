"""Pano: (1) não decide mais a altura do corpo e para no chão; (2) peças que eram duras ganham balanço próprio; (3) sem trancos. uso: -- id entrada saida mud.json"""
import bpy,sys,json,math
import numpy as np
from mathutils import Vector,Quaternion
cid,ent,sai,mudf=sys.argv[-4:]; bpy.ops.wm.open_mainfile(filepath=ent); MUD={k:set(v) for k,v in json.load(open(mudf)).items()}
SOLTO={"calyx":["saia"],"cassio":["abal","abar","barral","barrar","bolso"],"grael":["Grael_Tabardo"],"iskra":["Veu","Tunica"],"kessa":["capa","tranca"],"nyra":["tranca"],"roma":["tranca"],"sael":["rabo","ponta","cachecol"],"ogrum":["Avental","Tachas"],"thallow":["Thallow_Sombra"],"thor":["manto_"],"varko":["cachecol"],"vespera":["Asas"],"vessra":["Vessra_Lenco"],"odrane":["Algas"],"tisne":["cabelo"]}.get(cid,[])
ARMA={"iskra":["Cajado"],"vessra":["Vessra_Adaga"]}.get(cid,[])
# nome: (peças, osso que segura, elos, modo, rigidez, raio do corpo a mais, vento)
CAD={"cassio":[("abal",["abal","barral","bolsol","bolsoal"],"pelvis",2,"z",.22,-.03,.2),("abar",["abar","barrar","bolsor","bolsoar"],"pelvis",2,"z",.22,-.03,.2)],
 "kessa":[("capa",["capa"],"spine_03",4,"z",.03,.03,1.4),("tranca",["tranca","tranca_p"],"head",4,"d",.05,.02,.6)],
 "nyra":[("tranca",["tranca","tranca_a","tranca_p"],"head",4,"d",.05,.02,.6)],
 "roma":[("tranca",["tranca","tranca_p"],"head",4,"d",.05,.02,.6)],
 "sael":[("rabo",["rabo"],"head",4,"d",.38,.02,.6),("ponta",["ponta0","pontab0"],"spine_03",4,"z",.10,.03,5.0)],
 "grael":[("tab_f",["Grael_Tabardo"],"pelvis",3,"z",.06,.03,.0),("tab_t",["Grael_Tabardo"],"pelvis",3,"z",.06,.03,.8)],
 "calyx":[("saia_f",["saia"],"pelvis",3,"z",.12,.03,.0),("saia_t",["saia"],"pelvis",3,"z",.12,.03,.8)],
 "thor":[("saia_f",["saia","saia_b"],"pelvis",2,"z",.15,.03,.0),("saia_t",["saia","saia_b"],"pelvis",2,"z",.15,.03,.4)]}.get(cid,[])
MIST={"cassio":.45,"grael":.6,"calyx":.5,"thor":.45,"odrane":.85}.get(cid,1.0)
# ossos que já existiam: a pose desenhada fica só onde o pano faz parte do golpe (especial, entrada, vitória)
VELHOS={"thor":[("manto",["manto_%d"%i for i in range(4)],.04,.05,1.2)],"iskra":[("veu%d"%i,["veu_%d_a"%i,"veu_%d_b"%i],.10,.03,.9) for i in range(6)],"thallow":[("capa",["capa_1","capa_2"],.06,.04,1.2)],"vessra":[("capa",["capa_1","capa_2","capa_3"],.05,.04,1.2)],"ogrum":[("avental",["avental_1","avental_2"],.10,.05,.0)],"varko":[("lenco",["lenco"],.12,.02,7.0)]}.get(cid,[])
POSADAS={"special","intro","victory"}
SUAVE={"iskra":"veu_","thallow":"capa_","vespera":"wing_","thor":"manto_","vessra":"capa_"}.get(cid)
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones); sc=bpy.context.scene
ms=[o for o in bpy.data.objects if o.type=="MESH" and not o.hide_render and o.parent==arm]; AT=arm.animation_data_create()
if AT.action is None: AT.action=bpy.data.actions["idle"]
ACT=[a for a in bpy.data.actions if a.layers and any('"calf_l"' in f.data_path for f in a.layers[0].strips[0].channelbags[0].fcurves)]
def usa(a):
    AT.action=a
    if a.slots: AT.action_slot=a.slots[0]
    f0,f1=map(round,a.frame_range); return f0,f1
def chao(a):
    p=a.get("chao"); return p or ("livre" if a.name.startswith("jump") else "pes")
us={o.name:np.unique(np.array([i for p in o.data.polygons for i in p.vertices],int)) for o in ms}
def zmin(L,dg):
    r=9
    for o in L:
        ev=o.evaluated_get(dg); m=ev.data; c=np.zeros(len(m.vertices)*3); m.vertices.foreach_get("co",c); M=np.array(ev.matrix_world); c=c.reshape(-1,3)[us[o.name]]
        if len(c): r=min(r,float((c@M[2,:3]+M[2,3]).min()))
    return r
solto=[o for o in ms if any(o.name.startswith(p) for p in SOLTO)]; armas=[o for o in ms if o.name in ARMA]; corpo=[o for o in ms if o not in solto and o not in armas]
# ---- 2: ossos de balanço
if CAD or VELHOS:
    info=[]
    for nome,pecas,anc,n,modo,rig,ra,ve in CAD:
        O=[bpy.data.objects[p] for p in pecas]; C=np.array([arm.matrix_world.inverted()@o.matrix_world@v.co for o in O for v in o.data.vertices])
        if modo=="z": s=C[:,2].max()-C[:,2]
        else:
            h=np.array(arm.data.bones["head"].head_local); r=C[np.argsort(C[:,2])[-max(6,len(C)//25):]].mean(0) if nome!="rabo" else C[np.argsort(np.abs(C[:,1]))[:12]].mean(0); s=np.linalg.norm(C-r,axis=1)
        lado=(C[:,1]<np.median(C[:,1])) if nome.endswith("_f") else (C[:,1]>=np.median(C[:,1])) if nome.endswith("_t") else np.ones(len(C),bool)
        T=np.linspace(0,s.max(),n+1); T=np.array([.30,.62,s.max()]) if nome in("abal","abar") else T; J=[]
        for t in T:
            k=(np.abs(s-t)<=(s.max()/(2*n)*.9 if nome not in('abal','abar') else .06))&lado; J.append(C[k].mean(0) if k.any() else C[np.argmin(np.abs(s-t))])
        if modo=="z":
            for q,t in zip(J,T): q[2]=C[:,2].max()-t
        info.append((nome,O,anc,n,T,J,(s,C[:,1]),rig,ra,ve))
    bpy.context.view_layer.objects.active=arm; arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
    for nome,O,anc,n,T,J,s,*_ in info:
        pai=arm.data.edit_bones[anc]
        for i in range(n):
            b=arm.data.edit_bones.new(f"solto_{nome}_{i}"); b.head=Vector(J[i]); b.tail=Vector(J[i+1]); b.parent=pai; pai=b
    bpy.ops.object.mode_set(mode="OBJECT"); arm.data.bones.update()
    for nome,O,anc,n,T,J,s,*_ in info:
        k0=0; d=T[1]; s,Y=s; my=np.median(Y); ly=max(.02,(Y.max()-Y.min())*.25)
        for o in O:
            g=[o.vertex_groups.get(f"solto_{nome}_{i}") or o.vertex_groups.new(name=f"solto_{nome}_{i}") for i in range(n)]; velhos=[x for x in o.vertex_groups if not x.name.startswith("solto_")]
            for v in o.data.vertices:
                x=s[k0]/d; meu=1.0 if nome[-2:] not in("_f","_t") else max(0,min(1,.5+(my-Y[k0])/(2*ly)*(1 if nome.endswith("_f") else -1))); k0+=1; preso=1-MIST*(1-max(0,1-x/.35)) if nome not in("abal","abar") else 1-MIST*max(0,min(1,(x*d-.30)/.25)); w={}
                if nome in('abal','abar'): x=max(0,(x*d-.30)/.32)
                c=x-.5; i=int(math.floor(c)); f=c-i; f=f*f*(3-2*f)
                w[max(0,min(n-1,i))]=1-f; w[max(0,min(n-1,i+1))]=w.get(max(0,min(n-1,i+1)),0)+f
                if not nome.endswith("_t"):
                  for e in list(v.groups):
                    if not o.vertex_groups[e.group].name.startswith("solto_"): o.vertex_groups[e.group].add([v.index],e.weight*preso,"REPLACE")
                for i,p in w.items():
                    if p>1e-4: g[i].add([v.index],p*(1-preso)*meu,"ADD")
    for nome,N_,rig,ra,ve in VELHOS: info.append((nome,None,arm.data.bones[N_[0]].parent.name,len(N_),None,N_,None,rig,ra,ve))
    PB=arm.pose.bones; B=arm.data.bones; CAP=[("pelvis","spine_03",.13),("spine_03","neck_01",.13),("neck_01","head",.07),("thigh_l","calf_l",.085),("thigh_r","calf_r",.085),("calf_l","foot_l",.06),("calf_r","foot_r",.06)]
    for a in ACT:
        f0,f1=usa(a); F=list(range(f0,f1+1)); loop=a.name in("idle","walk_fwd","walk_back","crouch"); est=[]
        for f in F:
            sc.frame_set(f); est.append(({anc:PB[anc].matrix.copy() for _,_,anc,*_ in info},[(PB[x].head.copy(),PB[y].head.copy(),r) for x,y,r in CAP]))
        for nome,O,anc,n,T,J,s,rig,ra,ve in info:
            if O is None and a.name in POSADAS: continue
            N=J if O is None else [f"solto_{nome}_{i}" for i in range(n)]; R0={b:B[b].matrix_local.to_quaternion() for b in N}; L=[B[b].length for b in N]; d0=[(B[b].tail_local-B[b].head_local).normalized() for b in N]; IA=B[anc].matrix_local.inverted(); qa=B[anc].matrix_local.to_quaternion()
            E=[]
            for M,caps in est:
                De=M[anc].to_quaternion()@qa.inverted(); fr=De@Vector((0,-1,0)); E.append((De,M[anc]@(IA@B[N[0]].head_local),caps,De@Vector((0,1,0))))
            # folga: na posição de repouso a peça já pode estar encostada no corpo; o raio nunca empurra mais do que isso
            def sim(P,V,e,dt=1/30):
                De,anc_,caps,tr=e; Q=[anc_]
                for i in range(n):
                    v=V[i]*.82+Vector((0,ve,-24.0))*dt; p=P[i]+v*dt; alvo=Q[-1]+(De@d0[i])*L[i]; p=p.lerp(alvo,rig)
                    if nome in("abal","abar") and i: p=p.lerp(Q[-1]+(Q[-1]-Q[-2]).normalized()*L[i],.7)   # lã grossa: a barra segue a linha da aba, não enrola
                    for _ in range(3):
                        for c0,c1,r in caps:
                            r+=ra; ax=c1-c0; t=max(0,min(1,(p-c0).dot(ax)/max(1e-6,ax.length_squared))); q=c0+ax*t; dd=p-q
                            if dd.length<r:
                                u=dd.copy()
                                if nome not in("abal","abar"): u.x*=.2; u=u+tr*(.5*r)
                                if u.length<1e-4: u=tr.copy()
                                p=p+u.normalized()*(r-dd.length)
                        if p.z<.03: p.z=.03
                        dn=p-Q[-1]; dn=dn if dn.length>1e-5 else Vector((0,0,-1)); p=Q[-1]+dn.normalized()*L[i]
                    Q.append(p)
                Q=Q[1:]; return Q,[((x-y)/dt) if (x-y).length<.35 else (x-y)/dt*.4 for x,y in zip(Q,P)]
            def acomoda(e,k=70):
                P=[];o=e[1]
                for i in range(n): o=o+(e[0]@d0[i])*L[i]; P.append(o)
                V=[Vector()]*n
                for _ in range(k): P,V=sim(P,V,e)
                return P,[Vector()]*n
            P,V=acomoda(E[0]); fim=None if loop else acomoda(E[-1])[0]; ini=[p-E[0][1] for p in P]; res=[]
            for c in range(4 if loop else 1):
                res=[]
                for k,e in enumerate(E):
                    if k or c:
                        da=(e[1]-E[k-1][1])*.65 if k else Vector(); P=[p+da for p in P]; P,V=sim(P,V,e)   # a peça acompanha parte do arranque do corpo
                    X=P
                    if fim and a.name not in("knockdown",): 
                        w=max(0,(k-len(E)+9)/8); w=w*w*(3-2*w); X=[x.lerp(y-E[-1][1]+e[1],w) for x,y in zip(P,fim)]
                    res.append(X)
            if loop:     # emenda o fim no começo
                m=min(8,len(res)//2); dif=[x-E[-1][1]-(y-E[0][1]) for x,y in zip(res[-1],res[0])]
                for k in range(m): w=(k+1)/m; j=len(res)-m+k; res[j]=[x-d*w for x,d in zip(res[j],dif)]
            for k,f in enumerate(F):
                pai=E[k][0]; o=E[k][1]
                for i in range(n):
                    des=(res[k][i]-o).normalized(); o=o+des*L[i]; r_=pai@d0[i]; Db=r_.rotation_difference(des)@pai; pb=PB[N[i]]; pb.rotation_mode="QUATERNION"; q=R0[N[i]].inverted()@pai.inverted()@Db@R0[N[i]]
                    if O is None and i==0: pb.location=(0,0,0); pb.keyframe_insert("location",frame=f,group=N[i])
                    pb.rotation_quaternion=q; pb.keyframe_insert("rotation_quaternion",frame=f,group=N[i]); pai=Db
        MUD[a.name]=set(range((len(F)+1)//2))
    print("BALANCO",cid,[x[0] for x in info])
# ---- 3: trancos
if SUAVE:
    PB=arm.pose.bones; N=[b.name for b in arm.data.bones if b.name.startswith(SUAVE)]; LIM=17
    for a in ACT:
        f0,f1=usa(a); F=list(range(f0,f1+1)); Q={b:[] for b in N}; pr=[]
        for f in F:
            sc.frame_set(f); pr.append(PB["spine_03"].matrix.to_quaternion())
            for b in N: Q[b].append(PB[b].matrix.to_quaternion())
        ang=lambda p,q:min(math.degrees(p.rotation_difference(q).angle),360-math.degrees(p.rotation_difference(q).angle)); mex=set(); pior=0
        for b in N:
            q=Q[b]
            for it in range(150):
                S=[k for k in range(1,len(q)) if ang(q[k-1],q[k])>max(LIM,1.4*ang(pr[k-1],pr[k]))]
                if not S: break
                if it==0: pior=max(pior,max(ang(q[k-1],q[k]) for k in S))
                T={j for k in S for j in(k-2,k-1,k,k+1) if 0<j<len(q)-1}; n=list(q)
                for j in T: n[j]=q[j-1].slerp(q[j+1],.5).slerp(q[j],.4)
                q=n; mex|=T
            Q[b]=q
        if not mex: continue
        for k in sorted(mex):
            sc.frame_set(F[k])
            for b in N:
                m=PB[b].matrix.copy(); ls=(PB[b].location.copy(),PB[b].scale.copy()); PB[b].matrix=__import__("mathutils").Matrix.LocRotScale(m.to_translation(),Q[b][k],m.to_scale()); PB[b].location,PB[b].scale=ls; bpy.context.view_layer.update()
                PB[b].keyframe_insert("rotation_quaternion" if PB[b].rotation_mode=="QUATERNION" else "rotation_euler",frame=F[k],group=b)
        MUD.setdefault(a.name,set()).update(k//2 for k in mex if k%2==0); print("SUAVE",cid,a.name,len(mex),"pior %d graus"%pior)
# ---- 1: chão
def grupo(tipo):
    g=bpy.data.node_groups.new("Pano para no chao" if tipo=="pano" else "Arma apoia no chao","GeometryNodeTree"); g.interface.new_socket("Geometry",in_out="INPUT",socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry"); g.is_modifier=True
    N=g.nodes; K=g.links.new; I=N.new("NodeGroupInput"); O=N.new("NodeGroupOutput"); so=N.new("GeometryNodeSelfObject"); oi=N.new("GeometryNodeObjectInfo"); oi.transform_space="ORIGINAL"; K(so.outputs[0],oi.inputs["Object"])
    pos=N.new("GeometryNodeInputPosition"); tp=N.new("FunctionNodeTransformPoint"); K(pos.outputs[0],tp.inputs[0]); K(oi.outputs["Transform"],tp.inputs[1]); sx=N.new("ShaderNodeSeparateXYZ"); K(tp.outputs[0],sx.inputs[0]); z=sx.outputs[2]
    def mt(op,*a):
        n=N.new("ShaderNodeMath"); n.operation=op
        for i,x in enumerate(a):
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: K(x,n.inputs[i])
        return n.outputs[0]
    if tipo=="pano":   # abaixo de 3 cm o tecido vai amassando até encostar, sem passar
        baixo=mt("ADD",.008,mt("MULTIPLY",.022,mt("EXPONENT",mt("DIVIDE",mt("SUBTRACT",z,.03),.03)))); f=mt("LESS_THAN",z,.03); nz=mt("ADD",mt("MULTIPLY",f,baixo),mt("MULTIPLY",mt("SUBTRACT",1.0,f),z))
    else:
        st=N.new("GeometryNodeAttributeStatistic"); K(I.outputs[0],st.inputs["Geometry"]); K(z,st.inputs["Attribute"]); mi=st.outputs["Min"]; ma=st.outputs["Max"]
        nz=mt("SUBTRACT",ma,mt("MULTIPLY",mt("SUBTRACT",ma,z),mt("DIVIDE",mt("SUBTRACT",ma,mt("MAXIMUM",mi,.008)),mt("SUBTRACT",ma,mi))))
    cx=N.new("ShaderNodeCombineXYZ"); K(sx.outputs[0],cx.inputs[0]); K(sx.outputs[1],cx.inputs[1]); K(nz,cx.inputs[2]); iv=N.new("FunctionNodeInvertMatrix"); K(oi.outputs["Transform"],iv.inputs[0]); t2=N.new("FunctionNodeTransformPoint"); K(cx.outputs[0],t2.inputs[0]); K(iv.outputs[0],t2.inputs[1])
    sp=N.new("GeometryNodeSetPosition"); K(I.outputs[0],sp.inputs["Geometry"]); K(t2.outputs[0],sp.inputs["Position"]); K(sp.outputs[0],O.inputs[0]); return g
antes={}
if solto or armas:
    for a in ACT:
        if chao(a)!="pes": continue
        f0,f1=usa(a); arm.location.z=0
        for i,f in enumerate(range(f0,f1+1,2)):
            sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); c=zmin(corpo,dg); p=zmin(solto+armas,dg); antes[a.name,i]=(c,p)
            if p<c-.003 or p-c<.03: MUD.setdefault(a.name,set()).add(i)
    d=[c-p for c,p in antes.values() if p<c-.003]; print("CHAO",cid,"quadros em que o pano levantava o corpo:",len(d),"pior %.2f m"%(max(d) if d else 0))
    for L,t in((solto,"pano"),(armas,"arma")):
        if L:
            g=grupo(t)
            for o in L: m=o.modifiers.new("Chao","NODES"); m.node_group=g; o["solto"]=1
    # conferência: com o corpo no chão, nada do pano passa para baixo
    pior=9
    for (an,i),(c,p) in antes.items():
        if p<c+.02:
            a=bpy.data.actions[an]; f0,_=usa(a); arm.location.z=-c; sc.frame_set(f0+2*i); pior=min(pior,zmin(solto+armas,bpy.context.evaluated_depsgraph_get()))
    print("CONFERE",cid,"ponto mais baixo do pano agora %.3f"%pior); arm.location.z=0
usa(bpy.data.actions["idle"]); sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath(sai) if ":" in sai else __import__("os").path.abspath(sai)); json.dump({k:sorted(v) for k,v in MUD.items() if v},open(mudf.replace("mudn/","mud3n/").replace("mud/","mud3/"),"w")); print("PANO FIM",cid,sum(len(v) for v in MUD.values()))
