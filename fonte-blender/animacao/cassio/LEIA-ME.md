# Cassio: rosto novo, sobretudo de uma peça só com física e arma nova

O `cassio.blend` antigo estava atrás do jogo (faltavam `jab`, `kick_front`, `dash_*`, `passinho`...), então as poses foram recuperadas do próprio atlas. Os ossos gravados no `cassio.json` **não mudam**: são eles que acertam o golpe, então alcance, tempo e dano continuam iguais. O que muda é só o desenho.

| Ordem | Arquivo | O que faz |
|---|---|---|
| 1 | `poses.py` | Lê os ossos 2D de cada quadro do atlas e acha a pose 3D que cai em cima deles (erro máximo: 0,5 px). |
| 2 | `modelo.py` | Monta em cima do corpo antigo: rosto, cabelo, gravata, sobretudo, arma e soco inglês. |
| 3 | `tecido.py` | Simula casaco e gravata em cada animação e grava o resultado em ossos (`pano_*`). |
| 3b | `roupa.py` + `../remodelagem/pano.py` | Rosto pela referência (`FORCA` diz quanto do traço entra: 1 vira caricatura), cabelo fixo, barba, calça em peça única, sapato e gravata (com física, presa perto da camisa), por cima do casaco já simulado. |
| 4 | `fura.py` | Verificador: passa por todos os quadros e conta onde perna, mão ou arma atravessam o casaco. |
| 5 | `../../pipeline/pixel_render.py` | Renderiza os quadros. |
| 6 | `../remodelagem/atlas.py` | Pinta as três roupas, junta tudo no atlas e para se um osso sair do lugar ou se o layout mudar entre as roupas. |
| 7 | `retrato.py` | Faz os retratos de 24, 32, 64 e 96 px com o mesmo modelo. |

As cores ficam em `../../modelagem/pxchar_cassio.py`.

## Por que o sobretudo é uma peça só

Antes ele eram 13 peças encostadas (tronco justo, três pedaços por manga, gola, cinto, duas abas) e cada encontro virava um degrau no sprite. Agora tronco, saia e mangas são fundidos em um volume, e só depois a frente é aberta. Gola e lapela são o mesmo pano dobrado: elas seguem o ponto do casaco que está embaixo. O cinto fica na calça, por baixo.

## Como o tecido funciona

O casaco é um lençol de 21 x 15 partículas ligadas por fios, de uma beira da frente até a outra, passando pelas costas. A cada passo, as partículas caem com a gravidade, o fio puxa de volta quem se afastou demais e o corpo empurra quem entrou nele (*position-based dynamics*). O peito segura o pano e vai soltando aos poucos até o quadril, então não existe uma linha onde "começa a saia".

Três cuidados que fizeram diferença:

- **O raio da colisão é o da calça, não o da perna.** Com o da perna, o pano desviava do lugar errado e a calça furava.
- **O casaco é vestido com o corpo em pé**, e só depois as pernas vão para a pose. Se ele nasce já na pose, começa dentro da coxa e embola.
- **No especial a mão direita não colide**, porque ela entra no casaco de propósito para sacar a arma.

A simulação fica no Blender, não no jogo: o Godot só toca os sprites prontos, então não custa nada em desempenho.

## Rodar de novo

```
python poses.py cassio_antigo.blend cassio.json cassio_passinho.json poses.npz
python modelo.py cassio_antigo.blend modelo.blend
python tecido.py modelo.blend poses.npz cassio_casaco.blend "" pasta_sim
python roupa.py cassio_casaco.blend cassio_roupa.blend
python ../remodelagem/pano.py cassio_roupa.blend poses.npz cassio.blend "" pasta_gravata soma
python fura.py cassio.blend
python ../../pipeline/pixel_render.py -- --id cassio --blend cassio.blend --out render --nopack 1
python ../remodelagem/atlas.py cassio render ../../../assets/cassio/pixel saida
python retrato.py cassio.blend tmp ../../../assets/retratos
```

O `cassio_antigo.blend` é a primeira versão de `fonte-blender/modelos/cassio.blend` (está no histórico do git). O `modelos/cassio_casaco.blend` é o resultado do `tecido.py`: as 27 animações com o casaco já simulado, antes da calça e da gravata novas.

## Calça

Eram duas malhas por perna: a coxa colada no corpo e a canela solta por cima. Por isso o degrau no joelho e a barra serrilhada. Agora cintura e pernas são fundidas em um volume, com corte reto do joelho para baixo, vinco e a quebra do pano em cima do sapato. O corpo escondido embaixo foi apagado: não sobra nada para furar o pano.
