# Remodelagem dos lutadores

Troca o desenho (malha, roupa, cabelo, olhos) e corrige as poses que vieram do jogo antigo (braço, perna, pé e altura do chão). O tempo e o
dano dos golpes não mudam. Quem luta com arma acerta com ela (osso `arma`), não mais com a mão.

| Arquivo | O que faz |
|---|---|
| `base.py` | abre o modelo, cria peças, roupa justa, olhos colados no rosto, panos e cabelo com física |
| `pano.py` | simula panos e mechas (dinâmica por posições) em todas as animações e grava em ossos |
| `corpo.py` | o corpo medido em cápsulas com a forma da malha: é nele que pano, arma e braço batem |
| `juntas.py` | acerta braços, mãos, pernas e pés: cada junta dobra para o lado certo, sem a mão e o pé saírem do lugar na tela |
| `gestos.json` | os gestos refeitos à mão, com o motivo de cada um |
| `assenta.py` | assenta o corpo no chão em cada quadro e não deixa a arma entrar no piso |
| `novas.py` | animações que saem das que já existem: apanhar agachado e, para quem não tem, a corrida |
| `gancho.py` | a animação do gancho, a partir do direto e do agachamento |
| `rola.py` | a rolada para trás ao levantar, a partir da queda, do agachamento e da guarda |
| `ponta_da_haste.py` | grava a ponta e o cabo da arma de haste (Iskra), para o jogo saber onde ela acerta |
| `poses/<id>.npz` | as poses prontas de cada lutador, já corrigidas: é daqui que o `pano.py` parte (o lobo do Varko tem as dele: `varko_lobo.npz`) |
| `<id>.py` | o modelo novo de cada lutador (todos, menos o Hexagor, que já nasceu neste padrão e não tem pano) |
| `irmas.py` | o corpo que Nyra, Sael e Varko têm em comum |
| `nyra_mensageira.py`, `sael_sentinela.py` | a primeira roupa das irmãs, que virou skin. As skins FUTURISTA e a própria de cada uma são recolors dela |
| `irmas_roupa.py`, `nyra.py`, `sael.py` | a roupa normal de agora, da terra de cada uma: mergulhadora de Salmara e guarda da cidadela da chama verde. Parte do modelo da roupa antiga (`modelos/nyra_mensageira.blend`, `sael_sentinela.blend`), tira a roupa e veste a nova no mesmo corpo, com os mesmos ossos: a luta não muda. As skins com a roupa antiga têm folha própria (`<id>_bicho`) |
| `varko_poses.py` | poses da forma de lobo do Varko, com as ferramentas na palma da mão |
| `maos.py` | confere se a mão está proporcional à cabeça e ao pulso |
| `natural.py` | confere, em todos os quadros, pano que atravessa o corpo, volume que não existe, pano que sobe ou treme e olho saltado |
| `thor_martelo.py` | Thor sem o martelo e o martelo girando sozinho |
| `kobar_lanca.py` | Kobar sem a lança e a lança sozinha (voando e cravada) |
| `punho_poses.py` | guarda e golpes de punho de quem arremessou a própria lança (`novos_20_12/golpes_kobar_punho.py`). Com `novo` no lugar das poses, serve para um lutador sem arma que nunca teve folha (Vigia Oco). Depois passa por `assenta.py`, `pano.py`, `kobar_lanca.py` (sem a lança) e `atlas_novo.py ... punho=1`, que grava `sem/<folha>_punho.json` |
| `lanca_poses.py` | as poses do Kobar e do Ilvar: a guarda e os golpes com as duas mãos na haste; empurra a haste para o lado até ela sair do corpo. No Zahrak (`cfg["mestre"] = "l"`) quem leva a arma é a mão esquerda |
| `corrente.py` | a corrente e o balde do Zahrak, elo por elo: roda depois de `assenta.py`. Na pose, `bal` é onde a alça do balde está, `cl` quanto de corrente ele soltou e `bw` 0 deixa o balde solto, só com a física |
| `haste.py` | confere se a haste passa por dentro do corpo em algum quadro |
| `kobar_skins.py` | as skins do Kobar com roupa, cabelo e lança próprios (Futurista, Arpoador, Manto do Reino, Travessia no Gelo) |
| `ilvar_skins.py` | as skins do Ilvar com roupa, máscara e arco próprios (Caçador de Verão, O de Amanhã) |
| `crysse_skins.py` | as skins da Crysse com modelo próprio (Degelo, Antes do Gelo); a entrada é a Crysse de antes da remodelagem |
| `aster.py`, `aster_aneis.py` | o Aster. Os dois anéis da cabeça têm osso próprio (`anel_a`, `anel_b`): o segundo script, rodado depois do `assenta.py`, faz os anéis atrasarem quando a cabeça vira e darem voltas inteiras nos especiais |
| `aster_skins.py` | as skins do Aster com modelo próprio (Rua de Papel, Carta do Céu). Rodar o `aster_aneis.py` de novo em cada uma: a rosa dos ventos e o horizonte giram em volta do próprio eixo, não no eixo dos anéis |
| `tilde.py` | a Tilde, sobre o corpo da Sael. A saia abre na frente e é larga do lado da câmera (a física precisa de folga para não atravessar a perna); os riscos de tinta dos braços seguem a pele (`pincelada`) |
| `tilde_skins.py` | as skins da Tilde com modelo próprio (Letreiro Aceso, Primeira Placa). O colete da jovem é uma `casca` da mesma malha da camisa, só mais para fora: assim uma nunca atravessa a outra |
| `cambara_skins.py` | as skins da Cambara com modelo próprio (Flor da Noite, Flor de Chapa). `asas()` refaz as pétalas em cima dos mesmos ossos, então poses, física e alcance não mudam. Na de chapa a solda corre no comprimento: emenda atravessada deixava a pétala com cara de foguete |
| `cambara.py` | a Cambara, sobre o corpo da Sael. As cinco pétalas são rígidas com ossos próprios (`petala<p>_<1..5>`), não pano |
| `cambara_petalas.py` | pose e física das pétalas em cada quadro (roda depois do `assenta.py`): atraso, chão e distância do corpo. As poses vêm de `novos_20_12/golpes_cambara.py` |
| `zahrak_skins.py` | as skins do Zahrak com modelo próprio (Guardião da Cheia, Poço Seco); a água e a areia que caem do balde são uma tira de pano presa só em cima |
| `vigia.py`, `vigia_gaveta.py` | o Vigia Oco (chefe): roupa sem ninguém dentro, luvas e botas soltas. O segundo tira a gaveta e faz a folha dela girando |
| `colosso.py`, `colosso_apaga.py`, `colosso_obus.py` | o Colosso de Ferro (chefe). As peças `p1_*` e `p2_*` somem nas etapas desmontadas: renderize o mesmo .blend três vezes (inteiro, sem `p1_*`, sem as duas) e monte as outras com `skin=placas1` e `skin=placas2`. `colosso_apaga.py` apaga a lanterna no começo da apresentação; `colosso_obus.py` faz a folha da explosão |
| `peregrino.py`, `peregrino_tomba.py` | o Peregrino Imóvel (chefe). O chapéu e a ponta do cachecol são rígidos e têm osso próprio (`chapeu`, `cauda`): rode `peregrino_tomba.py` nas poses depois do `rola.py` e antes do `assenta.py`, senão ele fica no ar quando cai |
| `porteiro.py` | o Porteiro Celeste (chefe). A cabeça são três arcos com o céu dentro. A saia nasce por fora das pernas (mais estreita, virava do avesso na física) e não é empurrada pela chave (`solta_da_mao`) |
| `serpente.py` | a Serpente do Sal (chefe). Não usa o corpo de gente nem a física de pano: 48 vértebras soltas numa curva, movidas direto por `serpente_poses.py` (cada pose são 12 pontos do corpo; o que fica abaixo do chão some no buraco). A marca do Rei já nasce no modelo. Ordem: `serpente.py saida.blend poses.npz`, render, `serpente_corta.py` (apaga o que passou do chão), `atlas_novo.py`, `luz.py` |
| `mae.py` | a Mãe das Mil Faces (chefe). Um modelo por máscara (`rosto=0`, `1` ou `2`: a que está no rosto falta na mão da raiz) e, em cada um, os movimentos de quem ela engoliu (Sael, Calyx, Limiar). Ordem, por máscara: `mae.py`, `mae_poses.py corpo`, `pano.py` seco, `assenta.py` com `chao=` em todas as ações menos pulo e rolamento, `mae_poses.py raizes` (a física dos seis braços: mola até a pose, peso, chão e corpo), `pano.py`, `marca_do_rei.py`, render, `serpente_corta.py <render> mae special`, `atlas_novo.py` (as outras duas com `skin=vermelha proprio=1` e `skin=verde proprio=1`), `luz.py`. `mae_broto.py` faz a raiz que sai do chão |
| `marca_do_rei.py` | a marca que une os chefes secundários: cristal roxo num ombro e pedra escura em volta. Roda por último, no `.blend` já simulado (só troca material e põe peça presa em osso), antes do `pixel_render.py`. As cores são as de `../../modelagem/pxchar_rei.py`. No Colosso, marque primeiro e tire as placas depois. Os `.blend` de `modelos/` ficam sem a marca |
| `atlas_novo.py` | o `atlas.py` de quem não tem folha antiga para comparar: monta tudo do zero (Kobar, Ilvar, Zahrak, Aster, Tilde, Cambara, Vigia Oco, Colosso de Ferro) |
| `atlas.py` | pinta as roupas, monta as folhas do jogo e confere que os ossos não saíram do lugar |
| `retrato.py` | retratos de 24, 32, 64 e 96 (depois dele rode `../../desenho/gera_miniatura.sh`, que refaz os de 24 e 32 da maioria) |
| `retrato_skins.py` | os mesmos retratos com as skins, sem renderizar de novo (`assets/retratos/<id>_<skin>_<n>.png`); rodar sempre que o retrato mudar |

## Ordem
1. As poses estão em `poses/<id>.npz`. Só refaça se mudar alguma (veja "Poses").
2. `<id>.py <modelo antigo>.blend modelo.blend` (o modelo antigo é o que estava em `modelos/` antes da remodelagem, no histórico do git).
3. `pano.py modelo.blend poses/<id>.npz pronto.blend`. Com uma pasta no fim dá para simular em vários processos. O `numba` deixa bem mais rápido.
   `knockdown` e `getup` vão sempre juntos: o levantar começa com o pano do jeito que a queda deixou.
   Todo golpe começa e termina com o pano da guarda (`idle` ou `crouch`). Se ele parou virado do avesso, o fim é simulado de trás para a frente a
   partir da guarda e as duas metades se juntam no quadro em que estão mais perto. Sem isso o pano pulava ao voltar para a guarda.
4. `../../pipeline/pixel_render.py -- --id <id> --blend pronto.blend --out render --nopack 1`
5. `atlas.py <id> render <pasta pixel do jogo> saida` e `retrato.py <id> pronto.blend tmp saida`
   Pose dos retratos: a de costume é `_retrato:0 50 .92 .52 5`. Outras: Calyx e Iskra `idle:0` (na de costume o cajado tapa o rosto da Iskra), Vessra `kick_front:0 45`,
   Crysse `walk_fwd:4 40 .80 .52 -2/-12`, Roma `_retrato:0 50 .95 .52 -4/-20`, Kobar `idle:0 50 1 .53 4`, Ilvar `victory:14 50 1 .53 4`, Zahrak `idle:0 50 1 .53 4`, Aster `intro:9 50 1 .53 4`, Tilde `idle:0 50 .92 .53 4`, Cambara `idle:0 50 .92 .53 4`, Vigia Oco `_retrato:0 50 .74 .47 4`, Colosso `idle:0 50 .60 .60 4`, Peregrino `idle:0 20 .62 .50 2`, Porteiro `victory:10 14 1.02 .5 2` (os quatro chefes: do `.blend` já marcado), Serpente `victory:12 35 .43 .62 3` nos dois grandes e `idle:0 40 .56 .62 5` nos dois pequenos, Mãe `victory:14 45 .62 .58 -20` e `idle:0 35 .72 .62 -90`.
   (THOR leva também `sem=<render sem o martelo>`: a folha dele de mãos vazias tem que ser montada junto, senão ele aparece picotado no arremesso)
   Mudou a pose? Use `ossos=novos`, senão o golpe continua acertando onde o braço estava. Ação que o jogo ainda não tem entra com `mais=ação`.
   Se um osso mudou de lugar de propósito, `livre=ação,ação` desliga a trava que compara com a folha antiga (`kick_front` da Crysse).
   Mudou a folha ou o osso que acerta? Rode também `tools/alcance_px.tscn` no jogo: ele mede até onde o desenho vai e grava `data/alcance_golpes.json`.
   Depois rode `../../pipeline/luz.py <id>` (mapa de luz) e `../../pipeline/confere_folhas.py <id>`, que acusa folha desatualizada.

`modelos/<id>.blend` guarda o modelo do passo 2 (o do passo 3 passa de 30 MB e sai igual rodando de novo).

## Poses
O jogo só guarda onde cada osso cai na tela. De lado, um braço que vem para a câmera e um que foge dela dão o mesmo desenho, e a pose recuperada
às vezes ficava com a leitura errada: joelho dobrado para trás, bacia virada ao contrário do peito, pé apontando para o lado oposto.
1. `../cassio/poses.py <id>.blend <id>.json <id>_passinho.json cru.npz`: recupera a pose 3D de cada quadro do jogo.
2. `juntas.py modelo.blend cru.npz a.npz arma=hand_r gesto=<id>`: escolhe a leitura que um corpo de verdade faria, sem pular de um quadro para o outro.
   `arma=` diz que mão segura arma (o punho dela não pode mudar).
3. `pano.py modelo.blend a.npz seco.blend "" "" seco` e `assenta.py seco.blend a.npz b.npz`: `seco` não simula pano, só veste a pose para medir o chão.
4. `novas.py modelo.blend b.npz b.npz` e `gancho.py modelo.blend b.npz c.npz`; depois `seco` e `assenta.py` só nessas ações.
   O braço do gancho é o do direto: mudou o `cross`, refaça o gancho. O cotovelo dobra sozinho em quem dá o direto de braço esticado.
   Quatro lutadores pedem lado e altura: Kessa `r`, Iskra `r 62 62`, Thallow `l 48`, Vespera `l 60`. No `novas.py`, Vessra usa `braco=l:0.2` e Thallow
   `braco=l:direto,r:direto` (a mão deles fica colada no rosto e o tranco a jogava para dentro da cabeça).

**Chão:** antes, quem encostava no piso era o ponto mais baixo do desenho inteiro. Se fosse a arma ou a capa, o corpo caído ficava no ar. Agora é o corpo.
A chave nas costas do Quillon entra nelas enquanto ele está deitado (`AFUNDA`, no `assenta.py`); senão ela o deixava suspenso. O Odrane ficava
equilibrado em cima do tanque, com os pés no ar: `tomba()` o vira até eles apoiarem. Quadro com o corpo mais de 14 px acima do piso conta como pulo;
quem não pula naquela ação entra em `chao=ação` (Vaelor: `chao=special,kick_round`).

**Gesto:** braço esticado para a frente ou para o alto com a mão aberta parece saudação política, e punho erguido também tem dono. Ao criar pose, olhe
a silhueta parada antes de aprovar, também com a mão parada na frente da virilha e arma ou pano saindo reto do quadril. O que foi trocado por isso está em
`gestos.json`, com o motivo. Uma ação pode ter um gesto por braço (`lados`), só mexer nos dedos, voltar o braço para a guarda (`guarda`) ou virar o rosto (`olha`).

## Varko (duas formas, uma folha)
`varko.py` monta o humano e, com `lobo` no fim, o lobo. Cada forma tem seu passo 3 e 4 (o lobo usa `poses/varko_lobo.npz`, feitas pelo `varko_poses.py`,
com só as ações `lobo_*`); os dois renders vão com `--id varko` para a mesma pasta e o `atlas.py` junta tudo em `varko.json`.

Cada skin é outro animal, com as mesmas poses, armas e golpes: **FUTURISTA** é rinoceronte e **FERRO-VELHO** é crocodilo.
1. `varko.py <varko_lobo antigo>.blend modelo.blend rinoceronte` (ou `crocodilo`); as peças de cada um estão em `varko_bichos.py`. Depois, passos 3 e 4 só com as ações `lobo_*`.
2. `varko_sucata.py ../../modelos/sucatao.blend cabeca.blend rinoceronte`: a cabeça gigante da Bocarra; render com `--id sucatao --actions bocarra`.
3. `varko_folhas.py <skin> <render do corpo> <render da cabeça> <pasta pixel do jogo> <trabalho>`: grava `skins/<skin>/varko_bicho` e `sucatao`, com os ossos copiados do lobo.

## Tisne e Limiar (mesmo corpo)
`gigantes.py` guarda o que os dois dividem: olho em fenda colado na órbita, faixa colada na pele e grade alisada.
- **Tisne** é todo escuro; só o olho e o contorno acendem. O cabelo é a tinta das manchas que ele atira: `tinta()` faz uma língua que se parte em
  pingos, e `fios(..., onda=, cai=)` a mantém ondulando sozinha. `dentro` na paleta dá outra cor à linha interna do sprite. `mancha(..., tam=)` encolhe
  a língua: a do cotovelo, no tamanho cheio, parecia um segundo braço.
- **Limiar** é todo dourado, em três ouros (polido, velho e tecido). `vira_palma()` mostra a palma para o adversário quando a mão está aberta e
  erguida. `punho_limiar.py` refaz o punho gigante do Golpe Distante, um por roupa.

## Cabelo
Vale para todo mundo: quem chama `fios()` com material de cabelo (`CABELO`, no `base.py`) ganha as duas coisas abaixo sem escrever nada.

**Modelo.** Cada mecha é um `feixe()`: três fios que nascem juntos, torcem e afinam até a ponta, cada um com seu comprimento. `tons()` faz do material
três tons (`#e` sombra, `#c` brilho) e o `pixelB_style.py` desce ou sobe uma faixa da rampa nessas mechas. O tom é da mecha inteira, porque na tela ela
tem 2 ou 3 pixels. `brilho=(de, até)` escolhe o trecho que brilha.
No desenho das telas (`../../desenho/estilo.py`) os três tons voltam a ser um material só, e o que mais aparece fica com a cor do personagem.

**Física** (`cabelo()`, no `pano.py`). O penteado do modelo é o cabelo parado com a cabeça em pé, e cada mecha é um pêndulo em volta dele:
- a cabeça inclinou, o peso puxa para o novo "para baixo". Antes o rabo de cavalo ficava duro e deitado no ar;
- a frequência e o freio saem do comprimento da mecha: a curta assenta logo, a comprida continua balançando;
- o freio é contra a própria cabeça, não contra o ar. Contra o ar, o cabelo do Thor subia todo quando ele descia no golpe;
- na altura do rosto a mecha não avança além do lugar dela no penteado, e o que nasce atrás da nuca não dá a volta no pescoço;
- mechas vizinhas andam juntas (nem se atravessam, nem se abrem);
- argola, conta e ponta feitas na mesma curva de uma mecha andam coladas nela (`acompanha()`).

`solto=` diz quanto ele cede: 1 é cabelo solto, .6 é armado (Thor, Varko), .3 é escova (a crista do Roma). `cabelo="fita"` usa só a física, sem virar
mecha (as pontas da faixa do Kobar). `prende` é a força perto da raiz, `ponta` pinta o fim de outra cor. O crânio (`bola_`) é uma esfera de colisão.
O que não é cabelo (tentáculo, alga, antena, tinta do Tisne) continua na conta antiga, `mecha()`.

## Pano que não atravessa
O pano bate na forma do corpo, na arma e nos outros panos. Quando uma parte não combina com a regra geral, o fim do `<id>.py` ajusta em `M.cfg`:

| Opção | Quando usar |
|---|---|
| `sobre_braco` | peça que veste o ombro e deve ficar por cima dele (peitilho do Thallow) |
| `solta_do_braco` | saia ou avental: ignora o braço (Thor) |
| `solta_da_mao` | manto longo: bate só no braço de cima, e a mão passa na frente (Thallow, Solennar) |
| `mao_encosta_em` | exceção da linha de cima: ações em que a mão volta a bater, como agachado |
| `braco_solto_em` | só nestas ações o pano ignora o braço, que subia por baixo dele e o jogava para cima (Solennar no arranque, passinho do Varko) |
| `cauda` | nestas ações a sobra da capa corre pelo chão, atrás do corpo, em vez de embolar embaixo dele (rasteira do Thallow) |

No próprio `pano()`: `macio=True` dobra o pano por cima do joelho de quem caiu, e `dentro` acima de 1 é saia armada, que na queda baixa até as coxas (Thor).

A tira da frente da cintura acompanha as coxas e não voa para a frente delas, e no chão todo pano termina deitado em cima do corpo: pano em pé no
quadril de quem caiu parecia outra coisa.

Manto que cobre o braço passa por trás dele e sai pelas costas; antes subia no cotovelo. `natural.py` mostra o que sobrou, em cm² por quadro.
Uns 70 cm² de pano encostado no ombro são normais e não aparecem no sprite.

## Roupas extras
`VISUAIS`, em `pxchar_<id>.py`, troca só as rampas de cor, sem renderizar de novo. O nome tem que entrar também em `scripts/skins.gd`.
A roupa `marmore` do Ogrum usa as cores da esfera do palco O Orbe Remendado, e `esp_ogrum.gd` pinta o especial com elas.

## Solennar (chefe)
É 27% maior: o `prep()` da paleta aplica a escala no render. Para recuperar as poses, abra o modelo com a armadura já em 1,27.

## Arma na mão
- `pega()` fecha os dedos em volta do cabo em todos os quadros (ou só nas ações de `so_em`: a mão da Ysolde só abre na vitória); `solta()` põe a arma num osso próprio, para ela não crescer junto com a mão.
- `ergue()` tira o bastão curto da horizontal na altura da cintura (Nyra). Mão vazia que ficava aberta na guarda se fecha pelo `gestos.json` (`dedos`).
- `osso_arma()` marca a parte que bate (cabeça do martelo, ponta do bastão, lâmina). O `atlas.py` grava esse osso no `.json`, e em
  `dados_<id>.gd` o golpe usa `"ossos": ["arma"]` (ou `"arma_l"`, mão esquerda). `tools/alcance_px.tscn` mede a ponta desenhada a partir desse
  osso (já foi a partir da mão, e a glaive da Crysse acertava quase 1 m além da lâmina); `tools/medir_acerto.tscn` mostra o alcance de verdade.
- `torce()` gira o pulso sempre; `torce_em()` só numa animação, para a arma ir para a frente no golpe.
- Quem gira a haste em volta do corpo (Crysse) tem quadros em que a mão não alcança o cabo: `passa` leva a arma direto de um quadro bom ao outro.
- `aparece()` faz a arma existir só em alguns quadros. É assim que a pistola de Sael surge no especial e some no fim.

## Rosto de perfil
Quem mostra o rosto chama `perfil(nariz)` no fim do `<id>.py`:
- **Ângulo:** o `pano.py` vira a cabeça, quadro a quadro, até faltarem 10 graus para o perfil. Antes faltavam uns 32: não era perfil nem 3/4, e o
  rosto ficava sem forma. Giro, cabeça deitada e passinho ficam de fora. Só o osso da cabeça gira, em volta da própria raiz, então o acerto não muda.
- **Nariz:** sai 8 a 14 mm a mais. No tamanho real ele tem 1 pixel e some.
- **Pintura (`pixelB_style.py`):** a contraluz violeta não entra na pele, a boca é um traço de 1 ou 2 px preso na boca 3D, e o olho mira o adversário.
- O retrato tem pose própria e continua em 3/4.

## Olhos
O olho tem uns 3 pixels no sprite. Decidido por votação, cada quadro saía de um jeito e o olho piscava. Com `fixo=True` na cor `iris`
(em `pxchar_<id>.py`), o `pixelB_style.py` carimba sempre o mesmo desenho, preso no centro do olho 3D: cílio, íris de 1 x 2 e o branco atrás dela (dos dois lados só no rosto de frente).
Cabeça tombada e olho tapado pelo cabelo ficam de fora.

## Luz própria
Olho, runa, lava, cristal e lâmina de fogo acendem no jogo: não escurecem com o palco, pulsam e clareiam o que está em volta.
É um sistema só para todos, sem código por lutador:
1. a paleta (`pxchar_<id>.py`) diz o que acende (`glow=True`) e como (`luz="fixa"`, `corrente`, `brasa`, `raio` ou `cristal`);
2. `../../pipeline/luz.py <id>` grava o mapa de luz de cada folha em `assets/<id>/pixel/luz/`. Arma com energia viva (a espada do Vaelor,
   o martelo do Thor) entra em `ARMA`, no mesmo arquivo, e o jogo desenha a energia a cada instante em cima do osso `arma`;
3. no jogo, `scripts/luz_propria.gd` entrega o mapa e `shaders/luz.gdshaderinc` faz a luz, na luta, na seleção e no reflexo do chão.

A luz dos especiais, projéteis e faíscas é outra, também uma só para todos: `scripts/luz_efeitos.gd`.
