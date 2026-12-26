"""ILVAR, o rastreador da aurora. Luta de lado, como quem mira: o arco vai em pé na frente do corpo e a mão livre fica recolhida no peito.
r = lado perto da câmera (a mão do arco), l = a outra. "c", "sp", "sr" = onde está o arco (veja golpes_kobar.py); "rl" = giro dele em volta do próprio eixo."""
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = 1.06
G = {"pel": (0.0, 0.0, 0.870), "pr": (10, 7, 0), "ch": (4, 5, 0), "hd": (-10, -10, 0),
     "fr": (-0.30, -0.17, 0.135), "ftr": (26, 26, 0), "kr": (1.0, -0.45, 0.0), "tor": 24.0,
     "fl": (0.34, 0.15, 0.105), "ftl": (-6, 4, 0), "kl": (1.0, 0.25, 0.1), "tol": 4.0,
     "hr": (0.40, -0.20, 1.12), "er": (-0.5, -0.6, -0.6), "hl": (0.16, 0.12, 1.20), "el": (-0.4, 0.75, -0.5),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0,
     "c": (0.53, -0.17, 0.20), "sp": (78, 0), "sr": 0.0, "sl": 0.22, "two": 0.0, "rl": 0.0}
CR = D(G, pel=(-0.04, 0, 0.52), pr=(12, 24, 0), ch=(6, 16, 0), hd=(-10, -34, 0), fl=(0.33, 0.17, 0.10), ftl=(-6, 0, 0), kl=(1, .3, .45), tol=0.0, fr=(-0.34, -0.20, 0.145), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0,
       hr=(0.42, -0.24, 0.84), hl=(0.20, 0.14, 0.86), c=(.53, -.17, .29), sp=(82, 0))
TUCK = D(G, pel=(0, 0, 1.08), pr=(14, 20, 0), ch=(6, 16, 0), hd=(-10, -30, 0), fl=(0.24, 0.16, 0.66), ftl=(-6, 30, 0), kl=(1, .2, .7), tol=0.0, fr=(-0.14, -0.19, 0.56), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0,
         hr=(0.36, -0.24, 1.34), hl=(0.18, 0.14, 1.40), c=(.49, -.17, .26), sp=(84, 0))


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=1.1)
    # GUARDA: respira baixo; o arco balança um quadro depois do corpo
    a = add(G, pel=(.006, 0, -.026), pr=(0, 2, 0), ch=(0, 2, 0), hd=(0, -3, 0), c=(.004, 0, .010), sp=(-3, 0)); b = add(G, pel=(-.004, 0, .008), ch=(0, -2, 0), hd=(0, 1, 0), sp=(2, 0))
    M["idle"] = [(0, G), (4, a, "io"), (8, b, "io"), (12, add(a, pel=(0, 0, .008)), "io"), (16, G, "io")]
    # apanhar: o braço do arco recolhe com o corpo
    for nome, sp, c in (("hit_high", (100, 4), (.34, -.20, .30)), ("hit_low", (56, 4), (.40, -.19, .30))):
        u = [0, .6, 1, .7, .35, .1]; n = len(M[nome]) - 1
        M[nome] = [(q, P if i in (0, n) else D(P, sp=tuple(x + (y - x) * u[min(i, 5)] for x, y in zip(G["sp"], sp)), c=tuple(x + (y - x) * u[min(i, 5)] for x, y in zip(G["c"], c))), *e) for i, (q, P, *e) in enumerate(M[nome])]
    M["crouch_hit"] = [(0, CR), (1, D(CR, pel=(-.09, 0, .50), pr=(14, 6, 0), ch=(6, -6, 0), hd=(-8, -12, 0), c=(.38, -.19, .34), sp=(80, 2)), "out"), (3, D(CR, pel=(-.10, 0, .50), pr=(14, 8, 0), ch=(6, -4, 0), hd=(-8, -14, 0), c=(.38, -.19, .34), sp=(82, 2)), "lin"), (6, CR, "io")]
    # defesa: o arco em pé e perto, a outra mão firma o antebraço por trás
    bk = D(G, pel=(-.05, 0, .845), pr=(10, 10, 0), ch=(6, 10, 0), hd=(-12, -14, 0), c=(.40, -.12, .36), sp=(88, 0), er=(-.2, -.7, -.7), hl=(.27, .04, 1.18), el=(.1, .7, -.7)); M["block"] = [(0, mix(G, bk, .55), "out"), (1, mix(G, bk, .9), "out"), (2, bk, "io")]
    cb = D(CR, pel=(-.06, 0, .51), c=(.42, -.12, .40), sp=(84, 0), er=(-.2, -.7, -.7), hl=(.29, .04, .84), el=(.1, .7, -.7)); M["crouch_block"] = [(0, mix(CR, cb, .55), "out"), (1, mix(CR, cb, .9), "out"), (2, cb, "io")]
    # SOCO FRACO "Bico": a lâmina de cima desce para a frente, só de pulso e braço
    j0 = add(G, pel=(-.012, 0, -.012), c=(-.07, 0, .04), sp=(14, 0)); j1 = D(G, pel=(.09, 0, .845), pr=(4, 12, 0), ch=(-10, 12, 0), hd=(6, -18, 0), fl=(.45, .15, .105), fr=(-.29, -.18, .15), ftr=(20, 34, 0), tor=34.0, c=(.55, -.10, .45), sp=(16, 0), er=(-.1, -.5, -.9), hl=(.10, .20, 1.14))
    j2 = add(j1, pel=(.012, 0, -.004), sp=(-5, 0)); M["jab"] = [(0, G), (1, j0, "out"), (2, j1, "out3"), (3, j2, "lin"), (4, mix(j2, G, .6), "io"), (5, mix(j2, G, .92), "io"), (6, G, "io")]
    # DIRETO "Crescente": arma o arco atrás do ombro, passo longo, e a lâmina de cima corta de cima a baixo
    c1 = D(G, pel=(-.06, 0, .845), pr=(26, 2, 0), ch=(16, -2, 0), hd=(-32, 0, 0), c=(.06, -.30, .66), sp=(118, 6), er=(-.5, -.8, .2), hl=(.34, .08, 1.24), el=(.1, .7, -.6)); c2 = D(c1, pel=(.03, 0, .85), pr=(24, 4, 0), fl=(.48, .15, .19), ftl=(-8, -14, 0), c=(.07, -.30, .69), sp=(124, 6))
    c3 = D(c2, pel=(.26, 0, .745), pr=(-8, 20, 0), ch=(-16, 14, 0), hd=(20, -30, 0), fl=(.67, .15, .105), ftl=(-8, 0, 0), kl=(1, .25, .3), fr=(-.33, -.19, .19), ftr=(12, 54, 0), tor=52.0, kr=(1, -.4, -.1), c=(.57, -.08, .44), sp=(16, 0), er=(-.1, -.8, -.4), hl=(-.02, .32, .98), el=(-.7, .7, 0))
    c4 = D(c3, pel=(.29, 0, .73), pr=(-14, 26, 0), ch=(-18, 18, 0), hd=(26, -40, 0), c=(.54, -.05, .28), sp=(-28, -2)); c6 = D(mix(c4, G, .45), c=(.50, -.15, .26), sp=(26, 0), fl=(.57, .15, .13)); c7 = D(mix(c4, G, .8), sp=(62, 0), fl=(.42, .15, .13))
    M["cross"] = [(0, G), (2, c1, "out"), (3, c2, "io"), (4, D(mix(c2, c3, .5), c=(.38, -.20, .64), sp=(74, 3)), "in"), (5, c3, "lin"), (6, c4, "out"), (8, add(c4, pel=(.004, 0, -.006), sp=(-3, 0)), "lin"), (10, c6, "io"), (11, c7, "io"), (13, G, "io")]
    # CHUTE FRACO "Afasta": sola da perna da frente, para abrir a distância do arco
    k1 = D(G, pel=(-.02, 0, .885), pr=(8, 0, 0), ch=(4, 4, 0), hd=(-8, -4, 0), fl=(.26, .15, .42), ftl=(-4, 20, 0), kl=(1, .2, .7), c=(.38, -.22, .34), sp=(88, 4), fr=(-.24, -.18, .12), ftr=(26, 12, 0), tor=12.0)
    k2 = h.kick(D(k1, pel=(.04, 0, .895), pr=(4, -14, 0), ch=(4, 0, 0), hd=(-4, 10, 0), ftl=(0, -30, 0), kl=(.2, .2, 1), c=(.26, -.28, .36), sp=(98, 4)), "l", 1, .06, 1.02, lat=.10); k3 = add(k2, pel=(.02, 0, -.005))
    M["kick_front"] = [(0, G), (1, mix(G, k1, .6), "io"), (2, k1, "out"), (3, k2, "out3"), (4, k3, "lin"), (5, D(mix(k3, k1, .6), fl=(.52, .15, .52)), "io"), (6, D(k1, fl=(.36, .15, .30)), "io"), (8, mix(D(k1, fl=(.40, .15, .13)), G, .6), "io"), (10, G, "io")]
    # CHUTE FORTE "Volta do caçador": a perna de trás sobe em arco enquanto o arco vai para trás, de contrapeso
    q1 = D(G, pel=(.03, 0, .83), pr=(14, 12, 0), ch=(8, 8, 0), hd=(-14, -18, 0), c=(.42, -.18, .28), sp=(70, 2)); q2 = D(q1, pel=(.11, 0, .85), pr=(6, 8, 0), fl=(.44, .15, .105), ftl=(-26, 6, 0), fr=(-.20, -.22, .24), ftr=(18, 50, 0), tor=20.0, kr=(.9, -.5, .1), c=(.34, -.24, .34), sp=(84, 4))
    q3 = D(q2, pel=(.17, 0, .90), pr=(0, -2, 0), ch=(0, 0, 0), hd=(0, 0, 0), ftl=(-20, 22, 0), tol=22.0, fr=(.10, -.32, .62), ftr=(4, 44, 0), tor=0.0, kr=(1, -.4, .6), c=(.12, -.34, .32), sp=(104, 6), hl=(.34, .14, 1.26), el=(.1, .7, -.6))
    q4 = h.kick(D(q3, pel=(.20, 0, .935), pr=(-6, -22, 0), ch=(-2, -6, 0), hd=(8, 18, 0), ftr=(-4, 6, 0), kr=(.3, -.3, 1), c=(-.12, -.40, .26), sp=(122, 8)), "r", 1, .26, 1.04, lat=-.22); q5 = h.kick(add(q4, pel=(.015, 0, .006), pr=(0, -4, 0), hd=(0, 3, 0), c=(-.05, 0, .02), sp=(6, 0)), "r", 1, .44, 1.04, lat=-.16)
    q6 = add(q5, pel=(.008, 0, -.006), fr=(-.03, .04, -.02)); q7 = D(q3, pel=(.16, 0, .88), pr=(2, 2, 0), fr=(.44, -.22, .46), ftr=(0, 20, 0), kr=(1, -.3, .6), c=(.14, -.32, .30), sp=(104, 6)); q8 = D(mix(q7, G, .5), fr=(.04, -.21, .24), ftr=(14, 34, 0), tor=20.0); q9 = D(mix(q7, G, .82), fr=(-.24, -.18, .155))
    M["kick_round"] = [(0, G), (1, mix(G, q1, .7), "io"), (2, q1, "out"), (3, q2, "io"), (4, q3, "in"), (5, q4, "lin"), (6, q5, "out3"), (7, q6, "lin"), (9, q7, "io"), (10, q8, "io"), (12, q9, "io"), (14, G, "io")]
    # AGACHADO: a lâmina de cima fura a canela; na rasteira ela passa rente ao chão, de trás para a frente
    p1 = D(CR, pel=(-.06, 0, .51), c=(.38, -.20, .36), sp=(74, 2)); p2 = D(CR, pel=(.05, 0, .50), pr=(2, 26, 0), ch=(-10, 18, 0), hd=(8, -38, 0), fl=(.40, .17, .10), c=(.56, -.11, .24), sp=(-13, 0), fr=(-.33, -.20, .17), ftr=(18, 54, 0), tor=52.0, hl=(.12, .22, .82))
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, add(p2, sp=(-4, 0)), "lin"), (4, mix(p2, CR, .5), "io"), (5, mix(p2, CR, .9), "io"), (6, CR, "io")]
    s1 = D(CR, pel=(-.03, 0, .48), pr=(36, 22, 0), ch=(16, 16, 0), hd=(-44, -36, 0), c=(.10, -.42, .10), sp=(-10, -78), kr=(1, -.8, -.3), hl=(.34, .14, .86)); s2 = D(s1, pel=(.04, 0, .455), pr=(18, 28, 0), ch=(4, 20, 0), hd=(-18, -42, 0), c=(.34, -.38, .02), sp=(-14, -44))
    s3 = D(s2, pel=(.09, 0, .445), pr=(-2, 30, 0), ch=(-12, 22, 0), hd=(14, -46, 0), fl=(.40, .19, .10), c=(.54, -.16, .02), sp=(-15, -4), hl=(.02, .30, .78), el=(-.6, .8, 0)); s4 = D(s3, pel=(.10, 0, .445), pr=(-12, 28, 0), ch=(-18, 20, 0), hd=(28, -42, 0), c=(.52, -.02, .03), sp=(-13, 24))
    M["crouch_kick"] = [(0, CR), (1, mix(CR, s1, .6), "io"), (2, s1, "out"), (3, s2, "in"), (4, s3, "lin"), (5, s4, "out"), (6, add(s4, sp=(0, 5)), "lin"), (8, D(mix(s4, CR, .5), sp=(16, 10)), "io"), (10, mix(s4, CR, .92), "io"), (11, CR, "io")]
    # GANCHO "Lua nova": sai de baixo e a lâmina de cima sobe rasgando na frente do rosto
    g1 = D(CR, pel=(-.02, 0, .50), pr=(24, 24, 0), ch=(12, 18, 0), hd=(-30, -34, 0), c=(.22, -.32, .10), sp=(-34, -8)); g2 = D(CR, pel=(.07, 0, .66), pr=(8, 14, 0), ch=(0, 10, 0), hd=(-6, -20, 0), c=(.46, -.22, .20), sp=(4, 0))
    g3 = D(G, pel=(.14, 0, .90), pr=(-2, -2, 0), ch=(-10, -4, 0), hd=(12, -2, 0), fl=(.42, .15, .105), fr=(-.20, -.19, .19), ftr=(16, 50, 0), tor=48.0, c=(.52, -.14, .52), sp=(44, 0), er=(.1, -.8, -.6), hl=(.02, .26, 1.04)); g4 = D(g3, pel=(.16, 0, .955), pr=(-6, -8, 0), ch=(-12, -10, 0), hd=(16, 8, 0), ftr=(12, 62, 0), tor=56.0, c=(.34, -.14, .84), sp=(82, 2)); g5 = add(g4, c=(-.03, 0, .01), sp=(10, 0))
    M["gancho"] = [(0, mix(CR, g1, .5)), (1, g1, "out"), (2, g2, "in"), (3, g3, "lin"), (4, g4, "out"), (5, g5, "lin"), (6, D(mix(g5, G, .35), sp=(90, 2)), "io"), (7, mix(g5, G, .7), "io"), (8, mix(g5, G, .92), "io"), (9, G, "io")]
    # NO AR: pé em diagonal; e a lâmina cortando para baixo
    m1 = D(TUCK, pr=(6, 8, 0), ch=(4, 10, 0), hd=(-6, -18, 0), fr=(.24, -.19, .76), ftr=(4, 0, 0), kr=(.8, -.2, .9), c=(.26, -.26, .36), sp=(84, 4)); mx = h.kick(D(m1, pel=(.03, 0, 1.08), pr=(-2, -10, 0), ch=(0, 2, 0), hd=(2, 4, 0), ftr=(0, -28, 0), kr=(0, -.1, 1), fl=(.12, .16, .70), kl=(1, .2, .9), c=(.08, -.36, .40), sp=(108, 6)), "r", 1, -.55, 1.06, lat=-.18)
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mx, "out"), (4, add(mx, pr=(0, 1, 0)), "lin"), (6, add(mx, pr=(0, 2, 0)), "lin"), (7, add(mx, pr=(0, 2, 0)), "lin")]
    n1 = D(TUCK, pr=(22, 2, 0), ch=(12, 0, 0), hd=(-28, -6, 0), c=(.10, -.30, .68), sp=(104, 6), er=(-.4, -.8, .3)); nx = D(TUCK, pel=(.02, 0, 1.08), pr=(-4, 24, 0), ch=(-12, 18, 0), hd=(12, -32, 0), c=(.52, -.12, .26), sp=(-40, 0), er=(-.2, -.9, 0), hl=(.0, .28, 1.22), el=(-.6, .8, 0))
    M["jump_punch"] = [(0, TUCK), (1, n1, "out"), (2, D(mix(n1, nx, .55), c=(.44, -.20, .56), sp=(34, 2)), "in"), (3, nx, "out3"), (6, add(nx, pr=(0, 1, 0)), "lin"), (9, add(nx, pr=(0, 2, 0)), "lin")]
    # corridas curtas: corpo baixo, o arco inclinado para onde ele vai
    d1 = D(G, pel=(.10, 0, .80), pr=(10, 26, 0), ch=(4, 14, 0), hd=(-8, -32, 0), fl=(.50, .15, .16), ftl=(-6, -6, 0), fr=(-.42, -.19, .20), ftr=(16, 60, 0), tor=54.0, c=(.46, -.19, .26), sp=(48, 2), hl=(-.02, .24, 1.02), el=(-.7, .7, 0)); d2 = D(d1, pel=(.12, 0, .81), fl=(.30, .15, .12), fr=(-.12, -.19, .26), ftr=(10, 40, 0), tor=10.0, kr=(1, -.3, .4))
    M["dash_fwd"] = [(0, mix(G, d1, .7)), (1, d1, "out"), (2, d2, "lin"), (3, mix(d2, G, .5), "io")]
    b1 = D(G, pel=(-.12, 0, .82), pr=(12, -8, 0), ch=(8, 0, 0), hd=(-12, 4, 0), fl=(.26, .15, .20), ftl=(-6, 12, 0), fr=(-.40, -.19, .12), ftr=(24, 10, 0), tor=10.0, c=(.50, -.18, .26), sp=(86, 0)); b2 = D(b1, pel=(-.08, 0, .84), fl=(.12, .15, .16), fr=(-.34, -.19, .15))
    M["dash_back"] = [(0, mix(G, b1, .7)), (1, b1, "out"), (2, b2, "lin"), (3, mix(b2, G, .5), "io")]
    # queda: o arco deita do lado de cá, com as pontas para cima
    Q = []; n = len(M["knockdown"])
    for i, (q, P, *e) in enumerate(M["knockdown"]): w = min(1, q / 9); y = P["pel"][2]; Q.append((q, D(P, sp=(78 - 76 * w, -14 * w), c=(.46 - .69 * w, -.17 - .29 * w, .24 * (1 - w) + (.055 - y) * w)), *e))
    M["knockdown"] = Q; LY = Q[-1][1]; Q = []
    for i, (q, P, *e) in enumerate(M["getup"]): Q.append((q, D(P, sp=[LY["sp"], (4, -14), (28, -6), (56, 0), G["sp"]][i], c=[LY["c"], (-.14, -.42, .04), (.32, -.32, .02), (.40, -.24, .22), G["c"]][i]), *e))
    M["getup"] = Q
    # ESPECIAL "Flecha de Ontem": abre a base, puxa a corda (que o jogo desenha entre as lâminas e a mão) até o queixo e solta no quadro 8
    t1 = D(G, pel=(-.03, 0, .84), pr=(6, 2, 0), ch=(2, 0, 0), hd=(-8, -3, 0), fl=(.40, .16, .105), fr=(-.33, -.19, .135), c=(.60, -.13, .46), sp=(90, 0), er=(-.1, -.8, -.5), hl=(.42, -.04, 1.30), el=(-.2, .8, -.2))
    t2 = D(t1, pel=(-.05, 0, .83), pr=(8, -2, 0), ch=(4, -4, 0), hd=(-12, 5, 0), c=(.60, -.13, .47), hl=(.12, .02, 1.34), el=(-.8, .6, .1)); t3 = add(t2, pel=(-.006, 0, -.004), hl=(-.02, 0, .002)); t4 = D(t3, pel=(-.03, 0, .835), c=(.62, -.13, .48), sp=(80, 0), hl=(-.10, .14, 1.36), el=(-.8, .6, .2)); t5 = add(t4, sp=(-6, 0), hl=(-.03, .04, -.02))
    M["special"] = [(0, G), (2, t1, "io"), (4, mix(t1, t2, .55), "io"), (5, t2, "out"), (7, t3, "lin"), (8, t4, "out3"), (10, t5, "lin"), (13, mix(t5, G, .6), "io"), (15, G, "io")]
    # ESPECIAL "Eco": gira o arco na frente do peito e abre os braços; o que ele acabou de fazer sai dele e se repete
    e1 = D(G, pel=(-.03, 0, .82), pr=(16, 12, 0), ch=(10, 14, 0), hd=(-22, -22, 0), c=(.34, -.20, .30), sp=(120, 4), hl=(.24, .02, 1.16)); e2 = D(e1, pel=(-.05, 0, .81), c=(.32, -.21, .29), sp=(134, 4))
    e3 = D(G, pel=(.04, 0, .87), pr=(0, -4, 0), ch=(-8, -8, 0), hd=(8, 8, 0), c=(.56, -.20, .30), sp=(46, 0), hl=(-.16, .36, 1.10), el=(-.6, .8, -.2)); e4 = add(e3, pel=(.006, 0, .002), sp=(-6, 0))
    M["ilvar_eco"] = [(0, G), (1, mix(G, e1, .6), "io"), (2, e1, "out"), (4, e2, "lin"), (5, mix(e2, e3, .55), "in"), (6, e3, "out3"), (8, e4, "lin"), (10, mix(e4, G, .6), "io"), (12, G, "io")]
    # ENTRADA: ajoelhado lendo uma pegada no chão; levanta o olhar e sobe para a guarda. VITÓRIA: baixa o arco e olha o céu
    i0 = D(CR, pel=(-.06, 0, .44), pr=(12, 34, 0), ch=(4, 22, 0), hd=(-10, -14, 0), hl=(.40, .08, .10), el=(.2, .8, .3), c=(.12, -.40, .22), sp=(34, -14)); i1 = D(i0, hd=(-10, -10, 0), pel=(-.06, 0, .435), hl=(.44, .06, .10)); i2 = D(i0, pr=(12, 26, 0), ch=(4, 14, 0), hd=(-12, -40, 0), hl=(.38, .10, .22))
    i3 = D(mix(i2, G, .6), sp=(100, -4), c=(.36, -.28, .34)); M["intro"] = [(0, i0), (5, i1, "io"), (9, i0, "io"), (11, i2, "io"), (13, add(i2, pel=(0, 0, .008)), "lin"), (16, i3, "io"), (18, add(G, pel=(0, 0, -.02), sp=(-8, 0)), "out"), (20, G, "io")]
    v0 = D(G, pel=(0, 0, .93), pr=(16, 0, 0), ch=(4, -2, 0), hd=(-12, 0, 0), fl=(.16, .15, .10), ftl=(-10, 0, 0), tol=0.0, fr=(-.13, -.17, .10), ftr=(26, 0, 0), tor=0.0, c=(-.02, -.37, .06), sp=(97, -4), er=(-.4, -.8, -.4), hl=(.02, .28, .90), el=(-.6, .8, 0)); v1 = D(v0, ch=(4, -5, 0), hd=(-14, 16, 0))
    M["victory"] = [(0, G), (4, mix(G, v0, .7), "io"), (7, v0, "io"), (11, v1, "io"), (15, add(v1, pel=(0, 0, -.010), hd=(0, 2, 0)), "io"), (19, add(v1, pel=(0, 0, .003)), "io"), (22, v1, "io")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .24, .08, 22.0, 5), "walk_back": andar(G, True, .24, .075, 24.0)}
PROPS = {"special": {"evento": {"lancar": 8}}, "ilvar_eco": {"evento": {"eco": 6}}}
