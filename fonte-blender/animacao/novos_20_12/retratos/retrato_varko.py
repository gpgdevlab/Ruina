"""Retratos do VARKO com o mesmo desenho dos sprites. -- <n> <px_por_metro> <acao:quadro,...> [yaw]"""
import sys
N = r"C:\home\claude\v4\novos"; sys.path.insert(0, N + r"\pipeline")
n, ppm, only, yaw = sys.argv[-4:]
sys.argv = ["x", "--", "--id", "varko", "--blend", N + r"\varko_final.blend", "--out", N + r"\retratos\varko_r" + n, "--only", only, "--nopack", "1", "--threads", "2"]
import sprite_common as S
S.CAM_YAW = float(yaw); S.CAM_PITCH = 3.0
import pixel_render as P
P.PXM = int(ppm); P.main()
