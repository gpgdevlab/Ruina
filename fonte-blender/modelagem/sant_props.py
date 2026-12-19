"""Adereços 3D do 'Santuário Partido' pro Godot: aglomerados de cristal, blocos gastos, tambor de coluna
caído, toco de coluna partida e lajes de degrau. Só geometria (o Godot aplica shaders próprios por nome)."""
import bpy, bmesh, math, random, sys
sys.path.insert(0, "/home/ruina/work/scripts")
from sant_common import link_obj
from sant_geo import *
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
OUT = "/home/ruina/pdm/assets/cenario/santuario_props.glb"
def mat(n):
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n); return m
def faz(nome, fn, mname, smooth=True):
    bm = bmesh.new(); fn(bm)
    ob = link_obj(nome, bm, mat(mname), smooth)
    return ob
faz("CristalA", lambda bm: cristal(bm, (0, 0, 0), 9, 1.7, 0.26, 11), "cristal", False)
faz("CristalB", lambda bm: cristal(bm, (0, 0, 0), 5, 0.9, 0.16, 12), "cristal", False)
faz("CristalC", lambda bm: cristal(bm, (0, 0, 0), 7, 1.2, 0.2, 13, 0.8), "cristal", False)
faz("Bloco1", lambda bm: bloco(bm, (0.9, 0.7, 0.55), (0, 0, 0.27), (0, 0, 0), 3, 0.03, 6), "pedra")
faz("Bloco2", lambda bm: bloco(bm, (1.3, 0.6, 0.5), (0, 0, 0.24), (0.08, 0.05, 0), 4, 0.035, 6), "entalhe")
faz("Bloco3", lambda bm: bloco(bm, (0.5, 0.45, 0.4), (0, 0, 0.18), (0.3, 0.2, 0.5), 5, 0.03, 5), "pedra")
faz("Tambor", lambda bm: lathe(bm, [(0.36, -0.42, 1), (0.37, 0.0, 1), (0.36, 0.42, 1)], 32, Matrix.Translation((0, 0, 0.34)) @ Matrix.Rotation(1.5708, 4, "Y"), 16, 0.03, 7), "pedra")
faz("Toco", lambda bm: coluna(bm, 0, 0, 1.6, 0.34, True, 21), "pedra")
for k in range(3):
    faz("Laje%d" % k, lambda bm, k=k: bloco(bm, (2.1, 0.75, 0.26), (0, 0, 0.13), (0, 0, 0), 30 + k, 0.025, 8), "entalhe" if k == 1 else "pedra")
# espalha só pra não sobrepor no arquivo (o Godot reposiciona cada um)
for i, ob in enumerate(bpy.context.scene.objects): ob.location.x = i * 3.0
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_apply=True, export_materials="EXPORT",
                          export_normals=True, export_yup=True)
print("OK", OUT)
