"""uso: python3 zoom.py saida.png esc json acao:i,acao:i ... [json2]  -> quadros lado a lado alinhados pela origem"""
import sys, json
from PIL import Image, ImageDraw
sys.path.insert(0, "/root/anim3/ysolde")
from folha import carrega
dst, esc = sys.argv[1], int(sys.argv[2]); jps = sys.argv[4:] or []
specs = [s.split(":") for s in sys.argv[3].split(",")]
rows = []
for jp in jps:
    d, img = carrega(jp); W, H = 120, 130
    out = Image.new("RGBA", (W * len(specs), H), (28, 28, 40, 255)); dr = ImageDraw.Draw(out)
    for k, (a, i) in enumerate(specs):
        q = d["animacoes"][a]["quadros"]; i = int(i)
        if i >= len(q): continue
        r = q[i]; x, y, w, h = r["rect"]; im = img(r["pagina"]).crop((x, y, x + w, y + h))
        out.alpha_composite(im, (k * W + 40 - r["origem"][0], H - 6 - r["origem"][1]))
        dr.text((k * W + 2, 2), f"{a}[{i}]", fill=(200, 200, 120, 255))
        dr.line([(k * W, H - 6), (k * W + W - 2, H - 6)], fill=(70, 70, 90, 255))
    rows.append(out)
o = Image.new("RGBA", (rows[0].width, sum(r.height for r in rows)))
y = 0
for r in rows: o.alpha_composite(r, (0, y)); y += r.height
o.resize((o.width * esc, o.height * esc), Image.NEAREST).save(dst); print(dst)
