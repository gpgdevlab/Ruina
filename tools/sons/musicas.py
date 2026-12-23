"""musica/: as músicas. Um tema só, de 8 compassos, volta em todas (ré, sobe uma sexta, cai): cada mundo canta do jeito dele e o
chefe canta torto. O título apresenta, a história conta baixinho, o final deixa em maior.
  Peca = orquestra: guarda as pistas em batidas, mistura, põe a sala e dobra a cauda no começo (o laço não tem emenda)."""
import re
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

# ================================================================ LUTA
@musica("ruina")
def _(r):   # A Ruína: cordas que galopam, cristal por cima, trompa e coro cantando o tema inteiro
    m = Peca("ruina", 132, 48); q = 4
    A = "Dm:4 Dm:4 Bb:4 C:4 Dm:4 Dm:4 Gm:4 A7:4"; PONTE = "Bb:4 C:4 Dm:4 F:4 Bb:4 C:4 Gm:4 A7:4"
    C = cifra(nn(A, C_TEMA, C_ABRE, PONTE, C_TEMA, C_ABRE)); de = lambda a, b: [c for c in C if a * q <= c[0] < b * q]
    m.inst(riff(de(0, 24) + de(32, 48), "0.00.00.0.00.0.0"), 48, -9, -.15, .2, curto=.16); m.inst(riff(de(0, 24) + de(32, 48), "0.00.00.0.00.0.0"), 45, -12, .1, .2); m.inst(riff(de(24, 32), "0.....0.0......."), 43, -11, 0, .2)
    m.inst(riff(de(4, 24) + de(32, 48), "0.......0.....0.", 26, 100, d=.9), 43, -11, 0, .15)
    m.inst(corre(de(0, 32), "0 2 4 2 5 2 4 2", .25, 74, 74), 8, -17.5, .4, .45); m.inst(corre(de(16, 48), "3 2 0 2 5 2 4 2", .25, 62, 70), 46, -16, -.45, .4)
    m.inst(deitado(de(4, 48), 62, 4, 80), 52, -13.5, 0, .5); m.inst(deitado(de(8, 48), 57, 4, 78), 49, -15, .2, .4)
    m.inst(mel(TEMA, 32, 100), 60, -8, -.2, .4); m.inst(mel(TEMA_ABRE, 64, 100), 48, -8.5, .2, .4, oit=1); m.inst(mel(TEMA_ABRE, 64, 92), 48, -12, .2, .4)
    m.inst(mel("A3:4 | G3:2 A3:2 | Bb3:4 | C4:4 | D4:4 | D4:2 Bb3:2 | C4:4 | C#4:4", 64, 92), 42, -12, -.35, .35)
    m.inst(mel("D5:3 F5:1 | E5:2 C5:2 | D5:1.5 C5:.5 A4:2 | A4:4 | D5:3 F5:1 | G5:2 E5:2 | D5:1.5 C5:.5 Bb4:1 G4:1 | A4:2 C#5:2", 96, 88), 68, -10, .15, .5)
    m.inst(mel(nn(TEMA, TEMA_ABRE), 128, 108), 60, -8, -.25, .4); m.inst(mel(nn(TEMA, TEMA_ABRE), 128, 104), 57, -10.5, .3, .35, oit=-1); m.inst(mel(nn(TEMA, TEMA_ABRE), 128, 96), 48, -10, .1, .4, oit=1)
    m.inst(dobre(C, (0, 32, 64, 96, 112, 128, 160), 50, 3, 96), 14, -15, .3, .6)
    m.amostra(tambor(), "X.....x.X...x...", 0, 24, -9); m.amostra(tambor(5, .5), "....x..x....x.xx", 4, 24, -13, .3); m.amostra(tambor(), "X...............", 24, 31, -11); m.amostra(tambor(), "X..x..x.X..x..x.", 32, 48, -8); m.amostra(tambor(5, .5), "....X..x....X.xx", 32, 48, -12, .3)
    m.amostra(caixa(), "....X.......X...", 16, 24, -13); m.amostra(caixa(), "....X..o.o..X..o", 32, 48, -11.5); m.amostra(lasca(), "..x...x...x...x.", 8, 48, -24, -.5, .4); m.bate(82, "x.o.x.o.x.o.x.o.", 8, 24, -24); m.bate(82, "x.oox.oox.oox.oo", 32, 48, -23)
    m.bate(59, "X...............|" + "." * 112, 8, 48, -14, eco=.4); m.sobe(32, -16); m.sobe(128, -13)
    for b in (0, 32, 128): m.solta(pancada(), b, -12)
    return m.mixa()

HIJAZ = "D4:1 Bb4:1.5 A4:.5 F#4:1 | G4:1 Eb4:1 D4:2 | D4:1 C5:1.5 Bb4:.5 G4:1 | A4:4 | F#4:1 D5:1.5 C5:.5 A4:1 | Bb4:1 G4:1 F#4:2 | Eb4:1 Bb4:1.5 A4:.5 G4:1 | F#4:1 Eb4:1 D4:2"
@musica("ossara")
def _(r):   # Ossara: tambor de mão no passo do deserto, cítara e charamela na escala que "dança cobra", coro grave por baixo
    m = Peca("ossara", 114, 40, sala_=(1.7, .4)); q = 4
    V = "D5:4 D5:4 D5:4 Eb:2 D5:2"; C_H = "D:4 Eb:2 D:2 Gm:4 D:4 D7:4 Gm:2 D:2 Cm:4 D:1 Eb:1 D:2"; C = cifra(nn(V, V, C_H, "Gm:4 D:4 Cm:4 D:4 Gm:4 D:4 Eb:4 D:4", C_H, C_H)); de = lambda a, b: [c for c in C if a * q <= c[0] < b * q]
    R = "D4:.5 Eb4:.25 F#4:.25 G4:.5 F#4:.5 Eb4:.5 D4:.5 C4:.5 D4:.5 | D4:.5 Eb4:.25 F#4:.25 G4:.5 A4:.5 Bb4:.5 A4:.25 G4:.25 F#4:1 | D5:.5 C5:.25 Bb4:.25 A4:.5 G4:.5 F#4:.5 G4:.5 A4:1 | Bb4:.5 A4:.25 G4:.25 F#4:.5 Eb4:.5 D4:2"
    dhum = [no_ataque(grav("sp:tabla_ghe1", -4)), no_ataque(grav("sp:tabla_ghe4", -4))]; tek = [no_ataque(grav("sp:tabla_na", 0)), no_ataque(grav("sp:tabla_te1", 0)), no_ataque(grav("sp:tabla_ke1", 1))]
    m.amostra(dhum, "X.......x.......", 0, 24, -9, 0, .15); m.amostra(tek, "..x...x.....x.oo", 0, 24, -13, .25, .2); m.amostra(dhum, "X.....x.x.......", 24, 40, -8, 0, .15); m.amostra(tek, "..x.o.x.o.oox.xo", 24, 40, -12, .25, .2)
    m.amostra(tambor(-1), "X.......x.......", 4, 16, -11); m.amostra(tambor(-1), "X.....x.X...x...", 24, 40, -8.5); m.amostra(tambor(4, .5), "....x.......x.xx", 24, 40, -13, -.3); m.bate(54, "x.oxx.oxx.oxx.ox", 4, 16, -22, pan=-.3); m.bate(54, "x.oxX.oxx.oxX.ox", 24, 40, -20, pan=-.3); m.bate(39, "....x.......x...", 24, 40, -21, 0, .3)
    m.inst([(b, n, 8, 80) for b in range(0, 160, 8) for n in (38, 45)], 48, -17, 0, .3, agudo=1400); m.inst([(b, 38, 7.6, 90) for b in range(0, 160, 8)], 52, -18, 0, .5)
    m.inst(mel(nn(R, R), 0, 96), 104, -10.5, -.3, .3); m.inst(mel(R, 16, 88), 106, -14, .35, .3); m.inst(corre(de(24, 40), "0 2 3 2 5 3 2 3", .25, 50, 88), 104, -13.5, -.35, .3)
    m.inst(mel(HIJAZ, 32, 104), 111, -10.5, .15, .4); m.inst(mel(HIJAZ, 32, 84), 45, -13, -.2, .3, oit=-1)
    m.inst(mel("-:1 D5:2 C5:.5 Bb4:.5 | A4:1.5 Bb4:.5 A4:.5 G4:.5 F#4:1 | -:1 Eb5:1.5 D5:.5 C5:.5 Bb4:.5 | A4:4 | -:1 D5:1 F#5:1 G5:1 | A5:2 G5:.5 F#5:.5 Eb5:1 | D5:1 C5:.5 Bb4:.5 A4:1 G4:1 | F#4:4", 64, 92), 77, -10.5, .1, .55)
    m.inst(mel(nn(HIJAZ, HIJAZ), 96, 108), 111, -10.5, .15, .35); m.inst(mel(nn(HIJAZ, HIJAZ), 96, 100), 48, -8.5, 0, .35); m.inst(mel(nn(HIJAZ, HIJAZ), 96, 92), 48, -12, .1, .35, oit=1)
    m.inst(deitado(de(16, 40), 57, 4, 80), 52, -14, 0, .5); m.inst(riff(de(8, 16) + de(24, 40), "0.....0.0...0...", 38, 100, d=.45), 43, -11, 0, .15)
    m.amostra(guizo(rng("g"), .5), "............x...", 0, 40, -25, .6); m.bate(59, "X...............|" + "." * 112, 8, 40, -15, eco=.4); m.sobe(96, -14)
    for b in (32, 96): m.solta(pancada(-2), b, -12)
    return m.mixa()

@musica("karvan")
def _(r):   # Karvan: a frota. Marcha de caixa, metais pesados, ferro batendo e um grave de motor
    m = Peca("karvan", 126, 44, sala_=(2.0, .35)); q = 4
    A = "Dm:4 Dm:4 Dm:4 Ab:2 Gm:2"; LENTO = "Dm:8 C:4 Dm:4 Gm:8 F:8 Bb:8 Gm:8 A7:8 Dm:8"; P = "Dm:4 Dm:4 Eb:4 Eb:4"; C = cifra(nn(A, A, LENTO, P, A, A, C_TEMA)); de = lambda a, b: [c for c in C if a * q <= c[0] < b * q]
    R = "D3:.75 D3:.25 D3:.5 F3:.5 D3:.5 D3:.5 Ab3:.5 G3:.5 | D3:.75 D3:.25 D3:.5 F3:.5 G3:.5 F3:.5 Eb3:1 | D3:.75 D3:.25 D3:.5 F3:.5 D3:.5 D3:.5 C4:.5 Bb3:.5 | Ab3:1.5 Ab3:.5 G3:1.5 F3:.5"
    m.inst(riff(de(0, 44), "0.0.0.0.0.0.0.0.", 38, 96, d=.2), 38, -12, 0, .05, agudo=1300, oit=-1 + 1); m.inst(riff(de(0, 44), "0...............", 26, 100, d=3.4), 58, -13, 0, .3)
    m.inst(mel(nn(R, R), 0, 108), 57, -9.5, -.25, .3); m.inst(mel(nn(R, R), 0, 104), 58, -11.5, .1, .3, oit=-1); m.inst(mel(nn(R, R), 112, 108), 57, -10, -.25, .3); m.inst(mel(nn(R, R), 112, 104), 58, -12, .1, .3, oit=-1); m.inst(mel(nn(R, R), 112, 92), 61, -13, .2, .3)
    m.inst(desloca(mel(TEMA, 0, 104), 32, 0, 2), 60, -8, -.1, .45); m.inst(desloca(mel(TEMA, 0, 98), 32, -12, 2), 57, -11.5, .2, .4); m.inst(corre(de(8, 24), "0 0 3 0 0 3 0 2", .25, 50, 84), 48, -13.5, .2, .2, curto=.13)
    F = " | ".join("-:2 %s:.333 %s:.333 %s:.334 %s:1 | -:4" % (a, a, a, b) for a, b in (("A4", "D5"), ("G4", "E5"), ("G4", "D5"), ("A4", "C5"), ("F4", "D5"), ("G4", "D5"), ("A4", "E5"), ("A4", "D5"))); m.inst(mel(F, 32, 100), 56, -14, .35, .5); m.inst(mel(TEMA, 144, 110), 61, -9, 0, .35); m.inst(mel(TEMA, 144, 104), 56, -11, .25, .35, oit=1); m.inst(mel(TEMA, 144, 104), 57, -11, -.25, .35, oit=-1)
    m.inst(deitado(de(24, 28), 50, 4, 84), 52, -13, 0, .5); m.inst(mel("D3+A3:3 -:1 | D3+A3:1 D3+A3:3 | Eb3+Bb3:3 -:1 | Eb3+Bb3:4", 96, 104), 57, -11, 0, .55); m.inst(deitado(de(28, 44), 57, 4, 80), 48, -14, .15, .35)
    m.amostra(caixa(3), "X.xxx.xxx.xxxoxo", 0, 24, -14, .15); m.amostra(caixa(3), "x...............", 24, 28, -17, .15, .5); m.amostra(caixa(3), "X.xxX.xxX.xxXxxx", 28, 44, -12.5, .15); m.amostra(bumbo(), "X...x...X...x...", 0, 24, -9.5, 0, .08); m.amostra(bumbo(), "X.......X.......", 24, 28, -10, 0, .1); m.amostra(bumbo(), "X..xx...X..xx...", 28, 44, -8.5, 0, .08)
    m.amostra(ferro(392), "............X...", 0, 44, -17, -.45, .4); m.amostra(ferro(523), "......x.......x.", 8, 44, -21, .5, .4); m.amostra(tambor(-2), "X.......X.....x.", 8, 24, -10); m.amostra(tambor(-2), "X.....x.X...x.x.", 28, 44, -9); m.amostra(trava(rng("tr"), 260), "....x.......x...", 0, 44, -19, .3, .2)
    m.solta(servo(rng("s"), 1.6, 90, 420, .7), 96, -17, -.4, .4); m.solta(servo(rng("s2"), 1.6, 420, 90, .3), 104, -17, .4, .4); m.bate(59, "X...............|" + "." * 112, 8, 44, -14, eco=.4); m.sobe(112, -13)
    for b in (0, 32, 112, 144): m.solta(pancada(-2), b, -11)
    return m.mixa()

@musica("selvara")
def _(r):   # Selvara: 12/8 que balança; marimba, kalimba, flauta de bambu e o si natural que clareia o tema
    m = Peca("selvara", 303, 36, 12, sala_=(1.8, .5)); q = 12
    T = "D4:3 B4:5 A4:1 F4:3 | G4:3 E4:3 D4:6 | D4:3 C5:5 B4:1 G4:3 | A4:12 | F4:3 D5:5 C5:1 A4:3 | B4:3 G4:3 F4:6 | E4:3 C5:5 B4:1 G4:3 | A4:3 F4:2 E4:1 D4:6"; CT = "Dm:12 G:6 Dm:6 G:12 Am:12 F:12 G:6 F:6 C:12 Dm:12"; A = "Dm:12 Dm:12 G:12 Dm:12"
    C = cifra(nn(A, CT, A, "F:12 G:12 Am:12 Dm:12 F:12 G:12 C:12 Am:12", CT, "Dm:12 G:12 F:12 Am:12")); de = lambda a, b: [c for c in C if a * q <= c[0] < b * q]
    m.inst(corre(C, "0 2 3 5 3 2 4 2 3 5 3 2", 1, 50, 88, forte=3), 12, -9.5, -.3, .25); m.inst(corre(de(2, 36), ". . 3 . . 5 . . 4 . . 2", 1, 62, 80), 108, -13, .4, .3); m.inst(corre(de(24, 36), "0 3 2 5 3 2 0 3 2 4 3 2", 1, 62, 76, forte=3), 46, -15, .3, .35)
    m.inst(riff(C, "0.....2..3..", 38, 96, 1, 2.4), 32, -9.5, 0, .1)
    m.inst(mel(T, 48, 98), 75, -9, .1, .45); m.inst(mel("-:6 A5:1 B5:1 A5:1 F5:3 | -:12 | -:6 D5:1 E5:1 G5:1 A5:3 | -:12", 144, 86), 73, -13, .3, .5)
    m.inst(mel("A4:6 C5:3 F5:3 | E5:6 D5:3 B4:3 | C5:9 B4:3 | A4:12 | A4:6 C5:3 F5:3 | G5:6 F5:3 D5:3 | E5:6 G5:3 E5:3 | C5:3 B4:3 A4:6", 192, 92), 73, -9.5, -.1, .45); m.inst(mel("F4:12 | G4:12 | E4:12 | F4:12 | F4:12 | G4:12 | G4:12 | E4:12", 192, 80), 53, -13, .1, .5)
    m.inst(mel(T, 288, 104), 75, -10, .15, .4); m.inst(mel(T, 288, 100), 48, -9, -.15, .35); m.inst(mel(T, 288, 92), 73, -12, .25, .4, oit=1); m.inst(deitado(de(4, 36), 60, 4, 76), 49, -14.5, 0, .4); m.inst(deitado(de(24, 36), 62, 4, 80), 52, -14.5, 0, .5)
    m.bate(64, "X.....x..x..", 0, 36, -13, 0, -.2, .15, 1); m.bate(63, "...x.x....xx", 0, 36, -15, 0, .25, .15, 1); m.bate(62, "..o.o..o.o..", 2, 36, -19, 0, .25, .15, 1); m.bate(70, "x.ox.ox.ox.o", 4, 36, -22, 0, -.5, .1, 1); m.bate(76, "x..x.x..x.x.", 24, 36, -21, 0, .5, .2, 1)
    m.amostra(tambor(0), "X.....x.....", 4, 16, -11, passo=1); m.amostra(tambor(0), "X..........." , 16, 24, -13, passo=1); m.amostra(tambor(0), "X....xX..x..", 24, 36, -9.5, passo=1); m.amostra(tambor(5, .5), "...x....x..x", 24, 36, -14, .3, passo=1); m.bate(59, "X...........|" + "." * 132, 4, 36, -17, eco=.4, passo=1); m.sobe(288, -16)
    return m.mixa()

@musica("nocthera")
def _(r):   # Nocthera: valsa gótica. Cravo, órgão, cordas tremendo, sino e coro
    m = Peca("nocthera", 164, 72, 3, sala_=(2.8, .4)); q = 3
    T = "D4:1 Bb4:1.5 A4:.5 | F4:3 | G4:1 E4:1 D4:1 | D4:3 | D4:1 C5:1.5 Bb4:.5 | G4:3 | A4:3 | A4:3 | F4:1 D5:1.5 C5:.5 | A4:3 | Bb4:1 G4:1 F4:1 | F4:3 | E4:1 Bb4:1.5 A4:.5 | G4:1 F4:1 E4:1 | D4:3 | D4:3"
    CT = "Dm:3 Dm:3 Gm:3 Dm:3 Gm:3 Eb:3 Dm/A:3 Dm:3 Bb:3 F:3 Gm:3 Bb:3 A7:3 A7:3 Dm:3 Dm:3"; A = "Dm:3 Dm:3 Bb:3 Bb:3 Gm:3 Eb:3 A7:3 A7:3"; C = cifra(nn(A, CT, CT, A, CT, A)); de = lambda a, b: [c for c in C if a * q <= c[0] < b * q]
    m.inst(corre(de(0, 24) + de(48, 72), "0 2 3 5 3 2", .5, 62, 86, forte=6), 6, -12, .3, .3); m.inst(corre(de(24, 40), "3 2 1 0 1 2", .5, 62, 84, forte=6), 6, -13, .3, .3); m.inst(riff(de(0, 40) + de(48, 72), "0.....", 38, 104, .5, 1.1), 43, -10, 0, .2); m.inst(riff(de(0, 40) + de(48, 72), "..1.1.", 50, 88, .5, .5), 48, -13.5, -.2, .25, curto=.2); m.inst(riff(de(0, 40) + de(48, 72), "..2.2.", 50, 88, .5, .5), 48, -13.5, -.2, .25, curto=.2)
    m.inst(deitado(de(0, 24), 65, 4, 82), 44, -15, .2, .4); m.inst(deitado(de(8, 40), 57, 4, 82), 52, -12.5, 0, .55); m.inst(deitado(de(48, 72), 57, 5, 92), 52, -11, 0, .55); m.inst(deitado(de(24, 72), 50, 4, 84), 19, -14.5, 0, .5)
    m.inst(mel(T, 24, 98), 40, -9.5, -.15, .4); m.inst(mel(T, 24, 90), 42, -12, .2, .4, oit=-1); m.inst(mel(T, 72, 104), 48, -9, 0, .4, oit=1); m.inst(mel(T, 72, 98), 60, -11, -.2, .4)
    m.inst(mel("D6:1 A5:1 F5:1 | E5:1 F5:1 A5:1 | D6:1 Bb5:1 F5:1 | E5:1 D5:2 | Bb5:1 G5:1 D5:1 | Eb5:1 G5:1 Bb5:1 | A5:1 G5:1 E5:1 | C#5:3", 120, 86), 10, -9.5, .1, .6); m.solta(sussurro(rng("su"), 2.6), 126, -20, -.5, .5); m.solta(sussurro(rng("su2"), 2.6), 135, -20, .5, .5)
    m.inst(mel(T, 144, 110), 61, -10, .2, .35); m.inst(mel(T, 144, 106), 48, -9, -.1, .4, oit=1); m.inst(mel(T, 144, 104), 19, -12, 0, .45); m.inst(mel("D5:3 | F5:3 | D5:2 Bb4:1 | D5:3 | Bb4:3 | G4:3 | A4:3 | C#5:3", 192, 96), 52, -11, 0, .5); m.inst(corre(de(64, 72), "3 2 3 4 5 4", .5, 74, 84), 40, -14, .3, .35)
    m.inst(dobre(C, range(0, 216, 12), 50, 5, 104), 14, -14, -.3, .6); m.amostra(tambor(-1), "X.....", 0, 40, -11, passo=.5); m.amostra(tambor(-1), "X.....", 40, 48, -16, passo=.5); m.amostra(tambor(-1), "X...x.X.....", 48, 72, -8.5, passo=.5); m.amostra(tambor(5, .5), "..x.x...x.xx", 48, 72, -13.5, .3, passo=.5); m.amostra(caixa(), "......X.....", 48, 72, -13, passo=.5); m.bate(54, "..x.x.", 24, 40, -24, passo=.5); m.bate(59, "X.....|" + "." * 90, 8, 72, -15, eco=.4, passo=.5); m.sobe(144, -13)
    for b in (0, 72, 144): m.solta(pancada(-3), b, -12)
    return m.mixa()

@musica("aureon")
def _(r):   # Aureon: templos no céu. Harpa, trompas abertas e o tema clareando em maior
    m = Peca("aureon", 120, 40, sala_=(2.7, .55)); q = 4
    T = "D4:1 Bb4:1.5 A4:.5 F4:1 | G4:1 E4:1 D4:2 | D4:1 C5:1.5 Bb4:.5 G4:1 | A4:4 | F4:1 D5:1.5 C5:.5 A4:1 | Bb4:1 D5:1 E5:2 | E5:1 F5:1.5 E5:.5 C#5:1 | D5:4"; CT = "Bb:4 C:4 Gm:4 F:4 Bb:4 Gm:2 C:2 A7:4 D:4"; A = "D2:4 C:4 Gm/Bb:4 F:4"; P = "Bb:4 F/A:4 Gm:4 Dm:4 Bb:4 F/A:4 Gm:4 A7:4"; C = cifra(nn(A, A, CT, P, CT, CT)); de = lambda a, b: [c for c in C if a * q <= c[0] < b * q]
    m.inst(corre(C, "0 2 3 5 6 5 3 2", .25, 50, 82), 46, -10, -.3, .4); m.inst(corre(de(4, 40), "3 5 6 5", .5, 74, 72), 9, -21, .45, .5); m.inst(riff(de(4, 16) + de(24, 40), "0.0.2.0.3.0.2.0.", 50, 88), 48, -13, .25, .25, curto=.15); m.inst(riff(de(4, 40), "0.......0.......", 38, 96, d=1.9), 43, -11, 0, .2)
    m.inst(mel(T, 32, 104), 60, -7.5, 0, .45); m.inst(mel("-:3 F4:.5 G4:.5 | -:4 | -:3 D4:.5 E4:.5 | F4:1.5 F4:.5 A4:2", 32, 96), 56, -14, .35, .5)
    m.inst(mel("F5:3 D5:1 | C5:4 | D5:1.5 C5:.5 Bb4:2 | A4:4 | F5:3 G5:1 | A5:2 F5:2 | G5:1 F5:1 D5:1 Bb4:1 | A4:2 C#5:2", 64, 92), 73, -10, .1, .55); m.inst(deitado(de(16, 24), 62, 4, 78), 53, -13, 0, .6)
    m.inst(mel(nn(T, T), 96, 110), 60, -8, -.2, .4); m.inst(mel(nn(T, T), 96, 104), 56, -11, .25, .4); m.inst(mel(nn(T, T), 96, 102), 48, -9.5, .1, .45, oit=1); m.inst(mel(T, 128, 104), 57, -11, .3, .4, oit=-1)
    m.inst(deitado(C, 62, 4, 82), 52, -12.5, 0, .6); m.inst(deitado(de(8, 40), 57, 4, 80), 49, -14, -.15, .45)
    m.inst(passos("X.......x.......", 32, 64, v=96, nota_=38) + passos("X.....x.X...x.x.", 96, 160, v=100, nota_=38), 47, -11, 0, .4); m.amostra(tambor(1), "X.......x...x...", 8, 16, -11); m.amostra(tambor(1), "X.....x.X...x...", 24, 40, -9.5); m.amostra(caixa(2), "....x..o....x.oo", 24, 40, -15, .1); m.bate(81, "x...............", 4, 40, -25, pan=.5, eco=.6); m.bate(59, "X...............|" + "." * 112, 8, 40, -14, eco=.45)
    m.inst(dobre(C, (0, 16, 32, 64, 96, 128), 62, 4, 92), 14, -16, .3, .6); m.sobe(32, -17); m.sobe(96, -14)
    for b in (32, 96): m.solta(pancada(0), b, -13)
    return m.mixa()

@musica("chefe", -15)
def _(r):   # O Rei Sem Coroa: órgão de tubo, coro martelado e o tema torto; no meio, uma caixinha de cristal lembra quem ele foi
    m = Peca("chefe", 148, 56, sala_=(2.6, .4)); q = 4
    T = "D4:1 Bb4:1.5 A4:.5 F4:1 | G4:1 Eb4:1 D4:2 | D4:1 C5:1.5 Bb4:.5 G4:1 | A4:2 F#4:1 Eb4:1 | F4:1 D5:1.5 C5:.5 Ab4:1 | Bb4:1 G4:1 Eb4:2 | E4:1 Bb4:1.5 A4:.5 G4:1 | F4:1 C#4:1 D4:2"; CT = "Dm:4 Eb:2 Dm:2 Gm:4 D7:4 Bb:4 Eb:4 A7:4 Dm:4"; A = "Dm:4 Dm:4 Eb:4 Dm:4 Dm:4 Bb:4 Eb:4 A7:4"; CL = "Dm:8 Eb:4 Dm:4 Gm:8 D7:8 Bb:8 Eb:8 A7:8 Dm:8"; C = cifra(nn(A, CT, CT, "Dm:4 Dm:4 Eb:4 Dm:4 D7:4 Gm:4 Eb:4 A7:4", CL, A)); de = lambda a, b: [c for c in C if a * q <= c[0] < b * q]
    m.inst(corre(de(0, 8) + de(48, 56), "3 2 1 2 3 4 5 4 3 2 1 2 0 1 2 1", .25, 62, 96), 19, -9.5, 0, .4); m.inst(corre(de(32, 48), "3 2 3 4 5 4 3 2", .25, 62, 88), 19, -13.5, .2, .4); m.inst(riff(de(0, 24) + de(32, 56), "0...............", 26, 104, d=3.9), 19, -13, 0, .35)
    m.inst(riff(de(0, 24) + de(32, 56), "0.00.0.00.00.0.1", 38, 104), 48, -10.5, -.2, .2, curto=.13); m.inst(riff(de(0, 24) + de(32, 56), "0.00.0.00.00.0.1", 38, 100, d=.2), 58, -13, .2, .2)
    S = [(t + i * .5, n, .3, v - (0 if i % 3 == 0 else 14)) for t, n, d, v in deitado(de(8, 24) + de(32, 56), 62, 4, 112, 1) for i in range(round(d * 2)) if round(t * 2 + i) % 8 in (0, 1, 3, 4, 6)]; m.inst(S, 52, -10.5, 0, .45, curto=.24)
    m.inst(mel(nn(T, T), 32, 108), 60, -9, -.2, .35); m.inst(mel(nn(T, T), 32, 104), 57, -10, .2, .35, oit=-1); m.inst(mel(T, 64, 104), 48, -10, 0, .4, oit=1); m.inst(mel(T, 64, 100), 52, -11, 0, .5, oit=1)
    m.inst(mel("D5:2 Bb5:2 | A5:3 F5:1 | G5:2 Eb5:2 | D5:4 | D5:2 C6:2 | Bb5:3 G5:1 | Eb5:2 G5:1 Bb5:1 | A5:4", 96, 84), 10, -9, .15, .6); m.inst(mel("D5:2 Bb5:2 | A5:3 F5:1 | G5:2 Eb5:2 | D5:4 | D5:2 C6:2 | Bb5:3 G5:1 | Eb5:2 G5:1 Bb5:1 | A5:4", 96, 70), 98, -14, -.2, .6); m.inst(deitado(de(24, 32), 50, 4, 78), 52, -13, 0, .6)
    for i in range(16): m.solta(soma((baque(rng("co%d" % i), 60, 34, .3, .5, 1.4), 1), (baque(rng("cp%d" % i), 52, 30, .34, .5, 1.4), .7, .25)), 96 + i * 2, -14, 0, .1)      # o coração do cristal
    m.inst(desloca(mel(T, 0, 112), 128, -12, 2), 57, -9.5, 0, .35); m.inst(desloca(mel(T, 0, 108), 128, 0, 2), 60, -9.5, -.2, .4); m.inst(desloca(mel(T, 0, 104), 128, 12, 2), 52, -11, .1, .5); m.inst(corre(de(32, 48), "0 2 3 5 3 2", .25, 62, 90), 48, -14, .3, .3, curto=.13)
    m.inst(mel("D5:4 | A4:4 | Bb4:4 | A4:4 | D5:4 | F5:4 | G5:4 | C#5:4", 192, 104), 61, -10, 0, .4); m.inst(dobre(C, (0, 32, 64, 96, 128, 160, 192), 50, 6, 112), 14, -13, -.3, .6)
    m.amostra(tambor(-2), "X.....x.X..x..x.", 0, 24, -9); m.amostra(tambor(-2), "X..xX..xX..xX.xx", 32, 56, -8); m.amostra(tambor(4, .5), "....x..x..x.x.xx", 4, 24, -13, .3); m.amostra(tambor(4, .5), "..x.x.xx..x.xxxx", 32, 56, -13, .3); m.amostra(caixa(), "....X.......X.oo", 8, 24, -12); m.amostra(caixa(), "....X..o....X.xx", 32, 56, -11); m.amostra(bumbo(), "X.x.....X.x.....", 32, 56, -10, 0, .05)
    V = vidro(rng("v"), .7, .9); m.amostra(V, "X...............|" + "." * 48, 8, 56, -19, .4, .4); m.amostra(lasca(2637), "x...x...x...x...", 32, 56, -25, -.5, .4); m.bate(59, "X...............|" + "." * 48, 8, 24, -15, eco=.4); m.bate(59, "X...............|" + "." * 48, 32, 56, -14, eco=.4); m.sobe(32, -14); m.sobe(128, -11)
    for b in (0, 32, 64, 128, 160, 192): m.solta(pancada(-3), b, -11)
    return m.mixa()

# ================================================================ TELAS
@musica("titulo", -17)
def _(r):   # o tema como ele é: violoncelo sozinho na ruína, depois a orquestra
    m = Peca("titulo", 82, 30, sala_=(3.0, .5)); q = 4
    I = "Dm:4 Bb:4 F:4 C:4"; F = "Bb:4 C:4 Dm:4 F:4 Bb:4 C:4 Gm:4 A7:4 Dm:4 Dm:4"; C = cifra(nn(I, C_TEMA, C_ABRE, F)); de = lambda a, b: [c for c in C if a * q <= c[0] < b * q]
    m.inst(corre(C, "0 2 3 4 5 4 3 2", .5, 50, 76), 46, -11, -.3, .45); m.inst(corre(de(0, 4) + de(12, 30), "3 . 5 . 4 . 2 .", .5, 74, 66), 8, -17, .4, .6); m.inst(deitado(C, 57, 4, 74), 49, -13, .1, .5); m.inst(deitado(de(0, 4) + de(12, 30), 62, 4, 76), 52, -13, 0, .6)
    m.inst(mel(TEMA, 16, 96), 42, -7.5, .05, .5); m.inst(mel(TEMA_ABRE, 48, 104), 60, -8.5, -.2, .5); m.inst(mel(TEMA_ABRE, 48, 98), 48, -9, .15, .5, oit=1); m.inst(mel("A3:4 | G3:2 A3:2 | Bb3:4 | C4:4 | D4:4 | D4:2 Bb3:2 | C4:4 | C#4:4", 48, 88), 42, -12, -.3, .4)
    m.inst(mel("D5:3 F5:1 | E5:2 C5:2 | D5:1.5 C5:.5 A4:2 | A4:4 | D5:3 F5:1 | G5:2 E5:2 | D5:1.5 C5:.5 Bb4:1 G4:1 | A4:2 C#5:2 | D5:4 | -:4", 80, 88), 73, -11, .2, .55); m.inst(riff(de(4, 30), "0.......0.......", 38, 88, d=2.0), 43, -12, 0, .25)
    m.inst(dobre(C, (0, 16, 48, 80, 112), 50, 6, 88), 14, -16, .3, .7); m.amostra(tambor(-1), "X...............|x.......x.......", 12, 20, -12); m.amostra(tambor(-1), "X...............", 20, 28, -14); m.bate(59, "X...............|" + "." * 112, 12, 28, -18, eco=.5); m.inst(passos("oooooooooooooooo", 44, 48, v=88, nota_=38), 47, -16, 0, .4); m.sobe(48, -18)
    return m.mixa(quente=1.05)

@musica("selecao", -17)
def _(r):   # escolher lutador e mundo: passo firme, cordas beliscadas e cristal, com pedaços do tema
    m = Peca("selecao", 112, 32, sala_=(1.8, .45)); q = 4
    A = "Dm:4 Dm:4 Bb:4 C:4 Dm:4 F:4 Gm:4 A7:4"; C = cifra(nn(A, C_TEMA, A, C_ABRE)); de = lambda a, b: [c for c in C if a * q <= c[0] < b * q]
    m.inst(corre(C, "0 2 3 2 5 3 2 3", .25, 50, 86), 45, -10, -.25, .3); m.inst(corre(de(4, 32), ". 3 . 5 . 4 . 2", .25, 62, 72), 46, -14.5, .35, .4); m.inst(corre(de(8, 16) + de(24, 32), "3 . . 5 . . 4 .", .25, 74, 70), 8, -18, .45, .5)
    m.inst(riff(C, "0.....0.0..0....", 38, 96, d=.5), 32, -9.5, 0, .1); m.inst(riff(de(16, 32), "0.00..0.0.00..2.", 38, 86), 48, -14, .1, .2, curto=.14); m.inst(deitado(de(4, 32), 60, 4, 72), 49, -14.5, 0, .45); m.inst(deitado(de(16, 32), 62, 4, 74), 52, -15, 0, .55)
    m.inst(mel(TEMA, 32, 88), 71, -10.5, .1, .4); m.inst(mel("D5:.5 Bb5:1 A5:.5 -:2 | -:4 | F5:.5 D6:1 C6:.5 -:2 | -:4 | D5:.5 Bb5:1 A5:.5 -:2 | -:4 | D5:.5 C6:1 Bb5:.5 -:2 | A5:4", 64, 78), 8, -13, .2, .6); m.inst(mel(TEMA_ABRE, 96, 94), 60, -10, -.15, .4); m.inst(mel(TEMA_ABRE, 96, 88), 71, -12, .2, .4)
    m.amostra(bumbo(-2), "X.....x.X.......", 0, 32, -12, 0, .06); m.amostra(tambor(5, .5), "....x..o....x.oo", 4, 32, -15, .2); m.amostra(tambor(-1), "X...............", 8, 32, -12.5); m.amostra(encaixe(), "....x.......x...", 0, 32, -17, -.2, .3); m.bate(82, "x.o.x.o.x.o.x.o.", 8, 32, -24, pan=.4); m.amostra(lasca(2349), "..........x.....", 0, 32, -23, -.5, .5); m.bate(59, "X...............|" + "." * 240, 16, 32, -20, eco=.5)
    return m.mixa(quente=1.05)
def encaixe(): r = rng("encaixe"); return norma(soma((madeira(r, 420), .6), (pedra(r, .2, .3, .2), .5)))

@musica("historia", -18)
def _(r):   # contada baixinho: piano, violino longe, cordas
    m = Peca("historia", 66, 20, sala_=(3.0, .4)); q = 4
    I = "Dm:4 Gm:4 Bb:4 A7:4"; C = cifra(nn(I, C_TEMA, "Bb:4 F/A:4 Gm:4 Dm:4 Eb:4 Bb:4 A7:4 A7:4")); de = lambda a, b: [c for c in C if a * q <= c[0] < b * q]
    m.inst(corre(C, "0 2 3 5 4 3 2 3", .5, 50, 66), 0, -9.5, -.1, .4); m.inst(deitado(C, 57, 4, 66), 49, -13.5, .1, .55); m.inst(mel(TEMA, 16, 84), 40, -10, .2, .6); m.inst(mel("F5:3 D5:1 | C5:3 A4:1 | Bb4:1.5 A4:.5 G4:2 | A4:4 | G4:3 Bb4:1 | D5:3 F5:1 | E5:2 C#5:2 | A4:4", 48, 78), 69, -11, -.2, .6)
    m.inst(deitado(de(12, 20), 62, 4, 66), 53, -15, 0, .7); m.inst(riff(C, "0...............", 38, 70, d=3.8), 42, -14, .2, .4); m.inst([(b, 74 + k, 2, 64) for b in (0, 16, 32, 48, 64) for k in (0, 7)], 98, -19, .4, .7); m.inst(dobre(C, (0, 48), 50, 6, 70), 14, -19, -.4, .7)
    return m.mixa(quente=1.0)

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
