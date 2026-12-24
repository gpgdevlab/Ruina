# Efeitos dos especiais modelados

Modelados em 3D por conta (sem Blender, só numpy e Pillow) e gravados em pixel, do mesmo tamanho dos lutadores.

| Arquivo | O que faz | Quem desenha no jogo | Tempo |
|---|---|---|---|
| `forma.py` | peças básicas (tubo, bola, aro, caixa, cristal, corda), luz, contorno e a montagem da folha: serve para todos | | |
| `odrane.py` | mãos e braços, água, âncora e corrente, nas cores de cada roupa | `scripts/esp_odrane.gd` | 25 s |
| `morrowen.py` | cinco raízes torcidas (retas: o jogo dobra pela curva do golpe) e o pé que rasga o chão | `scripts/esp_morrowen.gd` | 6 s |
| `vessra.py` | o verme da areia: sobe, morde e volta | `scripts/esp_vessra.gd` | 60 s |
| `ysolde.py` | o portão e a versão acesa | `scripts/esp_ysolde.gd` | 8 s |
| `crysse.py` | o cristal, com quatro estados de rachadura, e as lascas do pé | `scripts/fx_especiais.gd` | 5 s |
| `grael.py` | o sino, um quadro por runa acesa, e a cúpula em forma de sino | `scripts/esp_grael.gd` | 6 s |
| `thallow.py` | o portal: abre, gira e incha quando engole um tiro | `scripts/esp_thallow.gd` | 10 s |
| `vespera.py` | o eclipse que nasce, arde e se apaga | `scripts/esp_vespera.gd` | 10 s |
| `kessa.py` | o grilhão que fecha no rival, os elos e a garra da corrente | `scripts/esp_kessa.gd` | 10 s |
| `ogrum.py` | a bigorna (uma por roupa, do frio ao vermelho) e o vapor | `scripts/esp_ogrum.gd` | 20 s |
| `iskra.py` | os três ancestrais, inteiros e virando pó, e os braços em pedaços | `scripts/esp_iskra.gd` | 15 s |

`python morrowen.py ../../../assets/morrowen/pixel` refaz `efeitos.png` e `efeitos.json` (o mesmo vale para os outros; Odrane refaz também a folha de cada roupa).
Para olhar antes de gravar: `python iskra.py x ancia,guerreiro prova.png`.

No jogo, `scripts/folha_esp.gd` lê a folha e desenha: `quadro` (inteiro ou cortado por altura, para nascer do chão) e `tira` (dobra um desenho reto por uma curva: raiz, braço).
O desenho não decide o golpe: a caixa de acerto está nos `esp_*.gd` e não olha para a imagem. Se mudar o tamanho de um, confira o outro.
Tempos ligados ao jogo: `maos()` de Odrane acompanha `MAOS_ACERTO`; `estado()` do verme acompanha as fases de `devorador()`.
