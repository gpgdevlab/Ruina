# HEXAGOR

Lutador feito de seis feras robóticas: grifo (tronco, cabeça e asas), pantera (braço da espada), Aurilo (punho esquerdo),
Abissal (perna de trás), Brasenho (perna da frente) e Caudalume (fitas das costas).

Parte das poses de base (apanhar, defender, pular, cair) vem de `../novos_20_12/golpes_vaelor.py`: o esqueleto é o mesmo.

| Arquivo | O que faz |
|---|---|
| `golpes_hexagor.py` | Poses dos golpes, mandíbulas e as peças da entrada. |
| `anima.py` | Põe as poses no modelo de `../../modelagem/hexagor_build.py`. |
| `transforma.py` | Abertura da partida: as seis feras inteiras chegam, se dobram e se encaixam. |
| `brilho.py` | Faixa de luz que varre a armadura no fim da transformação. Rodar **uma vez**, depois do render e antes do atlas. |
| `punho.py` | O punho que voa no Punho Aurilo. |
| `furtivo.py` | Skin MODO FURTIVO: pinta de novo os mesmos quadros, com outra paleta. Refazer sempre que o atlas mudar. |
| `formas_folhas.py` | Skins que mudam o robô: pinta, empacota e grava folha, punho e retratos. |
| `cores_formas.py` | As cores dessas skins para quem roda fora do Blender. |
| `retrato.py` | Retratos da escolha, do placar e da tela VS. |

Ordem: `hexagor_build.py` → `anima.py` → `transforma.py` → `pixel_render.py` → `brilho.py` → `pixelB_pack.py` → `furtivo.py`.
A transformação é renderizada com `--largo 12x5.2`, porque as feras vêm de fora da tela.

A lâmina é comprida: golpe com ela esticada para a frente alcança quase o dobro do resto do elenco. Mudou a pose? Meça com
`tools/medir_acerto.tscn` antes de aceitar.

## Skins que mudam o robô
`../../modelagem/hexagor_formas.py` tem outras seis feras para o mesmo esqueleto: `fossil`, `enxame`, `mare` e `hidra`. Os ossos, as poses e o comprimento
da espada são os de sempre, então o golpe não muda. O `vaelor.blend` de base tem de ser o de antes da remodelagem dele (no histórico do git),
porque a espada foi medida por aquele.

1. `hexagor_build.py <vaelor.blend> m.blend fossil` → `anima.py m.blend f.blend` → `transforma.py ../../modelagem/hexagor_build.py <vaelor.blend> f.blend t.blend fossil`.
2. `pixel_render.py` com `--nopack 1`: as ações de `f.blend` em `r/c1`, `r/c2`... e a `transforma` de `t.blend` em `r/t0`, `r/t1`... (dá para dividir e rodar junto). `punho.py` em `r/pun`, `retrato.py` em `r/ret`.
3. `formas_folhas.py fossil r ../../../assets <pasta de trabalho>`: já aplica o brilho do fim da transformação e copia os ossos e os eventos da folha normal.
4. Desenhos do VS e do fim: `../../desenho/gera.sh <python> <pasta com hexagor_fossil.blend> <guias> hexagor:fossil`.

No jogo: `scripts/skins.gd` (lista), `LUZES` em `scripts/esp_hexagor.gd` (cor dos golpes) e `"skins"` em `scripts/dados_hexagor.gd` e `data/historia.json` (textos).

O pé de cada forma tem um tamanho, e na ponta do pé o corpo sobe para não furar o chão. `formas_folhas.py` desce o desenho até 3 px para casar com os ossos e reprova se a pose
for outra ou se sobrar mais de 9,5 px de altura.
