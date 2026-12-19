# alcance_px.py <assets_dir> <out.json> [debug_dir]
# Para cada lutador e golpe: quanto o desenho (punho, arma, pé) passa do osso da mão/pé,
# na direção cotovelo->mão (ou joelho->pé), no quadro mais esticado. Só lê PNG/JSON.
import json,sys,os,math
from PIL import Image, ImageDraw
d,out=sys.argv[1:3]; dbg=sys.argv[3] if len(sys.argv)>3 else None
G={"jab":("jab",["hand_l","hand_r"]),"direto":("cross",["hand_r","hand_l"]),"chute":("kick_front",["foot_r","foot_l"]),
   "chute_alto":("kick_round",["foot_r","foot_l"]),"soco_baixo":("crouch_punch",["hand_l","hand_r"]),
   "rasteira":("crouch_kick",["foot_r","foot_l"]),"soco_ar":("jump_punch",["hand_l","hand_r"]),"chute_ar":("jump_kick",["foot_r","foot_l"])}
PAI={"hand_l":"lowerarm_l","hand_r":"lowerarm_r","foot_l":"calf_l","foot_r":"calf_r"}
res={}
for id in sorted(os.listdir(d)):
    jp=f'{d}/{id}/pixel/{id}.json'
    if not os.path.exists(jp): continue
    J=json.load(open(jp)); ppm=J.get('px_por_metro',63); A=J['animacoes']
    pag={}
    def page(p):
        if p not in pag: pag[p]=Image.open(f'{d}/{id}/pixel/{id}_{p}.png').convert('RGBA')
        return pag[p]
    res[id]={}
    for g,(an,cand) in G.items():
        if an not in A: continue
        qs=A[an]['quadros']
        # osso que mais avança (igual ao jogo)
        best=None
        for o in cand:
            xs=[q['ossos'].get(o,[0,0])[0] for q in qs]
            ip=max(range(len(xs)),key=lambda i:xs[i]); av=xs[ip]-xs[0]
            if best and av<=best[2]+0.08: continue
            best=(o,ip,av)
        o,ip,_=best
        q=qs[ip]; x,y,w,h=q['rect']; ox,oy=q['origem']
        sp=page(q['pagina']).crop((x,y,x+w,y+h)); px=sp.load()
        def bp(n):
            v=q['ossos'][n]; return (ox+v[0]*ppm, oy-v[1]*ppm)
        hx,hy=bp(o); ex,ey=bp(PAI[o])
        dx,dy=hx-ex,hy-ey; L=math.hypot(dx,dy) or 1; dx/=L; dy/=L
        banda=(0.07 if o.startswith('hand') else 0.10)*ppm
        tmax=0.0
        for j in range(h):
            for i in range(w):
                if px[i,j][3]<128: continue
                rx,ry=i+0.5-hx,j+0.5-hy
                t=rx*dx+ry*dy; pp=abs(-rx*dy+ry*dx)
                if t>0 and pp<=banda and t>tmax: tmax=t
        # continuidade: anda do pulso para fora e para no primeiro buraco de 3 px (não pega cabelo solto)
        t=0.0; buraco=0; tfim=0.0
        while t<tmax+1:
            cx,cy=hx+dx*t,hy+dy*t; ach=False
            for s in range(-int(banda),int(banda)+1):
                qx,qy=int(cx-dy*s),int(cy+dx*s)
                if 0<=qx<w and 0<=qy<h and px[qx,qy][3]>=128: ach=True;break
            if ach: tfim=t; buraco=0
            else:
                buraco+=1
                if buraco>3: break
            t+=1
        res[id][g]={"osso":o,"pico":ip,"alem":round(tfim/ppm,3),"ant":round(L/ppm,3)}
        if dbg:
            im=sp.copy().resize((w*3,h*3),Image.NEAREST); dr=ImageDraw.Draw(im)
            dr.line((ex*3,ey*3,hx*3,hy*3),fill=(0,255,0,255),width=2)
            dr.line((hx*3,hy*3,(hx+dx*tfim)*3,(hy+dy*tfim)*3),fill=(255,0,0,255),width=2)
            os.makedirs(dbg,exist_ok=True); im.save(f'{dbg}/{id}_{g}.png')
json.dump(res,open(out,'w'),indent=1)
for id in res: print(id, {g:v['alem'] for g,v in res[id].items()})
