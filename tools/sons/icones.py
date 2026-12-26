"""Os sons que a gente associa a cada coisa (não o som real do material): lâmina faz "shiing", gelo tilinta, sombra sussurra,
robô faz servo, mola faz "boing". Cada função recebe r (acaso fixo) e devolve um mono. As notas ficam em Ré menor, o tom das músicas."""
from base import *

RE = {"D": 0, "E": 2, "F": 3, "G": 5, "A": 7, "Bb": 8, "C": 10}
PENTA = [0, 3, 5, 7, 10]                      # Ré menor sem as notas que brigam
def hz(nota): return 440 * 2 ** ((nota - 69) / 12)
def penta(k, base=62): return base + 12 * (k // 5) + PENTA[k % 5]

# ---------------------------------------------------------------- batidas
def baque(r, f0=120, f1=45, t60=0.25, d=0.35, sujo=1.6):
    f = f1 + (f0 - f1) * np.exp(-T(d) * 38); return bordas(satura(np.sin(fase(f)) * env(d, .0015, t60), sujo), .001, .03)
def estalo(r, t60=0.012, corte=1800, d=0.05): return alta(ruido(d, r), corte) * cai(d, t60) * 2
def tapa(r, f=900, t60=0.07, d=0.16):
    """o "paf" de filme de luta"""
    x = ruido(d, r); y = varre(x, curva_exp(d, (0, f * 3.2), (.02, f * 1.3), (d, f * .7)), .7) * env(d, .001, t60); return satura(y * 4, 1.5)
def soco(r, peso=0.5, brilho=0.7):
    """o "tchá" de filme de luta: estalo no meio e corpo embaixo"""
    a = 1 - peso * .45
    return soma((baque(r, 170 * a, 55 * a, .13 + peso * .2, .42, 2.2), .8), (satura(banda(ruido(.12, r), 700 * a, 3800) * cai(.12, .045 + .03 * peso) * 3, 1.5), .55 + .25 * brilho), (no_ataque(grav("sp:perc_snap", -9 - peso * 4 + r.uniform(-1, 1))), .75 * brilho),
        (no_ataque(grav("sp:sn_generic", -3 - peso * 4 + r.uniform(-.8, .8), d=.2)), .7), (no_ataque(grav("kit:impacts/impact-heavy-hard", -peso * 4 + r.uniform(-.6, .6))), .8), (no_ataque(grav("sp:drum_heavy_kick", -3 * peso)), .6 * peso))
def pedra(r, tam=0.5, cascalho=0.6, d=0.9):
    """rocha batendo e o cascalho caindo depois"""
    k = 1 - tam * .45; L = [(baque(r, 140 * k, 42 * k, .22 + tam * .25, .6, 2.6), .7), (satura(banda(ruido(.22, r), 230 * k, 2300) * cai(.22, .07 + .05 * tam) * 3, 1.5), .85), (no_ataque(grav("sp:perc_impact2", -6 - tam * 6 + r.uniform(-1, 1), d=.5)), .5), (no_ataque(grav("kit:appear-and-vanish/appear-burst", -2 - tam * 5 + r.uniform(-1, 1), d=d)), .25 + .6 * cascalho)]
    for i in range(int(8 + 30 * cascalho)):
        t = .03 + r.exponential(.17); q = r.uniform(.005, .02); f = np.exp(r.uniform(np.log(450), np.log(3600)))
        if t < d - .07: L.append((ressoa(ruido(q * 3, r) * cai(q * 3, q * 1.5), f, 2.2), r.exponential(.5) * cascalho * np.exp(-t * 2.6), t))
    return soma(*L)
def madeira(r, f=330, racha=0.0, d=0.6):
    """"toc" de tronco; racha = o quanto lasca"""
    s = 12 * np.log2(f / 330); L = [(grav("sp:tabla_te1", -7 + s + r.uniform(-.7, .7)), .9), (grav("sp:tabla_re", -8 + s * .5 + r.uniform(-1, 1)), 1), (modos(.22, [(f, 1, .13), (f * 1.53, .7, .1), (f * 2.42, .5, .08), (f * 3.8, .35, .05)], r, .02), .4), (baque(r, f * .5, f * .27, .1, .18), .5)]
    if racha: L.append((no_ataque(grav("kit:appear-and-vanish/appear-burst", 3 + s * .3 + r.uniform(-1, 1), d=d)), .85 * racha))
    return soma(*L)
def ossos(r, n=9, f=1000):
    """osso batendo em osso: "toc-toc-toc" solto, cada um de um tamanho"""
    L = []; t = 0
    for i in range(n): L.append((madeira(r, f * 2 ** r.uniform(-.7, .5), .12 if i % 3 == 0 else 0, .3), r.uniform(.5, 1) * (1 - .05 * i), t)); t += r.uniform(.03, .13) * (1 + .05 * i)
    return soma(*L)
def metal(r, f=520, t60=0.7, duro=0.6, d=None):
    """"clang": chapa grossa batendo"""
    d = d or min(1.6, t60 * 1.2 + .1); L = []
    for k, (m, a) in enumerate([(1, 1), (1.506, .55), (2.0, .6), (2.756, .9), (3.42, .5), (4.07, .55), (5.404, .75), (6.71, .45), (8.93, .4), (11.3, .3)]):
        for s in (0, 1): L.append((f * m * (1 + s * r.uniform(.002, .008)), a * (.55 if s else 1) * (duro ** (k * .25)), t60 / (1 + k * .32) * r.uniform(.8, 1.15)))
    return soma((modos(d, L, r, .006) * .25, 1), (estalo(r, .004 + .006 * duro, 2600), .55 * duro))
def lamina(r, d=0.7, f=3200, t60=0.6, raspa=0.6, sobe=0.03):
    """"shiing" de espada"""
    t = T(d); y = np.zeros(len(t))
    for k in range(13):
        ff = f * (1 + k * .19 + r.uniform(-.05, .05)); y += np.sin(fase(ff * (1 + sobe * (1 - np.exp(-t * 9))))) * r.uniform(.4, 1) * np.exp(-6.91 * t / (t60 * r.uniform(.45, 1.1))) * (1 + .4 * np.sin(2 * np.pi * r.uniform(5, 23) * t + r.uniform(0, 6)))
    y *= np.clip(t / .006, 0, 1) * .09; n = varre(ruido(d, r), curva_exp(d, (0, f * .9), (.07, f * 2.2), (d, f * 1.6)), 1.6) * env(d, .012, .13 + raspa * .12); return soma((y, 1), (n, raspa * .9))
def sino(r, nota=50, d=3.0, forca=1.0):
    """sino de igreja: "dong" """
    f = hz(nota); L = []
    for m, a, k in [(.5, .55, 1.25), (1, .8, 1), (1.189, .75, .75), (1.5, .35, .5), (2, 1, .6), (2.51, .32, .35), (2.67, .3, .32), (3.01, .42, .28), (4.17, .3, .2), (5.43, .2, .13), (6.8, .14, .09), (8.2, .09, .06)]:
        L += [(f * 2 * m, a, d * 1.1 * k), (f * 2 * m * (1 + r.uniform(.0012, .004)), a * .6, d * k)]
    return soma((norma(modos(d, L, r, .0008)), .75), (norma(toca([(0, nota, d, 115)], 14, 8, d=d, cauda=2)), .75), (norma(toca([(0, nota + 12, d, 110)], 14, 0, d=d, cauda=2)), .3), (metal(r, f * 6, .16, .9, .3), .45 * forca), (baque(r, 160, 80, .12, .2), .3 * forca))
def corrente(r, d=0.6, dens=45, f=2600):
    L = [(vazio(d), 0)]
    for t in np.cumsum(r.exponential(1 / dens, int(d * dens * 1.3))):
        if t < d - .05: q = r.uniform(.6, 1.8); L.append((modos(.09, [(f * q, 1, .05), (f * q * 1.83, .7, .035), (f * q * 2.71, .4, .02)], r, .03) + .5 * alta(ruido(.09, r), 4000) * cai(.09, .008), r.uniform(.15, .5) ** 1.3, t))
    return soma(*L)

# ---------------------------------------------------------------- vidro, gelo, brilho
def pingos(r, d, n, f0, f1, t0, t1, junta=0.25):
    """muitos tilintos miúdos, mais densos no começo"""
    L = [(vazio(d), 0)]
    for _ in range(n):
        t = r.exponential(junta * d); f = np.exp(r.uniform(np.log(f0), np.log(f1))); q = r.uniform(t0, t1)
        if t < d - .02: L.append((modos(min(q * 1.2, d - t), [(f, 1, q), (f * 2.32, .35, q * .5)], r, .02), r.exponential(.3) * (1 - .6 * t / d), t))
    return soma(*L)
def vidro(r, d=0.7, forca=0.6):
    """vidro estilhaçando"""
    return soma((alta(ruido(.12, r), 2800) * cai(.12, .05), .9 * forca), (pingos(r, d, int(40 + 60 * forca), 1900, 10500, .02, .16, .22), .42), (modos(.12, [(1450, .8, .05), (2350, .7, .04), (3900, .5, .03)], r, .05), .5), (no_ataque(grav("kit:foley/foley-glass-touch", r.uniform(-4, 3))), .4))
def tilinta(r, d=0.5, f=2100):
    """copo tocado: um "tim" limpo"""
    return soma((modos(d, [(f, 1, d * .9), (f * 1.004, .6, d * .8), (f * 2.32, .6, d * .5), (f * 4.25, .4, d * .3), (f * 6.6, .25, d * .15)], r, .004), .4), (estalo(r, .003, 4500), .25))
def gelo(r, d=0.6, dens=0.6):
    """gelo: estala e tilinta"""
    L = [(pingos(r, d, int(16 + 26 * dens), 2600, 7600, .05, .26, .35), .5)]
    for _ in range(int(26 * dens)):
        t = r.exponential(.3 * d)
        if t < d - .02: L.append((alta(ruido(.014, r), r.uniform(1500, 5000)) * cai(.014, r.uniform(.002, .008)), r.uniform(.2, 1.1) * (1 - t / d), t))
    return soma(*L)
def brilho(r, notas=(0, 2, 4, 5, 7), passo=0.045, base=74, instr=9, d=1.0, vol=1.0, desce=False):
    """pó mágico: notinhas subindo + chiado fino"""
    q = list(notas)[::-1] if desce else list(notas); n = [(i * passo + r.uniform(0, .008), penta(k, base), .5, 70 + int(r.uniform(-8, 14))) for i, k in enumerate(q)]
    x = toca(n, instr, d=d); return soma((norma(x), .7 * vol), (alta(ruido(d, r), 6500) * sino_env(d, .12, .08), .05 * vol), (pingos(r, d, 14, 4200, 9500, .05, .2, .4), .12 * vol))

# ---------------------------------------------------------------- ar, areia, água, tinta, fogo
def vento(r, d=0.3, f0=500, f1=2200, f2=700, q=1.0, meio=0.42, largura=0.2, peso=0.3):
    """algo cortando o ar"""
    x = varre(ruido(d, r), curva_exp(d, (0, f0), (d * meio, f1), (d, f2)), q) * sino_env(d, d * meio, d * largura); g = baixa(ruido(d, r, 1.2), 260) * sino_env(d, d * (meio + .06), d * largura) * peso; return bordas(x * 2.2 + g * 1.6, .004, .02)
def areia(r, d=0.5, meio=0.3, larg=0.18, f=4200):
    n = N(d); g = r.random(n) ** 14; g = baixa(g / g.std(), 900); x = varre(ruido(d, r), curva_exp(d, (0, f * .6), (d * meio, f * 1.4), (d, f * .7)), .7); return x * (.45 + .55 * np.clip(g, 0, 3)) * sino_env(d, d * meio, d * larg) * 2.4
def guizo(r, d=0.6, hz_=62, f=6200):
    """guizo de cascavel"""
    t = T(d); p = .5 + .5 * np.sin(fase(hz_ * (1 + .06 * lento(d, r, 7, -1, 1)))); return banda(ruido(d, r), f * .62, f * 1.7) * p ** 3 * 2.2 * curva(d, (0, 0), (.05, 1), (d * .7, .8), (d, 0))
def bolha(r, f=600, d=0.06): return np.sin(fase(f * (1 + np.linspace(0, r.uniform(.4, 1.3), N(d))))) * env(d, .003, d * .85)
def bolhas(r, d=0.6, n=14, f0=280, f1=1500):
    L = [(vazio(d), 0)]
    for _ in range(n):
        t = r.uniform(0, max(.01, d - .13)); L.append((bolha(r, np.exp(r.uniform(np.log(f0), np.log(f1))), r.uniform(.03, .11)), r.uniform(.2, .8), t))
    return soma(*L)
def agua(r, d=1.0):
    """pedaço de cachoeira gravada (ambi_sauna): é o corpo de todo som molhado"""
    a = grav("sp:ambi_sauna"); i = int(r.uniform(.2, len(a) / SR - d - .2) * SR); return norma(a[i:i + N(d)])
def respingo(r, d=0.7, forca=0.7, f=1500):
    """splash"""
    x = agua(r, d) * curva(d, (0, 0), (.012, 1), (.1 + .05 * forca, .75), (.3, .28), (d, 0)); y = varre(ruido(d, r), curva_exp(d, (0, f * .5), (.03, f * 1.7), (d, f * .9)), .6) * env(d, .008, .22 + .25 * forca)
    return soma((x, 1.3), (y, .6), (baque(r, 170, 60, .12, .2), .5 * forca), (bolhas(r, d, int(8 + 14 * forca), 350, 1800), .25, .05), (no_ataque(grav("kit:everyday-props/props-splash", -3 * forca)), .7))
def gosma(r, d=0.4, f=700, umido=0.6):
    """tinta grossa: "splat" molhado"""
    x = varre(ruido(d, r), curva_exp(d, (0, f * 4.5), (.05, f * 1.1), (.12, f * 1.9), (d, f * .5)), 2.6) * env(d, .003, .13); return soma((satura(x * 4, 1.6), .75), (baque(r, 170, 60, .13, .22), .65), (bolhas(r, d, int(4 + 9 * umido), 130, 620), .55 * umido, .03))
def fogo(r, d=0.6, sobe=0.25, f=700, crepita=0.5):
    """"fuuush" de labareda"""
    m = lento(d, r, 13, .6, 1.0); e = curva(d, (0, 0), (d * sobe, 1), (d, 0)); x = varre(ruido(d, r, .8), curva_exp(d, (0, f * .35), (d * sobe, f * 1.9), (d, f * .5)), .55) * e * m; L = [(x, 2.6), (baixa(ruido(d, r, 1.6), 150) * e, 1.2), (alta(ruido(d, r), 3500) * e ** 2 * m, .1)]
    for _ in range(int(16 * crepita * d)): t = r.uniform(.05, .95) * d; L.append((banda(ruido(.02, r), 900, 5200) * cai(.02, r.uniform(.003, .012)), min(.5, r.exponential(.16)), min(t, d - .025)))
    return soma(*L)
def vapor(r, d=0.4, f=5200): return soma((alta(ruido(d, r), f * .5) * curva(d, (0, 0), (.008, 1), (d * .5, .5), (d, 0)), .9), (banda(ruido(d, r), f * .17, f * .8) * env(d, .004, d * .55), .6), (baixa(ruido(d, r, 1), 420) * env(d, .004, .1), .9))
def asas(r, d=0.6, hz_=9, f=520):
    """asas de pena batendo: "fup, fup, fup" macio, cada batida diferente da outra"""
    L = [(vazio(d), 0)]; t = 0
    while t < d - .05:
        q = min(r.uniform(.85, 1.15) * 1.5 / hz_, d - t); L.append((varre(ruido(q, r, .6), curva_exp(q, (0, f * .7), (q * .4, f * 2.1), (q, f * .6)), .6) * sino_env(q, q * .42, q * .19), r.uniform(.7, 1.1) * 2.6, t)); L.append((baixa(ruido(q, r, 1.3), 190) * sino_env(q, q * .5, q * .17), 1.6, t)); t += r.uniform(.9, 1.1) / hz_
    return soma(*L)
# ---------------------------------------------------------------- energia, máquina, sombra
def raio(r, d=0.35, f=100, forca=0.7):
    """choque: "bzzt" com estalos"""
    n = N(d); u = lambda k: np.repeat(r.uniform(-1, 1, n // k + 2), k)[:n]; g = baixa((u(100) > -.35).astype(float), 2200); s = serra(f * (1 + .3 * u(240)), None) + .7 * serra(f * 2.02 * (1 + .2 * u(170)), None)
    x = banda(s, 500, 5600, 1) * (.3 + g) + banda(ruido(d, r), 1800, 7500) * g; x = pico(pico(x, 2400, 2, 7), 4300, 3, 5); L = [(satura(x * .55, 2) * curva(d, (0, 0), (.002, 1), (d * .5, .65), (d, 0)), .7 * forca + .25), (norma(dura(grav("kit:digital/digital-static", -3), d)) * curva(d, (0, 1), (d, 0)), .3)]
    for _ in range(int(7 * forca) + 1): L.append((banda(ruido(.03, r), 1000, 8000) * cai(.03, r.uniform(.003, .014)), r.uniform(.7, 2.2), r.uniform(0, d * .7)))
    return soma(*L)
def trovao(r, d=2.6, forca=1.0):
    """estala e sai rolando"""
    L = []
    for i in range(int(4 + 4 * forca)): t = 0 if i == 0 else r.uniform(.01, .16); L.append((varre(ruido(.3, r), curva_exp(.3, (0, 5200), (.3, 420)), .45) * cai(.3, r.uniform(.05, .2)), r.uniform(.6, 1) * 2.0 * (1 if i == 0 else .7), t))
    m = np.maximum(.12, lento(d, r, 7, -.1, 1.15)) * curva_exp(d, (0, .7), (.15, 1), (d * .5, .4), (d, .015)); L.append((baixa(ruido(d, r, 1.5), 210, 3) * m, 3.4 * forca, .02)); L.append((baque(r, 95, 30, .7, .9, 2.4), .9 * forca)); return soma(*L)
def sombra(r, d=0.7, meio=0.6, f=500):
    """vulto passando: sopro ao contrário + sussurro"""
    x = varre(ruido(d, r, .4), curva_exp(d, (0, f * .5), (d * meio, f * 2.4), (d, f * .5)), 2.4) * curva(d, (0, 0), (d * meio, 1), (min(d, d * meio + .12), .25), (d, 0)) ** 1.6; return soma((x, 2.4), (sussurro(r, d, f=1.0), .5), (np.sin(fase(curva_exp(d, (0, 70), (d * meio, 48), (d, 38)))) * curva(d, (0, 0), (d * meio, 1), (d, 0)), .4))
def sussurro(r, d=0.6, f=1.0):
    """gente cochichando, sem palavra"""
    L = []
    for _ in range(max(2, int(d * 7))):
        q = r.uniform(.07, .17); v = VOGAIS[r.choice(list("aeiou"))]; x = ruido(q, r); L.append((sum(ressoa(x, k * f, 9) * g for k, g in zip(v[:4], (1, .9, .7, .4))) * sino_env(q, q * .4, q * .25), r.uniform(.4, 1) * 2.2, r.uniform(0, max(.01, d - q)))); L.append((alta(ruido(.06, r), 4500) * sino_env(.06, .03, .015), r.uniform(.05, .3), r.uniform(0, max(.01, d - .07))))
    return soma((vazio(d), 0), *L)
def servo(r, d=0.35, f0=170, f1=430, sobe=0.6):
    """motor de robô: engrenagem de verdade + zunido"""
    f = curva_exp(d, (0, f0), (d * sobe, f1), (d, f1 * .93)) * (1 + .01 * np.sin(2 * np.pi * 47 * T(d))); x = serra(f * 3.01) * .5 + np.sin(fase(f * 7.03)) * .5 + serra(f * 1.0) * .2; x = pico(banda(x, 500, 5200), 2300, 2, 6) * curva(d, (0, 0), (.02, 1), (d * .85, .9), (d, 0))
    k = norma(dura(grav("sp:mehackit_robot2", -5 + r.uniform(-1, 1), ini=.1 * r.random()), d)); m = norma(dura(grav("sp:mehackit_robot3", -7 + 12 * np.log2(f1 / 430) * .5), d)) * curva(d, (0, .2), (d * sobe, 1), (d, .3)); return bordas(soma((x, .22), (k, .5), (m, .45)), .003, .02)
def trava(r, f=300, d=0.3):
    """peça pesada encaixando: "ka-tchunk" """
    return soma((metal(r, f, .14, .7, .25), .9), (baque(r, 130, 55, .1, .16), .7), (no_ataque(grav("kit:mechanical/mechanical-lock-heavy", -4)), .8), (metal(r, f * .74, .2, .5, .3), .8, .055), (baque(r, 110, 45, .14, .2), .8, .055))
def pistao(r, d=0.5): return soma((trava(r, 240), .8), (vapor(r, d), .55, .03), (baque(r, 150, 40, .22, .3, 2.4), .9, .02))
def mola(r, d=0.7, f=190):
    """boing"""
    t = T(d); ff = f * (1 + .35 * np.exp(-t * 5) * np.sin(2 * np.pi * (9 * t + 9 * t ** 2))); x = sum(np.sin(fase(ff * k)) / k ** .7 for k in range(1, 9)); fo = curva_exp(d, (0, 2600), (d, 700)); return soma((varre(x, fo, 1.6) * env(d, .002, d * .9), .5), (metal(r, 900, .12, .6, .2), .35))
def tique(r, agudo=1.0): return soma((modos(.05, [(2100 * agudo, 1, .02), (3400 * agudo, .8, .014), (820 * agudo, .7, .025)], r, .01), .7), (estalo(r, .0015, 3000, .02), .5))
def corda_dada(r, d=0.6, passo=0.062):
    """dando corda no relógio: "tec-tec-tec-tec", cada dente da catraca separado"""
    L = [(vazio(d), 0)]; t = 0; k = 0
    while t < d - .04: L.append((modos(.035, [((2350, 2750)[k % 2] * (1 + t * .35), 1, .011), (4700, .6, .007), (980, .5, .012)], r, .02), r.uniform(.5, .7), t)); L.append((estalo(r, .0018, 3200, .02), .5, t)); t += passo * r.uniform(.95, 1.05) * (1 - .25 * t / d); k += 1
    return soma(*L)
def laser(r, d=0.35, f0=2600, f1=240, curva_=0.35):
    """pistola de raio de filme antigo"""
    t = T(d); f = f1 + (f0 - f1) * np.exp(-t / (d * curva_) * 2.2); x = np.sin(fase(f) + 1.4 * np.sin(fase(f * .5))) + .35 * np.sin(fase(f * 2.01)); return bordas(satura(x, 1.4) * env(d, .002, d * .9) * (1 + .25 * np.sin(2 * np.pi * 34 * t)), .001, .02) * .7
def portal(r, d=0.8, nota=50, abre=0.45, brilha=0.6):
    """"vwoom": passagem se abrindo"""
    f = hz(nota); x = serra(f * 1.004, d) + serra(f * .996, d) + .7 * serra(f * 1.5, d) + .5 * serra(f * 2.003, d); c = varre(x, curva_exp(d, (0, 170), (d * abre, 900 + 2600 * brilha), (d, 240)), 1.3, "baixa"); m = 1 + .3 * np.sin(2 * np.pi * 8.5 * T(d)); return soma((c * m * curva(d, (0, 0), (d * abre, 1), (d, 0)), .3), (varre(ruido(d, r), curva_exp(d, (0, 500), (d * abre, 5200), (d, 900)), 1.1) * curva(d, (0, 0), (d * abre, 1), (d, 0)), .6 * brilha))
def zumbido(r, d=0.6, nota=38, aspero=0.5):
    """"vuuum" de máquina acordando"""
    f = curva_exp(d, (0, hz(nota) * .5), (d * .7, hz(nota)), (d, hz(nota) * 1.02)); x = serra(f) + serra(f * 1.007) + quadrada(f * .5); return varre(x, curva_exp(d, (0, 120), (d * .75, 700 + 1800 * aspero), (d, 500)), 2.0, "baixa") * curva(d, (0, 0), (d * .75, 1), (d, 0)) * .4

# ---------------------------------------------------------------- vozes
VOGAIS = {"a": (790, 1250, 2600, 3500, 4600), "A": (660, 1080, 2500, 3400, 4500), "e": (530, 1800, 2500, 3500, 4600), "i": (300, 2250, 2950, 3600, 4700), "o": (500, 880, 2450, 3300, 4400), "u": (330, 820, 2300, 3300, 4300), "x": (600, 1250, 2500, 3400, 4500)}
def trato(x, F, larg=1.0, B=64):
    """passa a fonte pela boca: F = curvas dos 5 formantes"""
    for k in range(5):
        bw = (85, 105, 150, 230, 320)[k] * larg; f = F[k]; y = np.empty(len(x)); z = np.zeros(2); q = np.exp(-np.pi * bw / SR)
        for i in range(0, len(x), B): c = 2 * q * np.cos(2 * np.pi * min(f[i], SR * .45) / SR); y[i:i + B], z = signal.lfilter([1 - c + q * q], [1, -c, q * q], x[i:i + B], zi=z)
        x = y
    return x
def voz(r, d, f0, fala, corpo=1.0, sopro=0.35, rouco=0.3, h=0.05, amp=None):
    """esforço de gente, sem palavra. f0 = [(tempo, Hz)], fala = [(tempo, vogal)], corpo < 1 = maior/grave, > 1 = menor/aguda"""
    t = T(d); f = curva_exp(d, *f0); f = f * (1 + .012 * baixa(r.standard_normal(len(t)), 90) * 8 + .02 * lento(d, r, 9, -1, 1)); p = fase(f); s = serra(f); s = baixa(s, 2600 + 2200 * (1 - sopro), 1)
    s *= 1 - rouco * .45 * (np.sin(p / 2) > 0) - rouco * .3 * (.5 + .5 * np.sin(2 * np.pi * 68 * t + 2 * np.sin(2 * np.pi * 23 * t))); aber = np.clip(np.sin(p), 0, 1) * .7 + .3; n = alta(ruido(d, r), 350) * 1.1
    A = amp or [(0, 0), (.02, 1), (d * .45, .85), (d, 0)]; a = curva(d, *A); v = curva(d, (0, 0), (h, 0), (h + .025, 1), (d, 1)); hh = curva(d, (0, 1), (h, 1), (h + .04, sopro), (d * .7, sopro), (d, sopro + .4))
    src = s * a * v * (1 - .35 * sopro) + n * a * hh * (aber * v + (1 - v)) * .8; tp = [q for q, _ in fala]; F = [np.interp(t, tp, [VOGAIS[g][k] * corpo for _, g in fala]) for k in range(5)]; F[0] = np.maximum(F[0], f * 1.02)
    y = trato(src, F, 1.15); y = alta(y, 110); return satura(norma(pico(y, 3000 * corpo, 1.2, 5)) * 1.1, 1.3)
def fera(r, d, f0, boca=(480, 1150, 2300, 3300, 4300), ronco=0.6, ar=0.4, hz_=32, amp=None, abre=None):
    """bicho: rosnado, rugido, urro. ronco = tremor da garganta"""
    t = T(d); f = curva_exp(d, *f0) * (1 + .05 * lento(d, r, 14, -1, 1) + .02 * baixa(r.standard_normal(len(t)), 120) * 6); p = fase(f); s = serra(f) + .6 * serra(f * .5) * ronco; trem = 1 - ronco * .8 * (.5 + .5 * np.sin(fase(hz_ * (1 + .25 * lento(d, r, 11, -1, 1))))) ** 1.5
    n = ruido(d, r, .5) * 1.8; src = (s * (1 - ar * .5) + n * ar * (.4 + .6 * np.clip(np.sin(p), 0, 1))) * trem; m = curva(d, *(abre or [(0, .8), (d * .4, 1.15), (d, .85)])); y = trato(src, [b * m if k < 2 else np.full(len(t), float(b)) for k, b in enumerate(boca)], 1.5); a = curva(d, *(amp or [(0, 0), (.05, 1), (d * .6, .8), (d, 0)])); return satura(norma(alta(y, 55) * a), 1.8)
def rugido(r, pts=((0, 0), (.3, 2), (.9, -5)), garganta=0.35, ini=0.0, f=(70, 105, 58)):
    """fera grande: uma porta pesada rangendo, tocada grave, com garganta por cima"""
    x = norma(fita(grav("sp:perc_door", ini=ini), *pts)); d = len(x) / SR; x = x * curva(d, (0, 0), (.05, 1), (d * .7, .9), (d, 0)); g = fera(r, d, [(0, f[0]), (d * .3, f[1]), (d, f[2])], (520, 1100, 2100, 3000, 4000), .7, .9, 34); return soma((x, 1), (g[:len(x)], garganta))
def uivo(r, d=1.8, a=349, b=543):
    """uivo de lobo, com a distância junto (medidas achadas por busca com o classificador)"""
    t = T(d); k = d / 1.7; f = curva_exp(d, (0, a * .75), (.09 * k, a), (.2 * k, b * .95), (.45 * k, b), (1.0 * k, b * .863), (1.35 * k, b * .71), (d, a * .7)) * (1 + .011 * np.sin(2 * np.pi * 5.1 * t) * curva(d, (0, 0), (.5 * k, 1), (d, 1)) + .01 * lento(d, r, 9, -1, 1) + .003 * baixa(r.standard_normal(len(t)), 60) * 6)
    p = fase(f); s = sum(np.sin(p * n) * .29 ** (n - 1) for n in range(1, 9)) + ruido(d, r) * .235 * (.4 + .6 * np.clip(np.sin(p), 0, 1)); q = (0, .3 * k, 1.1 * k, d)
    y = trato(s, [np.interp(t, q, (515, 735, 698, 478)), np.interp(t, q, (975, 1219, 1158, 914))] + [np.full(len(t), float(v)) for v in (2500, 3400, 4400)], 1.66); return norma(mono(sala(norma(alta(y, 180) * curva(d, (0, 0), (.1 * k, .7), (.45 * k, 1), (1.15 * k, .9), (d, 0))), 1.2, .25)))
def coro(r, notas=(50, 57, 62, 65), d=1.4, forca=92, vogal=52, sobe=0.0): return toca([(sobe * i, n, d * .8, forca) for i, n in enumerate(notas)], vogal, d=d, cauda=1.2)

# ---------------------------------------------------------------- mais associações
def rangido(r, d=0.6, f=48, corpo=1.0):
    """galho ou corda sob peso: estalos que apertam, só na madeira (sem grave, para não virar outra coisa)"""
    y = vazio(d); a = 0.0
    while a < d - .02:
        k = a / d; i = int(a * SR); m = min(150, len(y) - i); y[i:i + m] += r.uniform(.4, 1) * (.5 + .5 * np.sin(np.pi * min(1, k * 1.15))) * r.standard_normal(m); a += r.uniform(.8, 1.2) / (f * (.36 + .74 * np.sin(np.pi * k * .8)))
    x = sum(ressoa(y, 1008 * corpo ** .5 * z * (1 + .06 * r.standard_normal()), 3.8) * v for z, v in ((1, 1), (1.67, .9), (2.7, .8), (4.3, .6), (6.6, .4)))
    return norma(alta(norma(x) + .13 * norma(varre(ruido(d, r), curva(d, (0, 1000), (d * .5, 2000), (d, 1200)), 2)), 660) * curva(d, (0, .4), (d * .5, 1), (d, .1)))
def folhas(r, d=0.4):
    """folhagem: muitos estalinhos secos por cima de um sopro"""
    y = vazio(d)
    for _ in range(int(d * 170)):
        k = r.uniform(.004, .02); g = banda(ruido(k, r), r.uniform(1700, 4000), r.uniform(5500, 10500)) * sino_env(k, k * .35, k * .22) * r.uniform(.1, 1) ** 2; i = int(r.uniform(0, max(.001, d - k)) * SR); y[i:i + len(g)] += g[:len(y) - i]
    return soma((norma(y * curva(d, (0, .3), (d * .3, 1), (d * .7, .7), (d, .1))), .8), (areia(r, d, .35, .2, 5200), .35))
def sonar(r, d=1.2, f=880): return ecos(dura(modos(.5, [(f, 1, .4), (f * 2.0, .12, .2)], r), .5), .24, .38, int(d / .24) - 1, 1500)[:N(d)]
def multidao(r, d=0.35, n=14, f=120, vogal="a", corpo=0.95):
    """tropa gritando junto: "HÁ!" """
    L = []
    for i in range(n): b = f * r.uniform(.82, 1.35); L.append((voz(r, d * r.uniform(.85, 1.1), [(0, b * .95), (.05, b * 1.3), (d * .85, b * .85)], [(0, "x"), (.06, vogal), (d, "A")], corpo * r.uniform(.92, 1.12), .35, .4, .03), r.uniform(.4, 1), r.uniform(0, .035)))
    return norma(soma(*L))
def inseto(r, d=0.6, f=379):
    """zunido de inseto grande: duas asas batendo fora de passo (medidas achadas por busca)"""
    x = 0
    for _ in range(2): p = fase(f * r.uniform(.8, 1.2) * (1 + .158 * lento(d, r, 9.6, -1, 1) + .05 * baixa(r.standard_normal(N(d)), 200))); x = x + np.tanh(4.59 * (np.sin(p) + .5 * np.sin(2 * p + 1.1) + .3 * np.sin(3 * p + .4))) * lento(d, r, 6.7, .11, 1) * r.uniform(.3, 1)
    return norma(norma(banda(x, 314, 3990)) + .12 * norma(alta(ruido(d, r), 3000)) * lento(d, r, 30, 0, 1))
def desliga(r, d=1.5, nota=45):
    """máquina grande perdendo a força: "vuuuuom" para baixo"""
    f = curva_exp(d, (0, hz(nota)), (d * .35, hz(nota) * .94), (d, hz(nota) * .2)); return varre(serra(f) + serra(f * 1.01), curva_exp(d, (0, 2200), (d, 160)), 1.4, "baixa") * curva(d, (0, .9), (d * .7, .7), (d, 0)) * .4
def baleia(r, d=1.6, f=170):
    """canto de bicho grande no fundo"""
    ff = curva_exp(d, (0, f), (d * .3, f * 1.9), (d * .65, f * 1.35), (d, f * .7)) * (1 + .015 * np.sin(2 * np.pi * 4.1 * T(d))); x = sum(np.sin(fase(ff * k)) * g for k, g in ((1, 1), (2, .45), (3, .3), (4, .12))); return norma(x * curva(d, (0, 0), (d * .2, 1), (d * .7, .8), (d, 0)))
def robo(r, x, f=55):
    """passa um bicho ou uma voz pelo alto-falante de um robô"""
    t = np.arange(len(x)) / SR; c = np.sign(np.sin(2 * np.pi * f * t)) * .5 + np.sin(2 * np.pi * f * 2.0 * t) * .5; y = x * (.35 + .65 * c); k = max(1, int(5)); y = np.repeat(y[::k], k)[:len(x)]; y = np.pad(y, (0, len(x) - len(y))); return norma(satura(pico(banda(y, 90, 5200), 1100, 1.5, 6) * 1.6, 1.6))
def caixinha(r, notas, passo=0.13, d=None, morre=False):
    """caixinha de música; morre = a corda acaba e ela vai parando"""
    t = 0; n = []
    for i, k in enumerate(notas): n.append((t, k, .6, 88 - 3 * i)); t += passo * (1 + (.32 * i if morre else 0))
    x = toca(n, 10, d=d or t + .8, cauda=1.0); return norma(x)
def esforco(r, tipo, b, corpo, sopro=.5, rouco=.3):
    """as vozes curtas de luta; b = altura da voz (Hz), corpo = tamanho da pessoa"""
    v = lambda *a, **k: voz(r, *a, corpo=corpo, **k)
    if tipo == "voz_1": x = v(.24, [(0, b * .95), (.05, b * 1.38), (.24, b * .82)], [(0, "x"), (.07, "a"), (.24, "A")], sopro=sopro, rouco=rouco, h=.035)
    elif tipo == "voz_2": x = v(.30, [(0, b * .9), (.09, b * 1.5), (.3, b * .84)], [(0, "i"), (.05, "e"), (.13, "a"), (.3, "x")], sopro=sopro, rouco=rouco, h=.03)
    elif tipo == "dor_1": x = v(.26, [(0, b * 1.22), (.05, b * 1.1), (.26, b * .7)], [(0, "x"), (.1, "o"), (.26, "u")], sopro=min(1, sopro + .1), rouco=rouco + .2, h=.012)
    elif tipo == "dor_2": x = v(.31, [(0, b * 1.45), (.1, b * 1.2), (.31, b * .72)], [(0, "a"), (.14, "x"), (.31, "x")], sopro=min(1, sopro + .1), rouco=rouco + .2, h=.012)
    else: x = v(.95, [(0, b * 1.45), (.22, b * 1.5), (.95, b * .55)], [(0, "a"), (.35, "a"), (.95, "o")], sopro=sopro, rouco=rouco + .15, h=.012, amp=[(0, 0), (.03, 1), (.35, .9), (.95, 0)])
    return baixa(x, 8500)
def gaveta(r, d=.8, f=205):
    """gaveta de madeira correndo no trilho e batendo no fim do curso, com o papel escorregando dentro"""
    c = d * .62; corre = norma(banda(ruido(d, r), 260, 1500) * curva(d, (0, 0), (.05, .7), (c * .8, 1), (c, .1), (d, 0)) * (1 + .5 * lento(d, r, 14, 0, 1)))
    return soma((corre, .55), (madeira(r, f, .1), .9, c), (madeira(r, f * 1.55, 0), .35, c + .05), (folhas(r, .3), .22, c + .02))
def pincel(r, d=.4, f=1900):
    """pincel molhado no papel: encosta, corre mais claro no meio e acaba seco, com as cerdas soltando uma a uma"""
    m = [(0, 0), (d * .06, .9), (d * .35, .6), (d * .7, 1), (d, 0)]; x = varre(ruido(d, r), curva_exp(d, (0, f * .6), (d * .6, f * 1.5), (d, f * 1.1)), 1.1) * curva(d, *m)
    c = alta(ruido(d, r), 4200) * (.55 + .45 * np.sign(np.sin(fase(np.linspace(70, 28, N(d)))))) * curva(d, (0, 0), (d * .55, .1), (d * .85, .8), (d, 0)); return norma(soma((x, 1), (c, .35), (baixa(ruido(.05, r), 500) * env(.05, .003, .04), .5)))
def leque(r, d=.3, n=5, f=1500, fecha=False):
    """leque de tecido abrindo: as varetas estalam em fila, cada vez mais perto, e o pano estica no fim. fecha = o contrário"""
    q = [d * (1 - (1 - i / n) ** 1.6) for i in range(n)]; y = soma(*[(soma((tapa(r, f * (1 + .07 * i), .02), 1), (norma(banda(ruido(.05, r), 500, 2600) * curva(.05, (0, 0), (.008, 1), (.05, 0))), .8)), .5 + .5 * i / n, t) for i, t in enumerate(q)],
        (norma(banda(ruido(.16, r), 260, 1700) * curva(.16, (0, 0), (.02, 1), (.16, 0))), .9, d * .86)); return norma(inverte(y) if fecha else y)
def gota(r, f=800): return norma(soma((bolha(r, f, .07), 1), (ressoa(bolha(r, f * 1.5, .05), f * 1.5, 5), .4, .03)))
def pagina(r, d=.45): return norma(banda(ruido(d, r), 1500, 7500) * curva(d, (0, 0), (d * .25, .5), (d * .45, .12), (d * .7, 1), (d, 0)) * (.6 + .4 * lento(d, r, 40, 0, 1)))
