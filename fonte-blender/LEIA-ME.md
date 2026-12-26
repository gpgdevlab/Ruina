# Fontes do Ruina (Blender)

Aqui estão os modelos e os scripts que geram os sprites do jogo. Para **jogar ou mexer no código**, esta pasta não é
necessária: o Godot a ignora (arquivo `.gdignore`).

| Pasta | O que tem |
|---|---|
| `modelos/` | Um `.blend` por lutador, com corpo, esqueleto, texturas embutidas e todas as ações. É o melhor ponto de partida. |
| `modelagem/` | Scripts que construíram os corpos, roupas, efeitos, cenários e retratos, mais ferramentas de medição. |
| `animacao/<lutador>/` | Geradores das ações. `v3` refez todas; `v4`/`v5` refizeram alguns golpes. |
| `pipeline/` | Render em pixel art, montagem do atlas, skins e validação. |
| `cenarios/` | Geradores dos cenários e dos globos. `ferramentas.py` é a caixa comum dos mais novos (`gerar_forja.py`, `gerar_feira.py`, `gerar_praia.py`, `gerar_lago.py`, `gerar_marpedra.py`, `gerar_arquivo.py`, `gerar_astrolabios.py`): `python gerar_praia.py ../../assets/cenarios`. |
| `retratos/` | Gerador dos retratos da Vessra e da Iskra. |

Feito com **Blender 5.3**. O passo a passo está em `ORDEM_DOS_COMANDOS.txt`.

## Renderizar um lutador
Funciona direto da pasta, sem trocar caminhos. O Python do Blender precisa ter o Pillow instalado. A partir daqui:

```
blender -b --factory-startup --python pipeline/pixel_render.py -- --id calyx --blend modelos/calyx.blend --out saida/calyx --actions jab
```

Sem `--actions`, renderiza todas as ações. O resultado é o `calyx.json` e o `calyx_0.png`, como em `assets/calyx/pixel/`.

## Antes de rodar os outros scripts
- Os de `modelagem/`, `animacao/`, `cenarios/` e `retratos/` têm caminhos fixos das máquinas onde foram feitos (`/home/ruina/...`, `C:/home/ruina/...`, `/root/...`,
  `C:/ruina/jogo`). Troque pelos seus.
- No `ORDEM_DOS_COMANDOS.txt` os arquivos são chamados de `<lutador>_final.blend`; aqui o nome é só `<lutador>.blend`.
- Refazer tudo desde o corpo exige baixar à parte os dados do MakeHuman/MPFB (CC0) e os clipes de captura de movimento
  da CMU. Eles não estão incluídos.
- O contorno de contraste da Iskra foi feito com uma versão de `pixelB_style.py` que não está aqui: renderizada com a
  versão desta pasta, ela sai com uma diferença pequena (cerca de 1,5% dos pixels).

## Licença
Scripts: GPL-3.0 ou posterior (`../LICENSE`). Modelos `.blend`: CC BY-SA 4.0 (`../LICENSE-ASSETS`).
