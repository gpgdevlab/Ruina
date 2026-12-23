# RUINA

Jogo de luta 2D em pixel art, feito com Godot 4.8 e Blender. Código e artes abertos.

![Tela de título](docs/titulo.png)

- **23 lutadores** e um chefe final, cada um com dois golpes especiais próprios
- Golpes animados respeitando o corpo: joelhos, quadril, tronco e pés se movem juntos, e capas e casacos balançam
- Parceiros que entram na luta, como o Ollo, o dragão-azul do detetive Cássio
- **19 cenários** animados, escolhidos num mapa com 6 planetas
- Modos **versus** (contra a CPU, com três dificuldades, ou outra pessoa no mesmo computador), **treino** e **história**
- Teclado e controles de Xbox e PlayStation, com botões configuráveis

| | |
|---|---|
| ![Mapa dos mundos](docs/mundos.png) | ![Escolha do palco dentro do planeta](docs/planeta.png) |
| ![Escolha de lutador](docs/escolha.png) | ![Cássio e Ollo no Bosque de Ouro e Prata](docs/bosque.png) |
| ![Vaelor e Kessa na Cidadela da Chama Verde](docs/cidadela.png) | ![Thor e Roma no Monte Olimpo](docs/olimpo.png) |
| ![Nyra e Sael no Hangar da Nave-Fortaleza](docs/hangar.png) | ![Limiar e Tisne no Feixe Caído](docs/feixe.png) |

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
| Gancho (levanta o rival e tira do ar quem pula) | `S` + `K` | `Baixo` + `Num 2` |
| Defender | Segurar para trás | Segurar para trás |
| Agarrar (perto do rival) | Frente + `K` | Frente + `Num 2` |

`Esc` pausa e `F11` alterna a tela cheia. Teclas, volume e modo de tela mudam em **Opções**. A lista completa de
especiais está no [LEIA-ME.txt](LEIA-ME.txt), e os de cada lutador aparecem na tela de escolha.

## O que tem em cada pasta
| Pasta | Conteúdo |
|---|---|
| `scripts/`, `scenes/`, `shaders/` | O jogo em si |
| `assets/` | Sprites, cenários, sons, fontes e interface |
| `data/` | Textos da história, alcance e tempo dos golpes |
| `tools/` | Ferramentas de medição, de checagem das animações e o gerador dos sons |
| `fonte-blender/` | Modelos e scripts que geram os sprites ([guia](fonte-blender/LEIA-ME.md)) |

Um cenário novo é só uma pasta em `assets/cenarios/`: o jogo a encontra sozinho. Para escolher o planeta e o lugar dele no mapa, ponha uma linha em `data/planetas.json` (sem isso, ele aparece em A Ruína).

## Licença
- **Código:** [GPL-3.0 ou posterior](LICENSE)
- **Artes, sons, história e modelos:** [CC BY-SA 4.0](LICENSE-ASSETS)
- **Fontes das letras:** SIL Open Font License, dos autores originais

Créditos e detalhes em [CREDITOS.md](CREDITOS.md).
