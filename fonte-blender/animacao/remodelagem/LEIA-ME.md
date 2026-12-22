# Remodelagem dos lutadores

Troca o desenho (malha, roupa, cabelo, olhos) sem mexer nos golpes: os ossos de cada quadro continuam os mesmos, então alcance,
tempo e dano não mudam.

| Arquivo | O que faz |
|---|---|
| `base.py` | abre o modelo, cria peças, roupa justa, olhos colados no rosto, panos e cabelo com física |
| `pano.py` | simula panos e mechas (dinâmica por posições) em todas as animações e grava em ossos |
| `<id>.py` | o modelo novo de cada lutador |
| `thor_martelo.py` | Thor sem o martelo e o martelo girando sozinho |
| `atlas.py` | pinta as roupas, monta as folhas do jogo e confere que os ossos não saíram do lugar |
| `retrato.py` | retratos de 24, 32, 64 e 96 |

## Ordem
1. `../cassio/poses.py <id>.blend <id>.json <id>_passinho.json poses.npz`: recupera a pose 3D de cada quadro do jogo.
2. `<id>.py <modelo antigo>.blend modelo.blend` (o modelo antigo é o que estava em `modelos/` antes da remodelagem, no histórico do git).
3. `pano.py modelo.blend poses.npz pronto.blend`. Com uma pasta no fim dá para simular em vários processos. O `numba` deixa bem mais rápido.
4. `../../pipeline/pixel_render.py -- --id <id> --blend pronto.blend --out render --nopack 1`
5. `atlas.py <id> render <pasta pixel do jogo> saida` e `retrato.py <id> pronto.blend tmp saida`

`modelos/<id>.blend` guarda o modelo do passo 2 (o do passo 3 passa de 30 MB e sai igual rodando de novo).

## Cabelo
Cada mecha é um fio de partículas com a raiz presa no couro cabeludo. `prende` é a força que devolve cada ponto ao penteado:
maior = cabelo duro, menor = solto. O crânio é uma esfera de colisão.
