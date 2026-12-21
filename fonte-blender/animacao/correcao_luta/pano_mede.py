import bpy,sys,json,re
import numpy as np
cid,ent,sai=sys.argv[-3:]; bpy.ops.wm.open_mainfile(filepath=ent)
PANO={"calyx":["saia"],"cassio":["sobretudo","aba"],"grael":["Grael_Tabardo","Grael_Capelete"],"iskra":["Veu","Tunica"],"kessa":["capa","tranca"],"nyra":["tranca","saia","aba","veu"],"sael":["cachecol","rabo","saia","aba","veu","cauda"],"roma":["tranca","saia","capa","ptery","tira"],"ogrum":["Avental"],"thallow":["Thallow_Sombra","Thallow_Tiras"],"thor":["manto","saia"],"varko":["lenco","veu","casaco"],"vessra":["Vessra_Lenco","Vessra_Tiras","Vessra_Cabelo"],"morrowen":["Morrowen_Adornos"],"vespera":["Asas","Petalas"],"limiar":["sunga"],"tisne":["lcostas"],"crysse":["Veste"],"vaelor":["calcao"],"ysolde":[],"quillon":[],"odrane":[]}[cid]
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones); sc=bpy.context.scene
al=[o for o in bpy.data.objects if o.type=="MESH" and not o.hide_render and any(o.name.startswith(p) for p in PANO)]
for o in bpy.data.objects:
    if o.type=="MESH" and o not in al: o.hide_viewport=True
E={}
for o in al:
    e=np.zeros(len(o.data.edges)*2,int); o.data.edges.foreach_get("vertices",e); e=e.reshape(-1,2); c=np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",c); c=c.reshape(-1,3); L=np.linalg.norm(c[e[:,0]]-c[e[:,1]],axis=1); k=L>.004; E[o.name]=(e[k],L[k])
arm.animation_data_create(); R={}
for a in bpy.data.actions:
    if not any('"calf_l"' in f.data_path for f in a.layers[0].strips[0].channelbags[0].fcurves): continue
    arm.animation_data.action=a
    if a.slots: arm.animation_data.action_slot=a.slots[0]
    f0,f1=map(round,a.frame_range); ant={}
    for i,x in enumerate(range(f0,f1+1,2)):
        sc.frame_set(x); dg=bpy.context.evaluated_depsgraph_get()
        for o in al:
            ev=o.evaluated_get(dg); m=ev.data
            if len(m.vertices)!=len(o.data.vertices): continue
            c=np.zeros(len(m.vertices)*3); m.vertices.foreach_get("co",c); M=np.array(ev.matrix_world); c=c.reshape(-1,3)@M[:3,:3].T+M[:3,3]
            e,L=E[o.name]; r=np.linalg.norm(c[e[:,0]]-c[e[:,1]],axis=1)/L; es=float(np.percentile(r,99)) if len(r) else 1
            pel=np.array(arm.matrix_world@arm.pose.bones["pelvis"].head); d=c-pel; mv=float(np.percentile(np.linalg.norm(d-ant[o.name],axis=1),98)) if o.name in ant else 0; ant[o.name]=d
            R.setdefault(o.name,{}).setdefault(a.name,[]).append((round(float(c[:,2].min()),3),round(es,2),round(mv,3)))
json.dump(R,open(sai,"w")); print("PANO OK",cid,[o.name for o in al])
