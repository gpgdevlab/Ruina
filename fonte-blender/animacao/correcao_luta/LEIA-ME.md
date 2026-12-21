# Correção da luta (dezembro de 2026)

Scripts usados para corrigir as animações dos 22 lutadores seguindo o guia de correção da luta:
joelhos que dobravam para trás, pés tortos, quadril e tronco fora de sincronia, e o balanço de capas,
sobretudos e roupas. Também ficam aqui os scripts do vídeo de comparação e das provas visuais.

Principais:
- `joelho.py`, `joelho_rel.py`: procuram quadros com o joelho dobrado ao contrário.
- `meio_quadro.py`: cria um quadro intermediário quando a perna salta demais entre dois quadros.
- `pano_corrige.py`: balanço de capas, sobretudos e saias, preso na cintura.
- `tempos.py`: grava `data/tempos_golpes.json`, mantendo o tempo dos golpes igual ao de antes.
- `casaco_cores.py`, `gravata.py`: cores do sobretudo e da gravata do Cássio.
- `junta.py`: junta as partes renderizadas em paralelo (em ordem alfabética).

Os modelos novos do Cássio e do Ollo estão em `../novos_20_12/cassio2.py`, `ollo2.py` e `ollo2_anim.py`.
Os caminhos de pasta dentro dos scripts são os da máquina onde foram rodados: ajuste antes de usar.
