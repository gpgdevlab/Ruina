# Os sons do Ruina
Tudo o que se ouve no jogo sai daqui: 772 sons, escritos em Python e gravados em `assets/som/`.
Cada som é uma receita de poucas linhas: camadas somadas, cada uma com o seu volume.

```python
@e("ogrum/armadura", -15)                                  # nome do arquivo e volume final em dB
def _(r): return [(raspa(r, .38, 700, 1500, 1), .6),       # (som, volume, quando começa)
                  (_bloco(r, 300), 1, .3)]
```

## A regra
- **Som que se reconhece, não som real.** Uma espada faz "shing", um sino dobra, um lobo uiva. O material de verdade quase nunca soa assim.
- **Tem que caber no mundo.** A interface é pedra e cristal, a frota de Karvan é metal e motor, Selvara é madeira e folha.
- **Voz de gente é gente de verdade.** São gravações livres em 15 lutadores, cada um com as suas (só Cassio e Thallow dividem
  algumas na fala). Voz sintetizada não convence ninguém.
- **Quem não é gente não fala.** O Grael é sino, o Quillon é relógio, o Hexagor é um robô de seis feras. O Limiar é mudo.
- **Uma música só.** O tema de 8 compassos, em ré menor, volta em todas as faixas: cada mundo canta do jeito dele e o chefe canta torto.
  Ossara é a exceção: lá se luta sem música, só com o deserto.
- **Luta não espera a música.** Um round é curto: a faixa começa em cima, com guitarra, baixo e bateria por baixo dos instrumentos de cada mundo.
  A cada golpe a música recua uns 5 dB por um instante (`scripts/som.gd`), senão a guitarra encobre a pancada.

## Os arquivos
| Arquivo | O que faz |
|---|---|
| `gerar.py` | Gera e grava. Sem filtro, faz tudo |
| `base.py` | Ferramentas: ondas, ruído, filtros, sala, volume e o catálogo |
| `icones.py` | Peças prontas: soco, metal, pedra, vidro, sino, trovão, uivo, asas... |
| `lutadores.py` | Golpe da arma, corte no ar e assinatura de cada lutador; voz de quem não é gente |
| `vozes.py` | Voz de quem é gente: quem fala por quem e o acabamento de cada um |
| `gravacoes/` | As gravações usadas; autores e licenças em `AUTORES.md` |
| `especiais.py` | Cada momento de cada especial |
| `gerais.py` | O que vale para todos: defesa, chute, pulo, queda em cada chão |
| `telas.py` | Menus, escolha, mapa, VS e avisos da luta |
| `palcos.py` | Ambiente dos 19 palcos |
| `musicas.py` | As 12 faixas e a banda (guitarra e solo por síntese de corda, com pedal e caixa) |

## Como o jogo escolhe o som
Quem toca é `scripts/som.gd`. O nome do arquivo é que decide, sem tabela no meio:

| Nome | Quando toca |
|---|---|
| `lutadores/<id>/fraco_1`, `fraco_2` | O número é variação: o jogo sorteia e não repete a última |
| `lutadores/<id>/<especial>` | Começo do especial |
| `lutadores/<id>/<especial>_solta`, `_acerta`, `_acaba` | O projétil sai, pega no rival, morre no vazio |
| `lutadores/<id>/<especial>_<fase>` | O especial entrou nessa fase |
| `lutadores/<id>/voz_N`, `dor_N`, `grito_N`, `ko` | Voz nos golpes, ao apanhar, nos especiais e no nocaute. Sem `grito`, vale a `voz`; sem nenhuma, é mudo |
| `lutadores/<id>/voz_<roupa>_1` | A roupa tem voz própria; sem isso, vale a comum |
| `palcos/<id>` e `palcos/<id>_vida` | O leito do palco e o que acontece por cima dele |

Som novo é só criar com o nome certo. Se não existir, o jogo segue em silêncio ou usa o som comum.
Para ver o que foi pedido e o que falta: `godot --path . -- --som-log`.

## Gerar
Precisa de Python 3 com `numpy`, `scipy`, `soundfile` e `mido`, do `fluidsynth` e de três materiais livres:

| Material | Licença | Onde achar | Variável |
|---|---|---|---|
| [SFX Kit](https://wyzowl.com/sfx-kit/), da Wyzowl | CC0 | pacote npm `@fastmotion/sfx` 0.7.0, pasta `sounds` | `RUINA_KIT` |
| Gravações do Sonic Pi | CC0 | `apt install sonic-pi-samples` | `RUINA_SONICPI` |
| MuseScore General | MIT | `apt install musescore-general-soundfont` | `RUINA_FONTE` |

As vozes e outras gravações já vêm em `gravacoes/` (no Git LFS: rode `git lfs pull` antes).

```sh
export RUINA_KIT=/caminho/para/sounds
python3 tools/sons/gerar.py                       # tudo, uns 5 minutos
python3 tools/sons/gerar.py "lutadores/thor/*"    # só o Thor
```

O sorteio de cada som parte do nome dele, então a mesma receita dá sempre o mesmo arquivo.
Volumes: golpe forte -13 dB, golpe fraco -15,5, voz -19,5, grito -17, nocaute -15,5, música de luta -15,5, ambiente -26,5.
