# HEXAGOR

Lutador feito de seis feras robóticas: grifo (tronco, cabeça e asas), pantera (braço da espada), Aurilo (punho esquerdo),
Abissal (perna de trás), Brasenho (perna da frente) e Caudalume (fitas das costas).

Parte das poses de base (apanhar, defender, pular, cair) vem de `../novos_20_12/golpes_vaelor.py`: o esqueleto é o mesmo.

| Arquivo | O que faz |
|---|---|
| `golpes_hexagor.py` | Poses dos golpes, mandíbulas, apoio dos pés no chão e as peças da entrada. |
| `anima.py` | Põe as poses no modelo de `../../modelagem/hexagor_build.py`. |
| `transforma.py` | Abertura da partida: as seis feras inteiras chegam, se dobram e se encaixam. |
| `brilho.py` | Faixa de luz que varre a armadura no fim da transformação (`formas_folhas.py` já aplica). |
| `punho.py` | O punho que voa no Punho Aurilo. |
| `furtivo.py` | Skin MODO FURTIVO: pinta de novo os mesmos quadros, com outra paleta. Refazer sempre que o atlas mudar. |
| `rola.py` | A rolada para trás ao levantar, a partir das poses que já estão no modelo. Serve para a normal e para cada forma. |
| `formas_folhas.py` | Pinta e empacota: `normal` grava a folha, o gancho, a rolada e o MODO FURTIVO; com o nome de uma skin que muda o robô, grava folha, punho e retratos dela. |
| `cores_formas.py` | As cores dessas skins para quem roda fora do Blender. |
| `retrato.py` | Retratos da escolha, do placar e da tela VS. |

Ordem: `hexagor_build.py` → `anima.py` → `transforma.py` → `pixel_render.py` → `formas_folhas.py normal` → `formas_folhas.py` de cada skin.
A transformação é renderizada com `--largo 12x5.2`, porque as feras vêm de fora da tela.

A lâmina é comprida: golpe com ela esticada para a frente alcança quase o dobro do resto do elenco. Mudou a pose? Meça com
`tools/medir_acerto.tscn` antes de aceitar.

## Skins que mudam o robô
`../../modelagem/hexagor_formas.py` tem outras seis feras para o mesmo esqueleto: `fossil`, `enxame`, `mare` e `hidra`. Os ossos, as poses e o comprimento
da espada são os de sempre, então o golpe não muda. O `vaelor.blend` de base tem de ser o de antes da remodelagem dele (`git show e570426:fonte-blender/modelos/vaelor.blend`),
porque a espada foi medida por aquele.

1. `hexagor_build.py <vaelor.blend> m.blend fossil` → `anima.py m.blend f.blend` → `transforma.py ../../modelagem/hexagor_build.py <vaelor.blend> f.blend t.blend fossil`.
2. `pixel_render.py` com `--nopack 1`: as ações de `f.blend` em `r/c1`, `r/c2`... e a `transforma` de `t.blend` em `r/t0`, `r/t1`... (dá para dividir e rodar junto). `punho.py` em `r/pun`, `retrato.py` em `r/ret`.
3. `formas_folhas.py fossil r ../../../assets <pasta de trabalho>`: já aplica o brilho do fim da transformação e copia os ossos e os eventos da folha normal.
4. Desenhos do VS e do fim: `../../desenho/gera.sh <python> <pasta com hexagor_fossil.blend> <guias> hexagor:fossil`.

No jogo: `scripts/skins.gd` (lista), `LUZES` em `scripts/esp_hexagor.gd` (cor dos golpes) e `"skins"` em `scripts/dados_hexagor.gd` e `data/historia.json` (textos).

Mudou alguma pose? Refaça a normal antes: as skins copiam os ossos dela e ganham sozinhas a ação nova. `formas_folhas.py` desce o desenho até 3 px para casar com esses ossos e reprova se a
pose for outra ou se sobrar mais de 9,5 px de altura (só acontece caído, por causa do casco e das asas).

## Chão e asas
`no_chao()` acerta a altura de cada quadro pelo corpo: espada, asas e fitas não levantam ninguém, e a espada que furaria o piso gira no punho.
Caindo de costas, as asas deitam (`ASAS`, ossos `asa_l` e `asa_r`); antes ele ficava em cima delas, no ar.

## Pés e bocas
Os pés são cabeças de fera, mais compridas que um pé. `apoia()` gira o tornozelo até o focinho encostar no chão; sem isso ele fura o chão e o jogo levanta o corpo inteiro.
Toda ação grava as três mandíbulas (`boca_l`, `boca_pr`, `boca_pl`): a que ficar de fora herda a pose da ação anterior. A do pé da frente (`boca_pl`) nunca abre.
