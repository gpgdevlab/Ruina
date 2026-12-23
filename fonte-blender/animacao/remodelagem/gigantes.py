"""O corpo atlético que Tisne e Limiar têm em comum: olho no lugar certo, pé sem dedos e fitas coladas na pele."""
import irmas
from irmas import *
irmas.CR = CR = V(0, -.065, 1.775); CRANIO = (V(0, -.062, 1.768), .092); ZO = 1.739
def prepara(cid, ent, escala_mao, fator={}, tira_menos=()):
    abre(ent, cid); tira(*[o.name for o in D if o.type == "MESH" and o.name != "Corpo" and not o.name.startswith(tuple(tira_menos) or ("\0",))])
    if fator: afina("Corpo", fator)
    alisa("Corpo", lambda P: (P[:, 1] < -.060) & (P[:, 2] < .085), 70); alisa("Corpo", lambda P: np.ones(len(P)) * .6, 5); D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons))
    apoia()
    for l in "lr": M.cfg.setdefault("escala", {})["hand_" + l] = escala_mao
def apoia(*mais): C.corpo = bvh("Corpo", *mais); C.tr = so_tronco("Corpo", *mais); C.R = Rosto("Corpo", eixo_y=-.065, z_olho=ZO, tapa=.010)
def lisa(G, it=5, fecha=False):
    """alisa uma grade colada no corpo: tira o serrilhado que o músculo deixa na borda da peça"""
    G = np.array(G, float)
    for _ in range(it):
        X = np.concatenate([G[:, -2:-1], G, G[:, 1:2]], 1) if fecha else np.concatenate([G[:, :1], G, G[:, -1:]], 1); Q = .5 * G + .25 * (X[:, 2:] + X[:, :-2])
        if len(G) > 2: Q[1:-1] = .6 * Q[1:-1] + .2 * (G[2:] + G[:-2])
        G = Q
    return G
def no(osso, s, g, r=.07, frente=(0, -1, 0)):
    """ponto perto da pele: s = fração do osso, g = graus em volta dele (0 = frente, positivo = lado de fora)"""
    a, c = h(osso), t(osso); d = un(c - a); f = un(np.asarray(frente, float) - d * (d @ np.asarray(frente, float))); l = np.cross(d, f); l = l * (1 if l[0] * a[0] > 0 else -1); k = math.radians(g); return a + (c - a) * s + (f * math.cos(k) + l * math.sin(k)) * r
def fita(nome, P, w, m, B=None, e=.006, sub=5, esp=.006, pesos=None, fina=(.35, 1, 1, .2)):
    """faixa colada na superfície passando pelos pontos dados (raio, listra). w = meia largura; fina = afinamento ao longo dela"""
    B = B or C.corpo; P = np.asarray(P, float); n = (len(P) - 1) * sub + 1; u = np.linspace(0, len(P) - 1, n); Q = np.stack([I(u, np.arange(len(P)), P[:, k]) for k in range(3)], 1); Q = np.array([np.array(B.find_nearest(Vector(q))[0]) for q in Q]); T = np.gradient(Q, axis=0); G = [[], [], []]
    for i in range(n):
        N = np.array(B.find_nearest(Vector(Q[i]))[1]); S = un(np.cross(N, T[i])); k = w * I(i / (n - 1), np.linspace(0, 1, len(fina)), fina)
        for j, s in enumerate((1, 0, -1)): q, nn, _, _ = B.find_nearest(Vector(Q[i] + S * s * k)); G[j].append(np.array(q) + np.array(nn) * e)
    G = np.array(G); N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); c = np.array([np.array(B.find_nearest(Vector(q))[1]) for q in G[1]]); return peca(nome, placa(G if (N[1] * c).sum() > 0 else G[:, ::-1], esp), m, pesos or pele_de("Corpo"), True)
def raio(nome, seq, w, m, **k): return fita(nome, [no(*x) if isinstance(x[0], str) else x for x in seq], w, m, **k)
def fenda_olho(mats, z0=0., t=(9, 50), alto=.013, sobe=.012, fundo=True):
    """olho em fenda, sem íris: brilho colado na órbita, inclinado para o nariz. mats = (luz, sombra em volta)"""
    R = C.R; w = lambda u: math.sin(math.pi * min(1, max(0, .06 + .90 * u)) ** .8) ** .6
    if fundo: R.remendo("orbita_", t[0] - 4, t[1] + 6, lambda u: z0 + sobe * u + (alto + .007) * w(u), lambda u: z0 + sobe * u - (alto + .005) * w(u), .0014, mats[1])
    R.remendo("olho_", *t, lambda u: z0 + sobe * u + alto * w(u) * (.55 + .45 * u), lambda u: z0 + sobe * u - alto * .75 * w(u), .0022, mats[0])
