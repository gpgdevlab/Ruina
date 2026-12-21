"""Corrige os pés no esqueleto. blender -b --python pes_corrige.py -- <id> <entrada> <saida.blend> <mudou.json>
1) tornozelo não dobra além do limite humano: o calcanhar sobe e os dedos ficam apoiados
2) pé esticado demais volta ao limite   3) agachado: pé da frente encosta no chão   4) caminhada: passo do tamanho do que o lutador anda"""
import bpy,sys,json,math
from mathutils import Vector,Matrix,Quaternion
cid,ent,sai,rel=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=ent)
DORSI,PLANTAR,DEDO=36,-52,55
PATINA={"crysse":2,"grael":2,"odrane":2,"thallow":2,"tisne":2,"vessra":2,"varko":1}
CORPO="idle walk_fwd walk_back jab cross kick_front kick_round hit_high hit_low block getup crouch crouch_down crouch_block crouch_punch crouch_kick jump jump_kick jump_punch victory".split()+{"morrowen":["special"],"vessra":["special"],"kessa":["corrente_puxa"],"roma":["via"],"vaelor":["ascensao","ascensao_cai"],"nyra":["tesoura","tesoura_erra","tesoura_gira"]}.get(cid,[])
AG=("crouch","crouch_block","crouch_punch","crouch_down")
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones); B=arm.pose.bones; db=arm.data.bones; sc=bpy.context.scene; vl=bpy.context.view_layer
esc=[o for o in bpy.data.objects if o is not arm and not o.hide_viewport]
for o in esc: o.hide_viewport=True
MW=arm.matrix_world.copy(); MI=MW.inverted()
up=lambda: vl.update()
P=lambda n,t=False: MW@(B[n].tail if t else B[n].head)
def gira(n,q):   # gira o osso n (e os filhos) em torno da cabeça dele, no mundo
    h=P(n); R=Matrix.Translation(h)@q.to_matrix().to_4x4()@Matrix.Translation(-h); B[n].matrix=MI@R@MW@B[n].matrix; up()
def ang(a,b): return math.degrees(a.angle(b))
def rest(l):
    c=db["foot_"+l].head_local-db["calf_"+l].head_local; f=db["ball_"+l].head_local-db["foot_"+l].head_local; t=db["ball_"+l].tail_local-db["ball_"+l].head_local; return ang(c,f),ang(f,t)
R0={l:rest(l) for l in"lr"}
def joe(l):   # direção para onde o joelho aponta, perpendicular à canela
    H,K,A=P("thigh_"+l),P("calf_"+l),P("foot_"+l); k=(K-H)-(K-H).project(A-K); f=P("ball_"+l)-A; fp=f-f.project(A-K)
    return (k if k.length>.06 else fp).normalized()
def flex(l):   # + = dedos para a canela, - = pé esticado (passa do limite quando dobra além da linha da canela)
    c=(P("foot_"+l)-P("calf_"+l)).normalized(); f=P("ball_"+l)-P("foot_"+l); return math.degrees(math.atan2(f.dot(joe(l)),f.dot(c)))-R0[l][0]
def ik(l,T,frente):
    H=P("thigh_"+l); K=P("calf_"+l); A=P("foot_"+l); L1=(K-H).length; L2=(A-K).length; pe=(MW@B["foot_"+l].matrix).to_quaternion()
    d=T-H; D=min(max(d.length,abs(L1-L2)+.01),(L1+L2)*.997); u=d.normalized(); k=(K-H)-(K-H).project(A-H)
    fr=(MW@B["thigh_"+l].matrix).to_quaternion()@((MW.to_3x3()@db["thigh_"+l].matrix_local.to_3x3()).to_quaternion().inverted()@Vector((0,-1,0)))   # frente da coxa: o joelho só dobra para este lado
    if k.length<.03 or k.dot(fr)<0: k=fr.copy()
    k=(k-k.project(u)).normalized(); a=(L1*L1-L2*L2+D*D)/(2*D); h=math.sqrt(max(0,L1*L1-a*a)); K2=H+u*a+k*h
    gira("thigh_"+l,(K-H).rotation_difference(K2-H)); gira("calf_"+l,(P("foot_"+l)-P("calf_"+l)).rotation_difference(H+u*D-P("calf_"+l)))
    poe("foot_"+l,pe)
def poe(n,q): gira(n,q@(MW@B[n].matrix).to_quaternion().inverted())
def eixo(l): return (P("foot_"+l)-P("calf_"+l)).cross(joe(l)).normalized()
def torcao(l):   # pé virado para um lado diferente do joelho: gira em volta da canela
    c=(P("foot_"+l)-P("calf_"+l)).normalized(); f=P("ball_"+l)-P("foot_"+l); fp=f-f.project(c); k=joe(l)
    if fp.length<.06: return 0
    g=math.degrees(math.atan2(c.dot(k.cross(fp)),k.dot(fp)))
    if abs(g)>45 and abs(g)<150: gira("foot_"+l,Quaternion(c,math.radians((45 if g>0 else -45)-g))); return g
    return 0
act0=arm.animation_data.action if arm.animation_data else None
arm.animation_data_create()
def usa(a):
    arm.animation_data.action=a
    if a.slots: arm.animation_data.action_slot=a.slots[0]
usa(bpy.data.actions["idle"]); sc.frame_set(int(bpy.data.actions["idle"].frame_range[0])); up()
fr=sum(((P("ball_"+l)-P("foot_"+l)) for l in"lr"),Vector()); fr.z=0; FR=Vector((1,0,0))*(1 if fr.x>0 else -1) if abs(fr.x)>abs(fr.y) else Vector((0,1,0))*(1 if fr.y>0 else -1)
CH={l:P("ball_"+l).z for l in"lr"}; TOE={l:(MW@B["ball_"+l].matrix).to_quaternion() for l in"lr"}; PE={l:(MW@B["foot_"+l].matrix).to_quaternion() for l in"lr"}; TZ={l:P("foot_"+l).z for l in"lr"}
XI={l:P("foot_"+l) for l in"lr"}; PLANO=min(CH.values()); print("FRENTE",tuple(FR),{l:round(CH[l],3) for l in CH})
OS=["pelvis","spine_01","spine_02","spine_03","neck_01","head"]+[f"{n}_{l}" for l in"lr" for n in("clavicle","upperarm","lowerarm","hand")]+[f"{n}_{l}" for l in"lr" for n in("thigh","calf","foot","ball")]
def grava(a,V):
    ch=a.layers[0].strips[0].channelbags[0]; fc={(c.data_path,c.array_index):c for c in ch.fcurves}
    for n in OS:
        for prop,k in(("rotation_quaternion",4),("location",3)):
            dp=f'pose.bones["{n}"].{prop}'; ant=None
            if prop=="location" and n!="pelvis": continue
            for i in range(k):
                c=fc.get((dp,i))
                if c is None: c=ch.fcurves.new(dp,index=i) if prop!="location" else None
                if c is None: continue
                ks={round(p.co.x):p for p in c.keyframe_points}
                for x,v in V.items():
                    if x in ks: ks[x].co=(x,v[n,prop][i])
                    else: c.keyframe_points.insert(x,v[n,prop][i],options={"FAST"}).interpolation="LINEAR"
                c.update()
def le(): return {(n,p):tuple(getattr(B[n],p)) for n in OS for p in("rotation_quaternion","location")}
MUD={}; LOG=[]
def corrige(an,l,x):
    m=abs(torcao(l))>0 if an not in AG else False; f0=flex(l); joz=P("calf_"+l).z; bz=P("ball_"+l).z; chao=bz<CH[l]+.09; lim=DORSI if an in AG else DORSI-52*max(0,min(1,(bz-CH[l]-.09)/.08))   # pé solto no ar relaxa
    if f0>lim and PIOR[l][1]>46:
        e=eixo(l); dedo=(MW@B["ball_"+l].matrix).to_quaternion(); bola=P("ball_"+l); bola.z=max(PLANO,min(bola.z,CH[l])) if chao or an in AG else bola.z
        gira("foot_"+l,Quaternion(e,math.radians(-(f0-lim))*(1 if True else -1)))
        if chao or an in AG:   # apoiado: calcanhar sobe, bola do pé fica no chão
            for _ in range(8):
                if joz<.16:    # joelho no chão: só a canela levanta, o joelho não sai do lugar
                    K=P("calf_"+l); b=P("ball_"+l); r=math.hypot((b-K).length,0); dz=bola.z-b.z
                    if abs(dz)<.002: break
                    ax=(b-K).cross(Vector((0,0,1)))
                    if ax.length<1e-4: break
                    gira("calf_"+l,Quaternion(ax.normalized(),max(-.3,min(.3,dz/max(.1,Vector((b.x-K.x,b.y-K.y,0)).length)))))
                else:
                    dv=bola-P("ball_"+l)
                    if dv.length<.002: break
                    alvo=P("foot_"+l)+dv; ql=B["foot_"+l].rotation_quaternion.copy(); ik(l,alvo,FR); B["foot_"+l].rotation_quaternion=ql; up()   # tornozelo mantém o ângulo
            poe("ball_"+l,TOE[l] if an in AG else dedo)
            d=ang(P("ball_"+l)-P("foot_"+l),P("ball_"+l,True)-P("ball_"+l))-R0[l][1]
            if abs(d)>DEDO: B["ball_"+l].rotation_quaternion=Quaternion().slerp(B["ball_"+l].rotation_quaternion,DEDO/abs(d)); up()
        m=True
    elif f0<PLANTAR and PIOR[l][0]<-57 and cid!="vespera":
        e=eixo(l)
        gira("foot_"+l,Quaternion(e,math.radians(PLANTAR-f0))); m=True
    if an in AG and P("calf_"+l).z>.25:   # pé da frente do agachado: no chão
        baixo=min(P("ball_"+l).z,P("ball_"+l).z); dz=baixo-CH[l]
        if .02<dz<.2:
            ik(l,P("foot_"+l)-Vector((0,0,dz)),FR); m=True
            if flex(l)>DORSI+5: corrige("x",l,x)
    if m: LOG.append((an,x,l,round(f0),round(flex(l))))
    return m
def caminha(a,tras):
    f0,f1=map(round,a.frame_range); T=f1-f0+1; N=T/2; S=.40; beta=.5
    cen={}
    for l in"lr": cen[l]=XI[l].dot(FR)
    meio=sum(cen.values())/2; fl=max("lr",key=lambda l:cen[l]); ps=P("pelvis"); quad=[]
    for x in range(f0,f1+1):
        for l in"lr":
            fase=((x-f0)/T+(0.25 if l==fl else .75))%1
            if tras: fase=fase
            c=meio+(cen[l]-meio)*1.0
            if fase<beta: u=fase/beta; dx=S/2-S*u; lift=0; pit=max(0,(u-.7)/.3)*14
            else: u=(fase-beta)/(1-beta); w=u*u*(3-2*u); dx=-S/2+S*w; lift=.085*math.sin(math.pi*u)**1.2; pit=14*(1-u)*1.4
            if tras: dx=-dx
            quad.append((x,l,c+dx,lift,pit))
    # quanto o quadril precisa baixar para as duas pernas alcançarem
    baixa=0
    for x,l,cx,lift,pit in quad:
        sc.frame_set(x); up(); H=P("thigh_"+l); A=P("foot_"+l); L=(P("calf_"+l)-H).length+(A-P("calf_"+l)).length; t=A.copy(); t+=FR*(cx-A.dot(FR)); t.z=TZ[l]+lift; h2=max(0,(L*.985)**2-Vector((t.x-H.x,t.y-H.y,0)).length_squared); baixa=max(baixa,H.z-(t.z+math.sqrt(h2)))
    V={}
    for x in range(f0,f1+1):
        sc.frame_set(x); up()
        if baixa>0: m=(MW@B["pelvis"].matrix); m.translation.z-=min(baixa,.09); B["pelvis"].matrix=MI@m; up()
        for (y,l,cx,lift,pit) in quad:
            if y!=x: continue
            A=P("foot_"+l); t=A+FR*(cx-A.dot(FR)); lat=FR.cross(Vector((0,0,1))); q=Quaternion(lat,math.radians(-pit)); bf=P("ball_"+l)-A
            t.z=TZ[l]+lift+.17*math.sin(math.radians(pit)); ik(l,t,FR); poe("foot_"+l,q@PE[l]); poe("ball_"+l,TOE[l] if lift<.02 else q@TOE[l])
            if (P("ball_"+l)-P("foot_"+l)).z>bf.z+.12: print("AVISO pitch invertido")
        V[x]=le()
    grava(a,V); MUD[a.name]=list(range(int(N))); print("PASSO",a.name,"baixou %.3f"%baixa,"passo por quadro %.3f"%(S/(beta*N)))
def ik2(a,b,c,T):   # braço: ombro-cotovelo-punho até T, sem mudar a virada da mão
    H,K,A=P(a),P(b),P(c); L1=(K-H).length; L2=(A-K).length; q=(MW@B[c].matrix).to_quaternion(); d=T-H; D=min(max(d.length,abs(L1-L2)+.01),(L1+L2)*.998); u=d.normalized(); k=(K-H)-(K-H).project(A-H)
    if k.length<.01: k=Vector((0,0,-1))
    k=k-k.project(u); k.normalize(); x=(L1*L1-L2*L2+D*D)/(2*D); h=math.sqrt(max(0,L1*L1-x*x)); K2=H+u*x+k*h
    gira(a,(K-H).rotation_difference(K2-H)); gira(b,(P(c)-P(b)).rotation_difference(H+u*D-P(b))); poe(c,q)
ALVO={"jab":(8,18),"cross":(24,42),"kick_front":(14,18),"kick_round":(28,30),"crouch_punch":(10,22),"crouch_kick":(12,14),"jump_punch":(8,20)}
def yaw(n):
    f=(B[n].matrix@db[n].matrix_local.inverted()).to_3x3()@Vector((0,-1,0)); return math.degrees(math.atan2(f.x,-f.y))
def dif(a,b): return (a-b+180)%360-180
def corpo(an,a):
    """quadril gira primeiro, o tronco vem um instante depois e só então o braço/perna estica; pés, mãos e olhar ficam onde estavam"""
    f0,f1=map(round,a.frame_range); X=list(range(f0,f1+1)); D=[]; soco="punch" in an or an in("jab","cross")
    for x in X:
        sc.frame_set(x); up(); D.append({n:(P(n),(MW@B[n].matrix).to_quaternion()) for n in OS}|{"yp":yaw("pelvis"),"yt":yaw("spine_03"),"nk":pesc()[1]})
    pt=[f"hand_{l}" if soco else f"ball_{l}" for l in"lr"]; av=lambda i,n:D[i][n][0].dot(FR); e=max(pt,key=lambda n:max(av(i,n) for i in range(len(X)))-av(0,n)); pk=max(range(len(X)),key=lambda i:av(i,e)); s=1 if e.endswith("r") else -1
    p0=av(0,e); amp=max(.05,av(pk,e)-p0); env=[max(0,min(1,(av(i,e)-p0)/amp)) for i in range(len(X))]
    gp=max(s*dif(d["yp"],D[0]["yp"]) for d in D[:pk+1]); gt=max(s*dif(d["yt"],D[0]["yt"]) for d in D[:pk+1]); Ap=max(0,min(24,ALVO[an][0]-gp)); At=max(0,min(30,ALVO[an][1]-gt))
    if Ap<3 and At<3 and max(d["nk"] for d in D)<=46: return
    sm=lambda i:env[max(0,min(len(X)-1,i))]; V={}
    ini=next(i for i in range(len(X)) if env[i]>.25)
    def en(i,av_):    # adianta e carrega um pouco para trás antes de sair
        v=(sm(i+av_-1)+2*sm(i+av_)+sm(i+av_+1))/4; j=i+av_
        if j<ini: v-=.28*math.sin(math.pi*max(0,min(1,j/max(1,ini))))
        return v*min(1,i/2)*min(1,(len(X)-1-i)/2)
    for i,x in enumerate(X):
        sc.frame_set(x); up(); dp=s*Ap*en(i,3); dt=s*At*en(i,1)
        gira("pelvis",Quaternion((0,0,1),math.radians(dp)))
        for n in("spine_01","spine_02","spine_03"): gira(n,Quaternion((0,0,1),math.radians((dt-dp)/3)))
        for l in"lr":
            T=D[i]["hand_"+l][0]+(FR*.05*env[i]*min(1,At/20) if e=="hand_"+l else Vector()); hq=D[i]["hand_"+l][1]; ik2("upperarm_"+l,"lowerarm_"+l,"hand_"+l,T); poe("hand_"+l,hq)
            Tp=D[i]["foot_"+l][0]; w=max(0,min(1,(Tp.z-.2)/.2)); d0=(Tp-D[i]["thigh_"+l][0]).length; H=P("thigh_"+l); Tp=Tp.lerp(H+(Tp-H).normalized()*d0,w)   # perna do chute continua tão esticada quanto era
            ik(l,Tp,FR); poe("foot_"+l,D[i]["foot_"+l][1])
        poe("head",D[i]["head"][1]); q,g=pesc()
        if g>45: poe("head",(q.slerp(Quaternion(),1-45/g))@QT())
        V[x]=le()
    grava(a,V); MUD[an]=list(range((len(X)+1)//2)); print("TRONCO",an,"quadril %d->%d tronco %d->%d pescoco %d"%(gp,gp+Ap,gt,gt+At,max(d["nk"] for d in D)))
RH=None
def QT():   # virada que a cabeça teria se o pescoço estivesse reto
    r=lambda n:(MW.to_3x3()@db[n].matrix_local.to_3x3()).to_quaternion(); return (MW@B["spine_03"].matrix).to_quaternion()@r("spine_03").inverted()@r("head")
def pesc():
    q=(MW@B["head"].matrix).to_quaternion()@QT().inverted()
    if q.w<0: q.negate()
    return q,math.degrees(q.angle)
def trava(a,an):   # pé de apoio não escorrega nem gira sozinho enquanto a outra perna está no ar
    f0,f1=map(round,a.frame_range); n=0
    for x in range(f1-2,f0-1,-2):
        sc.frame_set(x+2); up(); N={l:(P("foot_"+l),P("ball_"+l),(MW@B["foot_"+l].matrix).to_quaternion(),(MW@B["ball_"+l].matrix).to_quaternion()) for l in"lr"}
        sc.frame_set(x); up(); m=False
        for l,o in("lr","rl"):
            b=P("ball_"+l); d=N[l][1]-b; d.z=0; ar=max(P("ball_"+o).z-CH[o],N[o][1].z-CH[o])>.06; v=lambda q:math.degrees(q.rotation_difference((MW@B["foot_"+l].matrix).to_quaternion()).angle); g=v(N[l][2]); g=min(g,360-g)
            if ar and b.z<CH[l]+.03 and N[l][1].z<CH[l]+.03 and (d.length>.05 or g>30) and d.length<.25: ik(l,N[l][0],FR); poe("foot_"+l,N[l][2]); poe("ball_"+l,N[l][3]); m=True
        if m: V={x:le()}; grava(a,V); MUD.setdefault(an,[]).append((x-f0)//2); n+=1
    if n: print("APOIO",an,n)
for an in CORPO:
    a=bpy.data.actions.get(an)
    if not a: continue
    usa(a); f0,f1=map(round,a.frame_range)
    if an=="walk_fwd" and PATINA.get(cid,0)>1 or an=="walk_back" and cid in PATINA: caminha(a,an=="walk_back")
    if an in ALVO: corpo(an,a)
    PIOR={l:[0,0] for l in"lr"}
    for x in range(f0,f1+1):
        sc.frame_set(x); up()
        for l in"lr": w=flex(l); PIOR[l]=[min(PIOR[l][0],w),max(PIOR[l][1],w)]
    V={}
    for x in range(f0,f1+1):
        sc.frame_set(x); up(); m=False
        for l in"lr": m=corrige(an,l,x) or m
        if m:
            V[x]=le()
            if (x-f0)%2==0: MUD.setdefault(an,[]).append((x-f0)//2)
    if V: grava(a,V)
    if an in("jab","cross","kick_front","kick_round","crouch_punch","crouch_kick"): trava(a,an)
MUD={k:sorted(set(v)) for k,v in MUD.items()}
from collections import Counter
print("MUDOU",cid,{k:len(v) for k,v in MUD.items()}); print("DEPOIS",max((z[4] for z in LOG),default=0),min((z[4] for z in LOG),default=0))
for o in esc: o.hide_viewport=False
if act0: arm.animation_data.action=act0
json.dump(MUD,open(rel,"w")); bpy.ops.wm.save_as_mainfile(filepath=sai,compress=True); print("CORRIGE OK",cid)
