"""Caixa de ferramentas de som do Ruina: ruído, filtros, ressonância, sala, gravações livres e instrumentos.
Tudo é um vetor numpy em 44100 Hz (mono = 1 coluna, estéreo = matriz N x 2)."""
import hashlib, os, subprocess, tempfile, zlib
from functools import lru_cache
import numpy as np, soundfile as sf
from scipy import signal
from scipy.fft import irfft, next_fast_len, rfft, rfftfreq

SR = 44100
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAIDA = os.environ.get("RUINA_SOM", RAIZ + "/assets/som") + "/"
# material de fora, só livre (como baixar: tools/sons/LEIA-ME.md)
KIT = os.environ.get("RUINA_KIT", "")                                   # SFX Kit, da Wyzowl (CC0)
SONICPI = os.environ.get("RUINA_SONICPI", "/usr/share/sonic-pi/samples")   # gravações do Sonic Pi (CC0)
GRAVACOES = os.environ.get("RUINA_GRAVACOES", os.path.dirname(os.path.abspath(__file__)) + "/gravacoes")   # gente e coisas de verdade, já no projeto (autores em CREDITOS.md)
FONTE = os.environ.get("RUINA_FONTE", "/usr/share/sounds/sf3/MuseScore_General_Full.sf3")   # MuseScore General (MIT)
CACHE = os.environ.get("RUINA_CACHE", os.path.join(tempfile.gettempdir(), "ruina_som"))

# ---------------------------------------------------------------- tempo e envelopes
def rng(nome): return np.random.default_rng(zlib.crc32(nome.encode()))
def N(d): return max(1, int(round(d * SR)))
def T(d): return np.arange(N(d)) / SR
def vazio(d): return np.zeros(N(d))
def curva(d, *pts):
    """linha quebrada: curva(1.0, (0, 0), (0.01, 1), (1, 0))"""
    p = np.array(pts, float); return np.interp(T(d), p[:, 0], p[:, 1])
def curva_exp(d, *pts):
    """igual, mas em proporção (bom para frequência e volume); valores > 0"""
    p = np.array(pts, float); return np.exp(np.interp(T(d), p[:, 0], np.log(p[:, 1])))
def cai(d, t60): return np.exp(-6.91 * T(d) / t60)
def env(d, a, t60, seg=0.0):
    """ataque em a, segura seg e cai 60 dB em t60"""
    t = T(d); s = np.clip(t / max(a, 1e-4), 0, 1); return s * np.exp(-6.91 * np.clip(t - a - seg, 0, None) / t60)
def sino_env(d, meio, larg): return np.exp(-0.5 * ((T(d) - meio) / larg) ** 2)
def bordas(x, a=0.002, b=0.01):
    x = x.copy(); na, nb = min(N(a), len(x)), min(N(b), len(x))
    ra, rb = np.linspace(0, 1, na), np.linspace(1, 0, nb)
    if x.ndim > 1: ra, rb = ra[:, None], rb[:, None]
    x[:na] *= ra; x[-nb:] *= rb; return x
def db(v): return 10 ** (v / 20)

# ---------------------------------------------------------------- ondas e ruído
def fase(f, d=None):
    f = np.full(N(d), float(f)) if np.isscalar(f) else np.asarray(f, float)
    return 2 * np.pi * np.cumsum(f) / SR
def sen(f, d=None): return np.sin(fase(f, d))
def serra(f, d=None):
    p = fase(f, d) / (2 * np.pi); dt = np.gradient(p); x = 2 * (p % 1) - 1; u = p % 1      # com polyblep (sem chiado digital)
    a = u < dt; b = u > 1 - dt; x[a] -= (2 * u[a] / dt[a] - (u[a] / dt[a]) ** 2 - 1); x[b] -= ((u[b] - 1) / dt[b]) ** 2 + 2 * (u[b] - 1) / dt[b] + 1
    return x
def quadrada(f, d=None, larg=0.5):
    f = np.full(N(d), float(f)) if np.isscalar(f) else np.asarray(f, float); s = serra(f); k = SR / np.maximum(f, 1) * larg
    i = np.arange(len(f)) - k; return s - np.interp(i, np.arange(len(f)), s)
def fm(f, razao, indice, d=None):
    f = np.full(N(d), float(f)) if np.isscalar(f) else f; return np.sin(fase(f) + indice * np.sin(fase(f * razao)))
def ruido(d, r, cor=0.0):
    """cor 0 = branco, 1 = rosa, 2 = marrom"""
    n = N(d); x = r.standard_normal(n)
    if cor:
        X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR); X *= 1 / np.maximum(f, 25) ** (cor / 2); x = np.fft.irfft(X, n)
    return x / np.abs(x).std() * 0.3
def lento(d, r, hz, lo=0.0, hi=1.0):
    """curva que vagueia, hz mudanças por segundo"""
    k = max(4, int(d * hz) + 3); p = r.uniform(lo, hi, k); return np.interp(T(d) * hz, np.arange(k), p) if d * hz < 2 else _suave(d, hz, p)
def _suave(d, hz, p):
    u = np.clip(T(d) * hz, 0, len(p) - 1.001); i = u.astype(int); f = u - i; f = f * f * (3 - 2 * f); return p[i] * (1 - f) + p[i + 1] * f

# ---------------------------------------------------------------- filtros
def baixa(x, f, o=2): return _sos(x, signal.butter(o, min(f, SR * .47), "low", fs=SR, output="sos"))
def alta(x, f, o=2): return _sos(x, signal.butter(o, f, "high", fs=SR, output="sos"))
def banda(x, a, b, o=2): return _sos(x, signal.butter(o, [a, min(b, SR * .47)], "band", fs=SR, output="sos"))
def _sos(x, s): return signal.sosfilt(s, x, axis=0)
def pico(x, f, q, g):
    """realça (g em dB) em volta de f"""
    A = db(g / 2); w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    return signal.lfilter([1 + al * A, -2 * c, 1 - al * A], [1 + al / A, -2 * c, 1 - al / A], x, axis=0)
def ressoa(x, f, q):
    b, a = signal.iirpeak(min(f, SR * .47), q, fs=SR); return signal.lfilter(b, a, x, axis=0)
def varre(x, fc, q=0.8, tipo="banda", B=48):
    """filtro que anda: fc é a curva em Hz"""
    n = len(x); fc = np.full(n, float(fc)) if np.isscalar(fc) else np.interp(np.arange(n), np.linspace(0, n - 1, len(fc)), fc)
    q = np.full(n, float(q)) if np.isscalar(q) else q; y = np.empty(n); z = np.zeros(2)
    for i in range(0, n, B):
        w = 2 * np.pi * min(max(fc[i], 20), SR * .45) / SR; al = np.sin(w) / (2 * q[i]); c = np.cos(w)
        b = {"banda": (al, 0, -al), "baixa": ((1 - c) / 2, 1 - c, (1 - c) / 2), "alta": ((1 + c) / 2, -1 - c, (1 + c) / 2)}[tipo]
        y[i:i + B], z = signal.lfilter(b, (1 + al, -2 * c, 1 - al), x[i:i + B], zi=z)
    return y

# ---------------------------------------------------------------- ressonâncias
def modos(d, lista, r=None, solto=0.0):
    """soma de sinos simples: lista de (Hz, volume, t60)"""
    t = T(d); y = np.zeros(len(t))
    for f, a, t60 in lista:
        if f > SR * .46: continue
        if r is not None: f *= 1 + r.uniform(-solto, solto); ph = r.uniform(0, 6.28)
        else: ph = 0
        m = min(len(t), N(t60 * 1.2)); y[:m] += a * np.sin(2 * np.pi * f * t[:m] + ph) * np.exp(-6.91 * t[:m] / t60)
    return y
def corda(d, f, r, brilho=0.6, t60=1.0, dedo=0.25):
    """corda beliscada (Karplus-Strong)"""
    n = N(d); p = SR / f; k = int(p); fr = p - k; ex = np.zeros(n); b = r.standard_normal(k + 2); b = baixa(b, 1500 + brilho * 12000)
    b -= np.roll(b, max(1, int(k * dedo))); ex[:min(n, k + 2)] = b[:min(n, k + 2)]
    g = 10 ** (-3 / (f * t60)); s = 0.5 * brilho + 0.5; a = np.zeros(k + 3); a[0] = 1; a[k] -= g * s * (1 - fr); a[k + 1] -= g * (s * fr + (1 - s) * (1 - fr)); a[k + 2] -= g * (1 - s) * fr
    y = signal.lfilter([1], a, ex); return y / (np.abs(y).max() + 1e-9)

# ---------------------------------------------------------------- montagem
def soma(*partes):
    """soma((x, volume, começo), ...); aceita mono e estéreo juntos"""
    L = [(p if isinstance(p, tuple) else (p,)) for p in partes]; L = [(p[0], p[1] if len(p) > 1 else 1.0, N(p[2]) if len(p) > 2 and p[2] > 0 else 0) for p in L]
    n = max(len(x) + i for x, _, i in L); est = any(x.ndim > 1 for x, _, _ in L); y = np.zeros((n, 2) if est else n)
    for x, g, i in L:
        if est and x.ndim == 1: x = np.repeat(x[:, None], 2, 1)
        y[i:i + len(x)] += x * g
    return y
def corta(x, a, b=None):
    return x[N(a) if a > 0 else 0:(N(b) if b else None)]
def dura(x, d, some=0.03):
    n = N(d)
    if len(x) < n: x = np.concatenate([x, np.zeros((n - len(x),) + x.shape[1:])])
    return bordas(x[:n], 0.0005, some)
def inverte(x): return x[::-1].copy()
def tom(x, semis):
    """toca mais agudo/grave, como fita (muda a duração junto)"""
    k = 2 ** (semis / 12); n = int(len(x) / k); i = np.arange(n) * k
    if k > 1.05: x = baixa(x, SR * .45 / k, 4)
    if x.ndim > 1: return np.stack([np.interp(i, np.arange(len(x)), x[:, c]) for c in range(2)], 1)
    return np.interp(i, np.arange(len(x)), x)
def fita(x, *pts):
    """fita com a velocidade mudando: pts = (tempo da saída, semitons)"""
    d = pts[-1][0]; i = np.cumsum(2 ** (curva(d, *pts) / 12)); i = i[i < len(x) - 1]; return np.interp(i, np.arange(len(x)), x)
def estica(x, k):
    """muda a duração sem mudar o tom (k > 1 = mais longo)"""
    if x.ndim > 1: return np.stack([estica(x[:, c], k) for c in range(2)], 1)
    n, h = 2048, 512; hs = h / k; w = np.hanning(n); x = np.pad(x, n); q = int((len(x) - n) / hs); y = np.zeros(int(q * h + n)); pw = 2 * np.pi * np.arange(n // 2 + 1) * h / n; ph = None
    for i in range(q):
        a = int(i * hs); F = np.fft.rfft(x[a:a + n] * w); G = np.fft.rfft(x[max(0, a - h):max(0, a - h) + n] * w)
        ph = np.angle(F) if ph is None else ph + pw + ((np.angle(F) - np.angle(G) - pw + np.pi) % (2 * np.pi) - np.pi); y[i * h:i * h + n] += np.fft.irfft(np.abs(F) * np.exp(1j * ph), n) * w
    y = y[int(n * k):]; return y / 1.5
def satura(x, g=2.0): return np.tanh(x * g) / np.tanh(g)
def norma(x, p=1.0): return x * (p / (np.abs(x).max() + 1e-9))
def mono(x): return x.mean(1) if x.ndim > 1 else x
def lado(x, p):
    """põe o mono num lugar: p de -1 (esquerda) a 1 (direita)"""
    a = (p + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
def largo(x, r, ms=11.0):
    """abre um mono em estéreo com atrasos curtos"""
    y = np.stack([x, x], 1)
    for c in range(2):
        k = N(r.uniform(.4, 1) * ms / 1000); y[k:, c] += (-1) ** c * .5 * x[:len(x) - k]
    return y

@lru_cache(64)
def _ir(t60, brilho, pre, semente, est):
    r = np.random.default_rng(semente); n = N(t60 * 1.1); t = np.arange(n) / SR; y = np.zeros((n, 2 if est else 1))
    for c in range(y.shape[1]):
        x = r.standard_normal(n); lo = baixa(x, 400) * 2.2 * np.exp(-6.91 * t / (t60 * 1.15)); me = banda(x, 400, 3000) * np.exp(-6.91 * t / t60); hi = alta(x, 3000) * np.exp(-6.91 * t / (t60 * (.25 + .55 * brilho))) * brilho
        s = lo * .8 + me + hi; s *= np.clip(t / .008, 0, 1); y[:, c] = s
        for k in range(7):    # primeiras batidas nas paredes
            i = N(pre + r.uniform(.004, .05 + t60 * .02)); y[min(i, n - 1), c] += r.choice([-1, 1]) * r.uniform(2, 7) * (.8 ** k)
    return y / np.sqrt((y ** 2).sum(0).mean())
def sala(x, t60=0.6, quanto=0.2, brilho=0.6, pre=0.008, est=False, semente=7):
    """eco de sala: quanto = parte molhada"""
    ir = _ir(round(t60, 2), round(brilho, 2), pre, semente, est or x.ndim > 1); X = x if x.ndim > 1 else np.repeat(x[:, None], ir.shape[1], 1)
    m = np.stack([signal.fftconvolve(X[:, c], ir[:, c]) for c in range(ir.shape[1])], 1); k = np.sqrt((x ** 2).sum() / max((m ** 2).sum() / m.shape[1], 1e-12)); m = np.concatenate([np.zeros((N(pre), m.shape[1])), m * min(k, 3)])
    y = m * quanto; y[:len(X)] += X * (1 - quanto * .5); return y if y.shape[1] > 1 else y[:, 0]
def ecos(x, atraso, volta=0.4, vezes=3, escurece=3000):
    L = [(x, 1.0, 0)]; e = x
    for k in range(1, vezes + 1): e = baixa(e, escurece); L.append((e, volta ** k, atraso * k))
    return soma(*L)

# ---------------------------------------------------------------- gravações livres e instrumentos
@lru_cache(400)
def _abre(nome):
    onde, arq = nome.split(":"); c = {"kit": f"{KIT}/{arq}.flac", "sp": f"{SONICPI}/{arq}.flac", "real": f"{GRAVACOES}/{arq}"}[onde]; x, s = sf.read(c)
    if s != SR: g = np.gcd(s, SR); x = signal.resample_poly(x, SR // g, s // g, axis=0)
    return x / (np.abs(x).max() + 1e-9)
def grav(nome, semis=0.0, est=False, ini=0.0, d=None):
    """gravação: grav("sp:perc_impact1", -3) ou grav("kit:impacts/impact-heavy-hard")"""
    x = _abre(nome); x = x if est or x.ndim == 1 else x.mean(1); x = tom(x, semis) if semis else x.copy(); x = x[N(ini) if ini else 0:]
    return dura(x, d) if d else x
def no_ataque(x, lim=0.2, folga=0.002):
    """corta o silêncio (ou o embalo) antes da batida"""
    m = np.abs(mono(x)); i = int(np.argmax(m > m.max() * lim)); return x[max(0, i - N(folga)):]
def toca(notas, instr=0, banco=0, d=None, est=False, tambor=False, cauda=1.5, curvas=()):
    """instrumento da fonte livre: notas = [(começo, nota MIDI, duração, força 0-127), ...]; curvas = [(tempo, controle, valor)]"""
    import mido
    ch = 9 if tambor else 0; ev = []
    for t, n, dur, v in notas: ev += [(t, 1, mido.Message("note_on", channel=ch, note=int(n), velocity=int(np.clip(v, 1, 127)))), (t + dur, 0, mido.Message("note_off", channel=ch, note=int(n)))]
    for t, c, v in curvas: ev.append((t, -1, mido.Message("pitchwheel", channel=ch, pitch=int(v)) if c == "tom" else mido.Message("control_change", channel=ch, control=c, value=int(v))))
    ev.sort(key=lambda e: (e[0], e[1])); m = mido.MidiFile(ticks_per_beat=1000); tr = mido.MidiTrack(); m.tracks.append(tr); tr.append(mido.MetaMessage("set_tempo", tempo=1000000))
    tr += [mido.Message("control_change", channel=ch, control=0, value=0 if tambor else banco), mido.Message("program_change", channel=ch, program=instr)]; a = 0
    for t, _, msg in ev: k = int(round(t * 1000)); msg.time = k - a; a = k; tr.append(msg)
    tr.append(mido.MetaMessage("end_of_track", time=int(cauda * 1000)))
    os.makedirs(CACHE, exist_ok=True); h = hashlib.md5((repr(notas) + repr((instr, banco, tambor, cauda, curvas, FONTE, 2))).encode()).hexdigest(); w = f"{CACHE}/{h}.wav"
    if not os.path.exists(w):
        mid = f"{CACHE}/{h}_{os.getpid()}"; m.save(mid + ".mid")
        subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.7", "-r", str(SR), "-o", "synth.dynamic-sample-loading=1", "-o", "synth.midi-bank-select=gs", "-O", "s24", "-T", "wav", "-F", mid + ".wav", FONTE, mid + ".mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.replace(mid + ".wav", w); os.remove(mid + ".mid")
    x, _ = sf.read(w); x = x if est else x.mean(1)
    return dura(x, d, .05) if d else x

# ---------------------------------------------------------------- volume e gravação em disco
def volume(x, jan=0.4):
    """volume percebido (dB): graves e agudos pesados como o ouvido pesa, na janela mais forte"""
    x = mono(x); n = next_fast_len(len(x), real=True); f = rfftfreq(n, 1 / SR); k = irfft(rfft(x, n) * np.clip(f / 100, 0, 1) ** 2 * (1 + .6 * (f > 1500)), n)[:len(x)]
    w = max(1, min(N(jan), len(k))); c = np.concatenate([[0.0], np.cumsum(k ** 2)]); return 10 * np.log10(max(((c[w:] - c[:-w]) / w).max(), 1e-12))
def limita(x, teto=0.89, ms=2.0, solta=60.0):
    m = np.abs(x).max(1) if x.ndim > 1 else np.abs(x); g = np.minimum(1, teto / np.maximum(m, 1e-9)); w = N(ms / 1000)
    if g.min() >= 1: return x
    g = signal.minimum_filter1d(g, 2 * w + 1) if hasattr(signal, "minimum_filter1d") else _minimo(g, 2 * w + 1); a = np.exp(-1 / N(solta / 1000)); y = np.empty(len(g)); v = 1.0
    for i in range(0, len(g), 16):     # solta devagar, prende na hora
        b = g[i:i + 16].min(); v = min(b, 1 - (1 - v) * a ** 16); y[i:i + 16] = v
    y = np.convolve(np.pad(y, w, mode="edge"), np.ones(2 * w + 1) / (2 * w + 1), "valid"); return np.clip(x * (y[:, None] if x.ndim > 1 else y), -teto, teto)
def _minimo(g, w):
    from scipy.ndimage import minimum_filter1d
    return minimum_filter1d(g, w)
def apara(x, piso=-58.0, ini=True):
    m = np.abs(mono(x)); k = np.where(m > m.max() * db(piso))[0]
    return x if len(k) == 0 else x[(max(0, k[0] - 20) if ini else 0):min(len(x), k[-1] + N(.02))]
def finaliza(x, alvo, teto=0.89, jan=0.4, laco=False):
    """acerta o volume; laco = dá a volta: não corta o silêncio nem mexe nas pontas"""
    x = alta(x - x.mean(0), 28) if not laco else x - x.mean(0); x = x if laco else apara(x)
    for _ in range(3): x = limita(x * db(alvo - volume(x, jan)), teto)
    return x if laco else bordas(x, 0.0008, 0.012)
def grava(nome, x, alvo, ogg=False, q=0.5, teto=0.89, laco=False):
    a = SAIDA + nome + (".ogg" if ogg else ".wav"); os.makedirs(os.path.dirname(a), exist_ok=True); x = finaliza(x, alvo, teto, laco=laco)
    if ogg:
        with sf.SoundFile(a, "w", SR, x.shape[1] if x.ndim > 1 else 1, format="OGG", subtype="VORBIS", compression_level=1 - q) as f:
            for i in range(0, len(x), 65536): f.write(x[i:i + 65536])
    else: sf.write(a, x, SR, subtype="PCM_16")
    return len(x) / SR, volume(x), np.abs(x).max()

# ---------------------------------------------------------------- catálogo
CATALOGO = {}
def som(nome, alvo, **op):
    """@som("golpes/defesa", -15) marca a função que faz o som; ela recebe um gerador de acaso fixo por nome"""
    def marca(f): CATALOGO[nome] = (f, alvo, op); return f
    return marca
def junta(nome, alvo, f, **op): CATALOGO[nome] = (f, alvo, op)
