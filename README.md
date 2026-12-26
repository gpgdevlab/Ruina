# RUINA

Jogo de luta 2D em pixel art, feito com Godot 4.8 e Blender. Código e artes abertos.

![Tela de título](docs/titulo.png)

## Baixar e jogar
Para Windows 64 bits, sem instalar nada:

1. Baixe o **[Ruina-windows.zip](https://github.com/gpgdevlab/Ruina/releases/latest/download/Ruina-windows.zip)** e extraia a pasta. O link
   entrega sempre a versão mais nova; o que mudou em cada uma está em [Releases](https://github.com/gpgdevlab/Ruina/releases).
2. Abra o **Ruina.exe**. Se o Windows mostrar "O Windows protegeu o computador", clique em **Mais informações** e em
   **Executar assim mesmo**: o aviso aparece porque o arquivo não tem assinatura digital.

## O que tem no jogo
- **29 lutadores**, cada um com dois golpes especiais próprios, um chefe final e seis chefes secundários, que são os inimigos da história: o Vigia Oco, o Colosso de Ferro, o Peregrino Imóvel, o Porteiro Celeste, a Serpente do Sal e a Mãe das Mil Faces
- **15 estilos de luta**, do boxe à capoeira, à pincelada e ao leque de guerra, cada um com as suas sequências e a sua vantagem
- **Pelo menos três roupas por lutador.** No Varko e no Hexagor, algumas trocam até o bicho ou o robô inteiro; no Kobar, a roupa, o cabelo e a lança; no Ilvar, a roupa, a máscara e o arco; na Crysse, o rosto, a roupa e a glaive; no Zahrak, a máscara, a roupa e o balde; no Aster, a cabeça, a roupa e as lâminas; na Tilde, a roupa, o cabelo e até a idade; na Cambara, o elmo, a roupa e as pétalas; na Nyra e na Sael, a roupa. A luta continua igual
- **Rivais se falam na tela de VS:** 56 duplas com história em comum trocam uma frase cada antes da luta. Confirmar pula
- **26 cenários** animados, escolhidos num mapa com 6 planetas
- **Cada lutador é de um planeta**, que aparece na tela de escolha, na roupa e na história dele. Três não são de nenhum
- **Especial com recarga curta:** o mesmo golpe leva 2 segundos para voltar, e o outro continua livre. As fichas embaixo da barra de defesa mostram quando
- **Luz própria:** olhos, runas, lava e armas brilham em cenário escuro, e os especiais iluminam o chão e quem está perto
- **Sons próprios:** golpes e especiais diferentes para cada lutador, voz gravada por pessoas em 16 deles, um ambiente para cada
  cenário e uma música em metal com orquestra para cada planeta, menos Ossara, onde só se ouve o deserto
- Modos **versus** (contra a CPU, com três dificuldades, ou outra pessoa no mesmo computador), **treino** e **história** (uma luta em cada planeta, até o Rei)
- **Treino com números:** preparação, tempo ativo, recuperação e vantagem de cada golpe, com as áreas de acerto na tela
- Teclado e controles de Xbox e PlayStation, com botões configuráveis

| | |
|---|---|
| ![Escolha de lutador](docs/escolha.png) | ![Tela de VS com a conversa da Cambara e do Morrowen](docs/vs.png) |
| ![Mapa dos mundos](docs/mundos.png) | ![Escolha do palco dentro do planeta](docs/planeta.png) |
| ![A arma de raio do Cássio acerta Thallow no Bosque de Ouro e Prata, com o Ollo ao lado](docs/bosque.png) | ![Vaelor ergue a espada de fogo contra a defesa da Kessa na Cidadela da Chama Verde](docs/cidadela.png) |
| ![Thor levanta Roma com o gancho no Monte Olimpo](docs/olimpo.png) | ![Nyra dá uma descarga em Sael no Hangar da Nave-Fortaleza](docs/hangar.png) |
| ![O Eclipse do Tisne explode em cima do Limiar no Feixe Caído](docs/feixe.png) | ![O rinoceronte de sucata do Varko morde o Hexagor Hidra em Valmaris, a cidade afogada](docs/valmaris.png) |
| ![Thor acerta o Ogrum de mármore em Brasume, a forja do vulcão](docs/forja.png) | ![Sael acerta Vaelor com o tiro de cristal em Nimbara, a feira nas nuvens](docs/feira.png) |
| ![A onda chega nos pés de Kessa e Iskra em Salmara, a praia das conchas](docs/praia.png) | ![Sael e Vaelor no Lago dos Reflexos, com a luta de um segundo antes dentro do gelo](docs/lago.png) |
| ![Vessra chama o verme no Mar Petrificado, com a onda e a tromba d'água viradas em pedra e a barca solar no alto da vaga](docs/marpedra.png) | ![Thor acerta o Cássio no Arquivo dos Sem-Nome: as gavetas saltam acesas e o nome dele perde uma letra](docs/arquivo.png) |
| ![Kobar acerta o Aster Carta do Céu no Jardim dos Astrolábios: o céu dá um salto e as estrelas riscam](docs/astrolabios.png) | ![O traço de tinta da Tilde seca no ar e corta o Aster em Nimbara, a feira nas nuvens](docs/tilde.png) |
| ![As pétalas soltas da Cambara voltam em curva e acertam a Vespera pelas costas no Bosque de Ouro e Prata](docs/cambara.png) | ![A Cambara abre as cinco pétalas de uma vez e joga o Thor longe, no Planalto das Cascatas](docs/cambara_botao.png) |

As seis versões do Hexagor: normal, furtivo, Fóssil, Enxame, Maré e Hidra.

![As seis versões do Hexagor lado a lado](docs/skins.png)

As cinco versões do Kobar: normal, Futurista, Arpoador, Manto do Reino e Travessia no Gelo.

![As cinco versões do Kobar lado a lado](docs/skins_kobar.png)

Crysse, Ilvar, Zahrak, Aster, Tilde e Cambara: a roupa normal em cima e duas das outras embaixo.

![Três versões de cada um: Crysse, Ilvar, Zahrak, Aster, Tilde e Cambara](docs/skins_novas.png)

Os seis chefes secundários da história, cada um com um pedaço do cristal do Rei no corpo.

![Vigia Oco, Colosso de Ferro, Peregrino Imóvel, Porteiro Celeste, Serpente do Sal e Mãe das Mil Faces](docs/chefes.png)

## Comandos
| Ação | Jogador 1 | Jogador 2 |
|---|---|---|
| Andar, pular e agachar | `A` `D` `W` `S` | Setas |
| Soco fraco e forte | `J` `K` | `Num 1` `Num 2` |
| Chute fraco e forte | `U` `I` | `Num 4` `Num 5` |
| Gancho (levanta o rival e tira do ar quem pula) | `O` (ou `S` + `K`) | `Num 6` (ou `Baixo` + `Num 2`) |
| Defender | Segurar para trás | Segurar para trás |
| Defesa perfeita (não gasta guarda e deixa você bater primeiro) | Começar a segurar para trás bem na hora do golpe | Igual |
| Repelir (defendendo: afasta o rival, custa guarda) | `D` + `K` | `Esquerda` + `Num 2` |
| Rolar para trás ao levantar | Caído, segurar para trás | Igual |
| Agarrar (perto do rival) | `L` (ou frente + `K`) | `Num 3` (ou frente + `Num 2`) |
| Arranque | Dois toques para a frente ou para trás | Igual |
| Trocar a roupa (na escolha) | `K` | `Num 2` |

Para emendar uma sequência, aperte o próximo golpe enquanto o anterior ainda está batendo. `Esc` pausa e `F11` alterna a tela
cheia. Teclas, volume e modo de tela mudam em **Opções**. Os especiais de cada lutador aparecem na tela de escolha, e a lista
completa está no [LEIA-ME.txt](LEIA-ME.txt).

No treino, `TAB` muda o que o boneco faz (no modo ATACA, a faixa de baixo mostra por quantos quadros você errou a defesa perfeita), `F1` mostra ou esconde as áreas de acerto e `F4` volta às posições.

![Modo treino, com os números do golpe na faixa de baixo](docs/treino.png)

## Abrir o projeto no Godot
1. Baixe o [Godot 4.8](https://godotengine.org/download) (versão padrão).
2. Baixe o projeto, de um destes jeitos:
   - **ZIP:** botão **Code > Download ZIP** (mais de 400 MB, já com imagens e sons).
   - **Git:** instale antes o [Git LFS](https://git-lfs.com) e rode `git lfs install`. Sem ele, o clone vem com arquivos de texto
     no lugar das imagens e dos sons, e o jogo não abre direito.
3. Importe o arquivo `project.godot` e aperte **F5**. Na primeira vez, o Godot leva alguns instantes importando as imagens.

Para gerar o executável de Windows, instale os modelos de exportação (**Editor > Gerenciar modelos de exportação**) e use
**Projeto > Exportar > Windows Desktop**. Depois rode `python3 tools/conserta_icone.py Ruina.exe`: o Godot 4.8 grava o
nome do ícone errado e isso corrige. Se o Explorer continuar mostrando o ícone antigo, é o cache do Windows: mude o arquivo de pasta.

## O que tem em cada pasta
| Pasta | Conteúdo |
|---|---|
| `scripts/`, `scenes/`, `shaders/` | O jogo em si |
| `assets/` | Sprites, cenários, sons, fontes e interface |
| `data/` | Textos da história, planetas, alcance e tempo dos golpes |
| `tools/` | Medição dos golpes, torneio entre CPUs, testes e o gerador dos sons ([guia](tools/sons/LEIA-ME.md)) |
| `docs/` | Imagens desta página e a [análise do combate](docs/analise-do-combate.md): o que foi medido e o que mudou |
| `fonte-blender/` | Modelos e scripts que geram os sprites ([guia](fonte-blender/LEIA-ME.md)) |

Um cenário novo é só uma pasta em `assets/cenarios/`: o jogo a encontra sozinho. Para escolher o planeta e o lugar dele no mapa,
ponha uma linha em `data/planetas.json` (sem isso, ele aparece em A Ruína).

## Licença
- **Código:** [GPL-3.0 ou posterior](LICENSE)
- **Artes, sons, história e modelos:** [CC BY-SA 4.0](LICENSE-ASSETS)
- **Gravações de vozes e efeitos:** a licença de cada autor, listada em [AUTORES.md](tools/sons/gravacoes/AUTORES.md)
- **Fontes das letras:** SIL Open Font License, dos autores originais

Créditos e detalhes em [CREDITOS.md](CREDITOS.md).
