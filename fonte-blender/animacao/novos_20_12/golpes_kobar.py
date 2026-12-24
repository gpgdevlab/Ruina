"""KOBAR, o que dobra o caminho. Luta leve: base alta, na ponta dos pés, entra e sai com a lança. Dois golpes pesam de propósito, o direto (estocada
com o corpo inteiro) e o chute forte (a lança crava no chão e ele gira o chute apoiado nela).
r = lado perto da câmera (mão de trás, que empurra a lança), l = mão da frente, que guia. Quadros do jogo (15 fps).
A lança é a dona da pose: "c" = ponto da haste contado da bacia (o lanca_poses.py ainda empurra a haste para o lado até ela sair do corpo), "sp" = (graus para cima, graus para o lado de longe), "sr"/"sl" = onde cada mão segura,
"two" = a mão da frente está nela. Quem acha os punhos é o remodelagem/lanca_poses.py."""
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = 1.06
G = {"pel": (0.02, 0.0, 0.875), "pr": (18, 8, 0), "ch": (6, 9, 0), "hd": (-12, -13, 0),
     "fr": (-0.33, -0.19, 0.135), "ftr": (26, 24, 0), "kr": (1.0, -0.45, 0.0), "tor": 24.0,
     "fl": (0.36, 0.15, 0.105), "ftl": (-6, 4, 0), "kl": (1.0, 0.25, 0.1), "tol": 4.0,
     "hr": (0.0, -0.36, 0.95), "er": (-0.7, -0.7, -0.35), "hl": (0.40, 0.10, 1.20), "el": (0.1, 0.55, -0.85),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0,
     "c": (0.12, -0.13, 0.20), "sp": (31, 4), "sr": -0.24, "sl": 0.22, "two": 1.0, "rl": 0.0}
CR = D(G, pel=(-0.04, 0, 0.52), pr=(16, 20, 0), ch=(6, 16, 0), hd=(-10, -32, 0), fl=(0.33, 0.17, 0.10), ftl=(-6, 0, 0), kl=(1, .3, .45), tol=0.0, fr=(-0.34, -0.20, 0.145), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0,
       hr=(0.10, -0.38, 0.66), hl=(0.44, 0.12, 0.90), c=(0.22, -0.15, 0.24), sp=(24, 4))
TUCK = D(G, pel=(0, 0, 1.08), pr=(14, 20, 0), ch=(6, 16, 0), hd=(-10, -30, 0), fl=(0.24, 0.16, 0.66), ftl=(-6, 30, 0), kl=(1, .2, .7), tol=0.0, fr=(-0.14, -0.19, 0.56), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0,
         hr=(0.10, -0.38, 1.16), hl=(0.44, 0.12, 1.40), c=(0.20, -0.15, 0.27), sp=(26, 4))


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=1.1)
    # GUARDA: quica de leve na ponta dos pés; a lança acompanha com um quadro de atraso
    a = add(G, pel=(.008, 0, -.034), pr=(0, 2, 0), ch=(0, 3, 0), hd=(0, -4, 0), ftr=(0, -4, 0), c=(.004, 0, .012), sp=(-2, 0)); b = add(G, pel=(-.004, 0, .010), ch=(0, -2, 0), hd=(0, 1, 0), ftr=(0, 5, 0), c=(0, 0, -.004), sp=(2, 0))
    M["idle"] = [(0, G), (4, a, "io"), (8, b, "io"), (12, add(a, pel=(0, 0, .010)), "io"), (16, G, "io")]
    M["crouch_hit"] = [(0, CR), (1, D(CR, pel=(-.09, 0, .50), pr=(14, 6, 0), ch=(6, -6, 0), hd=(-8, -12, 0), c=(.20, -.15, .25), sp=(34, 4)), "out"), (3, D(CR, pel=(-.10, 0, .50), pr=(14, 8, 0), ch=(6, -4, 0), hd=(-8, -14, 0), c=(.20, -.15, .25), sp=(36, 4)), "lin"), (6, CR, "io")]
    # apanhar: a mão da frente não larga a haste, a ponta é que sobe ou cai
    for nome, sp, c in (("hit_high", (50, 2), (.10, -.15, .22)), ("hit_low", (12, 6), (.20, -.15, .24))): M[nome] = [(q, P if i in (0, len(M[nome]) - 1) else D(P, sp=tuple(x + (y - x) * [0, .7, 1, .7, .35, .1][min(i, 5)] for x, y in zip(G["sp"], sp)), c=tuple(x + (y - x) * [0, .7, 1, .7, .35, .1][min(i, 5)] for x, y in zip(G["c"], c))), *e) for i, (q, P, *e) in enumerate(M[nome])]
    # defesa: a haste em pé na frente do corpo, uma mão no alto e outra embaixo
    bk = D(G, pel=(-.05, 0, .85), pr=(14, 8, 0), ch=(8, 10, 0), hd=(-14, -10, 0), c=(.36, -.10, .34), sp=(76, 0), sr=-.22, sl=.20, er=(-.2, -.7, -.7), el=(.1, .6, -.8)); M["block"] = [(0, mix(G, bk, .55), "out"), (1, mix(G, bk, .9), "out"), (2, bk, "io")]
    cb = D(CR, pel=(-.06, 0, .51), c=(.38, -.10, .38), sp=(74, 0), sr=-.20, sl=.20, er=(-.2, -.7, -.7), el=(.1, .6, -.8)); M["crouch_block"] = [(0, mix(CR, cb, .55), "out"), (1, mix(CR, cb, .9), "out"), (2, cb, "io")]
    # SOCO FRACO "Ponta": estocada curta e seca, quase só de braço; o pé da frente avança meio palmo
    j0 = add(G, pel=(-.012, 0, -.015), c=(-.05, 0, -.01), sp=(-9, 0)); j1 = D(G, pel=(.10, 0, .845), pr=(8, 12, 0), ch=(-4, 12, 0), hd=(0, -18, 0), fl=(.46, .15, .105), fr=(-.31, -.19, .15), ftr=(20, 34, 0), tor=34.0, c=(.30, -.09, .33), sp=(9, 2), sr=-.42, sl=.10)
    j2 = add(j1, pel=(.012, 0, -.004), c=(.015, 0, 0)); M["jab"] = [(0, G), (1, j0, "out"), (2, j1, "out3"), (3, j2, "lin"), (4, mix(j2, G, .6), "io"), (5, mix(j2, G, .92), "io"), (6, G, "io")]
    # DIRETO "Travessia": recua a lança até o ombro, afunda na perna da frente e atravessa com o corpo todo
    c1 = D(G, pel=(-.05, 0, .84), pr=(30, 6, 0), ch=(16, 6, 0), hd=(-34, -10, 0), c=(-.10, -.18, .32), sp=(12, 6), sr=-.22, sl=.24); c2 = D(c1, pel=(.02, 0, .85), pr=(26, 8, 0), fl=(.50, .15, .19), ftl=(-8, -14, 0), c=(-.13, -.18, .33), sp=(8, 5))
    c3 = D(c2, pel=(.27, 0, .735), pr=(-2, 20, 0), ch=(-12, 14, 0), hd=(12, -28, 0), fl=(.68, .15, .105), ftl=(-8, 0, 0), kl=(1, .25, .3), fr=(-.34, -.19, .19), ftr=(12, 54, 0), tor=52.0, kr=(1, -.4, -.1), c=(.44, -.07, .36), sp=(4, 1), sr=-.46, sl=.06)
    c4 = add(c3, pel=(.03, 0, -.014), pr=(0, 3, 0), hd=(0, -3, 0), c=(.02, 0, -.004)); c6 = D(mix(c4, G, .45), c=(.18, -.14, .30), sp=(16, 3), fl=(.58, .15, .13)); c7 = D(mix(c4, G, .8), c=(.13, -.13, .23), sp=(26, 4), fl=(.42, .15, .13))
    M["cross"] = [(0, G), (2, c1, "out"), (3, c2, "io"), (4, mix(c2, c3, .55), "in"), (5, c3, "out3"), (6, c4, "out"), (8, add(c4, pel=(.004, 0, -.006)), "lin"), (10, c6, "io"), (11, c7, "io"), (13, G, "io")]
    # CHUTE FRACO "Passo-barreira": a perna da frente empurra de sola, a lança fica em pé do lado do corpo
    k1 = D(G, pel=(-.02, 0, .885), pr=(14, 0, 0), ch=(6, 6, 0), hd=(-10, -6, 0), fl=(.26, .15, .42), ftl=(-4, 20, 0), kl=(1, .2, .7), c=(.06, -.18, .27), sp=(56, 6), sr=-.26, sl=.18, fr=(-.24, -.18, .12), ftr=(26, 12, 0), tor=12.0)
    k2 = h.kick(D(k1, pel=(.04, 0, .895), pr=(6, -14, 0), ch=(4, 0, 0), hd=(-4, 10, 0), ftl=(0, -30, 0), kl=(.2, .2, 1), c=(.03, -.19, .28), sp=(64, 6)), "l", 1, .06, 1.02, lat=.10); k3 = add(k2, pel=(.02, 0, -.005))
    M["kick_front"] = [(0, G), (1, mix(G, k1, .6), "io"), (2, k1, "out"), (3, k2, "out3"), (4, k3, "lin"), (5, D(mix(k3, k1, .6), fl=(.52, .15, .52)), "io"), (6, D(k1, fl=(.36, .15, .30)), "io"), (8, mix(D(k1, fl=(.40, .15, .13)), G, .6), "io"), (10, G, "io")]
    # CHUTE FORTE "Eixo": crava o pé da lança na frente, sobe apoiado nela e o corpo vem atrás da perna
    q1 = D(G, pel=(.03, 0, .82), pr=(18, 16, 0), ch=(6, 12, 0), hd=(-14, -22, 0), c=(.26, -.12, .08), sp=(60, 4), sr=.02, sl=.38); q2 = D(q1, pel=(.12, 0, .84), pr=(10, 10, 0), fl=(.44, .15, .105), ftl=(-26, 6, 0), fr=(-.20, -.22, .24), ftr=(18, 50, 0), tor=20.0, kr=(.9, -.5, .1), c=(.30, -.08, -.225), sp=(82, 2), sr=.28, sl=.60)
    q3 = D(q2, pel=(.18, 0, .92), pr=(2, -2, 0), ch=(0, 0, 0), hd=(0, 0, 0), ftl=(-20, 22, 0), tol=22.0, fr=(.10, -.32, .62), ftr=(4, 44, 0), tor=0.0, kr=(1, -.4, .6), c=(.24, -.04, -.345), sp=(88, 3), sr=.42, sl=.72, er=(-.3, -.8, -.4))
    q4 = h.kick(D(q3, pel=(.20, 0, .955), pr=(-4, -22, 0), ch=(-2, -6, 0), hd=(6, 18, 0), ftr=(-4, 6, 0), kr=(.3, -.3, 1), c=(.21, -.02, -.380), sp=(93, 3)), "r", 1, .26, 1.04, lat=-.22); q5 = h.kick(add(q4, pel=(.015, 0, .006), pr=(0, -4, 0), hd=(0, 3, 0)), "r", 1, .44, 1.04, lat=-.16)
    q6 = add(q5, pel=(.008, 0, -.006), fr=(-.03, .04, -.02)); q7 = D(q3, pel=(.16, 0, .89), pr=(2, 2, 0), fr=(.44, -.22, .46), ftr=(0, 20, 0), kr=(1, -.3, .6), c=(.22, -.08, -.10), sp=(78, 4), sr=.24, sl=.54); q8 = D(mix(q7, G, .5), fr=(.04, -.21, .24), ftr=(14, 34, 0), tor=20.0, sp=(56, 4)); q9 = D(mix(q7, G, .82), fr=(-.24, -.20, .16), sp=(38, 4))
    M["kick_round"] = [(0, G), (1, mix(G, q1, .7), "io"), (2, q1, "out"), (3, q2, "io"), (4, q3, "in"), (5, q4, "lin"), (6, q5, "out3"), (7, q6, "lin"), (9, q7, "io"), (10, q8, "io"), (12, q9, "io"), (14, G, "io")]
    # AGACHADO: estocada na canela e varrida com a lança
    p1 = D(CR, pel=(-.06, 0, .51), pr=(24, 18, 0), ch=(10, 14, 0), hd=(-24, -28, 0), c=(.06, -.18, .24), sp=(4, 6)); p2 = D(CR, pel=(.05, 0, .50), pr=(4, 26, 0), ch=(-6, 18, 0), hd=(4, -38, 0), fl=(.40, .17, .10), c=(.50, -.09, .19), sp=(-15, 2), sr=-.44, sl=.05, fr=(-.33, -.20, .17), ftr=(18, 54, 0), tor=52.0)
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, add(p2, c=(.015, 0, 0)), "lin"), (4, mix(p2, CR, .5), "io"), (5, mix(p2, CR, .9), "io"), (6, CR, "io")]
    s1 = D(CR, pel=(-.03, 0, .48), pr=(40, 24, 0), ch=(16, 16, 0), hd=(-46, -36, 0), c=(.02, -.26, .20), sp=(-4, -70), sr=-.30, sl=.10, kr=(1, -.8, -.3)); s2 = D(s1, pel=(.04, 0, .455), pr=(20, 28, 0), ch=(4, 20, 0), hd=(-18, -42, 0), c=(.24, -.24, .06), sp=(-14, -42), sr=-.32, sl=.06)
    s3 = D(s2, pel=(.09, 0, .445), pr=(0, 30, 0), ch=(-10, 22, 0), hd=(10, -46, 0), fl=(.40, .19, .10), c=(.52, -.10, .05), sp=(-15, -4), sr=-.34, sl=.02); s4 = D(s3, pel=(.10, 0, .445), pr=(-10, 28, 0), ch=(-16, 20, 0), hd=(24, -42, 0), c=(.50, .06, .06), sp=(-13, 26))
    M["crouch_kick"] = [(0, CR), (1, mix(CR, s1, .6), "io"), (2, s1, "out"), (3, s2, "in"), (4, s3, "lin"), (5, s4, "out"), (6, add(s4, sp=(0, 5)), "lin"), (8, D(mix(s4, CR, .5), sp=(6, 12)), "io"), (10, mix(s4, CR, .92), "io"), (11, CR, "io")]
    # GANCHO "Rasgo": sai de baixo e a ponta sobe abrindo o ar na frente do rosto
    g1 = D(CR, pel=(-.02, 0, .50), pr=(28, 24, 0), ch=(10, 18, 0), hd=(-30, -34, 0), c=(.14, -.22, .17), sp=(-24, -6), sr=-.26, sl=.20); g2 = D(CR, pel=(.07, 0, .66), pr=(12, 14, 0), ch=(0, 10, 0), hd=(-8, -20, 0), c=(.34, -.16, .22), sp=(12, 0), sr=-.28, sl=.14)
    g3 = D(G, pel=(.14, 0, .90), pr=(2, -2, 0), ch=(-6, -4, 0), hd=(6, -2, 0), fl=(.42, .15, .105), fr=(-.20, -.19, .19), ftr=(16, 50, 0), tor=48.0, c=(.40, -.12, .42), sp=(48, 0), sr=-.30, sl=.10, er=(.1, -.8, -.6)); g4 = D(g3, pel=(.16, 0, .955), pr=(-2, -8, 0), ch=(-8, -10, 0), hd=(8, 8, 0), ftr=(12, 62, 0), tor=56.0, c=(.36, -.08, .56), sp=(72, 2)); g5 = add(g4, c=(-.03, 0, .01), sp=(8, 0))
    M["gancho"] = [(0, mix(CR, g1, .5)), (1, g1, "out"), (2, g2, "in"), (3, g3, "lin"), (4, g4, "out"), (5, g5, "lin"), (6, D(mix(g5, G, .35), sp=(64, 3)), "io"), (7, mix(g5, G, .7), "io"), (8, mix(g5, G, .92), "io"), (9, G, "io")]
    # NO AR: joelho e pé em diagonal; estocada para baixo
    m1 = D(TUCK, pr=(8, 8, 0), ch=(4, 10, 0), hd=(-6, -18, 0), fr=(.24, -.19, .76), ftr=(4, 0, 0), kr=(.8, -.2, .9), c=(.12, -.17, .26), sp=(44, 4)); mx = h.kick(D(m1, pel=(.03, 0, 1.08), pr=(-2, -10, 0), ch=(0, 2, 0), hd=(2, 4, 0), ftr=(0, -28, 0), kr=(0, -.1, 1), fl=(.12, .16, .70), kl=(1, .2, .9), c=(.10, -.15, .30), sp=(58, 4)), "r", 1, -.55, 1.06, lat=-.18)
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mx, "out"), (4, add(mx, pr=(0, 1, 0)), "lin"), (6, add(mx, pr=(0, 2, 0)), "lin"), (7, add(mx, pr=(0, 2, 0)), "lin")]
    n1 = D(TUCK, pr=(24, 6, 0), ch=(12, 4, 0), hd=(-28, -10, 0), c=(-.02, -.19, .44), sp=(-22, 4), sr=-.22, sl=.24, er=(-.6, -.8, .3)); nx = D(TUCK, pel=(.02, 0, 1.08), pr=(2, 24, 0), ch=(-8, 18, 0), hd=(6, -32, 0), c=(.40, -.09, .22), sp=(-44, 2), sr=-.42, sl=.04, er=(-.4, -.9, .2), el=(0, .8, -.4))
    M["jump_punch"] = [(0, TUCK), (1, n1, "out"), (2, mix(n1, nx, .55), "in"), (3, nx, "out3"), (6, add(nx, pr=(0, 1, 0)), "lin"), (9, add(nx, pr=(0, 2, 0)), "lin")]
    # corridas curtas: corpo baixo, a lança apontada para onde ele vai
    d1 = D(G, pel=(.10, 0, .80), pr=(14, 26, 0), ch=(4, 14, 0), hd=(-8, -32, 0), fl=(.50, .15, .16), ftl=(-6, -6, 0), fr=(-.42, -.19, .20), ftr=(16, 60, 0), tor=54.0, c=(.22, -.14, .25), sp=(12, 4), sr=-.34); d2 = D(d1, pel=(.12, 0, .81), fl=(.30, .15, .12), fr=(-.12, -.19, .26), ftr=(10, 40, 0), tor=10.0, kr=(1, -.3, .4))
    M["dash_fwd"] = [(0, mix(G, d1, .7)), (1, d1, "out"), (2, d2, "lin"), (3, mix(d2, G, .5), "io")]
    b1 = D(G, pel=(-.12, 0, .82), pr=(16, -8, 0), ch=(8, 0, 0), hd=(-12, 4, 0), fl=(.26, .15, .20), ftl=(-6, 12, 0), fr=(-.40, -.19, .12), ftr=(24, 10, 0), tor=10.0, c=(.20, -.14, .24), sp=(24, 4)); b2 = D(b1, pel=(-.08, 0, .84), fl=(.12, .15, .16), fr=(-.34, -.19, .15))
    M["dash_back"] = [(0, mix(G, b1, .7)), (1, b1, "out"), (2, b2, "lin"), (3, mix(b2, G, .5), "io")]
    # queda: solta a mão da frente e a lança deita do lado de cá
    Q = []; n = len(M["knockdown"])
    for i, (q, P, *e) in enumerate(M["knockdown"]): w = min(1, q / 9); y = P["pel"][2]; Q.append((q, D(P, two=1 - min(1, q / 3), sp=(30 + (2 - 30) * w, 4 - 12 * w), c=(.10 - .04 * w, -.15 - .29 * w, .24 * (1 - w) + (.062 - y) * w), sr=-.24 - .06 * w, sl=.22), *e))
    M["knockdown"] = Q; LY = Q[-1][1]; Q = []
    for i, (q, P, *e) in enumerate(M["getup"]): w = [0, .25, .7, .9, 1][i]; Q.append((q, D(P, two=[0, 0, .3, 1, 1][i], sp=(2 + 29 * w, -8 + 12 * w), c=tuple([LY["c"], (.10, -.42, .10), (.22, -.24, .32), (.18, -.15, .25), G["c"]][i]), sr=-.24 if i > 1 else -.30), *e))
    M["getup"] = Q
    # ESPECIAL 1, parte 1 "Lança-âncora": puxa por cima do ombro, passo largo e solta no quadro 6
    t1 = D(G, pel=(-.08, 0, .84), pr=(34, -2, 0), ch=(18, -4, 0), hd=(-42, 4, 0), c=(-.26, -.24, .56), sp=(9, 3), sr=.02, sl=.30, two=0.0, hl=(.42, .10, 1.24), el=(.1, .7, -.6), er=(-.5, -.8, .1), fl=(.42, .15, .20), ftl=(-6, -10, 0))
    t0 = D(mix(G, t1, .5), two=.4); t2 = D(t1, pel=(-.10, 0, .835), pr=(38, -6, 0), c=(-.31, -.25, .58), sp=(11, 3)); t3 = D(t1, pel=(.14, 0, .80), pr=(6, 14, 0), ch=(0, 8, 0), hd=(-4, -18, 0), fl=(.62, .15, .105), ftl=(-8, 0, 0), fr=(-.34, -.19, .19), ftr=(14, 48, 0), tor=46.0, c=(.02, -.24, .72), sp=(4, 2), hl=(.34, .20, 1.10), er=(.2, -.8, .3))
    t4 = D(t3, pel=(.22, 0, .775), pr=(-12, 22, 0), ch=(-14, 18, 0), hd=(20, -34, 0), c=(.42, -.16, .58), sp=(-4, 1), hl=(.18, .30, 1.00), el=(-.6, .8, 0), er=(.1, -.8, -.3)); t5 = D(t4, pel=(.25, 0, .765), pr=(-16, 26, 0), ch=(-16, 22, 0), hd=(24, -40, 0), c=(.42, -.10, .34), sp=(-12, 1)); t6 = D(mix(t5, G, .45), two=0.0, c=(.26, -.14, .28), hl=(.34, .16, 1.10)); t7 = D(mix(t5, G, .85), two=.6, c=(.14, -.13, .22))
    M["special"] = [(0, G), (1, t0, "io"), (2, t1, "out"), (3, t2, "lin"), (4, mix(t2, t3, .6), "in"), (5, t3, "lin"), (6, t4, "out"), (7, t5, "out"), (9, add(t5, pel=(0, 0, -.006)), "lin"), (12, t6, "io"), (14, t7, "io"), (15, G, "io")]
    # ESPECIAL 1, parte 2 "chega": sai da dobra já agarrado na lança cravada e arranca num corte para cima
    e0 = D(CR, pel=(-.10, 0, .56), pr=(10, 26, 0), ch=(4, 18, 0), hd=(-6, -38, 0), c=(.30, -.13, .22), sp=(-52, 2), sr=-.34, sl=.02, er=(-.4, -.9, .1), el=(0, .8, -.4)); e1 = D(g2, pel=(.02, 0, .70), c=(.32, -.15, .24), sp=(-8, 0)); e2 = D(g3, pel=(.12, 0, .87), c=(.42, -.12, .40), sp=(34, 0)); e3 = D(g4, pel=(.14, 0, .93), c=(.36, -.08, .52), sp=(66, 2))
    M["kobar_chega"] = [(0, e0), (1, e1, "in"), (2, e2, "lin"), (3, e3, "out"), (4, add(e3, sp=(7, 0), c=(-.02, 0, .01)), "lin"), (6, D(mix(e3, G, .3), sp=(62, 3)), "io"), (8, mix(e3, G, .7), "io"), (10, G, "io")]
    # ESPECIAL 2 "Dobra": crava o pé da lança e puxa o chão como quem puxa um tapete; quando o rival chega, a ponta já está lá
    f1 = D(G, pel=(.00, 0, .90), pr=(16, 0, 0), ch=(6, 0, 0), hd=(-12, -4, 0), c=(.30, -.13, .42), sp=(82, 2), sr=-.16, sl=.20, er=(-.1, -.9, -.3)); f2 = D(f1, pel=(.03, 0, .76), pr=(8, 14, 0), ch=(0, 10, 0), hd=(-6, -20, 0), c=(.50, -.13, -.150), sp=(84, 2), sr=.20, sl=.46, fl=(.40, .15, .105)); f2b = add(f2, pel=(0, 0, -.012), c=(0, 0, .012))
    f3 = D(f2, pel=(-.12, 0, .74), pr=(22, 4, 0), ch=(12, 2, 0), hd=(-24, -4, 0), c=(.49, -.13, -.140), sp=(100, 2), sr=.22, sl=.48, fl=(.38, .15, .105), ftl=(-6, -10, 0), kl=(1, .25, .4)); f4 = D(f3, pel=(-.17, 0, .73), pr=(26, -4, 0), ch=(14, -4, 0), hd=(-30, 6, 0), c=(.455, -.13, -.150), sp=(108, 2), sr=.24, sl=.50)
    f5 = D(c1, pel=(-.08, 0, .80), c=(-.04, -.19, .32), sp=(22, 6)); f6 = D(c3, pel=(.17, 0, .755), c=(.36, -.08, .39), sp=(4, 1), sr=-.44, sl=.08); f7 = add(f6, pel=(.02, 0, -.01), c=(.02, 0, 0))
    M["kobar_dobra"] = [(0, G), (1, mix(G, f1, .7), "io"), (2, f1, "out"), (3, f2, "in"), (4, f2b, "lin"), (6, f3, "io"), (8, f4, "out"), (9, D(mix(f4, f5, .5), sp=(70, 4), c=(.20, -.18, .30)), "io"), (10, f5, "out"), (11, f6, "out3"), (12, f7, "lin"), (13, add(f7, pel=(0, 0, -.004)), "lin"), (15, D(mix(f7, G, .5), sp=(16, 3)), "io"), (17, G, "io")]
    # ENTRADA: lança em pé, apoiada no chão; roda uma vez do lado do corpo e cai na guarda. VITÓRIA: volta a apoiar e descansa nela
    i0 = D(G, pel=(0, 0, .945), pr=(22, 0, 0), ch=(4, 0, 0), hd=(-14, 0, 0), fl=(.13, .15, .10), ftl=(-14, 0, 0), tol=0.0, fr=(-.11, -.17, .10), ftr=(26, 0, 0), tor=0.0, c=(.34, -.27, -.325), sp=(88, 0), sr=.63, sl=.80, two=0.0, hl=(-.02, .32, .92), el=(-.6, .8, 0), er=(-.1, -.8, -.6), hr=(.2, -.3, 1.2))
    i1 = add(i0, pel=(0, 0, -.008), hd=(-4, -6, 0)); i2 = D(i0, pel=(.02, 0, .93), c=(.32, -.32, .22), sp=(60, -6), sr=.08, hl=(.10, .26, 1.02)); ang = [(-20, .30, .20), (-100, .20, .06), (-190, .08, .10), (-270, .16, .24)]
    i3 = [D(mix(i2, G, .2 + .15 * k), c=(x, -.36, z), sp=(p, -5), sr=-.02, two=0.0, hl=(.20 + .05 * k, .20, 1.06), el=(.1, .6, -.8)) for k, (p, x, z) in enumerate(ang)]; i4 = D(G, sp=(-329, 4)); i5 = D(G, sp=(-329, 4), pel=(.02, 0, .845))
    M["intro"] = [(0, i0), (5, i1, "io"), (8, i0, "io"), (10, i2, "io"), (11, i3[0], "lin"), (12, i3[1], "lin"), (13, i3[2], "lin"), (14, i3[3], "lin"), (16, i5, "out"), (20, i4, "io")]
    v1 = D(i0, pr=(26, -2, 0), hd=(-22, -4, 0), fl=(.16, .16, .10)); M["victory"] = [(0, G), (3, D(mix(G, i2, .7), sp=(54, -2), two=.3), "io"), (6, D(i2, sp=(80, -2), c=(.32, -.30, .02), sr=.25), "io"), (9, v1, "io"), (12, add(v1, pel=(0, 0, -.012), hd=(0, 3, 0)), "io"), (17, add(v1, ch=(0, -2, 0), hd=(0, -5, 0), pel=(0, 0, .004)), "io"), (22, v1, "io")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .25, .09, 22.0, 5), "walk_back": andar(G, True, .25, .08, 24.0)}
PROPS = {"special": {"evento": {"lancar": 6}}, "kobar_dobra": {"evento": {"cravar": 3, "furar": 11}}}
