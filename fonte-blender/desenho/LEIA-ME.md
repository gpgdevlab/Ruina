# Desenhos das telas de VS e de fim

O estilo é só do Ruina e sai da identidade do jogo: sombra cor de noite, luz do pôr do sol de um lado e do cristal do outro, retícula, contorno de papel e o golpe do logo cortando o desenho.

O modelo 3D entra apenas como **guia de pose e proporção** (o que é cada parte, para onde olha, onde a luz bate). Traço, manchas de sombra, tons e acabamento são refeitos em cima dela, na resolução do jogo.

- `lutadores.py`: a pose, a câmera e o detalhe-chave de cada um, mais o acabamento à mão. É aqui que se mexe para mudar um desenho.
- `guia.py`: tira a guia do modelo no Blender (material, cor da textura, brilho próprio, luz, profundidade).
- `estilo.py`: as regras do desenho. `contraluz` é a tela de VS, `poente` é a tela de fim.
- `desenha.py`: junta tudo e grava os PNG. As cores vêm da paleta do sprite (`../modelagem/pxchar_*.py`).
- `gera.sh`: faz tudo de uma vez.

O modelo precisa estar com a física de roupa e cabelo pronta: rode antes `../animacao/remodelagem/pano.py` no `.blend` de `../modelos`.

| Arquivo em `assets/desenhos` | Onde aparece |
|---|---|
| `<id>_sol.png` | VS, lado esquerdo |
| `<id>_noite.png` | VS, lado direito (o jogo espelha) |
| `<id>_fim.png` | tela de fim da história, já na posição |

Quem não tem desenho continua com o retrato de 96 px ampliado. O Solennar tem pose em `lutadores.py`, mas não aparece em nenhuma das duas telas, então não tem arquivo em `assets`.
