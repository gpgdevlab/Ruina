# Remodelagem dos lutadores

Troca o desenho (malha, roupa, cabelo, olhos). As poses continuam as mesmas. A única mudança de jogo é quem luta com arma: o acerto
passa a sair da arma (osso `arma`), não mais da mão.

| Arquivo | O que faz |
|---|---|
| `base.py` | abre o modelo, cria peças, roupa justa, olhos colados no rosto, panos e cabelo com física |
| `pano.py` | simula panos e mechas (dinâmica por posições) em todas as animações e grava em ossos |
| `corpo.py` | o corpo medido em cápsulas com a forma da malha: é nele que pano, arma e braço batem |
| `<id>.py` | o modelo novo de cada lutador (todos, menos o Hexagor, que já nasceu neste padrão e não tem pano) |
| `irmas.py` | o corpo que Nyra, Sael e Varko têm em comum |
| `varko_poses.py` | poses da forma de lobo do Varko, com as ferramentas na palma da mão |
| `maos.py` | confere se a mão está proporcional à cabeça e ao pulso |
| `natural.py` | confere, em todos os quadros, pano que atravessa o corpo, volume que não existe, pano que sobe ou treme e olho saltado |
| `thor_martelo.py` | Thor sem o martelo e o martelo girando sozinho |
| `atlas.py` | pinta as roupas, monta as folhas do jogo e confere que os ossos não saíram do lugar |
| `retrato.py` | retratos de 24, 32, 64 e 96 |
| `retrato_skins.py` | os mesmos retratos com as skins, sem renderizar de novo (`assets/retratos/<id>_<skin>_<n>.png`); rodar sempre que o retrato mudar |

## Ordem
1. `../cassio/poses.py <id>.blend <id>.json <id>_passinho.json poses.npz`: recupera a pose 3D de cada quadro do jogo.
2. `<id>.py <modelo antigo>.blend modelo.blend` (o modelo antigo é o que estava em `modelos/` antes da remodelagem, no histórico do git).
3. `pano.py modelo.blend poses.npz pronto.blend`. Com uma pasta no fim dá para simular em vários processos. O `numba` deixa bem mais rápido.
4. `../../pipeline/pixel_render.py -- --id <id> --blend pronto.blend --out render --nopack 1`
5. `atlas.py <id> render <pasta pixel do jogo> saida` e `retrato.py <id> pronto.blend tmp saida`
   (THOR leva também `sem=<render sem o martelo>`: a folha dele de mãos vazias tem que ser montada junto, senão ele aparece picotado no arremesso)
   Depois rode `../../pipeline/luz.py <id>` (mapa de luz) e `../../pipeline/confere_folhas.py <id>`, que acusa folha desatualizada.

`modelos/<id>.blend` guarda o modelo do passo 2 (o do passo 3 passa de 30 MB e sai igual rodando de novo).

## Varko (duas formas, uma folha)
`varko.py` monta o humano e, com `lobo` no fim, o lobo. Cada forma tem seu passo 3 e 4 (o lobo usa as poses de `varko_poses.py` e só as
ações `lobo_*`); os dois renders vão com `--id varko` para a mesma pasta e o `atlas.py` junta tudo em `varko.json`.

Cada skin é outro animal, com as mesmas poses, armas e golpes: **FUTURISTA** é rinoceronte e **FERRO-VELHO** é crocodilo.
1. `varko.py <varko_lobo antigo>.blend modelo.blend rinoceronte` (ou `crocodilo`); as peças de cada um estão em `varko_bichos.py`. Depois, passos 3 e 4 só com as ações `lobo_*`.
2. `varko_sucata.py ../../modelos/sucatao.blend cabeca.blend rinoceronte`: a cabeça gigante da Bocarra; render com `--id sucatao --actions bocarra`.
3. `varko_folhas.py <skin> <render do corpo> <render da cabeça> <pasta pixel do jogo> <trabalho>`: grava `skins/<skin>/varko_bicho` e `sucatao`, com os ossos copiados do lobo.

## Tisne e Limiar (mesmo corpo)
`gigantes.py` guarda o que os dois dividem: olho em fenda colado na órbita, faixa colada na pele e grade alisada.
- **Tisne** é todo escuro; só o olho e o contorno acendem. O cabelo é a tinta das manchas que ele atira: `tinta()` faz uma língua que se parte em
  pingos, e `fios(..., onda=, cai=)` a mantém ondulando sozinha. `dentro` na paleta dá outra cor à linha interna do sprite.
- **Limiar** é todo dourado, em três ouros (polido, velho e tecido). `vira_palma()` mostra a palma para o adversário quando a mão está aberta e
  erguida. `punho_limiar.py` refaz o punho gigante do Golpe Distante, um por roupa.

## Cabelo
Cada mecha é um fio de partículas com a raiz presa no couro cabeludo. `prende` é a força que devolve cada ponto ao penteado:
maior = cabelo duro, menor = solto. O crânio é uma esfera de colisão. `ponta` pinta o fim da mecha de outra cor.

## Pano que não atravessa
O pano bate na forma do corpo, na arma e nos outros panos. Quando uma parte não combina com a regra geral, o fim do `<id>.py` ajusta em `M.cfg`:

| Opção | Quando usar |
|---|---|
| `sobre_braco` | peça que veste o ombro e deve ficar por cima dele (peitilho do Thallow) |
| `solta_do_braco` | saia ou avental: ignora o braço (Thor) |
| `solta_da_mao` | manto longo: bate só no braço de cima, e a mão passa na frente (Thallow, Solennar) |
| `mao_encosta_em` | exceção da linha de cima: ações em que a mão volta a bater, como agachado |

Manto que cobre o braço passa por trás dele e sai pelas costas; antes subia no cotovelo. `natural.py` mostra o que sobrou, em cm² por quadro.
Uns 70 cm² de pano encostado no ombro são normais e não aparecem no sprite.

## Roupas extras
`VISUAIS`, em `pxchar_<id>.py`, troca só as rampas de cor, sem renderizar de novo. O nome tem que entrar também em `scripts/skins.gd`.
A roupa `marmore` do Ogrum usa as cores da esfera do palco O Orbe Remendado, e `esp_ogrum.gd` pinta o especial com elas.

## Solennar (chefe)
É 27% maior: o `prep()` da paleta aplica a escala no render. Para recuperar as poses, abra o modelo com a armadura já em 1,27.

## Arma na mão
- `pega()` fecha os dedos em volta do cabo em todos os quadros (ou só nas ações de `so_em`); `solta()` põe a arma num osso próprio, para ela não crescer junto com a mão.
- `osso_arma()` marca a parte que bate (cabeça do martelo, ponta do bastão, lâmina). O `atlas.py` grava esse osso no `.json`, e em
  `dados_<id>.gd` o golpe usa `"ossos": ["arma"]` (ou `"arma_l"`, mão esquerda). O alcance de verdade sai de `tools/medir_acerto.tscn`.
- `torce()` gira o pulso sempre; `torce_em()` só numa animação, para a arma ir para a frente no golpe.
- `aparece()` faz a arma existir só em alguns quadros. É assim que a pistola de Sael surge no especial e some no fim.

## Rosto de perfil
Quem mostra o rosto chama `perfil(nariz)` no fim do `<id>.py`:
- **Ângulo:** o `pano.py` vira a cabeça, quadro a quadro, até faltarem 10 graus para o perfil. Antes faltavam uns 32: não era perfil nem 3/4, e o
  rosto ficava sem forma. Giro, cabeça deitada e passinho ficam de fora. Só o osso da cabeça gira, em volta da própria raiz, então o acerto não muda.
- **Nariz:** sai 8 a 14 mm a mais. No tamanho real ele tem 1 pixel e some.
- **Pintura (`pixelB_style.py`):** a contraluz violeta não entra na pele, a boca é um traço de 1 ou 2 px preso na boca 3D, e o olho mira o adversário.
- O retrato tem pose própria e continua em 3/4.

## Olhos
O olho tem uns 3 pixels no sprite. Decidido por votação, cada quadro saía de um jeito e o olho piscava. Com `fixo=True` na cor `iris`
(em `pxchar_<id>.py`), o `pixelB_style.py` carimba sempre o mesmo desenho, preso no centro do olho 3D: cílio, íris de 1 x 2 e o branco atrás dela (dos dois lados só no rosto de frente).
Cabeça tombada e olho tapado pelo cabelo ficam de fora.

## Luz própria
Olho, runa, lava, cristal e lâmina de fogo acendem no jogo: não escurecem com o palco, pulsam e clareiam o que está em volta.
É um sistema só para todos, sem código por lutador:
1. a paleta (`pxchar_<id>.py`) diz o que acende (`glow=True`) e como (`luz="fixa"`, `corrente`, `brasa`, `raio` ou `cristal`);
2. `../../pipeline/luz.py <id>` grava o mapa de luz de cada folha em `assets/<id>/pixel/luz/`. Arma com energia viva (a espada do Vaelor,
   o martelo do Thor) entra em `ARMA`, no mesmo arquivo, e o jogo desenha a energia a cada instante em cima do osso `arma`;
3. no jogo, `scripts/luz_propria.gd` entrega o mapa e `shaders/luz.gdshaderinc` faz a luz, na luta, na seleção e no reflexo do chão.

A luz dos especiais, projéteis e faíscas é outra, também uma só para todos: `scripts/luz_efeitos.gd`.
