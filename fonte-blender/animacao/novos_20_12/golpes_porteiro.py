"""O PORTEIRO CELESTE. Fica em pé como quem guarda uma porta, a chave de pé na frente dele. Todo golpe de braço é da chave: ela pesa na ponta, então ele a põe em movimento e vai atrás.
r = lado perto da câmera, l = o outro. "c" = ponto da haste contado da bacia, "sp" = para onde o palhetão aponta (graus: para cima, para o lado de longe),
"sr"/"sl" = onde cada mão segura, "rl" = giro da chave em volta dela mesma. Quem acha os punhos é o remodelagem/lanca_poses.py. As posições são as de um lutador comum; U() as leva ao tamanho dele."""
from posekit import add, mix
from golpes_comum import comuns, andar, D

T = 1.10; K = 1.165; ONDE = ("pel", "fl", "fr", "hl", "hr", "c")
def U(b, **k): return D(b, **{n: tuple(x * T for x in v) if n in ONDE else v for n, v in k.items()})


G = U({}, **{"pel": (0.0, 0.0, 0.945), "pr": (6, 3, 0), "ch": (5, 3, 0), "hd": (-9, -4, 0),
     "fr": (-0.15, -0.14, 0.112), "ftr": (24, 8, 0), "kr": (1.0, -0.4, 0.0), "tor": 6.0,
     "fl": (0.17, 0.13, 0.104), "ftl": (-6, 2, 0), "kl": (1.0, 0.25, 0.1), "tol": 0.0,
     "hr": (0.42, -0.22, 1.06), "er": (-0.4, -0.8, -0.5), "hl": (0.40, 0.02, 1.26), "el": (0.0, 0.8, -0.6),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0,
     "c": (0.46, -0.22, 0.40), "sp": (83, 0), "sr": -0.33, "sl": -0.06, "two": 1.0, "rl": 0.0})
CR = U(G, pel=(-0.04, 0, 0.57), pr=(8, 16, 0), ch=(6, 12, 0), hd=(-10, -24, 0), fl=(0.31, 0.16, 0.10), kl=(1, .3, .45), fr=(-0.32, -0.20, 0.145), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0, c=(.50, -.22, .46), sp=(80, 0))
TUCK = U(G, pel=(0, 0, 1.09), pr=(12, 14, 0), ch=(6, 12, 0), hd=(-10, -24, 0), fl=(0.24, 0.16, 0.68), ftl=(-6, 30, 0), kl=(1, .2, .7), fr=(-0.14, -0.19, 0.58), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0, c=(.38, -.20, .36), sp=(62, 2))
SO = dict(two=0.0, fistl=.4, clawl=.3)      # a chave numa mão só


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=1.0); P = U
    a = add(G, pel=(.002, 0, -.014), ch=(0, 1.5, 0), hd=(0, -2, 0), c=(0, 0, -.006)); b = add(G, pel=(-.002, 0, .003), ch=(0, -1, 0), hd=(0, 1.5, 0), c=(0, 0, .006)); M["idle"] = [(0, G), (6, a, "io"), (11, G, "io"), (16, b, "io"), (22, G, "io")]
    # APANHAR: a chave sai do prumo
    for nome, sp, c in (("hit_high", (104, 0), (.30, -.22, .46)), ("hit_low", (58, 2), (.44, -.20, .40)), ("crouch_hit", (96, 0), (.34, -.22, .44))):
        base = CR if nome == "crouch_hit" else G; u = [0, .7, 1, .7, .35, .1, 0]; c = tuple(x * T for x in c); M[nome] = [(q, D(p_, sp=tuple(x + (y - x) * u[min(i, 6)] for x, y in zip(base["sp"], sp)), c=tuple(x + (y - x) * u[min(i, 6)] for x, y in zip(base["c"], c))), *e) for i, (q, p_, *e) in enumerate(M.get(nome) or [(0, CR), (1, CR, "out"), (3, CR, "lin"), (5, CR, "io"), (6, CR, "io")])]
    ch = P(CR, pel=(-.09, 0, .55), pr=(12, 4, 0), ch=(6, -6, 0), hd=(-8, -10, 0), c=(.34, -.22, .44), sp=(98, 0)); M["crouch_hit"] = [(0, CR), (1, ch, "out"), (3, add(ch, pel=(-.01, 0, 0)), "lin"), (5, mix(ch, CR, .8), "io"), (6, CR, "io")]
    # DEFESA: a chave atravessada na frente dele, como tranca de porta
    bk = P(G, pel=(-.05, 0, .895), pr=(8, 8, 0), ch=(6, 10, 0), hd=(-10, -10, 0), c=(.40, -.12, .34), sp=(64, 2), sr=-.30, sl=.16, er=(-.1, -.8, -.6), el=(.1, .8, -.6)); M["block"] = [(0, mix(G, bk, .55), "out"), (1, mix(G, bk, .92), "out"), (2, bk, "io")]
    cb = P(CR, pel=(-.06, 0, .56), c=(.42, -.12, .36), sp=(62, 2), sr=-.30, sl=.16, er=(-.1, -.8, -.6), el=(.1, .8, -.6)); M["crouch_block"] = [(0, mix(CR, cb, .55), "out"), (1, mix(CR, cb, .92), "out"), (2, cb, "io")]
    # SOCO FRACO "Trinco": a ponta da chave estala na frente, curta
    j0 = P(G, pel=(-.015, 0, .91), pr=(12, 2, 0), ch=(10, 2, 0), hd=(-20, -4, 0), c=(.24, -.20, .42), sp=(66, 2)); j1 = P(G, pel=(.05, 0, .895), pr=(-6, 7, 0), ch=(-10, 7, 0), hd=(12, -12, 0), fl=(.33, .14, .104), c=(.50, -.13, .42), sp=(22, 1), sr=-.33, sl=-.08, er=(-.1, -.9, -.4), el=(.1, .8, -.5))
    M["jab"] = [(0, G), (1, j0, "out"), (2, j1, "out3"), (3, add(j1, pel=(.012, 0, -.003), sp=(-3, 0)), "lin"), (4, mix(j1, G, .5), "io"), (6, mix(j1, G, .92), "io"), (7, G, "io")]
    # DIRETO "Porta Batida": a chave sobe por trás do ombro e desce inteira
    c1 = P(G, pel=(-.05, 0, .905), pr=(24, -2, 0), ch=(16, -6, 0), hd=(-32, 6, 0), c=(.12, -.24, .56), sp=(112, 4), sr=-.33, sl=-.08, er=(-.3, -.9, .1), el=(.3, .8, .2)); c2 = P(c1, pel=(-.02, 0, .915), c=(.10, -.20, .70), sp=(134, 6), fl=(.34, .14, .16), ftl=(-8, -10, 0))
    c3 = P(c2, pel=(.10, 0, .87), pr=(4, 10, 0), ch=(0, 6, 0), hd=(-4, -14, 0), fl=(.52, .14, .110), c=(.36, -.16, .76), sp=(64, 2), ftr=(16, 40, 0), fr=(-.28, -.17, .15), tor=38.0)
    c4 = P(c3, pel=(.19, 0, .82), pr=(-10, 18, 0), ch=(-14, 14, 0), hd=(18, -28, 0), fl=(.58, .15, .104), kl=(1, .25, .3), fr=(-.34, -.18, .17), ftr=(14, 50, 0), tor=50.0, c=(.52, -.12, .36), sp=(-4, 0), er=(-.1, -.9, -.4), el=(.1, .8, -.3)); c5 = D(c4, sp=(-16, 0), c=(.52 * T, -.12 * T, .30 * T), pel=(.205 * T, 0, .81 * T))
    M["cross"] = [(0, G), (2, c1, "out"), (4, c2, "io"), (5, c3, "in"), (6, c4, "lin"), (7, c5, "out"), (9, add(c5, pel=(.004, 0, -.006), sp=(-2, 0)), "lin"), (11, D(mix(c5, G, .45), sp=(26, 0)), "io"), (13, D(mix(c5, G, .85), sp=(66, 0)), "io"), (15, G, "io")]
    # CHUTE FRACO "Soleira": empurra com a sola, a chave atrás
    k1 = P(G, pel=(-.02, 0, .93), pr=(6, -2, 0), ch=(4, 2, 0), hd=(-8, 0, 0), fl=(.24, .14, .44), ftl=(-4, 18, 0), kl=(1, .2, .7), fr=(-.18, -.16, .12), c=(.34, -.22, .44), sp=(84, 0))
    k2 = h.kick(P(k1, pel=(.04, 0, .94), pr=(4, -16, 0), ch=(4, 0, 0), hd=(-6, 12, 0), ftl=(0, -30, 0), kl=(.2, .2, 1), c=(.24, -.26, .46), sp=(94, 0)), "l", 1, .04, 1.02, lat=.10); k3 = add(k2, pel=(.018, 0, -.004))
    M["kick_front"] = [(0, G), (1, mix(G, k1, .6), "io"), (2, k1, "out"), (3, k2, "out3"), (4, k3, "lin"), (5, P(mix(k3, k1, .6), fl=(.48, .14, .50)), "io"), (6, P(k1, fl=(.34, .14, .30)), "io"), (8, mix(P(k1, fl=(.38, .14, .13)), G, .6), "io"), (10, G, "io")]
    # CHUTE FORTE "Folha da Porta": finca o pé da chave e gira em volta dela
    q1 = P(G, pel=(.03, 0, .88), pr=(16, 10, 0), ch=(8, 8, 0), hd=(-18, -14, 0), c=(.40, -.20, .15), sp=(86, 0), sr=-.04, sl=.24); q2 = P(q1, pel=(.10, 0, .90), pr=(8, 6, 0), fl=(.40, .14, .104), ftl=(-26, 6, 0), fr=(-.18, -.22, .24), ftr=(18, 50, 0), tor=20.0, kr=(.9, -.5, .1), c=(.36, -.24, .13), sp=(84, 0))
    q3 = P(q2, pel=(.15, 0, .95), pr=(2, -2, 0), ch=(0, 0, 0), hd=(-2, 0, 0), ftl=(-20, 20, 0), tol=20.0, fr=(.10, -.32, .62), ftr=(4, 44, 0), tor=0.0, kr=(1, -.4, .6), c=(.28, -.36, .08), sp=(80, -4), **SO, hl=(.36, .24, 1.22))
    q4 = h.kick(P(q3, pel=(.18, 0, .98), pr=(-6, -22, 0), ch=(-2, -6, 0), hd=(8, 18, 0), ftr=(-4, 6, 0), kr=(.3, -.3, 1), c=(.16, -.46, .05), sp=(82, -6), er=(-.3, -.9, -.3), hl=(.28, .28, 1.24)), "r", 1, .24, 1.03, lat=-.22); q5 = h.kick(add(q4, pel=(.015, 0, .006), pr=(0, -4, 0), hd=(0, 3, 0)), "r", 1, .42, 1.03, lat=-.16)
    q6 = add(q5, pel=(.008, 0, -.006), fr=(-.03, .04, -.02)); q7 = P(q3, pel=(.14, 0, .925), pr=(4, 2, 0), fr=(.42, -.22, .44), ftr=(0, 20, 0), kr=(1, -.3, .6), c=(.32, -.36, .11)); q8 = P(mix(q7, G, .5), fr=(.04, -.21, .24), ftr=(14, 34, 0), tor=20.0, two=0.0); q9 = P(mix(q7, G, .85), fr=(-.18, -.17, .15))
    M["kick_round"] = [(0, G), (1, mix(G, q1, .7), "io"), (2, q1, "out"), (3, q2, "io"), (4, q3, "in"), (5, q4, "lin"), (6, q5, "out3"), (7, q6, "lin"), (9, q7, "io"), (11, q8, "io"), (13, q9, "io"), (15, G, "io")]
    # AGACHADO: a ponta na canela; e a chave corre rente ao chão, como quem passa o ferrolho
    p1 = P(CR, pel=(-.06, 0, .56), pr=(14, 14, 0), ch=(10, 12, 0), hd=(-20, -22, 0), c=(.24, -.22, .36), sp=(50, 2)); p2 = P(CR, pel=(.03, 0, .55), pr=(-4, 22, 0), ch=(-10, 14, 0), hd=(12, -30, 0), fl=(.38, .17, .10), fr=(-.33, -.20, .17), ftr=(18, 54, 0), tor=52.0, c=(.50, -.14, .22), sp=(2, 1), er=(-.1, -.9, -.2), el=(.1, .8, -.3))
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, add(p2, pel=(.006, 0, 0), sp=(-3, 0)), "lin"), (4, D(mix(p2, CR, .5), sp=(36, 1)), "io"), (6, mix(p2, CR, .92), "io"), (7, CR, "io")]
    s1 = P(CR, pel=(-.04, 0, .54), pr=(28, 16, 0), ch=(14, 12, 0), hd=(-36, -24, 0), c=(.10, -.30, .36), sp=(132, -10), er=(-.4, -.9, 0), el=(.2, .8, .1)); s2 = P(s1, pel=(.02, 0, .52), pr=(8, 20, 0), ch=(2, 14, 0), hd=(-6, -32, 0), c=(.36, -.22, .30), sp=(34, 2)); s3 = P(CR, pel=(.08, 0, .495), pr=(-6, 26, 0), ch=(-14, 18, 0), hd=(20, -38, 0), fl=(.42, .18, .10), fr=(-.34, -.20, .17), ftr=(16, 54, 0), tor=52.0, c=(.54, -.12, .03), sp=(-15, 4), er=(0, -.9, 0), el=(.1, .8, 0))
    M["crouch_kick"] = [(0, CR), (1, mix(CR, s1, .6), "io"), (3, s1, "out"), (4, s2, "in"), (5, s3, "lin"), (6, add(s3, pel=(.006, 0, 0), sp=(-1, 3)), "out"), (8, add(s3, pel=(.006, 0, 0), sp=(0, 5)), "lin"), (10, D(mix(s3, CR, .5), sp=(34, 2)), "io"), (12, mix(s3, CR, .9), "io"), (13, CR, "io")]
    # GANCHO "Ergue a Ponte": o palhetão sobe do chão
    g1 = P(CR, pel=(-.02, 0, .56), pr=(22, 20, 0), ch=(12, 14, 0), hd=(-28, -28, 0), c=(.26, -.24, .16), sp=(-26, -4), er=(-.5, -.8, .1), el=(0, .8, -.3), rl=180.0); g2 = P(g1, pel=(.08, 0, .70), pr=(6, 12, 0), ch=(0, 8, 0), hd=(-4, -18, 0), c=(.44, -.18, .22), sp=(0, -2))
    g3 = P(G, pel=(.14, 0, .93), pr=(-6, 0, 0), ch=(-12, -2, 0), hd=(16, -2, 0), fl=(.42, .15, .104), fr=(-.20, -.18, .19), ftr=(16, 50, 0), tor=48.0, c=(.46, -.13, .38), sp=(40, 0), er=(0, -.8, -.6), el=(.2, .8, -.5), rl=180.0); g4 = P(g3, pel=(.155, 0, .98), pr=(-8, -6, 0), ch=(-14, -8, 0), hd=(18, 8, 0), ftr=(14, 58, 0), tor=54.0, c=(.38, -.12, .58), sp=(74, 0)); g5 = D(g4, sp=(84, 0))
    M["gancho"] = [(0, mix(CR, g1, .5)), (1, g1, "out"), (2, g2, "in"), (3, g3, "lin"), (4, g4, "out"), (6, g5, "lin"), (8, D(mix(g5, G, .6), rl=90.0), "io"), (10, G, "io")]
    # NO AR
    m1 = P(TUCK, pr=(8, 8, 0), ch=(4, 8, 0), hd=(-8, -16, 0), fr=(.24, -.19, .76), ftr=(4, 0, 0), kr=(.8, -.2, .9), c=(.32, -.26, .42), sp=(76, 0)); mx = h.kick(P(m1, pel=(.03, 0, 1.10), pr=(-2, -10, 0), ch=(0, 2, 0), hd=(2, 4, 0), ftr=(0, -28, 0), kr=(0, -.1, 1), fl=(.12, .16, .70), kl=(1, .2, .9), c=(.24, -.34, .46), sp=(88, -4)), "r", 1, -.55, 1.05, lat=-.18); M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mx, "out"), (4, add(mx, pr=(0, 1, 0)), "lin"), (7, add(mx, pr=(0, 2, 0)), "lin")]
    n1 = P(TUCK, pr=(20, 2, 0), ch=(12, 0, 0), hd=(-28, -6, 0), c=(.08, -.22, .68), sp=(124, 4), er=(-.3, -.8, .4), el=(.3, .8, .2)); nx = P(TUCK, pel=(.02, 0, 1.10), pr=(-6, 24, 0), ch=(-12, 16, 0), hd=(14, -32, 0), c=(.50, -.12, .26), sp=(-28, 0), er=(-.1, -.9, 0), el=(.1, .8, -.1)); M["jump_punch"] = [(0, TUCK), (1, n1, "out"), (2, D(mix(n1, nx, .5), sp=(52, 2)), "in"), (3, nx, "out3"), (6, add(nx, sp=(-2, 0)), "lin"), (9, add(nx, sp=(-3, 0)), "lin")]
    # CORRIDAS CURTAS
    d1 = P(G, pel=(.10, 0, .87), pr=(8, 18, 0), ch=(4, 10, 0), hd=(-10, -24, 0), fl=(.46, .14, .15), ftl=(-6, -6, 0), fr=(-.40, -.17, .20), ftr=(16, 60, 0), tor=54.0, c=(.30, -.24, .40), sp=(100, 0)); d2 = P(d1, pel=(.12, 0, .88), fl=(.28, .14, .12), fr=(-.12, -.17, .26), ftr=(10, 40, 0), tor=10.0, kr=(1, -.3, .4)); M["dash_fwd"] = [(0, mix(G, d1, .7)), (1, d1, "out"), (2, d2, "lin"), (3, mix(d2, G, .5), "io")]
    b1 = P(G, pel=(-.12, 0, .875), pr=(10, -6, 0), ch=(8, 0, 0), hd=(-12, 4, 0), fl=(.24, .14, .20), ftl=(-6, 12, 0), fr=(-.38, -.17, .12), ftr=(24, 10, 0), c=(.46, -.18, .42), sp=(66, 0)); b2 = P(b1, pel=(-.08, 0, .895), fl=(.12, .14, .16), fr=(-.32, -.17, .15)); M["dash_back"] = [(0, mix(G, b1, .7)), (1, b1, "out"), (2, b2, "lin"), (3, mix(b2, G, .5), "io")]
    # QUEDA: a chave deita do lado de cá
    Q = []
    for i, (q, p_, *e) in enumerate(M["knockdown"]): w = min(1, q / 9); y = p_["pel"][2]; Q.append((q, D(p_, sp=(90 - 88 * w, -8 * w), c=(.36 - .30 * w, -.24 - .26 * w, .44 * (1 - w) + (.085 - y) * w), sr=-.33 + .10 * w, hd=(0, 10 + 14 * w, 0) if q >= 4 else p_["hd"], **SO), *e))
    M["knockdown"] = Q; LY = Q[-1][1]; Q = []
    for i, (q, p_, *e) in enumerate(M["getup"]): Q.append((q, D(p_, sp=[LY["sp"], (24, -6), (74, 0), (84, 0), G["sp"]][i], c=[LY["c"], (.16, -.42, .18), (.44, -.30, .72), (.44, -.26, .56), G["c"]][i], sr=[-.23, -.24, -.40, -.36, -.33][i], **({} if i == 4 else SO)), *e))
    Q[0] = (0, LY); M["getup"] = Q
    # ESPECIAL "A Outra Porta": puxa a chave, enfia no arco aberto na frente dele (quadro 6) e dá a volta
    t1 = P(G, pel=(-.05, 0, .90), pr=(20, 0, 0), ch=(14, -2, 0), hd=(-30, 2, 0), c=(.14, -.24, .36), sp=(12, 2), sr=-.33, sl=-.04, er=(-.5, -.9, -.1), el=(.2, .8, -.4)); t2 = D(t1, pel=(-.062 * T, 0, .895 * T)); t3 = P(G, pel=(.17, 0, .85), pr=(-10, 12, 0), ch=(-14, 8, 0), hd=(20, -18, 0), fl=(.52, .15, .104), kl=(1, .25, .2), fr=(-.32, -.17, .16), ftr=(14, 48, 0), tor=48.0, c=(.56, -.12, .42), sp=(4, 0), sr=-.33, sl=-.06, er=(-.1, -.9, -.4), el=(.1, .8, -.4)); t4 = D(t3, rl=95.0, pel=(.18 * T, 0, .845 * T)); t5 = D(t4, rl=180.0)
    M["special"] = [(0, G), (3, t1, "out"), (5, t2, "io"), (6, t3, "out3"), (7, t3, "lin"), (9, t4, "io"), (11, t5, "io"), (14, D(mix(t3, G, .55), sp=(48, 0), rl=180.0), "io"), (16, D(G, rl=180.0), "io"), (17, D(G, rl=180.0), "lin")]
    # ESPECIAL "Ida e Volta": ergue a chave, dá a volta com ela no alto e bate o pé dela no chão (quadro 8): os dois arcos sobem
    u1 = P(G, pel=(0, 0, .925), pr=(10, -2, 0), ch=(6, -6, 0), hd=(-16, 6, 0), c=(.34, -.17, .66), sp=(88, 0), er=(-.1, -.9, -.2), el=(.1, .9, -.2)); u2 = D(u1, rl=100.0); u3 = D(u1, rl=180.0, c=(.34 * T, -.17 * T, .70 * T)); u4 = P(G, pel=(.05, 0, .86), pr=(2, 12, 0), ch=(0, 10, 0), hd=(-4, -20, 0), fl=(.32, .14, .104), c=(.53, -.20, .15), sp=(84, 0), sr=-.06, sl=.20, rl=180.0, er=(-.1, -.9, -.4), el=(.1, .8, -.5)); u5 = add(u4, pel=(0, 0, -.006))
    M["porteiro_arcos"] = [(0, G), (2, u1, "out"), (4, u2, "io"), (6, u3, "io"), (8, u4, "in"), (12, u5, "out"), (15, D(mix(u5, G, .7), rl=180.0), "io"), (17, D(G, rl=180.0), "io")]
    # ENTRADA: enfia a chave no ar, dá a volta e volta à guarda. VITÓRIA: planta a chave e baixa a cabeça, como quem deixa passar
    i0 = P(G, pel=(0, 0, .93), hd=(-9, 8, 0)); i1 = P(G, pel=(.05, 0, .905), pr=(-4, 6, 0), ch=(-6, 6, 0), hd=(6, -10, 0), fl=(.32, .14, .104), c=(.52, -.14, .46), sp=(8, 0)); i2 = D(i1, rl=95.0); i3 = D(i1, rl=180.0); M["intro"] = [(0, i0), (4, i0, "lin"), (8, i1, "out"), (10, i1, "lin"), (13, i2, "io"), (16, i3, "io"), (22, D(G, rl=180.0), "io")]
    v0 = P(G, pel=(0, 0, .93), pr=(6, 0, 0), ch=(4, 0, 0), hd=(-9, 4, 0), fl=(.14, .14, .104), fr=(-.14, -.15, .11), ftr=(24, 4, 0), tor=4.0, c=(.38, -.17, .08), sp=(88, 0), sr=.02, sl=.28); v1 = D(v0, hd=(-10, -26, 0), ch=(4, 8, 0)); M["victory"] = [(0, G), (5, v0, "io"), (9, v0, "lin"), (14, v1, "io"), (18, v1, "lin"), (22, v1, "lin")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .22, .07, 24.0, 1), "walk_back": andar(G, True, .22, .07, 26.0, 1)}
PROPS = {"special": {"evento": {"enfia": 6}}, "porteiro_arcos": {"evento": {"bate": 8}}}
