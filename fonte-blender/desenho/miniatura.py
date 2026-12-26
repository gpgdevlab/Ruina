"""Retratos pequenos (32 = escolha de lutador, 24 = barra de vida e história), no mesmo traço dos desenhos grandes.
Reduzir o desenho grande vira ruído, então aqui cada pixel é decidido no tamanho final: a peça que mais ocupa, um de quatro tons, a dobra
funda vira linha, pixel sozinho some e o olho é carimbado. A guia é a de `guia.py ... rosto` (braços soltos, nada na frente da cara).
uso: python miniatura.py <pasta das guias do rosto> <pasta de saída> <id>[:<skin>|:todas] ...      (<id> = roupa normal; :todas = ela e as skins)
Morrowen, Hexagor, Quillon e Ogrum seguem com o retrato de `retrato.py`, que já era limpo."""
import sys, os, functools
import numpy as np
from PIL import Image
import estilo as E, lutadores as L, desenha as D
# enquadramento na guia (0 a 1): meio do rosto na largura, linha de cima do quadro, tamanho do quadro. A cabeça de todos fica com uns 18 pixels
QUADRO = {
    "nyra": (.545, .300, .52), "crysse": (.525, .215, .47), "calyx": (.530, .315, .51), "cassio": (.550, .225, .55), "grael": (.520, .315, .53), "iskra": (.525, .335, .50),
    "kessa": (.535, .240, .54), "kobar": (.530, .255, .50), "ilvar": (.530, .255, .50), "zahrak": (.530, .255, .50), "aster": (.530, .225, .52), "tilde": (.530, .235, .52), "cambara": (.530, .235, .52), "vigia": (.545, .215, .56), "colosso": (.530, .250, .52), "peregrino": (.530, .235, .54), "porteiro": (.520, .250, .52), "limiar": (.510, .265, .42), "morrowen": (.530, .235, .53), "odrane": (.490, .290, .43), "quillon": (.510, .265, .52),
    "roma": (.525, .240, .50), "sael": (.535, .320, .50), "solennar": (.540, .245, .45), "thallow": (.525, .335, .47), "thor": (.520, .215, .58), "tisne": (.490, .205, .53),
    "vaelor": (.512, .310, .49), "varko": (.555, .240, .52), "vespera": (.470, .192, .52), "vessra": (.52, .30, .52), "ysolde": (.52, .30, .52), "hexagor": (.480, .265, .45),
    "hexagor_enxame": (.490, .250, .46), "hexagor_fossil": (.540, .190, .46), "hexagor_hidra": (.520, .270, .44), "hexagor_mare": (.530, .260, .44),
}
PERFIL = ("nyra", "sael", "cassio", "thor", "kobar")      # estes olham de lado, com a luz dos desenhos grandes: noite de um lado do contorno, sol do outro
GROSSO = {**dict.fromkeys(PERFIL, 0), "morrowen": 3, "crysse": 3, "vespera": 4, "limiar": 0, "tisne": 0}
OLHO = {      # olho que não é íris: (peças ou material, cor, quanto do pixel precisa cobrir), de trás para a frente
    "zahrak": ((("escuro",), E.TINTA, .30),),
    "aster": ((("escuro", "luz"), E.TINTA, .16),),
    "aster_ceu": ((("luz",), (255, 238, 176), .10),),
    "cambara": ((("viseira",), (26, 30, 56), .30),),
    "cambara_noite": ((("viseira",), (190, 255, 226), .24),),
    "cambara_chapa": ((("visor",), (26, 24, 40), .30), (("visor_l",), (255, 190, 90), .12)),
    "tilde_neon": ((("neon_c",), (120, 236, 250), .20),),
    "vigia": ((("vazio",), (14, 9, 30), .30), (("luz",), (226, 206, 255), .03)),
    "colosso": ((("luz",), (255, 214, 120), .10),),
    "peregrino": ((("olho",), (150, 240, 250), .05),),
    "porteiro": ((("ceu", "ceu_c", "nuvem"), (150, 220, 255), .05),),
    "ilvar": ((("escuro",), E.TINTA, .30), (("olho",), (150, 248, 212), .04)),
    "ilvar_verao": ((("escuro",), E.TINTA, .30), (("olho",), (255, 226, 130), .04)),
    "ilvar_amanha": ((("escuro",), E.TINTA, .30), (("olho",), (200, 226, 250), .04)),
    "limiar": ((("orbita_l", "orbita_r"), (58, 30, 16), .30), (("olho_l", "olho_r"), None, .10)), "solennar": ((("orbita_l", "orbita_r"), E.TINTA, .30), (("olho_l", "olho_r"), (226, 176, 255), .10)),
    "thallow": ((("escuro",), E.TINTA, .34), (("olho", "brasa"), (255, 206, 72), .34)), "crysse": ((("sombra-1", "sombra1"), (22, 44, 92), .30),), "vespera": ((("lua-1", "lua1", "aro-1", "aro1"), (246, 246, 255), .38), (("eclipse-1", "eclipse1"), (16, 12, 36), .30)),
}
UMA = {"crysse": ("cristal",)}      # textura que no tamanho pequeno vira uma rampa só
GANHO = {("vespera", "penugem_s"): 1.9}
TROCA = {("morrowen", "adereco", 0): (112, 70, 40), ("morrowen", "adereco", 1): (118, 172, 56)}      # galho e folha: no modelo são quase a mesma cor
CONTORNO = {"tisne": (255, 178, 44), "tisne_futurista": (40, 190, 255), "tisne_propria": (206, 216, 240)}      # no sprite ele também tem a borda acesa
DOBRA = .035      # degrau de profundidade (m) que vira linha
SS = 10           # amostras por lado de cada pixel
def amostra(a, q, n):
    cx, y0, t = q; h, w = a.shape[:2]; g = (np.arange(n * SS) + .5) / (n * SS); y = np.floor((y0 + g * t) * h).astype(int); x = np.floor((cx - t / 2 + g * t) * w).astype(int)
    o = a[np.clip(y, 0, h - 1)][:, np.clip(x, 0, w - 1)].copy(); o[:, (x < 0) | (x >= w)] = 0; o[(y < 0) | (y >= h)] = 0; return o
def engrossa(s, p, r):
    """galho, antena e ponta de coroa têm menos de um pixel: cresce a silhueta r amostras para eles não virarem pontinhos"""
    s, p = s.copy(), p.copy()
    for _ in range(r):
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)): v = s == 0; q = np.roll(s, d, ax); u = v & (q > 0); s[u] = q[u]; p[u] = np.roll(p, d, ax)[u]
    return s, p
def blocos(a, n): return a.reshape(n, SS, n, SS, *a.shape[2:]).swapaxes(1, 2).reshape(n, n, SS * SS, *a.shape[2:])
def vizinhos(a, vazio):
    p = np.pad(a, 1, constant_values=vazio); return np.stack([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
def limpa(c, livre, vezes=3):
    """pixel que não combina com nenhum vizinho vira o vizinho mais comum"""
    for _ in range(vezes):
        v = vizinhos(c, -1); so = (c >= 0) & livre & ~(v == c).any(0)
        for y, x in zip(*np.nonzero(so)):
            u = [k for k in v[:, y, x] if k >= 0]
            if u: c[y, x] = max(set(u), key=u.count)
    return c
def lum(c): return float(np.dot(c, (.3, .59, .11)))
def tons(c, nome, claro=(98, 92, 120)):
    """quatro tons: a cor do lutador manda, a sombra puxa um pouco para a noite. Peça escura demais sobe até se soltar do fundo da casa"""
    c = tuple(map(float, c)); k = lum(c); pele = nome in ("pele", "barba")
    if k < 58: c = E.mistura(c, claro, (58 - k) / 58 * .62)
    s = (150, 44, 92) if pele else (62, 34, 122); return [E.mistura(tuple(v * .46 for v in c), s, .24), E.mistura(tuple(v * .74 for v in c), s, .10), c, tuple(min(255., v * 1.24 + 22) for v in c)]
def rampa(r, nome):
    """a rampa do sprite em quatro tons (é ela que dá a cor de verdade do lutador)"""
    r = np.array(r, float); q = np.linspace(0, len(r) - 1, 4); o = [r[int(v)] * (1 - v % 1) + r[min(len(r) - 1, int(v) + 1)] * (v % 1) for v in q]
    if lum(o[2]) < 58: o = [np.array(E.mistura(c, (96, 88, 132), (58 - lum(o[2])) / 58 * f)) for c, f in zip(o, (.30, .50, .66, .80))]
    return o
def desenha(g, i, n):
    perfil = i in PERFIL
    q = QUADRO.get(i) or QUADRO[i.split("_")[0]]; sub, P = engrossa(amostra(g.sub, q, n), amostra(np.where(g.alfa, g.prof, 1e3), q, n), GROSSO.get(i, 2)); sub = blocos(sub, n); al = (sub > 0).mean(2) > .42; nm = [None, *g.nomes]; iris = "iris" in g.nomes; pq = [k for k, x in enumerate(nm) if x in E.PEQ and x != "sombra" and (iris or x not in ("olho", "escuro"))]
    conta = np.stack([(sub == k).sum(2) * (0 if k in pq else 2.2 if nm[k] in ("brilho", "olho", "escuro") else 1.) for k in range(1, len(nm))], 2); m = np.where(al, conta.argmax(2) + 1, 0)
    r = n / 32; luz = g.luz[..., 1] * .85 + g.luz[..., 2] * .40; luz = luz * np.clip(g.ao * 1.2, .35, 1); fr = blocos(amostra(luz, q, n), n); mesmo = sub == m[..., None]; fr = (fr * mesmo).sum(2) / np.maximum(1, mesmo.sum(2))
    fr = fr if perfil else np.where(al, fr, 0); pai = np.array([0, *[g.pai[k] for k in range(1, len(nm))]])[m]
    for _ in range(2):      # alisa a luz só dentro da mesma peça
        v, w = vizinhos(fr, 0), vizinhos(pai, -1) == pai; fr = (fr * 2 + (v * w).sum(0)) / (2 + w.sum(0))
    for k in np.unique(m[al]):      # contraste próprio de cada peça grande: nenhuma fica chapada nem some no escuro
        a = m == k
        if a.sum() > 12: lo, hi = np.percentile(fr[a], (12, 92)); al_ = np.clip((fr[a] - lo) / max(.18, hi - lo), 0, 1); fr[a] = fr[a] * .35 + (.10 + .80 * al_) * .65
    t = np.digitize(fr, (.24, .50, .78) if perfil else (.25, .47, .73)); rosto = np.isin(m, [k for k, x in enumerate(nm) if x in E.ROSTO]); t = np.where(rosto, np.maximum(t, 1), t)
    for x in UMA.get(i.split("_")[0], ()): k = [j for j, y in enumerate(nm) if y == x]; m, sub = (np.where(np.isin(q, k), k[0], q) if k else q for q in (m, sub))
    if i == "vespera": t = np.where(np.isin(m, [k for k, x in enumerate(nm) if x and x.startswith("penugem")]), np.maximum(t, 2), t)      # penugem é branca: antena na sombra sumia no fundo
    c = limpa(np.where(al, m * 4 + t, -1), np.ones_like(al)); m, t = np.where(c >= 0, c // 4, 0), c % 4
    prof = np.median(blocos(P, n), 2); out = np.zeros((n, n, 4), np.uint8)
    dono = i.split("_")[0]
    for k in np.unique(m[al]):
        x = nm[k]; f = GANHO.get((dono, x), 1); a = m == k; so = x in UMA.get(dono, ()) or sum(y == x for y in nm) == 1
        c = TROCA.get((dono, x, sum(y == x for y in nm[:k])), g.cor[k - 1]) if g.skin is None else [v * (1.6 if (dono, x) == ("morrowen", "adereco") else 1) for v in g.cor[k - 1]]
        R = tons(c, x, (96, 88, 132)) if perfil else rampa(g.RP[x], x) if x in g.RP and so else tons(c, x); out[a, :3] = np.clip(np.array(R)[t[a]], 0, 255); out[a, 3] = 255
        if f != 1: out[a, :3] = np.clip(out[a, :3] * f, 0, 255)
    for k, x in enumerate(nm):
        if x == "brilho" and i != "solennar": out[(m == k) & al, :3] = g.cor[k - 1]
    aceso = np.isin(m, [k for k, x in enumerate(nm) if x in ("brilho", "olho", "iris")]); e = al & ~np.pad(al, 1)[1:-1, :-2] & ~aceso
    if perfil:
        d = al & ~np.pad(al, 1)[1:-1, 2:] & ~aceso & (blocos(amostra(g.luz[..., 0], q, n), n).mean(2) > .25)
        for a, cor, f in ((e, E.FIO, .42), (d, (255, 176, 104), .50)): out[a, :3] = (out[a, :3] * (1 - f) + np.array(cor) * f).astype(np.uint8)
    elif out[al, :3].mean() < 78 and i not in ("tisne", "morrowen"): e &= vizinhos(al, False).sum(0) > 2; out[e, :3] = (out[e, :3] * .45 + np.array(E.FIO) * .55).astype(np.uint8)      # quem é escuro ganha um fio de luz da noite para se soltar do fundo
    degrau = (prof - np.where(vizinhos(prof, 1e3) < 1e2, vizinhos(prof, 1e3), 1e3).min(0)) > DOBRA; linha = degrau & al & ~aceso
    out[linha, :3] = (out[linha, :3] * .42 + np.array(E.TINTA) * .58).astype(np.uint8)
    for x, corte in (("sobrancelha", .30), ("cilio", .34), ("escuro", .34), ("boca", .22)):      # traço do rosto: some na votação, então entra por cima
        k = [j for j in pq if nm[j] == x]
        if k: a = (np.isin(sub, k).mean(2) > corte) & al; out[a, :3] = E.mistura(g.cor[k[0] - 1], E.TINTA, .45 if x == "boca" else .25)
    for quem, cor, corte in OLHO.get(f"{i}_{g.skin}", OLHO.get(i, ())):
        a = np.isin(g.peca, [k + 1 for k, p in enumerate(g.pecas) if p in quem]) if quem[0] in g.pecas else np.isin(g.mat, [k + 1 for k, p in enumerate(g.pnomes) if p in quem]); c = blocos(amostra(a, q, n), n).mean(2); a = (c > min(corte, c.max() * .8)) & al; out[a, :3] = cor or g.cor[np.bincount(g.sub[np.isin(g.peca, [k + 1 for k, p in enumerate(g.pecas) if p in quem])]).argmax() - 1]      # sem cor marcada = a do próprio olho, que muda com a skin
    return out, m, nm, (sub, pq, q)
def olhos(out, g, nm, extra, n, perfil=False):
    """cílio, branco dos dois lados e a íris com dois pixels de altura (escura em cima, viva embaixo)"""
    sub, pq, q = extra; k = [j for j in pq if nm[j] == "iris"]
    if not k: return out
    a = np.isin(sub, k).sum(2); lim = 8 if perfil else max(6, a.max() * .22); vis = np.zeros_like(a, bool); achados = []
    for y, x in zip(*np.nonzero(a > lim)):
        if vis[y, x]: continue
        pil = [(y, x)]; vis[y, x] = True; C = []
        while pil:
            p = pil.pop(); C.append(p)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    v = (p[0] + dy, p[1] + dx)
                    if 0 <= v[0] < n and 0 <= v[1] < n and a[v] > lim and not vis[v]: vis[v] = True; pil.append(v)
        w = np.array([a[p] for p in C], float); C = np.array(C); achados.append((w.sum(), *(C * w[:, None]).sum(0) / w.sum()))
    if perfil:      # um olho só de verdade, com o cílio; do outro aparece a ponta
        cor = g.cor[k[0] - 1]; esc = E.TINTA
        for j, (_, y, x) in enumerate(sorted(achados, reverse=True)[:2]):
            y, x = int(round(y)), int(round(x))
            for dx, dy, v in ((0, -1, esc), (-1, -1, esc), (0, 0, cor)) if j else ((-1, -1, esc), (0, -1, esc), (1, -1, esc), (-1, 0, (250, 246, 240)), (0, 0, cor), (1, 0, E.mistura(cor, esc, .5))):
                if 0 <= y + dy < n and 0 <= x + dx < n and out[y + dy, x + dx, 3]: out[y + dy, x + dx, :3] = v
        return out
    r = g.RP.get("iris"); cor = np.array(r[-1] if r else g.cor[k[0] - 1], float); viva = E.mistura(cor, (255, 255, 255), .12); funda = E.mistura(cor, E.TINTA, .42); br, cil = (248, 244, 238), (38, 16, 30)
    O = sorted(achados, reverse=True)[:2]; O.sort(key=lambda z: z[2]); O = [(int(round(y)), int(round(x))) for _, y, x in O]
    if len(O) == 2:
        if abs(O[0][0] - O[1][0]) == 1 and i_reto(g): O[1] = (O[0][0], O[1][1])
        if O[1][1] - O[0][1] < 4: O[1] = (O[1][0], O[0][1] + 4)
    alto = n > 28
    for j, (y, x) in enumerate(O):
        P = [(-1, -1, cil), (0, -1, cil), (1, -1, cil), (-1, 0, br), (0, 0, funda if alto else viva), (1, 0, br)] + ([(0, 1, viva)] if alto else [])
        if j == 1 and len(O) == 2: P = [z for z in P if z[0] < 1]      # o olho de lá é mais estreito
        for dx, dy, v in P:
            if 0 <= y + dy < n and 0 <= x + dx < n and out[y + dy, x + dx, 3]: out[y + dy, x + dx, :3] = v
    return out
def i_reto(g): v = g.xy["head"] - g.xy["neck_01"]; return abs(v[0]) < abs(v[1]) * .35
def manchas(a):
    """numera as áreas ligadas (pelos quatro lados) de uma máscara pequena"""
    L_, k = np.zeros(a.shape, int), 0
    for p in zip(*np.nonzero(a)):
        if L_[p]: continue
        k += 1; L_[p] = k; pil = [p]
        while pil:
            y, x = pil.pop()
            for v in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= v[0] < len(a) and 0 <= v[1] < len(a) and a[v] and not L_[v]: L_[v] = k; pil.append(v)
    return L_, k
def encolhe(a, r):
    """tira r pixels da beira da máscara, com um disco"""
    h, w = a.shape; c = np.pad(np.cumsum(np.pad(~a, ((r, r), (r, r)), "edge"), 1), ((0, 0), (1, 0))); o = np.ones_like(a)
    for dy in range(-r, r + 1): m = int((r * r - dy * dy) ** .5); s = c[r + dy:r + dy + h]; o &= s[:, r + m + 1:r + m + 1 + w] == s[:, r - m:r - m + w]
    return o
def inteiro(out):
    """tira pontinho solto e fecha buraco pequeno, para o contorno ser um só"""
    a = out[..., 3] > 0; L_, k = manchas(a); T = np.bincount(L_.ravel()); out[np.isin(L_, [j for j in range(1, k + 1) if T[j] < 24])] = 0; a = out[..., 3] > 0; L_, k = manchas(~a)
    for j in range(1, k + 1):
        b = L_ == j; ys, xs = np.nonzero(b)
        if len(ys) < 5 and ys.min() > 0 and xs.min() > 0 and xs.max() < len(a) - 1: out[b] = (*[int(v) for v in np.median(out[a, :3], 0) * .7], 255)
    return out
def borda(out, cor):
    a = out[..., 3] > 0; b = vizinhos(a, False).any(0) & ~a; out[b] = (*cor, 255); return out
def guia(i, skin, G):
    g = E.Guia(f"{G}/{D.guia_de(i, skin)}.npz", [(0, 0), (0, 0)] if i in L.BARBA_RALA else None); base = D.rampas(i)
    if skin: import importlib; luzes = [c["nome"] for c in importlib.import_module("pxchar_" + i).CATS if c.get("glow")]; g.roupa(D.rampas(i, skin), base, {**L.COR_ANTIGA.get(i, {}), **L.COR.get(i, {})}, luzes)
    else: g.paleta(base, L.COR.get(i, {}))
    if i == "tisne":      # as gotas soltas viravam argolas em volta do pescoço: fica só a massa do cabelo
        b = ~encolhe(~encolhe(g.alfa, 27), 27); b[:430] |= g.alfa[:430]; g.alfa = g.alfa & b; g.sub = np.where(g.alfa, g.sub, 0)
    if i == "vespera": a = (g.peca == g.pecas.index("Asas") + 1) & (np.arange(g.mat.shape[1]) > g.xy["head"][0]); g.alfa = g.alfa & ~a; g.sub = np.where(a, 0, g.sub)      # a asa de lá nasce colada na cara
    g.skin = skin; g.RP = {**D.rampas(i, skin)}; g.RP.update({n: g.RP[n[:-2]] for n in g.pnomes if n not in g.RP and n[:-2] in g.RP}); return g
def faz(i, skin, G, O, cor=E.TINTA):
    g = guia(i, skin, G)
    for n in (32, 24): out, m, nm, ex = desenha(g, i, n); olhos(out, g, nm, ex, n, i in PERFIL); i in PERFIL or inteiro(out); borda(out, CONTORNO.get(f"{i}_{skin}" if skin else i, cor)); Image.fromarray(out).save(f"{O}/{i}_{skin + '_' if skin else ''}{n}.png")
if __name__ == "__main__":
    G, O = sys.argv[1:3]; os.makedirs(O, exist_ok=True)
    for a in sys.argv[3:]:
        i, _, s = a.partition(":")
        for k in ([None, *D.skins(i)] if s == "todas" else [s or None]): faz(i, k, G, O); print(i, k or "normal")
