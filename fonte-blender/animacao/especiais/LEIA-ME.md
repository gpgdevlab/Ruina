# Efeitos dos especiais modelados

Mãos, água, âncora e corrente de Odrane são modeladas em 3D por conta (sem Blender) e saem em pixel, do mesmo tamanho dos lutadores.

| Arquivo | O que faz |
|---|---|
| `forma.py` | peças básicas (tubo, bola, aro, caixa), luz, contorno e a montagem da folha: serve para outros lutadores |
| `odrane.py` | os efeitos de Odrane e as cores de cada roupa |

`python odrane.py ../../../assets/odrane/pixel` refaz `efeitos.png`, `efeitos.json` e a folha de cada roupa (uns 25 s; precisa de numpy e Pillow).
Para olhar antes de gravar: `python odrane.py x maos,ancora prova.png`. Quem desenha no jogo é `scripts/esp_odrane.gd`.
O tempo das mãos em `maos()` acompanha `MAOS_ACERTO` do jogo: mudou um, mude o outro.
