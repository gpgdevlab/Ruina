"""VAELOR, o herdeiro da fenda. Estilo RÁPIDO e agressivo: corpo baixo, ombro à frente, espada de energia arrastada atrás do quadril.
Todo golpe anda para a frente: o pé de trás empurra, a bacia chega antes do ombro e a lâmina vem por último.
r = lado perto da câmera (braço da lâmina, pé de trás). Quadros do jogo (15 fps). Corpo do Morrowen (k 1.06)."""
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = 1.06
G = {"pel": (0.02, 0.0, 0.83), "pr": (14, 12, 0), "ch": (6, 14, 0), "hd": (-6, -22, 0),
     "fr": (-0.36, -0.20, 0.12), "ftr": (24, 18, 0), "kr": (1.0, -0.45, 0.0), "tor": 18.0,
     "fl": (0.40, 0.17, 0.10), "ftl": (-8, 0, 0), "kl": (1.0, 0.25, 0.1), "tol": 0.0,
     "hr": (0.26, -0.36, 0.93), "er": (-0.9, -0.5, 0.0), "hl": (0.46, 0.12, 1.22), "el": (-0.2, 0.5, -0.9),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0}
CR = D(G, pel=(-0.04, 0, 0.50), pr=(12, 22, 0), ch=(6, 18, 0), hd=(-6, -34, 0), fl=(0.34, 0.18, 0.10), kl=(1, .3, .45), fr=(-0.36, -0.21, 0.145), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0,
       hr=(0.20, -0.40, 0.66), hl=(0.46, 0.12, 0.92))
TUCK = D(G, pel=(0, 0, 1.08), pr=(12, 22, 0), ch=(6, 18, 0), hd=(-6, -34, 0), fl=(0.24, 0.17, 0.66), ftl=(-6, 30, 0), kl=(1, .2, .7), fr=(-0.14, -0.20, 0.56), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0,
         hr=(0.22, -0.38, 1.16), hl=(0.46, 0.12, 1.42))


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=1.1)
    # SOCO FRACO: a mão livre abre caminho, seca, com o passo curto do pé da frente
    ja = add(G, pel=(-.01, 0, -.02), hl=(-.10, 0, -.03))
    js = h.punch(D(G, pel=(.11, 0, .805), pr=(16, 14, 0), ch=(12, 10, 0), hd=(-16, -20, 0), fl=(.47, .17, .10), el=(0, .2, -1), twl=-30.0, fr=(-.34, -.20, .13), ftr=(22, 26, 0), tor=26.0), "l", 1, .03, 1.12)
    jo = h.punch(add(js, pel=(.015, 0, -.005)), "l", 1, .01, 1.12)
    M["jab"] = [(0, G), (1, ja, "out"), (2, js, "out3"), (3, jo, "lin"), (4, mix(jo, G, .55), "io"), (5, mix(jo, G, .9), "io"), (6, G, "io")]
    # DIRETO "Talho": a lâmina sai de trás do quadril, passa por cima e desce em frente; o quadril vira antes do ombro
    c1 = D(G, pel=(-.03, 0, .80), pr=(20, 10, 0), ch=(12, 8, 0), hd=(-20, -16, 0), hr=(-.26, -.42, 1.08), er=(-.8, -.6, .3), hl=(.50, .08, 1.18))
    c2 = D(c1, pel=(.10, 0, .79), pr=(8, 12, 0), ch=(14, 6, 0), hd=(-14, -14, 0), fl=(.58, .17, .15), ftl=(-8, -8, 0), hr=(.00, -.42, 1.56), er=(-.6, -.8, .2), hl=(.40, .16, 1.12))
    c3 = h.punch(D(c2, pel=(.22, 0, .765), pr=(-4, 18, 0), ch=(-6, 12, 0), hd=(8, -24, 0), fl=(.62, .17, .10), ftl=(-8, 0, 0), fr=(-.30, -.20, .17), ftr=(14, 46, 0), tor=44.0,
                   er=(0, -.4, -1), hl=(.14, .28, 1.00), el=(-.8, .5, -.2)), "r", 1, .05, 1.12)
    c4 = h.punch(add(c3, pel=(.03, 0, -.02), pr=(0, 4, 0), ch=(0, 4, 0), hd=(0, -6, 0)), "r", 1, -.30, 1.12)
    c4 = D(c4, wr=(0, 48, 0))
    c5 = D(mix(c4, G, .35), hr=(.46, -.34, .80), er=(-.6, -.7, -.2), fl=(.60, .17, .10)); c6 = D(mix(c4, G, .68), hr=(.34, -.37, .86), fl=(.50, .17, .14))
    M["cross"] = [(0, G), (1, c1, "out"), (2, c2, "io"), (3, mix(c2, c3, .5), "in"), (4, c3, "out3"), (5, c4, "out"), (6, add(c4, pel=(.005, 0, -.004)), "lin"), (7, c5, "io"), (8, c6, "io"),
                  (9, mix(c6, G, .7), "io"), (10, G, "io")]
    # CHUTE FRACO "Calcanhar": joelho sobe com a bacia e a sola empurra a barriga
    k1 = D(G, pel=(.10, 0, .83), pr=(8, 8, 0), ch=(6, 8, 0), hd=(-6, -14, 0), fr=(-.14, -.20, .30), ftr=(10, 46, 0), tor=20.0, kr=(1, -.3, .4))
    k2 = D(k1, pel=(.22, 0, .88), pr=(0, -6, 0), ch=(2, 4, 0), hd=(-2, 2, 0), fr=(.36, -.19, .72), ftr=(0, -10, 0), tor=0.0, kr=(.8, -.1, 1), hr=(.12, -.42, .96), hl=(.46, .16, 1.28))
    k3 = h.kick(D(k2, pel=(.28, 0, .88), pr=(-4, -20, 0), ch=(0, 2, 0), hd=(4, 16, 0), ftr=(0, -62, 0), kr=(0, -.1, 1), hr=(-.06, -.46, .98), er=(-1, -.5, 0), hl=(.36, .18, 1.28)), "r", 1, .02, 1.08, lat=-.18)
    k4 = h.kick(add(k3, pel=(.03, 0, -.008), pr=(0, 4, 0), hd=(0, -3, 0)), "r", 1, -.02, 1.08, lat=-.18)
    k6 = D(k2, pel=(.18, 0, .85), fr=(.12, -.20, .42), ftr=(4, 20, 0)); k7 = D(mix(k6, G, .6), fr=(-.22, -.20, .18), ftr=(22, 36, 0), tor=30.0)
    M["kick_front"] = [(0, G), (1, k1, "io"), (2, k2, "out"), (3, k3, "out3"), (4, k4, "lin"), (5, D(k2, fr=(.40, -.19, .58)), "io"), (6, k6, "io"), (7, k7, "io"), (8, mix(k7, G, .75), "io"), (9, G, "io")]
    # CHUTE FORTE "Arrasto": a perna de trás varre de baixo até o queixo, o tronco cai para trás e a lâmina equilibra
    q1 = D(G, pel=(-.02, 0, .79), pr=(16, 16, 0), ch=(10, 12, 0), hd=(-16, -26, 0), hr=(.10, -.40, .92), hl=(.48, .10, 1.14))
    q2 = D(q1, pel=(.16, 0, .82), pr=(8, 8, 0), ch=(8, 6, 0), hd=(-10, -12, 0), fl=(.46, .17, .10), ftl=(-26, 0, 0), fr=(-.22, -.26, .26), ftr=(18, 50, 0), tor=20.0, kr=(.9, -.5, .1))
    q3 = D(q2, pel=(.30, 0, .88), pr=(0, -4, 0), ch=(2, 0, 0), hd=(-2, 2, 0), fr=(.14, -.34, .50), ftr=(4, 44, 0), tor=0.0, kr=(1, -.4, .5), hr=(.04, -.46, 1.02), hl=(.50, .16, 1.28))
    q4 = h.kick(D(q3, pel=(.34, 0, .91), pr=(-4, -14, 0), ch=(0, -2, 0), hd=(2, 10, 0), kr=(.5, -.3, 1), ftr=(0, 26, 0), hr=(-.12, -.48, 1.02), er=(-1, -.5, 0)), "r", 1, .18, .92, lat=-.28)
    q5 = h.kick(D(q4, pel=(.36, 0, .925), pr=(-6, -26, 0), ch=(-2, -4, 0), hd=(6, 24, 0), kr=(0, -.2, 1), ftr=(-4, 4, 0), hr=(-.34, -.46, 1.00), hl=(.30, .20, 1.34)), "r", .74, .70, 1.08, lat=-.21)
    q6 = h.kick(add(q5, pel=(.01, 0, -.005), pr=(0, 3, 0), hd=(0, -3, 0)), "r", .82, .60, 1.08, lat=-.20)
    q7 = D(q6, pel=(.32, 0, .87), pr=(-2, -4, 0), ch=(2, 2, 0), hd=(-2, 0, 0), fr=(.58, -.20, .46), ftr=(0, 16, 0), kr=(1, -.2, .7), hr=(-.02, -.44, .98), hl=(.42, .16, 1.26))
    q8 = D(q7, pel=(.22, 0, .84), pr=(6, 6, 0), ch=(4, 8, 0), hd=(-6, -12, 0), fr=(.16, -.22, .27), ftr=(10, 32, 0), kr=(1, -.35, .4), hr=(.12, -.40, .94))
    q9 = D(q8, pel=(.11, 0, .83), fr=(-.18, -.22, .19), ftr=(24, 38, 0), tor=32.0, kr=(1, -.5, .1), ftl=(-18, 0, 0), hr=(.20, -.38, .93))
    M["kick_round"] = [(0, G), (1, q1, "io"), (2, q2, "io"), (3, q3, "in"), (4, q4, "lin"), (5, q5, "out3"), (6, q6, "lin"), (7, q7, "io"), (8, q8, "io"), (9, q9, "io"),
                       (10, D(mix(q9, G, .6), fr=(-.34, -.20, .125)), "out"), (11, mix(q9, G, .88), "io"), (12, G, "io")]
    # AGACHADO: corte curto por baixo e rasteira
    p1 = D(CR, pel=(-.06, 0, .49), pr=(18, 20, 0), ch=(10, 14, 0), hd=(-16, -28, 0), hr=(-.10, -.42, .74), er=(-1, -.5, .2))
    p2 = h.punch(D(CR, pel=(.07, 0, .50), pr=(-2, 24, 0), ch=(-6, 12, 0), hd=(8, -32, 0), er=(0, -.4, -1), hl=(.26, .20, .84), fr=(-.34, -.21, .17), ftr=(18, 54, 0), tor=52.0), "r", 1, -.02, 1.12)
    p2 = D(p2, wr=(0, 58, 0))
    p3 = h.punch(add(p2, pel=(.015, 0, -.006)), "r", 1, -.10, 1.12)
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, p3, "lin"), (4, D(mix(p3, CR, .5), hr=(.42, -.38, .70)), "io"), (5, mix(p3, CR, .9), "io"), (6, CR, "io")]
    s1 = D(CR, pel=(.0, 0, .47), pr=(12, 28, 0), ch=(8, 16, 0), hd=(-12, -38, 0), hl=(.50, .20, .46), el=(-.5, .7, 0), kl=(1, .5, .4), hr=(.06, -.44, .70))
    s2 = D(s1, pel=(.08, 0, .45), pr=(2, 30, 0), hd=(-8, -42, 0), hl=(.54, .24, .17), fr=(.06, -.44, .14), ftr=(24, 14, 0), tor=8.0, kr=(.7, -.7, .5), hr=(-.10, -.46, .72), er=(-1, -.4, .2),
           kl=(1, .7, .5), fistl=0.0, clawl=1.0)
    s3 = h.kick(D(s2, pel=(.11, 0, .435), pr=(-6, 24, 0), ch=(0, 14, 0), hd=(4, -36, 0), ftr=(0, -8, 0), tor=0.0, kr=(0, -.2, 1), hr=(-.20, -.46, .70)), "r", 1, -.36, 1.08, lat=-.22)
    s3["fr"] = (s3["fr"][0], s3["fr"][1], max(.115, s3["fr"][2]))
    s4 = add(s3, pel=(.015, 0, -.004)); s5 = D(s2, fr=(.50, -.30, .14), kr=(.6, -.4, .9)); s6 = D(mix(s2, CR, .55), fr=(-.12, -.27, .17), ftr=(26, 34, 0), tor=34.0, fistl=1.0, clawl=0.0)
    M["crouch_kick"] = [(0, CR), (1, s1, "io"), (2, s2, "in"), (3, D(mix(s2, s3, .55), fr=(.60, -.38, .13)), "lin"), (4, s3, "out3"), (5, s4, "lin"), (6, s5, "io"), (7, s6, "io"), (8, mix(s6, CR, .7), "io"), (9, CR, "io")]
    # NO AR: pé em diagonal e talho de cima para baixo
    m1 = D(TUCK, pr=(6, 10, 0), ch=(4, 12, 0), hd=(-4, -20, 0), fr=(.24, -.20, .76), ftr=(4, 0, 0), kr=(.8, -.2, .9), hr=(.06, -.44, 1.16))
    mx = h.kick(D(m1, pel=(.03, 0, 1.08), pr=(-4, -10, 0), ch=(0, 2, 0), hd=(4, 4, 0), ftr=(0, -28, 0), kr=(0, -.1, 1), hr=(-.22, -.46, 1.24), er=(-1, -.5, 0), hl=(.38, .16, 1.44),
                  fl=(.14, .17, .70), kl=(1, .2, .9)), "r", 1, -.60, 1.08, lat=-.19)
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mx, "out"), (4, add(mx, pr=(0, 1, 0)), "lin"), (6, add(mx, pr=(0, 2, 0)), "lin")]
    n1 = D(TUCK, pr=(10, 4, 0), ch=(8, -4, 0), hd=(-8, -4, 0), hr=(-.12, -.36, 1.84), er=(-.4, -.9, .3))
    nx = h.punch(D(TUCK, pel=(.02, 0, 1.08), pr=(0, 26, 0), ch=(-4, 22, 0), hd=(4, -38, 0), er=(0, -.7, -.6), hl=(.10, .22, 1.24), el=(-.8, .5, -.2)), "r", 1, -.42, 1.12)
    nx = D(nx, wr=(0, 38, 0))
    M["jump_punch"] = [(0, TUCK), (1, n1, "out"), (2, nx, "out3"), (4, add(nx, pr=(0, 1, 0)), "lin"), (6, add(nx, pr=(0, 2, 0)), "lin")]
    # ESPECIAL 1 "Corte de Energia": carrega atrás do ombro, desce a espada com o corpo inteiro e o corte se solta da lâmina no quadro 5
    a1 = D(G, pel=(-.07, 0, .79), pr=(22, 8, 0), ch=(14, 6, 0), hd=(-24, -12, 0), hr=(-.36, -.40, 1.10), er=(-.6, -.7, .4), hl=(.50, .06, 1.22))
    a2 = D(a1, pel=(-.10, 0, .775), hr=(-.42, -.38, 1.20), ch=(16, 4, 0), hd=(-26, -8, 0))
    a3 = D(a2, wr=(0, -45, 0), pel=(.08, 0, .78), pr=(6, 12, 0), ch=(14, 8, 0), hd=(-14, -16, 0), fl=(.60, .17, .14), ftl=(-8, -8, 0), hr=(-.16, -.46, 1.24), hl=(.40, .18, 1.12))
    ax = h.punch(D(a3, wr=(0, 8, 0), pel=(.22, 0, .75), pr=(-6, 18, 0), ch=(-8, 14, 0), hd=(10, -28, 0), fl=(.62, .17, .10), ftl=(-8, 0, 0), fr=(-.32, -.20, .17), ftr=(14, 48, 0), tor=46.0,
                   er=(0, -.5, -.8), hl=(-.08, .28, 1.00), el=(-.9, .4, 0)), "r", 1, .06, 1.10)
    ao = h.punch(add(ax, pel=(.03, 0, -.025), pr=(0, 5, 0), ch=(0, 6, 0), hd=(0, -8, 0)), "r", 1, -.42, 1.10)
    ao = D(ao, wr=(0, 40, 0))
    ap = D(ao, wr=(0, -8, 0), pel=(.24, 0, .73), hr=(.40, -.40, .58), er=(-.4, -.8, .1)); aq = D(mix(ap, G, .5), hr=(.26, -.42, .72), fl=(.54, .17, .13))
    M["special"] = [(0, G), (1, a1, "io"), (2, a2, "out"), (3, add(a2, pel=(-.005, 0, -.006)), "lin"), (4, a3, "in"), (5, ax, "out3"), (6, ao, "out"), (7, ap, "out"), (8, add(ap, pel=(0, 0, -.006)), "lin"),
                    (10, aq, "io"), (12, mix(aq, G, .65), "io"), (13, G, "io")]
    # ESPECIAL 2 "Ascensão Rubra": afunda, o corpo inteiro estica atrás da lâmina e sobe; cai agachado
    u1 = D(CR, pel=(.02, 0, .50), pr=(20, 26, 0), ch=(12, 18, 0), hd=(-16, -38, 0), hr=(-.16, -.44, .48), er=(-.8, -.7, .1), hl=(.46, .10, .94))
    u1 = D(u1, wr=(0, -62, 0))
    u2 = D(G, pel=(.10, 0, .92), pr=(0, 6, 0), ch=(0, 2, 0), hd=(0, -8, 0), fr=(-.22, -.20, .16), ftr=(12, 50, 0), tor=40.0, fl=(.28, .17, .14), hr=(.56, -.28, 1.30), er=(.2, -.8, -.6), hl=(.18, .24, 1.14), el=(-.8, .5, -.2))
    u3 = D(u2, pel=(.08, 0, 1.12), pr=(-6, -8, 0), ch=(-6, -8, 0), hd=(8, -2, 0), fl=(.34, .15, .80), ftl=(-6, 36, 0), kl=(1, .2, .9), fr=(-.10, -.18, .26), ftr=(8, 62, 0), tor=10.0, kr=(1, -.2, .1),
           hr=(.46, -.26, 1.98), er=(.6, -.7, -.2), hl=(-.06, .28, 1.28))
    u4 = D(u3, pr=(-2, -12, 0), ch=(-2, -10, 0), hd=(4, 2, 0), hr=(.10, -.34, 2.10), er=(.2, -1, .1)); u5 = D(TUCK, pr=(6, 8, 0), ch=(4, 8, 0), hd=(-4, -16, 0), hr=(-.06, -.46, 1.50), er=(-.5, -.9, 0))
    M["ascensao"] = [(0, mix(G, u1, .5)), (1, u1, "out"), (2, u2, "in"), (3, u3, "out3"), (5, u4, "out"), (8, u5, "io"), (11, mix(u5, TUCK, .8), "io"), (13, TUCK, "io")]
    uc = D(CR, pel=(0, 0, .48), hr=(.06, -.42, .62), hl=(.40, .18, .70))
    M["ascensao_cai"] = [(0, uc), (2, add(uc, pel=(0, 0, -.02)), "out"), (5, mix(uc, G, .5), "io"), (7, G, "io")]
    # ENTRADA: lâmina apoiada no chão, ergue a cabeça e arranca. VITÓRIA: lâmina no ombro
    i0 = D(G, pel=(0, 0, .90), pr=(10, 6, 0), ch=(8, 16, 0), hd=(-8, 16, 0), fl=(.18, .18, .10), fr=(-.16, -.20, .10), ftr=(26, 0, 0), tor=0.0, hr=(.34, -.38, .74), er=(-.6, -.8, .1), hl=(.06, .30, .88), el=(-.5, .8, 0))
    i1 = D(i0, ch=(8, 0, 0), hd=(-10, -12, 0)); i2 = D(i1, pel=(-.02, 0, .88), hr=(-.10, -.50, 1.34), er=(-.6, -.9, .1), hl=(.30, .24, 1.10))
    M["intro"] = [(0, i0), (4, add(i0, ch=(0, 2, 0), pel=(0, 0, -.01)), "io"), (8, i1, "io"), (11, i2, "io"), (12, i2, "lin"), (14, D(mix(i2, G, .6), fl=(.32, .17, .15)), "io"), (16, G, "io")]
    v1 = D(i1, pel=(0, 0, .92), hr=(.12, -.36, 1.50), er=(.1, -.9, -.6), hl=(.04, .34, .92), el=(-.5, .9, 0), hd=(-10, -4, 0), ch=(8, -4, 0))
    M["victory"] = [(0, G), (4, mix(G, i1, .7), "io"), (7, i2, "io"), (12, v1, "io"), (17, add(v1, ch=(0, -3, 0), hd=(0, -3, 0), pel=(0, 0, .004)), "io"), (22, v1, "io")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .25, .08, 22.0, 6), "walk_back": andar(G, True, .25, .07, 24.0)}
PROPS = {"special": {"evento": {"lancar": 5}}, "ascensao": {"chao": "livre"}}


def depois(arm, feitas):
    """a chama da espada nunca para: comprimento e largura mudam a cada quadro do jogo; nos golpes ela estica"""
    import bpy
    comp = (1.0, 1.10, .94, 1.14, 1.02, 1.17, .96, 1.07); larg = (1.0, .90, 1.08, .94, 1.12, .88, 1.04, .96)
    forte = {"cross": (3, 6), "special": (4, 8), "ascensao": (1, 9), "crouch_punch": (1, 4), "jump_punch": (1, 6)}
    pb = arm.pose.bones["chama"]
    for nome in feitas:
        act = bpy.data.actions[nome]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
        n = int(round(act.frame_range[1])); a, b = forte.get(nome, (99, 99)); volta = nome in ("idle", "crouch", "walk_fwd", "walk_back"); ult = (n - 1) // 2
        for g in range(ult + 1):
            i = g % 8 if not (volta and g == ult) else 0; e = 1.22 if a <= g <= b else 1.0; la = .55 if nome == "knockdown" and g > 8 else 1.0
            pb.scale = (larg[i] * la, comp[i] * e * la, larg[i] * la); pb.keyframe_insert("scale", frame=1 + 2 * g, group="chama")
        pb.scale = (1, 1, 1)
