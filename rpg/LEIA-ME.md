# RPG de Ruina (nome provisório)

RPG de ação em terceira pessoa no universo de Ruina, muito depois de Ruina, quando ninguém mais lembra o que aconteceu.
Feito em Rust com [Bevy](https://bevy.org) 0.20.

Por enquanto são a **base de sistemas** e o **combate** que o jogo todo vai usar, testados numa cena só: um templo de VULKAR em
Karvan, montado dentro do casco de uma nave caída, com dois ídolos que os fiéis construíram e uma matilha de brasenhos.

## Jogar

| Ação | Teclado e mouse | Controle |
|---|---|---|
| Andar / correr | WASD / Shift | analógico esquerdo / R2 |
| Câmera | mouse (clique uma vez na janela para prender; o menu solta) | analógico direito |
| Golpe (combo) | clique esquerdo ou J | X / quadrado |
| Golpe pesado | clique direito ou K | Y / triângulo |
| Esquiva | Espaço | B / círculo |
| Defender; em cima da hora, apara | Ctrl, C ou botão lateral do mouse | L2 |
| Chute (defendendo) | clique esquerdo | X / quadrado |
| Parar o tempo e escolher habilidade | Tab | L1 |
| Trocar de arma | X | direcional para baixo |
| Travar a mira (puxe o mouse para trocar de alvo) | Q | R3 |
| Ficha do personagem | I | Start |
| Menu: partidas, salvar e sair | Esc | Select |
| Pegar / olhar de perto / fazer carinho / pôr a arma na brasa / prometer | E | A / xis |
| Beber (toque) / derramar (segurar) | F | direcional para cima |
| Arremessar o que está na mão | R | R1 |
| Escolher o que está na mão | 1 a 5 ou rodinha | direcional para os lados |
| Qualidade (alta, média, baixa, leve, mínima) | G | |
| Painel de desempenho | F3 | |
| Esconder a ajuda | H | |
| Números de dano | N | |

## Desempenho

O jogo olha a placa de vídeo e escolhe onde começar: dedicada na alta, integrada na leve. Se passar 2 segundos abaixo de 48 quadros por segundo,
desce sozinho. Apertar G escolhe na mão e desliga esse ajuste. A escolha fica em `ajustes.json`, na pasta das partidas.

Nos níveis de baixo o 3D é desenhado com menos pontos e esticado; texto e interface continuam na resolução da janela. O F3 mostra quanto cada etapa
custa, e o resumo vai para `desempenho.txt` quando o jogo fecha.

O que segura o custo:

- **menos triângulos**: `ferramentas/alivia.mjs` enxuga os modelos, e `src/distancia.rs` troca peça e pelo por versões simples conforme se afastam;
- **texturas**: `src/textura.rs` gera as versões reduzidas e comprime tudo ao carregar, se a placa não for dedicada;
- **sombra só do que importa**: costura, prego, vela e martelo pendurado não fazem sombra nos níveis de baixo;
- **nada de refazer à toa**: reflexo, poça, material e bandeira distante só são recalculados quando dá para ver a mudança.

Duas armadilhas já pisadas: a sombra da lua tem que alcançar o fundo do salão (senão o luar atravessa a parede do altar), e o brilho não pode ser
calculado pequeno demais (deixa a cena leitosa).

## Tudo é matéria

A regra que segura o projeto: **nenhum código pergunta "isto é o ídolo?"**. Tudo no mundo (gente, ídolo, bandeira, garrafa, cada
quadrado do chão) tem um material, uma temperatura e uma camada do que está grudado nele. As regras só olham para isso:

- o que está quente esquenta o vizinho; o que passa do ponto de inflamar queima enquanto tiver combustível;
- água rouba calor, vira vapor, lava óleo e não deixa pegar fogo; ferro em brasa que leva água trinca;
- líquido se espalha pelo chão, gruda em quem pisa, sai rolando no chão, e óleo escorrega;
- quem é vivo e engole (ou lambe do pelo) álcool fica bêbado; caldo cura.

Por isso acontecem coisas que ninguém escreveu. Um rastro de óleo derramado do fogareiro até a bandeira é um pavio. Óleo no
ídolo, mais o metal derretido do canal, mais uma moringa d'água, é um jeito de vencê-lo quase sem espada.

O roteiro convive com isso porque **não manda, reage**. Cada coisa que acontece vira um fato (`quebrou:botija`, `incendiou:heroi`),
e `roteiro.json` diz que fala combina com que fatos. Duas partidas com fatos diferentes têm falas diferentes.

## Combate

Bater enche o **ímpeto** (duas partes). Com uma parte cheia dá para parar o tempo e gastar numa habilidade. Todo inimigo tem **postura**:
golpe pesado, aparo e contra-golpe a derrubam, e com ela quebrada ele fica aberto e apanha mais.

| Arma | Onde está | Para quê |
|---|---|---|
| facão | na mão | o equilíbrio, e o único que atravessa a briga (Investida) |
| martelo de forja | na nave, à esquerda | lento, quebra postura e joga longe |
| lâminas curtas | perto da entrada, à direita | rápidas, enchem o ímpeto e passam o que estiver nelas |

Arma também é matéria. Encostada no fogareiro, fica em brasa e queima quem apanha; banhada de óleo ou aguardente, molha o alvo; as duas
coisas juntas pegam fogo. Nada disso é "encantamento": é a mesma conta do resto do mundo.

A **build** tem quatro fontes, cada uma com um papel, para não virarem quatro árvores repetidas:

- **prática** sobe sozinha com o que ele mais faz: são os números;
- **ramos** (Ferro, Fogo, Pé) custam pontos e dão golpes e jeitos novos. Ponto vem de fazer algo pela primeira vez, não de matar muito;
- **promessa** é feita diante da imagem: uma regra que ele se impõe, com ganho e preço. As três ofertas saem do que ele mais fez, e a que ele quebrar não volta. A imagem nunca responde;
- **amuletos** são achados, e cabem dois.

**Brasenhos** (`matilha.rs`) caçam juntos: cercam, revezam o bote e atacam mais quem está ocupado com outro. A crina é brasa de verdade.
Água apaga, e apagado ele morde fraco e foge para se acender num fogareiro. Antes ele se sacode, porque reacender molhado trinca a crina:
com poça em volta do fogareiro ele não consegue. Onde ele pousa cai brasa, e em cima de óleo isso é incêndio.

## Partidas

O jogo salva sozinho em um de três espaços: a cada minuto, logo depois de algo marcante (um inimigo caiu, você prometeu, um felugem se apegou,
o Caminho escapou, a ficha fechou), ao abrir o menu e ao sair, mesmo pelo X da janela. No meio da luta ele espera acabar.

**Não existe carregar um save anterior, e é de propósito.** O preço do Caminho é perder memórias; se desse para recarregar, não custaria nada.

Volta tudo: o herói, a build e as armas (a que estava em brasa continua em brasa), a bolsa, as lembranças, o que já aconteceu e já foi dito, cada
felugem com raça, natureza e o que aprendeu, a matilha, os ídolos, cada objeto onde caiu, as poças, o fogo e as bandeiras rasgadas. Só uma
coisa muda: quem estava caçando você volta para casa, com a vida que tinha, para ninguém abrir o jogo já apanhando.

Os arquivos são JSON e dão para ler e editar:

| Sistema | Pasta |
|---|---|
| Windows | `%APPDATA%\ruina-rpg\partidas` |
| Linux | `~/.local/share/ruina-rpg/partidas` |
| macOS | `~/Library/Application Support/ruina-rpg/partidas` |

`partida_1.json` é a de agora, `partida_1.reserva.json` a gravação anterior (o jogo a usa sozinho se a principal estragar) e
`partida_1.apagada.json` a que você recomeçou por cima: para desfazer, feche o jogo e tire o `.apagada` do nome.

**Sistema novo com estado?** Uma parte em `Partida` (`partida.rs`), uma linha em `tira` e uma em `refaz` (`salva.rs`). Guarde por nome, nunca por
posição na tabela. Parte que falta no arquivo vale "como numa partida nova", então partida antiga continua abrindo; só mude `VERSAO` se o
significado de algo que já existe mudar.

## Bichos: o felugem

Gato de fuligem com seis patas, língua comprida e rabo de escova de chaminé. Vive em bando no templo e come a fuligem que os
fogareiros soltam. `bicho.rs` não diz o que ele faz, só o que ele **quer** (comer, limpar os outros, dormir junto, fugir,
seguir quem gosta), e a vontade mais forte ganha.

O resto sai das regras de matéria:

- **epidemia de bêbados**: um lambe a aguardente do chão, os outros limpam o pelo dele, e a bebida passa de língua em língua;
- **pavio que anda**: encharcado de óleo perto do fogo, ele acende e sai correndo;
- **a conta fecha**: o que queima vira fuligem, fuligem vira comida, barriga cheia vira filhote, e quem morre volta a ser fuligem. O bando para de crescer sozinho quando falta comida;
- **a cor é informação**: cinza é fome, preto é barriga cheia, e o que molha o pelo tinge.

Carinho faz um deles se apegar e seguir o herói. Bater faz o que apanhou fugir dele, e quem viu fica desconfiado; comida por perto traz a
confiança de volta aos poucos.

## Raça, natureza e o que se aprende

Vale para felugem e brasenho. São três coisas separadas, e elas se misturam:

- **raça** (`racas.json`) é o corpo: seis de felugem, cinco de brasenho (lobo, mastim, galgo, hiena, raposo). Filhote quase sempre puxa ao bando;
- **natureza** (`naturezas.json`) é o jeito, e não muda. São vinte, e em cada uma um impulso sobe e outro desce, como em Pokémon. A diferença é que aqui
  isso não mexe em número de ataque: muda **como ele age**. Felugem arteiro chama os outros para brincar, mesquinho rosna em cima da comida; brasenho
  matreiro finge o bote (o rabo abanando entrega), altivo não recua, leal acelera quando um companheiro cai. O corpo mostra, e o nome aparece no
  convite de carinho e, no brasenho, ao lado da mira;
- **lições** (`aprende.rs`) são o que a vida ensinou, e mudam o tempo todo. Ninguém é proibido de brincar do lado do fogo: ele se queima e passa a
  desconfiar. Quem viu também aprende um pouco, e o filhote herda metade.

Como aprende: cada um guarda por uns segundos o que estava por perto. Quando sente dor ou prazer, isso leva a culpa ou o crédito, e só surpresa ensina.
Medroso aprende na primeira, valente precisa de duas ou três; medo que não se confirma passa devagar; e **fome vence parte do medo**, então o mesmo bicho
pode se queimar de novo se estiver faminto. Dá para aprender errado (levar um susto comendo e pegar nojo da comida), e é de propósito.
Brasenho aprende com o bote: quem é aparado demora mais e finge mais, quem acerta toma gosto. Os que nascem depois não sabem nada disso.

### Criar conteúdo sem programar

| Quero | Arquivo em `assets/regras/` |
|---|---|
| material ou líquido novo | `materia.json`: calor, ponto de inflamar, quanto molha, escorrega, embriaga, cura, cor |
| objeto novo, ou mudar onde ficam | `coisas.json`: do que é feito, peso, forma, o que tem dentro, com que força quebra |
| bicho: do que gosta, fome, velocidade, tamanho do bando, onde vive | `bichos.json` (espécie nova ainda precisa de um corpo, como `src/felugem.rs`) |
| raça nova: porte, orelha, focinho, pelo, rabo, cor | `racas.json` |
| natureza nova: qual impulso sobe e qual desce | `naturezas.json` |
| arma, golpe, habilidade ou dificuldade | `armas.json`: tempo de cada corte, alcance, dano, postura, empurrão, custo |
| prática, ramo, promessa, amuleto, o que dá ponto | `build.json`: só multiplicadores e fatos, sem código |
| fala que reage ao que o jogador fez | `roteiro.json`: `quando` (fatos), `enquanto` (fatos que ainda não podem ter acontecido), `diz`, `vira` |

Objeto novo também precisa de um modelo com o mesmo `id`, em `ferramentas/coisas.py`.

## Compilar

```sh
cd rpg
cargo run              # a primeira vez demora: o motor inteiro é compilado
cargo run --release    # versão final
```

No Linux são necessários `libasound2-dev libudev-dev pkg-config libwayland-dev libxkbcommon-dev`. Para gerar o `.exe` a partir
do Linux: `cargo build --release --target x86_64-pc-windows-gnu` (com `mingw-w64`). A pasta `assets/` vai junto do executável.

Os modelos estão no Git LFS: rode `git lfs pull` depois de clonar.

## Onde mexer

| Arquivo | O que tem |
|---|---|
| `src/materia.rs` | as regras de fogo, água, óleo e bebida. Conta pura, sem motor, com testes |
| `src/mundo.rs` | roda essas regras dez vezes por segundo em tudo que tem matéria |
| `src/fisica.rs`, `src/coisa.rs` | colisão, andar, empurrar, cair; objetos soltos e como quebram |
| `src/bolsa.rs` | os cinco espaços, pegar, beber, derramar, arremessar, colecionar |
| `src/bicho.rs` | as vontades dos bichos, o bando, o apego, nascer e morrer |
| `src/natureza.rs`, `src/aprende.rs` | os cinco impulsos e as vinte naturezas; como um bicho aprende. Contas puras, com testes |
| `src/raca.rs` | o que varia no corpo de cada raça |
| `src/felugem.rs` | o corpo do felugem: malha feita em código e animação sem gravação, com cada pata plantada no chão. Não decide nada |
| `src/fatos.rs` | o que já aconteceu nesta partida e o roteiro que reage a isso |
| `src/pano.rs` | bandeiras e o pano da cintura: tecido simulado, que queima, rasga e desvia de gente |
| `src/particulas.rs`, `src/manchas.rs`, `src/aparencia.rs` | mostram o que as regras fizeram: chama, vapor, poça, brasa, roupa molhada. Não decidem nada |
| `src/vida.rs` | vida e do que se morre (golpe ou calor) |
| `src/luta.rs` | as regras de luta: golpes, postura, ímpeto, guarda, escolha de alvo. Conta pura, com testes |
| `src/heroi.rs` | o protagonista: o que ele está fazendo e o que pode fazer em seguida |
| `src/arma.rs` | a arma presa na mão, com a matéria dela, e a forja |
| `src/build.rs`, `src/ficha.rs` | o que cada escolha muda, e a tela onde se escolhe (com a promessa) |
| `src/tatico.rs` | parar o tempo e escolher habilidade |
| `src/impacto.rs` | o que faz um golpe pesar: parada, coice da câmera, clarão, número |
| `src/inimigo.rs` | o que todo inimigo tem em comum |
| `src/idolo.rs` | o ídolo. A tabela `BATIDAS` define os golpes dele |
| `src/matilha.rs`, `src/brasenho.rs` | a cabeça dos brasenhos e o corpo deles |
| `src/couro.rs` | pele contínua: as partes do corpo se fundem numa malha só |
| `src/molde.rs` | peças para montar bicho em código: pelo, osso, mola, joelho |
| `src/caminho.rs` | o Caminho: o que acontece quando ele escapa por um triz |
| `src/memoria.rs` | o preço do Caminho e as frases do protagonista |
| `src/camera.rs`, `src/cena.rs`, `src/qualidade.rs` | câmera, luz e níveis de qualidade |
| `src/medidor.rs` | o painel do F3 e o `desempenho.txt` |
| `src/textura.rs`, `src/distancia.rs` | texturas comprimidas e versões simples do que está longe |
| `src/boneco.rs`, `src/lenco.rs`, `src/rastro.rs` | animação, lenço do pescoço, rastro da lâmina e faíscas |
| `src/comando.rs` | teclado, mouse e controle |
| `src/som.rs`, `src/tela.rs`, `src/carga.rs`, `src/mapa.rs` | som, interface, carregamento e colisão |
| `src/partida.rs` | o arquivo de uma partida: formato, disco, reserva. Sem jogo nenhum, com testes |
| `src/salva.rs`, `src/menu.rs` | quando salvar, tirar a foto do mundo e refazê-lo; o menu e a escolha de partida |
| `src/foto.rs` | modo de teste |

## Testar sem jogar

O jogo consegue jogar sozinho um roteiro e tirar fotos, ou só simular a lógica, bem mais rápido que o tempo real:

```sh
cargo run -- --roteiro caminho --fotos 1.1,1.3 --saida capturas/caminho
DIARIO=1 cargo run -- --sem-tela --roteiro joga --fotos 40
```

Roteiros: `corre`, `golpes`, `pesado`, `rola`, `luta`, `caminho`, `apanha`, `joga`, `memoria`; da base, `pega`, `gestos`, `poca`, `pavio`, `bandeira`, `brasa`, `tocha`, `bebado`; do bando, `bando`, `epidemia`, `vela`, `carinho`, `pancada`; do combate, `matilha`, `matilha_esquiva`, `matilha_bruta`, `tatico`, `forja`, `armas`, `ficha`, `promessa`; e, só para fotos, `retrato`, `corpo`, `nave`, `altar`, `idolo`, `felugem`, `brasenho`. `--arma martelo` (ou `laminas`) começa com outra arma. `--semente N` troca o temperamento do bando (no jogo de verdade ela muda a cada partida).

Para medir: `--medir` imprime o custo de cada etapa e as malhas mais pesadas, e `--qualidade leve` fixa o nível.

O teste nunca encosta nas suas partidas. Com `--partidas pasta` ele salva e abre a de lá, e é assim que se confere se tudo volta igual: rode um roteiro,
abra de novo com um roteiro que não existe e compare os dois JSON. `pausa`, `abertura`, `trocas` e `sai` passeiam pelo menu.

Para olhar um ser só, no estúdio: `--estudio --quem felugem --raca 3 --natureza arteiro --esteira 0 --faz bufa --olho 1.2,0.6,1.2,0.3`. `--esteira` é a
velocidade em que ele anda; `--faz` prende numa ação (felugem: `dorme`, `lambe`, `come`, `carinho`, `bebado`, `tomba`, `assusta`, `filhote`, `bufa`,
`espreita`, `xereta`; brasenho: `sacode`); `--frio` apaga o brasenho; `--filme a,b,n` tira n fotos entre dois instantes. No `DIARIO`, cada felugem mostra a
natureza e o que pensa do fogo e da pinga, de −1 (pavor) a 1 (adora).

## Regras da história que o código respeita

- Os Ecos não aparecem. O que existe são as imagens que cada povo inventou para eles. O ídolo **não** é VULKAR.
- O protagonista usa o Caminho (o domínio de ORYND, sinal dos três arcos) sem saber. Nada na tela explica nem dá nome a isso.
- O preço do Caminho é memória: cada uso gasta uma lembrança dele. Ele não percebe, então nenhuma frase gasta pode dizer "esqueci" (há um teste para isso).
- Pagar com lembrança já existe em Karvan (a tinta da Tilde do Letreiro). Quem ensinou aquela tinta é ponta solta do `docs/UNIVERSO.md`: este jogo não responde.

## Como os modelos são feitos

Tudo em `assets/` sai dos programas em `ferramentas/`, em Python com o Blender como biblioteca (`pip install bpy numpy pillow`):
`heroi.py`, `armas.py`, `idolo.py`, `templo.py`, `coisas.py`, `bandeira.py` e `sons.py`. As superfícies passam por um filtro de pincelada (`pincel.py`), que é o que
afasta o visual do realismo.

Nenhum modelo ou animação do jogo de luta é usado aqui. Os dados de origem não ficam no repositório: `ferramentas/baixa.py`
baixa tudo e explica a ordem dos programas. O último passo é sempre `alivia.mjs`, que deixa os `.glb` leves.

## Créditos

- Malha-base do corpo: [MakeHuman / MPFB2](https://static.makehumancommunity.org/) (CC0). O jogo de luta também partiu dela, mas o corpo, o rosto e a roupa daqui foram feitos do zero.
- Movimentos: [Mesh2Motion](https://mesh2motion.org) (CC0), ajustados ao nosso esqueleto.
- Referência de proporção e de passada para os bichos (medidos, nada copiado): os animais do Mesh2Motion (raposa, cão, gato, cavalo) e esculturas do Poly Haven, todos CC0.
- Física: [Avian](https://github.com/avianphysics/avian) (MIT/Apache 2.0).
- Texturas e objetos de cenário: [Poly Haven](https://polyhaven.com) (CC0), repintados.
- Fonte: Barlow Condensed, de The Barlow Project Authors (SIL OFL 1.1, em `assets/fontes/`).
- Sons: sintetizados em `ferramentas/sons.py`.
