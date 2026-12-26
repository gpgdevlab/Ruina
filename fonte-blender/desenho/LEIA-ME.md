# Desenhos das telas de VS e de fim

O estilo é só do Ruina e sai da identidade do jogo: sombra cor de noite, luz do pôr do sol de um lado e do cristal do outro, retícula, contorno de papel e o golpe do logo cortando o desenho.

O modelo 3D entra apenas como **guia de pose e proporção** (o que é cada parte, para onde olha, onde a luz bate). Traço, manchas de sombra, tons e acabamento são refeitos em cima dela, na resolução do jogo.

- `lutadores.py`: a pose, a câmera e o detalhe-chave de cada um, mais o acabamento à mão. É aqui que se mexe para mudar um desenho.
- `guia.py`: tira a guia do modelo no Blender (material, cor da textura, brilho próprio, luz, profundidade).
- `estilo.py`: as regras do desenho. `contraluz` é a tela de VS, `poente` é a tela de fim.
- `desenha.py`: junta tudo e grava os PNG. As cores vêm da paleta do sprite (`../modelagem/pxchar_*.py`).
- `gera.sh`: faz tudo de uma vez.
- `miniatura.py` e `gera_miniatura.sh`: os retratos pequenos (veja abaixo).

O modelo precisa estar com a física de roupa e cabelo pronta: rode antes `../animacao/remodelagem/pano.py` no `.blend` de `../modelos`.

| Arquivo em `assets/desenhos` | Onde aparece |
|---|---|
| `<id>_sol.png` | VS, lado esquerdo |
| `<id>_noite.png` | VS, lado direito (o jogo espelha) |
| `<id>_fim.png` | tela de fim da história, já na posição |
| `<id>_<skin>_sol.png`, `_noite`, `_fim` | o mesmo, com a skin escolhida |

## Retratos pequenos

`assets/retratos/<id>[_<skin>]_32.png` (escolha de lutador) e `_24.png` (barra de vida e história) são desenhados direto no tamanho final. Reduzir o desenho grande ou o sprite dava ruído, mão na frente da cara e cabeça de tamanhos diferentes.

A guia deles é `guia.py ... rosto`: câmera no rosto, braços soltos e nada tapando a cara. Para mudar um, mexa em `QUADRO` (enquadramento) e `OLHO` em `miniatura.py`. `gera_miniatura.sh <python com bpy> <modelos> <guias do rosto> thor:todas` refaz os do Thor.

Nyra, Sael, Cassio, Thor e Kobar (`PERFIL`) olham de lado, no ângulo e na luz do desenho grande.

Morrowen, Hexagor, Quillon e Ogrum ainda usam os de `../animacao/remodelagem/retrato.py`, que já eram limpos.

## Skins

A skin troca só a cor, então usa a mesma guia da roupa normal: `python desenha.py <guias> ../../assets/desenhos cassio:todas` refaz as do Cassio. As rampas são as do sprite (`VISUAIS` em `pxchar_<id>.py`; a do Hexagor está em `../animacao/hexagor/furtivo.py`).

Exceção: as skins com modelo próprio (`PROPRIA` em `desenha.py`: `fossil`, `enxame`, `mare` e `hidra` do Hexagor, as quatro do Kobar, as duas do Ilvar, e `degelo` e `antes` da Crysse). Cada uma precisa do seu modelo (`<id>_<skin>.blend`) e ganha a sua guia; o `gera.sh` já separa.

Na tela de fim o lutador fica da cor do céu e a skin sumiria. Por isso cada uma tem o seu detalhe-chave em `lutadores.py`: `ALMA_SKIN` guarda a cor de algumas peças, e `BANHO` mistura a cor da skin com a do céu em quem é feito de um material só.

**Skin nova:** depois de criar as rampas, escolha o detalhe em `ALMA_SKIN` e gere os três desenhos. Sem eles o jogo mostra o desenho da roupa normal.

Quem não tem desenho continua com o retrato de 96 px ampliado. O Solennar tem pose em `lutadores.py`, mas não aparece em nenhuma das duas telas, então não tem arquivo em `assets`.
