"""Desenha a letra do jogo e grava assets/fontes/templo.ttf. Precisa de fonttools.

    python letra.py ../assets/fontes/templo.ttf

Cada letra é um desenho de 7 linhas (9 quando desce da linha, mais 3 de acento). Um quadradinho vale 100 unidades e a letra inteira mede 1100:
no tamanho 11 ela sai com um ponto da tela por quadradinho, e no 22, com dois.
"""
import sys

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

L = {}


def poe(nomes, *linhas):
    """Várias letras lado a lado, separadas por espaço em cada linha."""
    colunas = [l.split() for l in linhas]
    for i, n in enumerate(nomes.split()):
        L[n] = [c[i] for c in colunas]


poe("A B C D E F G",
    ".###. ####. .###. ####. ##### ##### .###.",
    "#...# #...# #...# #...# #.... #.... #...#",
    "#...# #...# #.... #...# #.... #.... #....",
    "##### ####. #.... #...# ####. ####. #.###",
    "#...# #...# #.... #...# #.... #.... #...#",
    "#...# #...# #...# #...# #.... #.... #...#",
    "#...# ####. .###. ####. ##### #.... .###.")
poe("H I J K L M N",
    "#...# ### ..### #...# #.... #...# #...#",
    "#...# .#. ...#. #..#. #.... ##.## ##..#",
    "#...# .#. ...#. #.#.. #.... #.#.# #.#.#",
    "##### .#. ...#. ##... #.... #.#.# #.#.#",
    "#...# .#. ...#. #.#.. #.... #...# #..##",
    "#...# .#. #..#. #..#. #.... #...# #...#",
    "#...# ### .##.. #...# ##### #...# #...#")
poe("O P Q R S T U",
    ".###. ####. .###. ####. .#### ##### #...#",
    "#...# #...# #...# #...# #.... ..#.. #...#",
    "#...# #...# #...# #...# #.... ..#.. #...#",
    "#...# ####. #...# ####. .###. ..#.. #...#",
    "#...# #.... #.#.# #.#.. ....# ..#.. #...#",
    "#...# #.... #..#. #..#. ....# ..#.. #...#",
    ".###. #.... .##.# #...# ####. ..#.. .###.")
poe("V W X Y Z",
    "#...# #...# #...# #...# #####",
    "#...# #...# #...# #...# ....#",
    "#...# #...# .#.#. .#.#. ...#.",
    "#...# #.#.# ..#.. ..#.. ..#..",
    "#...# #.#.# .#.#. ..#.. .#...",
    ".#.#. ##.## #...# ..#.. #....",
    "..#.. #...# #...# ..#.. #####")
poe("a b c d e f",
    ".... #... .... ...# .... .##",
    ".... #... .... ...# .... #..",
    ".##. ###. .### .### .##. ###",
    "...# #..# #... #..# #..# #..",
    ".### #..# #... #..# #### #..",
    "#..# #..# #... #..# #... #..",
    ".### ###. .### .### .### #..")
poe("g h i j k l m",
    ".... #... # .# #... #. .....",
    ".... #... . .. #... #. .....",
    ".### ###. # .# #..# #. ####.",
    "#..# #..# # .# #.#. #. #.#.#",
    "#..# #..# # .# ##.. #. #.#.#",
    "#..# #..# # .# #.#. #. #.#.#",
    ".### #..# # .# #..# .# #.#.#",
    "...# .... . .# .... .. .....",
    ".##. .... . #. .... .. .....")
poe("n o p q r s t",
    ".... .... .... .... ... .... .#.",
    ".... .... .... .... ... .... .#.",
    "###. .##. ###. .### #.# .### ###",
    "#..# #..# #..# #..# ##. #... .#.",
    "#..# #..# #..# #..# #.. .##. .#.",
    "#..# #..# #..# #..# #.. ...# .#.",
    "#..# .##. ###. .### #.. ###. .##",
    ".... .... #... ...# ... .... ...",
    ".... .... #... ...# ... .... ...")
poe("u v w x y z",
    ".... ..... ..... .... .... ....",
    ".... ..... ..... .... .... ....",
    "#..# #...# #.#.# #..# #..# ####",
    "#..# #...# #.#.# #..# #..# ...#",
    "#..# #...# #.#.# .##. #..# .##.",
    "#..# .#.#. #.#.# #..# #..# #...",
    ".### ..#.. .#.#. #..# .### ####",
    ".... ..... ..... .... ...# ....",
    ".... ..... ..... .... .##. ....")
poe("0 1 2 3 4 5 6 7 8 9",
    ".##. .# .##. .##. ...# #### .##. #### .##. .##.",
    "#..# ## #..# #..# ..## #... #... ...# #..# #..#",
    "#..# .# ...# ...# .#.# ###. #... ...# #..# #..#",
    "#..# .# ..#. .##. #..# ...# ###. ..#. .##. .###",
    "#..# .# .#.. ...# #### ...# #..# ..#. #..# ...#",
    "#..# .# #... #..# ...# #..# #..# .#.. #..# ...#",
    ".##. .# #### .##. ...# .##. .##. .#.. .##. .##.")
poe(". , : ; ! ? ( ) / · \" ' - + = % * # & …",
    ". .. . .. # .##. .# #. ...# . #.# # ... ... ... #...# ... ..... .##.. .....",
    ". .. . .. # #..# #. .# ...# . #.# # ... ... ... #..#. #.# .#.#. #..#. .....",
    ". .. # .# # ...# #. .# ..#. . ... . ... .#. ### ...#. .#. ##### .##.. .....",
    ". .. . .. # ..#. #. .# ..#. # ... . ### ### ... ..#.. #.# .#.#. .##.# .....",
    ". .. . .. # .#.. #. .# .#.. . ... . ... .#. ### .#... ... ##### #..#. .....",
    ". .# # .# . .... #. .# .#.. . ... . ... ... ... .#..# ... .#.#. #..#. .....",
    "# .# . .# # .#.. .# #. #... . ... . ... ... ... #...# ... ..... .##.# #.#.#",
    ". #. . #. . .... .. .. .... . ... . ... ... ... ..... ... ..... ..... .....")
poe("“ ” ‘ ’ – — [ ] < > × ◆ ª º _ |",
    "#.#. .#.# #. .# .... ..... ## ## ... ... ..... ..#.. ### ### .... #",
    "#.#. .#.# #. .# .... ..... #. .# ..# #.. ..... .###. #.# #.# .... #",
    "#.#. #.#. .. #. .... ..... #. .# .#. .#. #.#.. ##### ### ### .... #",
    ".... .... .. .. #### ##### #. .# #.. ..# .#... .###. ... ... .... #",
    ".... .... .. .. .... ..... #. .# .#. .#. #.#.. ..#.. ### ### .... #",
    ".... .... .. .. .... ..... #. .# ..# #.. ..... ..... ... ... .... #",
    ".... .... .. .. .... ..... ## ## ... ... ..... ..... ... ... #### #")

# acento: linhas de cima para baixo, encaixadas em cima da letra
SINAL = {"´": ["..#", ".#."], "`": ["#..", ".#."], "^": [".#.", "#.#"], "~": [".#.#", "#.#."], "¨": ["#.#", "..."]}
COM = {"´": "áéíóúÁÉÍÓÚ", "`": "àÀ", "^": "âêôÂÊÔ", "~": "ãõÃÕñ", "¨": "üÜ"}
SEM = dict(zip("áéíóúÁÉÍÓÚàÀâêôÂÊÔãõÃÕñüÜ", "aeıouAEIOUaAaeoAEOaoAOnuU"))
L["ı"] = [".", ".", "#", "#", "#", "#", "#"]
for sinal, letras in COM.items():
    for x in letras:
        base = L[SEM[x]]
        larg = max(len(base[0]), len(SINAL[sinal][0]))
        meio = lambda l: (l := "." * ((larg - len(l)) // 2) + l) + "." * (larg - len(l))
        corpo = [meio(l) for l in base]
        s = [meio(l) for l in SINAL[sinal]]
        if x.isupper():
            L[x] = s + ["." * larg] + corpo
        else:
            L[x] = s + ["." * larg] + corpo[2:]
for x, b in (("ç", "c"), ("Ç", "C")):
    w = len(L[b][0])
    L[x] = L[b] + [("." * (w // 2) + "#").ljust(w, "."), ("." * (w // 2 - 1) + "#").ljust(w, ".")]


def desenha(linhas, topo):
    """Uma tira por fileira de quadradinhos. `topo`: quantas linhas acima da base começa."""
    p = TTGlyphPen(None)
    for i, l in enumerate(linhas):
        y, x = (topo - i) * 100, 0
        while x < len(l):
            if l[x] == "#":
                f = x
                while f < len(l) and l[f] == "#":
                    f += 1
                for k, q in enumerate([(x * 100, y - 100), (x * 100, y), (f * 100, y), (f * 100, y - 100)]):
                    (p.moveTo if k == 0 else p.lineTo)(q)
                p.closePath()
                x = f
            else:
                x += 1
    return p.glyph()


def grava(para):
    nomes, mapa, glifos, larguras = [".notdef", "space"], {32: "space", 160: "space"}, {}, {}
    glifos[".notdef"], glifos["space"] = desenha(["###", "#.#", "#.#", "#.#", "###"], 5), TTGlyphPen(None).glyph()
    larguras[".notdef"], larguras["space"] = (400, 0), (300, 0)
    for x, linhas in L.items():
        n = f"uni{ord(x):04X}"
        nomes.append(n)
        mapa[ord(x)] = n
        assert len({len(l) for l in linhas}) == 1, f"{x}: linhas de tamanhos diferentes {linhas}"
        # o acento fica um quadradinho solto da letra, senão vira borrão
        topo = 7 + (x in SEM) * (3 if x.isupper() else 1)
        glifos[n] = desenha(linhas, topo)
        larguras[n] = (len(linhas[0]) * 100 + 100, min([l.index("#") * 100 for l in linhas if "#" in l]))
    b = FontBuilder(1100, isTTF=True)
    b.setupGlyphOrder(nomes)
    b.setupCharacterMap(mapa)
    b.setupGlyf(glifos)
    b.setupHorizontalMetrics(larguras)
    b.setupHorizontalHeader(ascent=900, descent=-200)
    b.setupNameTable({"familyName": "Templo", "styleName": "Regular"})
    b.setupOS2(sTypoAscender=900, sTypoDescender=-200, usWinAscent=900, usWinDescent=200, sxHeight=500, sCapHeight=700)
    b.setupPost()
    b.save(para)
    print(len(nomes), "letras")


grava(sys.argv[1])
