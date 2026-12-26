"""palcos/: o ambiente dos 19 palcos, em duas camadas que dão a volta sem emenda:
  <id>.ogg        o leito, o que está sempre ali (vento, água, fogo, máquina)
  <id>_vida.ogg   o que acontece de vez em quando (bicho, trovão, sino, nave). Dura outro tempo, então a mistura quase não se repete."""
from lutadores import nota, cristal
from icones import *

def SP(n, s=0.0, **k): return norma(grav("sp:" + n, s, **k))
# ---------------------------------------------------------------- costura
def volta(x, c=2.5):
    """dobra o fim por cima do começo: o laço não tem emenda"""
    n = N(c); k = np.sqrt(np.linspace(0, 1, n)); k = k[:, None] if x.ndim > 1 else k; y = x[:-n].copy(); y[:n] = x[:n] * k + x[-n:] * k[::-1]; return y
def par(f): return np.stack([f(), f()], 1)                                    # o mesmo som sorteado duas vezes = estéreo largo
def tece(nome, d, r, semis=0.0, grao=2.2):
    """estica uma gravação curta sem ouvir a repetição: pedaços sorteados, um cruzando com o outro"""
    a = mono(norma(grav(nome, semis)) if ":" in nome else SP(nome, semis)); g = N(grao); h = g // 2; w = np.sin(np.linspace(0, np.pi, g)); n = N(d); y = np.zeros(n + g)
    for i in range(0, n, h): k = int(r.uniform(0, len(a) - g)); y[i:i + g] += a[k:k + g] * w
    return norma(y[:n])
class Cena:
    """palco de acontecimentos: poe(som, volume, quando, lado, distância) dá a volta no fim"""
    def __init__(s, d, r): s.d, s.r, s.y = d, r, np.zeros((N(d), 2))
    def poe(s, x, v, t, p=0.0, longe=0.4, t60=2.6):
        x = norma(mono(x)); x = baixa(x, 9000 * (1 - longe) ** 1.7 + 700) if longe > 0 else x; x = sala(lado(x, p), t60, .15 + .55 * longe, .4); i = N(t) % len(s.y); k = 0
        while k < len(x): m = min(len(x) - k, len(s.y) - i); s.y[i:i + m] += x[k:k + m] * v; k += m; i = 0
    def espalha(s, n, f, v=(.4, 1), lados=.9, longe=(.3, .7), t60=2.6, folga=.35):
        """n acontecimentos mais ou menos bem distribuídos"""
        for i in range(n): s.poe(f(s.r), s.r.uniform(*v), (i + .5 + s.r.uniform(-folga, folga)) * s.d / n, s.r.uniform(-lados, lados), s.r.uniform(*longe), t60)
def leito(id_, d, alvo=-26.5):
    def m(f): junta("palcos/" + id_, alvo, lambda r: volta(f(r, d + 2.5)), ogg=True, q=.35, teto=.8, laco=True); return f
    return m
def vida(id_, d, alvo=-24):
    def m(f):
        def g(r): c = Cena(d, r); f(c, r); return c.y
        junta("palcos/" + id_ + "_vida", alvo, g, ogg=True, q=.35, teto=.8, laco=True); return f
    return m

# ---------------------------------------------------------------- leitos
def brisa(r, d, a=110, b=720, q=2.1, cor=.85, hz_=.7, lo=.28, grave=.4, chia=.1):
    """vento de rajada: sopro afinado que sobe e desce, ronco por baixo (medidas achadas por busca com o classificador)"""
    m = lento(d, r, hz_, -1, 1) + .5 * lento(d, r, hz_ * 3.1, -1, 1); f = np.sqrt(a * b) * (b / a) ** (m / 3); e = lento(d, r, hz_ * 1.9, lo, 1) * (.75 + .25 * m); g = lento(d, r, hz_ * 3, .1, 1)
    def um(): n = ruido(d, r, cor); return norma(norma((varre(n, f, q) + .55 * varre(n, f * 1.83, q * 1.3)) * e) + grave * norma(baixa(ruido(d, r, 1.6), 140) * g) + chia * norma(alta(ruido(d, r), 2500) * e ** 2))
    return norma(par(um))
def assobio(r, d, a=600, b=1100, q=14):
    """vento que canta numa fresta"""
    c = lento(d, r, .22, 0, 1); return norma(largo(varre(ruido(d, r), a + (b - a) * c, q) * lento(d, r, .3, 0, 1) ** 2, r))
def cachoeira(r, d, perto=1.0): x = par(lambda: tece("ambi_sauna", d, r, -2)); return norma(baixa(alta(x, 160), 1600 + 7000 * perto))
def fogueira(r, d, estala=7):
    x = par(lambda: baixa(ruido(d, r, 1.2), 520) * lento(d, r, 7, .45, 1)) * 1.3; y = np.zeros_like(x)
    for _ in range(int(d * estala)): k = r.uniform(.006, .03); g = lado(banda(ruido(k, r), r.uniform(900, 2200), r.uniform(3500, 8000)) * cai(k, k * .8), r.uniform(-.7, .7)) * min(1.6, r.exponential(.35)); i = int(r.uniform(0, d - .05) * SR); y[i:i + len(g)] += g
    return norma(x + y * 1.4)
def chuva(r, d, forte=1.0):
    x = par(lambda: banda(ruido(d, r), 700, 7500) * lento(d, r, .5, .8, 1)); y = np.zeros_like(x)
    for _ in range(int(d * 55 * forte)): k = r.uniform(.004, .02); g = lado(np.sin(fase(np.full(N(k), np.exp(r.uniform(np.log(1200), np.log(6500)))))) * cai(k, k), r.uniform(-1, 1)) * min(1.5, r.exponential(.3)); i = int(r.uniform(0, d - .03) * SR); y[i:i + len(g)] += g
    return norma(x * 1.1 + y * .55)
def acorde_vidro(r, d, notas=(38, 45, 50), v=(1, .7, .5)):
    """cristal que soa sozinho: senos que batem de leve um no outro"""
    x = np.zeros((N(d), 2))
    for n, g in zip(notas, v):
        for k, h in ((1, 1), (2.0, .35), (3.01, .16), (5.02, .06)): x += par(lambda: np.sin(fase(np.full(N(d), hz(n) * k * (1 + r.uniform(-.0016, .0016)))) + r.uniform(0, 6)) * lento(d, r, .3, .5, 1)) * g * h
    return norma(x)
def motor(r, d, f=48, aspero=.5): return norma(par(lambda: baixa(serra(f * (1 + .004 * lento(d, r, .3, -1, 1))) + .7 * serra(f * 1.503 * (1 + .003 * lento(d, r, .3, -1, 1))) + .5 * serra(f * 2.01, d), 180 + 700 * aspero) * lento(d, r, .4, .75, 1)))
def grilos(r, d, n=4):
    x = np.zeros((N(d), 2))
    for i in range(n):
        f = r.uniform(3700, 4700); ritmo = r.uniform(1.1, 1.7); t = T(d) + r.uniform(0, 1); g = np.clip(np.sin(2 * np.pi * r.uniform(27, 33) * t), 0, 1) ** 1.5 * (((t * ritmo) % 1) < r.uniform(.3, .55)) * lento(d, r, .12, .15, 1); x += lado(np.sin(2 * np.pi * f * t) * baixa(g, 160), r.uniform(-1, 1)) * r.uniform(.3, 1)
    return norma(x)
def fundo_do_mar(r, d): return norma(par(lambda: baixa(ruido(d, r, 1.5), 240) * lento(d, r, .25, .5, 1)) * 1.2 + par(lambda: varre(ruido(d, r, .6), 260 + 340 * lento(d, r, .2, 0, 1), 1.4) * lento(d, r, .3, .2, 1)) * .5)

# ---------------------------------------------------------------- bichos e coisas (nenhum é bicho do mundo real)
def ave(r, tipo=0):
    """pio com sopro e duas vozes ao mesmo tempo (o apito puro soa a alarme)"""
    if tipo == 0: d = .3; f = curva_exp(d, (0, 2600), (.03, 4300), (.09, 2900), (.15, 5100), (.21, 3600), (d, 4700))              # piado que pula
    elif tipo == 1: d = .62; f = curva_exp(d, (0, 4600), (d, 2700)) * (1 + .16 * np.sin(2 * np.pi * 23 * T(d)))                     # trinado que cai
    elif tipo == 2: d = .9; f = curva_exp(d, (0, 620), (.1, 1300), (.3, 1050), (.75, 1180), (d, 520)) * (1 + .03 * lento(d, r, 30, -1, 1))      # chamado de ave grande
    else: d = .1; f = curva_exp(d, (0, 5200), (.04, 3400), (d, 4600))
    f = f * r.uniform(.88, 1.14) * (1 + .012 * lento(d, r, 60, -1, 1)); x = np.sin(fase(f)) + .4 * np.sin(fase(f * 1.31 + 90)) * lento(d, r, 25, 0, 1) + .2 * np.sin(fase(f * 2)) + .35 * varre(ruido(d, r), f, 6)
    return norma(x * curva(d, (0, 0), (d * .1, 1), (d * .55, .75), (d, 0)) * (lento(d, r, 34, .25, 1) if tipo in (1, 2) else 1))
def canto(r, k): L = [(ave(r, k), 1)]; t = .0; return soma(*[(ave(r, k), r.uniform(.5, 1), i * r.uniform(.3, .5) * (2.2 if k == 2 else 1)) for i in range(int(r.integers(2, 5)))]) if k != 2 else soma(*L)
def coaxo(r): return norma(fera(r, .32, [(0, 150), (.1, 230), (.32, 170)], (520, 1100, 2100, 3000, 4000), .5, .2, 26))      # bicho do brejo
def urro_longe(r, s=0): return rugido(r, ((0, -7 + s), (.4, -4 + s), (1.8, -11 + s)), .4)
def dragao(r): return soma((rugido(r, ((0, -5), (.35, 0), (1.9, -9)), .5), 1), (voo(r), .5, .5))
def nave(r, d=6.0, f=62):
    """passa por cima: chega aguda, vai embora grave"""
    k = (T(d) / d - .5) * 2; dop = 1 - .12 * np.tanh(k * 3.5); g = 1 / (1 + (k * 3.2) ** 2); return norma((baixa(serra(f * dop) + .8 * serra(f * 1.507 * dop), 900) * .5 + varre(ruido(d, r, .5), 500 * dop ** 3 + 700 * g, .8) * 1.3) * g)
def bipe(r, notas=(74, 81), passo=.12): return soma(*[(np.sin(fase(np.full(N(.08), hz(n)))) * curva(.08, (0, 0), (.004, 1), (.06, .8), (.08, 0)), 1, i * passo) for i, n in enumerate(notas)])
def alerta(r):
    """aviso da frota no alto-falante: dois toques graves, de nave de guerra"""
    e = curva(.45, (0, 0), (.03, 1), (.38, .9), (.45, 0)); return soma(*[(banda(serra(hz(n), .45) * e, 380, 2100), 1, i * .55) for i, n in enumerate((50, 57))])
def faisca(r): return raio(r, r.uniform(.1, .3), r.uniform(90, 140), .5)
def pano(r): return soma(*[(bordas(norma(grav("kit:foley/foley-fabric-" + ["slide", "touch"][i % 2], r.uniform(-9, -5))), .04, .1), r.uniform(.4, 1), i * r.uniform(.2, .32)) for i in range(int(r.integers(3, 6)))])     # estandarte batendo
def voo(r): return soma(*[(bordas(norma(baixa(grav("kit:foley/foley-fabric-slide", r.uniform(-10, -7)), 1500)), .06, .12), 1 - i * .12, i * r.uniform(.3, .36)) for i in range(5)])     # asa grande passando
def pancada_longe(r): return baque(r, 70, 32, .6, .9, 2)
def fio_de_areia(r, d=2.6): return norma(banda(ruido(d, r), 2600, 9000) * curva(d, (0, 0), (.3, 1), (d * .7, .8), (d, 0)) * lento(d, r, 18, .5, 1))
def geme(r, d=2.0): return norma(baixa(rangido(r, d, 26, .35), 1400))                                                            # pedra ou casco sob peso

# ================================================================ A RUÍNA
@leito("santuario", 30)
def _(r, d): return soma((brisa(r, d), 1), (cachoeira(r, d, .25), .22), (fogueira(r, d, 4), .28), (acorde_vidro(r, d, (50, 57, 62)), .1))
@vida("santuario", 41)
def _(c, r):
    c.espalha(7, lambda r: cristal(r, *r.choice((62, 65, 69, 74, 77, 81), 2, replace=False), d=1.6), (.25, .5), longe=(.4, .7), t60=3.4); c.espalha(3, lambda r: pedra(r, .5, 1, 1.2), (.35, .6), longe=(.6, .8)); c.espalha(4, lambda r: vento(r, 2.6, 260, 800, 300, 1.2, .5, .22, .3), (.4, .7))
@leito("jardins", 30)
def _(r, d): return soma((brisa(r, d, 220, 1100, 1.7, .7, .5, .4, .25, .3), .7), (cachoeira(r, d, .55), .5))
@vida("jardins", 43)
def _(c, r):
    for k, n in ((0, 8), (1, 5), (3, 6), (2, 2)): c.espalha(n, lambda r, k=k: canto(r, k), (.2, .5), longe=(.25, .65), t60=1.8)
    c.espalha(8, lambda r: folhas(r, r.uniform(.6, 1.3)), (.25, .5), longe=(.1, .4)); c.espalha(3, lambda r: cristal(r, 74, 81, 86, d=1.4), (.12, .25), t60=3)
@leito("coracao", 28.8)
def _(r, d):   # o cristal pulsa como coração: um "tum-tum" a cada 2,4 s (12 batidas por volta)
    y = soma((acorde_vidro(r, d, (38, 45, 50, 57), (1, .8, .7, .4)), .8), (brisa(r, d, 90, 300, 2), .35)); b = soma((baque(r, 62, 34, .32, .5, 1.4), 1), (baque(r, 54, 30, .36, .6, 1.4), .75, .3))
    for i in range(int(d / 2.4) + 1): k = N(i * 2.4); m = min(len(b), len(y) - k); y[k:k + m] += b[:m, None] * .55 if m > 0 else 0
    return y
@vida("coracao", 37)
def _(c, r):
    c.espalha(9, lambda r: cristal(r, *r.choice((62, 65, 69, 74, 77, 81, 86), 3, replace=False), d=2.0), (.25, .55), longe=(.3, .7), t60=4.5); c.espalha(5, lambda r: pingos(r, 1.2, 14, 2600, 7500, .05, .25), (.15, .35), t60=3.5); c.espalha(2, lambda r: SP("ambi_lunar_land", -5), (.3, .45), longe=(.6, .8), t60=4)
@leito("campanario", 30)
def _(r, d): return soma((chuva(r, d), .75), (brisa(r, d, 100, 620), .8))
@vida("campanario", 47)
def _(c, r):
    c.poe(trovao(r, 4.0, .5), .9, 6, -.5, .75, 4); c.poe(trovao(r, 4.5, .3), .7, 29, .6, .8, 4); c.poe(sino(r, 45, 5.0, .7), .55, 14, .15, .6, 5); c.poe(sino(r, 45, 5.0, .6), .45, 38, .15, .65, 5)
    c.espalha(3, lambda r: geme(r, 1.4), (.25, .4), longe=(.3, .5)); c.espalha(3, lambda r: corrente(r, 1.2, 9, 1300), (.2, .35), longe=(.3, .5)); c.poe(SP("misc_crow", -3), .3, 21, .8, .6); c.espalha(12, lambda r: bolha(r, r.uniform(700, 1500), .07), (.15, .35), longe=(.1, .4), t60=1.5)
@leito("vidraria", 30)
def _(r, d):   # forno rugindo e vidro mole borbulhando
    b = soma((vazio(d), 1), *[(bolha(r, r.uniform(110, 420), r.uniform(.06, .16)), r.uniform(.2, 1), r.uniform(0, d - .2)) for _ in range(int(d * 7))]); return soma((fogueira(r, d, 5), .9), (par(lambda: baixa(ruido(d, r, 1.4), 170) * lento(d, r, .6, .6, 1)), .9), (largo(b, r), .5))
@vida("vidraria", 39)
def _(c, r):
    c.espalha(11, lambda r: tilinta(r, .7, r.uniform(1400, 2900)), (.2, .5), longe=(.2, .55), t60=2.2); c.espalha(3, lambda r: vapor(r, r.uniform(.6, 1.2), 4200), (.25, .4), longe=(.3, .5)); c.espalha(4, lambda r: soma(*[(metal(r, 620, .25, .8), 1, i * .42) for i in range(3)]), (.12, .22), longe=(.6, .75)); c.espalha(3, lambda r: norma(grav("sp:ambi_glass_rub", r.uniform(-4, 2), d=2.5)), (.12, .25), t60=3); c.poe(vidro(r, 1.0, .8), .25, 27, -.7, .6)

@leito("arquivo", 32)
def _(r, d):   # o ar parado de um poço muito alto: um sopro grave, as velas e, bem no fundo, gente falando sem palavra nenhuma
    fala = soma((vazio(d), 1), *[(baixa(norma(sussurro(r, r.uniform(.9, 1.8))), 1900), r.uniform(.2, 1), r.uniform(0, d - 2)) for _ in range(int(d * .8))])
    return soma((brisa(r, d, 80, 380, 2.2, .7, .35, .4, .5, .05), .95), (acorde_vidro(r, d, (33, 40, 45), (1, .6, .35)), .30), (largo(fala, r), .30), (fogueira(r, d, 2), .16))
@vida("arquivo", 49)
def _(c, r):   # alguém guarda e procura: gavetas perto e longe, folha virada, a escada correndo no trilho
    c.espalha(6, lambda r: gaveta(r, r.uniform(.7, 1.2), r.uniform(150, 240)), (.25, .6), longe=(.3, .8), t60=4); c.espalha(7, pagina, (.16, .36), longe=(.1, .5), t60=3)
    c.poe(soma(*[(trava(r, 210, .2), r.uniform(.4, .8), i * .24 + r.uniform(-.02, .02)) for i in range(9)]), .28, 13, -.6, .6, 4.5); c.espalha(2, lambda r: geme(r, 1.8), (.25, .4), longe=(.6, .75), t60=5)
    c.poe(tigela(r, 7.0, 40) * sino_env(7.0, 1.6, 2.2)[:, None], .26, 27, .3, .75, 7); c.espalha(3, lambda r: norma(sussurro(r, 1.3)), (.14, .24), longe=(.4, .6), t60=4)
junta("palcos/arquivo_gaveta", -22, lambda r: sala(soma((gaveta(r, .55, 215), 1), (gaveta(r, .7, 165), .6, .07), (tilinta(r, .5, 2300), .14, .3)), 1.6, .22, .3))

# ================================================================ OSSARA
@leito("dunas", 32)
def _(r, d): return soma((brisa(r, d, 110, 850, 2.2, .8, .6, .2, .4, .2), 1), (assobio(r, d, 520, 900, 11), .22), (par(lambda: banda(ruido(d, r), 3200, 9500) * lento(d, r, .35, .05, .6) ** 2), .5))
@vida("dunas", 45)
def _(c, r):   # o verme passando por baixo
    for t, p in ((9, -.5), (31, .6)): c.poe(soma((baixa(ruido(4.5, r, 1.6), 90) * sino_env(4.5, 2.2, .9), 3), (rugido(r, ((0, -16), (1.0, -12), (2.6, -19)), .6), .5, 1.2)), .8, t, p, .55, 2)
    c.espalha(5, lambda r: fio_de_areia(r, r.uniform(1.5, 3.2)), (.2, .4), longe=(.1, .4)); c.espalha(2, lambda r: guizo(r, 1.1), (.12, .2), longe=(.5, .6)); c.espalha(3, lambda r: norma(canto(r, 2)), (.12, .2), longe=(.7, .85), t60=3); c.espalha(4, lambda r: vento(r, 3.2, 240, 1100, 300, 1.4, .5, .22, .3), (.4, .8))
@leito("salao", 32)
def _(r, d): return soma((par(lambda: baixa(ruido(d, r, 1.6), 130) * lento(d, r, .2, .5, 1)), 1), (acorde_vidro(r, d, (26, 38, 45), (1, .6, .3)), .22), (lado(fio_de_areia(r, d), -.7) * lento(d, r, .3, .3, 1)[:, None], .13), (assobio(r, d, 260, 420, 9), .1))
@vida("salao", 48)
def _(c, r):
    c.poe(toca([(0, 38, 5, 84), (0, 45, 5, 78), (2.6, 39, 2.4, 80), (5, 38, 4, 84), (5, 50, 4, 70)], 52, d=9, cauda=2), .55, 8, 0, .72, 6); c.poe(toca([(0, 45, 3, 78), (2.4, 46, 2, 80), (4.4, 45, 4, 80), (4.4, 38, 4, 80)], 52, d=8, cauda=2), .45, 32, .3, .78, 6)      # vozes atrás da parede
    c.espalha(5, lambda r: fio_de_areia(r, r.uniform(1.8, 3.5)), (.25, .5), longe=(.1, .4), t60=4); c.espalha(3, lambda r: soma((pedra(r, .8, 1, 1.4), 1), (geme(r, 1.6), .4)), (.4, .6), longe=(.6, .8), t60=5); c.espalha(5, lambda r: pingos(r, .5, 5, 1500, 4500, .01, .03), (.12, .25), t60=5)
@leito("marpedra", 32)
def _(r, d):   # o mar que se ouve com o ouvido numa concha: ondas abafadas, sem agudo nenhum, e o oco soando
    x = np.zeros((N(d), 2))
    for i in range(5):
        o = baixa(onda_mar(r, 9.0, .9), 420) * r.uniform(.6, 1); k = (N(i * d / 5 + r.uniform(-.6, .6)) + np.arange(len(o))) % N(d); np.add.at(x, k, lado(o, r.uniform(-.6, .6)))
    return soma((norma(x), .95), (par(lambda: banda(ruido(d, r, 1.2), 240, 520) * lento(d, r, .15, .4, 1)), .3), (brisa(r, d, 130, 620, 2.2, .7, .4, .2, .3, .1), .3))
@vida("marpedra", 48)
def _(c, r):   # a pedra estala, o sol de bronze da barca zumbe com o vento e o ar sopra dentro da tromba de pedra
    c.poe(tigela(r, 7.0, 45) * sino_env(7.0, 3.2, 1.5)[:, None], .30, 10, .5, .6, 6); c.poe(tigela(r, 6.0, 50) * sino_env(6.0, 2.8, 1.3)[:, None], .22, 33, .3, .7, 6)
    c.espalha(3, lambda r: assobio(r, 4.0, 150, 330, 12) * sino_env(4.0, 1.8, .9)[:, None], (.16, .28), longe=(.4, .7), t60=5); c.espalha(3, lambda r: norma(modos(3.0, [(hz(62) * k, v, t) for k, v, t in ((1, 1, 3), (2.4, .5, 2), (4.1, .25, 1))], r, .003)), (.08, .15), longe=(.4, .6), t60=4); c.espalha(5, lambda r: pedra(r, .7, 1, 1.3), (.16, .32), longe=(.3, .6), t60=3); c.espalha(4, lambda r: pingos(r, .6, 4, 900, 2600, .02, .04), (.10, .2), longe=(.2, .5), t60=4); c.espalha(3, lambda r: fio_de_areia(r, 2.4), (.12, .22), longe=(.2, .4))
@leito("tempestade", 32)
def _(r, d): return soma((brisa(r, d, 90, 1000, 2, .85, 1.0, .15, .9), 1.1), (par(lambda: banda(ruido(d, r), 2300, 8500) * lento(d, r, .6, .15, .9)), .45), (par(lambda: baixa(ruido(d, r, 1.5), 110) * lento(d, r, .4, .4, 1)), 1), (assobio(r, d, 420, 1000, 9), .25))
@vida("tempestade", 44)
def _(c, r):
    for t, p, l, v in ((3, -.6, .45, .9), (14, .7, .7, .7), (25, .1, .35, 1), (36, -.3, .75, .7)): c.poe(trovao(r, 4.0, 1.1 - l), v, t, p, l, 3.4)
    c.espalha(6, faisca, (.15, .35), longe=(.2, .5)); c.espalha(4, pano, (.25, .4), longe=(.2, .5)); c.espalha(2, lambda r: urro_longe(r, -4), (.2, .3), longe=(.8, .85), t60=4)

# ================================================================ KARVAN
@leito("feixe", 30)
def _(r, d):   # o feixe que sobe para o céu: zumbido grosso que pulsa devagar
    p = .72 + .28 * np.sin(2 * np.pi * T(d) / 5.0); return soma((motor(r, d, hz(26) , .35) * p[:, None], .8), (acorde_vidro(r, d, (62, 69, 74), (.5, .4, .3)) * p[:, None], .14), (brisa(r, d), .5), (fogueira(r, d, 6), .35))
@vida("feixe", 42)
def _(c, r):
    c.espalha(5, lambda r: soma((zumbido(r, 1.6, 38, .7) * curva(1.6, (0, 0), (.9, 1), (1.6, 0)), 1), (faisca(r), .5, 1.0)), (.25, .5), longe=(.4, .6)); c.espalha(4, pancada_longe, (.4, .7), longe=(.75, .9), t60=3.5); c.espalha(6, faisca, (.12, .25), longe=(.3, .6)); c.poe(toca([(0, 38, 2.6, 96), (0, 45, 2.6, 92)], 57, d=3.4, cauda=1), .3, 17, -.6, .8, 4); c.poe(nave(r, 5.5, 58), .4, 29, .5, .5)
@leito("canion", 32)
def _(r, d): return soma((brisa(r, d, 100, 640), .9), (motor(r, d, hz(28), .15), .45), (assobio(r, d, 360, 620, 10), .14))
@vida("canion", 46)
def _(c, r):
    for t, p in ((5, -.7), (27, .7)): c.poe(nave(r, 6.5, r.uniform(52, 66)), .7, t, p, .4, 3)
    c.poe(toca([(0, 38, 3.0, 104), (0, 45, 3.0, 100), (0, 50, 3.0, 96)], 57, d=3.8, cauda=1.2), .4, 17, .2, .72, 5); c.poe(toca([(0, 38, 1.2, 104), (1.3, 45, 2.4, 100)], 57, d=4.2, cauda=1.2), .32, 39, -.4, .78, 5)                 # a frota chamando
    c.espalha(3, lambda r: pedra(r, .7, 1, 1.3), (.3, .5), longe=(.4, .7), t60=3.4); c.espalha(4, lambda r: bipe(r, (69, 74, 69)), (.05, .1), longe=(.5, .7)); c.espalha(3, pancada_longe, (.3, .5), longe=(.85, .92), t60=4)
@leito("hangar", 30)
def _(r, d): return soma((motor(r, d, 50, .2), .7), (par(lambda: banda(ruido(d, r, .5), 220, 2600) * lento(d, r, .3, .7, 1)), .45), (par(lambda: baixa(ruido(d, r, 1.4), 120)), .5), (largo(np.sin(fase(np.full(N(d), 1174.7))) * lento(d, r, .5, 0, .5), r), .012))
@vida("hangar", 43)
def _(c, r):
    c.espalha(5, lambda r: bipe(r, r.choice((69, 74, 76, 81), int(r.integers(2, 5)))), (.1, .2), longe=(.2, .5)); c.espalha(4, lambda r: soma((servo(r, r.uniform(.6, 1.2), 110, 260, .4), .7), (trava(r, 200), 1, .9)), (.25, .45), longe=(.3, .6)); c.espalha(3, lambda r: vapor(r, 1.0, 4200), (.2, .35), longe=(.2, .5)); c.espalha(4, lambda r: metal(r, r.uniform(170, 420), 1.0, .6), (.2, .4), longe=(.5, .75), t60=4)
    c.poe(nave(r, 7.0, 70), .75, 10, -.5, .35, 3.5); c.poe(nave(r, 6.0, 56), .6, 33, .6, .45, 3.5); c.poe(alerta(r), .2, 22, 0, .55, 4)

# ================================================================ SELVARA
@leito("forja", 30)
def _(r, d):   # lava grossa, fornalha rugindo e a montanha roncando embaixo
    b = soma((vazio(d), 1), *[(baixa(bolhas(r, r.uniform(.5, 1.2), int(r.integers(3, 8)), 60, 260), 900), r.uniform(.3, 1), r.uniform(0, d - 1.4)) for _ in range(int(d / 1.3))])
    return soma((fogueira(r, d, 5), .8), (par(lambda: baixa(ruido(d, r, 1.6), 150) * lento(d, r, .3, .5, 1)), 1), (largo(b, r), .45), (motor(r, d, hz(26), .1), .25))
@vida("forja", 48)
def _(c, r):   # o martelo gigante, as correntes e o metal escorrendo no molde
    for t, p in ((3, -.1), (12.6, .1), (22.2, -.1), (36.6, .1)): c.poe(soma((baque(r, 80, 30, .9, 1.0, 2), 1), (metal(r, 210, 2.6), .5, .01), (raio(r, .5, 95, .4), .12, .02)), .6, t, p, .5, 5)
    c.espalha(5, lambda r: corrente(r, 1.4, 12, 900), (.15, .3), longe=(.3, .6)); c.espalha(4, lambda r: norma(banda(ruido(1.8, r), 900, 5200) * curva(1.8, (0, 0), (.08, 1), (.7, .5), (1.8, 0))), (.12, .25), longe=(.3, .6)); c.espalha(4, lambda r: metal(r, r.uniform(620, 900), .8), (.10, .2), longe=(.5, .8), t60=4); c.espalha(2, lambda r: soma((pancada_longe(r), 1), (geme(r, 2.0), .4)), (.4, .6), longe=(.7, .9), t60=5)

@leito("aurora", 32)
def _(r, d): return soma((grilos(r, d), .42), (brisa(r, d, 200, 900, 1.8, .7, .4, .2, .2, .2), .7), (acorde_vidro(r, d, (62, 69, 74, 77), (.6, .5, .4, .3)), .12))
@vida("aurora", 45)
def _(c, r):
    c.poe(urro_longe(r, -2), .5, 12, -.7, .72, 3); c.poe(urro_longe(r, -5), .4, 35, .6, .8, 3); c.espalha(6, coaxo, (.12, .28), longe=(.4, .65)); c.espalha(3, lambda r: canto(r, 2), (.12, .22), longe=(.6, .75), t60=2.6); c.espalha(5, lambda r: cristal(r, *r.choice((74, 77, 81, 86, 89), 3, replace=False), d=2.2), (.1, .22), longe=(.4, .6), t60=5); c.espalha(5, lambda r: folhas(r, r.uniform(.8, 1.6)), (.2, .4), longe=(.1, .4))
def gravado(nome, d, r, semis=0.0, grao=2.2, corte=0): x = tece("real:coisas/" + nome, d, r, semis, grao); return alta(x, corte) if corte else x
@leito("bosque", 32)
def _(r, d):   # mata quieta, sem vento: pássaros longe, bichinhos e as folhas de prata tilintando
    f = soma((vazio(d), 1), *[(lado(tilinta(r, r.uniform(.5, 1.1), r.choice((1174.7, 1396.9, 1760, 2093, 2349))), r.uniform(-1, 1)), r.uniform(.15, .5), r.uniform(0, d - 1.4)) for _ in range(int(d * .8))])
    return soma((par(lambda: gravado("passaros.ogg", d, r, -2, 5, 900)), .55), (grilos(r, d, 3), .3), (norma(f), .3), (acorde_vidro(r, d, (50, 57, 62), (.6, .5, .4)), .3))
@vida("bosque", 47)
def _(c, r):
    c.poe(toca([(0, 57, 4, 70), (0, 62, 4, 70), (0, 65, 4, 66)], 52, d=5, cauda=2), .22, 14, .2, .7, 5); c.espalha(4, lambda r: geme(r, 1.2) if r.random() < .3 else rangido(r, .9, 40, .8), (.15, .3), longe=(.3, .6)); c.espalha(8, lambda r: folhas(r, r.uniform(.6, 1.5)), (.25, .5), longe=(.05, .35)); c.espalha(6, lambda r: canto(r, int(r.choice([0, 1, 3]))), (.12, .25), longe=(.45, .7)); c.espalha(4, lambda r: cristal(r, 74, 81, 86, d=1.6), (.1, .2), t60=4)
@leito("planalto", 30)
def _(r, d): return baixa(soma((cachoeira(r, d, .8), .7), (par(lambda: gravado("cachoeira.ogg", d, r, -2, 1.4)), 1), (par(lambda: baixa(ruido(d, r, 1.6), 130)), .35)), 5000)        # só as quedas-d'água
@vida("planalto", 41)
def _(c, r):
    c.espalha(4, lambda r: norma(canto(r, 2)), (.3, .5), longe=(.4, .7), t60=3); c.espalha(7, lambda r: canto(r, int(r.choice([0, 1, 3]))), (.15, .35), longe=(.3, .6), t60=1.8); c.espalha(3, voo, (.25, .45), longe=(.2, .5)); c.poe(urro_longe(r, 1), .25, 30, .7, .8, 3.5)
@leito("valmaris", 32)
def _(r, d):
    b = soma((vazio(d), 1), *[(bolhas(r, r.uniform(.5, 1.4), int(r.integers(4, 12)), 180, 900), r.uniform(.2, .8), r.uniform(0, d - 1.5)) for _ in range(int(d / 2.2))]); return soma((fundo_do_mar(r, d), 1), (largo(b, r), .3), (acorde_vidro(r, d, (38, 45, 53), (.6, .5, .3)), .12))
@vida("valmaris", 48)
def _(c, r):
    for t, f, p in ((4, 150, -.6), (20, 105, .5), (35, 190, -.1)): c.poe(baleia(r, 3.2, f), .55, t, p, .6, 6)
    c.espalha(5, lambda r: sonar(r, 1.6, r.uniform(700, 1200)), (.1, .2), longe=(.5, .7), t60=5); c.espalha(4, lambda r: bolhas(r, 1.6, 26, 140, 900), (.3, .5), longe=(.2, .5)); c.espalha(3, lambda r: geme(r, 2.2), (.2, .35), longe=(.6, .8), t60=5); c.poe(toca([(0, 62, 2, 72), (1.8, 65, 1.4, 74), (3.1, 60, 1.4, 72), (4.4, 62, 3, 70)], 53, d=7.5, cauda=2), .16, 27, .3, .75, 6)          # alguém canta lá embaixo

def onda_mar(r, d=5.0, forte=1.0):
    """uma onda na areia: o corpo que vem, a quebra e a espuma chiando na volta"""
    vem = baixa(ruido(d, r, 1.2), 420) * curva(d, (0, 0), (d * .26, 1), (d * .5, .35), (d, 0)); quebra = varre(ruido(d, r, .6), 1500 - 700 * np.linspace(0, 1, N(d)), .9) * curva(d, (0, 0), (d * .20, .25), (d * .30, 1), (d * .55, .4), (d, 0)); chia = banda(ruido(d, r), 3200, 9500) * curva(d, (0, 0), (d * .30, .2), (d * .48, .6), (d * .8, .25), (d, 0))
    return norma(soma((vem, .9 * forte), (quebra, .7), (chia, .22)))
@leito("praia", 32)
def _(r, d):   # ondas pequenas, uma atrás da outra; nada de vento
    x = np.zeros((N(d), 2))
    for i in range(8):
        o = np.stack([onda_mar(r, 5.6, .7), onda_mar(r, 5.6, .7)], 1) * r.uniform(.55, 1); k = (N(i * d / 8 + r.uniform(-.4, .4)) + np.arange(len(o))) % N(d); np.add.at(x, k, lado(o.mean(1), r.uniform(-.5, .5)) * .6 + o * .5)
    return soma((norma(x), 1), (par(lambda: baixa(ruido(d, r, 1.5), 300) * lento(d, r, .2, .5, 1)), .25), (cachoeira(r, d, .2), .12))
@vida("praia", 47)
def _(c, r):   # conchas batendo, madeira de barco, um búzio soprado ao longe e o reino lá embaixo
    c.poe(toca([(0, 45, 2.6, 78), (2.8, 52, 3.2, 74)], 60, d=7, cauda=2), .3, 8, -.6, .8, 5); c.poe(baleia(r, 3.4, 130), .3, 30, .6, .85, 6)
    c.espalha(6, lambda r: soma(*[(estalo(r, .03, r.uniform(1400, 2600)), r.uniform(.4, 1), i * r.uniform(.07, .16)) for i in range(int(r.integers(3, 7)))]), (.10, .2), longe=(.1, .4)); c.espalha(4, lambda r: rangido(r, 1.2, 34, .3), (.12, .22), longe=(.2, .5)); c.espalha(4, lambda r: bolhas(r, 1.0, 12, 300, 1200), (.12, .22), longe=(.1, .3))
for _i in (1, 2, 3): junta(f"palcos/onda_{_i}", -20, lambda r: onda_mar(r, 5.4, 1.2))        # a que chega nos pés dos lutadores

# ================================================================ NOCTHERA
@leito("invertido", 32)
def _(r, d): return soma((brisa(r, d, 170, 950, 2.7, .8, .6, .2, .4, .15), .9), (assobio(r, d, 900, 1700, 16), .3), (par(lambda: banda(ruido(d, r), 4200, 11000) * lento(d, r, .5, .05, .6) ** 2), .35), (acorde_vidro(r, d, (38, 44, 50), (.6, .3, .4)), .1))
@vida("invertido", 49)
def _(c, r):
    for t, f, p in ((3, 210, .6), (19, 160, -.5), (35, 240, .1)): c.poe(baleia(r, 3.6, f), .5, t, p, .55, 7)                                                                      # as baleias do céu
    c.espalha(5, lambda r: gelo(r, 1.0, .7), (.2, .4), longe=(.2, .5), t60=3.5); c.espalha(3, lambda r: soma((estalo(r, .02, 900), 1), (baque(r, 120, 40, .4, .6), .8)), (.3, .5), longe=(.6, .8), t60=5); c.espalha(5, lambda r: cristal(r, 74, 75, 81, d=1.6), (.08, .18), t60=5)
@leito("cidadela", 32)
def _(r, d): return soma((brisa(r, d, 100, 640, 2.5), .9), (fogueira(r, d, 6), .55), (assobio(r, d, 480, 820, 12), .18), (par(lambda: baixa(ruido(d, r, 1.5), 110)), .5))
@vida("cidadela", 46)
def _(c, r):
    c.poe(toca([(0, 38, 5, 82), (0, 45, 5, 78), (0, 53, 5, 70), (4.4, 39, 3.6, 82), (4.4, 46, 3.6, 78)], 52, d=9, cauda=2), .4, 6, -.2, .72, 6); c.poe(sino(r, 38, 6.0, .7), .4, 23, .5, .7, 6); c.espalha(5, pano, (.25, .45), longe=(.15, .45)); c.espalha(4, lambda r: norma(sussurro(r, 1.0)), (.08, .16), longe=(.2, .5), t60=4); c.espalha(3, lambda r: corrente(r, 1.0, 10, 1300), (.15, .3), longe=(.4, .6)); c.espalha(3, lambda r: norma(fogo(r, 1.4, .3, 600, .6)), (.25, .4), longe=(.2, .4)); c.poe(SP("misc_crow", -5), .22, 38, -.8, .7, 4)

def canto_gelo(r, d=1.8, f=1900):
    """lago congelado estalando ao longe: o "piu" que despenca do agudo para o grave, correndo por baixo do gelo"""
    ff = 90 + (f - 90) * np.exp(-T(d) * r.uniform(9, 14)); x = np.sin(fase(ff)) * cai(d, .5) + .4 * np.sin(fase(ff * 1.51)) * cai(d, .25); return norma(soma((bordas(x, .001, .1), 1), (estalo(r, .02, 2400), .35), (baque(r, 95, 38, .5, .7), .4)))
@leito("lago", 32)
def _(r, d):   # quase silêncio: o vidro soando, o peso do gelo e um sopro bem baixo
    return soma((acorde_vidro(r, d, (38, 45, 50, 57), (.8, .5, .5, .25)), .55), (par(lambda: baixa(ruido(d, r, 1.6), 120) * lento(d, r, .12, .2, 1)), .45), (brisa(r, d, 160, 760, 2.4, .8, .5, .15, .3, .08), .22))
@vida("lago", 48)
def _(c, r):   # tudo o que soa aqui soa de novo um segundo depois, mais baixo e abafado
    for t, f, v, p in ((4, 2100, .42, -.6), (15, 1500, .34, .7), (26, 2400, .4, .2), (38, 1700, .36, -.3)):
        x = canto_gelo(r, 1.8, f); c.poe(x, v, t, p, .5, 5); c.poe(baixa(x, 900), v * .6, t + 1.0, -p, .8, 6)
    for t, n in ((9, 62), (31, 57)):
        x = sino(r, n, 4.0, .5); c.poe(x, .2, t, -.5, .7, 6); c.poe(baixa(x, 700), .13, t + 1.0, .5, .85, 6)
    c.espalha(5, lambda r: gelo(r, 1.0, .5), (.12, .24), longe=(.2, .5), t60=4); c.espalha(3, lambda r: geme(r, 2.4), (.16, .28), longe=(.6, .85), t60=5)

# ================================================================ AUREON
def tigela(r, d, n=50):   # tigela que canta: harmônicos batendo devagar
    return norma(par(lambda: sum(np.sin(fase(np.full(N(d), hz(n) * k * (1 + r.uniform(-.0009, .0009)))) + r.uniform(0, 6)) * v * lento(d, r, .35, .35, 1) for k, v in ((1, 1), (2.76, .5), (5.4, .2), (8.9, .07)))))
@leito("orbe", 32)
def _(r, d):   # o orbe canta baixinho e, de vez em quando, alguém toca a borda. Nada de vento
    toque = lambda n: norma(modos(5.0, [(hz(n) * k, v, t) for k, v, t in ((1, 1, 5), (2.76, .5, 3), (5.4, .25, 1.6))], r, .003)); q = soma((vazio(d), 1), *[(lado(toque(n), r.uniform(-.8, .8)), r.uniform(.5, 1), 1 + i * (d - 5) / 7 + r.uniform(-.8, .8)) for i, n in enumerate((50, 57, 62, 45, 50, 65, 57))])
    return soma((tigela(r, d, 50), .3), (tigela(r, d, 57), .2), (tigela(r, d, 62), .12), (norma(q), 1), (acorde_vidro(r, d, (38, 45), (1, .5)), .1))
@vida("orbe", 48)
def _(c, r):
    c.poe(dragao(r), .55, 9, -.7, .6, 4); c.poe(dragao(r), .4, 34, .7, .75, 4); c.espalha(4, lambda r: norma(modos(4.0, [(hz(62) * k, v, t) for k, v, t in ((1, 1, 4), (2.76, .5, 2.6), (5.4, .25, 1.4))], r, .003)), (.15, .3), longe=(.4, .6), t60=5); c.espalha(5, lambda r: cristal(r, *r.choice((69, 74, 78, 81, 86), 2, replace=False), d=1.8), (.1, .2), t60=5)
@leito("olimpo", 32)
def _(r, d): return soma((brisa(r, d, 150, 1000), .9), (fogueira(r, d, 7), .6))
@vida("olimpo", 47)
def _(c, r):
    for t, L, p in ((5, (50, 57, 62, 64, 65, 69), -.4), (27, (69, 65, 64, 62, 57), .4)): c.poe(toca([(i * .3, n, 1.4, 82) for i, n in enumerate(L)], 46, d=4.0, cauda=2), .35, t, p, .55, 3.6)                   # lira
    c.poe(toca([(0, 50, 4, 74), (0, 57, 4, 74), (0, 62, 4, 72), (0, 65, 4, 66)], 52, d=5.2, cauda=2), .28, 16, 0, .7, 5); c.poe(trovao(r, 4.0, .25), .5, 37, .6, .85, 4); c.espalha(3, lambda r: norma(canto(r, 2)), (.15, .28), longe=(.6, .75), t60=3); c.espalha(4, lambda r: vento(r, 3.0, 300, 1300, 380, 1.1, .5, .22, .3), (.35, .6)); c.espalha(3, pano, (.2, .3), longe=(.2, .5))
@leito("astrolabios", 32)
def _(r, d):   # noite de jardim: folha que mal se mexe, a água da esfera e o relógio de latão das árvores
    q = np.zeros((N(d), 2))
    for i in range(int(d * 2)): t = i * .5; g = lado(soma((metal(r, 2600 if i % 2 else 2150, .05), .5), (estalo(r, .03, 1500 if i % 2 else 1200), .6)), -.45 if i % 2 else .45) * (1 if i % 8 else 1.5); a = int(t * SR); m = min(len(g), len(q) - a); q[a:a + m] += g[:m]
    return soma((brisa(r, d, 130, 620, 1.6, 1.0, .4, .45, .3, .05), .7), (cachoeira(r, d, .2), .10), (norma(q), .16), (acorde_vidro(r, d, (50, 57, 64), (1, .6, .4)), .13))
@vida("astrolabios", 47)
def _(c, r):   # fruta que canta quando passa, corda de relógio sendo dada, coruja de lugar nenhum
    c.espalha(9, lambda r: soma(*[(norma(modos(2.6, [(hz(n) * k, v, t) for k, v, t in ((1, 1, 2.6), (2.76, .35, 1.4), (5.4, .16, .7))], r, .002)), 1 - i * .22, i * .34) for i, n in enumerate(r.choice((69, 72, 76, 79, 81, 84), 3, replace=False))]), (.08, .17), longe=(.25, .6), t60=4)
    c.espalha(3, lambda r: soma(*[(metal(r, r.uniform(1500, 1900), .08), .5 + .05 * i, i * .085) for i in range(9)]), (.10, .18), longe=(.3, .55)); c.espalha(3, lambda r: norma(canto(r, 2)), (.12, .22), longe=(.65, .8), t60=4)
def _gira(r):   # o céu salta: catraca grande, o ar que roda junto e um acorde que fica
    cat = [(metal(r, 900 - 28 * i, .10), .55 * .9 ** i, .02 + .05 * i * (1 + i * .10)) for i in range(11)]; sopro = varre(ruido(1.5, r), np.linspace(1500, 260, N(1.5)), 2.2) * np.linspace(1, 0, N(1.5)) ** 1.6
    return sala(soma((norma(sopro), .7), (grito_grave(r), .5), *cat, *[(norma(modos(2.6, [(hz(n), 1, 2.6), (hz(n) * 2.76, .3, 1.2)], r, .002)), .26, .55 + .09 * i) for i, n in enumerate((62, 69, 74, 78))]), 3.0, .3, .3)
def grito_grave(r): return norma(baixa(modos(1.6, [(58, 1, 1.4), (87, .6, 1.0), (131, .35, .7)], r, .01), 400))
junta("palcos/astrolabios_ceu", -20, _gira)
@leito("feira", 32)
def _(r, d):   # gente conversando longe, sem palavra nenhuma, e a água da fonte. Nada de vento
    g = soma((vazio(d), 1), *[(norma(sussurro(r, r.uniform(.8, 1.6))), r.uniform(.3, 1), r.uniform(0, d - 1.8)) for _ in range(int(d * 2.2))]); return soma((largo(baixa(g, 1700), r), 1), (cachoeira(r, d, .3), .14), (tigela(r, d, 57), .06))
@vida("feira", 47)
def _(c, r):   # sininhos das barracas, cerâmica, moedas e pano
    c.espalha(6, lambda r: soma(*[(norma(modos(1.6, [(hz(n) * k, v, t) for k, v, t in ((1, 1, 1.6), (2.76, .4, .9), (5.4, .2, .5))], r, .003)), 1 - i * .2, i * .16) for i, n in enumerate(r.choice((74, 78, 81, 86), 3, replace=False))]), (.08, .16), longe=(.2, .5), t60=2.5)
    c.espalha(6, lambda r: soma(*[(estalo(r, .05, r.uniform(700, 1300)), r.uniform(.4, 1), i * r.uniform(.12, .3)) for i in range(int(r.integers(2, 5)))]), (.10, .2), longe=(.1, .4)); c.espalha(5, lambda r: soma(*[(metal(r, r.uniform(2400, 3400), .35), r.uniform(.4, 1), i * r.uniform(.05, .12)) for i in range(int(r.integers(3, 6)))]), (.06, .12), longe=(.2, .5)); c.espalha(4, pano, (.18, .3), longe=(.1, .4))
