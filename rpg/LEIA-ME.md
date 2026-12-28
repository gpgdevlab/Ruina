# Roguelike de Ruina (nome provisório)

Roguelike de ação em pixel art, visto de cima, no universo de Ruina, muito depois de Ruina, quando ninguém mais lembra o que aconteceu.
Feito em Rust com [Bevy](https://bevy.org) 0.20.

Karvan guarda um templo de VULKAR dentro do casco de uma nave caída. Você é uma pessoa comum e desce para acender uma vela por alguém. São seis
andares sorteados (dormitórios, cisternas, fornalhas) e, no fundo, a nave com o altar.

**A nave trazia mais gente.** Cada vela acesa no fundo pode destrancar a casa de outro povo que ficou preso ali, e a descida passa a sortear entre os
lugares abertos: com uma vela, **o Viveiro, da gente de Selvara**; com duas, **as Salinas, da gente de Ossara**; com três, **a Vigília, da gente de Nocthera**; com quatro, **o Vão, da gente da Ruína**. O plano dos outros está em `CONCEITO.md`.

**Quem cai não volta.** Começa outra pessoa, com outro nome, outro ofício e outra vela. Quem caiu fica no andar em que caiu, com a arma que usava e a
vela que não acendeu; o felugem que andava junto continua por perto e ainda sabe o que aprendeu. Quem chega ao altar acende a própria vela e as que recolheu.

## Jogar

| Ação | Teclado e mouse | Controle |
|---|---|---|
| Andar / correr | WASD / Shift | analógico esquerdo / R2 |
| Mirar | mouse | analógico direito |
| Golpe (combo) | clique esquerdo ou J | X / quadrado |
| Golpe pesado | clique direito ou K | Y / triângulo |
| Esquiva | Espaço | B / círculo |
| Defender; em cima da hora, apara | Ctrl, C ou botão lateral do mouse | L2 |
| Chute (defendendo) | clique esquerdo | X / quadrado |
| Parar o tempo e escolher habilidade | Tab | L1 |
| Trocar de arma | X | direcional para baixo |
| Travar a mira | Q | R3 |
| Ficha do personagem | I | Start |
| Menu: partidas, salvar e sair | Esc | Select |
| Pegar / olhar de perto / fazer carinho / pôr a arma na brasa ou melhorar / prometer / descer | E | A / xis |
| Beber (toque) / derramar (segurar) | F | direcional para cima |
| Arremessar o que está na mão | R | R1 |
| Escolher o que está na mão | 1 a 5 ou rodinha | direcional para os lados |
| Painel de desempenho | F3 | |
| Mostrar a ajuda inteira, ou esconder | H | |
| Números de dano | N | |

## Pixel art feita de 3D

Ninguém desenhou quadro a quadro. O jogo monta a cena em 3D, desenha numa tela de uns 480 por 270 pontos e amplia cada ponto por um número inteiro
(`src/qualidade.rs`). Depois `src/pixel.rs` troca cada ponto por uma das 32 cores da paleta do lugar, põe contorno escuro e faz a sombra em riscos. Quando dois ou mais bichos encostam, a pessoa de quem joga ganha um contorno claro, e quando ela cai o resto da cena escurece.

Foi escolhido assim porque os golpes, os panos e os bichos já se mexiam em 3D: desenhar cada raça, arma e direção à mão seriam milhares de quadros. O
preço é que o desenho não tem o capricho de um sprite feito à mão. De quebra, a tela pequena custa bem menos para a placa de vídeo.

A letra (`ferramentas/letra.py`) é do jogo também: um quadradinho dela é um ponto da tela. O F3 mostra quanto cada etapa custa, e o resumo vai para
`desempenho.txt` quando o jogo fecha.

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

| Arma | Para quê |
|---|---|
| facão | o equilíbrio, e o único que atravessa a briga (Investida) |
| martelo de forja | lento, quebra postura e joga longe |
| lâminas curtas | rápidas, enchem o ímpeto e passam o que estiver nelas |
| arpão de cais | **distância**: na ponta dói mais, colado quase nada; Fisga puxa quem está longe |
| sabre de corda | **contra-ataque**: apara fácil, e o golpe logo depois de aparar é uma resposta que atravessa |
| punhos de sucata | **agarrar**: o golpe pesado arremessa o inimigo para onde você estiver andando |

O estilo vem com a arma: não há postura para trocar num botão. Quem é arremessado se machuca no que encontrar (parede, móvel, outro
inimigo, uma poça em chamas). Os grandes só saem do chão de postura quebrada.

Cada ofício chega com uma arma; as outras se acham no caminho ou com quem caiu. Quanto mais fundo, mais dói apanhar (15% por andar).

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

### Melhorar a arma

Todo depósito tem uma **peça trabalhada**. Com uma no bolso, E num fogareiro oferece três melhorias para a arma da mão, e você escolhe uma.
Cabem três por arma, cada uma deixa um anel da cor dela no cabo, e todas vão embora com quem as fez. Metade são números; a outra metade
mexe no mundo: o *miolo de brasa* nunca esfria (e acende o que não devia), o *cabo que brota* sara quem o mantém molhado, o *badalo* abala
quem está perto e acorda o andar inteiro. A oferta sai da semente: fechar e abrir de novo não sorteia outra vez.

## Os que ficaram: seres antigos, mudados

Gente e coisas do tempo de *Ruina*, depois de muito tempo sozinhas (`mudados.rs`).

- **Oco**: a roupa que continuou cuidando da casa. Manso, até quebrarem um móvel ou levarem a comida.
- **Duelista**: cumprimenta, espera e responde. Cada choque de lâmina dá corda nele; sem luta, para.
- **Serpe**: anda por baixo do chão. Só apanha quando sai, ou com golpe que sacode o chão.
- **Peregrino**: só anda quando ninguém olha.
- **Mão**: um punho de ferro velho. Bate, agarra e dá peteleco no que estiver solto.
- **Mascarada**: três caras, três jeitos de lutar. Olhe a cara antes do golpe.

### Uns pelos outros

Vale para todas as espécies (`manha.rs`): quem vê você **chama** os vizinhos (o anel no chão é o alcance do grito), o ferido **recua** para
onde sara (o brasenho para o fogo, quem é de planta para a água, os outros para trás de um companheiro) e quem espera a vez **cerca**.

## Bichos do lugar

Nem tudo que se mexe é inimigo (`fauna.rs`).

- Mansos: a **mariposa** vai para a luz e às vezes pega fogo; o **casqueiro** junta coisas do chão, e virado larga tudo; o **sineiro**, com susto, toca e chama quem estiver perto (mel cala).
- No meio: o **musgueiro** pasta em paz. Mexeram com ele, investe reto e atropela quem estiver na frente, inclusive os seus inimigos.
- Bravos: o **breu** só caça no escuro, e a luz o desmancha; o **agulheiro** é cego e atira no barulho.

## Os Forjados

Guardam as imagens de VULKAR, do segundo andar de Karvan para baixo. Dormem de joelhos; chegar perto ou correr por ali acorda. Quem manda na forma deles é o calor.

- **Frio**: fechado, devagar, com a chapa na frente. A luta esquenta o ferro, e bater na chapa esquenta mais depressa.
- **Em brasa**: as placas abrem. Fica sem guarda e mais ligeiro, e cospe escória onde você está e onde vai estar.
- **Com pressão demais**: para, apita, e um círculo cresce no chão. Depois estoura e machuca quem estiver dentro, seja quem for. A chapa vai junto, e daí em diante ele esquenta mais rápido.
- **Quebrar a postura durante o apito** solta a pressão sem estouro.
- **Água em ferro quente trinca.** Tira vida e derruba a guarda. Em ferro frio, só molha.

## O Viveiro

Abre com a primeira vela. Para ver sem ter que chegar ao fundo antes: `ruina-rpg --velas 1 --direto` e uma partida nova (no pacote de Windows, é o `comecar_no_viveiro.bat`).

- **Os elfos moram ali, e você é a visita.** Nenhum começa hostil. Cada um tem um humor com você, que só muda pelo que **ele** viu, e passa de um para o
  outro de perto. Quebrar planta, pôr fogo, pegar comida e bater em alguém pesa contra; regar planta, apagar fogo e fazer carinho em felugem pesa a favor.
  Quem se irrita briga (vigia, jardineiro) ou foge (quem reza, criança). Criança não entra na luta: nenhum golpe chega nela.
- **Quem é de confiança não entra na briga** quando a imagem acorda. Quando ela cai, a briga acaba.
- **Os Enraizados** fingem que são árvore. Os de copa lisa saram depressa, os de botões amarelos soltam brotos; os dois saram na água e, derrubados em chão molhado, rebrotam. Fogo resolve, mas ardem alguns
  segundos antes de cair, andando, e fogo no Viveiro tem dono.
- **A imagem de ELYNDRA** é de madeira viva: sara na água da vala, pede ajuda na metade da vida e, de longe, bate no chão para uma fila de raízes
  sair até onde você está. A terra racha antes.

## As Salinas

Abre com a segunda vela. Para ver antes: `ruina-rpg --velas 2 --povo 2` e uma partida nova (no Windows, `comecar_nas_salinas.bat`).

- **Os Guardiões de Sal** são estátuas de gente antiga. Quem anda ou trota passa. Quem corre, rola ou bate perto deles acorda os que estiverem ali.
  O escudo cobre a frente: golpe leve quase não entra, e dois seguidos levam um revide. Golpe pesado abre a guarda; dar a volta também resolve.
- **O sal fica no chão.** O golpe pesado deles deixa cristais que cortam quem pisa. Um golpe seu limpa, água também.
- **Água desfaz sal**: machuca o guardião e amolece o escudo. Mas ali água é contada, e o povo vê.
- **A gente de Ossara confia em quem escuta.** Cada história ouvida até o fim conta a favor. Bater num avô que estava quieto pesa muito contra.
- **A imagem de AURETH** cerca você com um anel de sal que tem duas saídas e, na primeira vez que cairia, fica.

## A Vigília

Abre com a terceira vela. A partir daí, cada descida passa por dois dos povos abertos, sorteados. Para ver antes: `ruina-rpg --velas 3 --povo 3` (no Windows, `comecar_na_vigilia.bat`).

- **Os Repetidos** são figuras de vidro negro. Quem chega vira o modelo deles: andam atrás de você pelo caminho que você fez, com um pouco de atraso, e não atacam.
  Mas repetem tudo. Cada golpe que veem volta para você, do mesmo tipo: leve volta leve, pesado volta pesado. Parou de bater, eles esvaziam a fila e param.
- **Onde há luz, o golpe deles fica parado no ar** e acontece de novo um pouco depois. O risco no chão mostra o que ele vai acertar, e acerta qualquer um, inclusive o dono. Um golpe seu quebra.
- **As lamparinas se acendem e se apagam**: com `E`, com água, com fogo, ou com o vento do seu golpe. No escuro não há golpe repetido.
- **A gente de Nocthera guarda a luz.** Apagar na frente deles é desaforo; acender é gentileza. Quem cuida delas acende de novo o que você apagou.
- **Vidro quente e molhado trinca.**
- **A imagem de SYLTH** bate onde você ainda vai estar e, uma vez, volta alguns segundos atrás enquanto os últimos golpes dela acontecem todos de novo.

## O Vão

Abre com a quarta vela. Para ver antes: `ruina-rpg --velas 4 --povo 4` (no Windows, `comecar_no_vao.bat`).

- **Os Deslembrados só estão ali enquanto você olha.** Olhado, um deles aparece e anda devagar. Virou as costas, ele some e vem depressa, por trás. Sumido, não dá para mirar nele, mas o golpe acerta.
- **O pó conta.** Cada passo deixa pegada, mesmo de quem não se vê. Só que, ao sumir, às vezes ele deixa também um rastro falso, que anda reto e acaba.
- **Sujo, não some mais.** Água, óleo, comida ou fogo: o que cobre o corpo dele continua à vista. Há moringas perto deles.
- **A gente da Ruína não guarda raiva, nem amizade.** Saiu da vista, o humor deles volta para o meio. O que não perdoam na hora é quebrar coisas: um objeto é a prova de que alguém existiu.
- **A imagem de NHEVAR** some, abre um buraco no chão onde estava e volta pelas suas costas. Quem pisa no buraco se machuca, e isso vale para todos; rolar por cima passa.
  A que guarda a descida vira três na metade da vida. As falsas não machucam, caem com um golpe e não fazem sombra.

## O Cais

Abre com a quinta vela. Para ver antes: `ruina-rpg --velas 5 --povo 5` (no Windows, `comecar_no_cais.bat`).

- **Os arcos ligam dois lugares.** Entrou por um, saiu pelo outro, no mesmo sentido e na mesma velocidade. Vale para você, para bicho, para inimigo e para o que você jogar.
- **Os Desviantes correm em linha reta**, e a linha aparece no chão antes. Ela para de seguir você um pouco antes do bote: é aí que se sai. Às vezes ela entra por um arco e sai por outro, do seu lado.
- **Parede e coluna os derrubam.** O bote também acerta outros Desviantes. Aparar funciona.
- **Ficar colado neles** faz trocarem de lugar com um companheiro, ou com você. Os aros no chão mostram quem vai para onde.
- **O que você joga neles volta.** Logo depois de devolver, eles não conseguem devolver de novo.
- **A gente de Aureon gosta de quem atravessa.** Passar por um arco perto deles conta a favor.
- **Na última sala não há imagem.** Três Desviantes guardam um pedestal vazio, e a descida abre quando os três caem.

## Partidas

O jogo salva sozinho em um de três espaços: a cada minuto, logo depois de algo marcante (um inimigo caiu, você prometeu, um felugem se apegou,
o Caminho escapou, a ficha fechou), ao abrir o menu e ao sair, mesmo pelo X da janela. No meio da luta ele espera acabar.

**Não existe carregar um save anterior, e é de propósito.** O preço do Caminho é perder memórias; se desse para recarregar, não custaria nada.

Volta tudo: o andar, quem já ficou pelo caminho, o herói, a build e as armas (a que estava em brasa continua em brasa), a bolsa, as lembranças, o que já aconteceu e já foi dito, cada
felugem com raça, natureza e o que aprendeu, a matilha, os ídolos, os elfos (com o humor de cada um), os Enraizados, cada objeto onde caiu, as poças, o fogo e as bandeiras rasgadas. Só uma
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
| arma, golpe, habilidade ou dificuldade | `armas.json`: tempo de cada corte, alcance, dano, postura, empurrão, custo, `jeito` (o estilo) |
| melhoria de arma | `build.json`, em `melhorias` |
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
| `src/pano.rs` | bandeiras e o pano da cintura: tecido simulado, que queima, é cortado pela lâmina, não atravessa parede e desvia de gente |
| `src/particulas.rs`, `src/manchas.rs`, `src/aparencia.rs` | mostram o que as regras fizeram: chama, vapor, poça, brasa, roupa molhada. Não decidem nada |
| `src/vida.rs` | vida e do que se morre (golpe ou calor) |
| `src/luta.rs` | as regras de luta: golpes, postura, ímpeto, guarda, escolha de alvo. Conta pura, com testes |
| `src/heroi.rs` | o protagonista: o que ele está fazendo e o que pode fazer em seguida |
| `src/arma.rs` | a arma presa na mão, com a matéria dela, e a forja |
| `src/ferro.rs` | o desenho do arpão, do sabre, dos punhos e da peça, e as melhorias que não são número |
| `src/arremesso.rs` | quem foi arremessado, e no que ele bate |
| `src/mudados.rs`, `src/fauna.rs` | os seres antigos e os bichos do lugar |
| `src/manha.rs` | chamar, recuar e cercar |
| `src/build.rs`, `src/ficha.rs` | o que cada escolha muda, e a tela onde se escolhe (com a promessa) |
| `src/tatico.rs` | parar o tempo e escolher habilidade |
| `src/impacto.rs` | o que faz um golpe pesar: parada, coice da câmera, clarão, número |
| `src/inimigo.rs` | o que todo inimigo tem em comum |
| `src/idolo.rs` | o ídolo. A tabela `BATIDAS` define os golpes dele |
| `src/elfo.rs` | os moradores de Selvara, Ossara, Nocthera, A Ruína e Aureon: humor, rotina, luta e corpo |
| `src/repetido.rs` | os Repetidos e os golpes que ficam parados no ar |
| `src/forjado.rs` | os Forjados: as formas, a escória e o estouro |
| `src/desviante.rs` | os Desviantes: o bote em linha reta, a troca de lugar e o que devolvem |
| `src/passagem.rs` | os arcos que ligam dois lugares, para gente, bicho e objeto; e o pedestal |
| `src/pista.rs` | o que os povos ainda fechados deixam pelos outros andares |
| `src/deslembrado.rs` | os Deslembrados, as pegadas, os buracos no chão e as imagens falsas |
| `src/lume.rs` | as lamparinas da Vigília, e onde há luz |
| `src/guardiao.rs` | os Guardiões de Sal e os cristais que ficam no chão |
| `src/falas.rs` | o que cada povo diz e conta, com o teste que não deixa entregar segredo |
| `src/raiz.rs` | os Enraizados e os brotos |
| `src/verde.rs` | planta, raiz e cabelo desenhados em código |
| `src/balao.rs` | a fala em cima da cabeça de quem fala |
| `src/matilha.rs`, `src/brasenho.rs` | a cabeça dos brasenhos e o corpo deles |
| `src/couro.rs` | pele contínua: as partes do corpo se fundem numa malha só |
| `src/molde.rs` | peças para montar bicho em código: pelo, osso, mola, joelho |
| `src/caminho.rs` | o Caminho: o que acontece quando ele escapa por um triz |
| `src/memoria.rs` | o preço do Caminho e as frases do protagonista |
| `src/andar.rs` | sorteia um andar: salas, corredores, quem mora em cada uma. A mesma semente dá sempre o mesmo andar; com testes |
| `src/jornada.rs`, `src/pessoa.rs` | a descida, quem ficou pelo caminho e o altar; quem é a próxima pessoa |
| `src/ser.rs` | as cores de cada pessoa e a luz de quem é vivo |
| `src/camera.rs`, `src/cena.rs`, `src/qualidade.rs` | câmera, luz e cenário, tamanho da tela do jogo |
| `src/pixel.rs` | a paleta, o contorno e os riscos de sombra |
| `src/medidor.rs` | o painel do F3 e o `desempenho.txt` |
| `src/textura.rs` | texturas comprimidas |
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

Roteiros: **`jornada`** joga uma partida inteira (acha a guardiã, briga, desce, morre e recomeça); `corre`, `golpes`, `pesado`, `rola`, `luta`, `caminho`,
`apanha`, `joga`; da base, `pega`, `gestos`, `poca`, `pavio`, `bandeira`, `talho` (corta uma), `brasa`, `tocha`, `bebado`; do bando, `bando`, `epidemia`, `vela`, `carinho`,
`pancada`; do combate, `matilha`, `matilha_esquiva`, `matilha_bruta`, `bolo` (quatro em volta e uma morte), `tatico`, `forja`, `armas`, `ficha`, `promessa`; e, só para fotos, `retrato`, `corpo`,
`nave`, `altar`, `idolo`, `felugem`, `brasenho`; do Viveiro, `visita` (com `--velas 1 --andar 2` e `--quem vaso`, `elfo`, `raiz` ou `imagem`; em Karvan, `--andar 2 --quem forjado --faz assiste`; nas Salinas, `--velas 2 --povo 2 --andar 2 --quem guardiao`; na Vigília, `--velas 3 --povo 3 --andar 2 --quem repetido --faz luz`; no Vão, `--velas 4 --povo 4 --andar 2 --quem deslembrado`, ou `--andar 3 --quem guarda --faz duro` para ver a luta da imagem inteira; no Cais, `--velas 5 --povo 5 --andar 2 --quem desviante --faz foge`, ou `--quem pedestal`), `cais` (`--quem arco` ou `--quem vazio`), `pista` (`--velas N` escolhe de que povo). `--andar N` escolhe o andar (0 a 5; sem isso é a nave), `--arma martelo` (ou `laminas`) começa com outra
arma e `--semente N` troca os andares e o temperamento do bando.

Para medir: `--medir` imprime o custo de cada etapa e as malhas mais pesadas.

O teste nunca encosta nas suas partidas. Com `--partidas pasta` ele salva e abre a de lá, e é assim que se confere se tudo volta igual: rode um roteiro,
abra de novo com um roteiro que não existe e compare os dois JSON. `pausa`, `abertura`, `trocas` e `sai` passeiam pelo menu.

Para olhar um ser só, no estúdio: `--estudio --quem felugem --raca 3 --natureza arteiro --esteira 0 --faz bufa --olho 1.2,0.6,1.2,0.3`. `--esteira` é a
velocidade em que ele anda; `--faz` prende numa ação (felugem: `dorme`, `lambe`, `come`, `carinho`, `bebado`, `tomba`, `assusta`, `filhote`, `bufa`,
`espreita`, `xereta`; brasenho: `sacode`); `--frio` apaga o brasenho; `--filme a,b,n` tira n fotos entre dois instantes. No `DIARIO`, cada felugem mostra a
natureza e o que pensa do fogo e da pinga, de −1 (pavor) a 1 (adora).

## Regras da história que o código respeita

- Ninguém sabe o que a nave ia fazer com as imagens. Quem mora nela conta versões que não batem, e nenhuma é a certa.
- O Eco de Ossara tem dois nomes de propósito: DURAM é o antigo, o de Ruina; AURETH é como chegou até aqui.
- Os Ecos não aparecem. O que existe são as imagens que cada povo inventou para eles. O ídolo **não** é VULKAR.
- O protagonista usa o Caminho (o domínio de ORYND, sinal dos três arcos) sem saber. Nada na tela explica nem dá nome a isso.
- O preço do Caminho é memória: cada uso gasta uma lembrança dele. Ele não percebe, então nenhuma frase gasta pode dizer "esqueci" (há um teste para isso).
- Pagar com lembrança já existe em Karvan (a tinta da Tilde do Letreiro). Quem ensinou aquela tinta é ponta solta do `docs/UNIVERSO.md`: este jogo não responde.

## Como os modelos são feitos

Tudo em `assets/` sai dos programas em `ferramentas/`, em Python com o Blender como biblioteca (`pip install bpy numpy pillow`):
`heroi.py`, `armas.py`, `idolo.py`, `templo.py`, `coisas.py`, `bandeira.py` e `sons.py`. A letra sai de `letra.py`.
`ferramentas/estilos/` guarda as amostras dos outros estilos testados antes de decidir pela pixel art.

Nenhum modelo ou animação do jogo de luta é usado aqui. Os dados de origem não ficam no repositório: `ferramentas/baixa.py`
baixa tudo e explica a ordem dos programas. O último passo é sempre `alivia.mjs`, que deixa os `.glb` leves.

## Créditos

- Malha-base do corpo: [MakeHuman / MPFB2](https://static.makehumancommunity.org/) (CC0). O jogo de luta também partiu dela, mas o corpo, o rosto e a roupa daqui foram feitos do zero.
- Movimentos: [Mesh2Motion](https://mesh2motion.org) (CC0), ajustados ao nosso esqueleto.
- Referência de proporção e de passada para os bichos (medidos, nada copiado): os animais do Mesh2Motion (raposa, cão, gato, cavalo) e esculturas do Poly Haven, todos CC0.
- Física: [Avian](https://github.com/avianphysics/avian) (MIT/Apache 2.0).
- Texturas e objetos: [Poly Haven](https://polyhaven.com) (CC0), repintados.
- Letra: desenhada para o jogo em `ferramentas/letra.py`.
- Sons: sintetizados em `ferramentas/sons.py`.
