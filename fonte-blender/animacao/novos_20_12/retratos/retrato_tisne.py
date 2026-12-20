"""Retratos do TISNE com o mesmo desenho dos sprites (contorno dourado): render direto em pixel nos 4 tamanhos.
blender -b --factory-startup --python-use-system-env --python retratos/retrato_tisne.py -- <n> <px_por_metro>"""
import sys, os
N = r"C:\home\claude\v4\novos"; sys.path.insert(0, N + r"\pipeline")
n, ppm = sys.argv[-2:]
sys.argv = ["x", "--", "--id", "tisne", "--blend", N + r"\tisne_final.blend", "--out", N + r"\retratos\tisne_r" + n, "--only", "intro:10", "--nopack", "1", "--threads", "2"]
import sprite_common as S
S.CAM_YAW = 52.0; S.CAM_PITCH = 3.0
import pixel_render as P
P.PXM = int(ppm); P.main()
