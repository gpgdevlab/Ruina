"""ZAHRAK, o guardião do poço. Quem vigia um lugar: base alta e quieta, a lâmina curta na frente e o balde pendurado do lado de cá, sempre balançando.
r = lado perto da câmera (a mão da corrente), l = a outra (a da lâmina). "c", "sp" = onde está a lâmina, contado da bacia, e para onde ela aponta (graus: para cima, para o lado de longe).
"bal" = onde está a alça do balde, contado do chão; "cl" = quanto de corrente saiu da mão; "bw" 0 = balde solto; "be"/"bew" = rumo do balde (do fundo para a alça) quando a corrente não decide sozinha."""
import math
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = 1.06
G = {"pel": (0.0, 0.0, 0.895), "pr": (6, 4, 0), "ch": (6, 3, 0), "hd": (-10, -6, 0),
     "fr": (-0.24, -0.17, 0.125), "ftr": (24, 18, 0), "kr": (1.0, -0.45, 0.0), "tor": 16.0,
     "fl": (0.30, 0.15, 0.105), "ftl": (-6, 2, 0), "kl": (1.0, 0.25, 0.1), "tol": 2.0,
     "hr": (0.02, -0.36, 1.06), "er": (-0.6, -0.7, -0.4), "hl": (0.46, 0.14, 1.26), "el": (0.1, 0.8, -0.6),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0,
     "c": (0.44, 0.10, 0.36), "sp": (58, -6), "sr": 0.0, "sl": 0.0, "two": 0.0, "rl": 0.0,
     "bal": (0.0, -0.42, 0.64), "cl": 0.42, "bw": 1.0, "be": (84, 0), "bew": 0.0}
CR = D(G, pel=(-0.04, 0, 0.55), pr=(8, 20, 0), ch=(6, 14, 0), hd=(-10, -28, 0), fl=(0.31, 0.17, 0.10), ftl=(-6, 0, 0), kl=(1, .3, .45), tol=0.0, fr=(-0.32, -0.20, 0.145), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0,
       hr=(0.02, -0.42, 0.80), c=(.42, .10, .30), sp=(56, -6), bal=(-.02, -.48, .44), cl=.42)
TUCK = D(G, pel=(0, 0, 1.08), pr=(14, 18, 0), ch=(6, 14, 0), hd=(-10, -28, 0), fl=(0.24, 0.16, 0.66), ftl=(-6, 30, 0), kl=(1, .2, .7), tol=0.0, fr=(-0.14, -0.19, 0.56), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0,
         hr=(0.04, -0.38, 1.30), c=(.40, .10, .30), sp=(60, -6), bal=(-.10, -.44, .92), cl=.42)


def pende(P, cai=.42, f=-.03, l=-.05):
    """balde pendurado embaixo da mão, sem passar do chão"""
    a, b, c = P["hr"]; return D(P, bal=(a + f, b + l, max(.345, c - cai)))


DEITA = (4, 62)      # balde tombado no chão: do fundo para a boca, virado para o corpo
CAI = [dict(bal=b, be=DEITA, bew=w) for b, w in (((-.02, -.44, .66), 0.), ((.02, -.48, .72), 0.), ((-.06, -.54, .66), .3), ((-.20, -.60, .40), .8), ((-.32, -.62, .13), 1.), ((-.33, -.62, .20), 1.), ((-.34, -.62, .13), 1.), ((-.34, -.62, .13), 1.))]
CORRENTE = {"rola": [(0, dict(bal=(-.34, -.62, .13), cl=.42, bw=1., be=DEITA, bew=1.)), (4, dict(bal=(-.30, -.62, .13)), "io"), (7, dict(bal=(-.10, -.54, .26), bew=.4), "io"), (9, dict(bal=(-.02, -.46, .46), bew=0.), "io"), (10, dict(bal=G["bal"]), "io")]}


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=1.1)
    # GUARDA: quase parado; quem se mexe é o balde, que vai e volta como pêndulo
    a = add(G, pel=(.004, 0, -.022), pr=(0, 2, 0), ch=(0, 2, 0), hd=(0, -3, 0), c=(.004, 0, .008), sp=(-3, 0), hr=(.006, 0, -.022), bal=(.045, 0, -.018)); b = add(G, pel=(-.003, 0, .006), ch=(0, -2, 0), hd=(0, 1, 0), sp=(2, 0), bal=(-.040, 0, .004))
    M["idle"] = [(0, G), (4, a, "io"), (8, add(G, pel=(0, 0, -.006), bal=(0, 0, -.006)), "io"), (12, b, "io"), (16, G, "io")]
    for nome in ("jump", "crouch_down"): M[nome] = [(q, pende(P) if nome == "jump" else P, *e) for q, P, *e in M[nome]]
    # apanhar: a mão recua e o balde fica solto; a lâmina recolhe junto do peito
    for nome, sp, c in (("hit_high", (84, -10), (.24, .14, .30)), ("hit_low", (40, -10), (.34, .12, .24))):
        u = [0, .6, 1, .7, .35, .1]; n = len(M[nome]) - 1
        M[nome] = [(q, P if i in (0, n) else D(P, bw=0.0 if i < n - 1 else .6, sp=tuple(x + (y - x) * u[min(i, 5)] for x, y in zip(G["sp"], sp)), c=tuple(x + (y - x) * u[min(i, 5)] for x, y in zip(G["c"], c))), *e) for i, (q, P, *e) in enumerate(M[nome])]
    ch = D(CR, pel=(-.09, 0, .53), pr=(12, 4, 0), ch=(6, -6, 0), hd=(-8, -10, 0), c=(.28, .14, .28), sp=(74, -10), hr=(-.08, -.42, .80), bw=0.0)
    M["crouch_hit"] = [(0, CR), (1, ch, "out"), (3, add(ch, pel=(-.01, 0, 0), pr=(0, 2, 0)), "lin"), (5, D(mix(ch, CR, .8), bw=.6), "io"), (6, CR, "io")]
    # defesa: o balde sobe e vira escudo na frente do peito; a lâmina fica atrás dele
    bk = D(G, pel=(-.05, 0, .87), pr=(-4, 8, 0), ch=(-10, 8, 0), hd=(8, -12, 0), hr=(.40, -.16, 1.50), er=(.2, -.8, -.6), bal=(.43, -.16, 1.40), cl=.14, c=(.20, .16, .36), sp=(74, -10), el=(-.2, .8, -.6)); M["block"] = [(0, D(mix(G, bk, .55), bal=(.28, -.34, 1.02)), "out"), (1, mix(G, bk, .92), "out"), (2, bk, "io")]
    cb = D(CR, pel=(-.06, 0, .54), pr=(-4, 16, 0), ch=(-10, 10, 0), hd=(8, -22, 0), hr=(.42, -.16, 1.16), er=(.2, -.8, -.6), bal=(.45, -.16, 1.06), cl=.14, c=(.22, .16, .32), sp=(74, -10), el=(-.2, .8, -.6)); M["crouch_block"] = [(0, D(mix(CR, cb, .55), bal=(.30, -.36, .74)), "out"), (1, mix(CR, cb, .92), "out"), (2, cb, "io")]
    # SOCO FRACO "Ponta": a lâmina curta fura na frente, com o ombro de lá
    j0 = add(G, pel=(-.012, 0, -.010), c=(-.10, .02, .02), sp=(8, 0)); j1 = D(G, pel=(.08, 0, .87), pr=(-8, 8, 0), ch=(-14, 8, 0), hd=(16, -10, 0), fl=(.42, .15, .105), fr=(-.26, -.18, .145), ftr=(20, 32, 0), tor=32.0, c=(.56, .02, .44), sp=(8, -4), el=(.1, .8, -.5), hr=(-.06, -.38, 1.06), bal=(-.06, -.44, .65))
    j2 = add(j1, pel=(.012, 0, -.004), c=(.008, 0, -.004)); M["jab"] = [(0, G), (1, j0, "out"), (2, j1, "out3"), (3, j2, "lin"), (4, mix(j2, G, .6), "io"), (5, mix(j2, G, .92), "io"), (6, G, "io")]
    # DIRETO "Balde cheio": o balde sobe por trás, passa por cima e bate longe, com a corrente esticada
    c1 = D(G, pel=(-.05, 0, .87), pr=(24, 0, 0), ch=(18, -4, 0), hd=(-34, 2, 0), hr=(-.26, -.38, 1.42), er=(-.7, -.6, .2), bal=(-.62, -.42, 1.02), c=(.42, .12, .40), sp=(64, -6)); c2 = D(c1, pel=(.02, 0, .875), hr=(-.18, -.36, 1.68), er=(-.5, -.8, .1), bal=(-.52, -.38, 1.96), fl=(.42, .15, .16), ftl=(-8, -10, 0))
    c3 = D(c2, pel=(.14, 0, .84), pr=(4, 10, 0), ch=(-2, 6, 0), hd=(0, -14, 0), hr=(.24, -.26, 1.70), er=(0, -.9, -.2), bal=(.52, -.24, 2.00), fl=(.56, .15, .11), fr=(-.30, -.18, .15), ftr=(16, 40, 0), tor=40.0)
    c4 = D(c3, pel=(.22, 0, .79), pr=(-16, 18, 0), ch=(-18, 12, 0), hd=(26, -26, 0), hr=(.70, -.12, 1.32), er=(.1, -.9, -.4), bal=(1.24, -.12, 1.24), fl=(.62, .15, .105), kl=(1, .25, .3), fr=(-.34, -.19, .17), ftr=(12, 50, 0), tor=50.0, c=(.06, .22, .28), sp=(40, 10), el=(-.7, .7, -.2)); c5 = D(c4, pel=(.235, 0, .785), hr=(.71, -.12, 1.26), bal=(1.28, -.12, 1.10))
    c6 = D(mix(c5, G, .4), hr=(.40, -.28, 1.18), bal=(.78, -.34, .72), bw=1.0); c7 = D(mix(c5, G, .8), hr=(.12, -.36, 1.08), bal=(.20, -.42, .60))
    M["cross"] = [(0, G), (2, c1, "out"), (3, c2, "io"), (4, c3, "in"), (5, c4, "lin"), (6, c5, "out"), (8, add(c5, pel=(.004, 0, -.006), bal=(-.03, 0, -.05)), "lin"), (10, c6, "io"), (12, c7, "io"), (14, G, "io")]
    # CHUTE FRACO "Passo do guarda": sola da perna da frente, saindo pela abertura da saia
    k1 = D(G, pel=(-.02, 0, .905), pr=(4, 0, 0), ch=(4, 4, 0), hd=(-6, -4, 0), fl=(.26, .15, .42), ftl=(-4, 20, 0), kl=(1, .2, .7), c=(.34, .14, .36), sp=(74, -8), fr=(-.20, -.18, .12), ftr=(24, 10, 0), tor=10.0, bal=(-.05, -.44, .66))
    k2 = h.kick(D(k1, pel=(.04, 0, .915), pr=(2, -14, 0), ch=(4, 0, 0), hd=(-4, 10, 0), ftl=(0, -30, 0), kl=(.2, .2, 1), c=(.22, .20, .34), sp=(80, -8), bal=(-.12, -.46, .68)), "l", 1, .04, 1.02, lat=.10); k3 = add(k2, pel=(.02, 0, -.005), bal=(.02, 0, 0))
    M["kick_front"] = [(0, G), (1, mix(G, k1, .6), "io"), (2, k1, "out"), (3, k2, "out3"), (4, k3, "lin"), (5, D(mix(k3, k1, .6), fl=(.52, .15, .52)), "io"), (6, D(k1, fl=(.36, .15, .30)), "io"), (8, mix(D(k1, fl=(.40, .15, .13)), G, .6), "io"), (10, G, "io")]
    # CHUTE FORTE "Meia-volta": a perna de trás sobe em arco e o balde vai para trás, de contrapeso
    q1 = D(G, pel=(.03, 0, .85), pr=(14, 10, 0), ch=(8, 8, 0), hd=(-14, -16, 0), bal=(-.10, -.46, .62)); q2 = D(q1, pel=(.11, 0, .87), pr=(6, 8, 0), fl=(.44, .15, .105), ftl=(-26, 6, 0), fr=(-.20, -.22, .24), ftr=(18, 50, 0), tor=20.0, kr=(.9, -.5, .1), hr=(-.06, -.42, 1.12), bal=(-.26, -.50, .72), c=(.38, .14, .36), sp=(68, -6))
    q3 = D(q2, pel=(.17, 0, .92), pr=(0, -2, 0), ch=(0, 0, 0), hd=(0, 0, 0), ftl=(-20, 22, 0), tol=22.0, fr=(.10, -.32, .62), ftr=(4, 44, 0), tor=0.0, kr=(1, -.4, .6), hr=(-.18, -.48, 1.16), bal=(-.50, -.56, .86), c=(.26, .20, .36), sp=(80, -8))
    q4 = h.kick(D(q3, pel=(.20, 0, .955), pr=(-6, -22, 0), ch=(-2, -6, 0), hd=(8, 18, 0), ftr=(-4, 6, 0), kr=(.3, -.3, 1), hr=(-.26, -.48, 1.12), bal=(-.66, -.58, .96)), "r", 1, .26, 1.04, lat=-.22); q5 = h.kick(add(q4, pel=(.015, 0, .006), pr=(0, -4, 0), hd=(0, 3, 0), bal=(-.04, 0, .04)), "r", 1, .44, 1.04, lat=-.16)
    q6 = add(q5, pel=(.008, 0, -.006), fr=(-.03, .04, -.02), bal=(.02, 0, -.06)); q7 = D(q3, pel=(.16, 0, .90), pr=(2, 2, 0), fr=(.44, -.22, .46), ftr=(0, 20, 0), kr=(1, -.3, .6), bal=(-.44, -.56, .74)); q8 = D(mix(q7, G, .5), fr=(.04, -.21, .24), ftr=(14, 34, 0), tor=20.0, bal=(-.16, -.48, .62)); q9 = D(mix(q7, G, .82), fr=(-.20, -.18, .15), bal=(.06, -.42, .62))
    M["kick_round"] = [(0, G), (1, mix(G, q1, .7), "io"), (2, q1, "out"), (3, q2, "io"), (4, q3, "in"), (5, q4, "lin"), (6, q5, "out3"), (7, q6, "lin"), (9, q7, "io"), (10, q8, "io"), (12, q9, "io"), (14, G, "io")]
    # AGACHADO: a lâmina fura a canela; na rasteira o balde corre rente ao chão até a corrente acabar
    p1 = D(CR, pel=(-.06, 0, .54), c=(.32, .12, .30), sp=(50, -6)); p2 = D(CR, pel=(.04, 0, .53), pr=(-6, 24, 0), ch=(-14, 16, 0), hd=(16, -34, 0), fl=(.40, .17, .10), c=(.58, .04, .24), sp=(-6, -4), el=(.1, .8, -.4), fr=(-.33, -.20, .17), ftr=(18, 54, 0), tor=52.0, bal=(-.04, -.48, .44))
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, add(p2, c=(.008, 0, -.004)), "lin"), (4, mix(p2, CR, .5), "io"), (5, mix(p2, CR, .9), "io"), (6, CR, "io")]
    s1 = D(CR, pel=(-.03, 0, .51), pr=(30, 20, 0), ch=(16, 14, 0), hd=(-38, -32, 0), hr=(-.24, -.50, .72), er=(-.6, -.8, .1), bal=(-.62, -.54, .36)); s2 = D(s1, pel=(.04, 0, .48), pr=(14, 28, 0), ch=(4, 18, 0), hd=(-14, -42, 0), hr=(.12, -.52, .60), er=(-.2, -.9, .1), bal=(.02, -.72, .16))
    s3 = D(s2, pel=(.10, 0, .465), pr=(-6, 32, 0), ch=(-14, 22, 0), hd=(18, -48, 0), fl=(.42, .19, .10), hr=(.56, -.28, .48), er=(.1, -.9, .2), bal=(1.02, -.30, .14), c=(.14, .24, .26), sp=(50, 8), el=(-.5, .8, 0)); s4 = D(s3, pel=(.11, 0, .465), pr=(-14, 32, 0), hr=(.58, -.20, .46), bal=(1.14, -.14, .13))
    M["crouch_kick"] = [(0, CR), (1, mix(CR, s1, .6), "io"), (2, s1, "out"), (3, s2, "in"), (4, s3, "lin"), (5, s4, "out"), (6, add(s4, bal=(-.02, .02, 0)), "lin"), (8, D(mix(s4, CR, .45), hr=(.32, -.38, .66), bal=(.66, -.40, .22)), "io"), (10, D(mix(s4, CR, .88), bal=(.10, -.48, .40)), "io"), (11, CR, "io")]
    # GANCHO "Água para cima": o balde sai do chão e sobe rente ao rival, como quem puxa água do fundo
    g1 = D(CR, pel=(-.02, 0, .53), pr=(22, 22, 0), ch=(12, 16, 0), hd=(-28, -32, 0), hr=(-.10, -.44, .62), er=(-.6, -.8, 0), bal=(-.38, -.48, .37)); g2 = D(CR, pel=(.07, 0, .68), pr=(6, 14, 0), ch=(0, 10, 0), hd=(-4, -20, 0), hr=(.34, -.32, .74), er=(-.2, -.9, 0), bal=(.60, -.32, .46))
    g3 = D(G, pel=(.14, 0, .92), pr=(-6, 0, 0), ch=(-12, -2, 0), hd=(16, -2, 0), fl=(.42, .15, .105), fr=(-.20, -.19, .19), ftr=(16, 50, 0), tor=48.0, hr=(.54, -.18, 1.22), er=(.1, -.9, -.3), bal=(.92, -.18, 1.20), c=(.10, .20, .30), sp=(56, 6), el=(-.6, .8, -.2)); g4 = D(g3, pel=(.16, 0, .97), pr=(-8, -8, 0), ch=(-14, -8, 0), hd=(18, 10, 0), ftr=(12, 62, 0), tor=56.0, hr=(.44, -.18, 1.74), er=(.3, -.9, 0), bal=(.60, -.18, 2.16)); g5 = D(g4, hr=(.38, -.20, 1.78), bal=(.36, -.20, 2.24))
    M["gancho"] = [(0, mix(CR, g1, .5)), (1, g1, "out"), (2, g2, "in"), (3, g3, "lin"), (4, g4, "out"), (5, g5, "lin"), (6, D(mix(g5, G, .3), hr=(.22, -.36, 1.62), bal=(-.10, -.40, 1.90)), "io"), (7, D(mix(g5, G, .6), hr=(.06, -.42, 1.38), bal=(-.36, -.46, 1.24)), "lin"), (8, D(mix(g5, G, .85), hr=(.02, -.40, 1.16), bal=(-.22, -.46, .72)), "io"), (10, G, "io")]
    # NO AR: pé em diagonal; e o balde descendo de cima para baixo
    m1 = D(TUCK, pr=(6, 8, 0), ch=(4, 10, 0), hd=(-6, -18, 0), fr=(.24, -.19, .76), ftr=(4, 0, 0), kr=(.8, -.2, .9), c=(.34, .14, .32), sp=(66, -6)); mx = h.kick(D(m1, pel=(.03, 0, 1.08), pr=(-2, -10, 0), ch=(0, 2, 0), hd=(2, 4, 0), ftr=(0, -28, 0), kr=(0, -.1, 1), fl=(.12, .16, .70), kl=(1, .2, .9), hr=(-.10, -.44, 1.32), bal=(-.34, -.50, 1.02), c=(.22, .20, .34)), "r", 1, -.55, 1.06, lat=-.18)
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mx, "out"), (4, add(mx, pr=(0, 1, 0)), "lin"), (6, add(mx, pr=(0, 2, 0)), "lin"), (7, add(mx, pr=(0, 2, 0)), "lin")]
    n1 = D(TUCK, pr=(20, 2, 0), ch=(12, 0, 0), hd=(-26, -6, 0), hr=(-.10, -.38, 1.86), er=(-.4, -.8, .3), bal=(-.36, -.40, 2.22)); nx = D(TUCK, pel=(.02, 0, 1.08), pr=(-8, 26, 0), ch=(-14, 18, 0), hd=(16, -34, 0), hr=(.58, -.16, 1.34), er=(.1, -.9, -.1), bal=(1.02, -.16, 1.02), c=(.08, .22, .28), sp=(50, 8), el=(-.6, .8, -.2))
    M["jump_punch"] = [(0, TUCK), (1, n1, "out"), (2, D(mix(n1, nx, .55), hr=(.38, -.26, 1.82), bal=(.82, -.24, 2.02)), "in"), (3, nx, "out3"), (6, add(nx, pr=(0, 1, 0), bal=(-.06, 0, -.08)), "lin"), (9, add(nx, pr=(0, 2, 0), bal=(-.14, 0, -.14)), "lin")]
    # corridas curtas: corpo baixo, o balde arrasta um pouco atrás
    d1 = D(G, pel=(.10, 0, .82), pr=(8, 24, 0), ch=(4, 12, 0), hd=(-8, -30, 0), fl=(.50, .15, .16), ftl=(-6, -6, 0), fr=(-.42, -.19, .20), ftr=(16, 60, 0), tor=54.0, c=(.44, .12, .28), sp=(34, -6), hr=(.0, -.42, 1.02), bal=(-.26, -.48, .70)); d2 = D(d1, pel=(.12, 0, .83), fl=(.30, .15, .12), fr=(-.12, -.19, .26), ftr=(10, 40, 0), tor=10.0, kr=(1, -.3, .4), bal=(-.20, -.48, .66))
    M["dash_fwd"] = [(0, mix(G, d1, .7)), (1, d1, "out"), (2, d2, "lin"), (3, mix(d2, G, .5), "io")]
    b1 = D(G, pel=(-.12, 0, .84), pr=(10, -8, 0), ch=(8, 0, 0), hd=(-10, 4, 0), fl=(.26, .15, .20), ftl=(-6, 12, 0), fr=(-.40, -.19, .12), ftr=(24, 10, 0), tor=10.0, hr=(-.04, -.40, 1.04), bal=(.16, -.46, .68), c=(.46, .12, .34), sp=(64, -6)); b2 = D(b1, pel=(-.08, 0, .86), fl=(.12, .15, .16), fr=(-.34, -.19, .15), bal=(.10, -.46, .64))
    M["dash_back"] = [(0, mix(G, b1, .7)), (1, b1, "out"), (2, b2, "lin"), (3, mix(b2, G, .5), "io")]
    # queda: solta o corpo, o balde rola no chão; a lâmina deita do lado de lá
    Q = []; n = len(M["knockdown"])
    for i, (q, P, *e) in enumerate(M["knockdown"]): w = min(1, q / 9); y = P["pel"][2]; Q.append((q, D(P, **CAI[min(i, 7)], sp=(58 - 54 * w, -6 + 26 * w), c=(.44 - .70 * w, .10 + .36 * w, .30 * (1 - w) + (.075 - y) * w)), *e))
    M["knockdown"] = Q; LY = Q[-1][1]; Q = []
    for i, (q, P, *e) in enumerate(M["getup"]): Q.append((q, D(P, bal=[CAI[-1]["bal"], (-.32, -.62, .13), (.02, -.52, .30), (.04, -.46, .46), G["bal"]][i], be=[DEITA, DEITA, (60, -20), (84, 0), (84, 0)][i], bew=[1., 1., .5, 0., 0.][i], sp=[LY["sp"], (10, 14), (30, 0), (46, -4), G["sp"]][i], c=[LY["c"], (-.02, .36, .10), (.34, .20, .20), (.42, .12, .28), G["c"]][i]), *e))
    M["getup"] = Q
    # ESPECIAL "Poço Aberto": ergue o balde acima da cabeça e o crava no chão à frente. No quadro 7 o fundo bate e o poço abre
    t1 = D(G, pel=(-.03, 0, .90), pr=(18, -2, 0), ch=(12, -6, 0), hd=(-24, 6, 0), hr=(-.06, -.36, 1.74), er=(-.4, -.8, .2), bal=(-.40, -.42, 1.62), c=(.36, .12, .36), sp=(66, -6)); t2 = D(t1, pel=(.03, 0, .92), pr=(8, -4, 0), hr=(.16, -.28, 1.90), er=(0, -.9, .2), bal=(.14, -.26, 2.36)); t3 = D(t2, pel=(.10, 0, .86), pr=(0, 14, 0), ch=(-6, 10, 0), hd=(2, -16, 0), fl=(.46, .15, .11), fr=(-.28, -.18, .15), ftr=(18, 40, 0), tor=40.0, hr=(.56, -.18, 1.66), er=(.1, -.9, -.2), bal=(.98, -.18, 1.62))
    t4 = D(t3, pel=(.12, 0, .70), pr=(-8, 34, 0), ch=(-10, 22, 0), hd=(10, -44, 0), fl=(.48, .16, .105), kl=(1, .3, .4), fr=(-.34, -.20, .17), ftr=(14, 56, 0), tor=54.0, hr=(.62, -.18, .86), er=(0, -.9, .2), bal=(.86, -.18, .345), c=(.10, .24, .30), sp=(52, 8), el=(-.6, .8, 0), be=(84, 0), bew=1.0); t5 = add(t4, pel=(.004, 0, -.012), hr=(0, 0, -.02))
    M["special"] = [(0, G), (2, t1, "out"), (4, t2, "io"), (5, add(t2, pel=(0, 0, .008)), "lin"), (6, t3, "in"), (7, t4, "lin"), (9, t5, "out"), (11, add(t5, pel=(0, 0, .006)), "lin"), (13, D(mix(t5, G, .55), hr=(.34, -.32, 1.02), bal=(.56, -.36, .60)), "io"), (16, G, "io")]
    # ESPECIAL "Roda da Corrente": a mão sobe e a corrente inteira gira em volta dele, duas voltas (o caminho do balde sai do roda(), lá embaixo)
    r1 = D(G, pel=(-.02, 0, .85), pr=(16, 8, 0), ch=(10, 8, 0), hd=(-22, -14, 0), hr=(-.10, -.40, 1.40), er=(-.5, -.8, .1), bal=(-.52, -.52, 1.00)); r2 = D(G, pel=(.02, 0, .89), pr=(-2, 0, 0), ch=(-6, -4, 0), hd=(6, 4, 0), fl=(.32, .17, .105), fr=(-.28, -.19, .13), hr=(.20, -.30, 1.80), er=(-.1, -1, -.1), bal=(-.90, -.40, 1.30), c=(.34, .16, .34), sp=(66, 0)); r3 = add(r2, pel=(0, 0, -.02), pr=(4, 2, 0), ch=(4, 0, 0))
    M["zahrak_roda"] = [(0, G), (2, r1, "out"), (3, r2, "io"), (6, r3, "io"), (9, r2, "io"), (12, r3, "io"), (15, r2, "io"), (17, D(mix(r2, G, .6), hr=(.04, -.40, 1.34), bal=(-.30, -.52, .80)), "io"), (19, G, "io")]
    # ENTRADA: de pé, com o balde pousado; puxa a corrente e ele sobe. VITÓRIA: pousa o balde, baixa a lâmina e volta a vigiar
    i0 = D(G, pel=(0, 0, .945), pr=(10, 0, 0), ch=(4, 0, 0), hd=(-10, 10, 0), fl=(.13, .15, .10), ftl=(-10, 0, 0), tol=0.0, fr=(-.11, -.17, .10), ftr=(24, 0, 0), tor=0.0, hr=(.06, -.36, 1.04), bal=(.10, -.46, .345), cl=.80, be=(88, 0), bew=1.0, c=(.10, .26, .04), sp=(-58, 10), el=(-.5, .8, -.1)); i1 = D(i0, hd=(-10, 0, 0), hr=(.04, -.38, 1.10), bal=(.10, -.46, .348), cl=.60)
    i2 = D(i1, hr=(.02, -.42, 1.34), er=(-.4, -.8, .1), bal=(.02, -.46, .56), bew=0.0, cl=.42, c=(.24, .22, .16), sp=(-10, 4)); M["intro"] = [(0, i0), (5, add(i0, pel=(0, 0, -.008), ch=(0, 2, 0)), "io"), (9, i1, "io"), (12, i2, "out"), (15, D(mix(i2, G, .7), hr=(.02, -.38, 1.16), bal=(-.06, -.44, .72)), "io"), (18, add(G, pel=(0, 0, -.02), bal=(.03, 0, -.01)), "out"), (20, G, "io")]
    v0 = D(i0, hd=(-10, 2, 0), bal=(.12, -.46, .345), cl=.78, bew=1.0); v1 = D(v0, ch=(4, -4, 0), hd=(-12, 14, 0)); M["victory"] = [(0, G), (4, D(mix(G, v0, .6), bal=(.08, -.45, .44), cl=.45), "io"), (7, v0, "io"), (11, v1, "io"), (15, add(v1, pel=(0, 0, -.008), hd=(0, 2, 0)), "io"), (19, add(v1, pel=(0, 0, .002)), "io"), (22, v1, "io")]
    return M


def anda(back):
    f = andar(G, back, .24, .075 if back else .08, 24.0 if back else 22.0, 4); N = 24.0 if back else 22.0

    def ex(q, P): P = f(q, P); x = 2 * math.pi * (q - 1) / N; return D(P, bal=(P["bal"][0] + .06 * math.sin(x + .8), P["bal"][1], P["bal"][2] + .012 * math.cos(2 * x)))
    return ex


def roda(q, P):
    """do quadro 3 ao 15 o balde dá duas voltas: sai de trás, passa na frente da câmera e volta por trás dele. Raio curto do lado de lá, para a corrente não cruzar o corpo"""
    k = (q - 1) / 2
    if not 3 <= k <= 15: return P
    a = math.radians(205 + 60 * (k - 3)); s = min(1, (k - 2) / 2, (16 - k) / 1.5); r = .80 + .28 * s; h = P["hr"]; return D(P, hr=(h[0] + .07 * math.cos(a), h[1] + .06 * math.sin(a), h[2]), bal=(.04 + r * math.cos(a), -.06 + r * .72 * math.sin(a), 1.44 - .10 * math.sin(a)))


EXTRA = {"walk_fwd": anda(False), "walk_back": anda(True), "zahrak_roda": roda}
PROPS = {"special": {"evento": {"abre": 7}}, "zahrak_roda": {"evento": {"gira": 3}}}
