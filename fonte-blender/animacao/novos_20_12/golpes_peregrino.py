"""O PEREGRINO IMÓVEL. A guarda dele É o meio de um passo: pé da frente no ar, cajado fincado, braço de lá para trás.
Ele nunca passa de uma pose para a outra: segura a preparação parada e, no quadro seguinte, o golpe já aconteceu. Por isso quase tudo aqui é "lin" com a pose repetida.
r = lado perto da câmera (a mão do cajado), l = o outro. "c" = ponto da haste contado da bacia, "sp" = para onde a ampulheta aponta (graus: para cima, para o lado de longe),
"sr"/"sl" = onde cada mão segura. Quem acha os punhos é o remodelagem/lanca_poses.py."""
from posekit import add, mix
from golpes_comum import comuns, D

K = 1.06
G = {"pel": (0.0, 0.0, 0.915), "pr": (8, 5, 0), "ch": (4, 4, 0), "hd": (-6, -6, 0),
     "fr": (-0.10, -0.13, 0.110), "ftr": (24, 8, 0), "kr": (1.0, -0.35, 0.0), "tor": 6.0,
     "fl": (0.37, 0.13, 0.285), "ftl": (-6, -20, 0), "kl": (1.0, 0.2, 0.4), "tol": 0.0,
     "hr": (0.50, -0.28, 1.12), "er": (-0.4, -0.8, -0.5), "hl": (-0.12, 0.27, 0.98), "el": (-0.8, 0.5, -0.3),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": .8, "claw": 0.1, "fistl": .55, "fistr": 1.0, "clawl": 0.2, "clawr": 0.0,
     "c": (0.53, -0.24, 0.15), "sp": (87, 0), "sr": 0.04, "sl": -0.30, "two": 0.0, "rl": 0.0}
PISA = D(G, pel=(.02, 0, .895), fl=(.30, .14, .105), ftl=(-6, 0, 0), kl=(1, .25, .1), fr=(-.22, -.15, .13), ftr=(22, 26, 0), tor=26.0)      # o passo completo: só aparece quando ele bate
CR = D(G, pel=(-0.04, 0, 0.55), pr=(8, 18, 0), ch=(6, 14, 0), hd=(-8, -26, 0), fl=(0.31, 0.16, 0.10), ftl=(-6, 0, 0), kl=(1, .3, .45), fr=(-0.32, -0.20, 0.145), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0,
       hr=(0.40, -0.34, 0.86), hl=(0.10, 0.28, 0.74), c=(.50, -.26, .515), sp=(87, 0), sr=-.20)
TUCK = D(G, pel=(0, 0, 1.08), pr=(12, 16, 0), ch=(6, 12, 0), hd=(-10, -26, 0), fl=(0.26, 0.16, 0.70), ftl=(-6, 24, 0), kl=(1, .2, .7), fr=(-0.14, -0.19, 0.56), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0,
         hr=(0.22, -0.38, 1.26), hl=(0.30, 0.22, 1.24), c=(.30, -.26, .13), sp=(50, 2), sr=0.0)
DUAS = dict(two=1.0, fistl=1.0, clawl=0.0)


def para(*L):
    """[(quadro, pose)]: cada pose fica parada até um quadro antes da seguinte"""
    R = []
    for i, (q, P) in enumerate(L):
        R.append((q, P, "lin") if i else (q, P))
        if i + 1 < len(L) and L[i + 1][0] - q > 1: R.append((L[i + 1][0] - 1, P, "lin"))
    return R


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=1.1)
    # GUARDA: parado de verdade. Uma vez por volta o pé tenta terminar o passo, e volta
    t = add(G, pel=(.006, 0, -.006), pr=(0, 1, 0), fl=(.004, 0, -.055), ftl=(0, 8, 0), c=(-.006, 0, .006)); M["idle"] = para((0, G), (11, t), (13, add(G, fl=(0, 0, -.015))), (14, G), (16, G))
    # ANDAR: duas poses de passo, uma de cada pé; o jogo é que o leva de um lugar para o outro (esp_peregrino.gd)
    A2 = D(G, pel=(.02, 0, .91), pr=(-2, 5, 0), ch=(-4, 4, 0), hd=(2, -6, 0), fl=(-.04, .13, .105), ftl=(-6, 0, 0), kl=(1, .3, 0), fr=(.34, -.14, .27), ftr=(4, -16, 0), kr=(1, -.2, .4), tor=0.0, hl=(.24, .20, 1.10), el=(-.2, .7, -.7), c=(.50, -.27, .155))
    M["walk_fwd"] = para((0, G), (4, A2), (8, G)); M["walk_back"] = para((0, A2), (4, G), (8, A2))
    M["crouch"] = para((0, CR), (12, CR)); M["crouch_down"] = [(0, mix(G, CR, .5)), (1, CR, "lin"), (2, CR, "lin")]
    # apanhar: a haste fica na mão e tomba para trás, ou se apoia no chão
    for nome, sp, c in (("hit_high", (80, 0), (.42, -.24, .20)), ("hit_low", (96, 2), (.60, -.24, .20))):
        u = [0, .7, 1, .7, .35, .1]; n = len(M[nome]) - 1; M[nome] = [(q, P if i in (0, n) else D(P, two=0.0, sp=tuple(x + (y - x) * u[min(i, 5)] for x, y in zip(G["sp"], sp)), c=tuple(x + (y - x) * u[min(i, 5)] for x, y in zip(G["c"], c)), fl=tuple(x + (y - x) * u[min(i, 5)] for x, y in zip(G["fl"], (.24, .15, .105)))), *e) for i, (q, P, *e) in enumerate(M[nome])]
    ch = D(CR, pel=(-.09, 0, .53), pr=(12, 4, 0), ch=(6, -6, 0), hd=(-8, -10, 0), c=(.46, -.26, .52), sp=(88, 0)); M["crouch_hit"] = [(0, CR), (1, ch, "out"), (3, ch, "lin"), (5, mix(ch, CR, .8), "io"), (6, CR, "io")]
    # DEFESA: o cajado em pé na frente, as duas mãos nele, e o chapéu abaixado
    bk = D(PISA, pel=(-.05, 0, .875), pr=(10, 8, 0), ch=(6, 10, 0), hd=(-10, 8, 0), c=(.46, -.10, .16), sp=(86, 0), sr=.10, sl=.34, er=(-.1, -.7, -.7), el=(.1, .7, -.7), **DUAS); M["block"] = [(0, mix(G, bk, .6), "lin"), (1, bk, "lin"), (2, bk, "lin")]
    cb = D(CR, pel=(-.06, 0, .54), hd=(-10, -10, 0), c=(.50, -.10, .50), sp=(88, 0), sr=-.16, sl=.08, er=(-.1, -.7, -.7), el=(.1, .7, -.7), **DUAS); M["crouch_block"] = [(0, mix(CR, cb, .6), "lin"), (1, cb, "lin"), (2, cb, "lin")]
    # SOCO FRACO "Já Chegou": a ampulheta aparece na cara do rival, sem ter saído do lugar
    j0 = D(G, pel=(-.02, 0, .905), pr=(18, 2, 0), ch=(12, 2, 0), hd=(-24, -4, 0), c=(-.02, -.28, .30), sp=(40, 2), sr=.10); j1 = D(PISA, pel=(.09, 0, .875), pr=(-6, 8, 0), ch=(-12, 8, 0), hd=(14, -12, 0), fl=(.42, .14, .105), c=(.26, -.14, .42), sp=(12, 2), sr=.24, er=(-.1, -.9, -.4))
    M["jab"] = para((0, G), (1, j0), (2, j1), (4, D(mix(j1, G, .6), sp=(50, 2))), (6, G))
    # DIRETO "Hora Que Cai": ergue o cajado com as duas mãos e a ampulheta já está embaixo
    c1 = D(PISA, pel=(-.03, 0, .90), pr=(22, -4, 0), ch=(14, -8, 0), hd=(-28, 6, 0), c=(-.02, -.20, .66), sp=(118, 4), sr=-.10, sl=.16, er=(-.2, -.8, .4), el=(.3, .8, .3), **DUAS)
    c3 = D(PISA, pel=(.20, 0, .80), pr=(-10, 22, 0), ch=(-14, 16, 0), hd=(18, -32, 0), fl=(.58, .15, .105), kl=(1, .25, .3), fr=(-.34, -.18, .17), ftr=(14, 50, 0), tor=50.0, c=(.44, -.12, .38), sp=(-8, 0), sr=-.10, sl=.18, er=(-.1, -.8, -.4), el=(.1, .8, -.3), **DUAS); c4 = D(c3, pel=(.215, 0, .785), sp=(-20, 0), c=(.44, -.12, .33))
    M["cross"] = para((0, G), (1, D(mix(G, c1, .6), two=0.0, sp=(104, 0))), (2, c1), (5, c3), (6, c4), (9, D(mix(c4, G, .5), two=0.0, sp=(36, 0), c=(.40, -.20, .26))), (11, D(PISA, c=(.51, -.24, .17))), (13, G))
    # CHUTE FRACO "O Pé Que Faltava": o pé que já estava no ar chega
    k2 = h.kick(D(G, pel=(.04, 0, .925), pr=(4, -14, 0), ch=(4, 0, 0), hd=(-6, 12, 0), ftl=(0, -30, 0), kl=(.2, .2, 1), c=(.30, -.26, .14), sp=(92, 0)), "l", 1, .04, 1.02, lat=.10); k1 = D(G, pel=(-.03, 0, .915), pr=(6, -4, 0), fl=(.24, .14, .46), ftl=(-4, 14, 0), kl=(1, .2, .7))
    M["kick_front"] = para((0, G), (1, k1), (3, k2), (6, D(k1, fl=(.34, .14, .38), ftl=(-4, -6, 0))), (8, G), (9, G))
    # CHUTE FORTE "Meio-dia": gira apoiado no cajado e a perna de trás já está lá em cima
    q1 = D(PISA, pel=(.04, 0, .87), pr=(16, 12, 0), ch=(8, 8, 0), hd=(-16, -18, 0), c=(.44, -.20, .19), sp=(80, 0), sr=.06); q3 = D(q1, pel=(.14, 0, .91), pr=(4, 0, 0), ch=(0, 0, 0), hd=(0, 0, 0), fl=(.36, .15, .105), ftl=(-22, 16, 0), tol=16.0, fr=(.08, -.34, .60), ftr=(4, 44, 0), tor=0.0, kr=(1, -.4, .6), c=(.30, -.32, .14), sp=(74, 0))
    q5 = h.kick(D(q3, pel=(.19, 0, .955), pr=(-6, -24, 0), ch=(-2, -8, 0), hd=(8, 20, 0), ftr=(-4, 4, 0), kr=(.3, -.3, 1), c=(.20, -.42, .10), sp=(66, -4), er=(-.3, -.9, -.3)), "r", 1, .42, 1.04, lat=-.14); q7 = D(q3, pel=(.14, 0, .90), fr=(.36, -.24, .40), ftr=(0, 16, 0), kr=(1, -.3, .6), c=(.32, -.36, .15), sp=(74, 0))
    M["kick_round"] = para((0, G), (1, q1), (4, q3), (5, q5), (9, q7), (11, D(PISA, c=(.51, -.24, .17))), (13, G))
    # AGACHADO: cutucada com o pé do cajado; e a varrida, que já está do outro lado
    p1 = D(CR, pel=(-.06, 0, .54), pr=(16, 14, 0), ch=(10, 12, 0), hd=(-20, -22, 0), c=(.10, -.28, .28), sp=(24, 4), sr=.10); p2 = D(CR, pel=(.03, 0, .53), pr=(-4, 24, 0), ch=(-12, 16, 0), hd=(14, -34, 0), fl=(.38, .17, .10), fr=(-.33, -.20, .17), ftr=(18, 54, 0), tor=52.0, c=(.32, -.14, .24), sp=(-10, 2), sr=.22, er=(-.1, -.9, -.2))
    M["crouch_punch"] = para((0, CR), (1, p1), (2, p2), (4, D(mix(p2, CR, .6), sp=(46, 2), c=(.36, -.22, .34))), (6, CR))
    s1 = D(CR, pel=(-.03, 0, .51), pr=(30, 20, 0), ch=(14, 14, 0), hd=(-36, -30, 0), c=(-.06, -.34, .34), sp=(140, -14), sr=.02, er=(-.5, -.8, 0)); s3 = D(CR, pel=(.08, 0, .475), pr=(-6, 28, 0), ch=(-14, 20, 0), hd=(20, -42, 0), fl=(.40, .19, .10), c=(.50, -.10, .02), sp=(-14, 6), sr=-.24, sl=.04, er=(0, -.9, 0), el=(.1, .8, 0), **DUAS)
    M["crouch_kick"] = para((0, CR), (1, s1), (4, s3), (7, D(mix(s3, CR, .5), two=0.0, sp=(40, 2), c=(.40, -.24, .30))), (9, CR), (11, CR))
    # GANCHO "Virada": a ampulheta sobe de baixo
    g1 = D(CR, pel=(-.02, 0, .53), pr=(24, 20, 0), ch=(12, 14, 0), hd=(-30, -30, 0), c=(.08, -.30, .18), sp=(-28, -4), sr=-.08, sl=.20, er=(-.5, -.8, .1), el=(0, .8, -.3), **DUAS); g4 = D(PISA, pel=(.15, 0, .965), pr=(-8, -6, 0), ch=(-14, -8, 0), hd=(18, 8, 0), fl=(.42, .15, .105), fr=(-.20, -.18, .19), ftr=(14, 58, 0), tor=54.0, c=(.34, -.10, .40), sp=(58, 0), sr=-.14, sl=.14, er=(.1, -.8, -.6), el=(.2, .8, -.5), **DUAS)
    M["gancho"] = para((0, g1), (3, D(g4, sp=(38, 0), pel=(.13, 0, .92), c=(.40, -.12, .32))), (4, g4), (7, D(mix(g4, G, .5), two=0.0, sp=(76, 0))), (9, G), (10, G))
    # NO AR: o pé do passo desce; e o cajado de cima para baixo
    m1 = D(TUCK, fr=(.24, -.19, .76), ftr=(4, 0, 0), kr=(.8, -.2, .9), c=(.26, -.28, .18), sp=(52, 0)); mx = h.kick(D(m1, pel=(.03, 0, 1.08), pr=(-2, -10, 0), ch=(0, 2, 0), hd=(2, 4, 0), ftr=(0, -28, 0), kr=(0, -.1, 1), fl=(.12, .16, .70), kl=(1, .2, .9), c=(.20, -.36, .20), sp=(50, -4)), "r", 1, -.55, 1.06, lat=-.18); M["jump_kick"] = para((0, TUCK), (1, m1), (2, mx), (7, mx))
    n1 = D(TUCK, pr=(18, 2, 0), ch=(12, 0, 0), hd=(-26, -6, 0), c=(-.04, -.22, .62), sp=(112, 2), sr=-.10, sl=.16, er=(-.3, -.8, .4), el=(.3, .8, .2), **DUAS); nx = D(TUCK, pel=(.02, 0, 1.08), pr=(-4, 26, 0), ch=(-10, 18, 0), hd=(12, -34, 0), c=(.42, -.12, .16), sp=(-36, 0), sr=-.10, sl=.16, er=(-.1, -.9, 0), el=(.1, .8, -.1), **DUAS); M["jump_punch"] = para((0, TUCK), (1, n1), (3, nx), (9, nx))
    # ARRANQUE: o jogo o esconde no meio; só se vê a pose de saída e a de chegada
    d1 = D(G, pel=(.06, 0, .90), pr=(8, 12, 0), ch=(4, 8, 0), hd=(-8, -16, 0), fl=(.44, .13, .25), fr=(-.26, -.14, .14), ftr=(18, 34, 0), tor=34.0, c=(.44, -.24, .165)); M["dash_fwd"] = para((0, d1), (2, G), (3, G)); b1 = D(A2, pel=(-.06, 0, .905), pr=(4, -6, 0), c=(.44, -.27, .16)); M["dash_back"] = para((0, b1), (2, G), (3, G))
    # queda: a haste deita do lado de cá
    Q = []
    for i, (q, P, *e) in enumerate(M["knockdown"]): w = min(1, q / 9); y = P["pel"][2]; Q.append((q, D(P, two=0.0, sp=(86 - 84 * w, 0 - 10 * w), c=(.36 - .34 * w, -.24 - .20 * w, .20 * (1 - w) + (.080 - y) * w), sr=.04 - .24 * w), *e))
    M["knockdown"] = Q; LY = Q[-1][1]; Q = []
    for i, (q, P, *e) in enumerate(M["getup"]): Q.append((q, D(P, two=0.0, sp=[LY["sp"], (20, -6), (76, 0), (86, 0), G["sp"]][i], c=[LY["c"], (.12, -.40, .16), (.42, -.28, .66), (.42, -.26, .48), G["c"]][i], sr=[-.20, -.20, -.36, -.18, .04][i]), *e))
    M["getup"] = Q
    # ESPECIAL "Passo Adiante", a ida: ergue o cajado e vira a ampulheta de cabeça para baixo. No quadro 5 ele já não está ali
    v1 = D(G, pel=(0, 0, .915), pr=(12, 0, 0), ch=(8, 0, 0), hd=(-16, 0, 0), c=(.40, -.26, .34), sp=(86, 0), sr=.0, er=(-.1, -.9, -.3)); v2 = D(v1, c=(.40, -.28, .36), sp=(-4, 0)); v3 = D(v1, c=(.40, -.28, .40), sp=(-86, 0)); M["special"] = para((0, G), (1, v1), (2, v2), (3, v3), (9, v3))
    # a chegada: do outro lado do passo, com a ampulheta já no rival (o jogo o mostra a partir daqui)
    e1 = D(PISA, pel=(.12, 0, .86), pr=(-14, 12, 0), ch=(-16, 10, 0), hd=(26, -18, 0), fl=(.50, .15, .105), kl=(1, .25, .2), fr=(-.32, -.17, .16), ftr=(14, 48, 0), tor=48.0, c=(.38, -.12, .40), sp=(8, 0), sr=-.06, sl=.20, er=(-.1, -.8, -.4), el=(.1, .8, -.3), **DUAS); M["peregrino_chega"] = para((0, e1), (5, D(mix(e1, G, .5), two=0.0, sp=(52, 0), c=(.40, -.20, .26))), (7, D(PISA, c=(.51, -.24, .17))), (9, G), (10, G))
    # ESPECIAL "Passos Que Faltam": levanta o cajado, finca, e as pegadas saem andando sozinhas. No quadro 5 ele bate no chão
    u1 = D(G, pel=(0, 0, .925), pr=(12, 0, 0), ch=(8, -4, 0), hd=(-18, 2, 0), c=(.38, -.26, .42), sp=(82, 0), sr=-.10, er=(-.1, -.9, -.2)); u2 = D(PISA, pel=(.05, 0, .85), pr=(2, 14, 0), ch=(0, 10, 0), hd=(-2, -20, 0), fl=(.36, .14, .105), c=(.52, -.20, .21), sp=(86, 0), sr=.0, er=(-.1, -.9, -.4)); M["peregrino_passos"] = para((0, G), (1, u1), (5, u2), (11, D(PISA, c=(.51, -.24, .17))), (13, G), (14, G))
    # A VOLTA (passiva): a ampulheta no alto, virada
    w1 = D(PISA, pel=(0, 0, .925), pr=(10, -4, 0), ch=(6, -8, 0), hd=(-14, 10, 0), c=(.24, -.24, .70), sp=(88, 0), sr=-.16, er=(0, -.9, -.1), hl=(.10, .30, 1.02)); w2 = D(w1, sp=(-88, 0), c=(.44, -.26, 1.04), sr=.42); M["peregrino_volta"] = para((0, w1), (2, D(w1, sp=(0, 0), c=(.26, -.28, .74), sr=0.0)), (3, w2), (9, G), (10, G))
    # ENTRADA: estátua de neve no meio do lago; a geada estala e ele olha. VITÓRIA: volta a dar o mesmo passo
    i0 = D(G, hd=(-6, 14, 0)); i1 = D(G, hd=(-6, 14, 0), pel=(0, 0, .912)); M["intro"] = para((0, i0), (8, i1), (9, i0), (12, D(G, hd=(-10, -10, 0))), (20, G)); s_ = D(PISA, pel=(0, 0, .93), pr=(8, 2, 0), hd=(-8, 4, 0), fl=(.14, .14, .105), fr=(-.12, -.15, .11), ftr=(24, 6, 0), tor=6.0, c=(.48, -.26, .135)); M["victory"] = para((0, G), (3, s_), (10, D(s_, hd=(-8, 14, 0))), (16, G), (22, G))
    return M


EXTRA = {}
PROPS = {"special": {"evento": {"some": 5}}, "peregrino_passos": {"evento": {"finca": 5}}}
