# Desenhos feitos à mão (sem modelo 3D)

- `traco.py`: a prancheta. Formas curvas preenchidas por tom, traço de nanquim com peso variável, pesponto, pontilhado e fio de luz; reduz 8x para pixel art com paleta fechada.
- `cassio.py`: o Cassio da tela final. `python cassio.py <raiz do projeto>` gera `assets/desenhos/cassio_fim.png` (precisa de numpy e Pillow).

A tela final procura `assets/desenhos/<id>_fim.png`; quem não tem desenho continua com o retrato de 96 px ampliado.
