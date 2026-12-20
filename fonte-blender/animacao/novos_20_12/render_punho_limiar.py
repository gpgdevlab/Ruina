"""Punho gigante do LIMIAR (Golpe Distante): o mesmo braço esticado do "special" (quadro 7) renderizado em escala maior
pela mesma linha de pixel; depois cortar_punho_limiar.py recorta do cotovelo para a frente.
blender -b --factory-startup --python-use-system-env --python render_punho_limiar.py -- --id limiar --blend limiar_final.blend
  --out atlas/limiar_punho --actions special --only special:7 --nopack 1"""
import sys
sys.path.insert(0, r"C:\home\claude\v4\novos\pipeline")
import pixel_render as R
R.PXM = 340
import bpy
_s = R.setup_scene
def _cena(opt, meshes):      # punho de estátua: a mão um pouco maior que a do corpo
    for a in bpy.data.objects:
        if a.type == "ARMATURE":
            a.data.bones["hand_l"].inherit_scale = "FULL"; a.pose.bones["hand_l"].scale = (1.3, 1.3, 1.3)
    return _s(opt, meshes)
R.setup_scene = _cena
R.main()
