"""Vespera — 3a passada (anim3, 18/12). Todas as 23 ações refeitas do zero (poses-chave + IK), lógica de movimento
das folhas de referência (SF2): perfil, antecipação curta, membro TOTALMENTE esticado no ativo, peso entrando, pé de
apoio fixo, bacia em rampa. Asas: modelo contínuo (abertura filtrada no tempo, máx. ~20 graus por desenho; giro do
tronco amortecido para a asa não virar de lado nem de frente). Pétalas da saia: pesos refeitos em gradiente suave.
Base: v_final.blend original (só leitura). Saída: /root/anim3/vespera/anim_v3.blend.
uso: ~/bvenv/bin/python v3_anim.py [-- acao1 acao2 ...]
Convenção V(frente, x, z): frente = -Y do Blender (direita da tela), x = +X (lado esquerdo dela, longe da câmera).
Câmera do lado -X (perto = lado direito dela). yaw>0 = peito virado para a câmera; perfil puro = yaw -20.
"""
import sys, os, math
import bpy
from mathutils import Vector, Quaternion, Matrix

SRC = "/root/blends6/out/vespera/v_final.blend"
DST = "/root/anim3/vespera/anim_v3.blend"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BASE_BLEND = os.environ.get("V3_BASE", SRC)
bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
