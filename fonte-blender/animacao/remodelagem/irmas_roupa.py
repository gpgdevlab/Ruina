"""Peças de roupa que a Nyra e a Sael dividem, e o começo comum das duas: corpo, rosto, cabelo e armas vêm do visual anterior
(nyra_mensageira.py, sael_sentinela.py), que continua no jogo como skin; só a roupa é nova.
veste_irma("nyra") lê o script antigo cortado nas linhas de traço, roda o corpo e o rosto e devolve as seções, para cada uma rodar as que quer."""
import sys, os, re, math; A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
from irmas import *
def veste_irma(quem, g, antigo):
    """g = globals() de quem chama. Devolve (lista de seções, última linha do script: ventos, perfil e salva)"""
    T = re.split(r"(?m)^(?=# -{20,})", open(f"{A}/{antigo}.py").read()); L = T[-1].rstrip().split("\n"); assert L[-1].startswith("M.cfg.update"); T[-1] = "\n".join(L[:-1]) + "\n"
    i = T[0].index('pinta("Corpo"'); g["__file__"] = f"{A}/{antigo}.py"; exec(compile(T[0][:i] + "rosto(bra, iri, esc, sbr, som, boc)\n", antigo, "exec"), g); return T, L[-1]
def roda(T, k, g, de=0): exec(compile(T[k][de:], "secao %d" % k, "exec"), g)
TRONCO = ("spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "pelvis")
def corpo_cor(peito, braco, ante, coxa, canela, mao=0): return lambda c, d: 0 if d in ("head", "neck_01") else mao if d[:4] in MAO else braco if d[:5] == "upper" else ante if d[:5] == "lower" else coxa if d[:5] == "thigh" else canela if d[:4] in ("calf", "foot", "ball") else coxa if d == "pelvis" else peito
CIN = {"pelvis": .5, "spine_01": .5}
def base_():
    """chamar depois de pinta() e bota(): guarda a pele e o corpo em que as peças se apoiam"""
    global PT, BC; PT = pele_de("Corpo"); BC = C.corpo; return PT, BC
AN = np.linspace(-180, 180, 41); cinta_ = lambda z0, z1, e: np.array([[tronco(g_, z, e) for g_ in AN] for z in np.linspace(z1, z0, 4)])
def cinto(nome, z0, z1, e, m, cai=0.): peca(nome, fora_de(cinta_(z0, z1, e) + np.array([[V(0, 0, cai * math.cos(math.radians(g_))) for g_ in AN]] * 4), V(0, -.03, 1.03), .013), m, CIN, True)
def blusa(nome, m, z0=.98, z1=1.42, e=.016, x=.158, decote=None): casca(nome, "Corpo", lambda P, o: np.isin(o.astype(str), TRONCO) & (P[:, 2] > z0) & (P[:, 2] < z1) & (np.abs(P[:, 0]) < x) & (decote(P) if decote else True), e, m, apara=14); C.tr = so_tronco("Corpo", nome)
def manga(nome, l, s0, s1, e, m, perfil, osso="upperarm_", ondas=0., liga=True):
    G, c_ = membro(BC, osso + l, s0, s1, -180, 180, e, 25, len(perfil), perfil=perfil)
    if ondas: G = c_ + (G - c_) * (1 + ondas * np.sin(np.radians(np.linspace(0, 360, 25)) * 5))[None, :, None]
    peca(nome + l, fora_de(G, c_, .008), m, PT if liga else osso + l, True)
def calca(m, folga=.034, ate=.66, barra=None, justa=.012):
    for l in "lr":
        G = []; N = 27; ANG = np.radians(np.linspace(0, 360, N)); tot = 1 + ate
        for osso, ss in (("thigh_" + l, np.linspace(.02, .98, 9)), ("calf_" + l, np.linspace(.10, ate, 7))):
            for s in ss: q = (s if osso[0] == "t" else 1 + s) / tot; e = justa + folga * math.sin(math.pi * min(1, q * 1.02) ** 1.5) ** .8; r = membro(BC, osso, s, s + .001, -180, 180, e, N, 2)[0][0]; c0 = r.mean(0); G.append(c0 + (r - c0) * (1 + (.012 + .022 * math.sin(math.pi * q)) * np.sin(ANG * 5 + .6 + 1.2 * q))[:, None])
        G = np.array(G); peca("calca" + l, fora_de(G, G.mean(1, keepdims=True), .008), m, PT, True)
        if barra: anel_perna("barra" + l, "calf_" + l, ate - .03, ate + .10, justa + .003, barra)
def COX(p): k = float(suave(1.0, .62, p[2])) * .75; e = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * e, "thigh_r": k * (1 - e)}
def saia(nome, g0, g1, z0, comp, mats, cor=None, r0=.024, abre=.13, NC=15, NL=10, corte=lambda x: 1., dentro=0, borda=0, peso=1.7, n=9, esp=.010, onda=0.):
    G = [[elipse(g_, z0 - comp * q, .140 + r0 + abre * q + onda * q * math.sin(i * 2.1), .128 + r0 + abre * q + onda * q * math.sin(i * 2.1), -.028) for i, g_ in enumerate(np.linspace(g0, g1, NC))] for q in np.linspace(0, 1, NL)]
    pano(nome, G, "pelvis", COX, ([1, .60, .16, .05, .015, .005] + [0] * NL)[:NL], folga=.014 + r0, vento=.6, bate=("tronco", "pernas"), peso=peso, dobra=.11, dentro=.25, inercia=.20, macio=True)
    us = np.linspace(0, NC - 1, NC * n + 1); xs = us / (NC - 1); pt_ = np.array([corte(x) for x in xs]); f = (lambda u, q: cor(u / (NC - 1), q / (NL - 1) / corte(u / (NC - 1)), q / (NL - 1))) if cor else None
    veste(nome, nome, np.tile(us, (80, 1)), np.linspace(0, 1, 80)[:, None] * pt_ * (NL - 1), esp, mats, 0, dentro, borda, desloca=.003, pinta_=f)
def faixas(nome, osso, s0, s1, n, e, m, B=None):      # tira enrolada, volta sobre volta
    for l in "lr":
        for i in range(n): a = s0 + (s1 - s0) * i / n; anel_perna("%s%d%s" % (nome, i, l), osso + l, a, a + (s1 - s0) / n * .82, e + .002 * (i % 2), m if not isinstance(m, list) else m[i % len(m)], B)
def pendura(nome, g_, z, partes, mats, e=.030):      # peça pequena presa no cinto: partes(p, lado, cima, fora)
    p, l, c_, o = base_local(g_, z, e); peca(nome, partes(p, l, c_, o), mats, "pelvis")
