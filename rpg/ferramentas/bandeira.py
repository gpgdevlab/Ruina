"""Desenha o pano das bandeiras do templo, ponto por ponto: 28 x 32, que é o tamanho dele na tela do jogo (32 pontos por metro).
Só usa cores da paleta fixa (`src/cena.rs`), para o pano sair na tela igual ao que está aqui. Grava assets/bandeira.png."""
import os
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
COR = {"r": "c42818", "v": "7a1420", "o": "e08a50", "O": "f7bd6a", "b": "fff0b8", "m": "5a3a2a", "f": "ff7a2a"}
# metade esquerda; a direita é o espelho. Martelo sobre a chama, com a barra em dentes
METADE = """
vvvvvvvvvvvvvv
vOOOOOOOOOOOOO
vOvvvvvvvvvvvv
vOvrrrrrrrrrrr
vOvrrrrrrrrrrr
vOvrrrrrrrrrro
vOvrrrrrrrrroO
vOvrrrrrrrrroO
vOvrrrrrrrroOO
vOvrrrrrorroOb
vOvrrrrrorooOb
vOvrrrrroooOOb
vOvrrrrrroOOOb
vOvrrrrrrooOOO
vOvrrrrrrroooO
vOvrrvvvvvvvvv
vOvrvOOOOOOOOO
vOvrvOOOOOOOOO
vOvrvooooooooo
vOvrrvvvvvvvoO
vOvrrrrrrrrvoO
vOvrrrrrrrrvoO
vOvrrrrrrrrvoO
vOvrrrrrrrrvoO
vOvrrrrrrrrvvv
vOvrrrrrrrrrrr
vOvrrrrrrrrrrr
vOvvvvvvvvvvvv
vOOOOOOOOOOOOO
vvvvvvvvvvvvvv
rvrvrvrvrvrvrv
rvrvrvrvrvrvrv
""".split()
assert len(METADE) == 32 and all(len(l) == 14 for l in METADE)
img = Image.new("RGB", (28, 32))
for y, l in enumerate(METADE):
    for x, c in enumerate(l + l[::-1]):
        img.putpixel((x, y), tuple(int(COR[c][i:i + 2], 16) for i in (0, 2, 4)))
img.save(f"{AQUI}/../assets/bandeira.png")
