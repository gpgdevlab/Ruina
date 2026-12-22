"""Retratos do HEXAGOR, com o mesmo desenho dos sprites. uso: python retrato.py <hexagor_final.blend> <pasta de saída> <tamanho: 96, 64, 32 ou 24>"""
import sys, os, json
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, "..", "..", "pipeline")); ENT, PASTA, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
PPM = {96: 140, 64: 94, 32: 60, 24: 45}[n]; Q = 13; tmp = f"{PASTA}/r{n}"
sys.argv = ["x", "--", "--id", "hexagor", "--blend", ENT, "--out", tmp, "--only", f"intro:{Q}", "--nopack", "1", "--threads", "1"]
import sprite_common as S
S.CAM_YAW = 52.0; S.CAM_PITCH = 3.0
import pixel_render as P
P.PXM = PPM; P.main()
from PIL import Image
im = Image.open(f"{tmp}/frames/intro_{Q}.png").convert("RGBA"); q = json.load(open(f"{tmp}/meta/intro.json"))["quadros"][0]
hx = q["origem"][0] + q["ossos"]["head"][0] * PPM; hy = q["origem"][1] - q["ossos"]["head"][1] * PPM; x0, y0 = int(hx - n * .52), int(hy - n * (.46 if n > 32 else .60))
o = Image.new("RGBA", (n, n)); o.paste(im.crop((x0, y0, x0 + n, y0 + n)), (0, 0)); o.save(f"{PASTA}/hexagor_{n}.png"); print("RETRATO", n, q["origem"], im.size)
