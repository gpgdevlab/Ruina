"""KOBAR sem a lança: enquanto ela está cravada longe, ele luta com os punhos. Guarda alta de pugilista leve e golpes curtos de corpo inteiro.
Tudo tem os mesmos quadros e os mesmos tempos do golpes_kobar.py (o jogo troca uma folha pela outra no meio da luta).
Passo, pulo, chute, arranque e apanhar são os de lá, só que com os braços na guarda: ela anda presa no peito (naguarda). r = mão de trás, perto da câmera."""
from posekit import add, mix, W, C
from golpes_comum import D, andar
import golpes_kobar as L

G = D(L.G, pr=(16, 6, 0), ch=(10, 9, 0), hd=(-14, -12, 0), hr=(.24, -.24, 1.33), er=(-.5, -.75, -.8), hl=(.45, .06, 1.37), el=(.1, .6, -1), two=0.0)
CR = D(L.CR, hr=(.32, -.25, .95), er=(-.4, -.75, -.8), hl=(.52, .08, .99), el=(.1, .6, -1), two=0.0)
MESMAS = ("walk_fwd", "walk_back", "crouch_down", "crouch_hit", "hit_high", "hit_low", "kick_front", "kick_round", "jump", "jump_kick", "dash_fwd", "dash_back")
EXTRA = {}


def moves(h):
    A = L.moves(h); M = {}; rig = h.rig if hasattr(h, "rig") else h.r
    def peito(P): _, _, H = rig.solve(P); return rig.D["spine_03"].copy(), H["spine_03"].copy()
    d0, p0 = peito(G); PRESA = {m: d0.inverted() @ (W(G[m]) - p0) for m in ("hr", "hl")}
    def naguarda(P, solta=0.):
        """os braços na guarda, onde quer que o peito esteja. solta: 0 a 1, o quanto a mão de trás abre para equilibrar"""
        d, p = peito(P); q = D(P, er=G["er"], el=G["el"], two=0.0)
        for m in ("hr", "hl"): q[m] = tuple(C(p + d @ PRESA[m]))
        if solta: q["hr"] = tuple(a + b * solta for a, b in zip(q["hr"], (-.22, -.12, -.24))); q["hl"] = tuple(a + b * solta for a, b in zip(q["hl"], (-.10, .04, -.06)))
        return q
    for a in MESMAS: M[a] = [(q, naguarda(P, {"kick_front": .5, "kick_round": .8, "jump_kick": .6}.get(a, 0.) if 0 < i < len(A[a]) - 1 else 0.), *e) for i, (q, P, *e) in enumerate(A[a])]
    for a in ("walk_fwd", "walk_back"): M[a] = [(q, G, *e) for q, _, *e in A[a]]
    for a, P in (("hit_high", G), ("hit_low", G), ("kick_front", G), ("kick_round", G), ("crouch_hit", CR)):
        M[a][0] = (M[a][0][0], P, *M[a][0][2:]); M[a][-1] = (M[a][-1][0], P, *M[a][-1][2:])
    M["crouch_down"][-1] = (2, CR, "out")
    # GUARDA: as mãos quicam um quadro depois do corpo
    a = add(G, pel=(.008, 0, -.034), pr=(0, 2, 0), ch=(2, 3, 0), hd=(0, -4, 0), ftr=(0, -4, 0), hr=(.008, 0, -.040), hl=(.014, 0, -.030)); b = add(G, pel=(-.004, 0, .010), ch=(-2, -2, 0), hd=(0, 1, 0), ftr=(0, 5, 0), hr=(0, 0, .010), hl=(-.012, 0, .014))
    M["idle"] = [(0, G), (4, a, "io"), (8, b, "io"), (12, add(a, pel=(0, 0, .010), hl=(-.02, 0, .012)), "io"), (16, G, "io")]
    c = add(CR, pel=(0, 0, -.013), ch=(0, 2, 0), hd=(0, -2, 0), hr=(0, 0, -.018), hl=(.004, 0, -.014)); M["crouch"] = [(0, CR), (6, c, "io"), (12, CR, "io")]
    # DEFESA: antebraços juntos na frente do rosto
    bk = D(G, pel=(-.05, 0, .85), pr=(12, 10, 0), ch=(6, 12, 0), hd=(-10, -12, 0), hr=(.35, -.13, 1.42), er=(.2, -.5, -1), hl=(.39, .05, 1.46), el=(.2, .5, -1)); M["block"] = [(0, mix(G, bk, .55), "out"), (1, mix(G, bk, .9), "out"), (2, bk, "io")]
    cb = D(CR, pel=(-.06, 0, .51), hr=(.44, -.13, 1.03), er=(.2, -.5, -1), hl=(.48, .05, 1.07), el=(.2, .5, -1)); M["crouch_block"] = [(0, mix(CR, cb, .55), "out"), (1, mix(CR, cb, .9), "out"), (2, cb, "io")]
    # SOCO FRACO: jab da mão da frente, com o pé entrando junto
    j0 = add(G, pel=(-.012, 0, -.012), hl=(-.10, 0, -.02), ch=(-4, 0, 0)); j1 = h.punch(D(G, pel=(.11, 0, .845), pr=(24, 9, 0), ch=(20, 8, 0), hd=(-32, -14, 0), fl=(.47, .15, .105), fr=(-.31, -.19, .15), ftr=(20, 34, 0), tor=34.0, hr=(.26, -.23, 1.36), el=(0, .3, -1)), "l", 1, .05, 1.06)
    j2 = h.punch(add(j1, pel=(.012, 0, -.004)), "l", 1, .04, 1.06); M["jab"] = [(0, G), (1, j0, "out"), (2, j1, "out3"), (3, j2, "lin"), (4, mix(j2, G, .6), "io"), (5, mix(j2, G, .92), "io"), (6, G, "io")]
    # DIRETO: carrega atrás, passo comprido, o quadril vira e o corpo inteiro vai no punho de trás
    c1 = D(G, pel=(-.05, 0, .84), pr=(28, 6, 0), ch=(18, 4, 0), hd=(-34, -8, 0), hr=(.02, -.33, 1.26), er=(-.9, -.6, -.2), hl=(.46, .08, 1.30)); c2 = D(c1, pel=(.02, 0, .85), pr=(24, 8, 0), fl=(.50, .15, .19), ftl=(-8, -14, 0), hr=(.00, -.34, 1.29))
    c3 = h.punch(D(c2, pel=(.27, 0, .745), pr=(-6, 18, 0), ch=(-18, 10, 0), hd=(22, -22, 0), fl=(.66, .15, .105), ftl=(-8, 0, 0), kl=(1, .25, .3), fr=(-.34, -.19, .19), ftr=(12, 54, 0), tor=52.0, kr=(1, -.4, -.1), er=(-.1, -.5, -.9), hl=(.42, .12, 1.18), el=(-.2, .7, -.7)), "r", 1, .06, 1.06)
    c4 = h.punch(add(c3, pel=(.03, 0, -.014), pr=(-2, 2, 0), hd=(2, -2, 0)), "r", 1, .02, 1.06); m_ = D(mix(c2, c3, .5), hr=(.26, -.33, 1.34)); c6 = D(mix(c4, G, .45), fl=(.58, .15, .13)); c7 = D(mix(c4, G, .8), fl=(.42, .15, .13))
    M["cross"] = [(0, G), (2, c1, "out"), (3, c2, "io"), (4, m_, "in"), (5, c3, "out3"), (6, c4, "out"), (8, add(c4, pel=(.004, 0, -.006)), "lin"), (10, c6, "io"), (11, c7, "io"), (13, G, "io")]
    # AGACHADO: soco na barriga e rasteira de perna
    p1 = add(CR, pel=(-.03, 0, -.01), pr=(6, 0, 0), hr=(-.20, -.06, -.04)); p2 = h.punch(D(CR, pel=(.06, 0, .50), pr=(-4, 22, 0), ch=(-12, 12, 0), hd=(14, -30, 0), fl=(.40, .17, .10), fr=(-.33, -.20, .17), ftr=(18, 54, 0), tor=52.0, er=(-.1, -.5, -.9), hl=(.40, .12, .96)), "r", 1, .02, 1.06)
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, h.punch(add(p2, pel=(.012, 0, 0)), "r", 1, -.02, 1.06), "lin"), (4, mix(p2, CR, .5), "io"), (5, mix(p2, CR, .9), "io"), (6, CR, "io")]
    s1 = D(CR, pel=(.0, 0, .48), pr=(10, 26, 0), ch=(6, 14, 0), hd=(-8, -34, 0), hl=(.50, .22, .42), el=(-.5, .7, 0), kl=(1, .5, .4), hr=(.08, -.40, .74)); s2 = D(s1, pel=(.05, 0, .455), pr=(2, 28, 0), hd=(-8, -36, 0), hl=(.52, .26, .17), fr=(.06, -.42, .13), ftr=(24, 12, 0), tor=6.0, kr=(.7, -.7, .5), hr=(-.10, -.42, .80), er=(-1, -.4, .2), kl=(1, .7, .5))
    s3 = h.kick(D(s2, pel=(.07, 0, .44), pr=(-6, 18, 0), ch=(0, 10, 0), hd=(4, -26, 0), ftr=(0, -10, 0), tor=0.0, kr=(0, -.2, 1), hr=(-.18, -.42, .80)), "r", 1, -.34, 1.06, lat=-.20); s3["fr"] = (s3["fr"][0], s3["fr"][1], max(.105, s3["fr"][2])); s6 = D(mix(s2, CR, .55), fr=(-.12, -.25, .16), ftr=(26, 34, 0), tor=34.0)
    M["crouch_kick"] = [(0, CR), (1, mix(CR, s1, .6), "io"), (2, s1, "out"), (3, D(mix(s2, s3, .45), fr=(.46, -.40, .12)), "in"), (4, s3, "out"), (5, add(s3, pel=(.01, 0, 0)), "lin"), (6, add(s3, pel=(.012, 0, 0)), "lin"), (7, D(s2, fr=(.40, -.30, .13), kr=(.6, -.4, .9)), "io"), (9, s6, "io"), (10, mix(s6, CR, .7), "io"), (11, CR, "io")]
    # GANCHO: mergulha, e o punho de trás sobe colado no corpo até a altura do queixo do rival; não passa da cabeça
    g1 = D(CR, pel=(.00, 0, .52), pr=(26, 22, 0), ch=(14, 16, 0), hd=(-32, -32, 0), hr=(.10, -.32, .56), er=(-.8, -.6, .1), hl=(.48, .08, .98)); g2 = D(CR, pel=(.13, 0, .68), pr=(8, 14, 0), ch=(-2, 8, 0), hd=(-4, -18, 0), fl=(.44, .17, .13), hr=(.46, -.24, .84), er=(-.5, -.5, -.8), hl=(.48, .10, 1.10))
    g3 = D(G, pel=(.25, 0, .87), pr=(-4, 2, 0), ch=(-14, 0, 0), hd=(18, -4, 0), fl=(.54, .15, .105), fr=(-.20, -.19, .19), ftr=(16, 50, 0), tor=48.0, hr=(.68, -.15, 1.18), er=(-.1, -.5, -1), hl=(.50, .14, 1.20)); g4 = D(g3, pel=(.27, 0, .925), pr=(-8, -5, 0), ch=(-18, -7, 0), hd=(26, 6, 0), ftr=(12, 62, 0), tor=56.0, hr=(.68, -.12, 1.46), er=(.4, -.4, -1), hl=(.46, .16, 1.22))
    g5 = add(g4, pel=(.004, 0, -.004), hr=(-.015, 0, .012)); M["gancho"] = [(0, mix(CR, g1, .5)), (1, g1, "out"), (2, g2, "in"), (3, g3, "lin"), (4, g4, "out"), (5, g5, "lin"), (6, D(mix(g5, G, .35), hr=(.48, -.18, 1.42)), "io"), (7, mix(g5, G, .7), "io"), (8, mix(g5, G, .92), "io"), (9, G, "io")]
    # NO AR: o punho de trás desce em diagonal
    T = naguarda(L.TUCK); n1 = D(T, pr=(22, 4, 0), ch=(14, 2, 0), hd=(-30, -8, 0), hr=(.04, -.36, 1.62), er=(-.8, -.7, 0)); nx = h.punch(D(T, pel=(.02, 0, 1.08), pr=(-4, 24, 0), ch=(-14, 18, 0), hd=(16, -32, 0), er=(-.2, -.8, -.3), hl=(.34, .16, 1.30), el=(-.3, .8, -.4)), "r", 1, -.62, 1.06)
    M["jump_punch"] = [(0, T), (1, n1, "out"), (2, D(mix(n1, nx, .55), hr=(.34, -.32, 1.52)), "in"), (3, nx, "out3"), (6, add(nx, pr=(0, 1, 0)), "lin"), (9, add(nx, pr=(0, 2, 0)), "lin")]
    # DOBRA sem a lança: o punho bate no chão, as duas mãos agarram e puxam o tapete, e o direto espera quem vem
    f1 = D(G, pel=(.02, 0, .82), pr=(24, 10, 0), ch=(12, 8, 0), hd=(-30, -14, 0), hr=(.02, -.34, 1.46), er=(-.8, -.6, .1)); f2 = D(CR, pel=(.10, 0, .50), pr=(-2, 34, 0), ch=(-8, 26, 0), hd=(10, -40, 0), fl=(.44, .17, .10), hr=(.56, -.18, .13), er=(-.2, -.9, .2), hl=(.50, .16, .30), el=(0, .9, 0))
    f3 = D(f2, pel=(-.02, 0, .56), pr=(14, 24, 0), ch=(8, 16, 0), hd=(-16, -30, 0), hr=(.40, -.22, .34), hl=(.46, .14, .42)); f4 = D(f3, pel=(-.16, 0, .68), pr=(26, 4, 0), ch=(16, 0, 0), hd=(-34, 0, 0), fl=(.38, .15, .105), ftl=(-6, -10, 0), hr=(.12, -.30, .86), er=(-.9, -.7, 0), hl=(.24, .16, .92), el=(-.6, .8, 0))
    f5 = D(c1, pel=(-.08, 0, .80)); f6 = c3; f7 = c4; M["kobar_dobra"] = [(0, G), (1, mix(G, f1, .7), "io"), (2, f1, "out"), (3, f2, "in"), (4, add(f2, pel=(0, 0, -.012)), "lin"), (6, f3, "io"), (8, f4, "out"), (9, D(mix(f4, f5, .5), hr=(.04, -.33, 1.08)), "io"), (10, f5, "out"), (11, f6, "out3"), (12, f7, "lin"), (13, add(f7, pel=(0, 0, -.004)), "lin"), (15, D(mix(f7, G, .5), fl=(.54, .15, .13)), "io"), (16, mix(f7, G, .85), "io"), (17, G, "io")]
    for a in M: assert M[a][-1][0] == A[a][-1][0], (a, M[a][-1][0], A[a][-1][0])
    return M


EXTRA = {"walk_fwd": andar(G, False, .25, .09, 22.0, 5), "walk_back": andar(G, True, .25, .08, 24.0)}
