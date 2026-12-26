"""ASTER, o cartógrafo. Baguazhang: o kung fu que luta andando em círculo. Os golpes grandes dão a volta inteira no próprio eixo, como um compasso,
e ele termina sempre num lugar um pouco diferente de onde começou. As meias-luas vão fechadas no punho: quem corta é o arco da frente.
r = lado perto da câmera, l = o outro. Quem lê é o punho_poses.py, com "novo": cada mão é dona de si, não há haste para guiar."""
import math
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = 1.06
G = {"pel": (0.0, 0.0, 0.850), "pr": (14, 4, 0), "ch": (8, 4, 0), "hd": (-16, -7, 0),
     "fr": (-0.33, -0.18, 0.130), "ftr": (26, 20, 0), "kr": (1.0, -0.45, 0.0), "tor": 20.0,
     "fl": (0.33, 0.15, 0.105), "ftl": (-6, 2, 0), "kl": (1.0, 0.25, 0.1), "tol": 0.0,
     "hr": (0.27, -0.30, 1.13), "er": (-0.6, -0.8, -0.6), "hl": (0.54, 0.10, 1.31), "el": (0.2, 0.7, -0.8),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": -60.0, "twr": 0.0,
     "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0}
CR = D(G, pel=(-0.04, 0, 0.50), pr=(16, 18, 0), ch=(8, 12, 0), hd=(-18, -26, 0), fl=(0.34, 0.17, 0.10), kl=(1, .3, .45), fr=(-0.34, -0.20, 0.145), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0, hr=(0.28, -0.34, 0.78), hl=(0.54, 0.12, 0.92))
TUCK = D(G, pel=(0, 0, 1.08), pr=(14, 18, 0), ch=(8, 14, 0), hd=(-16, -28, 0), fl=(0.24, 0.16, 0.66), ftl=(-6, 30, 0), kl=(1, .2, .7), fr=(-0.14, -0.19, 0.56), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0, hr=(0.18, -0.38, 1.26), hl=(.50, .14, 1.36))


def volta(P, g):
    """o corpo inteiro gira g graus no lugar (positivo: o peito vem para a câmera). Mãos e pés vão junto, em volta da bacia"""
    c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); cx = P["pel"][0]; Q = dict(P)
    for k in ("hl", "hr", "fl", "fr"): f, l, u = P[k]; Q[k] = (cx + (f - cx) * c + l * s, -(f - cx) * s + l * c, u)
    for k in ("el", "er", "kl", "kr"): f, l, u = P[k]; Q[k] = (f * c + l * s, -f * s + l * c, u)
    for k in ("pr", "ftl", "ftr"): Q[k] = (P[k][0] + g, *P[k][1:])
    return Q


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=1.1)
    # GUARDA: as mãos trocam de altura devagar, como quem empurra uma esfera
    a = add(G, pel=(.006, 0, -.026), pr=(0, 2, 0), ch=(4, 2, 0), hd=(-4, -4, 0), hl=(.018, 0, -.045), hr=(-.012, 0, .018)); b = add(G, pel=(-.004, 0, .004), pr=(0, 0, 0), ch=(-4, -1, 0), hd=(4, 1, 0), hl=(-.014, 0, .020), hr=(.020, 0, -.030))
    M["idle"] = [(0, G), (4, a, "io"), (8, add(G, pel=(.004, 0, -.012)), "io"), (12, b, "io"), (16, G, "io")]
    ch = D(CR, pel=(-.09, 0, .50), pr=(14, 4, 0), ch=(6, -6, 0), hd=(-10, -10, 0), hr=(.04, -.42, .80), hl=(.24, .22, 1.00)); M["crouch_hit"] = [(0, CR), (1, ch, "out"), (3, add(ch, pel=(-.01, 0, 0), pr=(0, 2, 0)), "lin"), (5, mix(ch, CR, .8), "io"), (6, CR, "io")]
    # DEFESA: as duas luas cruzadas na frente da máscara
    bk = D(G, pel=(-.05, 0, .845), pr=(8, 6, 0), ch=(6, 8, 0), hd=(-12, -10, 0), hr=(.36, -.10, 1.40), er=(.2, -.7, -1), hl=(.40, .03, 1.46), el=(.2, .7, -1)); M["block"] = [(0, mix(G, bk, .55), "out"), (1, mix(G, bk, .92), "out"), (2, bk, "io")]
    cb = D(CR, pel=(-.06, 0, .50), hr=(.38, -.10, 1.02), er=(.2, -.7, -1), hl=(.42, .03, 1.08), el=(.2, .7, -1)); M["crouch_block"] = [(0, mix(CR, cb, .55), "out"), (1, mix(CR, cb, .92), "out"), (2, cb, "io")]
    # SOCO FRACO "Traço": a lua de lá corta reto, com o ombro
    j0 = add(G, pel=(-.012, 0, -.010), hl=(-.10, .03, -.04)); j1 = h.punch(D(G, pel=(.09, 0, .84), pr=(-10, 8, 0), ch=(-14, 8, 0), hd=(18, -11, 0), fl=(.42, .15, .105), fr=(-.31, -.18, .150), ftr=(20, 32, 0), tor=32.0, hr=(.18, -.36, 1.22)), "l", 1, .02, 1.02, lat=.04)
    j2 = h.punch(add(j1, pel=(.014, 0, -.004)), "l", 1, -.01, 1.02, lat=.04); M["jab"] = [(0, G), (1, j0, "out"), (2, j1, "out3"), (3, j2, "lin"), (4, mix(j2, G, .6), "io"), (5, mix(j2, G, .92), "io"), (6, G, "io")]
    # DIRETO "Compasso": um pé vira ponta seca, o corpo dá a volta e a lua de lá chega por fora, de costas da mão
    e0 = D(G, pel=(.02, 0, .84), pr=(10, 6, 0), ch=(10, 8, 0), hd=(-14, -12, 0), hr=(.24, -.12, 1.24), hl=(.30, .02, 1.34), el=(.4, .8, -.4), er=(.4, -.8, -.4)); g1 = volta(add(e0, ch=(10, 0, 0)), 22)
    e1 = D(G, pel=(.10, 0, .84), pr=(0, 5, 0), ch=(0, 5, 0), hd=(0, -8, 0), fl=(.32, .16, .13), fr=(-.12, -.18, .16), hr=(.30, -.16, 1.24), hl=(.34, .16, 1.30), ftl=(-6, 10, 0), ftr=(10, 14, 0), tor=6.0); g2 = volta(e1, -95); g3 = volta(D(e1, pel=(.15, 0, .84), fl=(.42, .17, .15), fr=(-.08, -.19, .12)), -190)
    ab = dict(pr=(0, 3, 0), ch=(0, 2, 0), hd=(-74, -4, 0), er=(-.4, -.6, -.6), el=(-.4, .6, -.5))      # aberto: um braço para cada lado, e o rosto no rival
    g4 = volta(D(G, pel=(.21, 0, .80), hl=(.23, .62, 1.33), hr=(.17, -.56, 1.20), fl=(.23, .34, .105), fr=(.18, -.40, .125), kl=(.5, 1, 0), kr=(.5, -1, 0), ftl=(-46, 0, 0), ftr=(40, 6, 0), tor=6.0, **ab), -270)
    g5 = volta(D(G, pel=(.225, 0, .795), hl=(.21, .66, 1.30), hr=(.21, -.58, 1.16), fl=(.24, .35, .105), fr=(.19, -.42, .125), kl=(.5, 1, 0), kr=(.5, -1, 0), ftl=(-46, 0, 0), ftr=(40, 6, 0), tor=6.0, **ab), -278); g6 = add(g5, pel=(.004, 0, -.006)); GF = volta(G, -360)
    M["cross"] = [(0, G), (2, g1, "out"), (3, g2, "in"), (4, g3, "lin"), (5, g4, "lin"), (6, g5, "out"), (8, g6, "lin"), (10, mix(g6, GF, .45), "io"), (12, mix(g6, GF, .88), "io"), (14, GF, "io")]
    # CHUTE FRACO "Passo de lua": a sola da perna da frente raspa e sobe até a coxa do rival, com o corpo sentado para trás
    k1 = D(G, pel=(-.03, 0, .86), pr=(10, -2, 0), ch=(6, 6, 0), hd=(-14, -4, 0), fl=(.22, .15, .34), ftl=(-4, 20, 0), kl=(1, .2, .7), fr=(-.22, -.18, .12), ftr=(26, 8, 0), tor=8.0); k2 = h.kick(D(k1, pel=(.03, 0, .85), pr=(8, -14, 0), ch=(4, 4, 0), hd=(-10, 8, 0), ftl=(0, -34, 0), kl=(.2, .2, 1), hr=(.16, -.36, 1.16), hl=(.34, .14, 1.42)), "l", 1, -.16, 1.02, lat=.10)
    k3 = add(k2, pel=(.02, 0, -.004)); M["kick_front"] = [(0, G), (1, mix(G, k1, .6), "io"), (2, k1, "out"), (3, k2, "out3"), (4, k3, "lin"), (5, D(mix(k3, k1, .6), fl=(.50, .15, .44)), "io"), (6, D(k1, fl=(.36, .15, .26)), "io"), (8, mix(D(k1, fl=(.38, .15, .13)), G, .6), "io"), (10, G, "io")]
    # CHUTE FORTE "Arco do lótus": a perna de trás sobe por fora em arco e passa na altura da cabeça; os braços abrem para o outro lado
    q1 = D(G, pel=(.03, 0, .83), pr=(16, 10, 0), ch=(10, 8, 0), hd=(-22, -16, 0)); q2 = D(q1, pel=(.11, 0, .86), pr=(8, 6, 0), fl=(.44, .15, .105), ftl=(-26, 6, 0), fr=(-.20, -.22, .24), ftr=(18, 50, 0), tor=20.0, kr=(.9, -.5, .1), hr=(.18, -.40, 1.22), hl=(.36, .20, 1.36))
    q3 = D(q2, pel=(.17, 0, .91), pr=(0, -4, 0), ch=(0, 2, 0), hd=(-2, 0, 0), ftl=(-20, 22, 0), tol=22.0, fr=(.10, -.34, .66), ftr=(4, 40, 0), tor=0.0, kr=(1, -.4, .6), hr=(.00, -.52, 1.24), er=(-.5, -.8, -.4), hl=(.30, .30, 1.40)); q4 = h.kick(D(q3, pel=(.20, 0, .95), pr=(-6, -24, 0), ch=(-2, -6, 0), hd=(8, 20, 0), ftr=(-4, 4, 0), kr=(.3, -.3, 1), hr=(-.12, -.56, 1.16), hl=(.20, .40, 1.36)), "r", 1, .42, 1.04, lat=-.24)
    q5 = h.kick(add(q4, pel=(.015, 0, .008), pr=(0, -4, 0), hd=(0, 3, 0), hr=(-.05, 0, -.02)), "r", 1, .74, 1.04, lat=-.12); q6 = add(q5, pel=(.008, 0, -.006), fr=(-.04, .08, .02)); q7 = D(q3, pel=(.16, 0, .89), pr=(2, 2, 0), fr=(.42, -.16, .54), ftr=(0, 20, 0), kr=(1, -.3, .6)); q8 = D(mix(q7, G, .5), fr=(.02, -.20, .24), ftr=(14, 34, 0), tor=20.0)
    q9 = D(mix(q7, G, .82), fr=(-.24, -.19, .15), ftr=(22, 26, 0), tor=22.0); M["kick_round"] = [(0, G), (1, mix(G, q1, .7), "io"), (2, q1, "out"), (3, q2, "io"), (4, q3, "in"), (5, q4, "lin"), (6, q5, "out3"), (7, q6, "lin"), (9, q7, "io"), (10, q8, "io"), (12, q9, "io"), (14, G, "io")]
    # AGACHADO: a lua fura na canela; a rasteira é o compasso de novo, com a perna de cá riscando o chão em volta dele
    p1 = add(CR, pel=(-.02, 0, .01), hl=(-.12, .02, -.06)); p2 = D(CR, pel=(.05, 0, .48), pr=(-6, 22, 0), ch=(-14, 14, 0), hd=(16, -30, 0), fl=(.41, .17, .10), hl=(.74, .03, .74), el=(.1, .8, -.4), hr=(.18, -.34, .80), fr=(-.33, -.20, .17), ftr=(18, 54, 0), tor=52.0)
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, add(p2, hl=(.010, 0, -.004)), "lin"), (4, mix(p2, CR, .5), "io"), (5, mix(p2, CR, .9), "io"), (6, CR, "io")]
    B = D(CR, pel=(.08, 0, .385), pr=(0, 22, 0), ch=(0, 12, 0), hd=(0, -30, 0), fl=(.16, .14, .135), ftl=(0, 40, 0), tol=40.0, kl=(1, .4, .5), hr=(.34, -.30, .62), hl=(.40, .16, .74), el=(0, .9, -.3))      # sentado no pé de lá, a outra perna esticada para o lado
    ES = dict(fr=(.04, -.90, .115), kr=(.6, -.2, .8), ftr=(-6, 0, 0), tor=0.0); s1 = D(CR, pel=(.0, 0, .47), pr=(34, 20, 0), ch=(16, 12, 0), hd=(-46, -28, 0), hr=(.10, -.42, .68), hl=(.38, -.02, .86), fr=(-.42, -.34, .14)); s2 = volta(D(B, hd=(30, -26, 0), **ES), -38); s3 = volta(D(B, hd=(76, -18, 0), **ES), -84); s4 = volta(D(B, hd=(66, -18, 0), **ES), -106)
    CF = volta(CR, -360); s5 = volta(D(B, fr=(.0, -.56, .13), kr=(.6, -.4, .6), ftr=(-6, 10, 0), tor=10.0), -200); s6 = volta(D(B, pel=(.02, 0, .47), fr=(-.12, -.38, .14), kr=(1, -.5, -.2), ftr=(10, 30, 0), tor=30.0), -290)
    M["crouch_kick"] = [(0, CR), (1, mix(CR, s1, .6), "io"), (2, s1, "out"), (3, s2, "in"), (4, s3, "lin"), (5, s4, "out"), (6, volta(D(B, hd=(50, -20, 0), **ES), -122), "lin"), (8, s5, "io"), (9, s6, "lin"), (10, mix(s6, CF, .7), "lin"), (11, CF, "io")]
    # GANCHO "Lua que nasce": do chão para cima, rente ao rival, com as pernas empurrando
    u1 = D(CR, pel=(-.01, 0, .49), pr=(24, 22, 0), ch=(14, 16, 0), hd=(-34, -32, 0), hr=(-.04, -.40, .60), er=(-.6, -.8, 0), hl=(.42, .12, .98)); u2 = D(CR, pel=(.08, 0, .66), pr=(6, 14, 0), ch=(0, 10, 0), hd=(-8, -20, 0), hr=(.42, -.24, .84), er=(-.2, -.9, -.2), hl=(.36, .18, 1.12))
    u3 = D(G, pel=(.15, 0, .91), pr=(-8, 0, 0), ch=(-14, -2, 0), hd=(18, -2, 0), fl=(.42, .15, .105), fr=(-.20, -.19, .19), ftr=(16, 50, 0), tor=48.0, hr=(.60, -.12, 1.44), er=(.3, -.7, -.7), hl=(.16, .24, 1.12), el=(-.6, .8, -.3)); u4 = D(u3, pel=(.17, 0, .955), pr=(-10, -8, 0), ch=(-16, -8, 0), hd=(22, 10, 0), hr=(.46, -.12, 1.80), er=(.5, -.6, -.6))
    u5 = add(u4, hr=(-.03, 0, .02), pel=(0, 0, .004)); M["gancho"] = [(0, mix(CR, u1, .5)), (1, u1, "out"), (2, u2, "in"), (3, u3, "lin"), (4, u4, "out"), (5, u5, "lin"), (6, D(mix(u5, G, .3), hr=(.44, -.18, 1.60)), "io"), (7, mix(u5, G, .6), "lin"), (8, mix(u5, G, .85), "lin"), (10, G, "io")]
    # NO AR: joelho dobrado e o pé em diagonal; e as duas luas descendo juntas, uma atrás da outra
    m1 = D(TUCK, pr=(6, 8, 0), ch=(4, 10, 0), hd=(-6, -18, 0), fr=(.24, -.19, .76), ftr=(4, 0, 0), kr=(.8, -.2, .9)); mx = h.kick(D(m1, pel=(.03, 0, 1.08), pr=(-2, -12, 0), ch=(0, 2, 0), hd=(2, 6, 0), ftr=(0, -28, 0), kr=(0, -.1, 1), fl=(.12, .16, .70), kl=(1, .2, .9), hr=(-.04, -.46, 1.24), hl=(.30, .24, 1.42)), "r", 1, -.52, 1.04, lat=-.16)
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mx, "out"), (4, add(mx, pr=(0, 1, 0)), "lin"), (6, add(mx, pr=(0, 2, 0)), "lin"), (7, add(mx, pr=(0, 2, 0)), "lin")]
    n1 = D(TUCK, pr=(12, -4, 0), ch=(8, -6, 0), hd=(-16, 6, 0), hr=(.10, -.30, 1.78), er=(.3, -.8, .2), hl=(.22, .14, 1.84), el=(.3, .8, .2)); nx = D(TUCK, pel=(.02, 0, 1.08), pr=(-4, 26, 0), ch=(-8, 20, 0), hd=(8, -36, 0), hr=(.60, -.20, 1.08), er=(.1, -.9, -.2), hl=(.62, .06, 1.30), el=(.1, .9, -.2))
    M["jump_punch"] = [(0, TUCK), (1, n1, "out"), (2, D(mix(n1, nx, .55), hr=(.44, -.24, 1.62), hl=(.54, .10, 1.72)), "in"), (3, nx, "out3"), (6, add(nx, pr=(0, 1, 0), hr=(-.02, 0, -.04), hl=(-.02, 0, -.03)), "lin"), (9, add(nx, pr=(0, 2, 0), hr=(-.05, 0, -.07), hl=(-.04, 0, -.06)), "lin")]
    # corridas curtas: escorrega baixo, com o tronco reto
    d1 = D(G, pel=(.10, 0, .78), pr=(10, 18, 0), ch=(4, 8, 0), hd=(-12, -22, 0), fl=(.50, .15, .16), ftl=(-6, -6, 0), fr=(-.42, -.19, .20), ftr=(16, 60, 0), tor=54.0, hr=(.10, -.40, 1.02), hl=(.50, .10, 1.30)); d2 = D(d1, pel=(.12, 0, .80), fl=(.30, .15, .12), fr=(-.12, -.19, .26), ftr=(10, 40, 0), tor=10.0, kr=(1, -.3, .4))
    M["dash_fwd"] = [(0, mix(G, d1, .7)), (1, d1, "out"), (2, d2, "lin"), (3, mix(d2, G, .5), "io")]
    b1 = D(G, pel=(-.12, 0, .81), pr=(12, -8, 0), ch=(8, 0, 0), hd=(-14, 4, 0), fl=(.26, .15, .20), ftl=(-6, 12, 0), fr=(-.40, -.19, .12), ftr=(24, 10, 0), tor=10.0); b2 = D(b1, pel=(-.08, 0, .83), fl=(.12, .15, .16), fr=(-.34, -.19, .15)); M["dash_back"] = [(0, mix(G, b1, .7)), (1, b1, "out"), (2, b2, "lin"), (3, mix(b2, G, .5), "io")]
    # ESPECIAL "Rota Impossível": mede o caminho com a lua de lá, senta na perna de trás e no quadro 6 já saiu; do 7 em diante é a chegada, do outro lado do risco
    r1 = D(G, pel=(-.06, 0, .82), pr=(18, 2, 0), ch=(14, 2, 0), hd=(-30, -4, 0), hl=(.54, .04, 1.36), hr=(-.02, -.40, 1.02), er=(-.8, -.7, -.1)); r2 = D(r1, pel=(-.10, 0, .74), pr=(24, 10, 0), ch=(18, 6, 0), hd=(-40, -14, 0), hl=(.50, .04, 1.24), hr=(-.18, -.42, .92), fr=(-.40, -.20, .16), ftr=(24, 48, 0), tor=46.0, kl=(1, .3, .3))
    r3 = D(G, pel=(.18, 0, .66), pr=(-12, 30, 0), ch=(-14, 18, 0), hd=(20, -40, 0), fl=(.60, .15, .105), kl=(1, .25, .4), fr=(-.46, -.20, .19), ftr=(10, 62, 0), tor=60.0, hr=(.72, -.14, .98), er=(.1, -.9, -.2), hl=(-.02, .34, .86), el=(-.8, .6, .1)); r4 = D(r3, pel=(.20, 0, .64), hr=(.70, -.30, .86), hl=(-.10, .34, .78)); r5 = add(r4, pel=(.004, 0, .004))
    M["special"] = [(0, G), (2, r1, "out"), (4, r2, "io"), (5, add(r2, pel=(-.01, 0, -.01)), "lin"), (6, r3, "in"), (7, r4, "out"), (10, r5, "lin"), (13, mix(r5, G, .55), "io"), (16, G, "io")]
    # ESPECIAL "Ponto de Retorno": crava a marca no chão com a lua de cá (quadro 5). A volta é um giro que se abre no lugar da marca (quadro 3)
    t1 = D(G, pel=(.0, 0, .80), pr=(14, 12, 0), ch=(8, 10, 0), hd=(-18, -20, 0), hr=(.18, -.36, 1.40), er=(-.3, -.9, .1), hl=(.36, .14, 1.32)); t2 = D(CR, pel=(.05, 0, .49), pr=(-2, 32, 0), ch=(-8, 20, 0), hd=(6, -40, 0), fl=(.42, .17, .10), hr=(.42, -.24, .30), er=(-.1, -1, .3), hl=(.28, .28, .84), el=(-.4, .9, 0)); t3 = add(t2, pel=(0, 0, -.008))
    M["aster_marca"] = [(0, G), (2, t1, "out"), (4, mix(t1, t2, .7), "in"), (5, t2, "lin"), (7, t3, "out"), (10, mix(t3, G, .6), "io"), (13, G, "io")]
    v1 = volta(D(e1, pel=(.0, 0, .76), fl=(.26, .16, .11), fr=(-.20, -.18, .13)), -120); w4 = volta(D(G, pel=(.02, 0, .76), hl=(.04, .64, 1.20), hr=(-.02, -.60, 1.12), fl=(.04, .38, .105), fr=(.0, -.44, .125), kl=(.5, 1, 0), kr=(.5, -1, 0), ftl=(-46, 0, 0), ftr=(40, 6, 0), tor=6.0, **ab), -272); w5 = volta(D(w4, hl=w4["hl"]), 0)
    M["aster_volta"] = [(0, v1), (1, volta(D(e1, pel=(.01, 0, .76), fl=(.26, .18, .12), fr=(-.18, -.20, .13)), -190), "lin"), (3, w4, "out"), (5, add(w5, pel=(.004, 0, -.006)), "lin"), (8, mix(w5, GF, .5), "io"), (11, GF, "io")]
    # ENTRADA: de costas para o caminho, com as luas baixas; os anéis se acertam e ele abre a guarda. VITÓRIA: fecha as luas junto do peito e olha para onde vai
    i0 = D(G, pel=(0, 0, .935), pr=(18, 0, 0), ch=(8, 0, 0), hd=(20, 2, 0), fl=(.13, .15, .10), ftl=(-10, 0, 0), fr=(-.12, -.17, .10), ftr=(28, 0, 0), tor=0.0, hr=(.02, -.42, .98), er=(-.6, -.8, 0), hl=(.16, .28, .98), el=(-.4, .9, 0)); i1 = D(i0, hd=(-24, -2, 0)); i2 = D(G, pel=(-.02, 0, .88), hr=(.36, -.16, 1.20), hl=(.32, .02, 1.28))
    M["intro"] = [(0, i0), (6, add(i0, pel=(0, 0, -.008), ch=(0, 2, 0)), "io"), (10, i1, "io"), (13, i2, "out"), (16, mix(i2, G, .7), "io"), (20, G, "io")]
    y0 = D(i0, hd=(-20, 0, 0), pr=(14, 0, 0), hr=(.24, -.14, 1.22), er=(-.2, -.9, -.5), hl=(.26, .04, 1.28), el=(-.1, .9, -.5)); y1 = D(y0, hd=(-14, 18, 0), ch=(8, -5, 0)); M["victory"] = [(0, G), (5, y0, "io"), (9, y1, "io"), (14, add(y1, pel=(0, 0, -.006), hd=(0, 2, 0)), "io"), (18, y1, "io"), (22, y1, "io")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .24, .07, 22.0, 3), "walk_back": andar(G, True, .24, .07, 24.0, 3)}
PROPS = {"special": {"evento": {"parte": 6}}, "aster_marca": {"evento": {"crava": 5}}, "aster_volta": {"evento": {"corta": 3}}}
