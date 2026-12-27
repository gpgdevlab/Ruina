# RPG de Ruina (nome provisório)

RPG de ação em terceira pessoa no universo de Ruina, muito depois de Ruina, quando ninguém mais lembra o que aconteceu.
Feito em Rust com [Bevy](https://bevy.org) 0.20.

Esta é a primeira cena jogável: um templo de VULKAR em Karvan, montado dentro do casco de uma nave caída, com dois ídolos que
os fiéis construíram.

## Jogar

| Ação | Teclado e mouse | Controle |
|---|---|---|
| Andar / correr | WASD / Shift | analógico esquerdo / R2 |
| Câmera | mouse (clique uma vez na janela para prender; Esc solta) | analógico direito |
| Golpe (combo de 3) | clique esquerdo ou J | X / quadrado |
| Golpe pesado | clique direito ou K | Y / triângulo |
| Esquiva | Espaço | B / círculo |
| Travar a mira | Q ou Tab | R3 |
| Olhar de perto | E | A / xis |
| Qualidade (alta, média, baixa) | G | |
| Esconder a ajuda | H | |

O jogo desce a qualidade sozinho se ficar abaixo de 42 quadros por segundo.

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
| `src/heroi.rs` | o protagonista. A tabela `COMBO` no topo define o peso de cada golpe |
| `src/inimigo.rs` | o ídolo. A tabela `BATIDAS` define os golpes dele |
| `src/caminho.rs` | o Caminho: o que acontece quando ele escapa por um triz |
| `src/memoria.rs` | o preço do Caminho e as frases do protagonista |
| `src/camera.rs`, `src/cena.rs`, `src/qualidade.rs` | câmera, luz e níveis de qualidade |
| `src/boneco.rs`, `src/lenco.rs`, `src/rastro.rs` | animação, pano, rastro da lâmina e faíscas |
| `src/comando.rs` | teclado, mouse e controle |
| `src/som.rs`, `src/tela.rs`, `src/carga.rs`, `src/mapa.rs` | som, interface, carregamento e colisão |
| `src/foto.rs` | modo de teste |

## Testar sem jogar

O jogo consegue jogar sozinho um roteiro e tirar fotos, ou só simular a lógica, bem mais rápido que o tempo real:

```sh
cargo run -- --roteiro caminho --fotos 1.1,1.3 --saida capturas/caminho
DIARIO=1 cargo run -- --sem-tela --roteiro joga --fotos 40
```

Roteiros: `corre`, `golpes`, `pesado`, `rola`, `luta`, `caminho`, `apanha`, `joga`, `memoria`; e, só para fotos, `retrato`, `corpo`, `nave`, `altar`, `idolo`.

## Regras da história que o código respeita

- Os Ecos não aparecem. O que existe são as imagens que cada povo inventou para eles. O ídolo **não** é VULKAR.
- O protagonista usa o Caminho (o domínio de ORYND, sinal dos três arcos) sem saber. Nada na tela explica nem dá nome a isso.
- O preço do Caminho é memória: cada uso gasta uma lembrança dele. Ele não percebe, então nenhuma frase gasta pode dizer "esqueci" (há um teste para isso).
- Pagar com lembrança já existe em Karvan (a tinta da Tilde do Letreiro). Quem ensinou aquela tinta é ponta solta do `docs/UNIVERSO.md`: este jogo não responde.

## Como os modelos são feitos

Tudo em `assets/` sai dos programas em `ferramentas/`, em Python com o Blender como biblioteca (`pip install bpy numpy pillow`):
`heroi.py`, `idolo.py`, `templo.py` e `sons.py`. As superfícies passam por um filtro de pincelada (`pincel.py`), que é o que
afasta o visual do realismo.

Nenhum modelo ou animação do jogo de luta é usado aqui. Os dados de origem não ficam no repositório: `ferramentas/baixa.py`
baixa tudo e explica a ordem dos programas.

## Créditos

- Malha-base do corpo: [MakeHuman / MPFB2](https://static.makehumancommunity.org/) (CC0). O jogo de luta também partiu dela, mas o corpo, o rosto e a roupa daqui foram feitos do zero.
- Movimentos: [Mesh2Motion](https://mesh2motion.org) (CC0), ajustados ao nosso esqueleto.
- Texturas e objetos de cenário: [Poly Haven](https://polyhaven.com) (CC0), repintados.
- Fonte: Barlow Condensed, de The Barlow Project Authors (SIL OFL 1.1, em `assets/fontes/`).
- Sons: sintetizados em `ferramentas/sons.py`.
