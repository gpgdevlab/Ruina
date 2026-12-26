"""TILDE, a calígrafa. Luta como pinta: de pé, corpo reto, passo curto, e uma mão sempre guardada atrás das costas. Quem trabalha é o braço inteiro,
do ombro ao punho; quando uma mão sai para o traço, a outra vai para trás. A mão nunca abre em lâmina: os dedos ficam juntos e curvos, como quem
segura um pincel. l = braço da frente (longe da câmera), r = o de trás. Quem lê é o punho_poses.py, com "novo"."""
import math
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = .96
PINCEL = {"fist": .72, "claw": .15, "fistl": .72, "fistr": .72, "clawl": .15, "clawr": .15}
TRAS_R = dict(hr=(-.185, -.045, 1.03), er=(-.75, -.95, .05)); TRAS_L = dict(hl=(-.175, .045, 1.03), el=(-.75, .95, .05))      # mão guardada nas costas
G = {"pel": (-0.03, 0.0, 0.825), "pr": (14, -2, 0), "ch": (8, 1, 0), "hd": (-20, -1, 0),
     "fl": (0.21, 0.13, 0.10), "ftl": (-8, 0, 0), "kl": (1.0, 0.22, 0.1), "tol": 0.0, "fr": (-0.24, -0.16, 0.11), "ftr": (28, 12, 0), "kr": (1.0, -0.45, 0.0), "tor": 12.0,
     "hl": (0.35, 0.08, 1.22), "el": (-0.15, 0.45, -1.0), **TRAS_R,
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0, **PINCEL}
CR = D(G, pel=(-.07, 0, .47), pr=(14, 10, 0), ch=(8, 6, 0), hd=(-20, -12, 0), fl=(.23, .16, .10), kl=(1, .3, .5), fr=(-.32, -.19, .13), ftr=(26, 44, 0), kr=(1, -.5, -.6), tor=44.0, hl=(.40, .10, .84), hr=(-.27, -.045, .70))
TUCK = D(G, pel=(0, 0, .98), pr=(12, 12, 0), ch=(8, 8, 0), hd=(-18, -18, 0), fl=(.20, .15, .58), ftl=(-6, 30, 0), kl=(1, .2, .7), fr=(-.12, -.17, .48), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0, hl=(.40, .10, 1.28), hr=(-.21, -.05, 1.16))


def moves(h):
    M = comuns(h, G, CR, TUCK, K)
    # GUARDA: a mão da frente desenha um til pequeno no ar, sem parar
    I = [(0, G)]
    for f in range(2, 16, 2): w = f / 16 * 2 * math.pi; I.append((f, add(G, pel=(.004 * math.sin(w), 0, -.007 + .007 * math.cos(w)), ch=(1.5 * math.sin(w), 0, 0), hd=(-1.5 * math.sin(w), 0, 0), hl=(.036 * math.sin(w), 0, .026 * math.sin(2 * w)), hr=(0, 0, -.006 + .006 * math.cos(w))), "io"))
    M["idle"] = I + [(16, G, "io")]
    # DEFESA: o antebraço pintado sobe na frente do rosto; a outra mão nem sai das costas
    bk = D(G, pel=(-.07, 0, .81), pr=(16, 4, 0), ch=(8, 6, 0), hd=(-22, -10, 0), hl=(.30, .02, 1.44), el=(.45, .35, -1), fistl=1., clawl=0.); M["block"] = [(0, mix(G, bk, .55), "out"), (1, mix(G, bk, .92), "out"), (2, bk, "io")]
    cb = D(CR, pel=(-.09, 0, .46), hl=(.30, .03, 1.03), el=(.45, .35, -1), fistl=1., clawl=0.); M["crouch_block"] = [(0, mix(CR, cb, .55), "out"), (1, mix(CR, cb, .92), "out"), (2, cb, "io")]
    # SOCO FRACO "Ponto": a mão da frente pinga, curta, com o pulso caindo no fim
    j0 = add(G, pel=(-.012, 0, 0), hl=(-.13, .01, .06)); j1 = h.punch(D(G, pel=(.045, 0, .815), pr=(4, 4, 0), ch=(-2, 4, 0), hd=(0, -7, 0), fl=(.31, .14, .10), fr=(-.26, -.17, .135), ftr=(22, 30, 0), tor=28.0, el=(0, .4, -1)), "l", 1, .02, 1.0, lat=.04)
    j2 = h.punch(add(j1, pel=(.012, 0, -.003)), "l", 1, -.05, 1.0, lat=.04); M["jab"] = [(0, G), (1, j0, "out"), (2, j1, "out3"), (3, j2, "lin"), (4, mix(j2, G, .55), "io"), (5, mix(j2, G, .9), "io"), (6, G, "io")]
    # DIRETO "Traço de Cima": as mãos trocam de lugar. A de trás sai das costas, passa por cima do ombro e desce cortando
    c1 = D(G, pel=(-.06, 0, .83), pr=(20, -5, 0), ch=(14, -5, 0), hd=(-32, 2, 0), hr=(-.17, -.36, 1.50), er=(-.7, -.8, .1), hl=(.36, .10, 1.12)); c2 = D(c1, pel=(-.05, 0, .84), hr=(-.02, -.33, 1.70), er=(-.4, -.9, .3), hl=(.20, .16, 1.04))
    c3 = h.punch(D(G, pel=(.11, 0, .80), pr=(-20, 9, 0), ch=(-20, 6, 0), hd=(38, -12, 0), fl=(.42, .14, .10), fr=(-.27, -.17, .16), ftr=(18, 44, 0), tor=42.0, er=(0, -.7, -.7), **TRAS_L), "r", 1, .10, .97, lat=-.10)
    c4 = h.punch(add(c3, pel=(.022, 0, -.012), pr=(-2, 5, 0), ch=(0, 3, 0), hd=(0, -6, 0)), "r", 1, -.34, .96, lat=-.07); c5 = D(mix(c4, G, .28), hr=(.34, -.18, .82), er=(-.2, -.9, -.3)); c6 = D(mix(c4, G, .65), hr=(.04, -.34, .90), er=(-.6, -.9, 0), hl=(.10, .16, 1.04))
    M["cross"] = [(0, G), (2, c1, "io"), (3, c2, "io"), (4, D(mix(c2, c3, .5), hr=(.25, -.27, 1.55), er=(.5, -.8, .1)), "in"), (5, c3, "lin"), (6, c4, "out"), (7, add(c4, pr=(0, 1, 0)), "lin"), (9, c5, "io"), (11, c6, "io"), (13, G, "io")]
    # CHUTE FRACO "Vírgula": o pé da frente pica a canela e se recolhe em curva
    k1 = D(G, pel=(-.05, 0, .84), pr=(18, -4, 0), hd=(-24, 0, 0), fl=(.13, .14, .40), ftl=(-6, 28, 0), kl=(1, .1, .6), fr=(-.13, -.16, .105), ftr=(26, 0, 0), tor=0.0); k2 = h.kick(D(k1, pel=(-.02, 0, .83), pr=(16, -10, 0), hd=(-22, 6, 0), ftl=(-4, -6, 0), hl=(.30, .12, 1.12)), "l", 1, -.44, 1.0, lat=.06)
    k3 = add(k2, pel=(.012, 0, 0)); M["kick_front"] = [(0, G), (1, mix(G, k1, .6), "io"), (2, k1, "out"), (3, k2, "out3"), (4, k3, "lin"), (5, D(mix(k3, k1, .5), fl=(.42, .13, .34)), "io"), (6, D(k1, fl=(.26, .13, .30)), "io"), (8, mix(D(k1, fl=(.24, .13, .13)), G, .6), "io"), (10, G, "io")]
    # CHUTE FORTE "Volta": a perna de trás abre um arco por fora, passa na altura do rosto e desce do outro lado. A saia desenha a volta
    q1 = D(G, pel=(.03, 0, .83), pr=(24, 2, 0), ch=(10, 2, 0), hd=(-34, -2, 0), fr=(-.12, -.19, .20), ftr=(20, 34, 0)); q2 = D(q1, pel=(.07, 0, .87), pr=(26, -6, 0), fl=(.22, .13, .105), ftl=(-26, 4, 0), fr=(.10, -.36, .56), ftr=(6, 20, 0), tor=0.0, kr=(1, -.7, .5), hl=(.26, .22, 1.10))
    q3 = h.kick(D(q2, pel=(.09, 0, .90), pr=(30, -18, 0), ch=(10, -2, 0), hd=(-36, 14, 0), ftl=(-34, 12, 0), tol=12.0, ftr=(-6, -40, 0), kr=(.2, -.5, 1), hl=(.14, .30, 1.16), el=(-.5, .8, -.4)), "r", .86, .44, 1.0, lat=-.42)
    q4 = h.kick(D(q3, pel=(.11, 0, .90), pr=(16, -21, 0), hd=(-22, 16, 0), ftr=(-4, -30, 0)), "r", .90, .56, 1.02, lat=-.12); q5 = h.kick(D(q4, pel=(.12, 0, .89), pr=(-2, -15, 0), hd=(0, 10, 0), ftr=(6, -14, 0)), "r", .96, .34, 1.0, lat=.10)
    q6 = D(q5, pel=(.13, 0, .85), pr=(-6, -2, 0), hd=(8, -2, 0), ftl=(-22, 4, 0), tol=0.0, fr=(.46, .00, .42), ftr=(10, 6, 0), kr=(1, 0, .5)); q7 = D(mix(q6, G, .5), fr=(.22, -.14, .20), ftr=(16, 14, 0))
    M["kick_round"] = [(0, G), (1, mix(G, q1, .7), "io"), (3, q2, "io"), (4, q3, "in"), (5, q4, "lin"), (6, q5, "lin"), (7, add(q5, fr=(-.02, .03, -.06)), "lin"), (9, q6, "io"), (10, q7, "io"), (12, D(mix(q7, G, .8), fr=(-.12, -.17, .17)), "io"), (14, G, "io")]
    # AGACHADA: a mão de trás risca o chão na frente do pé do rival; e a perna apaga a linha
    p1 = D(CR, pel=(-.08, 0, .475), pr=(22, 8, 0), ch=(14, 4, 0), hd=(-34, -8, 0), hr=(-.10, -.40, .78), er=(-.7, -.8, .1)); p2 = D(CR, pel=(.05, 0, .455), pr=(-12, 26, 0), ch=(-16, 14, 0), hd=(26, -34, 0), fl=(.36, .16, .10), fr=(-.32, -.20, .16), ftr=(18, 52, 0), tor=50.0, hr=(.70, -.10, .50), er=(0, -.9, -.4), hl=(-.20, .05, .70), el=(-.75, .95, .05))
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, add(p2, hr=(.012, .05, -.02)), "lin"), (4, D(mix(p2, CR, .5), hr=(.26, -.26, .60)), "io"), (5, D(mix(p2, CR, .85), hr=(-.06, -.34, .66)), "io"), (6, CR, "io")]
    s1 = D(CR, pel=(-.05, 0, .43), pr=(22, 24, 0), ch=(10, 14, 0), hd=(-30, -32, 0), hl=(.32, .24, .15), el=(-.3, 1, .2), fr=(-.12, -.28, .22), ftr=(16, 40, 0), kr=(1, -.6, .3)); s2 = h.kick(D(s1, pel=(-.03, 0, .38), pr=(26, 6, 0), ch=(12, 6, 0), hd=(-36, -8, 0), hl=(.06, .38, .12), el=(-.6, .8, .3), ftr=(-20, -30, 0), kr=(.4, -.5, 1)), "r", 1, -.32, 1.0, lat=-.24)
    s3 = add(s2, fr=(.012, .06, 0), pel=(.015, 0, 0)); s4 = D(mix(s3, CR, .5), fr=(.30, -.22, .15), ftr=(6, 0, 0), kr=(1, -.5, .5)); M["crouch_kick"] = [(0, CR), (1, mix(CR, s1, .6), "io"), (2, s1, "out"), (4, s2, "out3"), (5, s3, "lin"), (6, add(s3, fr=(-.01, .04, 0)), "lin"), (8, s4, "io"), (9, D(mix(s4, CR, .7), fr=(-.14, -.22, .16)), "io"), (11, CR, "io")]
    # GANCHO "Til": a mão de trás mergulha, sobe em curva e termina com o pulso caído, no alto. Nunca com o punho fechado no ar
    u1 = D(CR, pel=(-.02, 0, .47), pr=(22, 18, 0), ch=(14, 10, 0), hd=(-34, -24, 0), hr=(-.06, -.38, .52), er=(-.7, -.8, .1)); u2 = D(CR, pel=(.07, 0, .62), pr=(4, 16, 0), ch=(-2, 10, 0), hd=(-2, -20, 0), hr=(.46, -.28, .66), er=(-.1, -.9, -.4), hl=(.10, .20, .86), el=(-.7, .8, -.1))
    u3 = D(G, pel=(.13, 0, .87), pr=(-12, 0, 0), ch=(-14, -2, 0), hd=(24, -2, 0), fl=(.37, .14, .105), fr=(-.18, -.17, .18), ftr=(16, 50, 0), tor=48.0, hr=(.52, -.14, 1.18), er=(.1, -.9, -.5), **TRAS_L); u4 = D(u3, pel=(.145, 0, .905), pr=(-16, -7, 0), ch=(-16, -7, 0), hd=(30, 8, 0), hr=(.27, -.13, 1.66), er=(1, -.6, -.1), wr=(0, 40, 0))
    u5 = add(u4, hr=(-.03, .02, .02)); M["gancho"] = [(0, mix(CR, u1, .5)), (1, u1, "out"), (2, u2, "in"), (3, u3, "lin"), (4, u4, "out"), (5, u5, "lin"), (6, D(mix(u5, G, .3), hr=(.30, -.26, 1.40)), "io"), (7, D(mix(u5, G, .55), hr=(.12, -.36, 1.16), er=(-.4, -.9, 0)), "lin"), (8, D(mix(u5, G, .8), hr=(-.08, -.30, 1.04), er=(-.7, -.9, 0)), "lin"), (10, G, "io")]
    # NO AR: um pé só, comprido, como quem pisa do último degrau; e o braço que desce riscando de cima a baixo
    m1 = D(TUCK, pr=(18, 6, 0), hd=(-24, -12, 0), fl=(.24, .14, .66), ftl=(-4, 10, 0), kl=(1, .1, .8)); mx = h.kick(D(m1, pel=(.02, 0, .98), pr=(18, -4, 0), hd=(-24, -4, 0), ftl=(-4, -4, 0), kl=(.3, .1, 1), fr=(-.06, -.17, .60), ftr=(10, 56, 0), kr=(1, -.3, .5), hl=(.28, .20, 1.24)), "l", 1, -.62, 1.02, lat=.06)
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mx, "out"), (4, add(mx, pr=(0, 1, 0)), "lin"), (6, add(mx, pr=(0, 2, 0)), "lin"), (7, add(mx, pr=(0, 2, 0)), "lin")]
    n1 = D(TUCK, pr=(20, 0, 0), ch=(14, -6, 0), hd=(-32, 0, 0), hr=(-.10, -.32, 1.66), er=(-.6, -.8, .2)); nx = D(TUCK, pel=(.02, 0, .98), pr=(-14, 26, 0), ch=(-16, 16, 0), hd=(28, -34, 0), hr=(.58, -.10, .98), er=(.1, -.9, -.3), hl=(-.18, .06, 1.12), el=(-.75, .95, .05))
    M["jump_punch"] = [(0, TUCK), (1, n1, "out"), (2, D(mix(n1, nx, .5), hr=(.36, -.26, 1.60)), "in"), (3, nx, "out3"), (6, add(nx, pr=(0, 1, 0), hr=(-.03, 0, -.05)), "lin"), (9, add(nx, pr=(0, 2, 0), hr=(-.08, .02, -.09)), "lin")]
    # corridas: desliza de corpo reto, com as duas mãos nas costas
    d1 = D(G, pel=(.10, 0, .75), pr=(8, 13, 0), ch=(4, 6, 0), hd=(-12, -14, 0), fl=(.40, .14, .14), ftl=(-6, -6, 0), fr=(-.42, -.17, .20), ftr=(16, 58, 0), tor=52.0, **D(TRAS_L, hl=(-.10, .045, .98)), **D(TRAS_R, hr=(-.13, -.045, .95))); d2 = D(d1, pel=(.10, 0, .78), fl=(.24, .14, .12), fr=(-.10, -.17, .26), ftr=(10, 40, 0), tor=10.0, kr=(1, -.3, .4))
    M["dash_fwd"] = [(0, D(mix(G, d1, .7), hl=(.16, .24, 1.04), el=(-.6, .9, -.2))), (1, d1, "out"), (2, d2, "lin"), (3, D(mix(d2, G, .5), hl=(.16, .24, 1.06), el=(-.6, .9, -.2)), "io")]
    b1 = D(G, pel=(-.12, 0, .80), pr=(18, -5, 0), ch=(8, 2, 0), hd=(-24, 0, 0), fl=(.22, .14, .20), ftl=(-6, 12, 0), fr=(-.38, -.17, .12), ftr=(26, 6, 0), tor=8.0, hl=(.34, .10, 1.22)); b2 = D(b1, pel=(-.08, 0, .82), fl=(.08, .14, .16), fr=(-.30, -.17, .15)); M["dash_back"] = [(0, mix(G, b1, .7)), (1, b1, "out"), (2, b2, "lin"), (3, mix(b2, G, .5), "io")]
    # ESPECIAL "Traço": o corpo inteiro puxa a pincelada, de trás para a frente, em S deitado. A tinta sai do braço nos quadros 4 a 7
    t1 = D(G, pel=(-.07, 0, .80), pr=(30, 2, 0), ch=(20, 0, 0), hd=(-46, -4, 0), hr=(-.38, -.34, 1.02), er=(-.7, -.7, .4), hl=(.38, .10, 1.10), fr=(-.27, -.17, .11), ftr=(28, 6, 0), tor=6.0); t2 = D(t1, pel=(-.03, 0, .785), pr=(18, 6, 0), ch=(12, 4, 0), hd=(-28, -10, 0), hr=(-.04, -.48, .84), er=(-.4, -.9, .1), hl=(.22, .16, 1.04))
    t3 = D(G, pel=(.05, 0, .80), pr=(-6, 6, 0), ch=(-6, 2, 0), hd=(12, -8, 0), fl=(.34, .14, .10), fr=(-.27, -.17, .14), ftr=(20, 34, 0), tor=32.0, hr=(.34, -.36, 1.24), er=(-.1, -.9, -.2), hl=(-.02, .24, 1.02), el=(-.7, .9, 0)); t4 = h.punch(D(t3, pel=(.09, 0, .79), pr=(-22, 8, 0), ch=(-20, 4, 0), hd=(40, -10, 0), fl=(.40, .14, .10), tor=40.0, ftr=(18, 42, 0), er=(0, -.8, -.6), **TRAS_L), "r", 1, -.16, .96, lat=-.12)
    t5 = D(t4, pel=(.10, 0, .79), hr=(.58, .04, 1.30), er=(.1, -.8, -.6)); t6 = D(mix(t5, G, .5), hr=(.30, -.22, 1.24), er=(-.2, -.9, -.4)); M["special"] = [(0, G), (2, t1, "io"), (3, add(t1, pel=(-.01, 0, 0)), "lin"), (4, t2, "in"), (5, t3, "lin"), (6, t4, "lin"), (7, t5, "out"), (9, add(t5, hr=(.01, .02, .02)), "lin"), (11, t6, "io"), (13, D(mix(t6, G, .7), hr=(-.06, -.34, 1.08), er=(-.7, -.9, 0)), "io"), (15, G, "io")]
    # ESPECIAL "Assinatura": passo à frente e três riscos miúdos no peito do rival, só de pulso; termina com um ponto (quadro 4 encosta)
    a1 = D(G, pel=(-.03, 0, .82), pr=(24, 0, 0), ch=(16, -2, 0), hd=(-38, -2, 0), hr=(.02, -.36, 1.30), er=(-.7, -.8, -.1)); B = D(G, pel=(.12, 0, .80), pr=(-14, 6, 0), ch=(-16, 4, 0), hd=(28, -9, 0), fl=(.42, .14, .10), fr=(-.26, -.17, .15), ftr=(18, 42, 0), tor=40.0, er=(0, -.8, -.6), **TRAS_L)
    Z = lambda x, y, z: D(B, hr=(.60 + x, -.08 + y, 1.24 + z)); M["tilde_marca"] = [(0, G), (2, a1, "io"), (3, D(mix(a1, B, .6), hr=(.34, -.26, 1.36)), "in"), (4, Z(.02, 0, .07), "out3"), (5, Z(.03, .03, -.05), "lin"), (6, Z(-.03, -.03, .05), "lin"), (7, Z(.04, .02, -.07), "lin"), (8, Z(-.02, 0, -.10), "io"), (9, Z(.07, 0, -.06), "out"), (11, D(mix(B, G, .5), hr=(.26, -.26, 1.12), er=(-.3, -.9, -.2)), "io"), (12, D(mix(B, G, .8), hr=(-.04, -.32, 1.05), er=(-.7, -.9, 0)), "io"), (14, G, "io")]
    # ENTRADA: de lado, acabando uma letra no ar; leva a mão às costas e só então olha o rival. VITÓRIA: procura no antebraço o que sumiu dele
    i0 = D(G, pel=(-.03, 0, .84), pr=(26, 0, 0), ch=(12, 0, 0), hd=(-14, -8, 0), hl=(.36, .10, 1.36), el=(.1, .6, -.9), fl=(.13, .13, .10), fr=(-.17, -.16, .10), ftr=(30, 0, 0), tor=0.0); i1 = add(i0, hl=(.08, 0, .07), hd=(0, -3, 0)); i2 = add(i0, hl=(-.02, 0, -.09)); i3 = add(i0, hl=(.09, 0, -.15), hd=(0, 4, 0)); i4 = D(i0, hl=(.10, .26, 1.08), el=(-.6, .9, -.2), hd=(-26, 2, 0))
    M["intro"] = [(0, i0), (3, i1, "io"), (6, i2, "io"), (9, i3, "io"), (11, add(i3, hl=(.01, 0, 0)), "lin"), (15, i4, "io"), (17, D(i4, hd=(-26, 10, 0)), "io"), (22, G, "io")]
    y0 = D(G, pel=(-.01, 0, .845), pr=(18, 2, 0), ch=(8, 4, 0), hd=(-14, 6, 0), fl=(.11, .13, .10), ftl=(-12, 0, 0), fr=(-.13, -.16, .10), ftr=(30, 0, 0), tor=0.0, hl=(.30, .02, 1.22), el=(.2, .8, -.8)); y1 = D(y0, hd=(-10, 16, 0), hr=(.22, -.18, 1.16), er=(-.5, -.8, -.3), hl=(.32, .00, 1.24)); y2 = add(y1, hr=(-.07, .02, -.04), hd=(-3, 4, 0))
    M["victory"] = [(0, G), (4, y0, "io"), (8, y1, "io"), (11, y2, "io"), (14, y1, "io"), (17, y2, "io"), (20, add(y2, hd=(-6, -8, 0)), "io")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .18, .06, 22.0, 2), "walk_back": andar(G, True, .18, .06, 24.0, 2)}
PROPS = {"special": {"evento": {"solta": 5}}, "tilde_marca": {"evento": {"marca": 4}}}
