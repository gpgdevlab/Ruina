import json,glob,os,sys
D=sys.argv[1] if len(sys.argv)>1 else "corr/tr"
print("golpe: giro quadril / giro tronco (max-min ate o pico) | quadro de vel. max quadril<tronco<ponta | avanca quadril | dobra max | centro de massa fora da base")
for g in "jab cross kick_front kick_round crouch_punch crouch_kick".split():
    print("==",g)
    for f in sorted(glob.glob(D+"/*.json")):
        J=json.load(open(f)); L=J.get(g); c=os.path.basename(f)[:-5]
        if not L: continue
        ex=("ml","mr") if "punch" in g or g in("jab","cross") else ("bl","br")
        e=max(ex,key=lambda k:max(q[k][0] for q in L)-L[0][k][0]); pk=max(range(len(L)),key=lambda i:L[i][e][0])
        df=lambda a,b:abs((a-b+180)%360-180)
        gp=max(df(q["yp"],L[0]["yp"]) for q in L[:pk+1]); gt=max(df(q["yt"],L[0]["yt"]) for q in L[:pk+1])
        v=lambda k:max(range(1,pk+1),key=lambda i:df(L[i][k],L[i-1][k])) if pk else 0
        ve=max(range(1,pk+1),key=lambda i:((L[i][e][0]-L[i-1][e][0])**2+(L[i][e][1]-L[i-1][e][1])**2)) if pk else 0
        out=[]
        for i,q in enumerate(L):
            s=[q[k][0] for k in("bl","br") if q[k][1]<.07]
            if s: out.append((round(max(min(s)-.17-q["cm"],q["cm"]-max(s)-.10),2),i))
        o=max(out) if out else (0,0)
        print(f"  {c:9} giro {gp:4.0f}/{gt:4.0f}  seq {v('yp')},{v('yt')},{ve} pico {pk}/{len(L)}  avanca {L[pk]['pel'][0]-L[0]['pel'][0]:+.2f}  dobra {max(q['dob'] for q in L):.0f} pescoco {max(q['pes'] for q in L):.0f} incl {L[pk]['inc']:+.0f}  fora {o[0]:+.2f} q{o[1]}")
