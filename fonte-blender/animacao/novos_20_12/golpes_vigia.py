"""O VIGIA OCO. Manto sem corpo: parado ele quase não se mexe, só as luvas boiam. Quando bate, a luva chega antes do manto.
r = lado perto da câmera, l = o outro. As medidas já são as do tamanho dele (14% maior)."""
import math
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = 1.21
G = {"pel": (0.0, 0.0, 1.045), "pr": (4, 2, 0), "ch": (4, 4, 0), "hd": (-6, -2, 0),
     "fr": (-0.24, -0.17, 0.142), "ftr": (22, 14, 0), "kr": (1.0, -0.4, 0.0), "tor": 12.0,
     "fl": (0.24, 0.15, 0.120), "ftl": (-6, 2, 0), "kl": (1.0, 0.25, 0.1), "tol": 0.0,
     "hr": (0.30, -0.33, 1.30), "er": (-0.6, -0.8, -0.5), "hl": (0.46, 0.12, 1.46), "el": (0.1, 0.8, -0.6),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": .35, "claw": 0.45, "fistl": .35, "fistr": .35, "clawl": .45, "clawr": .45}
CR = D(G, pel=(-0.04, 0, 0.66), pr=(6, 18, 0), ch=(6, 14, 0), hd=(-8, -26, 0), fl=(0.31, 0.17, 0.115), kl=(1, .3, .45), fr=(-0.34, -0.20, 0.165), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0, hr=(0.32, -0.34, 0.94), hl=(0.46, 0.14, 1.10))
TUCK = D(G, pel=(0, 0, 1.24), pr=(10, 16, 0), ch=(6, 14, 0), hd=(-8, -26, 0), fl=(0.24, 0.16, 0.76), ftl=(-6, 30, 0), kl=(1, .2, .7), fr=(-0.14, -0.19, 0.65), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0, hr=(0.16, -0.38, 1.40), hl=(.44, .16, 1.56))

ONDE = ("pel", "fl", "fr", "hl", "hr"); FL = dict(fistl=1.0, clawl=0.0); FR = dict(fistr=1.0, clawr=0.0)


def P(b, **k):
    """como o D, mas com as posições nas medidas de um lutador comum: aqui elas crescem para as dele"""
    return D(b, **{n: tuple(x * 1.14 for x in v) if n in ONDE else v for n, v in k.items()})


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=1.1)
    a = add(G, pel=(.004, 0, -.018), ch=(0, 2, 0), hd=(0, -3, 0), hl=(.010, 0, .030), hr=(-.008, 0, -.030)); b = add(G, pel=(-.003, 0, .004), ch=(0, -1, 0), hd=(2, 2, 0), hl=(-.008, 0, -.022), hr=(.010, 0, .026))
    M["idle"] = [(0, G), (5, a, "io"), (10, add(G, pel=(0, 0, -.006)), "io"), (15, b, "io"), (20, G, "io")]
    # apanhar agachado
    ch = P(CR, pel=(-.09, 0, .55), pr=(10, 6, 0), ch=(6, -6, 0), hd=(-6, -10, 0), hr=(.02, -.42, .82), hl=(.26, .22, 1.04)); M["crouch_hit"] = [(0, CR), (1, ch, "out"), (3, add(ch, pel=(-.01, 0, 0), pr=(0, 2, 0)), "lin"), (5, mix(ch, CR, .8), "io"), (6, CR, "io")]
    # sem perna dentro da saia, deitado ela tem de cair esticada; e a luva de cá abre para o lado quando ele apanha
    LONGE = dict(fl=(.47 * K, .17, .11), fr=(.33 * K, -.20, .11)); M["knockdown"] = [(q, D(p_, **LONGE) if q >= 10 else p_, *e) for q, p_, *e in M["knockdown"]]; M["getup"][0] = (0, M["knockdown"][-1][1]); M["getup"][1] = (2, D(M["getup"][1][1], fl=(.36 * K, .17, .11), fr=(.16 * K, -.20, .11)), "io")
    M["hit_high"] = [(q, add(p_, hr=(-.14 * w, -.08 * w, .08 * w)), *e) for (q, p_, *e), w in zip(M["hit_high"], (0, .6, 1, .7, .35, .1, 0))]; M["knockdown"][0] = (0, M["hit_high"][2][1])
    # DEFESA: as duas luvas fechadas na frente do capuz
    bk = P(G, pel=(-.05, 0, .90), pr=(6, 8, 0), ch=(4, 10, 0), hd=(-6, -12, 0), hr=(.33, -.13, 1.50), er=(.2, -.6, -1), hl=(.37, .06, 1.54), el=(.2, .6, -1), fistl=1.0, fistr=1.0, clawl=0.0, clawr=0.0); M["block"] = [(0, mix(G, bk, .55), "out"), (1, mix(G, bk, .92), "out"), (2, bk, "io")]
    cb = P(CR, pel=(-.06, 0, .56), hr=(.40, -.13, 1.12), er=(.2, -.6, -1), hl=(.44, .06, 1.16), el=(.2, .6, -1), fistl=1.0, fistr=1.0, clawl=0.0, clawr=0.0); M["crouch_block"] = [(0, mix(CR, cb, .55), "out"), (1, mix(CR, cb, .92), "out"), (2, cb, "io")]
    # SOCO FRACO "Carimbo": a luva de lá fecha e bate, e o manto só vai atrás depois
    j0 = P(G, pel=(-.012, 0, .905), hl=(.30, .12, 1.32), **FL); j1 = h.punch(P(G, pel=(.05, 0, .895), pr=(-6, 7, 0), ch=(-12, 7, 0), hd=(12, -10, 0), fl=(.38, .15, .105), fr=(-.26, -.18, .145), ftr=(20, 32, 0), tor=32.0, el=(.1, .7, -.6), **FL), "l", 1, .05, 1.03, lat=.05)
    j2 = h.punch(add(j1, pel=(.018, 0, -.004)), "l", 1, .04, 1.03, lat=.05); M["jab"] = [(0, G), (1, j0, "out"), (2, j1, "out3"), (3, j2, "lin"), (4, mix(j2, G, .6), "io"), (5, mix(j2, G, .92), "io"), (6, G, "io")]
    # DIRETO "Gaveta": tira uma gaveta do nada por cima do ombro e a desce na frente, com o puxador na mão
    c1 = P(G, pel=(-.05, 0, .89), pr=(22, 0, 0), ch=(16, -4, 0), hd=(-30, 2, 0), hr=(-.30, -.36, 1.36), er=(-.7, -.6, .1), hl=(.44, .10, 1.36), **FR); c2 = P(c1, pel=(.02, 0, .895), hr=(-.16, -.34, 1.74), er=(-.6, -.8, .1), fl=(.40, .15, .16), ftl=(-8, -10, 0))
    c3 = P(c2, pel=(.14, 0, .86), pr=(2, 10, 0), ch=(-2, 6, 0), hd=(0, -14, 0), hr=(.34, -.26, 1.78), er=(-.1, -1, -.1), fl=(.54, .15, .11), fr=(-.30, -.18, .15), ftr=(16, 40, 0), tor=40.0)
    c4 = P(c3, pel=(.21, 0, .81), pr=(-14, 16, 0), ch=(-16, 10, 0), hd=(24, -24, 0), hr=(.74, -.14, 1.30), er=(0, -.9, -.4), fl=(.60, .15, .105), kl=(1, .25, .3), fr=(-.34, -.19, .17), ftr=(12, 50, 0), tor=50.0, hl=(.22, .26, 1.16), el=(-.5, .8, -.3)); c5 = P(c4, pel=(.225, 0, .805), hr=(.75, -.14, 1.20))
    c6 = P(mix(c5, G, .4), hr=(.50, -.26, 1.12)); c7 = mix(c5, G, .8)
    M["cross"] = [(0, G), (2, c1, "out"), (3, c2, "io"), (4, c3, "in"), (5, c4, "lin"), (6, c5, "out"), (8, add(c5, pel=(.004, 0, -.006)), "lin"), (10, c6, "io"), (12, c7, "io"), (14, G, "io")]
    # CHUTE FRACO "Bota vazia": sola da frente
    k1 = P(G, pel=(-.02, 0, .925), pr=(4, 0, 0), ch=(4, 4, 0), hd=(-6, -4, 0), fl=(.26, .15, .42), ftl=(-4, 20, 0), kl=(1, .2, .7), fr=(-.20, -.18, .12), ftr=(24, 10, 0), tor=10.0)
    k2 = h.kick(P(k1, pel=(.04, 0, .935), pr=(2, -14, 0), ch=(4, 0, 0), hd=(-4, 10, 0), ftl=(0, -30, 0), kl=(.2, .2, 1), hr=(-.02, -.38, 1.02), hl=(.30, .18, 1.38)), "l", 1, .04, 1.02, lat=.11); k3 = add(k2, pel=(.02, 0, -.005))
    M["kick_front"] = [(0, G), (1, mix(G, k1, .6), "io"), (2, k1, "out"), (3, k2, "out3"), (4, k3, "lin"), (5, P(mix(k3, k1, .6), fl=(.52, .15, .52)), "io"), (6, P(k1, fl=(.36, .15, .30)), "io"), (8, mix(P(k1, fl=(.40, .15, .13)), G, .6), "io"), (10, G, "io")]
    # CHUTE FORTE "Página virada": a perna de trás sobe em arco e o manto vira junto, como folha
    q1 = P(G, pel=(.03, 0, .87), pr=(14, 10, 0), ch=(8, 8, 0), hd=(-14, -16, 0)); q2 = P(q1, pel=(.11, 0, .89), pr=(6, 8, 0), fl=(.44, .15, .105), ftl=(-26, 6, 0), fr=(-.20, -.22, .24), ftr=(18, 50, 0), tor=20.0, kr=(.9, -.5, .1), hr=(.06, -.40, 1.10), hl=(.44, .20, 1.36))
    q3 = P(q2, pel=(.17, 0, .94), pr=(0, -2, 0), ch=(0, 0, 0), hd=(0, 0, 0), ftl=(-20, 22, 0), tol=22.0, fr=(.10, -.32, .62), ftr=(4, 44, 0), tor=0.0, kr=(1, -.4, .6), hr=(-.12, -.46, 1.12), hl=(.40, .26, 1.34))
    q4 = h.kick(P(q3, pel=(.20, 0, .975), pr=(-6, -22, 0), ch=(-2, -6, 0), hd=(8, 18, 0), ftr=(-4, 6, 0), kr=(.3, -.3, 1), hr=(-.24, -.46, 1.10), hl=(.30, .30, 1.38)), "r", 1, .26, 1.04, lat=-.24); q5 = h.kick(add(q4, pel=(.015, 0, .006), pr=(0, -4, 0), hd=(0, 3, 0)), "r", 1, .44, 1.04, lat=-.18)
    q6 = add(q5, pel=(.008, 0, -.006), fr=(-.03, .04, -.02)); q7 = P(q3, pel=(.16, 0, .92), pr=(2, 2, 0), fr=(.44, -.22, .46), ftr=(0, 20, 0), kr=(1, -.3, .6)); q8 = P(mix(q7, G, .5), fr=(.04, -.21, .24), ftr=(14, 34, 0), tor=20.0); q9 = P(mix(q7, G, .82), fr=(-.20, -.18, .15))
    M["kick_round"] = [(0, G), (1, mix(G, q1, .7), "io"), (2, q1, "out"), (3, q2, "io"), (4, q3, "in"), (5, q4, "lin"), (6, q5, "out3"), (7, q6, "lin"), (9, q7, "io"), (10, q8, "io"), (12, q9, "io"), (14, G, "io")]
    # AGACHADO: a luva bate na canela; na rasteira a bota da frente corre sozinha rente ao chão
    p1 = P(CR, pel=(-.06, 0, .57), hl=(.30, .14, .92), **FL); p2 = h.punch(P(CR, pel=(.02, 0, .56), pr=(-4, 22, 0), ch=(-12, 14, 0), hd=(14, -32, 0), fl=(.36, .17, .10), fr=(-.33, -.20, .17), ftr=(18, 54, 0), tor=52.0, el=(.1, .8, -.4), **FL), "l", 1, -.28, 1.03, lat=.06)
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, add(p2, pel=(.006, 0, 0)), "lin"), (4, mix(p2, CR, .5), "io"), (5, mix(p2, CR, .9), "io"), (6, CR, "io")]
    s1 = P(CR, pel=(-.05, 0, .55), pr=(8, 10, 0), ch=(6, 10, 0), hd=(-6, -14, 0), fl=(.16, .17, .15), ftl=(-6, 12, 0), kl=(1, .3, .7), hr=(.10, -.44, .84), hl=(.36, .22, 1.06)); s2 = P(s1, pel=(-.02, 0, .53), fl=(.44, .17, .105), ftl=(-6, 0, 0), kl=(1, .3, .5))
    s3 = P(s2, pel=(.02, 0, .50), pr=(4, -6, 0), ch=(4, 2, 0), hd=(-2, 6, 0), fl=(.90, .15, .105), kl=(.4, .3, 1), hr=(-.10, -.50, .74), hl=(.26, .28, 1.02)); s4 = P(s3, pel=(.03, 0, .495), fl=(.95, .15, .105))
    M["crouch_kick"] = [(0, CR), (1, mix(CR, s1, .6), "io"), (2, s1, "out"), (3, s2, "in"), (4, s3, "lin"), (5, s4, "out"), (6, add(s4, pel=(.004, 0, 0)), "lin"), (8, P(mix(s4, CR, .45), fl=(.62, .16, .115)), "io"), (10, mix(s4, CR, .88), "io"), (11, CR, "io")]
    # GANCHO: a gaveta sobe do chão, puxada para cima de uma vez
    g1 = P(CR, pel=(-.02, 0, .55), pr=(22, 22, 0), ch=(12, 16, 0), hd=(-28, -32, 0), hr=(-.12, -.42, .56), er=(-.7, -.7, .2), **FR); g2 = P(CR, pel=(.08, 0, .70), pr=(6, 14, 0), ch=(0, 10, 0), hd=(-4, -20, 0), hr=(.40, -.30, .74), er=(-.5, -.7, -.3), **FR)
    g3 = P(G, pel=(.15, 0, .94), pr=(-6, 0, 0), ch=(-12, -2, 0), hd=(16, -2, 0), fl=(.42, .15, .105), fr=(-.20, -.19, .19), ftr=(16, 50, 0), tor=48.0, hr=(.62, -.18, 1.24), er=(-.1, -.6, -.9), hl=(.26, .24, 1.18), el=(-.5, .8, -.2), **FR); g4 = P(g3, pel=(.17, 0, .99), pr=(-8, -6, 0), ch=(-14, -8, 0), hd=(18, 10, 0), ftr=(12, 62, 0), tor=56.0, hr=(.56, -.16, 1.66), er=(.3, -.6, -.9)); g5 = P(g4, hr=(.50, -.18, 1.72))
    M["gancho"] = [(0, mix(CR, g1, .5)), (1, g1, "out"), (2, g2, "in"), (3, g3, "lin"), (4, g4, "out"), (5, g5, "lin"), (6, P(mix(g5, G, .3), hr=(.42, -.26, 1.56)), "io"), (7, P(mix(g5, G, .6), hr=(.30, -.32, 1.38)), "lin"), (8, mix(g5, G, .85), "io"), (10, G, "io")]
    # NO AR: as duas botas vão na frente do manto; e a gaveta desce de cima
    m1 = P(TUCK, pr=(6, 8, 0), ch=(4, 10, 0), hd=(-6, -18, 0), fr=(.24, -.19, .76), ftr=(4, 0, 0), kr=(.8, -.2, .9)); mx = h.kick(P(m1, pel=(.03, 0, 1.09), pr=(-2, -10, 0), ch=(0, 2, 0), hd=(2, 4, 0), ftr=(0, -28, 0), kr=(0, -.1, 1), fl=(.12, .16, .70), kl=(1, .2, .9), hr=(-.06, -.42, 1.28), hl=(.34, .26, 1.44)), "r", 1, -.55, 1.06, lat=-.20)
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mx, "out"), (4, add(mx, pr=(0, 1, 0)), "lin"), (6, add(mx, pr=(0, 2, 0)), "lin"), (7, add(mx, pr=(0, 2, 0)), "lin")]
    n1 = P(TUCK, pr=(20, 2, 0), ch=(12, 0, 0), hd=(-26, -6, 0), hr=(-.10, -.36, 1.90), er=(-.5, -.8, .2), **FR); nx = P(TUCK, pel=(.02, 0, 1.09), pr=(-8, 26, 0), ch=(-14, 18, 0), hd=(16, -34, 0), hr=(.64, -.18, 1.16), er=(0, -.9, -.1), hl=(.22, .28, 1.28), el=(-.6, .8, -.2), **FR)
    M["jump_punch"] = [(0, TUCK), (1, n1, "out"), (2, P(mix(n1, nx, .55), hr=(.46, -.28, 1.70)), "in"), (3, nx, "out3"), (6, add(nx, pr=(0, 1, 0)), "lin"), (9, add(nx, pr=(0, 2, 0)), "lin")]
    # corridas curtas: o manto escorrega para a frente quase sem mexer as botas
    d1 = P(G, pel=(.10, 0, .85), pr=(8, 22, 0), ch=(4, 12, 0), hd=(-8, -28, 0), fl=(.48, .15, .16), ftl=(-6, -6, 0), fr=(-.42, -.19, .20), ftr=(16, 60, 0), tor=54.0, hr=(.04, -.42, .96), hl=(.36, .20, 1.12)); d2 = P(d1, pel=(.12, 0, .86), fl=(.30, .15, .12), fr=(-.12, -.19, .26), ftr=(10, 40, 0), tor=10.0, kr=(1, -.3, .4))
    M["dash_fwd"] = [(0, mix(G, d1, .7)), (1, d1, "out"), (2, d2, "lin"), (3, mix(d2, G, .5), "io")]
    b1 = P(G, pel=(-.12, 0, .86), pr=(10, -8, 0), ch=(8, 0, 0), hd=(-10, 4, 0), fl=(.26, .15, .20), ftl=(-6, 12, 0), fr=(-.40, -.19, .12), ftr=(24, 10, 0), tor=10.0, hr=(.18, -.38, 1.02), hl=(.48, .14, 1.36)); b2 = P(b1, pel=(-.08, 0, .88), fl=(.12, .15, .16), fr=(-.34, -.19, .15))
    M["dash_back"] = [(0, mix(G, b1, .7)), (1, b1, "out"), (2, b2, "lin"), (3, mix(b2, G, .5), "io")]
    # ESPECIAL "Gavetas Soltas": puxa o ar para trás com a mão de cá, como quem abre uma gaveta, e no quadro 6 elas saem por cima dele
    t1 = P(G, pel=(.03, 0, .90), pr=(-2, 8, 0), ch=(-4, 8, 0), hd=(2, -12, 0), hr=(.44, -.26, 1.30), er=(-.2, -.9, -.4), hl=(.38, .16, 1.40)); t2 = P(t1, hr=(.46, -.26, 1.32), **FR); t3 = P(G, pel=(-.07, 0, .87), pr=(24, -4, 0), ch=(16, -6, 0), hd=(-32, 6, 0), hr=(-.30, -.40, 1.24), er=(-.8, -.7, .1), hl=(.42, .10, 1.46), fl=(.32, .15, .105), **FR); t4 = add(t3, pel=(-.012, 0, -.008))
    M["special"] = [(0, G), (2, t1, "out"), (4, t2, "io"), (6, t3, "out3"), (8, t4, "lin"), (11, add(t4, pel=(.004, 0, .004)), "io"), (14, mix(t4, G, .6), "io"), (16, G, "io")]
    # ESPECIAL "Página em Branco": abre os braços do manto, as folhas saem do chão, e no quadro 9 as duas luvas se fecham uma na outra
    u1 = P(G, pel=(-.02, 0, .90), pr=(10, 6, 0), ch=(4, 8, 0), hd=(-12, -14, 0), hr=(.28, -.32, 1.16), hl=(.38, .16, 1.18)); u2 = P(G, pel=(-.03, 0, .935), pr=(8, -6, 0), ch=(4, -10, 0), hd=(-10, 6, 0), hr=(-.16, -.52, 1.46), er=(-.4, -.9, -.3), hl=(.32, .46, 1.56), el=(-.1, 1, -.3), clawr=.7, clawl=.7)
    u3 = add(u2, pel=(0, 0, .010), hr=(-.02, -.01, .03), hl=(-.02, .01, .03)); u4 = P(G, pel=(.07, 0, .88), pr=(0, 12, 0), ch=(-2, 12, 0), hd=(2, -18, 0), fl=(.40, .15, .105), fr=(-.28, -.18, .15), ftr=(18, 40, 0), tor=40.0, hr=(.44, -.12, 1.36), er=(0, -1, -.3), hl=(.48, -.01, 1.42), el=(.1, 1, -.4), **FL, **FR); u5 = add(u4, pel=(.004, 0, -.010))
    M["vigia_apaga"] = [(0, G), (2, u1, "io"), (4, u2, "out"), (7, u3, "lin"), (9, u4, "in"), (12, u5, "out"), (15, mix(u5, G, .5), "io"), (18, G, "io")]
    # ENTRADA: roupa pendurada no nada, de capuz caído; de repente ela enche. VITÓRIA: ajeita o capuz vazio e volta a ficar parado
    i0 = P(G, pel=(0, 0, .895), pr=(6, 6, 0), ch=(4, 24, 0), hd=(-4, 24, 0), hr=(-.02, -.40, .94), hl=(.24, .24, .94)); i1 = add(i0, pel=(0, 0, -.008), ch=(0, 2, 0)); i3 = P(G, pel=(0, 0, .945), pr=(6, -3, 0), ch=(4, -6, 0), hd=(-6, 12, 0), hr=(-.08, -.44, 1.06), hl=(.26, .28, 1.12)); i4 = P(i3, hd=(-6, -4, 0), ch=(4, 0, 0))
    M["intro"] = [(0, i0), (5, i1, "io"), (9, i0, "io"), (13, i3, "out"), (16, i4, "io"), (20, G, "io")]
    v0 = P(G, pel=(0, 0, .935), pr=(6, 0, 0), ch=(4, 0, 0), hd=(-6, 6, 0), fl=(.16, .15, .105), fr=(-.16, -.17, .115), ftr=(24, 6, 0), tor=6.0, hr=(-.08, -.42, 1.00), hl=(.18, .24, 1.00)); v1 = P(v0, hd=(-10, 14, 0), hr=(.24, -.20, 1.62), er=(.1, -.9, -.4), clawr=.2, fistr=.6)
    v2 = P(v1, hd=(-12, 20, 0), hr=(.20, -.20, 1.58)); M["victory"] = [(0, G), (4, v0, "io"), (8, v1, "io"), (11, v2, "io"), (15, P(v0, hd=(-6, 10, 0)), "io"), (19, add(v0, pel=(0, 0, -.006)), "io"), (22, v0, "io")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .24, .08, 24.0, 2), "walk_back": andar(G, True, .24, .08, 26.0, 2)}
PROPS = {"special": {"evento": {"abre": 6}}, "vigia_apaga": {"evento": {"fecha": 9}}}
