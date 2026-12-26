"""ORLO, o bruxo de barro. Luta como trabalha: curvado, perto do chão, com o peso do corpo em cima das mãos. Ele empurra, gruda e amassa; o golpe
grande é a cabeçada, com o pote. Nas pausas as mãos não param: estão sempre amassando alguma coisa que não está ali.
r = lado perto da câmera, l = o outro. Quem lê é o punho_poses.py, com "novo"."""
import math
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = 1.06
ABERTA = {"fist": .30, "claw": .55, "fistl": .30, "fistr": .30, "clawl": .55, "clawr": .55}; FECHA = {"fist": 1., "claw": 0., "fistl": 1., "fistr": 1., "clawl": 0., "clawr": 0.}
G = {"pel": (0.0, 0.0, 0.800), "pr": (10, 20, 0), "ch": (6, 14, 0), "hd": (-14, -28, 0),
     "fr": (-0.34, -0.21, 0.130), "ftr": (26, 24, 0), "kr": (1.0, -0.50, 0.0), "tor": 24.0,
     "fl": (0.32, 0.17, 0.105), "ftl": (-8, 2, 0), "kl": (1.0, 0.35, 0.1), "tol": 0.0,
     "hr": (0.44, -0.36, 1.05), "er": (-0.5, -0.9, -0.3), "hl": (0.56, 0.16, 1.12), "el": (0.0, 0.9, -0.5),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": -30.0, "twr": 30.0, **ABERTA}
CR = D(G, pel=(-0.05, 0, 0.47), pr=(12, 26, 0), ch=(8, 16, 0), hd=(-16, -38, 0), fl=(0.34, 0.19, 0.10), kl=(1, .4, .45), fr=(-0.34, -0.22, 0.145), ftr=(26, 44, 0), kr=(1, -.6, -.5), tor=44.0, hr=(0.40, -0.36, 0.70), hl=(0.54, 0.16, 0.80))
TUCK = D(G, pel=(0, 0, 1.08), pr=(10, 24, 0), ch=(6, 16, 0), hd=(-12, -34, 0), fl=(0.24, 0.17, 0.66), ftl=(-6, 30, 0), kl=(1, .3, .7), fr=(-0.14, -0.20, 0.56), ftr=(12, 50, 0), kr=(1, -.35, .45), tor=0.0, hr=(0.22, -0.38, 1.10), hl=(.44, .18, 1.22))


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=1.05)
    # GUARDA: uma mão desce enquanto a outra sobe, em círculo, amassando o barro que não está ali
    I = [(0, G)]
    for f, x in ((4, 1), (8, 2), (12, 3)): w = x * math.pi / 2; I.append((f, add(G, pel=(.008 * math.sin(w), 0, -.012 + .012 * math.cos(w)), ch=(3 * math.sin(w), 1.5, 0), hd=(-2 * math.sin(w), -2, 0), hl=(.030 * math.sin(w), 0, .040 * math.cos(w) - .040), hr=(-.026 * math.sin(w), 0, .034 - .034 * math.cos(w))), "io"))
    M["idle"] = I + [(16, G, "io")]
    ch = D(CR, pel=(-.10, 0, .48), pr=(10, 10, 0), ch=(6, -4, 0), hd=(-8, -12, 0), hr=(.02, -.42, .66), hl=(.24, .22, .86)); M["crouch_hit"] = [(0, CR), (1, ch, "out"), (3, add(ch, pel=(-.01, 0, 0), pr=(0, 2, 0)), "lin"), (5, mix(ch, CR, .8), "io"), (6, CR, "io")]
    # DEFESA: os dois antebraços de barro juntos na frente do pote
    bk = D(G, pel=(-.05, 0, .80), pr=(8, 16, 0), ch=(6, 12, 0), hd=(-12, -16, 0), hr=(.38, -.12, 1.40), er=(.3, -.5, -1), hl=(.40, .06, 1.42), el=(.3, .5, -1), **FECHA); M["block"] = [(0, mix(G, bk, .55), "out"), (1, mix(G, bk, .92), "out"), (2, bk, "io")]
    cb = D(CR, pel=(-.06, 0, .47), hr=(.42, -.12, .98), er=(.3, -.5, -1), hl=(.44, .06, 1.00), el=(.3, .5, -1), **FECHA); M["crouch_block"] = [(0, mix(CR, cb, .55), "out"), (1, mix(CR, cb, .92), "out"), (2, cb, "io")]
    # SOCO FRACO "Amassa": o punho de lá empurra curto, com o peso do ombro
    j0 = D(add(G, pel=(-.012, 0, -.006), hl=(-.14, .02, .02)), fistl=1., clawl=0.); j1 = h.punch(D(G, pel=(.10, 0, .80), pr=(-10, 18, 0), ch=(-14, 14, 0), hd=(20, -28, 0), fl=(.42, .17, .105), fr=(-.31, -.20, .150), ftr=(20, 32, 0), tor=32.0, hr=(.22, -.40, 1.00), fistl=1., clawl=0., twl=0.), "l", 1, -.04, 1.0, lat=.04)
    j2 = h.punch(add(j1, pel=(.014, 0, -.004)), "l", 1, -.07, 1.0, lat=.04); M["jab"] = [(0, G), (1, j0, "out"), (2, j1, "out3"), (3, j2, "lin"), (4, mix(j2, G, .6), "io"), (5, mix(j2, G, .92), "io"), (6, G, "io")]
    # DIRETO "Cabeçada": segura o ar com as duas mãos, puxa para si e entra com o pote
    c1 = D(G, pel=(-.07, 0, .83), pr=(8, -6, 0), ch=(4, -12, 0), hd=(-10, -8, 0), hr=(.48, -.26, 1.20), er=(-.1, -.9, -.4), hl=(.58, .14, 1.24), fr=(-.33, -.21, .12), ftr=(26, 10, 0), tor=10.0); c2 = add(c1, pel=(-.02, 0, .005), ch=(0, -3, 0), hd=(0, -4, 0))
    c3 = D(G, pel=(.24, 0, .74), pr=(4, 42, 0), ch=(2, 22, 0), hd=(-4, -8, 0), fl=(.60, .17, .105), kl=(1, .3, .3), fr=(-.34, -.20, .17), ftr=(16, 58, 0), tor=56.0, hr=(-.02, -.44, .82), er=(-.8, -.6, .2), hl=(.10, .38, .88), el=(-.7, .7, .2), **FECHA); c4 = add(c3, pel=(.03, 0, -.01), pr=(0, 3, 0), hd=(0, 2, 0))
    c5 = D(mix(c4, G, .45), fl=(.46, .17, .14)); M["cross"] = [(0, G), (2, c1, "out"), (3, c2, "lin"), (4, mix(c2, c3, .55), "in"), (5, c3, "lin"), (6, c4, "out"), (7, add(c4, pr=(0, 1, 0)), "lin"), (9, c5, "io"), (11, mix(c5, G, .7), "io"), (13, G, "io")]
    # CHUTE FRACO "Calcanhar": pisa na coxa do rival, como quem empurra a pá
    k1 = D(G, pel=(-.03, 0, .84), pr=(10, 6, 0), ch=(6, 10, 0), hd=(-14, -16, 0), fl=(.24, .17, .46), ftl=(-4, 6, 0), kl=(1, .2, .9), fr=(-.20, -.20, .11), ftr=(24, 4, 0), tor=4.0); k2 = h.kick(D(k1, pel=(.04, 0, .83), pr=(8, -8, 0), ch=(4, 6, 0), hd=(-10, 0, 0), ftl=(0, -24, 0), kl=(.2, .2, 1), hr=(.16, -.42, .98), hl=(.36, .20, 1.24)), "l", 1, -.26, 1.0, lat=.10)
    k3 = add(k2, pel=(.02, 0, -.004)); M["kick_front"] = [(0, G), (1, mix(G, k1, .6), "io"), (2, k1, "out"), (3, k2, "out3"), (4, k3, "lin"), (5, D(mix(k3, k1, .6), fl=(.50, .17, .44)), "io"), (6, D(k1, fl=(.36, .17, .28)), "io"), (8, mix(D(k1, fl=(.38, .17, .13)), G, .6), "io"), (10, G, "io")]
    # CHUTE FORTE "Pilão": a perna sobe inteira e o calcanhar desce no ombro do rival
    q1 = D(G, pel=(.02, 0, .80), pr=(12, 14, 0), ch=(8, 10, 0), hd=(-18, -20, 0)); q2 = D(q1, pel=(.10, 0, .86), pr=(6, 4, 0), ch=(4, 6, 0), hd=(-10, -10, 0), fl=(.32, .16, .105), ftl=(-22, 4, 0), fr=(.12, -.20, .52), ftr=(6, 30, 0), tor=0.0, kr=(1, -.3, .7), hr=(.08, -.46, 1.02), er=(-.6, -.8, -.2), hl=(.34, .26, 1.24))
    q3 = h.kick(D(q2, pel=(.14, 0, .93), pr=(0, -18, 0), ch=(0, 2, 0), hd=(0, 8, 0), ftl=(-26, 14, 0), tol=14.0, ftr=(0, -58, 0), kr=(-.3, -.2, 1), hr=(-.06, -.52, 1.00), hl=(.26, .34, 1.26)), "r", .62, .80, 1.02, lat=-.16); q4 = h.kick(D(q3, pel=(.18, 0, .93), pr=(0, -20, 0), ftr=(0, -44, 0)), "r", .80, .62, 1.03, lat=-.14)
    q5 = h.kick(D(q4, pel=(.22, 0, .89), pr=(2, -4, 0), ch=(2, 10, 0), hd=(-2, -4, 0), ftr=(0, -14, 0), kr=(.2, -.2, 1), hr=(-.04, -.50, .92)), "r", 1, .10, 1.03, lat=-.14); q6 = h.kick(D(q5, pel=(.23, 0, .86), pr=(4, 6, 0), ftr=(0, 0, 0)), "r", 1, -.20, 1.03, lat=-.14); q7 = D(q6, pel=(.20, 0, .82), pr=(8, 16, 0), hd=(-10, -22, 0), fr=(.46, -.20, .24), kr=(1, -.3, .5), ftr=(8, 4, 0))
    M["kick_round"] = [(0, G), (1, mix(G, q1, .7), "io"), (2, q2, "io"), (4, q3, "out"), (5, q4, "lin"), (6, q5, "in"), (7, q6, "out"), (9, q7, "io"), (10, D(mix(q7, G, .5), fr=(.10, -.21, .22), ftr=(16, 24, 0)), "io"), (12, D(mix(q7, G, .85), fr=(-.22, -.21, .16)), "io"), (14, G, "io")]
    # AGACHADO: soco de martelo na canela; e a perna que enrosca o pé do rival, com as mãos no chão
    p1 = D(add(CR, pel=(-.02, 0, .01), hl=(-.14, .02, .06)), fistl=1., clawl=0.); p2 = D(CR, pel=(.07, 0, .45), pr=(-4, 30, 0), ch=(-12, 18, 0), hd=(14, -42, 0), fl=(.42, .19, .10), hl=(.80, .05, .56), el=(.1, .9, -.2), hr=(.20, -.38, .64), fr=(-.33, -.22, .17), ftr=(18, 54, 0), tor=52.0, fistl=1., clawl=0., twl=0.)
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, add(p2, hl=(.010, 0, -.004)), "lin"), (4, mix(p2, CR, .5), "io"), (5, mix(p2, CR, .9), "io"), (6, CR, "io")]
    s1 = D(CR, pel=(-.04, 0, .42), pr=(20, 30, 0), ch=(10, 18, 0), hd=(-26, -44, 0), hl=(.40, .26, .16), el=(-.3, 1, .2), hr=(.24, -.40, .40), fr=(-.10, -.26, .24), ftr=(16, 40, 0), kr=(1, -.6, .3)); s2 = h.kick(D(s1, pel=(-.02, 0, .37), pr=(24, 4, 0), ch=(12, 8, 0), hd=(-34, -10, 0), hl=(.02, .42, .13), el=(-.6, .8, .3), hr=(.10, -.46, .52), fl=(.16, .24, .10), kl=(1, .7, .5), ftr=(0, -20, 0), kr=(.3, -.4, 1)), "r", 1, -.26, 1.04, lat=-.20)
    s3 = add(s2, fr=(.012, .05, 0), pel=(.02, 0, 0)); s4 = D(mix(s3, CR, .5), fr=(.34, -.24, .16), ftr=(6, 0, 0), kr=(1, -.5, .5)); M["crouch_kick"] = [(0, CR), (1, mix(CR, s1, .6), "io"), (2, s1, "out"), (4, s2, "out3"), (5, s3, "lin"), (6, add(s3, fr=(-.01, .04, 0)), "lin"), (8, s4, "io"), (9, D(mix(s4, CR, .7), fr=(-.14, -.23, .17)), "io"), (11, CR, "io")]
    # GANCHO "Puxa a argila": as duas mãos descem no barro e sobem juntas, como quem ergue a parede do vaso
    u1 = D(CR, pel=(-.01, 0, .46), pr=(14, 34, 0), ch=(10, 20, 0), hd=(-20, -48, 0), hr=(.20, -.30, .36), er=(-.6, -.8, 0), hl=(.36, .14, .40)); u2 = D(CR, pel=(.08, 0, .64), pr=(6, 20, 0), ch=(2, 12, 0), hd=(-8, -26, 0), hr=(.46, -.20, .72), er=(-.2, -.9, -.2), hl=(.54, .10, .80))
    u3 = D(G, pel=(.15, 0, .90), pr=(0, 0, 0), ch=(-2, -4, 0), hd=(2, -2, 0), fl=(.42, .17, .105), fr=(-.20, -.21, .19), ftr=(16, 50, 0), tor=48.0, hr=(.58, -.16, 1.34), er=(.2, -.9, -.5), hl=(.62, .08, 1.40), el=(.2, .9, -.5), **FECHA); u4 = D(u3, pel=(.17, 0, .94), pr=(0, -8, 0), ch=(-2, -10, 0), hd=(2, 8, 0), hr=(.44, -.18, 1.70), er=(.4, -.8, -.5), hl=(.48, .10, 1.74), el=(.4, .8, -.5))
    u5 = add(u4, hr=(-.03, 0, .02), hl=(-.03, 0, .02), pel=(0, 0, .004)); M["gancho"] = [(0, mix(CR, u1, .5)), (1, u1, "out"), (2, u2, "in"), (3, u3, "lin"), (4, u4, "out"), (5, u5, "lin"), (6, D(mix(u5, G, .3), hr=(.46, -.22, 1.48), hl=(.54, .12, 1.52)), "io"), (7, mix(u5, G, .6), "lin"), (8, mix(u5, G, .85), "lin"), (10, G, "io")]
    # NO AR: os dois pés juntos amassando o que tem embaixo; e os dois punhos descendo como um pilão
    m1 = D(TUCK, pr=(6, 14, 0), ch=(4, 14, 0), hd=(-8, -26, 0), fr=(.18, -.17, .74), fl=(.24, .13, .76), ftr=(4, 10, 0), ftl=(0, 10, 0), kr=(.8, -.2, .9)); mx = h.kick(h.kick(D(m1, pel=(.03, 0, 1.08), pr=(0, -8, 0), ch=(0, 8, 0), hd=(0, -4, 0), ftr=(0, -16, 0), ftl=(0, -16, 0), kr=(.2, -.1, 1), kl=(.2, .1, 1), hr=(-.02, -.48, 1.20), hl=(.22, .34, 1.32)), "r", 1, -.72, 1.0, lat=-.13), "l", 1, -.60, 1.0, lat=.08)
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mx, "out"), (4, add(mx, pr=(0, 1, 0)), "lin"), (6, add(mx, pr=(0, 2, 0)), "lin"), (7, add(mx, pr=(0, 2, 0)), "lin")]
    n1 = D(TUCK, pr=(8, 0, 0), ch=(4, -6, 0), hd=(-8, 0, 0), hr=(.12, -.22, 1.80), er=(.3, -.8, .2), hl=(.16, .12, 1.82), el=(.3, .8, .2), **FECHA); nx = D(TUCK, pel=(.02, 0, 1.08), pr=(2, 34, 0), ch=(0, 24, 0), hd=(-2, -46, 0), hr=(.60, -.12, 1.00), er=(.1, -.9, -.2), hl=(.62, .04, 1.03), el=(.1, .9, -.2), **FECHA)
    M["jump_punch"] = [(0, TUCK), (1, n1, "out"), (2, D(mix(n1, nx, .55), hr=(.48, -.18, 1.56), hl=(.52, .08, 1.60)), "in"), (3, nx, "out3"), (6, add(nx, pr=(0, 1, 0), hr=(-.02, 0, -.04), hl=(-.02, 0, -.04)), "lin"), (9, add(nx, pr=(0, 2, 0), hr=(-.05, 0, -.07), hl=(-.05, 0, -.07)), "lin")]
    # corridas curtas: entra baixo, com as mãos na altura do joelho do rival
    d1 = D(G, pel=(.12, 0, .68), pr=(10, 34, 0), ch=(4, 16, 0), hd=(-12, -44, 0), fl=(.50, .17, .15), ftl=(-6, -6, 0), fr=(-.44, -.21, .20), ftr=(16, 60, 0), tor=54.0, hr=(.44, -.34, .66), hl=(.60, .16, .74)); d2 = D(d1, pel=(.12, 0, .72), fl=(.30, .17, .12), fr=(-.12, -.21, .26), ftr=(10, 40, 0), tor=10.0, kr=(1, -.3, .4))
    M["dash_fwd"] = [(0, mix(G, d1, .7)), (1, d1, "out"), (2, d2, "lin"), (3, mix(d2, G, .5), "io")]
    b1 = D(G, pel=(-.12, 0, .78), pr=(12, 4, 0), ch=(8, 6, 0), hd=(-14, -8, 0), fl=(.26, .17, .20), ftl=(-6, 12, 0), fr=(-.40, -.21, .12), ftr=(24, 10, 0), tor=10.0); b2 = D(b1, pel=(-.08, 0, .80), fl=(.12, .17, .16), fr=(-.34, -.21, .15)); M["dash_back"] = [(0, mix(G, b1, .7)), (1, b1, "out"), (2, b2, "lin"), (3, mix(b2, G, .5), "io")]
    # ESPECIAL "Pote Fechado": tira um pote da rede das costas e joga por cima, de colher (quadro 6 solta)
    r1 = D(G, pel=(-.05, 0, .84), pr=(22, 4, 0), ch=(20, 4, 0), hd=(-40, -8, 0), hr=(-.14, -.24, 1.50), er=(-.2, -.9, .5), hl=(.54, .18, 1.22)); r2 = add(r1, pel=(-.03, 0, -.02), pr=(4, -2, 0), hr=(-.06, -.04, -.04)); r3 = D(G, pel=(.10, 0, .82), pr=(-10, 16, 0), ch=(-14, 10, 0), hd=(20, -24, 0), fl=(.46, .17, .105), fr=(-.28, -.21, .18), ftr=(18, 48, 0), tor=46.0, hr=(.50, -.22, 1.62), er=(.2, -.9, -.2), hl=(.22, .32, 1.06), el=(-.6, .8, -.1))
    r4 = D(r3, pel=(.14, 0, .78), pr=(-14, 26, 0), hr=(.66, -.14, 1.16), er=(.1, -.9, -.3)); M["special"] = [(0, G), (2, r1, "out"), (4, r2, "io"), (5, mix(r2, r3, .45), "in"), (6, r3, "lin"), (7, r4, "out"), (9, add(r4, pel=(.004, 0, .004)), "lin"), (12, mix(r4, G, .55), "io"), (15, G, "io")]
    # ESPECIAL "Roda de Oleiro": bate as palmas no chão (quadro 4) e ergue as duas juntas, puxando a parede do vaso (quadros 6 a 11)
    t1 = D(G, pel=(.0, 0, .86), pr=(8, 4, 0), ch=(6, 0, 0), hd=(-12, -4, 0), hr=(.34, -.24, 1.46), er=(-.2, -.9, 0), hl=(.42, .12, 1.50)); t2 = D(CR, pel=(.04, 0, .43), pr=(8, 40, 0), ch=(4, 26, 0), hd=(-12, -56, 0), hr=(.42, -.24, .15), er=(-.3, -1, .3), hl=(.50, .14, .16), el=(-.3, 1, .3)); t3 = add(t2, pel=(0, 0, -.01))
    t4 = D(CR, pel=(.02, 0, .60), pr=(10, 26, 0), ch=(6, 14, 0), hd=(-16, -34, 0), hr=(.48, -.20, .66), er=(-.1, -.9, -.4), hl=(.54, .08, .70), el=(-.1, .9, -.4)); t5 = D(G, pel=(.0, 0, .84), pr=(10, 6, 0), ch=(6, 2, 0), hd=(-14, -6, 0), hr=(.46, -.18, 1.24), er=(0, -.8, -.6), hl=(.52, .06, 1.28), el=(0, .8, -.6))
    M["orlo_roda"] = [(0, G), (2, t1, "out"), (4, t2, "in"), (6, t3, "out"), (8, t4, "io"), (11, t5, "io"), (13, add(t5, hr=(0, 0, .02), hl=(0, 0, .02)), "io"), (16, G, "io")]
    # ENTRADA: chega de cócoras, girando um vaso que não existe, e se levanta. VITÓRIA: tira a tampa como quem tira o chapéu
    i0 = D(CR, pel=(-.06, 0, .42), pr=(24, 24, 0), ch=(14, 18, 0), hd=(-24, -14, 0), hr=(.30, -.20, .44), er=(-.4, -.9, -.2), hl=(.42, .14, .46), el=(-.3, .9, -.2)); i1 = add(i0, hr=(.05, .04, .10), hl=(-.03, -.03, .10), hd=(0, 4, 0)); i2 = D(G, pel=(-.02, 0, .86), pr=(12, 8, 0), ch=(6, 6, 0), hd=(-16, -12, 0), hr=(.30, -.34, 1.02), hl=(.44, .20, 1.10))
    M["intro"] = [(0, i0), (4, i1, "io"), (8, i0, "io"), (12, D(mix(i1, i2, .4), hd=(-34, -10, 0)), "io"), (16, i2, "io"), (20, G, "io")]
    y0 = D(G, pel=(0, 0, .93), pr=(16, 2, 0), ch=(8, 0, 0), hd=(-22, -2, 0), fl=(.13, .16, .10), ftl=(-10, 0, 0), fr=(-.12, -.18, .10), ftr=(28, 0, 0), tor=0.0, hr=(-.16, -.46, 1.04), er=(-.8, -.8, 0), hl=(.30, .10, 1.72), el=(.2, .9, -.2)); y1 = D(y0, pr=(16, 10, 0), ch=(8, 8, 0), hd=(-22, 12, 0), hl=(.36, .16, 1.60)); M["victory"] = [(0, G), (5, y0, "io"), (9, y1, "io"), (14, add(y1, pel=(0, 0, -.006), hd=(0, 2, 0)), "io"), (18, y1, "io"), (22, y1, "io")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .22, .07, 22.0, 3), "walk_back": andar(G, True, .22, .07, 24.0, 3)}
PROPS = {"special": {"evento": {"solta": 6}}, "orlo_roda": {"evento": {"crava": 4}}}
