"""golpes/: o que vale para todos os lutadores. Defesa, chute, corpo de quem apanha, pulo, queda em cada chão, chegadas."""
from icones import *

def K(n, s=0.0, **k): return norma(no_ataque(grav("kit:" + n, s, **k)))
def G(nome, alvo, f, eco=(.45, .08), **op): junta("golpes/" + nome, alvo, lambda r: bordas(sala(soma(*[c if isinstance(c, tuple) else (c,) for c in f(r)]), eco[0], eco[1], .6), .001, .03), **op)
def V(nome, n, alvo, f, **op):
    for i in range(n): G(f"{nome}_{i + 1}", alvo, f, **op)

# ---- defesa: seca e curta, diferente de acerto (o ouvido precisa saber que não doeu)
V("defesa_arma", 3, -17.5, lambda r: [(metal(r, r.uniform(560, 700), .28, .9), .7), (lamina(r, .3, r.uniform(2700, 3200), .22, .5), .35), (baque(r, 170, 80, .1, .15), .6), (tapa(r, 1200, .03), .4)])
V("defesa_madeira", 2, -17.5, lambda r: [(madeira(r, r.uniform(330, 380), .1), 1), (madeira(r, 520), .4, .015), (baque(r, 150, 75, .1, .15), .6)])
V("defesa_pedra", 2, -17.5, lambda r: [(pedra(r, .35, .3, .3), .8), (madeira(r, 210), .4), (baque(r, 150, 70, .1, .16), .7)])
V("defesa_cristal", 2, -17.5, lambda r: [(tilinta(r, .45, r.uniform(1500, 1750)), .55), (tilinta(r, .35, 2600), .25, .012), (baque(r, 170, 80, .1, .15), .7), (tapa(r, 1600, .03), .4)])
V("defesa_corpo", 3, -17.5, lambda r: [(tapa(r, r.uniform(420, 560), .06), .9), (baque(r, 150, 70, .12, .18), .9), (norma(grav("kit:foley/foley-fabric-touch", r.uniform(-3, 1))), .35)])
# ---- chutes: bota e pano
V("chute_fraco", 3, -15.5, lambda r: [(soco(r, r.uniform(.3, .45), .6), 1), (norma(grav("kit:foley/foley-fabric-touch", r.uniform(-4, 0))), .3)])
V("chute_forte", 2, -13, lambda r: [(soco(r, .9, .7), 1), (baque(r, 125, 42, .28, .4, 2.2), .6), (norma(grav("kit:foley/foley-fabric-slide", -3)), .25)])
V("ar_chute", 2, -20, lambda r: [(vento(r, .2, 350, 1500, 600, .9, peso=.5), 1), (norma(grav("kit:foley/foley-fabric-slide", r.uniform(-2, 2))), .25)])
V("ar_chute_forte", 2, -18, lambda r: [(vento(r, .3, 250, 1500, 450, .9, peso=1), 1), (norma(grav("kit:foley/foley-fabric-slide", r.uniform(-5, -2))), .35)])
# ---- do que é feito quem apanha: entra por baixo do golpe
V("corpo_metal", 2, -17, lambda r: [(metal(r, r.uniform(300, 360), .3, .8), .8), (metal(r, 700, .12, .7), .3)])
V("corpo_pedra", 2, -17, lambda r: [(pedra(r, .5, .6, .5), 1)])
V("corpo_madeira", 2, -17, lambda r: [(madeira(r, r.uniform(230, 270), .6), 1)])
V("corpo_cristal", 2, -17, lambda r: [(vidro(r, .45, .5), .8), (tilinta(r, .4, 1900), .4)])
# ---- avisos da luta
G("contra", -14, lambda r: [(lamina(r, .6, 2600, .5, .3), .5), (K("booms-and-bass/boom-hit-strong", 3, d=.7), .8), (tapa(r, 1500, .05), .5)])
G("especial", -17, lambda r: [(portal(r, .7, 50, .3, .8), .7), (brilho(r, (0, 2, 4), .05, 74, 9, .8), .4)])
G("explosao", -15, lambda r: [(K("booms-and-bass/boom-hit-strong", 2, d=.8), .8), (vidro(r, .5, .5), .4), (sombra(r, .5, .1, 700), .4)])
G("guarda_quebrada", -12, lambda r: [(vidro(r, 1.0, 1), .8), (metal(r, 392, .5, .9), .5), (K("booms-and-bass/boom-hit-strong", 0, d=1.0), .7), (pedra(r, .6, .8, .6), .4)], eco=(.7, .14))
G("defesa_perfeita", -13, lambda r: [(lamina(r, .55, 3100, .4, .35), .5), (tilinta(r, .6, 1318), .55), (tilinta(r, .5, 1975), .35, .045), (tapa(r, 2200, .03), .5), (baque(r, 190, 95, .08, .12), .5)], eco=(.6, .12))      # limpa e clara: quem ouve sabe que foi na hora
G("repelir", -15, lambda r: [(vento(r, .3, 250, 1900, 500, peso=1), 1), (baque(r, 150, 55, .16, .25, 1.8), .8), (metal(r, 520, .3, .7), .35, .02)])
G("escapou", -16, lambda r: [(tapa(r, 800, .06), .8), (metal(r, 640, .25, .8), .5), (vento(r, .25, 500, 2300, 900), .5, .02)])
G("agarra", -19, lambda r: [(vento(r, .2, 350, 1500, 700), .8), (norma(grav("kit:foley/foley-fabric-slide", -2)), .5)])
G("arremesso", -14, lambda r: [(norma(grav("kit:foley/foley-fabric-touch", -5)), .5), (vento(r, .35, 250, 1700, 500, peso=1), 1, .04), (tapa(r, 500, .07), .6)])
G("arranque", -21, lambda r: [(vento(r, .22, 400, 1700, 700, peso=.4), 1), (areia(r, .2, .04, .06, 1700), .5)])
G("pulo", -22, lambda r: [(vento(r, .2, 300, 1200, 600, peso=.4), .8), (norma(grav("kit:foley/foley-fabric-slide", -1)), .5), (areia(r, .15, .02, .04, 1500), .4)])
G("parede", -13, lambda r: [(pedra(r, .8, .6, .7), .9), (soco(r, .8, .5), .6)])
G("ollo", -17, lambda r: [(robo(r, trato(serra(curva_exp(.25, (0, 330), (.1, 520), (.25, 410))), [np.full(N(.25), v) for v in (500., 1600., 2700., 3500., 4600.)])), .3), (tapa(r, 1300, .04), .6), (tilinta(r, .35, 1650), .4)])

# ---- o chão de cada palco: pousar (leve) e cair (o corpo inteiro)
def _chao(r, c, p):
    """p: 0 = pousa, 1 = cai"""
    b = (baque(r, 125 - 20 * p, 48, .1 + .2 * p, .2 + .25 * p, 1.6 + .6 * p), .8 + .2 * p)
    if c == "pedra": return [b, (pedra(r, .2 + .5 * p, .3 + .4 * p, .25 + .5 * p), .5 + .2 * p)]
    if c == "mato": return [b, (folhas(r, .22 + .4 * p), .4 + .1 * p), (areia(r, .2 + .2 * p, .03, .07, 900), .4)]
    if c == "cristal": return [b, (tilinta(r, .4 + .3 * p, 1568), .3), (pingos(r, .3 + .5 * p, 6 + 14 * p, 2200, 6500, .03, .12, .2), .3)]
    if c == "areia": return [b, (areia(r, .3 + .4 * p, .03, .08 + .08 * p, 2100), .8)]
    if c == "terra": return [b, (areia(r, .25 + .3 * p, .02, .06 + .06 * p, 1100), .6), (pedra(r, .2, .8, .3 + .2 * p), .25)]
    if c == "metal": return [b, (metal(r, r.uniform(225, 265), .3 + .5 * p, .7), .55 + .2 * p), (metal(r, 610, .2 + .3 * p, .7), .35)]
    if c == "fundo": return [(baixa(b[0], 300), 1.2), (bolhas(r, .35 + .5 * p, 7 + 12 * p, 160, 800), .5), (baixa(areia(r, .4 + .3 * p, .06, .12, 900), 900), .8)]
    return [b, (areia(r, .28 + .3 * p, .03, .08 + .05 * p, 3300), .5), (gelo(r, .25 + .3 * p, .7), .35)]                                       # neve: "crunch"
for _c in ("pedra", "mato", "cristal", "areia", "terra", "metal", "fundo", "neve"):
    V("pouso_" + _c, 2, -21.5, lambda r, c=_c: _chao(r, c, 0)); V("queda_" + _c, 2, -15, lambda r, c=_c: _chao(r, c, 1), eco=(.55, .1))

# ---- aberturas: o cristal que cai no Santuário e as naves que saltam no Cânion
def _queda(r):   # 2,05 s: o cristal vem do espaço, assobiando cada vez mais grave e mais perto
    d = 2.05; f = curva_exp(d, (0, 1900), (d, 230)); e = curva(d, (0, .05), (1.2, .5), (1.98, 1), (d, .2)); return [(np.sin(fase(f)) * e, .18), (np.sin(fase(f * 1.5)) * e, .1), (varre(ruido(d, r), f * 1.6, 1.2) * e, 1.5), (baixa(ruido(d, r, 1.4), 200) * e ** 2, 1.3), (dura(brilho(r, (10, 7, 5, 2, 0, -3, -5), .22, 74, 98, 2.0), d) * e, .35)]
G("chegada_queda", -14, _queda, eco=(1.4, .12))
G("chegada_impacto", -9.5, lambda r: [(trovao(r, 3.4, 1), .7), (K("cinematic-hits/cinematic-slam-massive", -2, d=3.4), .9), (pedra(r, 1, 1, 1.8), .7), (vidro(r, 1.8, 1), .5), (toca([(0, 38, 3, 118), (0, 50, 3, 112), (0, 57, 3, 108), (0, 62, 3, 104)], 14, d=3.4, cauda=1.5), .25), (brilho(r, (0, 5, 2, 7, 4, 9), .16, 74, 98, 2.4), .3, .5)], eco=(1.8, .2))
def _salto(r):   # a nave rasga o céu e freia: 0,28 s de risco e o estouro do ar
    d = .3; f = curva_exp(d, (0, 150), (d, 2100)); return [(varre(ruido(d, r), f, .9) * curva(d, (0, .05), (d, 1)), 1.8), (np.sin(fase(f * .5)) * curva(d, (0, 0), (d, 1)), .4), (K("booms-and-bass/boom-hit-strong", -5, d=2.4), 1, .28), (fogo(r, 2.2, .04, 500, .1), .6, .28), (baixa(ruido(2.6, r, 1.3), 260) * curva(2.6, (0, 1), (2.6, 0)), 1.6, .28), (servo(r, 1.2, 230, 70, .1), .15, .35)]
G("chegada_salto", -13, _salto, eco=(1.6, .16))
