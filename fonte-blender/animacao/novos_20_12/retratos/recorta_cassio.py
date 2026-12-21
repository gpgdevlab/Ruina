import sys, json; sys.path.insert(0, r"C:\home\claude\pylib")
from PIL import Image
R = r"C:\home\claude\v4\novos\retratos"; ims = []
for n, ppm, baixo in ((96, 150, .50), (64, 100, .50), (32, 64, .24), (24, 48, .24)):
    im = Image.open(rf"{R}\cassio_r{n}\frames\intro_00.png").convert("RGBA"); q = json.load(open(rf"{R}\cassio_r{n}\meta\intro.json"))["quadros"][0]
    hx = q["origem"][0] + q["ossos"]["head"][0] * ppm; topo = im.getbbox()[1]
    import math
    x0 = int(hx - n * .50); y0 = topo - 2
    o = Image.new("RGBA", (n, n)); o.paste(im.crop((x0, y0, x0 + n, y0 + n)), (0, 0)); o.save(rf"{R}\cassio_{n}.png"); ims.append(o)
f = Image.new("RGB", (1200, 384), (40, 30, 55)); x = 0
for i in ims: r = i.resize((288, 288) if i.width > 32 else (192, 192), 0); f.paste(r, (x, 10), r); x += r.width + 12
f.save(rf"{R}\prova_cassio.png")
