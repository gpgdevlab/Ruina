"""musica/: as músicas. Um tema só, de 8 compassos, volta em todas (ré, sobe uma sexta, cai): cada mundo canta do jeito dele e o
chefe canta torto. O título apresenta, a história conta baixinho, o final deixa em maior.
Por baixo da orquestra toca uma banda de metal: na luta a música já começa em cima, porque um round é curto.
  Peca = orquestra: guarda as pistas em batidas, mistura, põe a sala e dobra a cauda no começo (o laço não tem emenda)."""
import re
from functools import lru_cache
from icones import *
from base import _ir

# ---------------------------------------------------------------- escrita
CLASSE = {"C": 0, "C#": 1, "Db": 1, "D": 2, "Eb": 3, "D#": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "Ab": 8, "G#": 8, "A": 9, "Bb": 10, "B": 11}
TIPO = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "M7": (0, 4, 7, 11), "dim": (0, 3, 6), "sus": (0, 5, 7), "5": (0, 7, 12), "m6": (0, 3, 7, 9), "2": (0, 2, 7), "+": (0, 4, 8)}
def midi(s): m = re.match(r"([A-G][b#]?)(-?\d)", s); return CLASSE[m[1]] + 12 * (int(m[2]) + 1)
def mel(s, t=0.0, v=92, oit=0):
    """"D4:1 Bb4:1.5! -:1 D4+A4:2" -> notas em batidas; "!" acentua, "," suaviza, "-" é pausa, "|" só separa compasso"""
    L = []
    for p in s.replace("|", " ").split():
        n, d = p.split(":"); a = 14 if "!" in d else (-16 if "," in d else 0); d = float(d.strip("!,"))
        if n != "-": L += [(t, midi(k) + 12 * oit, d, v + a) for k in n.split("+")]
        t += d
    return L
def desloca(L, t=0.0, semis=0, estica_=1.0, v=0): return [(b * estica_ + t, n + semis, d * estica_, x + v) for b, n, d, x in L]
def cifra(s, t=0.0):
    """"Dm:4 Gm/Bb:4" -> [(batida, raiz, baixo, intervalos, duração)]"""
    L = []
    for p in s.replace("|", " ").split(): n, d = p.split(":"); a, _, b = n.partition("/"); m = re.match(r"([A-G][b#]?)(.*)", a); L.append((t, CLASSE[m[1]], CLASSE[b] if b else CLASSE[m[1]], TIPO[m[2]], float(d))); t += float(d)
    return L
def graus(raiz, tipo, base): r0 = base + (raiz - base) % 12; q = [r0 + i for i in tipo[:3]]; return [q[0], q[1], q[2], q[0] + 12, r0 + 14, q[1] + 12, q[2] + 12, q[0] + 24]      # 0 raiz, 1 terça, 2 quinta, 3 oitava, 4 nona, 5 e 6 em cima, 7 duas oitavas
def deitado(C, centro=62, vozes=4, v=78, liga=1.02):
    """acordes longos; cada voz anda o mínimo até o próximo"""
    ant = None; L = []
    for t, r, b, tp, d in C:
        pc = [(r + i) % 12 for i in tp]; cand = [n for n in range(centro - 9, centro + 11) if n % 12 in pc]
        if ant is None: s = sorted(sorted(cand, key=lambda n: abs(n - centro))[:vozes])
        else:
            s = []
            for a in ant: k = min([n for n in cand if n not in s] or cand, key=lambda n: abs(n - a)); s.append(k)
            falta = [p for p in pc[:3] if p not in [n % 12 for n in s]]
            if falta and len(s) > 2: i = max(range(len(s)), key=lambda i: [n % 12 for n in s].count(s[i] % 12)); s[i] = min([n for n in cand if n % 12 == falta[0]], key=lambda n: abs(n - s[i]))
            s = sorted(s)
        L += [(t, n, d * liga, v) for n in s]; ant = s
    return L
def corre(C, fig, passo, base=62, v=78, d=None, forte=4):
    """arpejo sem parar: fig = graus separados por espaço"""
    F = [int(i) if i != "." else None for i in fig.split()]; L = []
    for t, r, b, tp, dur in C:
        g = graus(r, tp, base); n = int(round(dur / passo))
        for i in range(n):
            k = F[int(round((t + i * passo) / passo)) % len(F)]
            if k is not None: L.append((t + i * passo, g[k], d or passo * .95, v + (9 if i % forte == 0 else 0)))
    return L
def riff(C, pad, base=38, v=96, passo=.25, d=None, baixo=True):
    """linha em graus do acorde, um caractere por passo ("0.00.10."). Nota longa para quando o acorde muda e recomeça nele"""
    L = []
    for t, r, b, tp, dur in C:
        g = graus(b if baixo else r, tp if b == r else (0, 7, 12), base)
        for i in range(int(round(dur / passo))):
            c = pad[int(round((t + i * passo) / passo)) % len(pad)]; c = "0" if i == 0 and c == "." and d and d >= 1 else c
            if c != ".": L.append((t + i * passo, g[int(c)], min(d or passo * .9, dur - i * passo), v + (10 if i % 4 == 0 else 0)))
    return L
def dobre(C, batidas, nota_=50, d=5, v=100):
    """sino: a mesma nota sempre que ela cabe no acorde; se não cabe, a raiz dele"""
    L = []
    for b in batidas: _, r, _, tp, _ = [c for c in C if c[0] <= b][-1]; L.append((b, nota_ if nota_ % 12 in [(r + i) % 12 for i in tp[:3]] else nota_ - 6 + (r - nota_ + 6) % 12, d, v))
    return L
def passos(pad, de, ate, passo=.25, v=96, nota_=60):
    """bateria: X forte, x normal, o fantasma"""
    L = []; pad = pad.replace("|", ""); i = 0; t = de
    while t < ate - 1e-6: c = pad[i % len(pad)]; L += [(t, nota_, passo, {"X": v + 18, "x": v, "o": v - 34}[c])] if c != "." else []; i += 1; t = de + i * passo
    return L

# ---------------------------------------------------------------- a orquestra
class Peca:
    def __init__(s, nome, bpm, compassos, q=4, sala_=(2.3, .45), cauda=4.0): s.b = 60.0 / bpm; s.q = q; s.L = compassos * q * s.b; s.r = rng(nome); s.seco = np.zeros((N(s.L + cauda), 2)); s.molhado = np.zeros_like(s.seco); s.sala = sala_
    def poe(s, x, v, eco, pan=0.0, t=0.0):
        """x já no volume certo; pan de -1 a 1; eco = quanto vai para a sala"""
        if x.ndim == 1: x = np.stack([x, x], 1)
        i = N(t) if t > 0 else 0; x = x[:max(0, len(s.seco) - i)]; g = db(v) * np.array([min(1, 1 - pan), min(1, 1 + pan)]); s.seco[i:i + len(x)] += x * g; s.molhado[i:i + len(x)] += x * g * eco
    def inst(s, L, instr, v, pan=0.0, eco=.25, banco=0, oit=0, grave=None, agudo=None, humano=.007, cresce=None, tambor=False, curto=None, largura=1.0):
        """L em batidas. v = volume da pista em dB (todas são igualadas antes); cresce = [(batida, 0..127)] de expressão"""
        if not L: return
        M = [(max(0.0, t * s.b + float(s.r.normal(0, humano))), n + 12 * oit, min(curto, d * s.b) if curto else max(.04, d * s.b), int(np.clip(x + s.r.normal(0, 4), 8, 127))) for t, n, d, x in L]
        x = toca(M, instr, banco, est=True, tambor=tambor, cauda=3.0, curvas=[(t * s.b, 11, k) for t, k in cresce] if cresce else ())
        if grave: x = alta(x, grave)
        if agudo: x = baixa(x, agudo)
        if largura != 1: m = x.mean(1, keepdims=True); x = m + (x - m) * largura
        s.poe(x / db(volume(x) + 1e-9), v - 0.0, eco, pan)
    def rampa(s, L, de, ate, a=40, b=115): return [(de + (ate - de) * i / 24, a + (b - a) * i / 24) for i in range(25)]
    def bate(s, nota_, pad, de, ate, v, kit=48, pan=0.0, eco=.25, passo=.25, forca=92): s.inst(passos(pad, de * s.q, ate * s.q, passo, forca, nota_), kit, v, pan, eco, tambor=True, humano=.004)
    def amostra(s, x, pad, de, ate, v, pan=0.0, eco=.2, passo=.25, varia=.02):
        """bateria com gravação (x = som, ou lista de sons sorteados)"""
        X = x if isinstance(x, list) else [x]; X = [tom(k / db(volume(k)), j) for k in X for j in (np.linspace(-1, 1, 4) * varia * 14 if varia else (0,))]; y = np.zeros_like(s.seco[:, 0])
        for t, _, _, f in passos(pad, de * s.q, ate * s.q, passo, 96):
            k = X[int(s.r.integers(len(X)))]; i = int(max(0, t * s.b + s.r.normal(0, .003)) * SR); m = min(len(k), len(y) - i); y[i:i + m] += k[:m] * (max(20, f) / 114) ** 1.7
        s.poe(y, v, eco, pan)
    def solta(s, x, batida, v, pan=0.0, eco=.2): k = mono(x); s.poe(k / db(volume(k)), v, eco, pan, max(0, batida * s.b))
    def sobe(s, batida, v, dur=2.0, semis=0):
        """aquele "vuuuum" que chega junto com a virada"""
        x = norma(grav("kit:risers-and-fallers/riser-2s-soft", semis)); k = int(np.argmax(np.abs(x))); x = bordas(x[max(0, k - N(dur)):k], dur * .4, .01); s.solta(x, batida - len(x) / SR / s.b, v, 0, .3)
    def mixa(s, laco=True, quente=1.25):
        ir = _ir(s.sala[0], s.sala[1], .022, 11, True); m = np.stack([signal.fftconvolve(alta(s.molhado[:, c], 170), ir[:, c])[:len(s.seco)] for c in range(2)], 1); k = np.sqrt((s.molhado ** 2).sum() / max((m ** 2).sum(), 1e-12)); y = s.seco + m * k
        if laco: n = N(s.L); r = y[n:]; y = y[:n].copy(); y[:len(r)] += r
        y = y / np.abs(y).max(); y = alta(y, 28) if not laco else y; e = np.sqrt(np.maximum(1e-9, _media((y ** 2).mean(1), .18))); g = np.minimum(1, (np.maximum(e, 1e-4) / np.percentile(e, 70)) ** -.28); y = y * g[:, None]      # segura os picos: a luta toca por cima
        y = y / np.abs(y).max(); return np.tanh(y * quente) / np.tanh(quente)
def _media(x, d): n = N(d); c = np.cumsum(np.concatenate([np.zeros(1), np.concatenate([x[-n // 2:], x, x[:n - n // 2]])])); return (c[n:] - c[:-n])[:len(x)] / n
def musica(nome, alvo=-15.5):
    def m(f): junta("musica/" + nome, alvo, f, ogg=True, q=.42, teto=.84, laco=not nome.startswith("fim_")); return f
    return m

# ---------------------------------------------------------------- o tema da Ruína (e como cada lugar entorta ele)
TEMA = "D4:1 Bb4:1.5 A4:.5 F4:1 | G4:1 E4:1 D4:2 | D4:1 C5:1.5 Bb4:.5 G4:1 | A4:4 | F4:1 D5:1.5 C5:.5 A4:1 | Bb4:1 G4:1 F4:2 | E4:1 Bb4:1.5 A4:.5 G4:1 | F4:1 E4:1 D4:2"
C_TEMA = "Dm:4 C:2 Dm:2 Gm:4 F:4 Bb:4 Gm:4 A7:4 Dm:4"
TEMA_ABRE = "D4:1 Bb4:1.5 A4:.5 F4:1 | G4:1 E4:1 D4:2 | D4:1 C5:1.5 Bb4:.5 G4:1 | A4:4 | F4:1 D5:1.5 C5:.5 A4:1 | Bb4:1 D5:1 F5:2 | E5:1.5 D5:.5 C5:1 Bb4:1 | A4:4"
C_ABRE = "Dm:4 C:2 Dm:2 Gm:4 F:4 Bb:4 Gm:4 C:4 A7:4"
def nn(*L): return "  ".join(L)
# peças de bateria
def tambor(s=0.0, d=.9): return bordas(norma(no_ataque(grav("kit:cinematic-hits/cinematic-drum-big", s, d=d))), .0005, .25)
def caixa(s=0.0): return norma(soma((no_ataque(grav("sp:drum_snare_hard", s - 2)), 1), (no_ataque(grav("sp:drum_tom_mid_hard", s)), .4)))
def bumbo(s=0.0): return norma(soma((no_ataque(grav("sp:drum_heavy_kick", s)), 1), (baque(rng("bumbo"), 95, 40, .22, .3), .6)))
def lasca(f=2349): return norma(modos(.25, [(f, 1, .2), (f * 2.71, .4, .1), (f * 4.9, .15, .05)], rng("l"), .004))
def ferro(f=420): return metal(rng("ferro%d" % f), f, .5, .9)
def pancada(s=-1.0, d=2.2): return norma(grav("kit:cinematic-hits/cinematic-slam-big", s, d=d))

# ---------------------------------------------------------------- a banda (guitarra, baixo e bateria por baixo da orquestra)
def _hz(n): return 440 * 2 ** ((n - 69) / 12)
@lru_cache(900)
def _tange(n, d, abafa, mao, vib=0.0):
    x = corda(d + .05, _hz(n) * (1 + (mao - .5) * .0016), rng("g%d%d%d" % (n, abafa, mao)), .35 if abafa else .75, .28 if abafa else 3.5, .18)
    if vib: i = T(d) * SR; x = np.interp(i + vib * SR / 1000 * np.clip((T(d) - .16) / .2, 0, 1) * (1 + np.sin(2 * np.pi * 5.6 * T(d))), np.arange(len(x)), x)      # o dedo treme a nota longa
    return bordas(x[:N(d)], .0005, .012)
def amplifica(x, g):
    """pedal, válvula e caixa de som; as notas entram juntas na distorção, e é isso que dá o peso do acorde"""
    x = pico(alta(x, 110), 750, .7, 7); x = x / (np.percentile(np.abs(x), 99.5) + 1e-9); x = np.tanh(x * g + .12) - np.tanh(.12); x = np.tanh(alta(x, 60) * 2.2)
    x = pico(pico(pico(x, 120, 1.1, 3), 420, .9, -5), 2600, 1.1, 5); return baixa(alta(x, 85), 4700, 4)
def guitarra(m, L, v, g=9, abre=.75, eco=.08, vib=0.0, maos=(0, 1)):
    """duas tomadas, uma de cada lado. Força abaixo de 90 = corda abafada com a mão"""
    if not L: return
    for k in maos:
        y = np.zeros(len(m.seco))
        for t, n, d, f in L: i = int(max(0, t * m.b + m.r.normal(0, .004)) * SR); c = _tange(n, round(float(np.clip(d * m.b, .05, .16 if f < 90 else 4)), 3), f < 90, k, vib); e = min(len(c), len(y) - i); y[i:i + e] += c[:e] * (f / 110)
        y = amplifica(y, g); m.poe(y / db(volume(y)), v, eco, (-abre, abre)[k])
def solo(m, L, v, oit=0, pan=.15): guitarra(m, desloca(L, 0, 12 * oit, 1, 10), v, 6, 0, .28, .35, (0,)) if not pan else guitarra(m, desloca(L, 0, 12 * oit, 1, 10), v, 6, pan, .28, .35)
def quinta(L, oit=-1): return [(t, n + 12 * oit + z, d, 112) for t, n, d, v in L for z in (0, 7, 12)]
def peso(C, pad, passo=.25, base=38):
    """base de guitarra em quintas: X = acorde solto até a próxima batida, x = abafada, . = segue"""
    L = []
    for t, r, b, tp, dur in C:
        n = int(round(dur / passo)); c = [pad[int(round((t + i * passo) / passo)) % len(pad)] for i in range(n)]; R = base + (b - base) % 12; R -= 12 if R > base + 7 else 0
        for i in range(n):
            if c[i] == "x": L.append((t + i * passo, R, passo * .8, 80))
            if c[i] == "X" or (i == 0 and c[i] == "."): j = next((j for j in range(i + 1, n) if c[j] != "."), n); L += [(t + i * passo, R + z, (j - i) * passo * .96, 110) for z in (0, 7, 12)]
    return L
@lru_cache(60)
def _peca(n, s=0.0, d=None): return norma(no_ataque(grav("sp:" + n, s, d=d)))
def bateria(m, bum, cai_, pra, de, ate, k=0, conduz="drum_cymbal_closed", passo=.25, eco=.18):
    m.amostra(soma((_peca("drum_heavy_kick"), 1), (_peca("bd_haus"), .6)), bum, de, ate, -8 + k, 0, .03, passo); m.amostra(soma((_peca("drum_snare_hard"), 1), (_peca("sn_dolf"), .5)), cai_, de, ate, -8.5 + k, 0, eco, passo); m.amostra(_peca(conduz, 0, .5), pra, de, ate, -19 + k, .35, .08, passo)
def pratos(m, B, v=-12.5):
    for i, b in enumerate(B): m.solta(_peca(("drum_cymbal_hard", "drum_splash_hard")[i % 2], 0, 2.6), b, v, (-.4, .4)[i % 2], .2)
def virada(m, *B, passo=.25, v=-9):
    """os tambores descem e avisam que vem outra parte"""
    for b in B:
        for i, k in enumerate((0, 0, 1, 1, 1, 2, 2, 2)): m.solta(_peca("drum_tom_%s_hard" % ("hi", "mid", "lo")[k]), b + i * passo, v, (-.5, 0, .5)[k], .15)
def banda_(m, laco=True, grave=6, medio=4, quente=1.8):
    """mistura final da banda: tira o excesso de grave e abre os médios, onde moram a melodia e a guitarra"""
    y = m.mixa(laco, quente); n = N(1.0); x = np.concatenate([y[-n:], y]) if laco else y; x = x - baixa(x, 105) * (1 - db(-grave)); x = pico(pico(x, 1500, .5, medio), 300, .8, -1.5); x = x[n:] if laco else x
    return np.tanh(x / np.abs(x).max() * 1.5)
def trechos(C, q): return lambda a, b: [c for c in C if a * q <= c[0] < b * q]

# ================================================================ LUTA: já começa em cima, sem introdução (um round é curto)
@musica("ruina")
def _(r):   # A Ruína: a banda inteira e o tema em trompas; no meio o peso cai pela metade da velocidade e volta
    m = Peca("ruina", 164, 48, sala_=(1.2, .35)); q = 4
    A = "Dm:4 Dm:2 F:1 C:1 Dm:4 Bb:2 C:2 Dm:4 Dm:2 F:1 C:1 Gm:4 A7:4"; PONTE = "Bb:4 C:4 Dm:4 F:4 Bb:4 C:4 Gm:4 A7:4"; de = trechos(cifra(nn(A, C_TEMA, C_ABRE, PONTE, C_TEMA, C_ABRE)), q)
    G = mel("D5:.5! D5:.5 F5:.5 D5:.5 A5:1! G5:.5 F5:.5 | E5:.5 F5:.5 E5:.5 C5:.5 D5:2! | D5:.5! D5:.5 F5:.5 D5:.5 Bb5:1! A5:.5 G5:.5 | F5:1 E5:1 C5:1 E5:1 | D5:.5! D5:.5 F5:.5 D5:.5 A5:1! G5:.5 F5:.5 | E5:.5 F5:.5 E5:.5 C5:.5 D5:2! | G5:.5 F5:.5 D5:.5 Bb4:.5 G5:1! Bb5:1! | A5:1.5! G5:.5 E5:1 C#5:1", 0, 112)
    guitarra(m, peso(de(0, 8), "X.xxxxX.xxxxX.X."), -7.5); guitarra(m, peso(de(8, 16) + de(32, 40), "X..xx.xxX..xx.xx"), -8.5); guitarra(m, peso(de(16, 24) + de(40, 48), "X.......X.....X."), -8); guitarra(m, peso(de(24, 32), "X...........x.xx"), -7.5)
    m.inst(riff(de(0, 24) + de(32, 48), "0.0000000.000000", 26, 112), 34, -9.5, 0, .02, curto=.14, agudo=2500); m.inst(riff(de(24, 32), "0...........0.00", 26, 112, d=1.6), 34, -9.5, 0, .02, agudo=2500)
    m.inst(G, 48, -10.5, 0, .18, curto=.3); m.inst(G, 61, -11, 0, .18, curto=.3)
    m.inst(mel(TEMA, 32, 118), 60, -8, -.1, .22); m.inst(mel(TEMA, 32, 112), 48, -10, .2, .22, oit=1); m.inst(mel(TEMA_ABRE, 64, 122), 61, -8, 0, .22); m.inst(mel(TEMA_ABRE, 64, 116), 48, -9, 0, .22, oit=1)
    solo(m, mel("D5:3 F5:1 | E5:2 C5:2 | D5:1.5 C5:.5 A4:2 | A4:4 | D5:3 F5:1 | G5:2 E5:2 | D5:1.5 C5:.5 Bb4:1 G4:1 | A4:2 C#5:2", 96, 104), -8.5); m.inst(deitado(de(24, 32), 57, 4, 96), 52, -11, 0, .4); m.inst(dobre(de(24, 32), (96, 112), 50, 3, 100), 14, -15, .3, .5)
    m.inst(mel(TEMA, 128, 120), 60, -8.5, -.1, .22); m.inst(mel(TEMA, 128, 114), 57, -10, .2, .22, oit=-1); solo(m, mel(TEMA, 128, 104), -11, 1); m.inst(mel(TEMA_ABRE, 160, 122), 61, -8, 0, .22); m.inst(mel(TEMA_ABRE, 160, 118), 56, -10, .3, .22, oit=1); solo(m, mel(TEMA_ABRE, 160, 104), -10.5, 1)
    m.inst(deitado(de(16, 24) + de(40, 48), 60, 4, 108), 52, -12, 0, .35); m.inst(corre(de(8, 24) + de(32, 48), "0 2 3 2 5 2 3 2", .25, 74, 84), 48, -15, .3, .15, curto=.11)
    bateria(m, "X..xX.x.X..xX.xx", "....X.......X...", "X.x.X.x.X.x.X.x.", 0, 8); bateria(m, "XxxxXxxxXxxxXxxx", "....X.......X..o", "X.x.X.x.X.x.X.x.", 8, 16); bateria(m, "XxxxXxxxXxxxXxxx", "..X...X...X...X.", "X...X...X...X...", 16, 24, 0, "drum_cymbal_open")
    bateria(m, "X.....x.....x.xx", "........X.......", "X...X...X...X...", 24, 32, 0, "drum_cymbal_open"); bateria(m, "XxxxXxxxXxxxXxxx", "....X.......X..o", "X.x.X.x.X.x.X.x.", 32, 40); bateria(m, "XxxxXxxxXxxxXxxx", "..X...X...X...X.", "X...X...X...X...", 40, 48, 0, "drum_cymbal_open")
    m.amostra(tambor(), "X.......X.....x.", 24, 32, -10); pratos(m, (0, 16, 32, 48, 64, 72, 80, 88, 96, 112, 128, 144, 160, 168, 176, 184)); virada(m, 30, 62, 94, 126, 158, 190)
    for b in (0, 32, 64, 96, 128, 160): m.solta(pancada(), b, -11)
    return banda_(m)

@musica("karvan")
def _(r):   # Karvan: a frota em marcha. A guitarra dobra os metais pesados, ferro batendo e caixa de quartel
    m = Peca("karvan", 146, 44, sala_=(1.3, .3)); q = 4
    A = "Dm:4 Dm:4 Dm:4 Ab:2 Gm:2"; P = "Dm:4 Dm:4 Eb:4 Eb:4"; de = trechos(cifra(nn(A, A, C_TEMA, C_ABRE, P, A, A, C_TEMA)), q)
    R = "D3:.75 D3:.25 D3:.5 F3:.5 D3:.5 D3:.5 Ab3:.5 G3:.5 | D3:.75 D3:.25 D3:.5 F3:.5 G3:.5 F3:.5 Eb3:1 | D3:.75 D3:.25 D3:.5 F3:.5 D3:.5 D3:.5 C4:.5 Bb3:.5 | Ab3:1.5 Ab3:.5 G3:1.5 F3:.5"; RR = mel(nn(R, R), 0, 110) + mel(nn(R, R), 112, 110)
    guitarra(m, quinta(RR), -7); m.inst(RR, 57, -10.5, -.2, .2); m.inst(RR, 58, -12, .1, .2, oit=-1); m.inst(RR, 61, -12.5, .2, .2)
    guitarra(m, peso(de(8, 16) + de(36, 44), "XxxxX.xxXxxxX.X."), -8); guitarra(m, peso(de(16, 24), "X.xxX.xxX.xxX.xx"), -8); guitarra(m, peso(de(24, 28), "X.......X.....xx"), -7)
    m.inst(riff(de(0, 44), "0.000.000.000.00", 26, 112), 34, -9.5, 0, .02, curto=.15, agudo=2500); m.inst(riff(de(0, 44), "0.0.0.0.0.0.0.0.", 38, 96, d=.2), 38, -14, 0, .05, agudo=1500)
    m.inst(mel(TEMA, 32, 118), 60, -8.5, -.1, .25); m.inst(mel(TEMA, 32, 112), 57, -10, .2, .25, oit=-1); m.inst(mel(TEMA_ABRE, 64, 118), 61, -8.5, 0, .25); solo(m, mel(TEMA_ABRE, 64, 104), -10.5, 1)
    F = " | ".join("-:2 %s:.333 %s:.333 %s:.334 %s:1" % (a, a, a, b) for a, b in (("A4", "D5"), ("G4", "E5"), ("G4", "D5"), ("A4", "C5"), ("F4", "D5"), ("G4", "D5"), ("A4", "E5"), ("A4", "D5"))); m.inst(mel(F, 32, 104), 56, -14, .35, .35); m.inst(mel(F, 144, 104), 56, -14, .35, .35)
    m.inst(mel("D3+A3:3 -:1 | D3+A3:1 D3+A3:3 | Eb3+Bb3:3 -:1 | Eb3+Bb3:4", 96, 112), 57, -10, 0, .4); m.inst(deitado(de(24, 28), 50, 4, 96), 52, -12, 0, .4)
    m.inst(mel(TEMA, 144, 122), 61, -8, 0, .25); m.inst(mel(TEMA, 144, 114), 56, -10, .25, .25, oit=1); solo(m, mel(TEMA, 144, 104), -11, 1)
    bateria(m, "X.xxX.x.X.xxX.xx", "....X.......X...", "X.x.X.x.X.x.X.x.", 0, 8); bateria(m, "XxxxX.xxXxxxX.xx", "....X.......X..o", "X.x.X.x.X.x.X.x.", 8, 24); bateria(m, "X.......X.....xx", "........X.......", "X...X...X...X...", 24, 28, 0, "drum_cymbal_open"); bateria(m, "X.xxX.xxX.xxX.xx", "....X.......X...", "X.x.X.x.X.x.X.x.", 28, 36); bateria(m, "XxxxXxxxXxxxXxxx", "....X..x....X.xx", "X...X...X...X...", 36, 44, 0, "drum_cymbal_open")
    m.amostra(caixa(3), "X.xxx.xxx.xxxoxo", 0, 24, -15, .25, .12); m.amostra(caixa(3), "X.xxX.xxX.xxXxxx", 28, 44, -14.5, .25, .12); m.amostra(ferro(392), "............X...", 0, 44, -15.5, -.45, .3); m.amostra(ferro(523), "......x.......x.", 0, 44, -19, .5, .3); m.amostra(trava(rng("tr"), 260), "....x.......x...", 0, 44, -17, .3, .2)
    m.solta(servo(rng("s"), 1.6, 90, 420, .7), 96, -16, -.4, .4); m.solta(servo(rng("s2"), 1.6, 420, 90, .3), 104, -16, .4, .4); pratos(m, (0, 16, 32, 48, 64, 80, 96, 104, 112, 128, 144, 152, 160, 168)); virada(m, 30, 62, 94, 110, 142, 174)
    for b in (0, 32, 64, 96, 112, 144): m.solta(pancada(-2), b, -10.5)
    return banda_(m)

@musica("selvara")
def _(r):   # Selvara: 12/8 galopando. Marimba, kalimba e flauta de bambu por cima da guitarra; o si natural clareia o tema
    m = Peca("selvara", 420, 36, 12, sala_=(1.4, .45)); q = 12
    T_ = "D4:3 B4:5 A4:1 F4:3 | G4:3 E4:3 D4:6 | D4:3 C5:5 B4:1 G4:3 | A4:12 | F4:3 D5:5 C5:1 A4:3 | B4:3 G4:3 F4:6 | E4:3 C5:5 B4:1 G4:3 | A4:3 F4:2 E4:1 D4:6"; CT = "Dm:12 G:6 Dm:6 G:12 Am:12 F:12 G:6 F:6 C:12 Dm:12"; A = "Dm:12 Dm:12 G:12 Dm:12"; de = trechos(cifra(nn(A, CT, A, "F:12 G:12 Am:12 Dm:12 F:12 G:12 C:12 Am:12", CT, A)), q)
    G = "D5:2! A4:1 D5:2 F5:1 E5:2! D5:1 C5:2 A4:1 | D5:2! A4:1 D5:2 F5:1 A5:6! | B4:2! D5:1 G5:2 F5:1 D5:2! B4:1 G4:2 B4:1 | D5:2! F5:1 E5:2 C5:1 D5:6!"
    guitarra(m, peso(de(0, 4) + de(12, 16), "XxxXxxXxxXxx", 1), -8); guitarra(m, peso(de(4, 12), "X.xxxxX.xxxx", 1), -8.5); guitarra(m, peso(de(16, 24), "X.....X..X..", 1), -8.5); guitarra(m, peso(de(24, 36), "XxxxxxXxxxxx", 1), -8)
    m.inst(corre(de(0, 36), "0 2 3 5 3 2 4 2 3 5 3 2", 1, 62, 104, forte=3), 12, -9.5, -.35, .15); m.inst(corre(de(2, 36), ". . 3 . . 5 . . 4 . . 2", 1, 62, 96), 108, -13, .4, .2); m.inst(riff(de(0, 36), "0.00.00.00.0", 26, 110, 1), 34, -9.5, 0, .02, curto=.15, agudo=2500)
    for b in (0, 144): m.inst(mel(G, b, 112), 75, -9, .1, .3); m.inst(mel(G, b, 108), 48, -11.5, -.2, .2, curto=.3)
    m.inst(mel(T_, 48, 116), 75, -8, .1, .3); m.inst(mel(T_, 48, 112), 48, -9.5, -.15, .25); m.inst(mel(T_, 48, 106), 60, -11.5, .2, .25)
    X = "A4:6 C5:3 F5:3 | E5:6 D5:3 B4:3 | C5:9 B4:3 | A4:12 | A4:6 C5:3 F5:3 | G5:6 F5:3 D5:3 | E5:6 G5:3 E5:3 | C5:3 B4:3 A4:6"; solo(m, mel(X, 192, 104), -9); m.inst(mel(X, 192, 100), 73, -11, -.1, .35, oit=1); m.inst(deitado(de(16, 24), 60, 4, 96), 52, -12.5, 0, .4)
    m.inst(mel(T_, 288, 120), 75, -8.5, .15, .3); m.inst(mel(T_, 288, 116), 48, -9, -.15, .25, oit=1); m.inst(mel(T_, 288, 114), 61, -10, .2, .25); solo(m, mel(T_, 288, 104), -11.5, 1); m.inst(deitado(de(24, 36), 62, 4, 100), 52, -13, 0, .4); m.inst(mel(G, 384, 112), 75, -9, .1, .3); m.inst(mel(G, 384, 108), 48, -11, -.2, .2, curto=.3)
    bateria(m, "X..x.xX..x.x", "...X.....X..", "x.xx.xx.xx.x", 0, 16, passo=1); bateria(m, "X....xX..x..", "......X.....", "x..x..x..x..", 16, 24, 0, "drum_cymbal_open", 1); bateria(m, "XxxXxxXxxXxx", "...X.....X.x", "x..x..x..x..", 24, 36, 0, "drum_cymbal_open", 1)
    m.bate(64, "X.....x..x..", 0, 36, -13, 0, -.3, .12, 1, 104); m.bate(63, "...x.x....xx", 0, 36, -14.5, 0, .3, .12, 1, 104); m.bate(70, "x.ox.ox.ox.o", 0, 36, -21, 0, -.5, .1, 1); m.amostra(tambor(0), "X.....x..x..", 0, 36, -10, passo=1); m.amostra(tambor(5, .5), "...x....x..x", 0, 36, -13.5, .3, passo=1)
    pratos(m, range(0, 432, 48)); virada(m, 40, 136, 184, 280, 376, 424, passo=1)
    for b in (0, 48, 144, 192, 288, 384): m.solta(pancada(0), b, -12)
    return banda_(m)

@musica("nocthera")
def _(r):   # Nocthera: valsa gótica em metal. Cravo, órgão, coro e violino
    m = Peca("nocthera", 212, 72, 3, sala_=(1.9, .35)); q = 3
    T_ = "D4:1 Bb4:1.5 A4:.5 | F4:3 | G4:1 E4:1 D4:1 | D4:3 | D4:1 C5:1.5 Bb4:.5 | G4:3 | A4:3 | A4:3 | F4:1 D5:1.5 C5:.5 | A4:3 | Bb4:1 G4:1 F4:1 | F4:3 | E4:1 Bb4:1.5 A4:.5 | G4:1 F4:1 E4:1 | D4:3 | D4:3"
    CT = "Dm:3 Dm:3 Gm:3 Dm:3 Gm:3 Eb:3 Dm/A:3 Dm:3 Bb:3 F:3 Gm:3 Bb:3 A7:3 A7:3 Dm:3 Dm:3"; A = "Dm:3 Dm:3 Bb:3 Bb:3 Gm:3 Eb:3 A7:3 A7:3"; C = cifra(nn(A, CT, CT, A, CT, A)); de = trechos(C, q)
    guitarra(m, peso(de(0, 8) + de(40, 48), "X.xxxx", .5), -8); guitarra(m, peso(de(8, 24), "X.xxX.xxxxxx", .5), -8.5); guitarra(m, peso(de(24, 40), "X.....X...X.", .5), -8.5); guitarra(m, peso(de(48, 72), "XxxxxxXxxxX.", .5), -8)
    m.inst(corre(de(0, 24) + de(40, 72), "0 2 3 5 3 2", .5, 62, 108, forte=6), 6, -10, .3, .2); m.inst(corre(de(24, 40), "3 2 1 0 1 2", .5, 74, 100, forte=6), 6, -12, .3, .25); m.inst(riff(de(0, 72), "000000", 26, 110, .5), 34, -9.5, 0, .02, curto=.13, agudo=2500)
    m.inst(mel(T_, 24, 114), 40, -9, -.15, .25); m.inst(mel(T_, 24, 114), 48, -9.5, .1, .25, oit=1); m.inst(mel(T_, 24, 104), 42, -12, .2, .25, oit=-1); m.inst(deitado(de(8, 24), 57, 4, 100), 52, -12.5, 0, .4)
    m.inst(mel(T_, 72, 116), 19, -9.5, 0, .3); m.inst(mel(T_, 72, 116), 60, -9.5, -.2, .25); m.inst(deitado(de(24, 40), 57, 4, 108), 52, -11.5, 0, .4)
    X = mel("D5:1 A4:1 F4:1 | E4:1 F4:1 A4:1 | D5:1 Bb4:1 F4:1 | E4:1 D4:2 | Bb4:1 G4:1 D4:1 | Eb4:1 G4:1 Bb4:1 | A4:1 G4:1 E4:1 | C#5:3", 120, 108); solo(m, X, -9, 0); m.inst(X, 10, -11, .1, .45, oit=1); m.solta(sussurro(rng("su"), 2.2), 123, -17, -.5, .4); m.solta(sussurro(rng("su2"), 2.2), 132, -17, .5, .4)
    m.inst(mel(T_, 144, 120), 61, -9, .2, .25); m.inst(mel(T_, 144, 116), 48, -9, -.1, .25, oit=1); m.inst(mel(T_, 144, 112), 19, -11.5, 0, .3); solo(m, mel(T_, 144, 104), -11, 1); m.inst(mel("D5:3 | F5:3 | D5:2 Bb4:1 | D5:3 | Bb4:3 | G4:3 | A4:3 | C#5:3", 192, 116), 52, -9.5, 0, .4); m.inst(corre(de(64, 72), "3 2 3 4 5 4", .5, 74, 104), 40, -12, .3, .25)
    m.inst(dobre(C, range(0, 216, 12), 50, 5, 104), 14, -14.5, -.3, .5); m.inst(deitado(de(48, 72), 50, 4, 100), 19, -14.5, 0, .4)
    bateria(m, "X..xx.", "...X..", "x.x.x.", 0, 8, passo=.5); bateria(m, "XxxxxxXxxxxx", "......X.....", "x.x.x.x.x.x.", 8, 24, passo=.5); bateria(m, "X.....X..xx.", "......X.....", "x.x.x.x.x.x.", 24, 40, 0, "drum_cymbal_open", .5); bateria(m, "X..xx.", "...X..", "x.x.x.", 40, 48, passo=.5); bateria(m, "XxxxxxXxxxxx", "..X..X..X..X", "x...x...x...", 48, 72, 0, "drum_cymbal_open", .5)
    m.amostra(tambor(-1), "X...x.X.....", 0, 72, -11, passo=.5); pratos(m, range(0, 216, 12)); virada(m, 20, 68, 116, 140, 188, 212, passo=.5)
    for b in (0, 24, 72, 120, 144, 192): m.solta(pancada(-3), b, -11.5)
    return banda_(m)

@musica("aureon")
def _(r):   # Aureon: metal luminoso. Harpa correndo, trompetes, coro e o tema clareando em maior
    m = Peca("aureon", 172, 48, sala_=(1.8, .5)); q = 4
    T_ = "D4:1 Bb4:1.5 A4:.5 F4:1 | G4:1 E4:1 D4:2 | D4:1 C5:1.5 Bb4:.5 G4:1 | A4:4 | F4:1 D5:1.5 C5:.5 A4:1 | Bb4:1 D5:1 E5:2 | E5:1 F5:1.5 E5:.5 C#5:1 | D5:4"; CT = "Bb:4 C:4 Gm:4 F:4 Bb:4 Gm:2 C:2 A7:4 D:4"; A = "D:4 C:4 Gm/Bb:4 F:4"; P = "Bb:4 F/A:4 Gm:4 Dm:4 Bb:4 F/A:4 Gm:4 A7:4"; C = cifra(nn(A, A, CT, P, A, A, CT, CT)); de = trechos(C, q)
    F = "D5:.5! D5:.25 D5:.25 F#5:.5 A5:.5 D6:1! A5:1 | G5:.5 E5:.5 C5:.5 E5:.5 G5:2! | D5:.5! D5:.25 D5:.25 G5:.5 A5:.5 Bb5:1! G5:1 | A5:1.5! G5:.5 F5:1 C5:1"
    guitarra(m, peso(de(0, 8) + de(24, 32), "X.xxX.xxX.xxX.xx"), -8.5); guitarra(m, peso(de(8, 16), "Xxxxxxxxxxxxxxxx"), -9); guitarra(m, peso(de(16, 24), "X.......X......."), -8.5); guitarra(m, peso(de(32, 48), "X.......X...X..."), -8.5)
    m.inst(corre(C, "0 2 3 5 6 5 3 2", .25, 62, 106), 46, -11, -.35, .25); m.inst(corre(de(0, 48), "3 5 6 5", .5, 74, 92), 9, -19, .45, .4); m.inst(riff(de(0, 48), "0.00.000.00.0000", 26, 110), 34, -10, 0, .02, curto=.13, agudo=2500)
    for b in (0, 96): m.inst(mel(nn(F, F), b, 114), 56, -9, .2, .25); m.inst(mel(nn(F, F), b, 110), 48, -10.5, -.2, .2, curto=.35)
    m.inst(mel(T_, 32, 118), 60, -8, 0, .28); m.inst(mel(T_, 32, 112), 48, -10, .1, .25, oit=1)
    X = "F5:3 D5:1 | C5:4 | D5:1.5 C5:.5 Bb4:2 | A4:4 | F5:3 G5:1 | A5:2 F5:2 | G5:1 F5:1 D5:1 Bb4:1 | A4:2 C#5:2"; solo(m, mel(X, 64, 104), -9); m.inst(mel(X, 64, 100), 73, -12, .1, .4, oit=1); m.inst(deitado(de(16, 24), 62, 4, 100), 53, -12, 0, .5)
    m.inst(mel(nn(T_, T_), 128, 120), 61, -8.5, -.2, .28); m.inst(mel(nn(T_, T_), 128, 116), 56, -10, .25, .28, oit=1); m.inst(mel(nn(T_, T_), 128, 112), 48, -9.5, .1, .28, oit=1); solo(m, mel(T_, 160, 104), -10.5, 1); m.inst(deitado(de(8, 16) + de(32, 48), 62, 4, 106), 52, -11.5, 0, .45)
    bateria(m, "X..xX.x.X..xX.x.", "....X.......X...", "X.x.X.x.X.x.X.x.", 0, 8, -.5); bateria(m, "XxxxXxxxXxxxXxxx", "..X...X...X...X.", "X...X...X...X...", 8, 16, -.5); bateria(m, "X.....x.X.......", "....X.......X...", "X...X...X...X...", 16, 24, -.5, "drum_cymbal_open"); bateria(m, "X..xX.x.X..xX.x.", "....X.......X...", "X.x.X.x.X.x.X.x.", 24, 32, -.5); bateria(m, "XxxxXxxxXxxxXxxx", "..X...X...X...X.", "X...X...X...X...", 32, 48, -.5, "drum_cymbal_open")
    m.inst(passos("X.....x.X...x.x.", 0, 192, v=100, nota_=38), 47, -13, 0, .3); m.inst(dobre(C, range(0, 192, 32), 62, 4, 96), 14, -16, .3, .5); pratos(m, range(0, 192, 16)); virada(m, 30, 62, 94, 126, 158, 190)
    for b in range(0, 192, 32): m.solta(pancada(0), b, -12)
    return banda_(m)

@musica("chefe", -15)
def _(r):   # O Rei Sem Coroa: órgão, coro martelado e o tema torto na velocidade máxima; no meio, a caixinha de cristal lembra quem ele foi
    m = Peca("chefe", 182, 64, sala_=(1.7, .35)); q = 4
    T_ = "D4:1 Bb4:1.5 A4:.5 F4:1 | G4:1 Eb4:1 D4:2 | D4:1 C5:1.5 Bb4:.5 G4:1 | A4:2 F#4:1 Eb4:1 | F4:1 D5:1.5 C5:.5 Ab4:1 | Bb4:1 G4:1 Eb4:2 | E4:1 Bb4:1.5 A4:.5 G4:1 | F4:1 C#4:1 D4:2"; CT = "Dm:4 Eb:2 Dm:2 Gm:4 D7:4 Bb:4 Eb:4 A7:4 Dm:4"; A = "Dm:4 Dm:4 Eb:4 Dm:4 Dm:4 Bb:4 Eb:4 A7:4"; CL = "Dm:8 Eb:4 Dm:4 Gm:8 D7:8 Bb:8 Eb:8 A7:8 Dm:8"; C = cifra(nn(A, CT, CT, "Dm:4 Dm:4 Eb:4 Dm:4 D7:4 Gm:4 Eb:4 A7:4", CL, A, CT)); de = trechos(C, q)
    guitarra(m, peso(de(0, 8) + de(48, 56), "XxxXxxXxxxXxxXxx"), -7.5); guitarra(m, peso(de(8, 24) + de(56, 64), "X.xxxxxxX.xxxxxx"), -8.5); guitarra(m, peso(de(24, 32), "X..............."), -11, 5); guitarra(m, peso(de(32, 48), "X...xx.xX...xxxx"), -8)
    m.inst(corre(de(0, 8) + de(48, 56), "3 2 1 2 3 4 5 4 3 2 1 2 0 1 2 1", .25, 62, 112), 19, -9, 0, .25); m.inst(corre(de(32, 48), "3 2 3 4 5 4 3 2", .25, 62, 104), 19, -13, .2, .25); m.inst(riff(de(0, 24) + de(32, 64), "0000000000000000", 26, 112), 34, -9.5, 0, .02, curto=.12, agudo=2500)
    S = [(t + i * .5, n, .3, v - (0 if i % 3 == 0 else 14)) for t, n, d, v in deitado(de(8, 24) + de(32, 64), 62, 4, 116, 1) for i in range(round(d * 2)) if round(t * 2 + i) % 8 in (0, 1, 3, 4, 6)]; m.inst(S, 52, -10.5, 0, .3, curto=.22)
    m.inst(mel(nn(T_, T_), 32, 118), 60, -8.5, -.2, .25); m.inst(mel(nn(T_, T_), 32, 112), 57, -10, .2, .25, oit=-1); m.inst(mel(T_, 64, 116), 48, -9.5, 0, .25, oit=1); solo(m, mel(T_, 64, 104), -10.5, 1)
    X = "D5:2 Bb5:2 | A5:3 F5:1 | G5:2 Eb5:2 | D5:4 | D5:2 C6:2 | Bb5:3 G5:1 | Eb5:2 G5:1 Bb5:1 | A5:4"; m.inst(mel(X, 96, 96), 10, -8, .15, .45); m.inst(mel(X, 96, 84), 98, -13, -.2, .45); m.inst(deitado(de(24, 32), 50, 4, 92), 52, -12, 0, .45)
    for i in range(16): m.solta(soma((baque(rng("co%d" % i), 60, 34, .3, .5, 1.4), 1), (baque(rng("cp%d" % i), 52, 30, .34, .5, 1.4), .7, .22)), 96 + i * 2, -10, 0, .08)      # o coração do cristal
    m.inst(desloca(mel(T_, 0, 118), 128, -12, 2), 57, -9, 0, .25); m.inst(desloca(mel(T_, 0, 116), 128, 0, 2), 61, -9, -.2, .25); m.inst(desloca(mel(T_, 0, 112), 128, 12, 2), 52, -10.5, .1, .35); m.inst(corre(de(32, 48), "0 2 3 5 3 2", .25, 62, 104), 48, -13, .3, .2, curto=.11)
    m.inst(mel("D5:4 | A4:4 | Bb4:4 | A4:4 | D5:4 | F5:4 | G5:4 | C#5:4", 192, 114), 61, -9.5, 0, .25); m.inst(mel(T_, 224, 120), 61, -8.5, 0, .25); m.inst(mel(T_, 224, 116), 19, -11, 0, .25, oit=1); solo(m, mel(T_, 224, 104), -10.5, 1); m.inst(dobre(C, (0, 32, 64, 96, 128, 160, 192, 224), 50, 6, 112), 14, -13.5, -.3, .5)
    bateria(m, "XxxXxxXxxxXxxXxx", "....X.......X...", "X...X...X...X...", 0, 8, .5); bateria(m, "XxxxXxxxXxxxXxxx", "..X...X...X...X.", "X...X...X...X...", 8, 24, .5); bateria(m, "XxxxXxxxXxxxXxxx", "........X......o", "X...X...X...X...", 32, 48, .5, "drum_cymbal_open"); bateria(m, "XxxXxxXxxxXxxXxx", "....X.......X...", "X...X...X...X...", 48, 56, .5); bateria(m, "XxxxXxxxXxxxXxxx", "X.X.X.X.X.X.X.X.", "X...X...X...X...", 56, 64, .5, "drum_cymbal_open")
    m.amostra(tambor(-2), "X.....x.X..x..x.", 0, 24, -10); m.amostra(tambor(-2), "X..xX..xX..xX.xx", 32, 64, -10); m.amostra(caixa(), "............o.oo|o.o.o.o.oooooooo", 28, 32, -11, 0, .12); m.sobe(128, -10); pratos(m, [b for b in range(0, 256, 16) if not 96 < b < 128]); virada(m, 30, 62, 94, 158, 190, 222, 254)
    for b in range(0, 256, 32): m.solta(pancada(-3), b, -10.5)
    return banda_(m)

# ================================================================ TELAS
@musica("titulo", -16)
def _(r):   # o tema como ele é, com a banda atrás: metade da velocidade da luta, peso de abertura
    m = Peca("titulo", 118, 32, sala_=(1.9, .45)); q = 4
    I = "Dm:4 Bb:4 F:4 C:4"; F = "Bb:4 C:4 Dm:4 F:4 Bb:4 C:4 Gm:4 A7:4"; C = cifra(nn(I, C_TEMA, C_ABRE, F, I)); de = trechos(C, q)
    guitarra(m, peso(de(0, 4) + de(28, 32), "X.....xxX.xxX.X."), -8); guitarra(m, peso(de(4, 12), "X..xx.x.X..xx.x."), -9.5); guitarra(m, peso(de(12, 20), "X.......X.....xx"), -8.5); guitarra(m, peso(de(20, 28), "X..............."), -9.5)
    m.inst(corre(C, "0 2 3 4 5 4 3 2", .25, 62, 96), 46, -12.5, -.3, .35); m.inst(corre(de(0, 32), "0 0 3 0 0 3 0 2", .25, 50, 96), 48, -12.5, .25, .2, curto=.15); m.inst(riff(de(0, 32), "0..00.0.0..00.0.", 26, 108, d=.4), 34, -10, 0, .02, agudo=2500)
    G = "D5:1.5! F5:.5 A5:2 | G5:1 F5:1 D5:2 | C5:1.5! F5:.5 A5:2 | G5:1 E5:1 C5:1 E5:1"; m.inst(mel(G, 0, 112), 61, -9.5, 0, .3); m.inst(mel(G, 0, 108), 48, -10.5, 0, .3); m.inst(mel(G, 112, 112), 61, -9.5, 0, .3); m.inst(mel(G, 112, 108), 48, -10.5, 0, .3)
    m.inst(mel(TEMA, 16, 114), 42, -8, .05, .35); m.inst(mel(TEMA, 16, 110), 60, -9.5, -.1, .35); m.inst(mel(TEMA_ABRE, 48, 118), 61, -8, -.1, .35); m.inst(mel(TEMA_ABRE, 48, 112), 48, -9.5, .15, .35, oit=1); m.inst(deitado(de(0, 4) + de(12, 32), 62, 4, 98), 52, -12, 0, .45)
    solo(m, mel("D5:3 F5:1 | E5:2 C5:2 | D5:1.5 C5:.5 A4:2 | A4:4 | D5:3 F5:1 | G5:2 E5:2 | D5:1.5 C5:.5 Bb4:1 G4:1 | A4:2 C#5:2", 80, 104), -9)
    bateria(m, "X.....x.X..x....", "....X.......X...", "X.x.X.x.X.x.X.x.", 0, 12, -1); bateria(m, "X..x..x.X..x.xx.", "....X.......X..o", "X...X...X...X...", 12, 20, -1, "drum_cymbal_open"); bateria(m, "X.....x.X.......", "....X.......X...", "X...X...X...X...", 20, 28, -1.5, "drum_cymbal_open"); bateria(m, "X..x..x.X..x.xx.", "....X.......X..o", "X...X...X...X...", 28, 32, -1, "drum_cymbal_open")
    m.amostra(tambor(-1), "X.....x.X.......", 0, 32, -10.5); m.inst(dobre(C, (0, 16, 48, 80, 112), 50, 6, 96), 14, -15, .3, .6); pratos(m, (0, 16, 32, 48, 64, 80, 96, 112), -13.5); virada(m, 14, 46, 78, 110, 126)
    for b in (0, 48, 112): m.solta(pancada(-1), b, -12)
    return banda_(m, quente=1.5)

@musica("selecao", -16.5)
def _(r):   # escolher lutador e mundo: guitarra abafada andando, cordas beliscadas, cristal e pedaços do tema. Prepara para a luta
    m = Peca("selecao", 136, 32, sala_=(1.4, .4)); q = 4
    A = "Dm:4 Dm:4 Bb:4 C:4 Dm:4 F:4 Gm:4 A7:4"; de = trechos(cifra(nn(A, C_TEMA, A, C_ABRE)), q)
    guitarra(m, peso(de(0, 8), "x.xx.xx.x.xx.xX."), -9.5); guitarra(m, peso(de(8, 16), "X.xx.xx.X.xx.xx."), -9.5); guitarra(m, peso(de(16, 24), "x.xx.xx.x.xx.xX."), -9.5); guitarra(m, peso(de(24, 32), "X..xx.X.X..xx.X."), -9)
    m.inst(corre(de(0, 32), "0 2 3 2 5 3 2 3", .25, 50, 104), 45, -10.5, -.25, .2); m.inst(corre(de(4, 32), "3 . . 5 . . 4 .", .25, 74, 90), 8, -16.5, .45, .4); m.inst(riff(de(0, 32), "0.00.00.0.00.02.", 26, 108), 34, -9, 0, .02, curto=.18, agudo=2800)
    m.inst(mel(TEMA, 32, 106), 71, -9.5, .1, .3); m.inst(mel(TEMA, 32, 104), 48, -11, -.2, .25, curto=.4); m.inst(mel("D5:.5 Bb5:1 A5:.5 -:2 | -:4 | F5:.5 D6:1 C6:.5 -:2 | -:4 | D5:.5 Bb5:1 A5:.5 -:2 | -:4 | D5:.5 C6:1 Bb5:.5 -:2 | A5:4", 64, 100), 8, -12, .2, .5); m.inst(mel(TEMA_ABRE, 96, 112), 60, -9, -.15, .3); solo(m, mel(TEMA_ABRE, 96, 100), -12, 1); m.inst(deitado(de(8, 16) + de(24, 32), 60, 4, 92), 52, -14, 0, .4)
    bateria(m, "X.....x.X..x....", "....X.......X...", "x.xxx.xxx.xxx.xx", 0, 8, -1); bateria(m, "X..x..x.X..x..x.", "....X..o....X..o", "x.xxx.xxx.xxx.xx", 8, 24, -1); bateria(m, "X..x..x.X..x.xx.", "....X..o....X.oo", "X...X...X...X...", 24, 32, -1, "drum_cymbal_open")
    m.amostra(encaixe(), "..x....x..x.....", 0, 32, -17, -.2, .25); m.amostra(tambor(5, .5), "....x..o....x.oo", 8, 32, -14, .2); pratos(m, (0, 32, 64, 96, 112), -14.5); virada(m, 30, 62, 94, 126, v=-10)
    return banda_(m, quente=1.5)
def encaixe(): r = rng("encaixe"); return norma(soma((madeira(r, 420), .6), (pedra(r, .2, .3, .2), .5)))

@musica("historia", -18)
def _(r):   # contada com urgência: piano e cordas correndo, tambor de longe e violino. A guitarra fica abafada, atrás, para o texto ser lido em paz
    m = Peca("historia", 112, 32, sala_=(2.0, .4)); q = 4
    I = "Dm:4 Gm:4 Bb:4 A7:4"; C = cifra(nn(I, I, C_TEMA, "Bb:4 F/A:4 Gm:4 Dm:4 Eb:4 Bb:4 A7:4 A7:4", C_ABRE)); de = trechos(C, q)
    m.inst(corre(C, "0 2 3 5 4 3 2 3", .25, 50, 88), 0, -9.5, -.1, .3); m.inst(corre(C, "0 0 3 0 0 3 0 2", .25, 50, 92), 48, -10, .25, .2, curto=.14); m.inst(riff(C, "0.....0.0.......", 38, 96, d=1.2), 43, -11, .1, .2); m.inst(mel(TEMA, 32, 104), 40, -9, .2, .4); m.inst(mel("F5:3 D5:1 | C5:3 A4:1 | Bb4:1.5 A4:.5 G4:2 | A4:4 | G4:3 Bb4:1 | D5:3 F5:1 | E5:2 C#5:2 | A4:4", 64, 100), 69, -10.5, -.2, .45)
    m.inst(mel(TEMA_ABRE, 96, 108), 48, -9, 0, .35, oit=1); m.inst(mel(TEMA_ABRE, 96, 104), 60, -10, -.2, .35); m.inst(deitado(de(16, 32), 60, 4, 88), 52, -13.5, 0, .5); guitarra(m, peso(de(8, 24), "x.xx.xx.x.xx.xx."), -13, 7); guitarra(m, peso(de(24, 32), "X..xx.x.X..xx.x."), -12, 7)
    m.amostra(tambor(-1), "X.....x.X..x....", 0, 32, -9, 0, .25); m.amostra(tambor(5, .5), "....x..o....x.oo", 2, 32, -12, .3, .25); m.amostra(caixa(), "....x..o....x.oo", 8, 32, -13, -.1, .25); m.amostra(_peca("drum_cymbal_closed", 0, .3), "x.o.x.o.x.o.x.oo", 4, 32, -21, .4, .1); m.inst(dobre(C, (0, 32, 64, 96), 50, 6, 84), 14, -17, -.4, .6); pratos(m, (32, 64, 96), -17)
    return banda_(m, quente=1.2, grave=4, medio=2)

@musica("final", -17)
def _(r):   # o fim de cada um: o mesmo tema, que agora pousa em ré maior
    m = Peca("final", 76, 24, sala_=(2.9, .5)); q = 4
    T = "D4:1 Bb4:1.5 A4:.5 F4:1 | G4:1 E4:1 D4:2 | D4:1 C5:1.5 Bb4:.5 G4:1 | A4:4 | F4:1 D5:1.5 C5:.5 A4:1 | Bb4:1 D5:1 E5:2 | E5:1 F5:1.5 E5:.5 C#5:1 | D5:4"; CT = "Bb:4 C:4 Gm:4 F:4 Bb:4 Gm:2 C:2 A7:4 D:4"; C = cifra(nn("D2:4 G:4 D2:4 A:4", CT, CT, "G:4 A:4 D:4 D:4")); de = lambda a, b: [c for c in C if a * q <= c[0] < b * q]
    m.inst(corre(C, "0 2 3 5 6 5 3 2", .5, 50, 70), 46, -10.5, -.3, .45); m.inst(corre(de(0, 12), "3 5 4 2", 1, 62, 64), 0, -13, .2, .4); m.inst(deitado(C, 57, 4, 72), 49, -12.5, .1, .5); m.inst(mel(T, 16, 86), 73, -9.5, .1, .55); m.inst(mel(T, 48, 98), 48, -8.5, .1, .5, oit=1); m.inst(mel(T, 48, 96), 60, -10, -.2, .5); m.inst(deitado(de(12, 24), 62, 4, 78), 52, -12.5, 0, .6)
    m.inst(mel("B4:2 D5:2 | E5:2 C#5:2 | D5:4 | -:4", 80, 82), 73, -12, .1, .6); m.inst(riff(de(4, 24), "0.......0.......", 38, 84, d=2), 43, -12.5, 0, .3); m.inst(dobre(C, (0, 48, 88), 62, 5, 80), 14, -17, .3, .7); m.amostra(tambor(-1), "X...............|x.......x.......", 12, 20, -13); m.bate(59, "X...............|" + "." * 112, 12, 24, -19, eco=.5); m.inst(corre(de(0, 24), "5 . 4 . 3 . 2 .", .5, 74, 60), 8, -19, .45, .6)
    return m.mixa(quente=1.0)

@musica("fim_vitoria", -13.5)
def _(r):   # quem venceu: a cabeça do tema em metais, e o cristal assina
    m = Peca("fim_vitoria", 116, 3, sala_=(2.6, .5), cauda=2.6); C = cifra("Dm:2 Bb:1 C:1 D:6")
    M = "D4:.75 D4:.25 Bb4:.75 A4:.25 | F4:.5 G4:.5 E4:1 | D5:5"; m.inst(mel(M, 0, 116), 60, -8, -.2, .4); m.inst(mel(M, 0, 114), 56, -10, .25, .4); m.inst(mel(M, 0, 110), 57, -10, .1, .4, oit=-1); m.inst(mel("D3:2 | Bb2:1 C3:1 | D3:6", 0, 112), 58, -11, 0, .35); m.inst(deitado(C, 62, 5, 104), 52, -10.5, 0, .5); m.inst(deitado(C, 57, 4, 100), 48, -11, 0, .4)
    m.inst(corre(cifra("D:6", 4), "0 2 3 5 6 7", .167, 62, 96)[:12], 46, -14, -.3, .5); m.inst([(4, 74, 3, 104), (4, 78, 3, 98), (4, 81, 3, 98)], 14, -15, .3, .6); m.inst(passos("X.X.X.XXX.......", 0, 4, v=100, nota_=38) + [(4, 38, 2, 124)], 47, -10, 0, .35); m.bate(59, "X...............", 1, 2, -13, eco=.4); m.solta(pancada(0), 4, -11); m.solta(brilho(rng("fv"), (0, 4, 7, 12, 16), .07, 74, 98, 1.8), 4.3, -19, .3, .5)
    y = m.mixa(False, 1.15); return bordas(y, .001, 1.4)

@musica("fim_derrota", -16)
def _(r):   # acabou: o tema cai e não levanta
    m = Peca("fim_derrota", 66, 2, sala_=(3.2, .35), cauda=3.5); M = "D4:.75 Bb4:.75 A4:.5 F4:1 E4:1 | D4:4"
    m.inst(mel(M, 0, 92), 42, -8, .1, .55); m.inst(mel(M, 0, 84), 60, -12, -.2, .6); m.inst(deitado(cifra("Dm:3 A7:1 Dm:4"), 55, 4, 78), 49, -12, 0, .5); m.inst(deitado(cifra("Dm:3 A7:1 Dm:4"), 60, 4, 70), 52, -14, 0, .6); m.inst([(0, 38, 4, 90), (4, 38, 4, 96)], 43, -12, 0, .3); m.inst([(4, 50, 4, 96)], 14, -14, -.2, .7)
    return bordas(m.mixa(False, 1.0), .001, 1.6)
