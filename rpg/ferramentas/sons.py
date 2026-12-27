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
    if nome != "ambiente": k = min(len(x), int(.03 * SR)); x[-k:] *= np.linspace(1, 0, k)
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
print(sum(os.path.getsize(f"{OUT}/{f}") for f in os.listdir(OUT)) // 1024, "KB", len(os.listdir(OUT)), "sons")
