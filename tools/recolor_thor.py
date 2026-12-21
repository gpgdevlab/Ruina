"""Gera as artes do THOR a partir das do OGRUM, trocando a paleta (o corpo e as animações são os mesmos).

    python3 tools/recolor_thor.py          (roda da raiz do projeto)

Paleta da referência: pele clara, couro marrom e bronze (o cabelo, a barba, a capa e o martelo são desenhados
por código em scripts/esp_thor.gd, presos aos ossos).
- Pedra -> pele; veias de lava -> somem na pele; avental -> couro; aço -> bronze; recorte violeta -> luz quente.
Cores fora do mapa (os retratos têm outras) seguem uma regra pelo tom, em trocar().
"""
import colorsys
import json
import os
import shutil

from PIL import Image

MAPA = {
    # pedra -> pele clara (rampa de sombra até o realce)
    # (a pedra tem muito ruído entre os tons do meio: aqui eles ficam próximos, para a pele não parecer barro)
    (5, 4, 9): (24, 10, 10), (9, 8, 13): (40, 18, 16), (14, 13, 20): (88, 48, 40), (28, 27, 38): (164, 108, 86),
    (48, 46, 62): (184, 128, 102), (76, 72, 92): (210, 156, 128), (116, 110, 132): (234, 190, 160),
    # veias de lava -> somem na pele (só o brilho mais forte vira realce)
    (64, 12, 2): (120, 72, 58), (98, 22, 4): (164, 108, 86), (150, 36, 8): (174, 118, 94),
    (226, 92, 14): (184, 128, 102), (255, 170, 40): (198, 142, 114), (255, 236, 150): (210, 156, 128),
    # avental -> couro marrom (mais quente e um pouco avermelhado)
    (22, 9, 4): (24, 10, 6), (31, 14, 7): (36, 16, 9), (44, 22, 12): (56, 26, 14), (78, 42, 20): (92, 44, 22),
    (118, 68, 32): (132, 70, 34), (158, 102, 52): (168, 104, 54), (196, 140, 80): (206, 146, 86),
    # braçadeira de aço -> bronze
    (7, 8, 12): (18, 10, 4), (12, 14, 18): (28, 16, 6), (20, 22, 28): (42, 24, 8), (44, 48, 56): (84, 52, 18),
    (78, 84, 96): (132, 88, 30), (126, 132, 144): (186, 138, 54), (192, 196, 206): (240, 206, 116),
    # luz de recorte violeta -> luz quente do céu (laranja)
    (141, 114, 198): (236, 158, 96), (159, 135, 216): (248, 184, 118), (164, 136, 211): (246, 182, 120),
    (170, 124, 184): (226, 150, 98),
}


def _hsv(c):
    return colorsys.rgb_to_hsv(*[x / 255.0 for x in c])


def _rgb(h, s, v):
    return tuple(int(round(x * 255)) for x in colorsys.hsv_to_rgb(h, s, v))


def trocar(c):
    """Cor do mapa ou, nos retratos (pintados com outras cores), uma regra pelo tom."""
    if c in MAPA:
        return MAPA[c]
    h, s, v = _hsv(c)
    deg = h * 360.0
    if 8.0 <= deg <= 58.0 and s > 0.35 and v < 0.6:
        return c   # couro: já é marrom
    if 8.0 <= deg <= 58.0 and s > 0.35:
        return _pele(v * 0.72)   # brilho de lava: some no tom médio da pele
    return _pele(v)   # pedra e brilho de lava -> pele, pelo brilho


PELE = [(0.0, (22, 10, 10)), (0.15, (58, 30, 28)), (0.3, (96, 54, 46)), (0.5, (160, 104, 84)),
        (0.7, (204, 150, 122)), (0.9, (232, 190, 160)), (1.0, (246, 214, 188))]


def _pele(v):
    for (v0, c0), (v1, c1) in zip(PELE, PELE[1:]):
        if v <= v1:
            k = (v - v0) / (v1 - v0)
            return tuple(int(round(a + (b - a) * k)) for a, b in zip(c0, c1))
    return PELE[-1][1]


def recolorir(de, para):
    im = Image.open(de).convert("RGBA")
    px = im.load()
    cache = {}
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            if (r, g, b) not in cache:
                cache[(r, g, b)] = trocar((r, g, b))
            px[x, y] = cache[(r, g, b)] + (a,)
    os.makedirs(os.path.dirname(para), exist_ok=True)
    im.save(para)
    print("ok", para)


def main():
    o, t = "assets/ogrum/pixel", "assets/thor/pixel"
    recolorir(f"{o}/ogrum_0.png", f"{t}/thor_0.png")
    shutil.copy(f"{o}/ogrum.json", f"{t}/thor.json")
    # passinho (easter egg): mesma folha extra, mesma paleta
    recolorir(f"{o}/extra/ogrum_passinho_0.png", f"{t}/extra/thor_passinho_0.png")
    with open(f"{o}/extra/ogrum_passinho.json", encoding="utf-8") as f:
        txt = f.read()
    with open(f"{t}/extra/thor_passinho.json", "w", encoding="utf-8") as f:
        f.write(txt.replace("ogrum", "thor"))
    for n in (24, 32, 64, 96):
        recolorir(f"assets/retratos/ogrum_{n}.png", f"assets/retratos/thor_{n}.png")
    # alcance dos golpes: o corpo é o mesmo
    with open("data/alcance_golpes.json", encoding="utf-8") as f:
        alc = json.load(f)
    alc["THOR"] = alc["OGRUM"]
    fim = "\n" if open("data/alcance_golpes.json", encoding="utf-8").read().endswith("\n") else ""
    with open("data/alcance_golpes.json", "w", encoding="utf-8") as f:
        f.write(json.dumps(alc, indent="\t", ensure_ascii=False) + fim)
    print("alcance THOR copiado do OGRUM")


if __name__ == "__main__":
    main()
