"""CÁSSIO VERDAN, o detetive de fora. Estilo BOXE: guarda alta, base estreita, quase tudo é soco.
Ordem de todo golpe: o pé de trás empurra, a bacia gira, o ombro vem junto e a mão chega por último; a outra mão guarda o queixo.
r = lado perto da câmera (mão forte, pé de trás). Quadros do jogo (15 fps). Corpo do Morrowen afinado (k 1.06)."""
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = 1.06
G = {"pel": (0.01, 0.0, 0.885), "pr": (12, 5, 0), "ch": (8, 8, 0), "hd": (-8, -10, 0),
     "fr": (-0.30, -0.18, 0.13), "ftr": (24, 24, 0), "kr": (1.0, -0.45, 0.0), "tor": 24.0,
     "fl": (0.30, 0.16, 0.10), "ftl": (-8, 0, 0), "kl": (1.0, 0.25, 0.1), "tol": 0.0,
     "hr": (0.33, -0.24, 1.29), "er": (-0.2, -0.6, -1.0), "hl": (0.47, 0.10, 1.42), "el": (-0.1, 0.5, -1.0),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0}
CR = D(G, pel=(-.04, 0, .50), pr=(10, 18, 0), ch=(6, 14, 0), hd=(-6, -26, 0), fl=(.31, .18, .10), kl=(1, .3, .45), fr=(-.34, -.21, .145), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0,
       hr=(.32, -.26, .88), hl=(.46, .10, .99))
TUCK = D(G, pel=(0, 0, 1.08), pr=(10, 18, 0), ch=(6, 14, 0), hd=(-6, -26, 0), fl=(.22, .16, .66), ftl=(-6, 30, 0), kl=(1, .2, .7), fr=(-.14, -.20, .56), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0,
         hr=(.32, -.26, 1.42), hl=(.46, .10, 1.54))
QUEIXO_L = dict(hl="queixo", el=(-.1, .6, -.9)); QUEIXO_R = dict(hr="queixo", er=(-.1, -.6, -.9))


def guarda(h, P):
    q = {k: (P[k] if P[k] != "queixo" else (0.3, 0, 1.3)) for k in P}; c = h.heads(q)["head"]
    if P["hl"] == "queixo": q["hl"] = (c[0] + .21, c[1] + .15, c[2] - .08)
    if P["hr"] == "queixo": q["hr"] = (c[0] + .11, -.20, c[2] - .15)
    return q


class Mao:
    """resolve a guarda antes de esticar o outro braço"""
    def __init__(s, h): s.h = h; s.rig = h.rig; s.heads = h.heads
    def punch(s, P, *a, **k): return s.h.punch(guarda(s.h, P), *a, **k)
    def kick(s, P, *a, **k): return s.h.kick(guarda(s.h, P), *a, **k)


def curvo(h, P, s, df, du, ext=.86, lat=None, sobe=.0):
    """gancho: braço dobrado (cotovelo na altura da mão), a força vem do giro"""
    q = h.punch(P, s, df, du, ext, lat=lat); q["e" + s] = (-.5, (-1.0 if s == "r" else 1.0), sobe); return q


def moves(h):
    M = comuns(h, G, CR, TUCK, K); h = Mao(h); base = globals()["D"]
    def D(b, **k): return guarda(h, base(b, **k))
    # SOCO FRACO "Pergunta": jab de boxe, vai e volta pela mesma linha
    ja = add(G, pel=(-.01, 0, -.012), hl=(-.06, 0, -.01), ch=(3, 0, 0))
    js = h.punch(D(G, pel=(.09, 0, .865), pr=(18, 6, 0), ch=(16, 6, 0), hd=(-24, -10, 0), fl=(.41, .16, .10), el=(0, .2, -1), fr=(-.28, -.18, .14), ftr=(22, 32, 0), tor=32.0, **QUEIXO_R), "l", 1, .02, 1.10)
    M["jab"] = [(0, G), (1, ja, "out"), (2, js, "out3"), (3, h.punch(add(js, pel=(.012, 0, -.003)), "l", 1, .01, 1.10), "lin"), (4, mix(js, G, .6), "io"), (5, mix(js, G, .92), "io"), (6, G, "io")]
    # DIRETO "Prova": o pé de trás gira no chão e empurra o corpo inteiro atrás da mão forte
    c1 = D(G, pel=(-.03, 0, .865), pr=(20, 6, 0), ch=(14, 4, 0), hd=(-26, -8, 0), hr=(.12, -.28, 1.36), er=(-.7, -.6, -.6))
    c2 = D(c1, pel=(.07, 0, .86), pr=(4, 9, 0), ch=(6, 7, 0), hd=(-4, -14, 0), fl=(.44, .16, .13), hr=(.30, -.30, 1.42), ftr=(18, 38, 0), tor=36.0)
    c3 = h.punch(D(c2, pel=(.18, 0, .835), pr=(-10, 14, 0), ch=(-14, 10, 0), hd=(20, -20, 0), fl=(.52, .16, .10), fr=(-.28, -.18, .17), ftr=(12, 48, 0), tor=46.0, er=(0, -.5, -1), **QUEIXO_L), "r", 1, -.01, 1.10)
    c4 = h.punch(add(c3, pel=(.02, 0, -.006)), "r", 1, -.03, 1.10)
    c6 = D(mix(c4, G, .55), hr=(.42, -.24, 1.33))
    M["cross"] = [(0, G), (1, c1, "out"), (2, c2, "in"), (3, c3, "out3"), (4, c4, "lin"), (5, add(c4, pel=(.004, 0, 0)), "lin"), (6, c6, "io"), (7, mix(c6, G, .6), "io"), (8, G, "io")]
    # CHUTE FRACO vira "Gancho no corpo": abaixa o nível, entra com o ombro e fecha a mão de trás na costela
    k1 = D(G, pel=(.05, 0, .80), pr=(22, 14, 0), ch=(14, 10, 0), hd=(-28, -22, 0), fl=(.42, .17, .10), hr=(.10, -.44, 1.05), er=(-.8, -.8, -.1), **QUEIXO_L)
    k2 = D(k1, pel=(.13, 0, .775), pr=(10, 17, 0), ch=(10, 12, 0), hd=(-14, -28, 0), fl=(.48, .17, .10), hr=(.26, -.58, 1.08), ftr=(18, 38, 0), tor=36.0)
    k3 = curvo(h, D(k2, pel=(.22, 0, .765), pr=(-14, 18, 0), ch=(-16, 10, 0), hd=(26, -28, 0), fr=(-.26, -.18, .17), ftr=(10, 48, 0), tor=46.0), "r", 1, -.30, .96, lat=-.05)
    k4 = curvo(h, add(k3, pr=(-5, 1, 0), ch=(-4, 0, 0), hd=(8, 0, 0), pel=(.015, 0, 0)), "r", 1, -.27, .96, lat=.04)
    M["kick_front"] = [(0, G), (1, k1, "io"), (2, k2, "in"), (3, k3, "out3"), (4, k4, "out"), (5, D(mix(k4, G, .35), **QUEIXO_L), "io"), (6, mix(k4, G, .7), "io"), (7, G, "io")]
    # CHUTE FORTE vira "Sentença": soco por cima com o corpo caindo em cima da perna da frente
    q1 = D(G, pel=(-.06, 0, .86), pr=(26, 0, 0), ch=(20, -6, 0), hd=(-38, 6, 0), hr=(-.10, -.38, 1.50), er=(-1, -.5, .1), hl=(.50, .06, 1.44), ftl=(-10, -6, 0))
    q2 = D(q1, pel=(-.05, 0, .87), hr=(-.16, -.40, 1.66), er=(-.9, -.6, .5), fl=(.36, .16, .16))
    q3 = D(q2, pel=(.12, 0, .885), pr=(8, 6, 0), ch=(6, 4, 0), hd=(-10, -8, 0), fl=(.54, .16, .16), hr=(.18, -.44, 1.86), er=(-.4, -.9, .6), hl=(.38, .16, 1.42), ftr=(16, 44, 0), tor=40.0)
    q4 = h.punch(D(q3, pel=(.27, 0, .83), pr=(-12, 18, 0), ch=(-16, 14, 0), hd=(24, -26, 0), fl=(.62, .16, .10), fr=(-.24, -.18, .19), ftr=(10, 52, 0), tor=50.0, er=(-.1, -1, .5), **QUEIXO_L), "r", 1, .13, 1.06)
    q5 = h.punch(add(q4, pel=(.03, 0, -.03), pr=(-4, 6, 0), ch=(-4, 5, 0), hd=(6, -9, 0)), "r", 1, -.22, 1.06)
    q6 = D(add(q5, pel=(.005, 0, -.01), pr=(0, 2, 0)), hr=(.62, -.34, .98), er=(-.5, -.9, .1)); q8 = D(mix(q6, G, .5), hr=(.38, -.26, 1.18))
    M["kick_round"] = [(0, G), (1, q1, "out"), (2, q2, "io"), (3, q3, "in"), (4, q4, "out3"), (5, q5, "out"), (6, q6, "out"), (7, mix(q6, q8, .5), "io"), (8, q8, "io"), (9, mix(q8, G, .6), "io"), (10, G, "io")]
    # AGACHADO: direto na barriga e rasteira (a única hora em que usa a perna)
    p1 = add(CR, pel=(-.01, 0, 0), hr=(-.10, -.05, -.04))
    p2 = h.punch(D(CR, pel=(.07, 0, .50), pr=(-6, 18, 0), ch=(-10, 11, 0), hd=(14, -28, 0), er=(0, -.4, -1), hl=(.24, .16, 1.00), el=(-.3, .6, -.9), fr=(-.33, -.21, .17), ftr=(18, 54, 0), tor=52.0), "r", 1, -.04, 1.10)
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, h.punch(add(p2, pel=(.012, 0, 0)), "r", 1, -.07, 1.10), "lin"), (4, mix(p2, CR, .65), "io"), (5, CR, "io")]
    s1 = D(CR, pel=(.0, 0, .47), pr=(8, 26, 0), ch=(6, 16, 0), hd=(-8, -38, 0), hl=(.46, .20, .42), el=(-.5, .7, 0), kl=(1, .5, .4), hr=(.10, -.36, .86))
    s2 = D(s1, pel=(.06, 0, .45), pr=(2, 28, 0), hd=(-8, -40, 0), hl=(.50, .24, .14), fr=(.06, -.42, .13), ftr=(24, 12, 0), tor=6.0, kr=(.7, -.7, .5), hr=(.04, -.38, .90), er=(-.8, -.6, -.2), kl=(1, .7, .5))
    s3 = h.kick(D(s2, pel=(.08, 0, .435), pr=(-6, 20, 0), ch=(0, 12, 0), hd=(4, -30, 0), ftr=(0, -10, 0), tor=0.0, kr=(0, -.2, 1)), "r", 1, -.36, 1.08, lat=-.20)
    s3["fr"] = (s3["fr"][0], s3["fr"][1], max(.105, s3["fr"][2]))
    s6 = D(mix(s2, CR, .55), fr=(-.12, -.25, .16), ftr=(26, 34, 0), tor=34.0)
    M["crouch_kick"] = [(0, CR), (1, s1, "io"), (2, D(mix(s2, s3, .45), fr=(.46, -.40, .12)), "in"), (3, s3, "out3"), (4, add(s3, pel=(.01, 0, 0)), "lin"), (5, D(s2, fr=(.46, -.30, .13), kr=(.6, -.4, .9)), "io"), (6, s6, "io"), (7, mix(s6, CR, .7), "io"), (8, CR, "io")]
    # NO AR: direto voador (perna de trás esticada para trás) e martelo de duas mãos
    m1 = D(TUCK, pr=(16, 8, 0), ch=(12, 4, 0), hd=(-20, -12, 0), hr=(.02, -.34, 1.56), er=(-.9, -.6, .1), fr=(.02, -.18, .62), ftr=(8, 30, 0))
    mx = h.punch(D(m1, pel=(.04, 0, 1.08), pr=(-10, 28, 0), ch=(-14, 12, 0), hd=(20, -34, 0), fr=(-.52, -.20, .52), ftr=(10, 74, 0), kr=(.4, -.3, -1), fl=(.22, .16, .68), er=(0, -.6, -.8), **QUEIXO_L), "r", 1, -.42, 1.08)
    M["jump_kick"] = [(0, TUCK), (1, m1, "out"), (2, mix(m1, mx, .5), "in"), (3, mx, "out3"), (5, add(mx, pr=(0, 1, 0)), "lin"), (7, add(mx, pr=(0, 2, 0)), "lin")]
    n1 = D(TUCK, pr=(6, -4, 0), ch=(4, -10, 0), hd=(-4, 0, 0), hr=(.02, -.12, 1.92), er=(.2, -.9, .4), hl=(.06, .04, 1.94), el=(.2, .9, .4))
    nx = D(TUCK, pr=(2, 30, 0), ch=(0, 22, 0), hd=(0, -40, 0), hr=(.72, -.12, 1.26), er=(-.2, -1, -.1), hl=(.74, .02, 1.28), el=(-.2, 1, -.1))
    M["jump_punch"] = [(0, TUCK), (1, n1, "out"), (2, nx, "out3"), (4, add(nx, pr=(0, 1, 0)), "lin"), (6, add(nx, pr=(0, 2, 0)), "lin")]
    # ESPECIAL 1 "Fora do Lugar": a mão entra no casaco, sai com a pistola, mira e leva o coice (dispara no quadro 5)
    t1 = D(G, pel=(-.02, 0, .89), pr=(4, 2, 0), ch=(2, 4, 0), hd=(-2, -8, 0), hr=(.14, -.10, 1.24), er=(-.4, -1, -.1), hl=(.42, .12, 1.40))
    t2 = D(t1, pel=(.0, 0, .90), pr=(16, 0, 0), ch=(10, 0, 0), hd=(-20, 0, 0), hr=(.34, -.24, 1.20), er=(-.6, -.6, -.7), hl=(.26, .18, 1.32))
    t3 = h.punch(D(t2, pel=(.03, 0, .90), pr=(20, -2, 0), ch=(12, 0, 0), hd=(-26, 2, 0), er=(-.1, -.8, -.7), hl=(.06, .24, 1.18), el=(-.8, .5, -.2), fl=(.34, .16, .10)), "r", 1, .02, 1.02)
    t5 = D(add(t3, pel=(-.03, 0, -.006), pr=(3, -5, 0), ch=(2, -4, 0), hd=(-3, 5, 0)), hr=(t3["hr"][0] - .16, t3["hr"][1], t3["hr"][2] + .13), wr=(0, -26, 0))
    t9 = D(t1, hr=(.24, -.16, 1.26))
    M["special"] = [(0, G), (1, t1, "out"), (2, D(t1, hr=(.12, -.08, 1.22)), "io"), (3, t2, "in"), (4, t3, "out3"), (5, add(t3, pel=(.002, 0, 0)), "lin"), (6, t5, "out3"), (7, mix(t5, t3, .5), "io"), (8, mix(t5, t3, .8), "io"), (9, t2, "io"), (10, t9, "io"), (11, mix(t9, G, .7), "io"), (12, G, "io")]
    # ESPECIAL 2 "Interrogatório": esquerda, direita, gancho no corpo, gancho na cabeça e o gancho que levanta (acertos nos quadros 2, 4, 6, 8 e 12)
    A = dict(fl=(.50, .16, .10), pel=(.12, 0, .85), fr=(-.26, -.18, .16), ftr=(16, 42, 0), tor=40.0)
    a1 = D(G, pr=(8, 10, 0), hd=(-6, -16, 0), **A)
    b1 = h.punch(D(a1, pr=(20, 8, 0), ch=(18, 8, 0), hd=(-28, -14, 0), el=(0, .2, -1), **QUEIXO_R), "l", 1, .02, 1.10)
    b2 = h.punch(D(a1, pel=(.15, 0, .84), pr=(-10, 12, 0), ch=(-16, 9, 0), hd=(22, -18, 0), er=(0, -.5, -1), **QUEIXO_L), "r", 1, .02, 1.10)
    b3a = D(a1, pel=(.13, 0, .79), pr=(-14, 16, 0), ch=(-12, 14, 0), hd=(20, -26, 0), hl=(.18, .40, 1.10), el=(-.6, .9, 0), **QUEIXO_R)
    b3 = curvo(h, D(b3a, pel=(.17, 0, .775), pr=(20, 16, 0), ch=(18, 12, 0), hd=(-32, -26, 0)), "l", 1, -.30, .98, lat=.02)
    b4a = D(a1, pel=(.13, 0, .84), pr=(22, 6, 0), ch=(16, 4, 0), hd=(-32, -8, 0), hr=(.16, -.52, 1.42), er=(-.6, -.9, .1), **QUEIXO_L)
    b4 = curvo(h, D(b4a, pel=(.18, 0, .845), pr=(-14, 10, 0), ch=(-18, 8, 0), hd=(28, -16, 0)), "r", 1, .06, .98, lat=.0)
    b5a = D(a1, pel=(.12, 0, .68), pr=(18, 24, 0), ch=(14, 16, 0), hd=(-26, -36, 0), hr=(.14, -.34, .80), er=(-.9, -.5, -.1), ftr=(22, 40, 0), **QUEIXO_L)
    b5b = D(b5a, pel=(.17, 0, .80), pr=(4, 12, 0), ch=(4, 6, 0), hd=(-6, -14, 0), hr=(.50, -.22, 1.06), er=(-.4, -.5, -1))
    b5 = D(b5b, pel=(.21, 0, .965), pr=(-12, -6, 0), ch=(-18, -10, 0), hd=(20, 4, 0), hr=(.60, -.08, 1.90), er=(.4, -.5, -1), fl=(.50, .16, .10), fr=(-.12, -.18, .20), ftr=(8, 56, 0), tor=52.0, hl=(.18, .20, 1.36))
    b6 = add(b5, pel=(-.005, 0, .02), hr=(-.10, .02, .12), hd=(0, 4, 0)); b9 = D(mix(b6, G, .55), hr=(.36, -.20, 1.42))
    M["inter"] = [(0, mix(G, a1, .6), "out"), (1, D(a1, hl=(.36, .12, 1.40)), "out"), (2, b1, "out3"), (3, D(mix(b1, b2, .5), hr=(.34, -.24, 1.42)), "in"), (4, b2, "out3"), (5, b3a, "io"), (6, b3, "out3"), (7, b4a, "io"), (8, b4, "out3"),
                  (9, mix(b4, b5a, .6), "io"), (10, b5a, "io"), (11, b5b, "in"), (12, b5, "out3"), (13, b6, "out"), (14, add(b6, pel=(0, 0, -.006)), "io"), (15, mix(b6, b9, .6), "io"), (16, b9, "io"), (17, mix(b9, G, .6), "io"), (18, G, "io")]
    # ENTRADA: arruma a gravata e levanta a guarda. VITÓRIA: ajeita o punho do casaco, corpo relaxado
    i0 = D(G, pel=(0, 0, .955), pr=(10, 0, 0), ch=(8, 0, 0), hd=(-10, 4, 0), fl=(.11, .15, .10), fr=(-.11, -.17, .10), ftr=(26, 0, 0), tor=0.0, hr=(.05, -.34, .92), er=(-.7, -.7, 0), hl=(.06, .30, .92), el=(-.6, .8, 0))
    i1 = D(i0, hr=(.21, -.07, 1.40), er=(-.1, -1, -.6), hl=(.18, .10, 1.20), el=(-.2, .9, -.5), hd=(-10, -6, 0)); i2 = add(i1, hr=(.01, .02, .05), hd=(6, 8, 0))
    M["intro"] = [(0, i0), (2, i0, "io"), (5, i1, "io"), (7, i2, "io"), (8, i1, "io"), (9, i2, "io"), (11, mix(i2, G, .45), "io"), (13, add(G, pel=(.02, 0, -.02)), "io"), (15, G, "io")]
    v0 = D(i0, pr=(14, 0, 5), ch=(10, -2, -5), hd=(-16, 2, 3), pel=(.02, .03, .955), hl=(.28, .02, 1.16), el=(-.3, .8, -.5), hr=(.30, -.10, 1.12), er=(-.5, -.8, -.3)); v1 = add(v0, hr=(-.07, 0, 0), hl=(.02, 0, .01))
    M["victory"] = [(0, G), (4, i0, "io"), (8, v0, "io"), (10, v1, "io"), (12, v0, "io"), (14, v1, "io"), (18, add(v1, ch=(0, -2, 0), pel=(0, 0, .004)), "io"), (23, v1, "io")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .21, .07, 21.0, 4), "walk_back": andar(G, True, .22, .06, 22.0)}
PROPS = {"special": {"evento": {"lancar": 5}}}


def depois(arm, feitas):
    """a pistola cresce na mão só durante o especial 1 (sai de dentro do casaco no quadro 3 e volta no 10)"""
    import bpy
    pb = arm.pose.bones["pist"]
    for nome in feitas:
        act = bpy.data.actions[nome]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
        for g, e in (((0, .001), (2, .001), (3, .85), (4, 1.0), (9, 1.0), (10, .7), (11, .001), (12, .001)) if nome == "special" else ((0, .001),)):
            pb.scale = (e,) * 3; pb.keyframe_insert("scale", frame=1 + 2 * g, group="pist")
        pb.scale = (1, 1, 1)
