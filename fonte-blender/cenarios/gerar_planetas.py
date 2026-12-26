"""(22/12) Planetas do mapa de escolha de palco da Ruína Arcana. Tudo desenhado em código (original).
Cada planeta vira dois mapas planos (longitude x latitude) que o shaders/planeta.gdshader enrola numa esfera:
  <id>.png    512x256, globo grande          <id>_p.png  176x88, globo pequeno do mapa do espaço
  canais: R = terreno (0..15, x16)   G = relevo (128 = plano)   B = nuvem ou destroço (acima de 127 = tem)
e uma paleta <id>_cores.png de 8 tons (escuro -> claro) x 16 terrenos. Terrenos 12 a 14 brilham no escuro; 15 = nuvem;
0 = buraco (só no planeta oco); 13 = casca por dentro e 14 = cristal (planeta oco) ou anel.
Os lugares dos palcos vêm de data/planetas.json, para o terreno combinar com o palco que fica ali.
uso: python gerar_planetas.py <pasta assets/ui/planetas> [id,id]
"""
import json, os, sys
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
DADOS = json.load(open(os.path.join(AQUI, "../../data/planetas.json"), encoding="utf-8"))["planetas"]


# ================================================================ ruído na esfera (3D, então não tem emenda nem polo)
class Ruido:
    def __init__(s, semente):
        s.g = np.random.RandomState(semente).rand(32, 32, 32)

    def valor(s, p):
        i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); r = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[0] if dx else 1 - f[0]) * (f[1] if dy else 1 - f[1]) * (f[2] if dz else 1 - f[2])
                    r = r + w * s.g[(i[0] + dx) % 32, (i[1] + dy) % 32, (i[2] + dz) % 32]
        return r

    def fbm(s, p, esc, oit=5):
        r, a, tot = 0, 1.0, 0
        for k in range(oit):
            r = r + a * s.valor(p * esc * 2 ** k + 7.3 * k + 11); tot += a; a *= 0.5
        return r / tot

    def crista(s, p, esc, oit=4):
        """linhas finas (perto de 1) onde o ruído cruza o meio: rios, cânions, fendas"""
        r, a, tot = 0, 1.0, 0
        for k in range(oit):
            r = r + a * (1 - np.abs(s.valor(p * esc * 2 ** k + 3.1 * k + 5) * 2 - 1)); tot += a; a *= 0.45
        return r / tot


def ponto(lon, lat):
    a, b = np.radians(lon), np.radians(lat)
    return np.array([np.cos(b) * np.sin(a), np.sin(b), np.cos(b) * np.cos(a)])


def esfera(w, h, dlon=0.0, dlat=0.0):
    lon = ((np.arange(w) + 0.5) / w - 0.5) * 2 * np.pi + dlon; lat = (0.5 - (np.arange(h) + 0.5) / h) * np.pi + dlat
    lon, lat = np.meshgrid(lon, lat)
    return np.stack([np.cos(lat) * np.sin(lon), np.sin(lat), np.cos(lat) * np.cos(lon)]), lon, lat


def dist(p, lon, lat):
    """distância em graus até um lugar do planeta"""
    c = ponto(lon, lat); return np.degrees(np.arccos(np.clip(p[0] * c[0] + p[1] * c[1] + p[2] * c[2], -1, 1)))


def placas(p, n, semente):
    """divide a esfera em placas: devolve o número da placa e a distância até a borda (0 = na borda)"""
    r = np.random.RandomState(semente); c = r.normal(size=(n, 3)); c /= np.linalg.norm(c, axis=1)[:, None]
    d = np.sort(np.stack([np.arccos(np.clip(p[0] * a + p[1] * b + p[2] * e, -1, 1)) for a, b, e in c]), axis=0)
    ids = np.argmin(np.stack([np.arccos(np.clip(p[0] * a + p[1] * b + p[2] * e, -1, 1)) for a, b, e in c]), axis=0)
    return ids, d[1] - d[0]


def espiral(p, lon, lat, voltas, raio):
    """braços de tempestade girando em volta de um ponto"""
    c = ponto(lon, lat); l_ = np.array([np.cos(np.radians(lon)), 0, -np.sin(np.radians(lon))]); n = np.cross(c, l_)
    a = np.arctan2(sum(p[i] * n[i] for i in range(3)), sum(p[i] * l_[i] for i in range(3))); d = dist(p, lon, lat)
    return (0.5 + 0.5 * np.cos(a * 3 + d / raio * voltas * 6.28)) * np.clip(1.15 - d / raio, 0, 1) * np.clip(d / 4, 0, 1)


def rampa(txt):
    c = [[int(x[i:i + 2], 16) for i in (0, 2, 4)] for x in txt.split()]; assert len(c) == 8, txt; return c


# ================================================================ os planetas: cada um devolve (terreno, altura, nuvem)
def onde(d, k): return (d["palcos"][k]["lon"], d["palcos"][k]["lat"])


def ruina(d, p, lon, lat, r):
    q = p + 0.10 * (np.stack([r.fbm(p + k * 9, 4, 3) for k in range(3)]) - 0.5)
    ids, borda = placas(q, 34, 5); sorte = np.random.RandomState(8).rand(34)
    alt = r.fbm(p, 5) + (sorte[ids] - 0.5) * 0.25; t = np.full(lon.shape, 1)
    t[r.fbm(p + 20, 5) > 0.55] = 2; t[(r.fbm(p + 40, 7) > 0.60)] = 3
    casas = (r.valor(p * 34 + 3) > 0.80) & (r.fbm(p + 60, 3, 2) > 0.45); t[casas] = 4
    t[(r.valor(p * 46 + 9) > 0.87) & (borda > 0.05)] = 12                    # janelas acesas
    t[borda < 0.075] = 5                                                    # a beirada quebrada de cada placa
    vazio = (borda < 0.042) | (sorte[ids] < 0.17)
    for k in ("santuario", "jardins", "campanario", "vidraria", "arquivo"): vazio &= dist(p, *onde(d, k)) > 9
    vazio |= dist(q, *onde(d, "coracao")) < 23                              # o rombo por onde se vê o cristal
    t[vazio] = 0; t[(dist(p, *onde(d, "jardins")) < 12) & ~vazio & (t != 5)] = 2; t[(dist(p, *onde(d, "vidraria")) < 5) & ~vazio] = 12
    return t, alt * 1.3, np.where(r.fbm(p + 80, 7, 3) > 0.685, 1.0, 0.0)


def ossara(d, p, lon, lat, r):
    rel = r.fbm(p, 2.6); du = np.sin((lat * 24 + rel * 17 + np.sin(lon * 3) * 0.7)); alt = rel * 1.2 + du * 0.045
    t = np.where(rel > 0.50, 1, 2); t[r.crista(p + 8, 2.2, 3) > 0.86] = 3; t[r.fbm(p + 30, 4) > 0.63] = 3
    mar = dist(p, *onde(d, "dunas")) + (r.fbm(p + 5, 5) - 0.5) * 50; t[mar < 27] = 4; t[(mar >= 27) & (mar < 30)] = 5    # o fundo do mar que secou
    t[(mar < 27) & (r.crista(p + 3, 9, 2) > 0.90)] = 5; alt = np.where(mar < 27, rel * 0.5, alt)
    s = dist(p, *onde(d, "salao")); t[(s > 6) & (s < 7.6)] = 3; t[s < 2.2] = 12
    v = dist(p, *onde(d, "marpedra")) + (r.fbm(p + 9, 6) - 0.5) * 10; on = np.sin(lat * 60 + 5 * r.fbm(p + 2, 5)); t[v < 15] = 4; t[(v < 14) & (on > 0.35)] = 5; alt = np.where(v < 14, rel * 0.5 + on * 0.07, alt)      # as ondas de pedra
    return t, alt, (espiral(p, *onde(d, "tempestade"), 1.15, 30) > 0.34) * 1.0


def karvan(d, p, lon, lat, r):
    rel = r.fbm(p, 2.8); alt = rel * 1.5 + np.floor(rel * 14) / 14 * 0.7; can = r.crista(p + 4, 2.1, 4)
    t = np.where(rel > 0.52, 1, 2); t[(rel > 0.60)] = 4; t[can > 0.845] = 3; t[can > 0.885] = 5; alt = alt - np.clip(can - 0.8, 0, 1) * 1.6
    t[np.abs(np.degrees(lat)) + (r.fbm(p + 6, 6) - 0.5) * 30 > 70] = 6
    s = dist(p, *onde(d, "feixe")); raios = r.valor(p * 26); t[(s < 14) & (raios * 14 > s)] = 5; t[s < 2.6] = 12; t[(s < 9) & (can > 0.80)] = 12
    s = dist(p, *onde(d, "forja")) + (r.fbm(p + 14, 8) - 0.5) * 5; alt = np.where(s < 15, alt + np.clip(15 - np.abs(s - 7) * 2, 0, 9) * 0.06, alt); t[s < 13] = 5; t[(s < 21) & (r.crista(p + 11, 7, 3) > 0.87)] = 12; t[s < 5.4] = 12      # o vulcão da forja
    return t, alt, np.where(r.fbm(p * np.array([1, 3.2, 1])[:, None, None] + 50, 2.6) > 0.64, 1.0, 0.0)


def selvara(d, p, lon, lat, r):
    rel = r.fbm(p, 1.9, 6); q = (r.fbm(p + 9, 7) - 0.5) * 34
    for k, g, v in [("aurora", 26, 0.20), ("bosque", 24, 0.20), ("planalto", 24, 0.24), ("valmaris", 34, -0.34)]:    # terra onde precisa, mar em Valmaris
        rel = rel + v * np.clip(1.25 - (dist(p, *onde(d, k)) + q) / g, 0, 1)
    nivel = 0.525; t = np.where(rel < nivel - 0.055, 1, 2); terra = rel > nivel; alt = np.where(terra, rel * 1.9 + r.fbm(p + 3, 9, 3) * 0.35, 0.5 + rel * 0.25)
    t[terra] = 3; t[terra & (rel < nivel + 0.014)] = 8; t[terra & (r.fbm(p + 13, 4) > 0.56)] = 9
    t[terra & (dist(p, *onde(d, "bosque")) + q < 17)] = 4; t[terra & (dist(p, *onde(d, "aurora")) + q < 21)] = 7
    serra = dist(p, *onde(d, "planalto")) + q; m = terra & ((serra < 15) | (rel > 0.70)); t[m] = 5; pico = m & (r.crista(p + 2, 6, 3) > 0.76); t[pico] = 6
    alt = np.where(m, alt + r.crista(p + 2, 6, 3) * 0.7, alt); t[terra & (np.abs(np.degrees(lat)) + q > 66)] = 6
    s = dist(p, *onde(d, "praia")) + q * 0.5; t[s < 12] = 8; alt = np.where(s < 12, 1.05, alt)                                                      # a língua de areia da praia
    s = dist(p, *onde(d, "valmaris")); t[(s < 3.2) | ((s > 6) & (s < 7.4)) | ((s < 12) & (r.valor(p * 40) > 0.86))] = 12
    return t, alt, np.where(r.fbm((p + 30) * np.array([1, 2.1, 1])[:, None, None], 3.0) > 0.60, 1.0, 0.0)


def nocthera(d, p, lon, lat, r):
    rel = r.fbm(p, 2.4, 6); cr = r.crista(p + 7, 3.2, 4); alt = rel * 1.3 + cr * 0.9
    t = np.where(rel > 0.49, 2, 1); t[cr > 0.80] = 3; t[(cr > 0.86) & (rel > 0.46)] = 2; t[(rel < 0.40)] = 4
    s = dist(p, *onde(d, "cidadela")); luz = r.valor(p * 44); t[(s < 13) & (luz > 0.80)] = 12; t[s < 2.4] = 12; t[(luz > 0.93) & (rel > 0.5)] = 12
    a = dist(p, *onde(d, "invertido")) + (r.fbm(p + 4, 6) - 0.5) * 16; t[a < 16] = 5; t[a < 11] = 6; t[(a < 24) & (r.crista(p + 1, 5, 2) > 0.90)] = 5   # o abismo
    g = dist(p, *onde(d, "lago")) + (r.fbm(p + 6, 6) - 0.5) * 9; t[g < 13] = 2; t[g < 11] = 4; t[(g < 10) & (r.crista(p + 8, 9, 2) > 0.86)] = 2; alt = np.where(g < 11, 0.9, alt)      # o lago liso, com as rachaduras
    return t, alt, np.where((r.fbm((p + 12) * np.array([1, 1.7, 1])[:, None, None], 2.6) > 0.585) & (s > 9) & (a > 14) & (g > 14), 1.0, 0.0)


def aureon(d, p, lon, lat, r):
    q = p + 0.13 * (np.stack([r.fbm(p + k * 9, 3, 4) for k in range(3)]) - 0.5); ids, borda = placas(q, 26, 21); sorte = np.random.RandomState(2).rand(26)
    veio = r.crista(p + 5, 3, 4); alt = r.fbm(p, 4) * 0.8 + sorte[ids] * 0.35; t = np.where(sorte[ids] > 0.62, 2, 1); t[veio > 0.87] = 3
    t[borda < 0.060] = 4; t[borda < 0.030] = 12                             # as emendas de ouro (kintsugi)
    o = dist(p, *onde(d, "olimpo")) + (r.fbm(p + 4, 7) - 0.5) * 14; t[o < 13] = 5; t[(o < 13) & (r.crista(p + 2, 7, 3) > 0.76)] = 6; alt = np.where(o < 13, alt + r.crista(p + 2, 7, 3), alt)
    s = dist(p, *onde(d, "orbe")); t[(s > 5) & (s < 6.6)] = 12; t[s < 2] = 12
    f_ = dist(p, *onde(d, "feira")); t[(f_ < 13) & (r.valor(p * 40 + 5) > 0.80)] = 12; t[f_ < 2] = 12                                              # as lanternas da feira
    j_ = dist(p, *onde(d, "astrolabios")) + (r.fbm(p + 6, 8) - 0.5) * 6; t[j_ < 9] = 7; t[(j_ < 8) & (r.valor(p * 34 + 3) > 0.84)] = 12; t[j_ < 1.6] = 12           # o jardim, com as árvores de latão
    return t, alt, np.where((np.sin(lat * 9 + r.fbm(p + 2, 2.5) * 7) * 0.13 + r.fbm((p + 40) * np.array([1, 2.6, 1])[:, None, None], 3) > 0.605) & (o > 12) & (s > 8), 1.0, 0.0)


CORES = {
    "ruina": {1: "160f2c 2a2148 443762 5f5180 7e6f9c 9f92b6 c2b6cc e4dcdc", 2: "10182c 163038 1f4a44 2f6a4c 4a8a50 74a858 a4c468 d4de8e",
              3: "1e1030 3a1c42 5e2c4e 88425a ae6060 ce8868 e6b27c f6dca4", 4: "24122c 4a2234 78383a a4543c c87a48 e2a45c f2cc82 fdeeb8",
              5: "0e0820 1a1034 2a1c4e 40306c 5c488e 7c64ae a088cc ccb8ea", 12: "b05a2c c8702e dc8a36 eca448 f6be62 fcd684 feeaae fff8dc",
              13: "0a0418 120828 1c0e3c 2a1656 3c2076 542e9a 7044be 9464de", 14: "4a1e96 6a30c0 8a48e0 a868f4 c48cff dcb2ff f0d8ff ffffff",
              15: "140c28 241a40 3a2e5c 56487a 766898 988cb4 bcb0cc e0d8e0"},
    "ossara": {1: "2c1430 54243a 86403e b4643e d88c48 eeb45e fad484 fff0b8", 2: "24102e 46203a 723440 9c503e c0743f da9a4e eebc6c fadc98",
               3: "1a0c28 341832 54263a 763a3e 965442 b2744e ca9866 e0bc88", 4: "1c1c38 2c3a56 446074 648890 8caca4 b2c8b2 d4dec2 f2f2dc",
               5: "2a2444 4c4660 746c78 9c9288 c0b698 dcd2ae eee6c8 fdf8e6", 12: "2f8c94 3aa8a6 4cc2b4 6ad8c0 92e8cc bcf4da dcfcea ffffff",
               15: "3a1c38 643246 94504c be7654 dc9e68 f0c288 fadfb0 fff4da"},
    "karvan": {1: "200a24 44122c 74202e a4362e cc5434 e87c44 f8a660 ffd090", 2: "1a0822 360e2a 5c1a2e 86292e ae402e ce6038 e6874a f6b06c",
               3: "140618 260a22 3e102a 5a1a2e 782830 963c36 b45840 d07c54", 4: "2a0e28 54202e 883830 ba5a38 dc824a f2aa66 fcce8e fff0c0",
               5: "0c0414 16061c 240a24 360f2a 4a1830 622438 7e3642 9e5050", 6: "3a2040 643a54 94606a be8c86 dcb4a4 eed4c2 f8eadc ffffff",
               12: "e08a2a eca038 f4b64c f9ca66 fcdc86 feeaa8 fff5cc ffffff", 14: "2a1430 4a2440 6e3a4e 965a5e ba8070 d6a888 eaccaa f8ead0",
               15: "42203a 6e384a 9c585a c4806e dea68a eec6a8 f8e0c8 fff4e6"},
    "selvara": {1: "060c2c 0a1a46 0f2e64 164884 2068a2 348cbe 5cb2d6 9adcee", 2: "08183a 0e2e58 164c78 207294 3098ac 50bcc0 86dcd2 c4f6ea",
                3: "0a1430 102a3c 184644 22643e 38843e 60a448 94c25c d0e08a", 4: "281430 4e2834 7c4634 aa6c34 d09840 ecc256 fadf84 fff6c4",
                5: "141632 262c4a 3e4862 5a687a 7c8a92 a0aeac c4cec4 e8ecde", 6: "2a3468 465a92 6c88b8 98b4d4 bed4e6 dceaf2 f2f8fa ffffff",
                7: "1c0a3a 34145a 541f7c 7a309c a24ab8 c86ccc e698dc fac8ec", 8: "2c2440 54444e 846a58 b09266 d2b67c e8d29a f6e8bc fffae0",
                9: "0a1230 0e2438 143c3e 1c563c 2c723a 4a9040 78ac50 b0cc74", 12: "28a0d0 38bade 50d0e6 74e2ec 9ceef0 c0f8f4 e0fefa ffffff",
                15: "283668 485c94 7488ba a0b4d6 c6d6ea e2ecf6 f6fafd ffffff"},
    "nocthera": {1: "070818 0e1028 161c3c 202a50 2e3c66 40527e 586e98 7a92b4", 2: "141c40 26345e 3e5480 5a78a2 7e9cc0 a4c0d8 ccdeec f2faff",
                 3: "0a0c20 141832 1e2646 2c385c 3e4e74 56698c 7488a4 9aaec0", 4: "06142c 0a2440 103a56 18546e 267488 3e98a0 68bab6 a4dcd0",
                 5: "05040e 0a0818 110e24 1a1632 262042 342e54 484268 62607e", 6: "020208 04040c 070612 0b0a1a 100e24 181430 221e3e 2e2a4e",
                 12: "1a9a5c 26b468 38cc76 54e088 7ceea0 a8f8bc d0ffd8 ffffff", 15: "121230 20224a 323664 4a507e 687098 8a92b0 b0b8cc d8dee8"},
    "aureon": {1: "30203e 5a4056 886a70 b09688 d0bca2 e8dabe f8eed8 ffffff", 2: "3a1c3c 6a3a50 9a6064 c08a7a dcb296 eed2b6 f9e8d4 fffaf0",
               3: "382438 604248 8c6a54 b4925e d0b276 e6ce98 f5e6c0 fffbe8", 4: "2e1430 5a2c30 8c4e2c b67630 d8a040 eec45e fae08c fff6c8",
               5: "242848 40486e 646e92 8e98b2 b4bccc d4d8de ecece8 ffffff", 6: "4a5690 7484b4 a0b0d0 c6d2e4 e0e8f0 f2f6f8 ffffff ffffff", 7: "10283a 1a4048 285c54 3e7c60 64a070 94c088 c8dca4 f0f0cc",
               12: "d88a28 e6a034 f0b444 f8c85c fcda7c fee8a4 fff4cc ffffff", 15: "5a4878 8a7098 b498ae d6bcc0 ecd8d0 f8ece2 fffaf4 ffffff"},
}


def gerar(d, pasta):
    f = {"ruina": ruina, "ossara": ossara, "karvan": karvan, "selvara": selvara, "nocthera": nocthera, "aureon": aureon}[d["id"]]
    r = Ruido(sum(map(ord, d["id"])))
    for (suf, w, h) in [("", 512, 256), ("_p", 176, 88)]:
        p, lon, lat = esfera(w, h); t, alt, nuv = f(d, p, lon, lat, r)
        # relevo: luz vindo do alto à esquerda, medida pela diferença de altura para o vizinho daquele lado
        viz = np.roll(alt, 1, 1) * 0.5 + np.vstack([alt[:1], alt[:-1]]) * 0.5; g = np.clip(128 + (alt - viz) * (900 if suf == "" else 420), 0, 255)
        img = np.stack([t * 16 + 8, g, np.where(nuv > 0.5, 255, 0), np.full(t.shape, 255)], -1).astype(np.uint8)
        Image.fromarray(img, "RGBA").save(os.path.join(pasta, d["id"] + suf + ".png"), optimize=True)
    pal = np.zeros((16, 8, 4), np.uint8); pal[..., 3] = 255
    for k, c in CORES[d["id"]].items(): pal[k, :, :3] = rampa(c)
    Image.fromarray(pal, "RGBA").save(os.path.join(pasta, d["id"] + "_cores.png"))


def ceu(pasta):
    """fundo do mapa: noite violeta com nebulosa em pontilhado e estrelas"""
    w, h = 480, 270; r = Ruido(77); x, y = np.meshgrid(np.arange(w), np.arange(h)); p = np.stack([x / 150, y / 150, x * 0 + 2.5])
    v = r.fbm(p, 2.2, 6) + 0.18 * np.exp(-((y - 135 + (x - 240) * 0.22) / 62.0) ** 2); v2 = r.fbm(p + 9, 1.6, 5)
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0; b = bay[y % 4, x % 4]
    ra = np.array(rampa("07050f 0a0716 0f0a20 150e2c 1e133a 2a1a4c 3a2460 502f74")); rb = np.array(rampa("07050f 080a18 0a1022 0d182e 12223c 182e4c 203c5e 2a4e72"))
    i = np.clip(np.floor((v - 0.36) * 17 + b), 0, 7).astype(int); im = np.where((v2 > 0.52 + (b - 0.5) * 0.08)[..., None], ra[i], rb[i])
    rs = np.random.RandomState(4)
    for k in range(260):
        a, c = rs.randint(w), rs.randint(h); im[c, a] = [[70, 60, 110], [120, 110, 160], [200, 190, 230]][min(2, int(rs.rand() ** 2 * 3))]
    Image.fromarray(im.astype(np.uint8), "RGB").save(os.path.join(pasta, "ceu.png"), optimize=True)


if __name__ == "__main__":
    pasta = sys.argv[1]; os.makedirs(pasta, exist_ok=True); so = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    for d in DADOS:
        if so is None or d["id"] in so: gerar(d, pasta); print("OK", d["id"])
    if so is None: ceu(pasta)
