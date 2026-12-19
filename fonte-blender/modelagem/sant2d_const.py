"""Constantes da câmera virtual do palco 2D (compartilhadas pelos scripts sant2d_* e pelo cenario2d.gd).
Convenção Blender: X = lateral (direita da tela), Y = profundidade (para longe da câmera), Z = altura.
Os lutadores ficam no plano Y=0; a câmera virtual fica em (0, -D, EYE) olhando para +Y, horizontal.
No mundo 2D do Godot: 1 m no plano dos lutadores = PXM px; chão dos lutadores em y=Y_CHAO.
Um ponto do chão com profundidade d (distância da câmera) tem fator f = D/d e aparece em
  x = X*PXM*f,  y = YH + EYE_PX*f   (com a câmera do jogo em x=0, y=Y_REF)."""
PXM = 252.0
D = 7.6
EYE = 0.8
Y_CHAO = 620.0
EYE_PX = EYE * PXM           # 201.6
YH = Y_CHAO - EYE_PX         # 418.4 (horizonte)
F = PXM * D                  # distância focal em px (1915.2)
# círculo de runas (centro no chão, raios em m)
CIRC_C = (0.0, 1.0)
CIRC_R = 3.55
MANDALA_EXT = 3.7            # imagem plana cobre [-EXT, EXT] em volta do centro
# ruínas: profundidade de referência da camada (Y no Blender) e escala resultante
Y_REF = 343.0               # y do centro da Camera2D do jogo com zoom 1 (main.gd)
Y_RUINAS = 34.6              # deslocamento aplicado à cena de ruínas (y=0 dela)
D_RUINAS_REF = 45.2          # profundidade (da câmera) usada na projeção ortográfica da camada
F_RUINAS = D / D_RUINAS_REF  # 0.168

def f_de_prof(d): return D / d
def y_chao_de_f(f): return YH + EYE_PX * f
