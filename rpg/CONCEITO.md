<!-- Documento de conceito de quem dirige o jogo, copiado como veio. O quadro abaixo é o que foi decidido depois dele. -->

> **Decidido depois deste texto**
>
> - **Andares:** cada um é a casa de um povo que ficou preso na nave. Quem mora lá é neto de neto de quem embarcou.
> - **Descida:** sempre seis andares. Os dois primeiros são de Karvan; os outros saem de um sorteio entre os lugares que as velas já abriram.
> - **DURAM e AURETH:** os dois nomes do Eco de Ossara valem, de propósito. DURAM é o nome antigo, o de Ruina; AURETH é como ele chegou até aqui, depois de tanto tempo.
> - **Primeiro povo novo:** Selvara, com a imagem de ELYNDRA, os Enraizados e os elfos. **Já está no jogo.**
>
> - **Segundo povo novo:** Ossara, com a imagem de AURETH e os Guardiões de Sal. **Já está no jogo.**
> - **Terceiro povo novo:** Nocthera, com a imagem de SYLTH e os Repetidos. **Já está no jogo.**
> - **Quarto povo novo:** A Ruína, com a imagem de NHEVAR e os Deslembrados. **Já está no jogo.**
> - **Quinto povo novo:** Aureon, com os Desviantes e um pedestal vazio no lugar da imagem. **Já está no jogo.**
> - **Karvan ganhou companhia:** os Forjados, que guardam as imagens de VULKAR junto dos Brasenhos. **Já estão no jogo.**
>
> **Para revisar** (decidido no código, sem perguntar; tudo fácil de mudar)
>
> - A primeira vela abre sempre Selvara e a segunda, Ossara. A terceira abre Nocthera, a quarta abre A Ruína, a quinta abre Aureon, e cada descida sorteia dois dos lugares abertos.
> - Os elfos têm humor próprio, e criança nunca leva golpe, em nenhum povo.
> - Os Enraizados são de dois tipos: um sara depressa, o outro solta brotos.
> - Os Guardiões só acordam com pressa, golpe ou água. Quem atravessa andando não luta com eles.
> - A fraqueza deles é água, e gastar água ali custa a confiança do povo.
> - Em Ossara a confiança vem de ouvir histórias; em Selvara, de cuidar das plantas.
> - A imagem de AURETH se recusa a cair uma vez. É o "Eco da Permanência" virando regra de luta.
> - O lugar de Nocthera se chama A Vigília: em vez de sol, lamparinas que alguém mantém acesas.
> - Os Repetidos só brigam com quem bate. Eles devolvem os golpes que viram, na ordem.
> - Na luz, o golpe deles acontece duas vezes; no escuro, uma. Apagar a luz ajuda na luta e custa a confiança do povo.
> - A imagem de SYLTH volta no tempo uma vez, na metade da vida.
> - A gente de Nocthera fala do que ainda não aconteceu, e uma vigia acerta: diz o nome do próximo lugar da descida.
> - O lugar da Ruína se chama O Vão, e não tem cor nenhuma: só a sua pessoa, o fogo e a pele de quem mora lá.
> - Os Deslembrados só aparecem enquanto você olha para eles. As pegadas no pó entregam onde estão, e às vezes mentem.
> - Um Deslembrado sujo (água, óleo, comida, fogo) não some mais.
> - Todo Deslembrado tem no lugar da cabeça um aro que não fecha, e cada um tem outra parte do corpo faltando.
> - O humor da gente da Ruína volta ao meio quando você sai da vista. Não guardam raiva, nem amizade.
> - Quebrar qualquer objeto na frente deles ofende: é a prova de que alguém existiu.
> - A imagem de NHEVAR não tem rosto, some e volta pelas suas costas, e abre buracos no chão que machucam qualquer um. A que guarda a descida se divide em três uma vez; as falsas não fazem sombra.
> - O Vão está mais difícil que a Vigília, pelo que os testes automáticos mostram. Falta gente jogando para dizer se passou do ponto.
> - Os Forjados mudam de forma pelo calor: frios andam fechados, em brasa abrem as placas e cospem escória, e com pressão demais estouram.
> - O estouro machuca todo mundo, inclusive a imagem que ele devia proteger.
> - Água em Forjado quente trinca o ferro e derruba a guarda. Frio, não acontece nada.
> - O primeiro andar não tem Forjado. Do segundo para baixo, os andares de Karvan têm de um a três.
> - O lugar de Aureon se chama O Cais: chão de carta do céu, mármore e ouro gasto, com instrumentos de navegar plantados no pé da parede.
> - Os Desviantes lutam com o espaço: bote em linha reta, troca de lugar, arcos que abrem na hora. Batem na parede e ficam tontos.
> - Objeto jogado neles volta para quem jogou, um por vez.
> - Os três arcos de mármore ligam dois lugares para qualquer coisa, inclusive o que você joga.
> - A última sala do Cais não tem imagem para derrubar: caem os três guardas e a descida abre.
> - O que você deixa em cima do pedestal vazio some quando você se afasta, e aparece na entrada da próxima pessoa que você jogar. O jogo não explica. O LEIA-ME também não conta, para não estragar: é você quem decide se conta.
> - A gente de Aureon se contradiz sobre o pedestal: nunca teve nada, tiraram antes, alguém ainda leva pão.
> - Todo andar tem, no pé de uma parede, uma ou duas pistas de povos que ainda não abriram: folha, sal, lamparina, pegadas, arcos pequenos. A do próximo povo aparece sempre. Do pedestal vazio não há pista nenhuma.
> - Todas as falas dos cinco povos (`src/falas.rs`).
>
> Os seis povos do conceito estão no jogo. O que falta agora é gente jogando.

---

# RUINA — Conceito do Roguelike

**Status:** proposta em desenvolvimento  
**Relação com RUINA:** muitos anos depois dos acontecimentos do jogo original.  
**Gênero:** roguelike.

## 1. Visão geral

Muitos anos depois dos acontecimentos de **RUINA**, uma nave caída permanece esquecida. Ela transportava imagens sagradas de seis povos, cada uma ligada à maneira como sua comunidade compreendia e venerava um dos Seis Ecos.

A nave nunca chegou ao seu destino. Com o passar dos anos, sua queda foi apagada da memória coletiva, e a finalidade da viagem tornou-se um mistério.

O protagonista está ligado ao **caminho**. Não é necessariamente uma única pessoa: quando um personagem morre, sua jornada termina e outra pessoa, por razões ainda desconhecidas, encontra o caminho até a nave. O percurso continua, mesmo quando quem o atravessa muda.

Dentro da nave, cada andar revela vestígios de um povo, sua matéria, seus costumes, suas imagens e as criaturas que as protegem. Os habitantes e guardiões atacam o protagonista porque o consideram um invasor que está interferindo em algo que não lhe pertence.

A progressão é marcada por velas. Cada vela acesa abre o acesso a outro andar. Ao fim, resta um espaço reservado a ORYND: um pedestal vazio cuja existência nunca precisa ser explicada diretamente.

## 2. Relação com o universo de RUINA

O novo jogo amplia o universo sem depender de uma continuação direta da trama de Solennar. A história se passa muitos anos depois, permitindo que culturas, crenças e estruturas tenham mudado. Os acontecimentos de RUINA podem sobreviver em lendas, ruínas, registros incompletos e consequências indiretas.

A conexão mais importante é a mitologia dos **Seis Ecos**:

| Planeta | Eco | Domínio |
|---|---|---|
| A Ruína | NHEVAR — Eco do Vazio | Existência, ausência e esquecimento |
| Ossara | AURETH — Eco da Permanência | Sobrevivência, memória e resistência |
| Karvan | VULKAR — Eco da Transformação | Fogo, criação e destruição |
| Selvara | ELYNDRA — Eco da Vida | Vida, evolução e adaptação |
| Nocthera | SYLTH — Eco do Tempo | Tempo, destino e lembranças |
| Aureon | ORYND — Eco do Movimento | Espaço, caminhos e conexões |

Os Ecos não precisam aparecer fisicamente nem comandar diretamente os povos. Sua influência pode ser percebida nas crenças, nos materiais, nas criaturas, nas imagens e nos fenômenos de cada andar.

## 3. A nave e as seis imagens

### 3.1. A viagem esquecida

A nave transportava imagens sagradas de seis povos em direção a Karvan. A proposta era reunir as imagens e derreter suas matérias para produzir uma única representação.

O propósito exato da operação permanece em aberto. Diferentes fontes podem apresentar explicações contraditórias:

- **Religiosa:** reunir as seis representações em um único objeto de veneração.
- **Política:** criar um símbolo de união entre os povos, mesmo que essa união fosse imposta.
- **Ritualística:** combinar matérias sagradas para produzir algo que nenhuma imagem poderia produzir sozinha.
- **Tecnológica:** utilizar as propriedades das imagens para construir um receptáculo capaz de concentrar energias associadas aos Ecos.

A nave caiu antes de chegar ao destino. Com o passar do tempo, a viagem foi esquecida, e os povos perderam a memória do que havia sido planejado. Não é necessário escolher uma explicação definitiva logo no início do desenvolvimento.

### 3.2. O que as imagens representam

As imagens não são os próprios deuses. São objetos construídos pelos povos para representar seus Ecos e guardar pedidos, promessas, lembranças e desejos de suas comunidades.

Depois de permanecerem reunidas por muito tempo, elas podem ter adquirido propriedades incomuns:

- Uma imagem de AURETH pode guardar pedidos de sobrevivência feitos por gerações de habitantes de Ossara.
- Uma imagem de ELYNDRA pode ter absorvido tantos pedidos de fertilidade e cura que começou a desenvolver vida própria.
- Uma imagem de SYLTH pode conservar lembranças de pessoas que já morreram.
- Uma imagem de VULKAR pode continuar transformando a própria matéria, mesmo sem ninguém trabalhando nela.

Isso cria uma questão central: o que acontece quando um objeto acumula tantas crenças que começa a agir como se tivesse vontade própria?

### 3.3. Por que os inimigos atacam

Os habitantes, guardiões e criaturas não precisam ser malignos. Eles atacam porque interpretam a presença do protagonista como uma ameaça.

Para eles, a nave contém algo que pertence aos seus povos: imagens, relíquias, memórias e materiais sagrados. O protagonista é um estranho interferindo em algo que não é seu.

Cada povo pode ter uma interpretação diferente dessa invasão. Alguns protegem suas imagens por devoção; outros, por medo; outros, porque acreditam que a imagem mantém sua comunidade viva.

## 4. Os seis andares

Os andares representam as culturas dos seis povos, mas não precisam reproduzir literalmente seus planetas. São espaços da nave transformados pela presença prolongada das imagens e dos materiais transportados.

| Planeta / Eco | Identidade material | Direção de combate |
|---|---|---|
| **A Ruína — NHEVAR** | Pedra negra, vidro escuro, poeira e estruturas incompletas | Desaparecimentos, rastros falsos e alterações de espaço |
| **Ossara — AURETH** | Areia, sal, pedra sedimentada e metais envelhecidos | Resistência, defesa, contra-ataques e ataques persistentes |
| **Karvan — VULKAR** | Bronze, ferro, carvão, magma e ligas metálicas | Pressão constante, projéteis, explosões e transformação |
| **Selvara — ELYNDRA** | Madeira, raízes, fibras, resinas e organismos vivos | Regeneração, multiplicação, obstáculos e cooperação |
| **Nocthera — SYLTH** | Cristal, cinzas, obsidiana e estruturas suspensas | Repetição de movimentos, ecos de ataques e antecipação |
| **Aureon — ORYND** | Mármore, ouro envelhecido, mecanismos de navegação e geometria | Deslocamentos, mudanças de posição e trajetórias alteradas |

### 4.1. A Ruína — NHEVAR, Eco do Vazio

**Ambiente:** pedra negra, vidro escuro, poeira, corredores incompletos e espaços que parecem ter sido removidos.  
**Tema:** memória, ausência e coisas esquecidas.  
**Combate:** inimigos que desaparecem, reaparecem em outros pontos, deixam rastros falsos ou alteram a percepção da arena.  
**Possíveis inimigos — Os Deslembrados:** figuras sem rosto, com partes do corpo ausentes. Algumas desaparecem e reaparecem em pontos diferentes da arena.

### 4.2. Ossara — AURETH, Eco da Permanência

**Ambiente:** areia, sal, pedra sedimentada, metais envelhecidos e estruturas desgastadas.  
**Tema:** sobrevivência, ancestralidade e memória.  
**Combate:** inimigos resistentes, com defesa, contra-ataques e ataques que continuam ativos depois de executados.  
**Possíveis inimigos — Os Guardiões de Sal:** guerreiros e estátuas de sal e pedra que protegem as imagens de seus ancestrais. São lentos, resistentes e castigam ataques precipitados.

### 4.3. Karvan — VULKAR, Eco da Transformação

**Ambiente:** bronze, ferro, carvão, magma, fornalhas e ligas metálicas.  
**Tema:** criação, destruição e transformação.  
**Combate:** pressão constante, projéteis, explosões e inimigos que se modificam durante a luta.  
**Possíveis inimigos — Brasenhos e Forjados:** os Brasenhos podem continuar como habitantes ou uma linhagem própria de Karvan. Os Forjados seriam construções metálicas que protegem as imagens de VULKAR. Isso amplia a variedade sem descartar os inimigos existentes.

### 4.4. Selvara — ELYNDRA, Eco da Vida

**Ambiente:** madeira, raízes, fibras, resinas, organismos vivos e estruturas tomadas pela vegetação.  
**Tema:** evolução, adaptação e simbiose.  
**Combate:** inimigos que se regeneram, se multiplicam, criam obstáculos ou cooperam entre si.  
**Possíveis inimigos — Os Enraizados:** criaturas ligadas a raízes e organismos vivos. Algumas se regeneram; outras criam pequenas criaturas durante o combate.

### 4.5. Nocthera — SYLTH, Eco do Tempo

**Ambiente:** cristal, cinzas, obsidiana e estruturas suspensas ou invertidas.  
**Tema:** tempo, destino e lembranças.  
**Combate:** inimigos que repetem movimentos, antecipam ações ou deixam ecos de ataques anteriores.  
**Possíveis inimigos — Os Repetidos:** figuras que parecem repetir movimentos de outros seres. Algumas deixam cópias temporárias de seus ataques.

### 4.6. Aureon — ORYND, Eco do Movimento

**Ambiente:** mármore, ouro envelhecido, mecanismos de navegação e estruturas geométricas.  
**Tema:** caminhos, conexões e possibilidades.  
**Combate:** deslocamentos, mudanças de posição, inimigos que atravessam a arena e ataques direcionais.  
**Possíveis inimigos — Os Desviantes:** guardiões que manipulam deslocamento e orientação. Podem trocar de posição, alterar trajetórias e criar passagens temporárias.

## 5. O pedestal vazio de ORYND

O espaço reservado a ORYND é diferente dos demais. Enquanto os outros andares possuem imagens, o espaço de ORYND contém apenas um pedestal vazio.

A ausência deve ser percebida como uma pista, não como uma pergunta que obrigatoriamente precisa receber resposta.

Possíveis interpretações:

- A imagem nunca foi construída.
- A imagem foi removida antes da viagem.
- ORYND não pode ser representado por um objeto fixo, pois seu domínio é o movimento e a possibilidade de atravessar caminhos.
- O pedestal foi preparado para algo que nunca chegou.
- A ausência é intencional, mas ninguém mais se lembra do motivo.

O jogo pode apresentar sinais contraditórios sem confirmar uma dessas explicações.

## 6. O protagonista e o caminho

### 6.1. Um vínculo que não pertence a uma única pessoa

O protagonista está ligado ao caminho, mas isso não significa necessariamente que seja imortal ou que sua alma seja transferida para outro corpo.

Uma possibilidade narrativa é:

> **O caminho não escolhe uma pessoa. Ele conecta pessoas.**

Cada personagem é alguém que, por alguma razão, encontra a nave e inicia uma jornada. Quando morre, sua história individual termina, mas o caminho continua aberto para outra pessoa.

O novo personagem não precisa ser uma reencarnação, clone ou descendente do anterior. Pode ter origem, habilidades e motivações completamente diferentes.

### 6.2. Relação com ORYND

ORYND representa a possibilidade de atravessar mundos e conectar coisas que deveriam permanecer separadas.

Os outros Ecos podem ser percebidos como forças que se manifestam nos mundos. ORYND, por sua vez, pode ser associado à possibilidade de chegar de um lugar a outro.

Talvez uma representação fixa de ORYND seja contraditória com aquilo que ele representa. Essa hipótese ajuda a dar significado ao pedestal vazio, sem transformá-la em explicação oficial.

### 6.3. Continuidade entre tentativas

A morte encerra a jornada de um personagem, mas a investigação da nave continua. Isso permite que:

- personagens jogáveis venham de planetas diferentes;
- cada personagem tenha motivações e relações próprias com os acontecimentos;
- a nave continue reconhecendo o percurso, mesmo quando o viajante muda;
- atalhos e caminhos descobertos permaneçam relevantes entre tentativas;
- os inimigos não reconheçam os personagens como uma única pessoa, mas a jornada pareça estranhamente familiar.

## 7. A nave como um lugar transformado

A nave não precisa estar preservada exatamente como era no momento da queda. Muitos anos se passaram, e os materiais, as imagens e os ambientes podem ter se alterado.

Possibilidades para o mundo:

- Materiais de um povo contaminaram ou se misturaram aos de outro.
- Imagens absorveram pedidos de pessoas que nem sequer conheciam.
- Criaturas surgiram da mistura de matérias e influências diferentes.
- Registros de épocas distintas apresentam acontecimentos como se tivessem ocorrido simultaneamente.
- Alguns caminhos mudam a cada tentativa porque a própria nave está se reorganizando.
- Um andar pode conter sinais de outro povo, antecipando áreas ainda não desbloqueadas.

A nave torna-se um espaço que reúne culturas e épocas diferentes, sem ser apenas um conjunto de biomas independentes.

## 8. Variedade de inimigos

Para expandir o elenco sem criar apenas variações visuais dos Brasenhos, recomenda-se organizar as criaturas em três categorias.

### Habitantes
Indivíduos ou criaturas que defendem aquilo que consideram seu. Podem ter cultura, linguagem, organização e motivações próprias.

### Imagens
Manifestações construídas a partir dos materiais, crenças e propriedades das imagens sagradas. Podem funcionar como guardiões, mecanismos de defesa ou entidades que desenvolveram vontade própria.

### Distorções
Seres que surgiram depois da queda, devido à mistura prolongada de materiais, imagens e influências dos Ecos.

Essas categorias não precisam corresponder a facções fixas. Um mesmo andar pode conter habitantes, imagens e distorções.

**Diretriz:** nem todos os inimigos devem ser servos conscientes dos Ecos. Alguns podem ser criaturas naturais, habitantes, construções ou consequências da queda.

## 9. Progressão por velas

As velas são o principal elemento de progressão narrativa. Cada vela acesa libera o acesso a outro andar e revela uma parte da história da nave.

1. **Primeiro andar:** o jogador encontra um espaço acessível, dominado pelos Brasenhos e pelas imagens de VULKAR.
2. **Primeira vela:** um novo andar é revelado e a nave apresenta elementos de outra cultura.
3. **Velas seguintes:** cada vela libera outro povo, seus inimigos, materiais, imagens e fragmentos de história.
4. **Cinco imagens conhecidas:** o jogador já encontrou as cinco culturas representadas e percebe que existe um sexto espaço reservado.
5. **Pedestal vazio:** o último espaço não contém imagem. O caminho até ele pode ser diferente dos anteriores.

É interessante permitir que o jogador encontre pistas dos outros povos antes de desbloquear seus andares. Isso dá a sensação de que a nave possui uma história anterior à chegada do protagonista.

## 10. Três mistérios narrativos

### Mistério principal — A viagem esquecida
**Pergunta:** o que a nave transportava e por que as seis imagens seriam reunidas?

É a investigação sobre o passado. Registros, inscrições, diálogos e objetos podem revelar aos poucos o propósito da viagem. As fontes não precisam concordar entre si.

### Mistério do protagonista — Quem encontra o caminho?
**Pergunta:** por que sempre existe alguém capaz de encontrar o caminho até a nave?

Cada morte encerra uma jornada, mas outra começa. O vínculo com ORYND pode ser percebido nas transições, nos atalhos e nas mudanças de percurso.

### Mistério do universo — O pedestal vazio
**Pergunta:** por que o sexto pedestal está vazio?

É a pergunta que conecta a progressão à mitologia. Não precisa ter uma resposta explícita, nem mesmo no encerramento.

## 11. Direção narrativa e princípios de coerência

- Não transformar todos os inimigos em manifestações diretas dos deuses.
- Não fazer os Ecos aparecerem constantemente ou resolverem os conflitos dos povos.
- Não tratar as imagens como se fossem os próprios Ecos.
- Evitar que todos os povos sejam culturas homogêneas ou exclusivamente hostis.
- Dar a cada povo motivos próprios para proteger suas imagens.
- Permitir contradições entre registros, lendas e interpretações.
- Manter a conexão com RUINA como contexto, sem exigir que o jogador conheça a história anterior.
- Preservar a possibilidade de o mistério de ORYND continuar sem resposta.
- Diferenciar a morte do personagem da continuidade da jornada.

## 12. Decisão pendente: o que são os andares?

Antes de fechar a história, vale decidir a natureza dos seis andares.

### Opção A — Povos presos na nave
Os andares abrigam comunidades, criaturas e descendentes dos povos que estão presos ou sobreviveram à queda. O conflito é mais social e cultural: o protagonista invade espaços que ainda são habitados.

### Opção B — Reconstruções dos povos
Os andares são reconstruções formadas pelas imagens, pelos materiais e pelas crenças acumuladas ao longo dos anos. Os habitantes podem ser manifestações, ecos ou seres nascidos dessas reconstruções.

### Opção C — Mistura das duas ideias
Alguns andares ainda possuem habitantes reais; outros foram transformados em reconstruções ou ecossistemas estranhos. A queda afetou cada povo de maneira diferente.

Essa decisão muda a natureza da nave, a origem dos inimigos e o motivo de cada grupo atacar o protagonista. A opção híbrida oferece variedade narrativa, mas exige regras claras para que o mundo não pareça arbitrário.

---

## Resumo do conceito

Um roguelike ambientado muitos anos depois de RUINA, em uma nave esquecida que transportava imagens sagradas de seis povos. A nave caiu antes de chegar a Karvan, e a viagem foi apagada da memória coletiva.

Cada andar representa uma cultura ligada a um dos Seis Ecos. Seus habitantes e guardiões atacam o protagonista porque acreditam estar protegendo algo que pertence ao seu povo. As velas liberam gradualmente os andares e revelam fragmentos da viagem esquecida.

O protagonista não é necessariamente uma pessoa única: a cada morte, outra pessoa encontra o caminho até a nave. Essa ligação com ORYND, o Eco do Movimento, é sugerida pela jornada e pelo pedestal vazio reservado a ele.

O jogo investiga três perguntas: o que a nave transportava, por que pessoas diferentes continuam encontrando o caminho e por que o pedestal de ORYND está vazio. Algumas respostas podem ser descobertas; outras podem permanecer em aberto.
