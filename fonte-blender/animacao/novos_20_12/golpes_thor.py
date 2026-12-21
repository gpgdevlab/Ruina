"""THOR, o deus do trovão. Estilo PESADO: base larga, o martelo puxa o corpo. Todo golpe de martelo começa no chão:
o pé de trás empurra, a bacia vai, o ombro gira e a cabeça do martelo chega por último, com o corpo caindo atrás dela.
r = lado perto da câmera (braço do martelo, pé de trás). Quadros do jogo (15 fps). wr = punho (inclina o martelo)."""
from posekit import add, mix
from golpes_comum import comuns, andar, D
import math

K = 1.06
G = {"pel": (0.01, 0.0, 0.865), "pr": (14, 7, 0), "ch": (8, 10, 0), "hd": (-8, -14, 0),
     "fr": (-0.36, -0.21, 0.13), "ftr": (24, 24, 0), "kr": (1.0, -0.45, 0.0), "tor": 24.0,
     "fl": (0.36, 0.18, 0.10), "ftl": (-8, 0, 0), "kl": (1.0, 0.25, 0.1), "tol": 0.0,
     "hr": (0.34, -0.36, 0.97), "er": (-0.6, -0.6, 0.2), "hl": (0.44, 0.13, 1.34), "el": (-0.2, 0.6, -0.9),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0}
CR = D(G, pel=(-.04, 0, .52), pr=(12, 20, 0), ch=(6, 16, 0), hd=(-6, -30, 0), fl=(.34, .19, .10), kl=(1, .35, .45), fr=(-.36, -.22, .145), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0,
       hr=(.30, -.40, .64), hl=(.44, .13, .96))
TUCK = D(G, pel=(0, 0, 1.08), pr=(12, 20, 0), ch=(6, 16, 0), hd=(-6, -30, 0), fl=(.24, .18, .66), ftl=(-6, 30, 0), kl=(1, .2, .7), fr=(-.14, -.21, .56), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0,
         hr=(.30, -.38, 1.20), hl=(.44, .13, 1.48))


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=.8)
    # SOCO FRACO: a luva de ferro da frente, curta, com o ombro atrás
    ja = add(G, pel=(-.012, 0, -.012), hl=(-.10, 0, -.02), ch=(4, 0, 0))
    js = h.punch(D(G, pel=(.075, 0, .845), pr=(20, 8, 0), ch=(16, 8, 0), hd=(-24, -14, 0), fl=(.44, .18, .10), el=(0, .2, -1), fr=(-.34, -.21, .14), ftr=(22, 32, 0), tor=32.0, hr=(.28, -.40, .98)), "l", 1, .01, 1.10)
    M["jab"] = [(0, G), (1, ja, "out"), (2, js, "out3"), (3, h.punch(add(js, pel=(.012, 0, -.004)), "l", 1, .0, 1.10), "lin"), (4, mix(js, G, .6), "io"), (5, mix(js, G, .93), "io"), (6, G, "io")]
    # DIRETO "Bigorna": martelo por cima do ombro, passo curto e o corpo inteiro desce com ele
    c1 = D(G, pel=(-.05, 0, .86), pr=(24, 2, 0), ch=(16, -4, 0), hd=(-32, 2, 0), hr=(-.10, -.44, 1.34), er=(-.8, -.7, .1), wr=(0, -30, 0), hl=(.50, .12, 1.36))
    c2 = D(c1, pel=(-.03, 0, .885), pr=(22, -4, 0), ch=(16, -8, 0), hd=(-32, 10, 0), hr=(-.12, -.42, 1.66), er=(-.6, -.9, .4), wr=(0, -48, 0), fl=(.38, .18, .14))
    c3 = D(c2, pel=(.05, 0, .89), pr=(8, 4, 0), ch=(6, 2, 0), hd=(-10, -6, 0), hr=(.24, -.42, 1.86), er=(-.1, -1, .4), wr=(0, 0, 0), fl=(.50, .18, .15), ftr=(18, 38, 0), tor=36.0, hl=(.40, .18, 1.28))
    c4 = h.punch(D(c3, pel=(.13, 0, .84), pr=(-8, 16, 0), ch=(-10, 14, 0), hd=(16, -26, 0), fl=(.58, .18, .10), fr=(-.32, -.21, .17), ftr=(14, 48, 0), tor=46.0, er=(0, -1, .1), wr=(0, 42, 0), hl=(.16, .30, 1.12), el=(-.8, .6, -.3)), "r", 1, .10, 1.06)
    c5 = D(h.punch(add(c4, pel=(.03, 0, -.03), pr=(-2, 6, 0), ch=(-2, 6, 0), hd=(3, -10, 0)), "r", 1, -.26, 1.06), wr=(0, 52, 0))
    c6 = D(add(c5, pel=(.0, 0, -.008)), hr=(.66, -.40, .92), er=(-.4, -.9, .1), wr=(0, 40, 0)); c7 = D(mix(c6, G, .5), hr=(.48, -.40, .92), wr=(0, 16, 0))
    M["cross"] = [(0, G), (1, mix(G, c1, .55), "io"), (2, c1, "io"), (3, c2, "out"), (4, c3, "in"), (5, D(mix(c3, c4, .5), hr=(.62, -.40, 1.72)), "lin"), (6, c4, "lin"), (7, c5, "out"), (8, c6, "out"), (9, c7, "io"), (10, mix(c7, G, .75), "io"), (11, mix(c7, G, .96), "io"), (12, G, "io")]
    # CHUTE FRACO "Porta abaixo": joelho sobe, a sola empurra a barriga
    k1 = D(G, pel=(.06, 0, .865), pr=(10, 6, 0), ch=(6, 8, 0), hd=(-8, -12, 0), fr=(-.16, -.21, .28), ftr=(10, 46, 0), tor=20.0, kr=(1, -.3, .4), hr=(.26, -.42, .98))
    k2 = D(k1, pel=(.13, 0, .90), pr=(2, -6, 0), ch=(4, 4, 0), hd=(-4, 4, 0), fr=(.30, -.20, .66), ftr=(0, 0, 0), tor=0.0, kr=(.8, -.15, 1), hr=(.10, -.46, 1.00), hl=(.42, .18, 1.36))
    k3 = h.kick(D(k2, pel=(.20, 0, .895), pr=(-2, -16, 0), ch=(2, 2, 0), hd=(0, 12, 0), ftr=(0, -58, 0), kr=(0, -.1, 1), hr=(.00, -.48, 1.02), er=(-1, -.5, 0), hl=(.34, .20, 1.34)), "r", 1, .02, 1.06, lat=-.18)
    k4 = h.kick(add(k3, pel=(.02, 0, -.008), pr=(0, 3, 0), hd=(0, -3, 0)), "r", 1, -.02, 1.06, lat=-.18)
    k5 = D(k2, pel=(.17, 0, .875), fr=(.38, -.20, .52)); k6 = D(k2, pel=(.10, 0, .865), fr=(.04, -.21, .33), ftr=(8, 24, 0), hr=(.22, -.42, .98)); k7 = D(mix(k6, G, .7), fr=(-.26, -.21, .17), ftr=(22, 34, 0), tor=30.0)
    M["kick_front"] = [(0, G), (1, k1, "io"), (2, k2, "io"), (3, k3, "out3"), (4, k4, "lin"), (5, k5, "io"), (6, k6, "io"), (7, k7, "io"), (8, mix(k7, G, .9), "io"), (9, G, "io")]
    # CHUTE FORTE vira "Badalo": o martelo sai de trás do joelho e sobe até o queixo, com as pernas empurrando
    q1 = D(G, pel=(-.05, 0, .82), pr=(24, 14, 0), ch=(16, 10, 0), hd=(-34, -20, 0), hr=(-.06, -.46, .86), er=(-.9, -.6, .2), wr=(0, 30, 0), hl=(.48, .12, 1.26))
    q2 = D(q1, pel=(-.05, 0, .74), pr=(26, 22, 0), ch=(18, 14, 0), hd=(-36, -32, 0), hr=(-.30, -.48, .72), er=(-.8, -.6, .5), wr=(0, 50, 0), fl=(.42, .18, .10))
    q3 = D(q2, pel=(.04, 0, .755), pr=(8, 18, 0), ch=(6, 12, 0), hd=(-10, -28, 0), fl=(.52, .18, .10), hr=(.12, -.52, .56), er=(-.6, -.8, .1), wr=(0, 62, 0), ftr=(18, 38, 0), tor=36.0, hl=(.36, .20, 1.16))
    q4 = D(q3, pel=(.12, 0, .85), pr=(-6, 6, 0), ch=(-10, 4, 0), hd=(14, -10, 0), hr=(.86, -.34, 1.00), er=(-.2, -1, -.3), wr=(0, 40, 0), fr=(-.32, -.21, .17), ftr=(14, 48, 0), tor=46.0, hl=(.14, .28, 1.16), el=(-.8, .6, -.3))
    q5 = D(q4, pel=(.17, 0, .93), pr=(-12, -4, 0), ch=(-14, -6, 0), hd=(20, 4, 0), hr=(.90, -.24, 1.42), er=(.0, -.9, -.6), wr=(0, 14, 0))
    q6 = D(q5, pel=(.17, 0, .945), pr=(-12, -9, 0), ch=(-14, -10, 0), hd=(20, 12, 0), hr=(.60, -.18, 1.86), er=(.3, -.9, -.3), wr=(0, -20, 0))
    q7 = D(mix(q6, G, .30), hr=(.46, -.34, 1.60), er=(-.1, -1, -.2), wr=(0, -14, 0)); q8 = D(mix(q6, G, .68), hr=(.42, -.40, 1.24), er=(-.4, -.8, -.1), wr=(0, 0, 0))
    M["kick_round"] = [(0, G), (1, mix(G, q1, .7), "io"), (2, mix(q1, q2, .4), "io"), (3, q2, "out"), (4, q3, "in"), (5, D(mix(q3, q4, .55), hr=(.50, -.50, .66)), "lin"), (6, q4, "lin"), (7, D(mix(q4, q5, .5), hr=(.93, -.30, 1.20)), "lin"), (8, q5, "lin"), (9, q6, "out"), (10, q7, "io"), (11, q8, "io"), (12, mix(q8, G, .75), "io"), (13, mix(q8, G, .97), "io"), (14, G, "io")]
    # AGACHADO: luva curta na barriga e rasteira pesada, apoiado no martelo
    p1 = add(CR, pel=(-.012, 0, 0), hl=(-.12, 0, -.05))
    p2 = h.punch(D(CR, pel=(.05, 0, .52), pr=(18, 18, 0), ch=(14, 12, 0), hd=(-20, -28, 0), el=(0, .3, -1), fr=(-.35, -.22, .16), ftr=(20, 52, 0), tor=50.0), "l", 1, -.06, 1.10)
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, mix(p1, p2, .55), "in"), (3, p2, "out"), (4, h.punch(add(p2, pel=(.01, 0, 0)), "l", 1, -.08, 1.10), "lin"), (5, mix(p2, CR, .6), "io"), (6, mix(p2, CR, .95), "io"), (7, CR, "io")]
    s1 = D(CR, pel=(.0, 0, .49), pr=(8, 24, 0), ch=(6, 16, 0), hd=(-8, -36, 0), hl=(.48, .22, .50), el=(-.5, .7, 0), kl=(1, .5, .4), hr=(.20, -.44, .60))
    s2 = D(s1, pel=(.05, 0, .46), pr=(2, 26, 0), hd=(-8, -38, 0), hl=(.50, .26, .20), fr=(.06, -.42, .13), ftr=(24, 12, 0), tor=6.0, kr=(.7, -.7, .5), hr=(.02, -.50, .56), er=(-.8, -.6, -.2), kl=(1, .7, .5))
    s3 = h.kick(D(s2, pel=(.08, 0, .445), pr=(-6, 20, 0), ch=(0, 12, 0), hd=(4, -30, 0), ftr=(0, -10, 0), tor=0.0, kr=(0, -.2, 1)), "r", 1, -.36, 1.06, lat=-.20)
    s3["fr"] = (s3["fr"][0], s3["fr"][1], max(.11, s3["fr"][2])); s5 = D(s2, fr=(.46, -.30, .13), kr=(.6, -.4, .9)); s6 = D(mix(s2, CR, .55), fr=(-.10, -.26, .16), ftr=(26, 34, 0), tor=34.0)
    M["crouch_kick"] = [(0, CR), (1, s1, "io"), (2, s2, "io"), (3, D(mix(s2, s3, .5), fr=(.48, -.40, .12)), "in"), (4, s3, "out"), (5, add(s3, pel=(.01, 0, 0)), "lin"), (6, s5, "io"), (7, s6, "io"), (8, mix(s6, CR, .75), "io"), (9, mix(s6, CR, .97), "io"), (10, CR, "io")]
    # NO AR: os dois pés com o peso todo; e o martelo de cima para baixo
    m1 = D(TUCK, pr=(8, 6, 0), ch=(4, 10, 0), hd=(-6, -14, 0), fr=(.12, -.21, .68), ftr=(4, 10, 0), kr=(.9, -.2, .8), hr=(.10, -.44, 1.24))
    mx = h.kick(D(m1, pr=(-2, -12, 0), ch=(0, 2, 0), hd=(2, 4, 0), ftr=(0, -26, 0), kr=(0, -.1, 1), hr=(-.10, -.48, 1.28), er=(-1, -.5, 0), hl=(.36, .18, 1.46), fl=(.30, .17, .66), ftl=(-6, 0, 0), kl=(1, .2, .9)), "r", 1, -.56, 1.06, lat=-.19)
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mix(m1, mx, .55), "in"), (3, mx, "out"), (5, add(mx, pr=(0, 1, 0), fr=(-.015, 0, 0)), "lin"), (7, add(mx, pr=(0, 2, 0), fr=(-.03, 0, 0)), "lin")]
    n1 = D(TUCK, pr=(14, 2, 0), ch=(12, -6, 0), hd=(-18, -2, 0), hr=(.02, -.44, 1.62), er=(-.5, -.9, .2), wr=(0, -30, 0)); n2 = D(n1, hr=(.12, -.40, 1.94), er=(-.1, -1, .4), wr=(0, -30, 0), hl=(.36, .18, 1.52))
    n3 = D(n2, pr=(4, 12, 0), ch=(4, 8, 0), hd=(-4, -18, 0), hr=(.50, -.36, 1.88), er=(.1, -1, .2), wr=(0, 10, 0))
    nx = h.punch(D(n3, pr=(-4, 24, 0), ch=(-6, 20, 0), hd=(8, -36, 0), er=(0, -1, -.2), wr=(0, 40, 0), hl=(.14, .26, 1.30), el=(-.8, .6, -.2)), "r", 1, -.34, 1.06)
    M["jump_punch"] = [(0, TUCK), (1, n1, "io"), (2, n2, "out"), (3, n3, "in"), (4, D(mix(n3, nx, .55), hr=(.72, -.38, 1.62)), "lin"), (5, nx, "out"), (7, add(nx, pr=(0, 1, 0), hr=(-.02, 0, -.01)), "lin"), (9, add(nx, pr=(0, 2, 0), hr=(-.035, 0, -.02)), "lin")]
    # ESPECIAL 1 "Mjolnir": o martelo roda atrás do ombro e sai da mão no quadro 6; a mão fica aberta, esperando a volta
    t1 = D(G, pel=(-.05, 0, .85), pr=(26, 4, 0), ch=(18, 2, 0), hd=(-36, -4, 0), hr=(-.16, -.46, 1.16), er=(-.9, -.6, .2), wr=(0, -30, 0), hl=(.52, .10, 1.40))
    t2 = D(t1, pel=(-.07, 0, .845), hr=(-.26, -.44, 1.42), er=(-.7, -.8, .3), wr=(0, -50, 0)); t3 = D(t2, pel=(.02, 0, .865), pr=(12, 8, 0), ch=(8, 6, 0), hd=(-16, -12, 0), hr=(.10, -.46, 1.58), er=(-.4, -1, .2), wr=(0, -30, 0), fl=(.50, .18, .15), ftr=(18, 36, 0), tor=34.0)
    t5 = h.punch(D(t3, pel=(.11, 0, .84), pr=(-8, 14, 0), ch=(-12, 10, 0), hd=(20, -22, 0), fl=(.56, .18, .10), fr=(-.32, -.21, .17), ftr=(14, 48, 0), tor=46.0, er=(0, -.6, -.8), wr=(0, 10, 0), hl=(.10, .30, 1.16), el=(-.8, .6, -.3)), "r", 1, .04, 1.06)
    t6 = D(add(t5, pel=(.02, 0, -.01), ch=(-3, 3, 0)), fistr=.15, clawr=.5); t8 = D(mix(t6, G, .45), hr=(.56, -.34, 1.22), er=(-.3, -.8, -.4), fistr=.4, clawr=.3, wr=(0, 0, 0))
    M["special"] = [(0, G), (1, mix(G, t1, .6), "io"), (2, t1, "io"), (3, t2, "out"), (4, t3, "in"), (5, D(mix(t3, t5, .5), hr=(.56, -.42, 1.62)), "lin"), (6, t5, "lin"), (7, t6, "out"), (8, add(t6, pel=(.002, 0, 0)), "lin"), (9, mix(t6, t8, .6), "io"), (10, t8, "io"), (11, mix(t8, G, .6), "io"), (12, mix(t8, G, .95), "io"), (13, G, "io")]
    # ESPECIAL 2 "Queda do Trovão": agarra com a luva, ergue pelo peito, chama o raio com o martelo e crava
    a1 = D(G, pel=(.04, 0, .85), hl=(.36, .20, 1.30), fistl=0.0, clawl=1.0, hr=(.24, -.42, .98), ch=(14, 8, 0), hd=(-18, -14, 0))
    a2 = h.punch(D(a1, pel=(.11, 0, .825), pr=(20, 14, 0), ch=(16, 12, 0), hd=(-26, -24, 0), fl=(.50, .18, .10), el=(0, .4, -1), ftr=(22, 34, 0), tor=34.0), "l", 1, -.02, 1.04)
    M["agarra"] = [(0, G), (1, a1, "in"), (2, a2, "out"), (4, add(a2, pel=(.01, 0, 0)), "lin"), (6, mix(a2, G, .4), "io"), (8, mix(a2, G, .8), "io"), (10, G, "io")]
    e1 = D(a2, pel=(.07, 0, .78), pr=(18, 16, 0), ch=(12, 10, 0), hd=(-24, -22, 0), hl=(.60, .14, 1.16), el=(-.1, .8, -.7), fistl=.6, clawl=.4)
    e2 = D(e1, pel=(.03, 0, .88), pr=(20, 0, 0), ch=(14, -4, 0), hd=(-28, 4, 0), hl=(.64, .12, 1.56), el=(.1, .8, -.7), hr=(.04, -.46, 1.16), er=(-.9, -.6, .1))
    e3 = D(e2, pel=(.0, 0, .905), pr=(22, -6, 0), ch=(16, -8, 0), hd=(-32, 12, 0), hl=(.56, .12, 1.86), el=(.4, .8, -.4), hr=(-.10, -.46, 1.62), er=(-.6, -.9, .3), wr=(0, -10, 0))
    e4 = D(e3, hr=(.0, -.40, 1.98), er=(-.1, -1, .1), wr=(0, -20, 0), hl=(.55, .12, 1.88))
    M["ergue"] = [(0, a2), (1, e1, "io"), (3, e2, "io"), (5, e3, "io"), (6, e4, "out"), (8, add(e4, pel=(0, 0, .006)), "lin")]
    x2 = D(e4, pel=(.07, 0, .88), pr=(4, 8, 0), ch=(4, 4, 0), hd=(-6, -10, 0), hl=(.62, .14, 1.50), hr=(.36, -.38, 1.80), er=(.0, -1, .3), wr=(0, 10, 0), fl=(.54, .18, .12))
    x3 = D(x2, pel=(.14, 0, .74), pr=(-6, 26, 0), ch=(-8, 20, 0), hd=(12, -40, 0), hl=(.50, .24, .96), el=(-.4, .9, 0), hr=(.70, -.36, 1.06), er=(-.1, -1, .2), wr=(0, 40, 0), fl=(.56, .18, .10), fr=(-.32, -.21, .17), ftr=(16, 50, 0), tor=48.0)
    x4 = D(x3, pel=(.15, 0, .66), pr=(-8, 32, 0), ch=(-10, 24, 0), hd=(16, -48, 0), hr=(.66, -.38, .66), hl=(.42, .26, .84), wr=(0, 48, 0))
    M["crava"] = [(0, e4), (1, x2, "in"), (2, D(mix(x2, x3, .5), hr=(.68, -.38, 1.50)), "lin"), (3, x3, "lin"), (4, x4, "out"), (6, add(x4, pel=(0, 0, -.008)), "lin"), (8, D(mix(x4, G, .45), hr=(.52, -.42, .76), wr=(0, 20, 0)), "io"), (10, mix(x4, G, .85), "io"), (12, G, "io")]
    # ENTRADA: martelo no ombro, desce e bate na palma. VITÓRIA: martelo para o céu
    i0 = D(G, pel=(0, 0, .955), pr=(14, 0, 0), ch=(10, 0, 0), hd=(-14, -2, 0), fl=(.16, .19, .10), fr=(-.16, -.21, .10), ftr=(26, 0, 0), tor=0.0, hr=(.22, -.36, 1.40), er=(-.1, -.9, -.8), wr=(0, -46, 0), hl=(.10, .34, .92), el=(-.5, .9, 0))
    i1 = D(i0, hr=(.40, -.30, 1.22), er=(-.4, -.9, -.3), wr=(0, 0, 0), hl=(.42, .06, 1.16), el=(-.2, .9, -.3), fistl=0.0, clawl=1.0, hd=(-10, -12, 0)); i2 = add(i1, hr=(.04, .10, -.03), hl=(.01, 0, -.02), pel=(0, 0, -.012))
    M["intro"] = [(0, i0), (3, add(i0, ch=(0, 2, 0), pel=(0, 0, -.006)), "io"), (6, i1, "io"), (7, i2, "out"), (8, add(i1, hr=(-.03, -.03, .05)), "io"), (9, i2, "in"), (11, mix(i2, G, .3), "io"), (13, mix(i2, G, .8), "io"), (15, G, "io")]
    v1 = D(i0, pr=(18, -4, 0), ch=(12, -8, 0), hd=(-26, 14, 0), hr=(.14, -.34, 1.98), er=(.1, -1, 0), wr=(0, -14, 0), hl=(.06, .38, .98), el=(-.5, .9, .1))
    M["victory"] = [(0, G), (3, i0, "io"), (6, D(i0, hr=(.14, -.42, 1.72), er=(-.3, -1, .1), wr=(0, -20, 0)), "io"), (9, v1, "out"), (13, add(v1, ch=(0, -3, 0), hd=(0, 3, 0), pel=(0, 0, .006)), "io"), (18, v1, "io"), (23, add(v1, ch=(0, -2, 0)), "io")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .22, .065, 24.0, 5), "walk_back": andar(G, True, .23, .06, 26.0)}
PROPS = {"special": {"evento": {"lancar": 6}}}


def depois(arm, feitas):
    """o manto cai com o próprio peso: corrente de quatro elos simulada quadro a quadro (gravidade, atraso e batida no corpo e no chão)"""
    import bpy
    from mathutils import Vector, Quaternion
    PB = arm.pose.bones; B = arm.data.bones; N = ["manto_%d" % i for i in range(4)]; sc = bpy.context.scene
    R0 = {b: B[b].matrix_local.to_quaternion() for b in N + ["spine_03"]}; L = [B[b].length for b in N]; d0 = [(B[b].tail_local - B[b].head_local).normalized() for b in N]
    CAP = [("pelvis", "spine_03", .19), ("thigh_l", "calf_l", .13), ("thigh_r", "calf_r", .13), ("calf_l", "foot_l", .11), ("calf_r", "foot_r", .11)]
    for b in N: PB[b].rotation_mode = "QUATERNION"
    for nome in feitas:
        act = bpy.data.actions[nome]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]; nf = int(round(act.frame_range[1])); est = []
        for b in N: PB[b].rotation_quaternion = (1, 0, 0, 0)
        for f in range(1, nf + 1):
            sc.frame_set(f); s3 = PB["spine_03"]; De = s3.matrix.to_quaternion() @ R0["spine_03"].inverted(); anc = s3.matrix @ (B["spine_03"].matrix_local.inverted() @ B["manto_0"].head_local)
            fr = De @ Vector((0, -1, 0)); yaw = math.atan2(fr.x, -fr.y) if abs(fr.y) + abs(fr.x) > .3 else 0.0
            est.append((De, anc.copy(), Quaternion((0, 0, 1), yaw), [(PB[a].head.copy(), PB[c].head.copy(), r) for a, c, r in CAP], De @ Vector((0, 1, 0))))
        def sim(P, V, E, dt=1 / 30):
            De, anc, Y, caps, cost = E; Q = [anc]
            for i in range(4):
                v = V[i] * .80 + Vector((0, 1.6, -24.0)) * dt; p = P[i] + v * dt * 1.0
                for _ in range(3):
                    for a, c, r in caps:
                        ax = c - a; t = max(0, min(1, (p - a).dot(ax) / ax.length_squared)); q = a + ax * t; dd = p - q; dd.x = 0
                        if dd.length < r: p = p + ((Vector((0, dd.y, min(dd.z, 0))).normalized() if dd.y > .02 else Vector((0, 1, 0))) * (r - dd.length))
                    if p.z < .035: p.z = .035
                    dn = p - Q[-1]; dn.x *= .3; p = Q[-1] + dn.normalized() * L[i]
                Q.append(p)
            Q = Q[1:]; return Q, [(a - b) / dt for a, b in zip(Q, P)]
        P = []; o = est[0][1]
        for i in range(4): o = o + (est[0][2] @ d0[i]) * L[i]; P.append(o)
        V = [Vector((0, 0, 0))] * 4; volta = nome in ("idle", "walk_fwd", "walk_back", "crouch")
        for _ in range(60): P, V = sim(P, V, est[0])
        eq, ve = P, V
        if not volta:
            eq, ve = [Vector(p) for p in P], [Vector((0, 0, 0))] * 4
            for _ in range(60): eq, ve = sim(eq, ve, est[-1])
        for ciclo in range(4 if volta else 1):
            for f, E in enumerate(est):
                P, V = sim(P, V, E); pai = E[0]; o = E[1]; k_ = 0 if volta else max(0, (f - nf + 9) / 8); P = [a + (b - est[-1][1] + E[1] - a) * k_ for a, b in zip(P, eq)]
                for i in range(4):
                    des = (P[i] - o).normalized(); o = P[i]; r_ = E[2] @ d0[i]; Db = r_.rotation_difference(des) @ E[2]
                    PB[N[i]].rotation_quaternion = R0[N[i]].inverted() @ pai.inverted() @ Db @ R0[N[i]]; pai = Db; PB[N[i]].keyframe_insert("rotation_quaternion", frame=f + 1, group=N[i])
