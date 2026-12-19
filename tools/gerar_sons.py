#!/usr/bin/env python3
"""Gera todo o áudio do Ruína Arcana por síntese (numpy puro): efeitos, música e ambiente.
Nada é amostrado de outra obra: cada som nasce de senoides, ruído filtrado e envelopes.
Uso: python3 tools/gerar_sons.py  -> assets/som/*.wav (mono, 16 bits, 32 kHz)"""
import numpy as np, wave, os, sys

SR = 32000
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "som")
rng = np.random.default_rng(1717)

# ---------------------------------------------------------------- primitivas
def T(d): return np.arange(int(d * SR)) / SR
def env(n, a=0.002, d=0.1, curva=1.0):
    t = np.arange(n) / SR
    e = np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-np.maximum(t - a, 0) / max(d, 1e-4))
    return e ** curva
def fase(freq):  # freq: escalar ou array (varredura)
    f = np.broadcast_to(freq, freq.shape if hasattr(freq, "shape") else (1,)).astype(float)
    return 2 * np.pi * np.cumsum(f) / SR
def sen(freq, n=None):
    if np.isscalar(freq): freq = np.full(n, float(freq))
    return np.sin(fase(freq))
def tri(freq, n=None):
    if np.isscalar(freq): freq = np.full(n, float(freq))
    p = (fase(freq) / (2 * np.pi)) % 1.0
    return 4 * np.abs(p - 0.5) - 1
def pulso(freq, n=None, larg=0.5):
    if np.isscalar(freq): freq = np.full(n, float(freq))
    p = (fase(freq) / (2 * np.pi)) % 1.0
    return np.where(p < larg, 1.0, -1.0)
def serra(freq, n=None):
    if np.isscalar(freq): freq = np.full(n, float(freq))
    p = (fase(freq) / (2 * np.pi)) % 1.0
    return 2 * p - 1
def ruido(n): return rng.uniform(-1, 1, n)
def filtro(x, lo=0.0, hi=None, suave=1.3, circular=False):
    """passa-faixa pela FFT. circular=True: em ruído de loop, o loop fica sem emenda;
    senão o sinal ganha folga de zeros (o filtro não joga o começo no fim, sem estalo)"""
    n0 = len(x)
    if not circular: x = np.concatenate([x, np.zeros(n0)])
    n = len(x); X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if lo > 0: g *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** (2 * suave))
    if hi: g *= 1 / (1 + (f / hi) ** (2 * suave))
    return np.fft.irfft(X * g, n)[:n0]
def varredura(a, b, n, curva=1.0):
    k = np.linspace(0, 1, n) ** curva
    return a * (b / a) ** k
def satura(x, k=2.0): return np.tanh(k * x) / np.tanh(k)
def norm(x, pico=0.9):
    m = np.max(np.abs(x)); return x * (pico / m) if m > 0 else x
def pad(x, d): return np.concatenate([x, np.zeros(int(d * SR))])
def mix(*xs):
    n = max(len(x) for x in xs); r = np.zeros(n)
    for x in xs: r[:len(x)] += x
    return r
def eco(x, d=0.6, mistura=0.25, brilho=5000, seed=3):
    """reverb: convolução com cauda de ruído que decai (sala de pedra)"""
    r = np.random.default_rng(seed)
    n = int(d * SR); ir = r.uniform(-1, 1, n) * np.exp(-np.arange(n) / SR / (d / 5))
    ir = filtro(ir, 150, brilho); ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + 2 * n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[:len(x) + n]
    return pad(x, d) * (1 - mistura) + y * mistura * 1.6
def fade(x, fim=0.01):
    n = int(fim * SR)
    if n > 0 and len(x) > n: x[-n:] *= np.linspace(1, 0, n)
    return x
def salvar(nome, x, pico=0.9):
    x = norm(np.asarray(x, float), pico)
    if not nome.startswith(("amb_", "mus_")): x = fade(x)   # loops não levam fade (emenda limpa)
    d = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, nome + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())

# ---------------------------------------------------------------- efeitos de luta
def baque(f0, f1, d, n_d=0.04, brilho=3000):
    n = int(d * SR)
    corpo = sen(varredura(f0, f1, n, 0.5)) * env(n, 0.001, d / 3.5)
    estalo = filtro(ruido(n), 400, brilho) * env(n, 0.0005, n_d)
    return corpo + estalo * 0.7

def sino(f, parciais, d, dec=(1.0,), ganho=None):
    n = int(d * SR); x = np.zeros(n)
    for i, p in enumerate(parciais):
        g = ganho[i] if ganho else 1 / (i + 1)
        x += np.sin(2 * np.pi * f * p * T(d)[:n] + i) * g * env(n, 0.001, d * dec[i % len(dec)] / 4)
    return x

MATERIAIS = {
    # carne/couro: baque grave + estalo
    "carne": lambda forte: satura(baque(150 if not forte else 120, 55 if not forte else 38, 0.16 if not forte else 0.32,
                                        0.035 if not forte else 0.07, 2600 if not forte else 4200) * (1.0 if not forte else 1.3), 1.8 if forte else 1.2),
    # metal (armadura, sino): baque + anel inarmônico
    "metal": lambda forte: mix(baque(170, 60, 0.14 if not forte else 0.26, 0.03),
                               sino(587.3 if not forte else 440, [1, 2.76, 5.4, 8.93], 0.35 if not forte else 0.7,
                                    (1.0, 0.7, 0.5, 0.3)) * (0.45 if not forte else 0.6)),
    # pedra/magma: baque fundo + cascalho
    "pedra": lambda forte: satura(mix(baque(110, 40, 0.2 if not forte else 0.4, 0.05, 1600),
                                      filtro(ruido(int(0.25 * SR)) * (rng.uniform(0, 1, int(0.25 * SR)) > 0.86), 200, 2500)
                                      * env(int(0.25 * SR), 0.002, 0.07 if not forte else 0.12) * 0.9), 1.6),
    # cristal/gelo: estalo + brilho vítreo
    "cristal": lambda forte: mix(baque(200, 80, 0.1 if not forte else 0.2, 0.025, 6000) * 0.8,
                                 sino(1396.9 if not forte else 1174.7, [1, 2.32, 3.91, 5.1], 0.3 if not forte else 0.55,
                                      (0.8, 0.6, 0.4)) * (0.4 if not forte else 0.55)),
    # magia (runas, espíritos): baque + zumbido que sobe
    "magia": lambda forte: mix(baque(160, 60, 0.13 if not forte else 0.25, 0.03),
                               sen(varredura(300, 900 if not forte else 1400, int(0.18 * SR))) * env(int(0.18 * SR), 0.003, 0.05)
                               * (0.35 if not forte else 0.5)),
}

def gerar_efeitos():
    for mat, f in MATERIAIS.items():
        for forte in (False, True):
            x = f(forte)
            if forte: x = eco(x, 0.5, 0.18)
            salvar("golpe_%s_%s" % ("forte" if forte else "fraco", mat), x, 0.95 if forte else 0.8)
    # defesa: tinido de escudo mágico (curto, agudo, sem grave)
    n = int(0.22 * SR)
    x = mix(filtro(ruido(n), 2500, 9000) * env(n, 0.0005, 0.02),
            sino(1320, [1, 1.5, 2.01], 0.22, (0.6, 0.4, 0.3)) * 0.5, pulso(880, n, 0.3) * env(n, 0.0005, 0.015) * 0.2)
    salvar("defesa", eco(x, 0.3, 0.15), 0.7)
    # ar cortado (golpe saindo)
    for nome, d, lo, hi, g in (("ar_fraco", 0.12, 900, 5000, 0.45), ("ar_forte", 0.22, 500, 3500, 0.6)):
        n = int(d * SR); a = filtro(ruido(n), lo, hi); b = filtro(ruido(n), lo * 2, hi * 1.6)
        k = np.linspace(0, 1, n)
        x = (a * (1 - k) + b * k) * np.sin(np.pi * k) ** 1.5
        salvar(nome, x, g)
    # pulo: sopro curto que sobe; pouso: baque macio com poeira; queda: corpo no chão
    n = int(0.16 * SR); k = np.linspace(0, 1, n)
    salvar("pulo", filtro(ruido(n), 700, 4000) * np.sin(np.pi * k) ** 2 * (0.5 + k), 0.4)
    n = int(0.18 * SR)
    salvar("pouso", mix(baque(110, 50, 0.12, 0.02, 1200), filtro(ruido(n), 300, 3000) * env(n, 0.003, 0.05) * 0.4), 0.5)
    n = int(0.6 * SR)
    x = mix(satura(baque(90, 32, 0.45, 0.06, 1500) * 1.4, 1.8), filtro(ruido(n), 80, 900) * env(n, 0.005, 0.18) * 0.6)
    salvar("queda", eco(x, 0.6, 0.15), 0.95)
    # especial: carga arcana que sobe (acorde em arpejo + varredura de ruído)
    d = 0.55; n = int(d * SR); x = np.zeros(n)
    for i, st in enumerate([0, 7, 12, 15, 19]):
        ini = int(i * 0.06 * SR); m = n - ini
        x[ini:] += tri(220 * 2 ** (st / 12), m) * env(m, 0.003, 0.18) * 0.35
    k = np.linspace(0, 1, n)
    x += filtro(ruido(n), 1500, 7000) * k ** 2 * 0.4 + sen(varredura(150, 600, n)) * k * 0.3
    salvar("especial", eco(x, 0.6, 0.3, 7000), 0.75)
    # explosão do especial: estouro + brilho que se espalha
    n = int(0.7 * SR)
    x = mix(satura(baque(140, 30, 0.5, 0.12, 5000) * 1.5, 2.0), sino(880, [1, 2.4, 3.7, 5.3], 0.7, (0.7, 0.5, 0.4)) * 0.25,
            filtro(ruido(n), 2000, 9000) * env(n, 0.002, 0.15) * 0.3)
    salvar("explosao", eco(x, 0.8, 0.25), 0.95)
    # nocaute: estrondo + sino grave que se arrasta
    x = mix(satura(baque(80, 25, 0.8, 0.15, 3500) * 1.8, 2.2),
            sino(98, [1, 2.0, 2.76, 4.07, 5.4], 2.4, (1.0, 0.8, 0.6, 0.5, 0.4), [1, 0.5, 0.6, 0.35, 0.25]) * 0.7)
    salvar("nocaute", eco(x, 1.6, 0.35, 4000), 0.98)

# ---------------------------------------------------------------- anúncios e menu
def gerar_anuncios():
    # round: gongo de bronze
    x = sino(147, [1, 1.48, 2.02, 2.69, 3.6, 4.4], 2.2, (1.0, 0.9, 0.7, 0.6, 0.5, 0.4), [1, 0.7, 0.6, 0.45, 0.3, 0.2])
    n = len(x); x += filtro(ruido(n), 600, 5000) * env(n, 0.002, 0.08) * 0.3
    salvar("round", eco(x, 1.5, 0.35), 0.9)
    # lutem: acorde de metais cortado + prato
    d = 0.9; n = int(d * SR); x = np.zeros(n)
    for st in (0, 7, 12, 15, 19):
        f = 146.8 * 2 ** (st / 12)
        x += (serra(f * 1.003, n) + serra(f * 0.997, n)) * 0.2
    x = filtro(x, 80, 2600) * env(n, 0.01, 0.35)
    x = mix(x, filtro(ruido(n), 4000, 12000) * env(n, 0.001, 0.25) * 0.5, baque(120, 40, 0.3, 0.05) * 0.8)
    salvar("lutem", eco(x, 1.0, 0.3), 0.95)
    # tempo: dois toques de sino descendo
    a = sino(880, [1, 2.4, 3.9], 0.6, (0.8, 0.5)); b = sino(659, [1, 2.4, 3.9], 1.0, (0.9, 0.5))
    salvar("tempo", eco(mix(a, np.concatenate([np.zeros(int(0.22 * SR)), b])), 0.9, 0.3), 0.8)
    # perfeito: arpejo de cristal subindo
    x = np.zeros(int(1.6 * SR))
    for i, st in enumerate([0, 3, 7, 10, 14, 15, 19, 24]):
        s = sino(293.66 * 2 * 2 ** (st / 12), [1, 2.32, 3.91], 0.8, (0.7, 0.5)) * 0.5
        ini = int(i * 0.075 * SR); x[ini:ini + len(s)] += s[:len(x) - ini]
    salvar("perfeito", eco(x, 1.2, 0.35, 8000), 0.8)
    # menu: blip (mover), dois tons subindo (ok), dois descendo (voltar), recusa
    n = int(0.05 * SR)
    salvar("menu_mover", mix(pulso(1046, n, 0.25) * env(n, 0.001, 0.015), tri(2093, n) * env(n, 0.001, 0.01) * 0.3), 0.35)
    def dois(f1, f2, larg=0.25, d=0.07):
        m = int(d * SR)
        a = pulso(f1, m, larg) * env(m, 0.001, 0.03); b = pulso(f2, m * 2, larg) * env(m * 2, 0.001, 0.06)
        return eco(np.concatenate([a, b]), 0.25, 0.2, 7000)
    salvar("menu_ok", mix(dois(784, 1175), sino(2349, [1, 2.4], 0.3, (0.5,)) * 0.15), 0.5)
    salvar("menu_voltar", dois(784, 523, 0.4), 0.4)
    n = int(0.12 * SR)
    salvar("menu_nao", pulso(174.6, n, 0.5) * env(n, 0.001, 0.05) * 0.6 + pulso(164.8, n, 0.5) * env(n, 0.001, 0.05) * 0.6, 0.35)

# ---------------------------------------------------------------- ambiente (loops de 8 s sem emenda)
def gerar_ambiente():
    d = 8.0; n = int(d * SR); t = np.arange(n) / SR
    def onda(hz, fase=0.0): return np.sin(2 * np.pi * hz * t + fase)   # hz múltiplos de 1/8 s: fecha o loop
    def bolha(x, ini, f, dur, g):  # chirp que sobe, colocado em volta do loop
        m = int(dur * SR); s = sen(varredura(f, f * 2.2, m)) * env(m, 0.002, dur / 3) * g
        idx = (np.arange(m) + ini) % n; x[idx] += s
    def gota(x, ini, g):
        m = int(0.03 * SR); s = filtro(ruido(m), 2500, 9000) * env(m, 0.0005, 0.006) * g
        idx = (np.arange(m) + ini) % n; x[idx] += s
    # santuário: vento entre ruínas + brasas estalando
    vento = filtro(ruido(n), 120, 900, circular=True) * (0.55 + 0.45 * onda(0.125) * onda(0.25, 1.0))
    x = vento.copy()
    for _ in range(40): gota(x, rng.integers(n), rng.uniform(0.05, 0.2))
    salvar("amb_santuario", x, 0.35)
    # jardins: brisa leve + pássaros de fantasia (trinados senoidais)
    x = filtro(ruido(n), 200, 1500, circular=True) * (0.6 + 0.4 * onda(0.25)) * 0.7
    for _ in range(9):
        ini = rng.integers(n); f = rng.uniform(2200, 3600)
        for j in range(rng.integers(2, 5)):
            m = int(0.07 * SR); s = sen(f + 500 * np.sin(np.linspace(0, 6, m))) * env(m, 0.005, 0.03) * 0.25
            idx = (np.arange(m) + ini + j * int(0.09 * SR)) % n; x[idx] += s
    salvar("amb_jardins", x, 0.3)
    # vidraria: caldeirões borbulhando + chiado de vapor
    x = filtro(ruido(n), 3000, 8000, circular=True) * (0.15 + 0.1 * onda(0.5))
    for _ in range(70): bolha(x, rng.integers(n), rng.uniform(180, 520), rng.uniform(0.04, 0.12), rng.uniform(0.2, 0.5))
    salvar("amb_vidraria", x, 0.35)
    # campanário: chuva + trovão distante
    x = filtro(ruido(n), 1200, 7000, circular=True) * 0.45 + filtro(ruido(n), 150, 600, circular=True) * 0.25
    for _ in range(260): gota(x, rng.integers(n), rng.uniform(0.1, 0.35))
    ini = int(2.5 * SR); m = int(3.5 * SR); tr = filtro(ruido(m), 30, 220) * env(m, 0.25, 0.9) * 1.6
    x[ini:ini + m] += tr
    salvar("amb_campanario", x, 0.4)
    # coração: zumbido do cristal (graves que batem) + cintilar
    x = (onda(55) + 0.7 * onda(55.25) + 0.4 * onda(110.125, 1) + 0.25 * onda(164.875, 2)) * (0.7 + 0.3 * onda(0.125))
    for _ in range(14):
        s = sino(rng.choice([1760, 2093, 2349, 2637]), [1, 2.32], 1.2, (0.6,)) * 0.08
        ini = rng.integers(n); idx = (np.arange(len(s)) + ini) % n; x[idx] += s
    salvar("amb_coracao", x, 0.35)

# ---------------------------------------------------------------- música
NOTA = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}
def hz(nome):  # "D4", "A#3"
    return 440 * 2 ** ((NOTA[nome[:-1]] + 12 * (int(nome[-1]) + 1) - 69) / 12)

def render(eventos, dur):
    """eventos: (inicio_s, som_array). Cauda que passa do fim volta pro começo (loop sem emenda)."""
    n = int(dur * SR); x = np.zeros(n)
    for ini, s in eventos:
        i = int(ini * SR); idx = (np.arange(len(s)) + i) % n
        np.add.at(x, idx, s)
    return x

def bumbo(g=1.0):
    m = int(0.28 * SR); return (sen(varredura(130, 42, m, 0.4)) * env(m, 0.001, 0.08) + filtro(ruido(m), 1000, 5000) * env(m, 0.0005, 0.004) * 0.4) * g
def caixa(g=1.0):
    m = int(0.22 * SR); return (filtro(ruido(m), 900, 7000) * env(m, 0.001, 0.05) + sen(190, m) * env(m, 0.001, 0.03) * 0.6) * g
def chimbal(g=1.0, d=0.03):
    m = int(0.08 * SR); return filtro(ruido(m), 7000, 14000) * env(m, 0.0005, d) * g

def musica_luta():
    bpm = 148; b = 60 / bpm; compasso = 4 * b; ncomp = 16; dur = ncomp * compasso
    ev = []
    # harmonia (Ré menor dórico/eólio): Dm Bb C Am | Dm Bb Gm A
    acordes = [("D", "F", "A"), ("A#", "D", "F"), ("C", "E", "G"), ("A", "C", "E"),
               ("D", "F", "A"), ("A#", "D", "F"), ("G", "A#", "D"), ("A", "C#", "E")]
    raiz = ["D2", "A#1", "C2", "A1", "D2", "A#1", "G1", "A1"]
    for c in range(ncomp):
        t0 = c * compasso; ac = acordes[c % 8]; r = hz(raiz[c % 8])
        # baixo galopante em oitavas
        for i, pas in enumerate([0, 0.5, 0.75, 1.5, 2, 2.5, 2.75, 3.5]):
            f = r * (2 if i % 2 else 1); m = int(0.18 * SR)
            ev.append((t0 + pas * b, filtro(pulso(f, m, 0.4), 40, 1800) * env(m, 0.002, 0.09) * 0.42))
        # bateria
        for pas in [0, 1.5, 2, 2.75]: ev.append((t0 + pas * b, bumbo(0.9)))
        for pas in [1, 3]: ev.append((t0 + pas * b, caixa(0.6)))
        if c % 4 == 3: ev += [(t0 + 3.5 * b, caixa(0.45)), (t0 + 3.75 * b, caixa(0.5))]
        for k in range(8): ev.append((t0 + k * 0.5 * b, chimbal(0.22 if k % 2 else 0.14)))
        # pad de acorde (serras desafinadas filtradas) só na 2ª metade
        if c >= 8:
            m = int(compasso * SR); p = np.zeros(m)
            for nn in ac:
                f = hz(nn + "3")
                p += serra(f * 1.004, m) + serra(f * 0.996, m)
            ev.append((t0, filtro(p, 120, 1400) * env(m, 0.08, 3.0) * 0.06))
        # arpejo rápido de cristal (16 avos)
        for k in range(16):
            nn = ac[[0, 1, 2, 1][k % 4]]; f = hz(nn + ("5" if k % 8 < 4 else "4")); m = int(0.1 * SR)
            ev.append((t0 + k * 0.25 * b, tri(f, m) * env(m, 0.001, 0.04) * 0.1))
    # melodia principal (pulso 25% com vibrato), compassos 4-15
    mel = [("D5", 0, 1.5), ("F5", 1.5, 0.5), ("E5", 2, 1), ("D5", 3, 0.5), ("C5", 3.5, 0.5),
           ("A#4", 4, 1.5), ("D5", 5.5, 0.5), ("F5", 6, 1), ("A5", 7, 1),
           ("G5", 8, 1.5), ("F5", 9.5, 0.5), ("E5", 10, 1), ("C5", 11, 1),
           ("E5", 12, 0.5), ("D5", 12.5, 0.5), ("C5", 13, 0.5), ("A4", 13.5, 0.5), ("C#5", 14, 2)]
    for volta in (4, 12):
        for nn, ini, d in mel:
            if volta == 12 and ini >= 14: nn, d = "D5", 2
            m = int(d * b * SR); f = hz(nn) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * np.arange(m) / SR) * np.minimum(np.arange(m) / SR / 0.2, 1))
            s = filtro(pulso(f, None, 0.25), 150, 5000) * env(m, 0.005, d * b * 0.8, 0.6) * 0.16
            ev.append((volta * compasso + ini * b, s))
    x = render(ev, dur)
    return satura(norm(x, 0.95), 1.3), dur

def musica_menu():
    bpm = 84; b = 60 / bpm; compasso = 4 * b; ncomp = 8; dur = ncomp * compasso
    ev = []
    acordes = [("D", "F", "A", "C"), ("A#", "D", "F", "A"), ("G", "A#", "D", "F"), ("A", "C#", "E", "G")]
    for c in range(ncomp):
        t0 = c * compasso; ac = acordes[(c // 2) % 4]
        m = int(compasso * 2 * SR) if c % 2 == 0 else 0
        if m:
            p = np.zeros(m)
            for i, nn in enumerate(ac):
                f = hz(nn + "3"); p += (serra(f * 1.003, m) + serra(f * 0.997, m) + sen(f * 2, m) * 0.5)
            ev.append((t0, filtro(p, 100, 1100) * env(m, 0.6, 6.0) * 0.05))
            mb = int(compasso * 2 * SR); ev.append((t0, sen(hz(ac[0] + "2"), mb) * env(mb, 0.05, 2.5) * 0.35))
        # caixa de música: arpejo em colcheias
        for k in range(8):
            nn = ac[[0, 2, 1, 3, 2, 1, 3, 2][k]]; f = hz(nn + ("5" if k in (3, 6) else "4")); mm = int(0.9 * SR)
            ev.append((t0 + k * 0.5 * b, sino(f, [1, 3.0, 5.2], 0.9, (0.6, 0.4, 0.3)) * 0.09))
        if c >= 4:
            for pas in (0, 2.5): ev.append((t0 + pas * b, bumbo(0.35)))
            ev.append((t0 + 3 * b, filtro(ruido(int(0.4 * SR)), 2000, 9000) * env(int(0.4 * SR), 0.001, 0.12) * 0.08))
    x = render(ev, dur)
    return satura(norm(x, 0.9), 1.1), dur

# ---------------------------------------------------------------- nivelamento (o conjunto conversa)
## Antes cada arquivo era normalizado pelo pico, e o volume percebido variava ~7 dB entre golpes de materiais
## diferentes (cristal e metal soavam fracos perto de carne), a música do menu ficava ~5 dB acima da de luta e o
## ambiente da vidraria sumia perto da chuva do campanário. Aqui cada arquivo vai a um alvo de loudness
## (RMS em janela de 400 ms com pesagem parecida com a K: corta grave, realça agudo), com limitador suave nos picos.
ALVO = {"golpe_fraco_": -15.5, "golpe_forte_": -13.0, "defesa": -15.5, "ar_fraco": -18.0, "ar_forte": -16.5,
        "pulo": -19.0, "pouso": -20.0, "queda": -14.5, "especial": -14.0, "explosao": -13.0, "nocaute": -12.0,
        "round": -12.0, "lutem": -12.0, "tempo": -12.5, "perfeito": -12.5,
        "menu_mover": -18.0, "menu_ok": -17.0, "menu_voltar": -17.5, "menu_nao": -18.0,
        "mus_luta": -18.0, "mus_menu": -17.0, "amb_": -20.0}

def loudness(x):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    xk = np.fft.irfft(X * np.clip(f / 100, 0, 1) ** 2 * (1 + 0.6 * (f > 1500)), len(x))
    w = max(1, min(int(0.4 * SR), len(x)))
    return 20 * np.log10(np.sqrt(np.convolve(xk ** 2, np.ones(w) / w, "valid")).max() + 1e-9)

def limitar(x, teto=0.93):
    a = np.abs(x); acima = a > teto * 0.8
    y = x.copy(); k = teto * 0.8; r = teto - k
    y[acima] = np.sign(x[acima]) * (k + r * np.tanh((a[acima] - k) / r))
    return y

def nivelar():
    for arq in sorted(os.listdir(OUT)):
        if not arq.endswith(".wav"): continue
        nome = arq[:-4]
        alvo = next((v for k, v in ALVO.items() if nome == k or (k.endswith("_") and nome.startswith(k))), None)
        if alvo is None: continue
        with wave.open(os.path.join(OUT, arq)) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768.0
        if nome == "mus_luta":
            # abre espaço pro baque dos golpes: tira ~5 dB da faixa 50-180 Hz da música (filtro circular: loop intacto)
            X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
            X *= 1 - 0.44 * np.exp(-((np.log2(np.maximum(f, 1) / 95)) ** 2) / (2 * 0.55 ** 2))
            x = np.fft.irfft(X, len(x))
        x = x * 10 ** ((alvo - loudness(x)) / 20)
        if not nome.startswith(("amb_", "mus_")): x = limitar(x)
        else: x = x * min(1.0, 0.95 / max(np.abs(x).max(), 1e-9))   # loop: só ganho (limitador mudaria a emenda)
        d = (np.clip(x, -1, 1) * 32767).astype(np.int16)
        with wave.open(os.path.join(OUT, arq), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
        print("nivel %-22s %+5.1f dB  pico %.2f" % (nome, alvo, np.abs(x).max()))

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    so = sys.argv[1:] or ["efeitos", "anuncios", "ambiente", "musica"]
    if "efeitos" in so: gerar_efeitos()
    if "anuncios" in so: gerar_anuncios()
    if "ambiente" in so: gerar_ambiente()
    if "musica" in so:
        x, _ = musica_luta(); salvar("mus_luta", x, 0.8)
        x, _ = musica_menu(); salvar("mus_menu", x, 0.8)
    nivelar()
    print("ok", sorted(os.listdir(OUT)))
