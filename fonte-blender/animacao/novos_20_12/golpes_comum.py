"""Movimentos que todo lutador de guarda canhota (pé de longe à frente) precisa: apanhar, defender, pular, cair, levantar, andar.
k = tamanho do corpo em relação ao da Roma. Cada lutador passa a sua guarda, então a pose de saída e de chegada é a dele."""
from posekit import add, mix
import math


def D(b, **k):
    q = dict(b); q.update(k); return q


def E(k, **p):
    """escala bacia e mãos pelo tamanho do corpo"""
    return {n: tuple(x * k for x in v) for n, v in p.items()}


def comuns(h, G, CR, TUCK, k=1.0, recuo=1.0):
    M = {}; pz = G["pel"][2]
    a = add(G, pel=(.012, 0, -.024), pr=(0, 2, 0), ch=(0, 3, 0), hd=(0, -4, 0), hr=(.01, 0, -.03), hl=(.006, 0, -.026))
    b = add(G, pel=(-.006, 0, .004), ch=(0, -2, 0), hd=(0, 1, 0), hr=(-.004, 0, .01), hl=(0, 0, .01))
    M["idle"] = [(0, G), (4, a, "io"), (7, add(G, pel=(.004, 0, -.01)), "io"), (11, b, "io"), (15, G, "io")]
    M["walk_fwd"] = [(0, G), (11, G, "lin")]; M["walk_back"] = [(0, G), (12, G, "lin")]
    # apanhar e defender
    hh = D(G, pel=(-.08 * recuo, 0, pz - .005), pr=(8, -6, 0), ch=(8, -16, 0), hd=(-4, -18, 0), **E(k, hl=(.22, .22, 1.16), hr=(.04, -.42, .98)))
    M["hit_high"] = [(0, G), (1, mix(G, hh, .6), "lin"), (2, hh, "out"), (3, mix(hh, G, .32), "io"), (4, mix(hh, G, .65), "io"), (5, mix(hh, G, .9), "io"), (6, G, "io")]
    hb = D(G, pel=(-.09 * recuo, 0, pz - .045), pr=(8, 22, 0), ch=(6, 28, 0), hd=(-4, -2, 0), **E(k, hl=(.34, .10, .88), hr=(.22, -.34, .84)))
    M["hit_low"] = [(0, G), (1, mix(G, hb, .5), "lin"), (2, hb, "out"), (3, add(hb, ch=(0, 2, 0)), "lin"), (4, mix(hb, G, .4), "lin"), (5, mix(hb, G, .76), "lin"), (6, G, "lin")]
    bk = D(G, pel=(-.06, 0, pz - .03), pr=(6, 10, 0), ch=(6, 12, 0), hd=(-8, -12, 0), er=(.35, -.4, -1), el=(.35, .35, -1), **E(k, hr=(.42, -.18, 1.24), hl=(.40, .09, 1.28)))
    M["block"] = [(0, mix(G, bk, .55), "out"), (1, mix(G, bk, .9), "out"), (2, bk, "io")]
    cb = D(CR, pel=(CR["pel"][0] - .02, 0, CR["pel"][2] - .01), ch=(6, 16, 0), er=(.35, -.4, -1), el=(.35, .35, -1), **E(k, hr=(.43, -.18, .94), hl=(.42, .09, .97)))
    M["crouch_block"] = [(0, mix(CR, cb, .55), "out"), (1, mix(CR, cb, .9), "out"), (2, cb, "io")]
    M["crouch"] = [(0, CR), (6, add(CR, pel=(0, 0, -.013), ch=(0, 2, 0), hd=(0, -2, 0), hr=(0, 0, -.016), hl=(0, 0, -.013)), "io"), (12, CR, "io")]
    M["crouch_down"] = [(0, mix(G, CR, .35)), (1, mix(G, CR, .75), "lin"), (2, CR, "out")]
    # pulo
    up = D(G, pel=(0, 0, 1.02 * k), pr=(8, 4, 0), ch=(6, 4, 0), hd=(-8, -8, 0), ftl=(-8, 50, 0), kl=(1, .2, .1), ftr=(14, 58, 0), tor=0.0, tol=0.0, el=(.1, .7, -.6), er=(-.5, -.7, -.4),
           fl=(.10, .16, .12 * k), fr=(-.16, -.19, .16 * k), **E(k, hl=(.36, .18, 1.52), hr=(.16, -.42, 1.36)))
    ld = D(TUCK, pel=(0, 0, .94 * k), pr=(8, 14, 0), ch=(8, 10, 0), hd=(-10, -22, 0), fl=(.30, .17, .15), ftl=(-8, 14, 0), kl=(1, .25, .2), fr=(-.24, -.20, .19), ftr=(24, 30, 0), kr=(1, -.4, .1),
           hl=G["hl"], hr=G["hr"])
    M["jump"] = [(0, up), (1, mix(up, TUCK, .30), "lin"), (2, mix(up, TUCK, .62), "lin"), (3, mix(up, TUCK, .88), "lin"), (4, TUCK, "out"), (6, add(TUCK, fr=(0, 0, .02), fl=(0, 0, .02), ch=(0, 2, 0)), "io"),
                 (9, TUCK, "io"), (11, mix(TUCK, ld, .6), "io"), (13, ld, "out"), (14, ld, "lin")]
    # queda e levantar
    LY = D(G, pr=(8, -86, 0), ch=(4, -2, 0), hd=(0, 10, 0), fl=(.24 * k, .17, .11), ftl=(-8, 0, 0), kl=(0, .25, 1), tol=0.0, fr=(.10 * k, -.20, .11), ftr=(8, 8, 0), kr=(0, -.3, 1), tor=0.0,
           er=(0, -1, .3), el=(0, 1, .3), pel=(-.36 * k, 0, .19 * k), hr=(-.60 * k, -.46, .13), hl=(-.66 * k, .40, .12))
    d1 = D(G, pel=(-.10, 0, pz + .01), pr=(8, -18, 0), ch=(6, -16, 0), hd=(0, -10, 0), kl=(1, .3, .4), fr=(-.28, -.20, .13), fl=(.34, .17, .22))
    d2 = D(d1, pel=(-.22, 0, .74 * k), pr=(8, -46, 0), ch=(4, -12, 0), hd=(0, 4, 0), kl=(1, .3, .7), ftr=(14, 20, 0), tor=0.0, kr=(1, -.3, .6), fl=(.32, .17, .38 * k), fr=(-.08, -.20, .28))
    d3 = D(d2, pel=(-.32 * k, 0, .50 * k), pr=(8, -70, 0), ch=(4, -8, 0), hd=(0, 10, 0), fl=(.28 * k, .17, .42 * k), fr=(.08, -.20, .38 * k))
    for kp, t in ((d1, 2 / 11), (d2, 4 / 11), (d3, 8 / 11)):
        for c in ("hr", "hl", "er", "el"): kp[c] = tuple(x + (y - x) * t for x, y in zip(hh[c], LY[c]))
    M["knockdown"] = [(0, hh), (2, d1, "lin"), (4, d2, "lin"), (7, d3, "lin"), (10, LY, "in"), (11, add(LY, pel=(0, 0, .04), pr=(0, 5, 0), fl=(0, 0, .05), fr=(0, 0, .04)), "out"), (12, LY, "in"), (14, LY, "io")]
    g1 = D(LY, pr=(8, -32, 0), ch=(4, 12, 0), hd=(0, -8, 0), er=(-.3, -.7, .6), el=(-.3, .8, .4), **E(k, pel=(-.32, 0, .19), hr=(-.48, -.40, .14), hl=(-.20, .34, .40)))
    g2 = D(CR, pr=(8, 28, 0), ch=(8, 20, 0), hd=(-10, -32, 0), fl=(.22, .18, .10), fr=(-.40, -.21, .13), ftr=(24, 60, 0), tor=58.0, kr=(1, -.4, -.9), er=(-.5, -.8, .4), el=(-.5, .7, 0),
           **E(k, pel=(-.16, 0, .37), hr=(.14, -.38, .22), hl=(.30, .22, .66)))
    g3 = D(CR, pr=(8, 22, 0), **E(k, pel=(-.06, 0, .58), hr=(.24, -.37, .66), hl=(.40, .14, .92)))
    M["getup"] = [(0, LY), (2, g1, "io"), (6, g2, "lin"), (9, g3, "lin"), (12, G, "io")]
    return M


def andar(G, back, A=.22, LIFT=.08, N=22.0, inclina=3):
    """passada no lugar: o pé que pisa fica no chão, o corpo sobe e desce em cima dele"""
    if back: A *= .78
    DUTY = .60 if back else .57; e = lambda q: q * q * (3 - 2 * q)

    def foot(p):
        if p < DUTY: return 1 - 2 * (p / DUTY), 0.0, 0.0
        q = (p - DUTY) / (1 - DUTY); return -1 + 2 * e(q), LIFT * math.sin(math.pi * q), q
    B = add(G, pel=(-.02, 0, .008), pr=(0, -3, 0), hd=(0, 3, 0)) if back else add(G, pel=(.02, 0, -.006), pr=(0, inclina, 0), ch=(0, 2, 0), hd=(0, -inclina - 2, 0))

    def ex(f, _):
        ph = (f - 1) / N; ph = (-ph if back else ph) + DUTY / 2; P = dict(B)
        for key, o, ft in (("fl", 0.0, "ftl"), ("fr", .5, "ftr")):
            s, li, q = foot((ph + o) % 1.0); f0, l0, u0 = G[key]; P[key] = (f0 * .62 + A * s, l0, u0 + li); y, p_, r_ = G[ft]
            if li > 0: P[ft] = (y, p_ + (18 if not back else 8) * math.sin(math.pi * q), r_)
        sw = math.sin(2 * math.pi * ph); bob = math.cos(4 * math.pi * ph); a, l, u = B["pel"]; P["pel"] = (a, l, u - .025 * (1 + bob) / 2)
        P["pr"] = (B["pr"][0] - 4 * sw, B["pr"][1], 0); P["ch"] = (B["ch"][0] + 6 * sw, B["ch"][1] + 1.5 * bob, 0); P["hd"] = (B["hd"][0] - 2 * sw, B["hd"][1] - bob, 0)
        for m, s in (("hr", 1), ("hl", -1)):
            a, l, u = B[m]; P[m] = (a + s * .035 * sw, l, u - .015 * bob)
        return P
    return ex
