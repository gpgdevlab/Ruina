"""O COLOSSO DE FERRO. Tudo começa devagar e termina de uma vez: o peso sai do pé de trás, a manopla chega e o corpo demora a voltar.
r = lado perto da câmera, l = o outro. As medidas já são as do tamanho dele."""
import math
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = 1.18
G = {"pel": (0.0, 0.0, 0.92), "pr": (6, 8, 0), "ch": (8, 14, 0), "hd": (-8, -20, 0),
     "fr": (-0.34, -0.27, 0.112), "ftr": (26, 4, 0), "kr": (1.0, -0.6, 0.0), "tor": 4.0,
     "fl": (0.36, 0.25, 0.104), "ftl": (-10, 0, 0), "kl": (1.0, 0.45, 0.1), "tol": 0.0,
     "hr": (0.50, -0.50, 1.36), "er": (-0.4, -0.9, -0.5), "hl": (0.72, 0.18, 1.46), "el": (0.1, 1.0, -0.5),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0}
CR = D(G, pel=(-0.06, 0, 0.68), pr=(8, 22, 0), ch=(8, 20, 0), hd=(-10, -38, 0), fl=(0.44, 0.27, 0.104), kl=(1, .5, .45), fr=(-0.42, -0.29, 0.135), ftr=(30, 22, 0), kr=(1, -.8, -.2), tor=20.0, hr=(0.50, -0.50, 1.02), hl=(0.70, 0.22, 1.12))
TUCK = D(G, pel=(0, 0, 1.30), pr=(10, 18, 0), ch=(8, 16, 0), hd=(-8, -30, 0), fl=(0.30, 0.24, 0.80), ftl=(-8, 24, 0), kl=(1, .35, .7), fr=(-0.16, -0.27, 0.70), ftr=(16, 40, 0), kr=(1, -.4, .45), tor=0.0, hr=(0.40, -0.50, 1.58), hl=(.64, .24, 1.70))



def gira(a, r=1.02, z=1.36, **k):
    """tronco girando na cintura, braços abertos em cruz: a = graus de giro (0 = de frente, cresce para o lado da câmera)"""
    m = lambda f: (r * math.cos(math.radians(f)), -r * math.sin(math.radians(f)), z); c = lambda f: (math.cos(math.radians(f)), -math.sin(math.radians(f)), .25)
    return D(G, ch=(a, 6, 0), hd=(0, -8, 0), hr=m(a + 82), er=c(a + 150), hl=m(a - 82), el=c(a - 150), **k)


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=.7)
    a = add(G, pel=(.004, 0, -.020), ch=(0, 2, 0), hd=(0, -2, 0), hl=(.004, 0, -.026), hr=(.006, 0, -.030)); b = add(G, pel=(-.003, 0, .003), ch=(0, -1, 0), hd=(5, 1, 0), hl=(0, 0, .008), hr=(-.002, 0, .010))
    M["idle"] = [(0, G), (6, a, "io"), (10, add(G, pel=(0, 0, -.008)), "io"), (15, b, "io"), (20, G, "io")]
    # apanhar: o corpo quase não sai do lugar, a cabeça e os braços é que sacodem
    hh = D(G, pel=(-.05, 0, .915), pr=(8, -2, 0), ch=(14, -8, 0), hd=(-2, -16, 0), hr=(.24, -.62, 1.20), hl=(.52, .34, 1.36)); M["hit_high"] = [(0, G), (1, mix(G, hh, .6), "lin"), (2, hh, "out"), (3, mix(hh, G, .32), "io"), (4, mix(hh, G, .65), "io"), (5, mix(hh, G, .9), "io"), (6, G, "io")]
    hb = D(G, pel=(-.07, 0, .86), pr=(8, 20, 0), ch=(6, 26, 0), hd=(-4, -6, 0), hr=(.40, -.54, 1.02), hl=(.58, .26, 1.08)); M["hit_low"] = [(0, G), (1, mix(G, hb, .5), "lin"), (2, hb, "out"), (3, add(hb, ch=(0, 2, 0)), "lin"), (4, mix(hb, G, .4), "lin"), (5, mix(hb, G, .76), "lin"), (6, G, "lin")]
    ch = D(CR, pel=(-.10, 0, .66), pr=(10, 12, 0), ch=(8, 0, 0), hd=(-6, -12, 0), hr=(.26, -.58, .96), hl=(.46, .34, 1.14)); M["crouch_hit"] = [(0, CR), (1, ch, "out"), (3, add(ch, pel=(-.01, 0, 0), pr=(0, 2, 0)), "lin"), (5, mix(ch, CR, .8), "io"), (6, CR, "io")]
    # DEFESA: as duas manoplas na frente da lanterna, como um portão
    bk = D(G, pel=(-.05, 0, .88), pr=(6, 10, 0), ch=(4, 14, 0), hd=(-6, -16, 0), hr=(.60, -.18, 1.60), er=(.3, -.8, -1), hl=(.64, .08, 1.62), el=(.3, .8, -1)); M["block"] = [(0, mix(G, bk, .55), "out"), (1, mix(G, bk, .92), "out"), (2, bk, "io")]
    cb = D(CR, pel=(-.08, 0, .66), hr=(.62, -.18, 1.22), er=(.3, -.8, -1), hl=(.66, .08, 1.24), el=(.3, .8, -1)); M["crouch_block"] = [(0, mix(CR, cb, .55), "out"), (1, mix(CR, cb, .92), "out"), (2, cb, "io")]
    # QUEDA: tomba inteiro para trás, com as pernas esticadas
    LONGE = dict(fl=(.44, .24, .13), fr=(.30, -.27, .13)); M["knockdown"] = [(q, D(p_, **LONGE) if q >= 10 else p_, *e) for q, p_, *e in M["knockdown"]]; M["knockdown"][0] = (0, hh); M["getup"][0] = (0, M["knockdown"][-1][1])
    # SOCO FRACO: a manopla de lá empurra como um êmbolo
    j0 = D(G, pel=(-.02, 0, .915), ch=(12, 12, 0), hl=(.52, .20, 1.38)); j1 = h.punch(D(G, pel=(.06, 0, .905), pr=(-6, 8, 0), ch=(-14, 12, 0), hd=(12, -16, 0), fl=(.44, .25, .104), el=(.1, .8, -.5)), "l", 1, -.06, 1.02, lat=.10)
    j2 = h.punch(add(j1, pel=(.015, 0, -.004)), "l", 1, -.07, 1.02, lat=.10); M["jab"] = [(0, G), (1, j0, "out"), (2, j1, "out3"), (3, j2, "lin"), (4, mix(j2, G, .6), "io"), (5, mix(j2, G, .92), "io"), (6, G, "io")]
    # SOCO FORTE "Bate-estaca": ergue a manopla de cá acima da cabeça e a deixa cair na frente
    c1 = D(G, pel=(-.06, 0, .93), pr=(16, 2, 0), ch=(16, 2, 0), hd=(-24, -4, 0), hr=(.10, -.60, 1.66), er=(-.7, -.8, 0), hl=(.70, .16, 1.40)); c2 = D(c1, pel=(0, 0, .97), pr=(12, -2, 0), ch=(12, -6, 0), hd=(-18, 2, 0), hr=(.12, -.44, 2.16), er=(-.4, -1, .1), fl=(.42, .25, .16), ftl=(-10, -8, 0))
    c3 = D(c2, pel=(.14, 0, .93), pr=(2, 10, 0), ch=(0, 12, 0), hd=(0, -20, 0), hr=(.66, -.30, 2.02), er=(0, -1, .1), fl=(.58, .25, .108), fr=(-.32, -.27, .13), ftr=(22, 24, 0), tor=22.0)
    c4 = D(c3, pel=(.22, 0, .84), pr=(-10, 18, 0), ch=(-14, 22, 0), hd=(20, -36, 0), hr=(1.10, -.16, 1.26), er=(0, -1, .1), fl=(.66, .25, .104), kl=(1, .4, .3), fr=(-.34, -.28, .15), ftr=(18, 36, 0), tor=36.0, hl=(.46, .36, 1.12), el=(-.4, .9, -.2)); c5 = D(c4, pel=(.235, 0, .825), ch=(-14, 25, 0), hr=(1.08, -.16, 1.10))
    c6 = D(mix(c5, G, .4), hr=(.80, -.34, 1.10)); c7 = mix(c5, G, .8)
    M["cross"] = [(0, G), (2, c1, "out"), (4, c2, "io"), (5, c3, "in"), (6, c4, "lin"), (7, c5, "out"), (9, add(c5, pel=(.003, 0, -.006)), "lin"), (11, c6, "io"), (13, c7, "io"), (15, G, "io")]
    # CHUTE FRACO "Pisão": levanta o pé da frente e pisa na canela de quem está perto
    k1 = D(G, pel=(-.04, 0, .95), pr=(6, 0, 0), ch=(6, 8, 0), hd=(-8, -12, 0), fl=(.40, .23, .52), ftl=(-8, 4, 0), kl=(1, .3, .8), hr=(.40, -.58, 1.30), hl=(.60, .30, 1.44)); k2 = h.kick(D(k1, pel=(.06, 0, .92), pr=(2, -4, 0), ch=(4, 8, 0), ftl=(-4, -14, 0), kl=(.5, .3, 1)), "l", 1, -.42, 1.0, lat=.18); k3 = add(k2, pel=(.02, 0, -.01), fl=(.01, 0, -.03))
    M["kick_front"] = [(0, G), (1, mix(G, k1, .6), "io"), (2, k1, "out"), (3, k2, "in"), (4, k3, "lin"), (5, D(mix(k3, k1, .4), fl=(.66, .24, .30)), "io"), (6, D(mix(k3, G, .5), fl=(.54, .25, .14)), "io"), (8, mix(D(k1, fl=(.44, .25, .112)), G, .6), "io"), (10, G, "io")]
    # CHUTE FORTE "Giro de torre": as pernas ficam e o tronco dá uma volta inteira na cintura, de braços abertos
    q1 = D(gira(-40, .74, 1.34), pel=(-.03, 0, .88), hl=(.34, .62, 1.30), hr=(.66, -.34, 1.34)); PS = dict(fl=(.50, .27, .104), fr=(-.34, -.29, .112)); G3 = D(G, ch=(G["ch"][0] + 360, G["ch"][1], 0))
    M["kick_round"] = [(0, G), (2, q1, "out"), (4, add(q1, ch=(-6, 0, 0), pel=(-.01, 0, -.01)), "io"), (5, gira(20, .98, pel=(.05, 0, .88), **PS), "in"), (6, gira(82, pel=(.10, 0, .87), **PS), "lin"), (7, gira(150, pel=(.12, 0, .87), **PS), "lin"), (8, gira(214, pel=(.12, 0, .88), **PS), "lin"), (9, gira(272, pel=(.11, 0, .88), **PS), "lin"), (10, gira(318, .96, pel=(.08, 0, .89), **PS), "out"),
                      (12, D(gira(352, .80, 1.34, pel=(.04, 0, .90), **PS), hr=(.46, -.58, 1.28), hl=(.72, .34, 1.38)), "out"), (14, D(mix(G3, G3, 1), pel=(.01, 0, .915)), "io"), (15, G3, "io")]
    # AGACHADO: soco rente ao chão; na rasteira a manopla de cá varre como uma pá
    p1 = D(CR, pel=(-.08, 0, .67), hl=(.48, .24, .98)); p2 = h.punch(D(CR, pel=(.03, 0, .67), pr=(-4, 24, 0), ch=(-14, 18, 0), hd=(14, -40, 0), fl=(.50, .27, .104), el=(.1, .9, -.3)), "l", 1, -.42, 1.0, lat=.12)
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, add(p2, pel=(.006, 0, 0)), "lin"), (4, mix(p2, CR, .5), "io"), (5, mix(p2, CR, .9), "io"), (6, CR, "io")]
    s1 = D(CR, pel=(-.08, 0, .66), pr=(26, 20, 0), ch=(24, 16, 0), hd=(-38, -34, 0), hr=(-.20, -.76, .62), er=(-.7, -.7, .3), hl=(.62, .20, 1.00)); s2 = D(s1, pel=(-.02, 0, .63), pr=(16, 26, 0), ch=(12, 24, 0), hd=(-22, -44, 0), hr=(.34, -.86, .30), er=(-.5, -.9, .4))
    s3 = D(CR, pel=(.10, 0, .60), pr=(-8, 32, 0), ch=(-18, 28, 0), hd=(22, -54, 0), fl=(.56, .27, .104), kl=(1, .6, .4), fr=(-.44, -.29, .16), ftr=(26, 38, 0), tor=38.0, hr=(1.04, -.34, .26), er=(0, -1, .5), hl=(.40, .42, .92), el=(-.4, .9, .1)); s4 = D(s3, pel=(.12, 0, .595), ch=(-24, 28, 0), hr=(1.08, -.06, .27))
    M["crouch_kick"] = [(0, CR), (1, mix(CR, s1, .6), "io"), (2, s1, "out"), (3, s2, "in"), (4, s3, "lin"), (5, s4, "out"), (6, D(s4, ch=(-28, 27, 0), hr=(1.02, .10, .30)), "lin"), (8, D(mix(s4, CR, .45), hr=(.78, -.30, .60)), "io"), (10, mix(s4, CR, .88), "io"), (11, CR, "io")]
    # GANCHO: a manopla de cá sobe do chão, empurrada pelas duas pernas
    g1 = D(CR, pel=(-.03, 0, .66), pr=(20, 26, 0), ch=(16, 22, 0), hd=(-30, -42, 0), hr=(.12, -.62, .50), er=(-.8, -.7, .2)); g2 = D(CR, pel=(.08, 0, .76), pr=(6, 16, 0), ch=(0, 14, 0), hd=(-4, -28, 0), hr=(.70, -.40, .74), er=(-.6, -.8, -.2))
    g3 = D(G, pel=(.15, 0, .95), pr=(-6, 2, 0), ch=(-12, 0, 0), hd=(16, -6, 0), fl=(.48, .25, .104), fr=(-.26, -.27, .17), ftr=(18, 36, 0), tor=34.0, hr=(.92, -.24, 1.36), er=(-.1, -.7, -.9), hl=(.46, .36, 1.24), el=(-.4, .9, -.2)); g4 = D(g3, pel=(.17, 0, .99), pr=(-8, -4, 0), ch=(-14, -8, 0), hd=(18, 4, 0), ftr=(14, 48, 0), tor=44.0, hr=(.84, -.20, 1.94), er=(.3, -.8, -.7)); g5 = D(g4, hr=(.76, -.22, 2.02))
    M["gancho"] = [(0, mix(CR, g1, .5)), (1, g1, "out"), (2, g2, "in"), (3, g3, "lin"), (4, g4, "out"), (5, g5, "lin"), (6, D(mix(g5, G, .3), hr=(.68, -.34, 1.80)), "io"), (7, D(mix(g5, G, .6), hr=(.58, -.42, 1.58)), "lin"), (8, mix(g5, G, .85), "io"), (10, G, "io")]
    # NO AR: cai com as duas sapatas; e a manopla desce de cima
    m1 = D(TUCK, pr=(6, 6, 0), ch=(4, 14, 0), hd=(-6, -20, 0)); mx = D(m1, pel=(.02, 0, 1.26), pr=(2, -6, 0), ch=(2, 10, 0), hd=(0, -6, 0), fl=(.56, .22, .60), ftl=(-6, -18, 0), kl=(1, .3, .9), fr=(.40, -.26, .54), ftr=(8, -18, 0), kr=(1, -.3, .9), hr=(.30, -.62, 1.44), hl=(.52, .36, 1.62))
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mx, "out"), (4, add(mx, pr=(0, 1, 0)), "lin"), (6, add(mx, pr=(0, 2, 0)), "lin"), (7, add(mx, pr=(0, 2, 0)), "lin")]
    n1 = D(TUCK, pr=(16, 4, 0), ch=(12, 0, 0), hd=(-24, -10, 0), hr=(.14, -.44, 2.34), er=(-.4, -1, .1)); nx = D(TUCK, pel=(.02, 0, 1.24), pr=(-6, 26, 0), ch=(-14, 24, 0), hd=(16, -44, 0), hr=(.94, -.20, 1.24), er=(0, -1, .1), hl=(.44, .38, 1.44), el=(-.5, .9, -.1))
    M["jump_punch"] = [(0, TUCK), (1, n1, "out"), (2, D(mix(n1, nx, .55), hr=(.72, -.30, 2.02)), "in"), (3, nx, "out3"), (6, add(nx, pr=(0, 1, 0)), "lin"), (9, add(nx, pr=(0, 2, 0)), "lin")]
    # corridas curtas: um passo só, pesado
    d1 = D(G, pel=(.10, 0, .87), pr=(8, 20, 0), ch=(6, 18, 0), hd=(-10, -34, 0), fl=(.56, .25, .20), ftl=(-10, -8, 0), fr=(-.44, -.27, .16), ftr=(20, 40, 0), tor=38.0); d2 = D(d1, pel=(.13, 0, .86), fl=(.40, .25, .106), ftl=(-10, 0, 0), fr=(-.18, -.27, .24), ftr=(16, 28, 0), tor=8.0, kr=(1, -.4, .3))
    M["dash_fwd"] = [(0, mix(G, d1, .7)), (1, d1, "out"), (2, d2, "lin"), (3, mix(d2, G, .5), "io")]
    b1 = D(G, pel=(-.12, 0, .88), pr=(10, -4, 0), ch=(8, 6, 0), hd=(-10, -6, 0), fl=(.30, .25, .20), ftl=(-10, 10, 0), fr=(-.46, -.27, .112)); b2 = D(b1, pel=(-.08, 0, .90), fl=(.22, .25, .15), fr=(-.38, -.27, .13)); M["dash_back"] = [(0, mix(G, b1, .7)), (1, b1, "out"), (2, b2, "lin"), (3, mix(b2, G, .5), "io")]
    # ESPECIAL "Fogo de Cobertura": apruma, leva a manopla à antena para ouvir a ordem e, no quadro 9, aponta o punho para o alvo
    t1 = D(G, pel=(-.03, 0, .97), pr=(10, -2, 0), ch=(12, 0, 0), hd=(-14, -2, 0), hr=(.30, -.44, 1.96), er=(-.2, -1, -.2), hl=(.62, .30, 1.30)); t2 = add(t1, pel=(0, 0, .006), hd=(0, -6, 0)); t3 = D(G, pel=(.06, 0, .90), pr=(-4, 8, 0), ch=(-10, 10, 0), hd=(12, -14, 0), hl=(1.02, .16, 1.70), el=(.1, .9, -.6), hr=(.36, -.58, 1.22), fl=(.44, .25, .104)); t4 = add(t3, pel=(.004, 0, -.008))
    M["special"] = [(0, G), (3, t1, "out"), (7, t2, "io"), (9, t3, "in"), (12, t4, "out"), (15, mix(t4, G, .5), "io"), (18, G, "io")]
    # ESPECIAL "Recolher Placas": finca os dois punhos no chão, o peito liga e, no quadro 8, puxa os braços para si
    u1 = D(G, pel=(-.03, 0, .94), pr=(8, 4, 0), ch=(6, 4, 0), hd=(-10, -10, 0), hr=(.30, -.62, 1.60), hl=(.60, .40, 1.68)); u2 = D(CR, pel=(.06, 0, .66), pr=(4, 30, 0), ch=(2, 30, 0), hd=(-6, -50, 0), hr=(.80, -.52, .28), er=(-.2, -1, .4), hl=(.90, .34, .30), el=(.1, 1, .4)); u3 = add(u2, pel=(0, 0, -.010))
    u4 = D(G, pel=(-.06, 0, .97), pr=(8, -6, 0), ch=(6, -6, 0), hd=(-10, 2, 0), hr=(-.02, -.80, 1.42), er=(-.7, -.6, -.2), hl=(.24, .66, 1.52), el=(-.5, .8, -.2)); u5 = add(u4, pel=(-.004, 0, -.008))
    M["colosso_placas"] = [(0, G), (2, u1, "out"), (4, u2, "in"), (7, u3, "lin"), (9, u4, "out"), (13, u5, "lin"), (16, mix(u5, G, .5), "io"), (19, G, "io")]
    # ENTRADA: desligado, de cabeça caída; a lanterna acende, ele apruma e assume posição. VITÓRIA: volta à posição de espera e escuta a antena
    i0 = D(G, pel=(0, 0, .96), pr=(6, 10, 0), ch=(4, 26, 0), hd=(-4, 8, 0), fl=(.20, .25, .104), fr=(-.18, -.27, .112), hr=(.16, -.60, .92), er=(-.6, -.9, .1), hl=(.36, .46, .94), el=(-.2, 1, .1)); i1 = add(i0, pel=(0, 0, -.006)); i2 = D(i0, hd=(-6, -16, 0)); i3 = D(i0, pel=(0, 0, 1.01), pr=(6, -2, 0), ch=(4, 0, 0), hd=(-8, -4, 0), hr=(.08, -.66, .98), hl=(.30, .52, 1.00))
    M["intro"] = [(0, i0), (5, i1, "io"), (8, i2, "out"), (12, i3, "io"), (16, add(i3, pel=(0, 0, -.006)), "io"), (20, G, "io")]
    v0 = D(i3, pel=(0, 0, 1.00)); v1 = D(v0, hd=(-12, -10, 0), ch=(8, 0, 0), hr=(.24, -.44, 1.98), er=(-.3, -1, -.2)); v2 = add(v1, hd=(2, 4, 0)); M["victory"] = [(0, G), (4, v0, "io"), (8, v1, "io"), (13, v2, "io"), (17, v0, "io"), (22, D(i0, hd=(-4, 2, 0)), "io")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .24, .09, 24.0, 2), "walk_back": andar(G, True, .24, .09, 26.0, 2)}
PROPS = {"special": {"evento": {"aponta": 9}}, "colosso_placas": {"evento": {"puxa": 8}}}
