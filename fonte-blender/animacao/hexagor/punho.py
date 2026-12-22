"""O punho que sai voando no Punho Aurilo, sozinho: usa o quadro em que ele dispara. uso: python punho.py <hexagor_final.blend> <pasta de saída> <punho.png>"""
import sys, os
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, "..", "..", "pipeline")); ENT, PASTA, PNG = sys.argv[1:4]
import bpy
from PIL import Image
bpy.ops.wm.open_mainfile(filepath=ENT)
for o in [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("fera_l_")]: bpy.data.objects.remove(o, do_unlink=True)
SO = os.path.abspath(PASTA + "/punho.blend"); os.makedirs(PASTA, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=SO)
sys.argv = ["x", "--", "--id", "hexagor", "--blend", SO, "--out", PASTA, "--only", "special:5", "--nopack", "1", "--threads", "1"]
import pixel_render as P
P.main(); im = Image.open(PASTA + "/frames/special_05.png").convert("RGBA"); im = im.crop(im.getbbox()); im.save(PNG); print("PUNHO", im.size)
