"""Todos os sons do jogo, sintetizados do zero com numpy. Grava assets/sons/*.ogg (precisa do ffmpeg)."""
import os, subprocess, wave, numpy as np
SR = 44100; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/sons"); R = np.random.default_rng(5); os.makedirs(OUT, exist_ok=True)
t_ = lambda s: np.arange(int(s * SR)) / SR


def faixa(x, a, b, borda=.35):
    """Filtro passa-faixa suave, feito no espectro."""
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6; return np.fft.irfft(F / (1 + (a / f) ** (2 / borda)) / (1 + (f / b) ** (2 / borda)), len(x))


def ruido(s, a, b): x = faixa(R.normal(size=int(s * SR)), a, b); return x / np.abs(x).max()


def metal(s, base, n, cai, espalha=1.0):
    """Batida em chapa: parciais que não são múltiplas umas das outras. É isso que soa como metal, e não como nota."""
    t = t_(s); x = 0 * t
    for i in range(n): f = base * (1 + i * .74 * espalha + R.uniform(-.25, .3)) ; x += np.sin(2 * np.pi * f * t + R.uniform(0, 6)) * np.exp(-t * cai * (1 + i * .35)) / (1 + i * .30)
    return x / np.abs(x).max()


def sala(x, s=1.4, mix=.25):
    """Eco de nave de metal: ruído que morre devagar, convoluído com o som."""
    h = ruido(s, 200, 4200) * np.exp(-t_(s) * 4.2); n = len(x) + len(h); y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(h, n), n); y /= np.abs(y).max() + 1e-9; z = np.zeros(n); z[:len(x)] = x; return z * (1 - mix) + y * mix


def grava(nome, x, pico=.8, q=5):
    x = np.asarray(x) / np.abs(x).max() * pico; m = f"{OUT}/{nome}.wav"
    if nome not in ("ambiente", "fogo"): k = min(len(x), int(.03 * SR)); x[-k:] *= np.linspace(1, 0, k)
    with wave.open(m, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", m, "-c:a", "libvorbis", "-q:a", str(q), f"{OUT}/{nome}.ogg"], check=True); os.remove(m)


for i in range(3):   # lâmina no ar: o tom do ruído sobe e desce com a velocidade do braço
    d = .30 + .06 * (i == 2); t = t_(d); env = np.exp(-((t - .10 - .02 * i) / (.05 + .012 * i)) ** 2); g = env[:, None] ** np.array([.8, 1.2, 2.2]); x = ruido(d, 350, 900) * g[:, 0] * .5 + ruido(d, 900, 2600) * g[:, 1] + ruido(d, 2600, 7000) * g[:, 2] * .8; grava(f"corte{i+1}", x, .5)
for i in range(3):   # lâmina na placa
    x = metal(.55, 410 + 95 * i, 11, 9); x[:int(.05 * SR)] += ruido(.05, 800, 9000) * np.exp(-t_(.05) * 70) * 1.2; k = t_(.18); x[:len(k)] += np.sin(2 * np.pi * (110 * k - 160 * k * k)) * np.exp(-k * 26) * 1.1; grava(f"acerto{i+1}", sala(x, .9, .16), .75)
t = t_(1.0); x = np.sin(2 * np.pi * (62 * t - 16 * t * t)) * np.exp(-t * 6) * 1.5 + metal(1.0, 130, 14, 5, .8) * .6 + ruido(1., 60, 1800) * np.exp(-t * 14) * .9; grava("martelo", sala(x, 1.6, .28), .95)
for i in range(4):   # bota na grade
    x = metal(.22, 260 + 45 * i, 7, 26, 1.3) * .32; k = t_(.09); x[:len(k)] += ruido(.09, 90, 900) * np.exp(-k * 55); grava(f"passo{i+1}", x, .32)
for i in range(2): x = metal(.5, 95 + 14 * i, 9, 11, .9) * .6; k = t_(.25); x[:len(k)] += np.sin(2 * np.pi * 58 * k) * np.exp(-k * 18); grava(f"pesado{i+1}", sala(x, .8, .15), .55)
t = t_(.55); x = ruido(.55, 180, 1500) * (np.exp(-((t - .12) / .07) ** 2) + .7 * np.exp(-((t - .34) / .06) ** 2)); grava("rola", x, .4)
t = t_(.35); x = np.sin(2 * np.pi * (95 * t - 90 * t * t)) * np.exp(-t * 13) + ruido(.35, 150, 1200) * np.exp(-t * 28) * .7; grava("dor", x, .8)
x = np.zeros(int(2.2 * SR))   # o ídolo desmonta
for k in range(11): a = .06 + k * .10 + R.uniform(0, .10) + .02 * k; m = metal(.7, R.uniform(90, 420), 9, 8); i = int(a * SR); m = m[:len(x) - i]; x[i:i + len(m)] += m * (1 - k * .055)
grava("cai", sala(x, 1.4, .22), .85)
# o Caminho: o ar é puxado para dentro, um vão de silêncio e três sinos, um por arco
t = t_(2.6); x = 0 * t; k = t_(.16); x[:len(k)] += ruido(.16, 300, 5000) * (k / .16) ** 3 * .55
for i, f in enumerate((392.0, 587.3, 880.0)):
    a = int((.20 + .085 * i) * SR); u = t[:len(t) - a]; x[a:] += sum(np.sin(2 * np.pi * f * m * u + p) * np.exp(-u * c) * g for m, c, g, p in ((1, 1.9, 1, 0), (1.003, 1.8, .7, 1), (2.41, 3.6, .30, 0), (3.93, 6, .16, 2))) * (1 - np.exp(-u * 160)) * (1 - .16 * i)
grava("caminho", sala(x, 2., .35), .55)
# ambiente em laço de 20 s: fornalha grave, estalos de brasa, metal longe
N = 20; t = t_(N); x = ruido(N, 28, 95) * (.8 + .2 * np.sin(2 * np.pi * t * 3 / N)) + ruido(N, 140, 520) * .16 * (1 + .5 * np.sin(2 * np.pi * t * 7 / N))
for _ in range(150): i = int(R.uniform(0, N - .05) * SR); c = ruido(.02, 900, 6000) * np.exp(-t_(.02) * R.uniform(120, 400)) * R.uniform(.03, .17); x[i:i + len(c)] += c
for a in (3.1, 9.4, 15.2): m = metal(2.6, R.uniform(70, 150), 8, 2.2, .7); m = faixa(m, 40, 700) * np.minimum(t_(2.6) * 6, 1); i = int(a * SR); x[i:i + len(m)] += m * .22
k = int(.5 * SR); r = np.linspace(0, 1, k); f = x[-k:] * (1 - r) + x[:k] * r; x = np.concatenate([f, x[k:-k]]); grava("ambiente", x, .5, 3)
# o que quebra: um estalo seco e os cacos caindo depois, cada material com o seu tamanho de caco
def cacos(s, n, a, b, cai, seco, vida):
    x = np.zeros(int(s * SR)); k = t_(.05); x[:len(k)] += ruido(.05, *seco) * np.exp(-k * 70)
    for j in range(n):
        i = int(SR * min(R.exponential(vida), s - .12)); u = t_(.11); f = R.uniform(a, b); g = R.uniform(.15, .6) * np.exp(-i / SR * 3)
        x[i:i + len(u)] += (np.sin(2 * np.pi * f * u) + .5 * np.sin(2 * np.pi * f * 1.71 * u)) * np.exp(-u * cai) * g
    return x
for i in range(2):
    grava(f"vidro{i+1}", sala(cacos(.8, 34, 2600, 7800, 55, (1500, 9000), .10), .8, .12), .6)
    grava(f"barro{i+1}", sala(cacos(.6, 20, 420, 1500, 80, (120, 2600), .07), .8, .12), .75)
    grava(f"madeira{i+1}", sala(cacos(.55, 12, 160, 620, 60, (90, 1800), .05), .8, .12), .8)
t = t_(1.3); x = ruido(1.3, 1800, 9000) * (1 - np.exp(-t * 60)) * np.exp(-t * 3.4) * (1 + .35 * faixa(R.normal(size=len(t)), 8, 40) * 12); grava("vapor", x, .5)
t = t_(.9); x = (ruido(.9, 60, 420) + ruido(.9, 420, 1800) * .35) * (1 - np.exp(-t * 22)) * np.exp(-t * 5.5); grava("acende", x, .7)
t = t_(.9); x = metal(.9, 520, 9, 7, .6) * .5; k = t_(.04); x[:len(k)] += ruido(.04, 700, 9000) * np.exp(-k * 90) * 1.4; grava("trinca", sala(x, 1., .2), .7)
x = np.zeros(int(.85 * SR))   # três goles
for a in (.05, .32, .58): u = t_(.13); i = int(a * SR); x[i:i + len(u)] += np.sin(2 * np.pi * (150 * u + 520 * u * u)) * np.sin(np.pi * u / .13) ** 2
grava("gole", x + ruido(.85, 200, 900) * .03, .4)
# chama em laço de 4 s: sopro grave que ondula e estalos miúdos
N = 4; t = t_(N); x = ruido(N, 45, 260) * (.75 + .25 * np.sin(2 * np.pi * t * 5 / N) * np.sin(2 * np.pi * t * 11 / N)) + ruido(N, 300, 1600) * .12
for _ in range(46): i = int(R.uniform(0, N - .05) * SR); c = ruido(.02, 1200, 7000) * np.exp(-t_(.02) * R.uniform(150, 400)) * R.uniform(.08, .38); x[i:i + len(c)] += c
k = int(.3 * SR); r = np.linspace(0, 1, k); f = x[-k:] * (1 - r) + x[:k] * r; x = np.concatenate([f, x[k:-k]]); grava("fogo", x, .6, 3)
# o felugem: uma garganta só, com o tom que escorrega. `curva` é o tom ao longo do som, em Hz
def garganta(s, curva, treme=0, fundo=.0, aspero=.0):
    n = int(s * SR); u = np.linspace(0, 1, n); f = np.interp(u, np.linspace(0, 1, len(curva)), curva); t = t_(s)[:n]
    if treme: f = f * (1 + .10 * np.sin(2 * np.pi * treme * t))
    p = 2 * np.pi * np.cumsum(f) / SR; x = np.sin(p) + .45 * np.sin(2 * p) + .22 * np.sin(3 * p) + aspero * np.sign(np.sin(p)) * .4
    return (x * (1 + .4 * np.sin(2 * np.pi * (treme or 1) * t)) + ruido(s, 900, 5000)[:n] * fundo) * np.sin(np.pi * u ** .6) ** .8
for i, (a, b) in enumerate(((520, 830), (610, 980), (470, 760))): grava(f"trina{i+1}", garganta(.42, (a, a * 1.05, b, b * .94), 27, .05), .45)
for i, a in enumerate((900, 1080)): grava(f"guincho{i+1}", garganta(.26, (a * .7, a * 1.5, a * 1.2, a * .6), 0, .25, .5), .45)
for i, a in enumerate((420, 510)): grava(f"soluco{i+1}", garganta(.13, (a * .6, a * 1.6, a * 1.9), 0, .1), .4)
for i in range(2):   # língua áspera: ruído curto que abre e fecha
    t = t_(.12); grava(f"lambida{i+1}", ruido(.12, 700 + 200 * i, 4200) * np.sin(np.pi * t / .12) ** 2 * (1 + .6 * np.sin(2 * np.pi * 95 * t)), .3)
t = t_(1.7); grava("ronrona", ruido(1.7, 45, 420) * (.5 + .5 * np.sin(2 * np.pi * 24 * t)) ** 2 * (.75 + .25 * np.sin(2 * np.pi * 1.2 * t)) * np.minimum(1, np.minimum(t * 5, (1.7 - t) * 3)), .6)
t = t_(.7); grava("puf", ruido(.7, 80, 1400) * (1 - np.exp(-t * 90)) * np.exp(-t * 7), .55)
# a luta: cada arma tem o seu vento e a sua pancada
for i in range(2):
    d = .46; t = t_(d); g = np.exp(-((t - .20 - .02 * i) / .085) ** 2); grava(f"vento{i+1}", ruido(d, 90, 420) * g + ruido(d, 420, 1300) * g ** 2 * .5, .6)   # martelo
    d = .16; t = t_(d); g = np.exp(-((t - .055) / .026) ** 2); grava(f"fino{i+1}", ruido(d, 1500 + 400 * i, 5200) * g + ruido(d, 5200, 11000) * g ** 2 * .7, .38)   # lâminas
    t = t_(.7); x = np.sin(2 * np.pi * (84 * t - 46 * t * t)) * np.exp(-t * 9) * 1.5 + metal(.7, 190 + 40 * i, 9, 10, .9) * .5 + ruido(.7, 120, 2600) * np.exp(-t * 34); grava(f"baque{i+1}", sala(x, 1.1, .18), .9)
    t = t_(.24); x = ruido(.24, 260, 1500) * np.exp(-t * 26) + ruido(.24, 1500, 6500) * np.exp(-t * 60) * .8 + np.sin(2 * np.pi * (150 * t - 190 * t * t)) * np.exp(-t * 24) * .8; grava(f"talho{i+1}", x, .62)
t = t_(1.1); x = metal(1.1, 1180, 8, 4.6, .8) * .8 + metal(1.1, 2350, 5, 7, .6) * .4; k = t_(.03); x[:len(k)] += ruido(.03, 1500, 12000) * np.exp(-k * 120) * 1.3; grava("aparo", sala(x, 1.3, .25), .72)
x = metal(.5, 300, 9, 12, .9); k = t_(.12); x[:len(k)] += np.sin(2 * np.pi * 96 * k) * np.exp(-k * 28) * 1.1 + ruido(.12, 200, 2400) * np.exp(-k * 40) * .6; grava("bloqueio", sala(x, .8, .14), .7)
t = t_(1.3); x = np.sin(2 * np.pi * (70 * t - 22 * t * t)) * np.exp(-t * 5) * 1.6 + metal(1.3, 240, 12, 4.5, 1.1) * .7 + ruido(1.3, 700, 8000) * np.exp(-t * 26) * 1.2; j = int(.09 * SR); x[j:] += (metal(1.3, 640, 9, 6, 1.2) * .5)[:len(x) - j]; grava("quebra", sala(x, 1.7, .3), .95)
# o brasenho: garganta grande e rouca. O rosnado bate a 30 vezes por segundo
for i in range(2):
    n = .62 + .1 * i; g = garganta(n, (72 + 9 * i, 98 + 8 * i, 88, 64), 31, .10, 1.2); grava(f"rosna{i+1}", g + ruido(n, 180, 1300)[:len(g)] * .35 * np.sin(np.pi * np.linspace(0, 1, len(g))) * (1 + .8 * np.sin(2 * np.pi * 31 * t_(n)[:len(g)])), .8)
    g = garganta(.20, (240 + 30 * i, 330, 150), 0, .35, 1.0); k = t_(.05); j = len(g) - len(k); g[j:] += ruido(.05, 900, 7000) * np.exp(-k * 80) * 1.5; grava(f"morde{i+1}", g, .8)
    grava(f"ganido{i+1}", garganta(.30, (520, 940 + 120 * i, 760, 430), 0, .12, .25), .55)
g = sum(garganta(2.1, [f * k for f in (210, 330, 415, 420, 400, 300)], 5.2, .06, .15) * v for k, v in ((1, 1), (1.19, .45), (.75, .35))); grava("uiva", sala(g, 2.4, .42), .7)
# avisos e menu: madeira e sino pequeno, nada eletrônico
def sino(s, f, cai): t = t_(s); return sum(np.sin(2 * np.pi * f * m * t) * np.exp(-t * cai * c) * v for m, c, v in ((1, 1, 1), (2.76, 2.2, .35), (5.4, 4.5, .15))) * (1 - np.exp(-t * 400))
x = np.zeros(int(.9 * SR)); a = sino(.9, 523.3, 6); b = sino(.72, 784, 6); x[:len(a)] += a[:len(x)]; x[-len(b):] += b * .9; grava("impeto", x, .32)
t = t_(.07); grava("menu", (ruido(.07, 500, 2200) + np.sin(2 * np.pi * 680 * t)) * np.exp(-t * 85), .28)
t = t_(.16); grava("escolhe", np.sin(2 * np.pi * 300 * t) * np.exp(-t * 34) + ruido(.16, 700, 4200) * np.exp(-t * 60) * .6, .42)
x = np.zeros(int(1.3 * SR)); [x.__iadd__(np.pad(sino(.8, f, 5), (int(a * SR), 0))[:len(x)] if int(a * SR) + int(.8 * SR) >= len(x) else np.pad(sino(.8, f, 5), (int(a * SR), len(x) - int(a * SR) - int(.8 * SR)))) for a, f in ((0, 440), (.13, 554.4), (.26, 659.3))]; grava("ponto", sala(x, 1.2, .25), .4)
t = t_(3.0); x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * c) * v for f, c, v in ((98, 1.1, 1), (99.1, 1.2, .8), (196.5, 1.8, .6), (263, 2.6, .5), (401, 3.6, .3))) * (1 - np.exp(-t * 90)); x[:int(.05 * SR)] += ruido(.05, 120, 1600) * np.exp(-t_(.05) * 60) * .8; grava("promessa", sala(x, 2.6, .4), .7)
print(sum(os.path.getsize(f"{OUT}/{f}") for f in os.listdir(OUT)) // 1024, "KB", len(os.listdir(OUT)), "sons")
