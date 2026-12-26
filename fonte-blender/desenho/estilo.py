"""O estilo de desenho do Ruina. Pega a guia (regiões, luz, profundidade) e devolve o desenho em pixel.
As regras vêm da identidade do jogo: sombra cor de noite, luz do pôr do sol (ou do cristal, à noite), retícula só em área grande e nunca no rosto,
nanquim mais grosso quanto maior o degrau de profundidade, contorno de papel e o golpe do logo cortando o peito.
contraluz = tela VS (cada um com a sua cor); poente = tela final (o lutador inteiro da cor do céu)."""
import numpy as np
from PIL import Image, ImageDraw
K = 4; H, W = 178, 232
TINTA, TINTA2, OSSO, LUZ = (21, 10, 36), (46, 29, 72), (246, 234, 210), (255, 243, 210)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
SOL = np.array([[21, 10, 36], [46, 24, 80], [96, 46, 112], [168, 66, 116], [226, 104, 104], [244, 152, 104], [255, 200, 115], [255, 243, 210]], float)
NOITE = np.array([[21, 10, 36], [40, 24, 84], [66, 38, 130], [98, 62, 178], [142, 98, 214], [184, 144, 238], [220, 196, 250], [246, 238, 255]], float)
def srgb(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) * 255
def borra(a, r): 
    k = np.exp(-np.arange(-int(3 * r), int(3 * r) + 1) ** 2 / (2 * r * r)); k /= k.sum(); f = lambda v: np.convolve(np.pad(v, len(k) // 2, "edge"), k, "valid"); return np.apply_along_axis(f, 1, np.apply_along_axis(f, 0, a.astype(float)))
def dentro(v, m, r):      # borra só dentro da região (a luz de uma peça não vaza para a outra)
    m = m.astype(float); return borra(v * m, r) / np.maximum(borra(m, r), 1e-3)
def bloco(a): return a[:H * K, :W * K].reshape(H, K, W, K).transpose(0, 2, 1, 3).reshape(H, W, K * K)
def mistura(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
class Guia:
    def __init__(s, arq, rala=None):
        z = np.load(arq); s.z = z; s.pnomes = s.nomes = [str(n).split("_", 1)[-1] for n in z["nomes"]]; s.cor = [tuple(srgb(c)) for c in z["cores"]]; s.pecas = [str(p) for p in z["pecas"]]
        s.mat = z["mat"].copy(); s.peca = z["peca"]; s.alfa = z["mat"] > 0; s.luz = z["luz"]; s.ao = z["ao"]; s.prof = z["prof"]; s.nor = z["nor"]; s.xy = dict(zip(map(str, z["ossos"]), z["xy"]))
        s.mechas = {n.split("#")[0] for n in s.pnomes if "#" in n}
        for k, n in enumerate(s.pnomes):      # mecha de sombra e de brilho (base.py, tons()): é o mesmo cabelo, os três tons continuam em z["cor"]
            if "#" in n and n.split("#")[0] in s.pnomes: s.mat[s.mat == k + 1] = s.pnomes.index(n.split("#")[0]) + 1
        s.rala = None; cor = z["cor"]
        if rala:      # barba por fazer não é uma peça: é pele com sombra por cima. Junta com a pele para a luz passar direto e não ter contorno em volta
            b, p = s.pnomes.index("barba") + 1, s.pnomes.index("pele") + 1; q = s.mat == b; s.mat[q] = p; cor = z["cor"].copy(); cor[q] = np.median(cor[(s.mat == p) & ~q], 0); I = Image.new("1", (W, H)); ImageDraw.Draw(I).polygon(rala, fill=1); s.rala = np.array(I)
        if "cor" in z.files: s.separa(cor.astype(float), z["emi"].astype(float))
        else: s.sub = s.mat; s.pai = np.arange(len(s.nomes) + 1)
    def separa(s, cor, emi):
        """material com textura vira até 3 tons chapados (pátina e bronze, pedra e rachadura); o que acende sozinho vira 'brilho'"""
        C = srgb(cor); s.sub = np.zeros_like(s.mat); nomes = []; cores = []; pai = [0]; ac = (emi.max(2) > .9) & s.alfa
        for k, n in enumerate(s.pnomes):
            m = s.mat == k + 1
            if not m.any(): continue
            for luz_ in (False, True):
                q = m & (ac == luz_)
                if q.sum() < (400 if not luz_ else 40): 
                    if luz_ or not q.any(): continue
                E = srgb(emi / np.maximum(1, emi.max(2, keepdims=True))) if luz_ else C; v = E[q]; nt = 1
                if not luz_ and n not in PEQ and v.std(0).max() > 9: nt = 3 if v.std(0).max() > 22 else 2
                if nt > 1:      # agrupa a cor borrada, para a mancha sair limpa
                    b = np.stack([dentro(C[..., c], q, 2.5) for c in range(3)], 2)[q]; o = np.argsort(b.sum(1)); cen = np.array([b[o[int(len(o) * f)]] for f in ((.15, .85) if nt == 2 else (.1, .5, .9))])
                    for _ in range(9): g_ = ((b[:, None] - cen) ** 2).sum(2).argmin(1); cen = np.array([b[g_ == c].mean(0) if (g_ == c).any() else cen[c] for c in range(nt)])
                else: g_ = np.zeros(len(v), int); cen = np.array([np.median(v, 0)])
                a = np.zeros(m.sum() * 0 + len(v), np.int16)
                for c in range(nt): nomes.append("brilho" if luz_ and n not in PEQ else n); cores.append(tuple(cen[c])); pai.append(k + 1); a[g_ == c] = len(nomes)
                s.sub[q] = a
        s.nomes, s.cor, s.pai = nomes, cores, np.array(pai)
    def paleta(s, P, nomes):
        """troca a cor do modelo pela cor do sprite; material com 2 ou 3 tons usa degraus vizinhos da mesma rampa"""
        for k in range(len(s.pnomes)):
            q = [j for j in range(len(s.nomes)) if s.pai[j + 1] == k + 1 and s.nomes[j] != "brilho"]; q.sort(key=lambda j: sum(s.cor[j])); n = s.pnomes[k]
            d = max(range(len(q)), key=lambda c: (s.sub == q[c] + 1).sum()) - 1 if n in s.mechas and q else 0      # cabelo: o tom que mais aparece é a cor dele; os outros são a mecha de sombra e a de brilho
            for c, j in enumerate(q):
                u = nomes.get(n); m = u[min(len(u) - 1, c * len(u) // len(q))] if u else n
                if m not in P: continue
                r = P[m]; meio = min(2, len(r) - 1) if len(r) > 3 else len(r) // 2; s.cor[j] = tuple(map(float, r[meio if u or len(q) == 1 else max(0, min(len(r) - 1, meio + c - 1 - d))]))
    def roupa(s, V, base, nomes, luzes):
        """veste a skin: rampas novas nas peças e, no que acende sozinho, a cor da luz de mesmo tom da roupa normal. V, base = {material: rampa}"""
        s.paleta(V, {**{n: (n[:-2],) for n in s.pnomes if n not in V and n[:-2] in V}, **nomes})
        for j, n in enumerate(s.nomes):
            p = s.pnomes[s.pai[j + 1] - 1]
            if n != "brilho" or not luzes: continue
            tom = lambda q: np.array(mistura(q[len(q) // 2], q[-1], .3)); c = np.array(s.cor[j]); k = p if p in luzes else p[:-2] if p[:-2] in luzes else min(luzes, key=lambda l: ((tom(base[l]) - c) ** 2).sum())
            if V[k] != base[k]: s.cor[j] = tuple(tom(V[k]))
    def m(s, *ns): return np.isin(s.mat, [i + 1 for i, n in enumerate(s.pnomes) if n in ns])
LISO = ("crista", "sangue", "veludo", "lenco", "folha_c")      # alma que é pano ou pena: guarda a cor, mas mantém a sombra
CLAREIA = {"crysse": .22}      # máscara com relevo demais: sobe a luz do rosto
ROSTO = ("pele", "mascara_n", "mascara", "porcelana")
PEQ = ("iris", "olho", "escuro", "cilio", "sobrancelha", "boca", "sombra", "pupila")
MIUDO = ("flor", "flor_c", "miolo_f")      # peça miúda demais para nanquim: sem isto o traço de uma flor cobre a flor inteira
def reduz_mat(g, peso=2.2):
    """cada pixel fica com o material que mais ocupa; traço pequeno do rosto pesa mais para não sumir"""
    B = bloco(g.sub); n = len(g.nomes); c = np.stack([(B == i).sum(2) * (peso if i and g.nomes[i - 1] in PEQ else 1.) for i in range(n + 1)], 2); return c.argmax(2)
def contorno(img, r=2, cor=OSSO):
    a = img[..., 3] > 0; b = np.zeros_like(a); h, w = a.shape
    for y in range(-r, r + 1):
        for x in range(-r, r + 1):
            if x * x + y * y <= r * r + 1: b[max(0, y):h + min(0, y), max(0, x):w + min(0, x)] |= a[max(0, -y):h + min(0, -y), max(0, -x):w + min(0, -x)]
    img[b & ~a] = (*cor, 255); return img
def dither(v):      # v contínuo -> degrau inteiro com retícula na passagem
    h, w = v.shape; T = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]; return np.floor(v + np.clip((T - .5) * .9, -.5, .5) + .5).astype(int)

FIO=(184,150,240); LUME=('brasa','raio','iris','brilho','cristal','gelo','lasca','geada')      # nunca escurece
def ilha(i,m,q,de,para):
    """mancha de luz inteira dentro da barba vira sombra (senão parece falha)"""
    a=(i==de)&m; vis=np.zeros_like(a)
    for y,x in zip(*np.nonzero(a&q)):
        if vis[y,x]: continue
        pil=[(y,x)]; vis[y,x]=True; C=[]
        while pil:
            p=pil.pop(); C.append(p)
            for v in ((p[0]+1,p[1]),(p[0]-1,p[1]),(p[0],p[1]+1),(p[0],p[1]-1)):
                if a[v] and not vis[v]: vis[v]=True; pil.append(v)
        if all(q[p] for p in C):
            for p in C: i[p]=para
    return i
def fios(q):
    """barba por fazer: 1 = sombra lisa com a borda irregular (cada coluna começa numa altura, como fio curto); 2 = risquinho solto"""
    h,w=q.shape; d=np.zeros((h,w),int)      # d = distância até a borda de cima (o fim do pelo na bochecha)
    for y in range(1,h): d[y]=np.where(q[y],d[y-1]+1,0)
    f=np.array([(x*7919+x*x*31)%11%4 for x in range(w)]); o=np.where(d>f[None],1,0)*q
    for cy in range(0,h,4):
        for cx in range(0,w,3):
            s=(cx*73856093^cy*19349663)&0xffff; y,x=cy+s%4,cx+(s>>3)%3
            if s%5<2 and y+1<h and x<w and d[y,x]>3 and d[y+1,x]>3: o[y:y+2,x]=2
    return o
def erode(a,n=1):
    for _ in range(n): b=a.copy(); b[1:]&=a[:-1]; b[:-1]&=a[1:]; b[:,1:]&=a[:,:-1]; b[:,:-1]&=a[:,1:]; a=b
    return a
def traco(g):
    """nanquim com peso: quanto maior o degrau de profundidade, mais grosso; troca de material sem degrau = fio fino"""
    p=np.where(g.alfa,g.prof,9.); p=np.where(g.alfa,p-np.median(g.prof[g.alfa]),2.); G=np.zeros(p.shape)
    for ax in (0,1):
        for q in (-2,2): A=np.roll(p,q,ax); G=np.maximum(G,np.where(g.alfa,p-A,0))      # desenha no lado de trás do degrau
    pq=g.m(*PEQ); out=np.zeros(p.shape,bool)
    for lim,r in ((.012,1),(.04,2),(.10,3)):
        e=G>lim; e&=~pq
        d=e.copy()
        for _ in range(r): b=d.copy(); b[1:]|=d[:-1]; b[:-1]|=d[1:]; b[:,1:]|=d[:,:-1]; b[:,:-1]|=d[:,1:]; d=b
        out|=d
    fino=g.m('crista'); out|=fino&(G>.0025)      # pena por pena
    M=g.mat; tro=np.zeros(p.shape,bool)
    for ax in (0,1): A=np.roll(M,2,ax); tro|=(A!=M)
    tro&=~pq&g.alfa
    for ax in (0,1): tro&=~np.isin(np.roll(M,2,ax),[i+1 for i,n in enumerate(g.pnomes) if n in PEQ])
    mi=g.m(*MIUDO); return out&g.alfa&~pq&~mi, tro&~mi
def mancha(g,cor,r):
    """luz em manchas de recorte: média dentro da região e corte seco"""
    v=np.zeros(g.mat.shape)
    for k in np.unique(g.mat[g.alfa]):
        m=g.mat==k; ys,xs=np.nonzero(m); a,b,c,d=max(0,ys.min()-24),ys.max()+24,max(0,xs.min()-24),xs.max()+24; q=r*(1.6 if g.pnomes[k-1] in ('pele','barba') else 1); M=m[a:b,c:d]; v[a:b,c:d]=np.where(M,dentro(cor[a:b,c:d],M,q),v[a:b,c:d])
    return v
def grande(v,m,lim=.22,n=90):
    """tira respingo de luz: mancha acesa com menos de n pixels apaga, e buraco pequeno fecha"""
    v=v.copy()
    for alvo in (True,False):
        a=(v>lim)==alvo; vis=np.zeros_like(a)
        for y,x in zip(*np.nonzero(a)):
            if vis[y,x]: continue
            pil=[(y,x)]; vis[y,x]=True; comp=[]
            while pil:
                p=pil.pop(); comp.append(p)
                for q in ((p[0]+1,p[1]),(p[0]-1,p[1]),(p[0],p[1]+1),(p[0],p[1]-1)):
                    if 0<=q[0]<a.shape[0] and 0<=q[1]<a.shape[1] and a[q] and not vis[q] and m[q]==m[y,x]: vis[q]=True; pil.append(q)
            if len(comp)<(n if alvo else 14):      # n = 90 na pele: a luz solta embaixo do olho vira lágrima
                for p in comp: v[p]=0. if alvo else lim+.05
    return v
def clareia(fr,m,ks):
    """rosto dentro de capuz ou elmo: sobe a luz até metade da pele ficar no tom dela"""
    for k in ks:
        q=m==k
        if q.sum()>60 and np.percentile(fr[q],50)<.46: fr=np.where(q,fr+.66-np.percentile(fr[q],50),fr)
        fr=np.where(q,fr+CLAREIA.get(QUEM,0),fr)
    return fr
def base(g):
    sol=bloco(mancha(g,g.luz[...,0],4)).mean(2); fr=bloco(mancha(g,(g.luz[...,1]*.85+g.luz[...,2]*.35)*np.clip(g.ao*1.25,.25,1),5)).mean(2); m=reduz_mat(g); fr=clareia(fr,g.pai[m],[i+1 for i,n in enumerate(g.pnomes) if n in ROSTO]); al=bloco(g.alfa).mean(2)>.5; sol=np.where(al,sol,0); pq=np.isin(m,[i+1 for i,n in enumerate(g.nomes) if n in PEQ]); sol[pq]=0; ch=[i+1 for i,n in enumerate(g.nomes) if n in ('pele','barba','cabelo')]; f=np.isin(m,ch); sol=np.where(f,grande(sol,g.pai[m]),sol); t,tro=traco(g); return sol,fr,m,al,bloco(t).mean(2),bloco(tro).mean(2)
def borda(al,lado):      # pixels da borda da silhueta voltados para um lado (1 = direita)
    a=np.zeros_like(al)
    if lado>0: a[:,:-1]=al[:,:-1]&~al[:,1:]; a[:,-1]=False; b=a.copy(); b[1:]|=a[:-1]&al[1:]; return b&al
    a[:,1:]=al[:,1:]&~al[:,:-1]; return a
def olhos(out,g,m):
    for nome in ('iris',):
        if nome not in g.nomes: continue
        k=g.nomes.index(nome)+1; a=m==k; c=g.cor[k-1]; ys,xs=np.nonzero(a)
        if not len(ys): continue
        vis=np.zeros_like(a)
        for y,x in zip(ys,xs):
            if vis[y,x]: continue
            pil=[(y,x)]; vis[y,x]=True; C=[]
            while pil:
                p=pil.pop(); C.append(p)
                for dy in(-1,0,1):
                    for dx in(-1,0,1):
                        q=(p[0]+dy,p[1]+dx)
                        if 0<=q[0]<H and 0<=q[1]<W and a[q] and not vis[q]: vis[q]=True; pil.append(q)
            y0,y1=min(p[0] for p in C),max(p[0] for p in C); x0,x1=min(p[1] for p in C),max(p[1] for p in C)
            for p in C: u=(p[0]-y0)/max(1,y1-y0); out[p][:3]=mistura(c,TINTA,.55) if u<.34 else (c if u<.75 else mistura(c,LUZ,.45))
            if len(C)>8:
                cx=(x0+x1)//2; cy=(y0+y1)//2
                for p in ((cy,cx),(cy,cx+1),(cy-1,cx),(cy-1,cx+1)):
                    if a[p]: out[p][:3]=TINTA
                out[max(y0,cy-1),max(x0,cx-1)][:3]=(255,255,255)
    return out
FIM=False; RET={}; QUEM=''; BANHO=()
def retoca(out,m,g,poente=False):
    """acabamento à mão: [(cor, [(x,y) da linha])], em pixels do desenho; quebra = passa por pontos"""
    for cor,pts in RET.get(QUEM,[]):
        if poente:
            if sum(cor)>250: continue      # remendo de pele: lá a cor é outra
            cor=TINTA
        for (x0,y0),(x1,y1) in zip(pts,pts[1:] or pts):
            n=max(abs(x1-x0),abs(y1-y0),1)
            for k in range(n+1): x,y=round(x0+(x1-x0)*k/n),round(y0+(y1-y0)*k/n); out[y,x,:3]=cor; out[y,x,3]=255
def fecha(out,corte=None,dx=4):
    if corte:      # o golpe que corta o nome do jogo corta o desenho: a parte de baixo escorrega e a luz sai da fresta
        x0,y0,inc=corte; yy,xx=np.mgrid[:H,:W]; lin=y0-(xx-x0)*inc; baixo=yy>lin; o=np.zeros_like(out); o[~baixo]=out[~baixo]; b=np.where(baixo[...,None],out,0).astype(np.uint8); b=np.roll(b,dx,1); b[:,:dx]=0; s=b[...,3]>0; o[s]=b[s]; f=(np.abs(yy-lin)<1.0)&(np.roll(out[...,3],dx//2,1)>0); o[f]=(*LUZ,255); out=o
    out=np.pad(out,((3,0),(3,3),(0,0)))
    if FIM: out=np.pad(out[:,3:],((0,0),(0,3),(0,0))); yy,xx=np.mgrid[:out.shape[0],:out.shape[1]]; out[yy>=np.floor(178-xx/20)]=0; out=contorno(out); out[yy>=np.floor(178-xx/20)]=0; return out
    return contorno(out)
def grau(x,g,m):
    d=dither(x); s=np.rint(x).astype(int); liso=np.isin(m,[i+1 for i,q in enumerate(g.nomes) if q in PEQ or q in ROSTO or q in('olho','iris')]); return np.where(liso,s,d)
def aquece(c,cor,k,ganho):
    """luz por cima da cor sem apagar a cor: primeiro clareia o próprio tom, depois tinge"""
    b=tuple(min(255.,x*ganho+14) for x in c); return mistura(b,cor,k)
def contraluz(g,corte=None,ac=(),noite=False):
    """sombra é a noite, luz é o pôr do sol, e no meio a cor do lutador"""
    sol,fr,m,al,ln,tro=base(g); out=np.zeros((H,W,4),np.uint8)
    for k,n in enumerate(g.nomes):
        r=(m==k+1)&al
        if not r.any(): continue
        c=g.cor[k]; fr_=mistura(mistura(c,TINTA,.42),(176,48,112),.34) if n in('pele','barba') else mistura(mistura(c,TINTA,.55),(74,42,140),.28); R=np.array([TINTA,fr_,c,aquece(c,(176,128,250) if noite else (255,186,104),.26,1.35),aquece(c,(232,214,255) if noite else (255,226,170),.52,1.7)]); x=np.clip(fr*3.1-.35,0,2.); x=np.where(sol>.22,3.+(sol>.62),x); i=np.clip(grau(x,g,m),0,4)
        if n in ('pele','barba'): i=np.clip(i,1,4); i=i if g.rala is None else ilha(i,r,g.rala,2,1)
        if n in PEQ or n in MIUDO: i=np.clip(i,2 if n!='flor' else 1,4)
        if n=='brilho': out[r,:3]=c; out[r,3]=255; continue
        if n in ac and n not in LISO: i=np.clip(i+(i<2),2 if n in LUME else 1,4)
        out[r,:3]=R[i][r]; out[r,3]=255
    esc=out[...,:3].astype(int).sum(2)<150; d=al&(ln>.40); out[d&~esc,:3]=TINTA; out[d&esc,:3]=TINTA2; d=al&(tro>.5)&~d&~esc; out[d,:3]=(out[d,:3]*.45+np.array(TINTA)*.55).astype(np.uint8)
    if g.rala is not None:
        o=fios(g.rala&al&np.isin(m,[k+1 for k,n in enumerate(g.nomes) if n=='pele']))
        for v,k in ((1,.17),(2,.40)): out[o==v,:3]=(out[o==v,:3]*(1-k)+np.array((52,30,52))*k).astype(np.uint8)
    e=borda(al,-1)&(m>0); out[e,:3]=FIO; olhos(out,g,m); retoca(out,m,g); return fecha(out,corte)
def poente(g,corte=None,ac=(),noite=False):
    """o lutador inteiro feito de pôr do sol; só o que é a alma dele guarda a cor própria"""
    R=NOITE if noite else SOL
    sol,fr,m,al,ln,tro=base(g); out=np.zeros((H,W,4),np.uint8); lum=np.zeros((H,W))
    for k,n in enumerate(g.nomes): lum[m==k+1]=(np.dot(g.cor[k],(.3,.59,.11))/255)**.7
    x=np.clip(fr*1.25,0,1)*(1.1+4.2*lum); x=np.where(sol>.22,x*.4+3.0+2.6*lum+1.0*(sol>.62),x); i=np.clip(grau(x,g,m),0,7); pl=np.isin(m,[k+1 for k,n in enumerate(g.nomes) if n=='pele']); i=np.where(pl,np.maximum(i,2+(fr>.45)+(fr>.62)),i)
    if g.rala is not None:
        for k in (4,3): i=ilha(i,pl,g.rala,k,k-1)
        o=fios(g.rala&al&pl); i=np.where(o==2,np.maximum(i-1,1),i)
    out[al,:3]=R[i][al]; out[al,3]=255
    if g.rala is not None: out[o==1,:3]=(out[o==1,:3]*.86+R[1]*.14).astype(np.uint8)
    for k,n in enumerate(g.nomes):
        r=(m==k+1)&al
        if n=='olho': out[r,:3]=LUZ; continue
        if n=='brilho': out[r,:3]=g.cor[k] if min(g.cor[k])<235 else LUZ; continue
        if n in (*ac,*BANHO) and r.any(): c=g.cor[k]; Q=np.array([mistura(c,TINTA,.6),mistura(c,TINTA,.25),c,mistura(c,LUZ,.35),mistura(c,LUZ,.8)]); j=np.clip(dither(np.where(sol>.22,3.+(sol>.62),np.clip(fr*2.6,0,2))),1 if n not in PEQ else 2,4); v=np.array((.25,.45,.8,.85,.8,.45,.15,0))[i][r][:,None]; out[r,:3]=Q[j][r] if n in ac else Q[j][r]*v+out[r,:3]*(1-v)      # banho: a cor da skin manda no meio-tom, luz e sombra são do céu
    esc=out[...,:3].astype(int).sum(2)<150; d=al&(ln>.40); out[d&~esc,:3]=TINTA; out[d&esc,:3]=(66,38,110); d=al&(tro>.5)&~d&~esc; out[d,:3]=(out[d,:3]*.5+np.array(TINTA)*.5).astype(np.uint8)
    olhos(out,g,m); retoca(out,m,g,True); return fecha(out,corte)
