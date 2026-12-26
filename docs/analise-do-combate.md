# Análise do combate (23/12)

Como a luta foi medida, o que estava fraco, o que mudou e quanto melhorou. Só ficou no jogo o que ganhou na comparação.

## Como foi medido
Três ferramentas em `tools/`, todas sem tela e com semente fixa, para a comparação ser justa:

| Ferramenta | O que responde |
|---|---|
| `laboratorio.tscn` | Quadros de cada golpe (sai em quanto tempo, alcance, quem age primeiro), sequências que ligam de verdade e o que cada especial deixa na mão |
| `torneio.tscn` | Todos contra todos com a CPU: 253 confrontos |
| `torneio_resumo.py` | Tabela de antes e depois |

```
Godot --headless --fixed-fps 60 --path . res://tools/torneio.tscn -- --pares=THOR,NYRA;SAEL,ROMA --rounds=8 --saida=a.jsonl --semente=7
python3 tools/torneio_resumo.py antes.jsonl depois.jsonl
```

O torneio usa a CPU dos dois lados. Ele mostra bem sequência, tempo de round e diferença grande de força, mas não substitui
gente jogando: ajuste fino de equilíbrio ainda precisa de partida de verdade.

## Antes e depois
Mesmos 253 confrontos, 8 rounds cada, 2024 rounds em cada versão. O ajuste de força foi feito com outros torneios; este só mediu.

| Medida | Antes | Depois |
|---|---|---|
| Diferença de vitórias entre lutadores (desvio) | 12,9 | **5,4** |
| Quem mais vence / quem menos vence | Vaelor 87% / Odrane 30% | Sael 62% / Vaelor 38% |
| Confrontos muito desiguais (acima de 75 a 25) | 21,7% | **14,6%** |
| Viradas (vencer depois de ficar 20% de vida atrás) | 26,8% | **30,5%** |
| Ataques de um golpe só | 82,9% | **72,5%** |
| Sequências de 3 golpes ou mais | 3,8% | **9,1%** |
| Sequências diferentes que apareceram | 328 | **884** |
| Maior sequência (de 1000 de vida) | 471 | 410 |
| Dano que vem de especial | 11,4% | 13,2% |
| Diferença no jeito de lutar (0 a 100) | 24,7 | **32,8** |
| Duração do round (mediana) | 39,8 s | 42,1 s |
| Tempo apanhando ou defendendo | 43,8% | 48,3% |

O que não melhorou: o tempo preso subiu, porque agora existem sequências. O laboratório não achou sequência infinita no canto:
o máximo foram 3 golpes iguais seguidos.

Ainda falta: Thallow, Roma, Ogrum e Solennar não têm especial que ligue depois de um golpe fraco. Vaelor e Roma (38%) são os
próximos a olhar, de preferência depois de gente jogar com eles.

## O que estava fraco e o que mudou

| Problema medido | Mudança | Onde |
|---|---|---|
| 83% dos ataques eram um golpe solto, porque quase nada ligava | Tempo preso calculado no contato: fraco dá vantagem pequena, forte dá mais, e defendido devolve a vez | `VANTAGEM`, `_tempo_preso` |
| Vantagem mudava de lutador para lutador sem motivo | A mesma tabela vale para todos; só o estilo ou o lutador mudam de propósito (`vant`) | `lutador.gd`, `estilos.gd` |
| Especiais que acertavam e deixavam quem acertou em perigo | Corrigidos (Quillon, Morrowen, Thallow, Vespera, Grael, Kessa, Sael, Thor) | `personagens.gd`, `esp_*.gd` |
| Sequência longa tiraria vida demais | Cada golpe seguido tira menos (100, 85, 70, 55, 42, 32, 25%) e prende menos depois do terceiro | `ESCALA` |
| Não havia resposta no chão para quem pula | **Gancho** (baixo + soco forte), com desenho próprio para os 23 lutadores e a chefe | `gancho.py`, `lutador.gd` |
| Alcance longo era de graça: a Crysse acertava a 163 px e saía tão rápido quanto um soco | Cada 7 px além de 95 atrasa a saída em 1 quadro, e o recolhimento demora o mesmo tanto a mais: quem escapa consegue entrar | `ALCANCE_LIVRE`, `PX_POR_QUADRO` |
| "ARMAS" juntava martelo, bastão, espada e gente sem arma | Cinco estilos no lugar de um | `estilos.gd` |
| A CPU não emendava, não punia erro e quase não seguia quem levantava | Continua a sequência, pune com o golpe mais forte que alcança, segue no ar e usa o jeito do estilo | `cpu.gd` |
| A CPU só via um golpe como ameaça a menos de 125 px, então ninguém defendia arma comprida | Agora ela olha o alcance do golpe que está vindo | `_ameaca` |
| Defender um golpe longo jogava o defensor mais 40 px para trás: a Crysse recuperava a distância ideal de graça | A ponta da arma empurra menos, e quem defende de longe ganha chão. Só isto derrubou as vitórias dela de 72% para 47%, sem mexer no dano | `_empurra` |
| A CPU reagia com a mesma chance a um soco de 5 quadros e a um golpe de 22 que vem de longe | Golpe lento e longo é mais fácil de ver e defender; e ela corre para punir até 200 px | `_da_para_ver` |
| ↓+soco e depois ↓+soco forte saía como "↓↓", que é especial de alguns | Um ↓ que já serviu para um golpe não conta de novo no comando | `_comando` |
| O cajado da Iskra era desenhado em um lugar e acertava em outro | Pose refeita a partir da ponta que o jogo usa | `haste_na_tela.py` |

## Defesa: três respostas novas
Mesmos 24 confrontos, 6 rounds cada, CPU contra CPU, antes e depois.

| Medida | Antes | Depois |
|---|---|---|
| Golpes defendidos | 28% | 26% |
| Duração do round | 41,8 s | 41,7 s |
| Repelir | não existia | 0,66 por round (94 acertos em 95 tentativas) |
| Quem levanta e rola para longe | não existia | 373 de 1020 (37%) |
| Quem apanha assim que levanta | 13% | 11% |

- **Repelir** (`REPELIR`): defendendo, frente + soco forte. Tira pouco, afasta, custa 40 de guarda. O empurrão do golpe defendido anulava o passo dele:
  57% passavam no vazio quando o rival batia de meia distância. Agora ele firma o pé e entra até encostar (`REPELIR_PASSO`).
- **Defesa perfeita**: já existia e ninguém percebia. Ganhou som, efeito e, no treino, o boneco que ataca e os quadros de erro.
- **Rolar para trás ao levantar** (`ROLAR`): 110 px e 13 quadros aberto no fim. Para tirar do jogo basta `ROLAR := false` em `scripts/lutador.gd`.

A CPU quase nunca espera um repelir para castigar, então o torneio não diz se ele está forte demais: isso só gente jogando mostra.

## Equilíbrio com os 26 lutadores
Torneio novo com Kobar, Ilvar e Zahrak: 325 confrontos, 8 rounds cada (metade de cada lado), 2600 rounds.

- Diferença de vitórias entre lutadores (desvio): **3,7**. Só a sorte, com 200 rounds por lutador, já dá uns 3,5: quase todos
  estão iguais dentro do que dá para medir.
- Fora da curva: Kessa 58%, Roma 42%, Kobar 41%. Cada um lutou mais 200 rounds com sementes novas antes de mudar algo.
- Varko (55%) e Morrowen (46%) também foram conferidos: 50% e 47%. Era sorte, ficaram como estavam.

| Lutador | O que mudou | Confirmação antes | Depois |
|---|---|---|---|
| Kobar | vida 940 → 980, jab 36 → 40, soco baixo 34 → 37; sem a lança, 32 → 35 e 32 → 34 | 41% | 49% |
| Roma | soco forte: preparo 17 → 15 quadros, recolhe em 0,31 s (era 0,34); chute: preparo 14 → 13 | 45% | 50% |
| Kessa | Dardo 84 → 76, Corrente 70 → 62, chute alto 100 → 96 | 57% | 50% |

Margem de cada porcentagem: uns 7 pontos. Só estes três foram medidos de novo, cada um contra todos os outros.

## Estilos

| Estilo | Quem usa | A regra só dele |
|---|---|---|
| Boxe | Cássio, Varko, Roma, Kessa | Jab emenda até na defesa; arranque para trás passa por dentro do golpe |
| Muay thai | Ysolde, Limiar, Solennar | Chute gasta mais a guarda e quase não perde a vez |
| Karatê | Sael | Contra-golpe tira mais vida; defesa perfeita mais fácil |
| Luta agarrada | Morrowen, Grael, Odrane | Agarrão mais longo e mais forte |
| Capoeira | Calyx, Tisne | Chute atrás de chute, arranque veloz |
| **Bojutsu** (novo) | Crysse, Iskra | Ponta da arma tira mais vida que o cabo |
| **Esgrima** (novo) | Quillon, Vaelor | Acertou, salta para trás e sai do troco |
| **Peso-pesado** (novo) | Thor, Ogrum, Hexagor | Golpe forte atravessa um golpe fraco |
| **Kali** (novo) | Thallow, Vessra, Nyra | Acertou, avança colado e continua |
| **Kung fu** (novo) | Vespera, Aster | Golpe fraco que acertou vira pulo |
| **Pincelada** (novo) | Tilde | Arma a tinta, empurra o rival nela e recua depois de acertar; soco forte e rasteira emendam em especial |
| **Leque de guerra** (novo) | Cambara | Três toques leves emendados liberam o golpe que joga para o alto; recua depois de acertar e plana no pulo |
| **Lança** (novo) | Kobar | Alcance longo, passo junto com o golpe e o arranque mais longo; dano baixo |
| **Arco-lâmina** (novo) | Ilvar | Corta com as duas pontas, recua meio passo e deixa golpe armado para depois |
| **Corrente e lâmina** (novo) | Zahrak | Lâmina curta de perto, balde na corrente de longe; pega na ponta e gasta mais a guarda |

### Chefes da história

Quem espera no meio da viagem usa um dos estilos acima, com golpes e especiais próprios. A força foi medida com a CPU jogando contra os 26 (208 rounds cada, metade de cada lado). A ideia é ficar mais duro que os lutadores e abaixo do último chefe; o número exato não é uma preocupação por enquanto.

| Chefe | Estilo | Vence | O que ele tem de diferente |
|---|---|---|---|
| Solennar (última luta) | Muay thai | 93% | O último chefe |
| O Vigia Oco | Peso-pesado | 71% ±6 | Gavetas que vão e voltam; apaga um especial do rival |
| O Colosso de Ferro | Peso-pesado | 76% ±6 | Não para com golpe fraco até perder as placas; depois fica rápido e frágil |
| O Peregrino Imóvel | Bojutsu | 63% ±7 | Anda aos saltos, some e chega batendo; uma vez por luta volta no tempo e recupera vida |
| O Porteiro Celeste | Bojutsu | 80% ±5 | A chave sai por outro arco, ao lado do rival; com os dois arcos de pé, tiro e golpe do rival voltam contra ele |
| A Serpente do Sal | Corrente e lâmina | 84% ±5 | Cabeça de perto, rabo de longe; atravessa a arena por baixo do chão; a onda vira pedra e segura um tiro |
| A Mãe das Mil Faces | Karatê, capoeira ou muay thai | 61% ±7 | Troca de rosto, e de estilo, no meio da luta: fecha as raízes e abre já batendo; o golpe forte cancela a troca |

## Referências
- Quadros de vantagem e tempo preso: [Garou: Mark of the Wolves, defesa](https://srk.shib.live/w/Garou:_Mark_of_the_Wolves/Defense)
  e [cálculo de dano](https://srk.shib.live/w/Garou:_Mark_of_the_Wolves/Calculation), [Ryu em Street Fighter 6](https://srk.shib.live/w/Street_Fighter_6/Ryu/Frame_data).
- Dano que diminui na sequência: [How Damage Scaling Holds Fighting Games Together](https://www.superjumpmagazine.com/how-damage-scaling-holds-fighting-games-together/)
  e [proporção em Guilty Gear](https://dustloop.com/w/GGACR/Damage).
- Por que não deixar a sequência longa demais: [The Single-Player Problem](https://www.gfinityesports.com/article/the-single-player-problem-why-modern-fighting-game-combos-have-gone-too-far).
- Equilíbrio entre lutadores diferentes: [Sirlin, partes 1](https://www.sirlin.net/articles/balancing-multiplayer-games-part-1-definitions),
  [2](https://sirlin.net/articles/balancing-multiplayer-games-part-2-viable-options) e [3](https://sirlin.net/articles/balancing-multiplayer-games-part-3-fairness),
  e [assimetria com quadros](https://www.gamedeveloper.com/design/theory-aiding-asymmetrical-balance-with-frame-data).
- Contra-golpe e quebra de guarda: [manual de The King of Fighters XV](https://www.snk-corp.co.jp/webmanual/kofxv/en/howtoplay2.php).

As referências serviram para entender as regras do gênero. Os números daqui vieram das medições do próprio jogo.
