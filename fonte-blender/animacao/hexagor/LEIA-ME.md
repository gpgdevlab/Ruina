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
| `retrato.py` | Retratos da escolha, do placar e da tela VS. |

Ordem: `hexagor_build.py` → `anima.py` → `transforma.py` → `pixel_render.py` → `brilho.py` → `pixelB_pack.py` → `furtivo.py`.
A transformação é renderizada com `--largo 12x5.2`, porque as feras vêm de fora da tela.

A lâmina é comprida: golpe com ela esticada para a frente alcança quase o dobro do resto do elenco. Mudou a pose? Meça com
`tools/medir_acerto.tscn` antes de aceitar.

## Skins que mudam o robô
`../../modelagem/hexagor_formas.py` tem outras seis feras para o mesmo esqueleto: `fossil`, `enxame`, `mare` e `hidra`. Os ossos, as poses e o comprimento
da espada são os de sempre, então o golpe não muda. Monta com `hexagor_build.py <vaelor.blend> <saida.blend> fossil` e segue a mesma ordem.
O `vaelor.blend` tem de ser o de antes da remodelagem dele (no histórico do git), porque a espada foi medida por aquele.
