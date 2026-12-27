# RPG de Ruina (nome provisório)

RPG de ação em terceira pessoa no universo de Ruina, muito depois de Ruina, quando ninguém mais lembra o que aconteceu.
Feito em Rust com [Bevy](https://bevy.org) 0.20.

Por enquanto é a **base de sistemas** que o jogo todo vai usar, testada numa cena só: um templo de VULKAR em Karvan, montado
dentro do casco de uma nave caída, com dois ídolos que os fiéis construíram.

## Jogar

| Ação | Teclado e mouse | Controle |
|---|---|---|
| Andar / correr | WASD / Shift | analógico esquerdo / R2 |
| Câmera | mouse (clique uma vez na janela para prender; Esc solta) | analógico direito |
| Golpe (combo de 3) | clique esquerdo ou J | X / quadrado |
| Golpe pesado | clique direito ou K | Y / triângulo |
| Esquiva | Espaço | B / círculo |
| Travar a mira | Q ou Tab | R3 |
| Pegar / olhar de perto / fazer carinho | E | A / xis |
| Beber (toque) / derramar (segurar) | F | direcional para cima |
| Arremessar o que está na mão | R | R1 |
| Escolher o que está na mão | 1 a 5 ou rodinha | direcional para os lados |
| Qualidade (alta, média, baixa) | G | |
| Esconder a ajuda | H | |

O jogo desce a qualidade sozinho se ficar abaixo de 42 quadros por segundo.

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

## Bichos: o felugem

Gato de fuligem com seis patas, língua comprida e rabo de escova de chaminé. Vive em bando no templo e come a fuligem que os
fogareiros soltam. `bicho.rs` não diz o que ele faz, só o que ele **quer** (comer, limpar os outros, dormir junto, fugir,
seguir quem gosta), e a vontade mais forte ganha. Cada um nasce com coragem, gula, grude e preguiça próprios.

O resto sai das regras de matéria:

- **epidemia de bêbados**: um lambe a aguardente do chão, os outros limpam o pelo dele, e a bebida passa de língua em língua;
- **pavio que anda**: encharcado de óleo perto do fogo, ele acende e sai correndo;
- **a conta fecha**: o que queima vira fuligem, fuligem vira comida, barriga cheia vira filhote, e quem morre volta a ser fuligem. O bando para de crescer sozinho quando falta comida;
- **a cor é informação**: cinza é fome, preto é barriga cheia, e o que molha o pelo tinge.

Carinho faz um deles se apegar e seguir o herói. Bater faz o que apanhou fugir dele, e quem viu fica desconfiado; comida por perto traz a
confiança de volta aos poucos.

### Criar conteúdo sem programar

| Quero | Arquivo em `assets/regras/` |
|---|---|
| material ou líquido novo | `materia.json`: calor, ponto de inflamar, quanto molha, escorrega, embriaga, cura, cor |
| objeto novo, ou mudar onde ficam | `coisas.json`: do que é feito, peso, forma, o que tem dentro, com que força quebra |
| bicho: do que gosta, fome, velocidade, tamanho do bando, onde vive | `bichos.json` (espécie nova ainda precisa de um corpo, como `src/felugem.rs`) |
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
| `src/felugem.rs` | o corpo do felugem: malha feita em código e animação sem gravação, com cada pata plantada no chão. Não decide nada |
| `src/fatos.rs` | o que já aconteceu nesta partida e o roteiro que reage a isso |
| `src/pano.rs` | bandeiras e o pano da cintura: tecido simulado, que queima, rasga e desvia de gente |
| `src/particulas.rs`, `src/manchas.rs`, `src/aparencia.rs` | mostram o que as regras fizeram: chama, vapor, poça, brasa, roupa molhada. Não decidem nada |
| `src/vida.rs` | vida e do que se morre (golpe ou calor) |
| `src/heroi.rs` | o protagonista. A tabela `COMBO` no topo define o peso de cada golpe |
| `src/inimigo.rs` | o ídolo. A tabela `BATIDAS` define os golpes dele |
| `src/caminho.rs` | o Caminho: o que acontece quando ele escapa por um triz |
| `src/memoria.rs` | o preço do Caminho e as frases do protagonista |
| `src/camera.rs`, `src/cena.rs`, `src/qualidade.rs` | câmera, luz e níveis de qualidade |
| `src/boneco.rs`, `src/lenco.rs`, `src/rastro.rs` | animação, lenço do pescoço, rastro da lâmina e faíscas |
| `src/comando.rs` | teclado, mouse e controle |
| `src/som.rs`, `src/tela.rs`, `src/carga.rs`, `src/mapa.rs` | som, interface, carregamento e colisão |
| `src/foto.rs` | modo de teste |

## Testar sem jogar

O jogo consegue jogar sozinho um roteiro e tirar fotos, ou só simular a lógica, bem mais rápido que o tempo real:

```sh
cargo run -- --roteiro caminho --fotos 1.1,1.3 --saida capturas/caminho
DIARIO=1 cargo run -- --sem-tela --roteiro joga --fotos 40
```

Roteiros: `corre`, `golpes`, `pesado`, `rola`, `luta`, `caminho`, `apanha`, `joga`, `memoria`; da base, `pega`, `gestos`, `poca`, `pavio`, `bandeira`, `brasa`, `tocha`, `bebado`; do bando, `bando`, `epidemia`, `vela`, `carinho`, `pancada`; e, só para fotos, `retrato`, `corpo`, `nave`, `altar`, `idolo`, `felugem`. `--semente N` troca o temperamento do bando (no jogo de verdade ela muda a cada partida).

## Regras da história que o código respeita

- Os Ecos não aparecem. O que existe são as imagens que cada povo inventou para eles. O ídolo **não** é VULKAR.
- O protagonista usa o Caminho (o domínio de ORYND, sinal dos três arcos) sem saber. Nada na tela explica nem dá nome a isso.
- O preço do Caminho é memória: cada uso gasta uma lembrança dele. Ele não percebe, então nenhuma frase gasta pode dizer "esqueci" (há um teste para isso).
- Pagar com lembrança já existe em Karvan (a tinta da Tilde do Letreiro). Quem ensinou aquela tinta é ponta solta do `docs/UNIVERSO.md`: este jogo não responde.

## Como os modelos são feitos

Tudo em `assets/` sai dos programas em `ferramentas/`, em Python com o Blender como biblioteca (`pip install bpy numpy pillow`):
`heroi.py`, `idolo.py`, `templo.py`, `coisas.py`, `bandeira.py` e `sons.py`. As superfícies passam por um filtro de pincelada (`pincel.py`), que é o que
afasta o visual do realismo.

Nenhum modelo ou animação do jogo de luta é usado aqui. Os dados de origem não ficam no repositório: `ferramentas/baixa.py`
baixa tudo e explica a ordem dos programas.

## Créditos

- Malha-base do corpo: [MakeHuman / MPFB2](https://static.makehumancommunity.org/) (CC0). O jogo de luta também partiu dela, mas o corpo, o rosto e a roupa daqui foram feitos do zero.
- Movimentos: [Mesh2Motion](https://mesh2motion.org) (CC0), ajustados ao nosso esqueleto.
- Física: [Avian](https://github.com/avianphysics/avian) (MIT/Apache 2.0).
- Texturas e objetos de cenário: [Poly Haven](https://polyhaven.com) (CC0), repintados.
- Fonte: Barlow Condensed, de The Barlow Project Authors (SIL OFL 1.1, em `assets/fontes/`).
- Sons: sintetizados em `ferramentas/sons.py`.
