# ============================================================ (18/12) PADRÃO "JOGO DE LUTA" — piloto na Iskra
# Regras (pensadas para a tela, câmera quase de perfil):
#  - guarda de lutadora: base larga, joelhos dobrados, mãos na altura do queixo, peito a 3/4;
#  - todo golpe tem CARGA (peso atrás) -> IMPACTO (linha reta do pé de trás à mão/pé, tronco entregue ao golpe,
#    mão livre no queixo; segura 2 sprites) -> VOLTA pela mesma linha;
#  - golpes fortes andam: passo do pé da frente e a bacia vai junto (o direto alcança mais que o jab);
#  - joelhos e cotovelos dos membros que golpeiam dobram NO PLANO DA TELA (polo com componente lateral ~0):
#    nada de canela dobrando para dentro da tela, que na projeção parece perna quebrada;
#  - chute frontal com a perna da FRENTE (perto da câmera): a raiz da perna fica à vista;
#  - chute alto com a perna de trás e o quadril virando por completo (de lado), tronco deitando para trás
#    para equilibrar, pé de apoio girando no chão.
def stance(**kw):
    P = dict(hip=V(0.0, 0.0, 0.89), pel=(30, 4, 0), chest=(36, 8, 0), head=(16, 2, 0),
             hand_r=V(0.18, -0.22, 1.12), elb_r=V(-0.3, -0.6, -1), stf=V(0.62, 0, 0.78),
             hand_l=V(0.30, 0.06, 1.30), elb_l=V(-0.3, 0.4, -1), grip_l="open", wrist_l=(0, -62, 0),
             foot_l=V(-0.30, 0.14, 0.075), knee_l=V(1, 0.25, 0.1), toe_l=V(0.60, 0.50, -0.45),
             foot_r=V(0.22, -0.12, 0.075), knee_r=V(1, -0.10, 0.1), toe_r=V(0.90, -0.15, -0.45),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), veu=0.0)
    P.update(kw); return P
