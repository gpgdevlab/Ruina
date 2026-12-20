# Varko, Tisne, Roma, Limiar, Vaelor e Kessa (20/12)

- `kit.py`: parte do corpo de um lutador existente e veste o visual novo. `<id>.py` monta o modelo.
- `posekit.py` + `golpes_<id>.py`: as poses dos golpes. `anima.py` transforma as poses em ações.
- `fechar.sh <id>`: faz tudo (ações, render e atlas). `roupas.py <id>`: visuais extras por troca de cores.
- `golpes_varko_lobo.py`, `varko_armas.py`, `sucatao*.py`: forma de lobo, armas e cabeça de sucata.
- Os caminhos dentro dos scripts (`C:\home\...`) são da máquina onde rodaram: troque pelos da sua pasta.
- `golpes_comum.py`: movimentos comuns a Vaelor e Kessa (apanhar, defender, pular, cair, andar).
- `separa_lamina.py`: tira a lâmina do Vaelor (quadros de mão vazia) e separa a lâmina que voa.
