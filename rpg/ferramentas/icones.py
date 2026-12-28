"""Os ícones que nasceram já em pixel, sem modelo por trás. Roda da raiz do jogo: python3 ferramentas/icones.py"""
from PIL import Image
COR = {"#": "120c18", "e": "5a3a2a", "b": "7e5638", "o": "a8794a", "l": "d0a878", "c": "f4d8c0", "y": "f7bd6a", "a": "e08a50", "v": "8f4448", "w": "d6e6da", "g": "58b48c", "f": "4c7a44", "s": "8fb4c4", "k": "5a7a9e", "r": "c42818", "p": "c0b0ac", "d": "3a3040", "m": "66606c"}
D = {}
D["unguento"] = """
......####......
.....#wwww#.....
....#wccccw#....
...##########...
..#lvvvvvvvvo#..
..#lvyvvvvyvo#..
...##########...
..#gwwgggggggf#.
.#gwwggggggggff#
.#ggggggggggfff#
.#bbbbbbbbbbbbe#
.#oolboooboobbe#
.#oobboobboobee#
.#obooboobobbee#
..#bbbbbbbbbee#.
...##########...
"""
D["favo"] = """
................
....########....
..##yyaayyaa##..
.#yyccyyccyyaa#.
.#ycbbccbbccya#.
#yybaabyabbyya#.
#ycbaaccbabcca#.
#aabbbyybbbyya#.
.#ccyyaabbccya#.
.#ybbccbaabyaa#.
.#abaabyabbyya#.
..#bbbyyccyaa#..
..#aaaaaaaaa#...
...##a#a#####...
....#y##y#......
.....#..#.......
"""
D["cuia"] = """
.....w...w......
....w...w.......
.....w...w......
....w...w.......
................
..############..
.#offffgfffffo#.
#loffgffffgffob#
#lloooooooooobb#
#llvvlvvlvvlvbb#
.#loooooooooob#.
.#lloooooooobb#.
..#lloooooobb#..
...#ooooobbb#...
....########....
................
"""
def faz(nome, texto):
    linhas = [l for l in texto.split("\n") if l]
    assert len(linhas) == 16 and all(len(l) == 16 for l in linhas), (nome, [len(l) for l in linhas])
    im = Image.new("RGBA", (18, 18))
    for y, l in enumerate(linhas):
        for x, c in enumerate(l):
            if c != ".":
                im.putpixel((x + 1, y + 1), tuple(bytes.fromhex(COR[c])) + (255,))
    im.save(f"assets/icones/{nome}.png")
if __name__ == "__main__":
    [faz(n, t) for n, t in D.items()]
