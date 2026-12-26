"""Os movimentos da SERPENTE DO SAL, 15 quadros por segundo. Cada pose são 12 pontos do corpo, do rabo (0) à cabeça (11): (lado, frente, altura) em metros.
A cabeça bate de perto, o rabo bate de longe. O corpo atrasa em relação à cabeça (ATRASO), por isso ondula em vez de girar duro."""
import numpy as np, math
LOOPS = ("idle", "walk_fwd", "walk_back", "crouch", "passinho"); TAM = 4.62
B = [(.22, -1.10, .46), (.42, -.72, .15), (.32, -.14, .16), (-.15, .22, .17), (-.42, -.12, .18), (-.22, -.50, .22), (.05, -.42, .52), (.02, -.20, .86), (0, -.16, 1.18), (0, -.22, 1.50), (0, -.12, 1.82), (0, .10, 1.98)]
def P(de=B, cab=(1., -.22), boca=0., giro=(0, 0, 0), lado=0., **k):
    """a pose `de` com alguns pontos trocados: p7=(x, frente, z). cab = para onde a cabeça aponta (frente, cima); boca em graus (0 = entreaberta)"""
    p = np.array(de["p"] if isinstance(de, dict) else de, float)
    for n, v in k.items(): p[int(n[1:])] = v
    return dict(p=p, cab=np.array(cab, float), boca=float(boca), giro=np.radians(np.array(giro, float)), lado=float(lado))
E = P()
AG = P(p5=(-.22, -.50, .22), p6=(.25, -.40, .36), p7=(.28, .0, .47), p8=(-.10, .13, .55), p9=(-.25, -.18, .66), p10=(-.05, -.22, .92), p11=(0, .02, 1.08), cab=(1., -.15))      # uma volta em cima da outra
DEF = P(p6=(.05, -.32, .50), p7=(0, .10, .80), p8=(0, .22, 1.15), p9=(0, .0, 1.44), p10=(0, -.28, 1.60), p11=(0, -.24, 1.86), cab=(1., -.5), boca=-14)      # o peito de placas vira escudo e a cabeça fica atrás
CAI = P([(.40, .80, .05), (.45, .38, .1), (.15, .12, .15), (-.25, .36, .19), (-.55, .08, .2), (-.42, -.32, .22), (.0, -.40, .22), (.32, -.60, .2), (.22, -.95, .17), (-.08, -1.08, .15), (-.24, -1.28, .15), (-.40, -1.42, .15)], cab=(-.55, .12), lado=-.8, boca=-13, giro=(0, 25, 60))
AR = P([(.05, -.98, .62), (.34, -.66, .50), (.36, -.16, .50), (.02, .20, .60), (-.36, .10, .74), (-.36, -.34, .86), (.02, -.50, 1.04), (.20, -.22, 1.26), (.04, .02, 1.50), (0, -.14, 1.74), (0, -.12, 1.96), (0, .08, 2.08)])
MONTE = P([(.30, -.90, .10), (.42, -.45, .13), (.30, .05, .16), (-.15, .25, .17), (-.42, -.12, .18), (-.22, -.45, .22), (.20, -.38, .38), (.26, .0, .50), (-.08, .14, .53), (-.26, -.14, .56), (-.04, -.26, .66), (.08, -.06, .74)], cab=(.7, -.55), boca=-16)      # fechada em si mesma: parece uma onda de pedra
EASE = dict(s=lambda k: k * k * (3 - 2 * k), o=lambda k: 1 - (1 - k) ** 2.2, i=lambda k: k ** 2.2, l=lambda k: k)
def mistura(a, b, k): return dict(p=a["p"] + (b["p"] - a["p"]) * k, **{q: a[q] + (b[q] - a[q]) * k for q in ("cab", "boca", "giro", "lado")})
def em(chaves, t):
    if t <= chaves[0][0]: return chaves[0][1]
    for a, b in zip(chaves, chaves[1:]):
        if t <= b[0]: return mistura(a[1], b[1], EASE[b[2] if len(b) > 2 else "s"]((t - a[0]) / (b[0] - a[0])))
    return chaves[-1][1]
def estica(p, alvo):
    """no meio do caminho entre duas poses o corpo encolheria (reta entre os pontos); devolve o tamanho de cada pedaço, puxando mais o rabo do que a cabeça"""
    w = np.linspace(1., .25, 12)
    for _ in range(40):
        for i in range(11):
            d = p[i + 1] - p[i]; c = np.linalg.norm(d) + 1e-6; e = d / c * (c - alvo[i]) * .5; k = w[i] + w[i + 1]; p[i] += e * 2 * w[i] / k; p[i + 1] -= e * 2 * w[i + 1] / k
        p[:, 2] = np.maximum(p[:, 2], .05)
    return p
def tam(p): return np.linalg.norm(np.diff(p, axis=0), axis=1)
def anima(n, *ch, atraso=.8, rabo=False):
    """chaves (quadro, pose, ritmo). atraso em quadros entre a cabeça e o rabo; rabo=True: é o rabo que puxa o golpe"""
    o = []
    for f in range(n):
        q = {k: (v.copy() if hasattr(v, "copy") else v) for k, v in em(ch, f).items()}
        for i in range(12):
            t = f - atraso * ((i if rabo else 11 - i) / 11); q["p"][i] = em(ch, t if f < n - 1 else f)["p"][i]      # o último quadro chega inteiro na pose
        a = [c for c in ch if c[0] <= f][-1:] or [ch[0]]; b = [c for c in ch if c[0] >= f][:1] or [ch[-1]]; k = 0. if a[0][0] == b[0][0] else (f - a[0][0]) / (b[0][0] - a[0][0])
        if 0 < k < 1 or atraso: q["p"] = estica(q["p"], tam(a[0][1]["p"]) * (1 - k) + tam(b[0][1]["p"]) * k) if f < n - 1 else q["p"]
        o.append(q)
    return o
def vivo(n, base, fn, **k):
    """laço: fn(fase 0..1, i) = desvio do ponto i"""
    o = []
    for f in range(n):
        q = P(base, base["cab"], base["boca"], (0, 0, 0)); q["p"] = q["p"] + np.array([fn(f / n, i) for i in range(12)]); q.update({c: v(f / n) for c, v in k.items()}); o.append(q)
    return o
S = lambda x: math.sin(2 * math.pi * x)
def trilho(caminho, passos):
    """o corpo inteiro escorrega por um caminho: passos = onde a cabeça está nele, em metros. Volta poses com 47 pontos"""
    c = np.array(caminho, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; o = []
    for x in passos:
        g = np.linspace(x - TAM, x, 47); p = np.stack([np.interp(g, s, c[:, k]) for k in range(3)], 1); d = p[-1] - p[-3]; d = d / (np.linalg.norm(d) + 1e-9); q = P(); q["p"] = p; q["cab"] = np.array([d[1], d[2]]) if abs(d[1]) + abs(d[2]) > .1 else np.array([.1, 1.]); o.append(q)
    return o
def liso(p, n=20):
    p = np.array(p, float); Q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); u = np.linspace(0, 1, n, endpoint=False)[:, None]
    return np.vstack([.5 * (2 * Q[i+1] + (Q[i+2] - Q[i]) * u + (2 * Q[i] - 5 * Q[i+1] + 4 * Q[i+2] - Q[i+3]) * u ** 2 + (-Q[i] + 3 * Q[i+1] - 3 * Q[i+2] + Q[i+3]) * u ** 3) for i in range(len(p) - 1)] + [p[-1:]])
def acoes():
    A = {}; an = anima
    A["idle"] = vivo(16, E, lambda t, i: (.05 * S(t - (11 - i) * .05) * max(0, i - 5) / 6, (.05 * S(t + .25 - (11 - i) * .06) * max(0, i - 6) / 5) + (.05 * S(t) if i == 0 else 0), .022 * S(t - .1 * (11 - i)) * (i > 5) + (.03 * max(0, S(t)) if i == 0 else 0)), boca=lambda t: 3 * S(t))
    anda = lambda s: lambda t, i: (.16 * S(s * t - i * .17) * (i < 7) + .06 * S(s * t - i * .1) * (i > 6), s * .20 * max(0, i - 5) / 6 + .15 * S(s * t - i * .15 + .25) * (i < 8) + .05 * S(2 * t - i * .12) * (i > 7), (.15 if i == 0 else .10) * max(0, S(s * t - i * .15)) * (i < 7) + .06 * S(2 * t - i * .05) * (i > 7))
    A["walk_fwd"] = vivo(8, E, anda(1)); A["walk_back"] = vivo(8, E, anda(-1))
    for n in ("walk_fwd", "walk_back"):
        for q in A[n]: q["p"] = estica(q["p"], tam(E["p"]))
    # ---- cabeça
    puxa = P(p8=(0, -.26, 1.20), p9=(0, -.42, 1.48), p10=(0, -.38, 1.80), p11=(0, -.16, 1.96), boca=8); pica = P(p6=(.05, -.36, .54), p7=(.02, -.06, .88), p8=(0, .14, 1.18), p9=(0, .34, 1.42), p10=(0, .58, 1.52), p11=(0, .84, 1.46), cab=(1., -.18), boca=-14)
    A["jab"] = an(7, (0, E), (1, puxa, "o"), (2.4, pica, "i"), (3.4, pica), (6, E), atraso=.35)
    arma = P(p6=(.06, -.50, .50), p7=(.02, -.56, .86), p8=(0, -.44, 1.22), p9=(0, -.62, 1.52), p10=(0, -.74, 1.84), p11=(0, -.52, 2.04), cab=(1., -.1), boca=16)
    bote = P(p3=(-.15, .26, .17), p5=(-.22, -.42, .24), p6=(.03, -.16, .50), p7=(.02, .14, .78), p8=(0, .44, 1.02), p9=(0, .74, 1.18), p10=(0, 1.02, 1.22), p11=(0, 1.30, 1.14), cab=(1., -.22), boca=30)
    fecha = P(bote, (1., -.25), -14)
    A["cross"] = an(14, (0, E), (3, arma), (4, arma), (5.4, bote, "i"), (6.4, fecha, "o"), (7.5, fecha), (13, E), atraso=.6)
    ba = P(AG, (1., -.1), 8, p9=(-.22, -.30, .64), p10=(-.05, -.42, .86), p11=(0, -.20, 1.04)); bp = P(AG, (1., -.12), -14, p8=(-.12, .12, .50), p9=(-.10, .28, .60), p10=(-.03, .56, .62), p11=(0, .84, .52))
    A["crouch_punch"] = an(7, (0, AG), (1, ba, "o"), (2.4, bp, "i"), (3.4, bp), (6, AG), atraso=.35)
    baixo = P(AG, (1., .5), 10, p9=(-.18, .12, .52), p10=(-.05, .30, .42), p11=(0, .50, .50)); sobe = P(p5=(-.22, -.40, .24), p6=(.03, -.14, .52), p7=(.02, .10, .86), p8=(0, .28, 1.22), p9=(0, .40, 1.60), p10=(0, .50, 1.98), p11=(0, .62, 2.34), cab=(.45, 1.), boca=30)
    A["gancho"] = an(11, (0, AG), (1.4, baixo, "o"), (3.2, sobe, "i"), (4.6, P(sobe, (.5, 1.), -12), "o"), (6, P(sobe, (.8, .5), -8)), (10, E), atraso=.4)
    # ---- rabo
    chi0 = P(p0=(-.35, -1.05, .55), p1=(-.05, -.90, .30), p2=(.30, -.50, .20), p9=(0, -.28, 1.50), p10=(0, -.24, 1.82), p11=(0, -.02, 1.98)); chi = P([(-.30, 1.22, .98), (-.50, .80, .84), (-.60, .32, .58), (-.50, -.12, .32), (-.22, -.44, .22), (.20, -.38, .24), (.18, -.22, .52), (.05, -.34, .86), (0, -.38, 1.18), (0, -.42, 1.50), (0, -.30, 1.80), (0, -.06, 1.92)])
    A["kick_front"] = an(10, (0, E), (1.6, chi0, "o"), (3.4, chi, "i"), (5, P(chi, p0=(-.10, 1.20, .86))), (9, E), atraso=.7, rabo=True)
    alto0 = P(p0=(.10, -.95, 1.50), p1=(.20, -1.02, 1.05), p2=(.20, -.85, .62), p3=(-.10, -.55, .32), p4=(-.38, -.12, .22), p5=(-.10, .18, .24), p6=(.22, -.05, .40), p7=(.10, -.28, .64), p8=(0, -.24, .92), p9=(0, -.12, 1.16), p10=(0, .04, 1.34), p11=(0, .24, 1.36), boca=6)
    alto1 = P([(0, .20, 2.42), (0, -.18, 2.18), (0, -.50, 1.86), (-.04, -.66, 1.44), (-.10, -.60, 1.00), (-.18, -.42, .60), (-.24, -.08, .32), (-.10, .24, .24), (.22, .22, .27), (.28, -.08, .42), (.10, -.18, .68), (.02, .04, .86)])
    alto2 = P([(0, 1.26, 1.22), (0, .98, 1.60), (0, .56, 1.80), (0, .10, 1.70), (0, -.26, 1.34), (-.05, -.38, .88), (-.18, -.26, .44), (-.24, .06, .24), (.02, .28, .24), (.28, .06, .34), (.18, -.16, .58), (.04, .0, .80)])
    A["kick_round"] = an(14, (0, E), (2.4, alto0, "o"), (4.2, alto1, "l"), (5.6, alto2, "l"), (7.4, P(alto2, p0=(0, 1.30, .92), p1=(0, 1.04, 1.36))), (10, P(alto0, p0=(.2, -.6, 1.2))), (13, E), atraso=.5, rabo=True)
    var0 = P(AG, p0=(-.45, -1.00, .12), p1=(-.10, -.95, .14), p2=(.28, -.55, .16)); var = P(AG, p0=(-.35, 1.32, .07), p1=(-.54, .90, .10), p2=(-.58, .44, .15), p3=(-.48, -.02, .18), p4=(-.18, -.40, .20), p5=(.24, -.36, .26), p6=(.30, .0, .38), p7=(.04, .20, .47), p8=(-.22, .0, .56), p9=(-.16, -.25, .70), p10=(0, -.24, .94), p11=(0, -.02, 1.04))
    A["crouch_kick"] = an(12, (0, AG), (2.2, var0, "o"), (4.2, var, "i"), (6.2, P(var, p0=(-.05, 1.28, .07))), (11, AG), atraso=.7, rabo=True)
    # ---- defesa e pancada
    A["block"] = an(3, (0, P(mistura(E, DEF, .6))), (1.5, DEF, "o"), (2, DEF), atraso=.3)
    for q in A["block"]: q["cab"] = DEF["cab"]
    DA = P(AG, (1., -.6), -14, p8=(-.10, .24, .62), p9=(-.24, .0, .74), p10=(-.08, -.26, .80), p11=(0, -.18, .98)); A["crouch_block"] = an(3, (0, mistura(AG, DA, .6)), (1.5, DA, "o"), (2, DA), atraso=.3)
    A["hit_high"] = an(7, (0, P(p10=(0, -.30, 1.82), p11=(0, -.22, 2.00), cab=(1., .4), boca=14)), (1.5, P(p7=(.02, -.26, .86), p8=(0, -.34, 1.18), p9=(0, -.50, 1.46), p10=(0, -.74, 1.66), p11=(0, -.80, 1.90), cab=(.35, 1.), boca=26), "o"), (6, E), atraso=.7)
    A["hit_low"] = an(7, (0, P(p7=(.02, -.34, .86), p8=(0, -.34, 1.18), cab=(1., -.5), boca=16)), (1.5, P(p7=(.02, -.52, .84), p8=(0, -.62, 1.16), p9=(0, -.46, 1.42), p10=(0, -.12, 1.54), p11=(0, .16, 1.46), cab=(.7, -.8), boca=24), "o"), (6, E), atraso=.7)
    A["crouch_hit"] = an(7, (0, P(AG, (1., .3), 14, p11=(0, -.18, 1.06))), (1.5, P(AG, (.5, .9), 24, p9=(-.24, -.32, .64), p10=(-.08, -.54, .82), p11=(0, -.52, 1.04)), "o"), (6, AG), atraso=.6)
    voa = P(p3=(-.15, .20, .22), p5=(-.22, -.62, .34), p6=(.05, -.72, .66), p7=(.02, -.74, 1.02), p8=(0, -.86, 1.34), p9=(0, -1.08, 1.56), p10=(0, -1.34, 1.52), p11=(0, -1.52, 1.34), cab=(-.7, .6), boca=26, giro=(0, 5, 20))
    tomba = P(CAI, (-.8, -.2), 20, (0, 25, 45), -.5, p6=(.04, -.52, .34), p7=(.26, -.72, .44), p8=(.20, -1.02, .42), p9=(-.02, -1.20, .30), p10=(-.16, -1.40, .20), p11=(-.28, -1.58, .17)); quica = P(CAI, (-.6, .25), 14, (0, 25, 55), -.7, p9=(-.06, -1.10, .24), p10=(-.22, -1.32, .34), p11=(-.38, -1.46, .36))
    A["knockdown"] = an(15, (0, P(p10=(0, -.30, 1.82), p11=(0, -.26, 2.00), cab=(1., .5), boca=20)), (3, voa, "o"), (6, tomba, "i"), (8, quica, "o"), (10, CAI, "i"), (14, CAI), atraso=.6)
    meio = P(p5=(-.22, -.46, .24), p6=(.10, -.60, .40), p7=(.10, -.78, .70), p8=(.04, -.72, 1.02), p9=(0, -.46, 1.20), p10=(0, -.16, 1.16), p11=(0, .06, 1.00), cab=(.7, -.8), boca=8)
    A["getup"] = an(13, (0, CAI), (3, P(CAI, (.4, -.3), 4, (0, 10, 20), -.6, p10=(-.20, -1.26, .24), p11=(-.30, -1.18, .40))), (7.5, meio), (12, E), atraso=1.2)
    r1 = P([(.30, -.10, .06), (.42, .10, .1), (.15, .10, .15), (-.25, .20, .19), (-.48, -.05, .2), (-.36, -.40, .22), (.0, -.50, .24), (.30, -.62, .28), (.20, -.92, .34), (-.05, -.86, .50), (-.10, -.62, .62), (-.05, -.36, .60)], cab=(1., -.1), lado=-.1, boca=-10)
    A["rola"] = an(11, (0, CAI), (3.4, r1), (7, P(AG, (1., -.1), -10)), (10, E), atraso=.9)
    # ---- agachar, pular, arrancar
    A["crouch"] = vivo(12, AG, lambda t, i: (.03 * S(t - i * .06) * (i > 7), .03 * S(t + .25 - i * .06) * (i > 7), .015 * S(t - i * .08) * (i > 5))); A["crouch_down"] = an(3, (0, mistura(E, AG, .35)), (2, AG, "o"), atraso=.3)
    mola = P(AR, p0=(.05, -.40, .22), p1=(.20, -.25, .30), p2=(.10, .10, .48))
    A["jump"] = an(15, (0, mistura(E, AG, .5)), (2, mola, "o"), (5, AR), (9, P(AR, (1., -.5), 4, p0=(-.05, -.75, .52), p1=(.14, -.42, .42))), (12, mistura(AR, E, .55)), (14, mistura(E, AG, .35)), atraso=.9)
    rab0 = P(AR, p0=(-.30, -.95, 1.05), p1=(-.10, -.72, .78), p2=(.16, -.34, .60)); rab = P(AR, p0=(-.18, 1.18, .74), p1=(-.32, .80, .62), p2=(-.36, .36, .58), p3=(-.30, -.05, .66), p4=(-.10, -.34, .80), p5=(.16, -.30, .98), p6=(.14, -.10, 1.14), p7=(.0, -.12, 1.34), p8=(0, -.22, 1.54), p9=(0, -.30, 1.74), p10=(0, -.22, 1.94), p11=(0, .0, 2.02))
    A["jump_kick"] = an(8, (0, AR), (1.2, rab0, "o"), (2.8, rab, "i"), (5, P(rab, p0=(-.08, 1.12, .62))), (7, AR), atraso=.5, rabo=True)
    mer = P(AR, p6=(.12, -.36, 1.24), p7=(.06, -.22, 1.52), p8=(0, .06, 1.72), p9=(0, .38, 1.68), p10=(0, .66, 1.44), p11=(0, .88, 1.16), cab=(.8, -.7), boca=28)
    A["jump_punch"] = an(10, (0, AR), (1.4, P(AR, (1., .1), 14, p9=(0, -.30, 1.74), p10=(0, -.36, 1.98), p11=(0, -.16, 2.14)), "o"), (3, mer, "i"), (4.2, P(mer, (.8, -.75), -12), "o"), (7.6, P(mer, (.8, -.75), -12)), (9, AR), atraso=.4)
    corre = P(p0=(.35, -1.35, .10), p1=(.30, -.82, .12), p2=(.15, -.30, .15), p5=(-.20, -.28, .24), p6=(.03, .02, .48), p7=(.02, .20, .76), p8=(0, .34, 1.04), p9=(0, .44, 1.32), p10=(0, .60, 1.54), p11=(0, .84, 1.58), boca=6); recua = P(p0=(.30, -.80, .10), p6=(.05, -.62, .50), p7=(.02, -.66, .84), p8=(0, -.60, 1.16), p9=(0, -.64, 1.46), p10=(0, -.56, 1.74), p11=(0, -.34, 1.88), cab=(1., -.35), boca=-8)
    A["dash_fwd"] = an(4, (0, mistura(E, corre, .5)), (1.4, corre, "o"), (3, mistura(E, corre, .4)), atraso=.6); A["dash_back"] = an(4, (0, mistura(E, recua, .5)), (1.4, recua, "o"), (3, mistura(E, recua, .4)), atraso=.6)
    # ---- entrada e vitória
    ergue = P(p5=(-.20, -.40, .24), p6=(.04, -.30, .56), p7=(.02, -.18, .94), p8=(0, -.18, 1.30), p9=(0, -.26, 1.66), p10=(0, -.24, 2.00), p11=(0, -.02, 2.20), cab=(1., .35), boca=34)
    A["intro"] = an(21, (0, MONTE), (4, P(MONTE, (.8, -.3), -10, p11=(.08, -.04, .80))), (9, P(AG, (1., .2), 0)), (12.5, ergue, "o"), (15.5, P(ergue, (1., .30), 38)), (20, E), atraso=1.4)
    alta = P(ergue, (1., -.45), -14)
    A["victory"] = an(23, (0, E), (4, P(AG, (1., -.2), -12)), (9, ergue, "o"), (13, P(ergue, (.9, .6), 38)), (17, alta), (22, P(alta, (1., -.5), -14, p11=(0, .02, 2.18))), atraso=1.2)
    # dança: primeiro o pescoço balança para a frente e para trás com o rabo marcando o tempo; depois ela sobe e desce em caracol
    d = lambda t, i: (.22 * S(4 * t - i * .10) * max(0, i - 5) / 6, .30 * S(4 * t - (11 - i) * .07) * max(0, i - 6) / 5 + (.10 * S(4 * t) if i < 2 else 0), .06 * S(8 * t - i * .08) * (i > 5) + (.42 * max(0, S(8 * t)) if i == 0 else .14 * max(0, S(8 * t)) if i == 1 else 0)) if t < .5 else (.22 * S(4 * t - i * .16) * (i > 4), .24 * S(4 * t - i * .20) * max(0, i - 5) / 6, -.44 * max(0, i - 6) / 5 * (.5 - .5 * math.cos(2 * math.pi * 4 * (t - .5))) + (.42 * max(0, S(8 * t)) if i == 0 else .14 * max(0, S(8 * t)) if i == 1 else 0))
    A["passinho"] = vivo(72, E, d, boca=lambda t: 16 * max(0, S(8 * t)) - 12)
    for q, alvo in ((q, tam(E["p"])) for q in A["passinho"]): q["p"] = estica(q["p"], alvo * .97)
    # ---- especiais: o corpo escorrega por um caminho que entra ou sai do chão (ver pose(): abaixo do chão, some no buraco)
    C = liso([tuple(q) for q in B]); s0 = TAM; s_ = lambda c: np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))][-1]; T0 = s_(C)
    des = np.vstack([C, liso([B[-1], (0, .38, 2.12), (0, .72, 1.96), (0, .92, 1.50), (0, .98, .90), (0, 1.0, .3), (0, 1.0, -.3)])[1:], [(0, 1.0, -9.)]])
    A["special"] = trilho(des, [T0, T0 + .10, T0 + .42, T0 + 1.0, T0 + 1.75, T0 + 2.55, T0 + 3.4, T0 + 4.25, T0 + 5.1, T0 + 5.9, T0 + 6.7, T0 + 7.4])
    for i, q in enumerate(A["special"]): q["boca"] = (0, 14, 24, 10, -14)[min(i, 4)]
    sai = np.vstack([[(0, .0, -9.)], liso([(0, .0, -.4), (0, .0, .2), (0, -.03, .9), (0, -.06, 1.5), (0, -.02, 2.0), (0, .02, 2.5)])]); b0 = 9. - .4; cres = trilho(sai, [b0 + x for x in (.75, 1.6, 2.35, 2.75, 2.85)])
    for i, q in enumerate(cres): q["boca"] = (30, 34, 34, -8, -12)[i]
    p12 = lambda q: dict(q, p=q["p"][np.linspace(0, 46, 12).round().astype(int)]); ult = p12(cres[-1]); ult["cab"] = np.array([.3, 1.]); fora = P(p0=(.05, -.10, -.6), p1=(.12, -.22, .05), p2=(.22, -.05, .14), p3=(-.10, .18, .16), p4=(-.34, -.08, .18), p5=(-.16, -.38, .26), p6=(.03, -.30, .60), p7=(.02, -.16, .98), p8=(0, -.16, 1.32), p9=(0, -.20, 1.66), p10=(0, -.12, 1.96), p11=(0, .06, 2.10), cab=(1., .1), boca=-8)
    A["serpente_irrompe"] = cres + anima(9, (0, mistura(ult, fora, .25)), (3.4, fora), (8, E), atraso=.6)
    arco = np.vstack([[(0, -.72, -9.)], liso([(0, -.72, -.3), (0, -.70, .2), (0, -.50, .85), (0, -.08, 1.14), (0, .36, .95), (0, .62, .3), (0, .66, -.3)]), [(0, .66, -9.)]]); a0 = 8.7
    A["serpente_arco"] = trilho(arco, [a0 + x for x in np.linspace(.6, 7.9, 14)])
    for q in A["serpente_arco"]: q["boca"] = -14
    peito = P(p2=(.30, -.10, .16), p5=(-.20, -.44, .24), p6=(.02, -.20, .40), p7=(.02, .14, .34), p8=(0, .46, .22), p9=(0, .78, .18), p10=(0, 1.08, .16), p11=(0, 1.36, .20), cab=(1., .10), boca=-14); topo = P(p5=(-.20, -.46, .24), p6=(.04, -.46, .58), p7=(.02, -.38, .96), p8=(0, -.36, 1.32), p9=(0, -.42, 1.68), p10=(0, -.34, 2.02), p11=(0, -.10, 2.22), cab=(1., .30), boca=20)
    vira = P(topo, (1., -.4), 16, p8=(0, -.16, 1.36), p9=(0, .04, 1.66), p10=(0, .36, 1.80), p11=(0, .70, 1.66))
    A["serpente_onda"] = an(15, (0, E), (4, topo), (5.4, topo), (6.6, vira, "i"), (7.8, peito, "l"), (10, peito), (14, E), atraso=.5)
    for a, qs in A.items():      # frente -> -y do modelo
        for q in qs: q["p"] = q["p"] * (1, -1, 1); q["cab"] = q["cab"] * (-1, 1)
    return A
