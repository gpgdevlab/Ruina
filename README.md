# Ruína Arcana

Jogo de luta 2D em pixel art, feito com Godot 4.8 e Blender. Código e artes abertos.

![Tela de título](docs/titulo.png)

- **20 lutadores** e um chefe final, cada um com dois golpes especiais próprios
- **17 cenários** animados
- Modos **versus** (contra a CPU ou outra pessoa no mesmo computador), **treino** e **história**
- Teclado e controles de Xbox e PlayStation, com botões configuráveis

| | |
|---|---|
| ![Escolha de lutador](docs/escolha.png) | ![O Mar Sem Água](docs/dunas.png) |
| ![A Vidraria Âmbar](docs/vidraria.png) | ![O Salão do Silêncio](docs/salao.png) |
| ![Os Jardins Suspensos](docs/jardins.png) | ![O Olho da Tempestade](docs/tempestade.png) |

## Como abrir
1. Baixe o [Godot 4.8](https://godotengine.org/download) (versão padrão).
2. Clone ou baixe este repositório e importe o arquivo `project.godot`.
3. Aperte **F5**. Na primeira vez, o Godot leva alguns instantes importando as imagens.

Para gerar o executável de Windows, instale os modelos de exportação (**Editor > Gerenciar modelos de exportação**) e use
**Projeto > Exportar > Windows Desktop**.

## Comandos
| Ação | Jogador 1 | Jogador 2 |
|---|---|---|
| Andar, pular e agachar | `A` `D` `W` `S` | Setas |
| Soco fraco e forte | `J` `K` | `Num 1` `Num 2` |
| Chute fraco e forte | `U` `I` | `Num 4` `Num 5` |
| Defender | Segurar para trás | Segurar para trás |
| Agarrar (perto do rival) | Frente + `K` | Frente + `Num 2` |

`Esc` pausa e `F11` alterna a tela cheia. Teclas, volume e modo de tela mudam em **Opções**. A lista completa de
especiais está no [LEIA-ME.txt](LEIA-ME.txt), e os de cada lutador aparecem na tela de escolha.

## O que tem em cada pasta
| Pasta | Conteúdo |
|---|---|
| `scripts/`, `scenes/`, `shaders/` | O jogo em si |
| `assets/` | Sprites, cenários, sons, fontes e interface |
| `data/` | Textos da história e alcance dos golpes |
| `tools/` | Ferramentas de medição e o gerador dos sons |
| `fonte-blender/` | Modelos e scripts que geram os sprites ([guia](fonte-blender/LEIA-ME.md)) |

Um cenário novo é só uma pasta em `assets/cenarios/`: o jogo a encontra sozinho.

## Licença
- **Código:** [GPL-3.0 ou posterior](LICENSE)
- **Artes, sons, história e modelos:** [CC BY-SA 4.0](LICENSE-ASSETS)
- **Fontes das letras:** SIL Open Font License, dos autores originais

Créditos e detalhes em [CREDITOS.md](CREDITOS.md).
