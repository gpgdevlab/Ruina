# Fontes do Ruína Arcana (Blender)

Aqui estão os modelos e os scripts que geram os sprites do jogo. Para **jogar ou mexer no código**, esta pasta não é
necessária: o Godot a ignora (arquivo `.gdignore`).

| Pasta | O que tem |
|---|---|
| `modelos/` | Um `.blend` por lutador, com corpo, esqueleto, texturas embutidas e todas as ações. É o melhor ponto de partida. |
| `modelagem/` | Scripts que construíram os corpos, roupas, efeitos, cenários e retratos, mais ferramentas de medição. |
| `animacao/<lutador>/` | Geradores das ações. `v3` refez todas; `v4`/`v5` refizeram alguns golpes. |
| `pipeline/` | Render em pixel art, montagem do atlas, skins e validação. |
| `cenarios/` | Gerador dos três mapas de deserto. |
| `retratos/` | Gerador dos retratos da Vessra e da Iskra. |

Feito com **Blender 5.3**. O passo a passo está em `ORDEM_DOS_COMANDOS.txt`.

## Antes de rodar
- Os scripts têm caminhos fixos das máquinas onde foram feitos (`/home/ruina/...`, `C:/home/ruina/...`, `/root/...`,
  `C:/ruina/jogo`). Troque pelos seus.
- Para só renderizar um lutador, comece pelo `.blend` dele e pelo passo 2 do `ORDEM_DOS_COMANDOS.txt`. Lá os arquivos são
  chamados de `<lutador>_final.blend`; aqui o nome é só `<lutador>.blend`.
- Refazer tudo desde o corpo exige baixar à parte os dados do MakeHuman/MPFB (CC0) e os clipes de captura de movimento
  da CMU. Eles não estão incluídos.
- O contorno de contraste da Iskra foi feito com uma versão de `pixelB_style.py` que não está aqui: renderizada com a
  versão desta pasta, ela sai com uma diferença pequena (cerca de 1,5% dos pixels).

## Licença
Scripts: GPL-3.0 ou posterior (`../LICENSE`). Modelos `.blend`: CC BY-SA 4.0 (`../LICENSE-ASSETS`).
