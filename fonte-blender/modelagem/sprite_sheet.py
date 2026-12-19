"""Folha de conferência: python3 sprite_sheet.py SRC out.png acao:i [acao:i ...] [--ossos] [--escala 1.0]
SRC = pasta de render (frames/ + meta/)  ou  pasta final de sprites (<id>.json + páginas).
Desenha cada quadro sobre fundo roxo escuro, alinhado pela origem (linha do chão), com rótulo; --ossos marca os ossos."""
import sys, os, json, glob
from PIL import Image, ImageDraw

a = sys.argv[1:]
src, out = a[0], a[1]
ossos = "--ossos" in a
esc = float(a[a.index("--escala") + 1]) if "--escala" in a else 1.0
items = [x for x in a[2:] if ":" in x]
PXM = 252


def load_frames():
    js = glob.glob(os.path.join(src, "*.json"))
    if js:   # formato final (atlas)
        J = json.load(open(js[0])); pages = {}
        def get(an, i):
            q = J["animacoes"][an]["quadros"][i]
            p = q["pagina"]
            if p not in pages:
                pages[p] = Image.open(os.path.join(src, "%s_%d.png" % (os.path.basename(js[0])[:-5], p))).convert("RGBA")
            x, y, w, h = q["rect"]
            return pages[p].crop((x, y, x + w, y + h)), q["origem"], q["ossos"]
        return get
    def get(an, i):
        m = json.load(open(os.path.join(src, "meta", an + ".json")))
        q = [q for q in m["quadros"] if q["i"] == i][0]
        return Image.open(os.path.join(src, "frames", q["arquivo"])).convert("RGBA"), q["origem"], q["ossos"]
    return get


get = load_frames()
cells = []
for it in items:
    an, i = it.split(":"); i = int(i)
    cells.append((it,) + get(an, i))
# célula: largura fixa centrada na origem
up = max(o[1] for _, im, o, _ in cells); down = max(im.size[1] - o[1] for _, im, o, _ in cells)
left = max(o[0] for _, im, o, _ in cells); right = max(im.size[0] - o[0] for _, im, o, _ in cells)
cw = int(left + right + 20); ch = int(up + down + 40)
cols = min(len(cells), 6); rows = (len(cells) + cols - 1) // cols
sheet = Image.new("RGBA", (cw * cols, ch * rows), (34, 22, 52, 255))
d = ImageDraw.Draw(sheet)
for k, (lab, im, o, bones) in enumerate(cells):
    cx, cy = (k % cols) * cw, (k // cols) * ch
    ox, oy = cx + 10 + left, cy + 30 + up
    d.line([(cx + 4, oy), (cx + cw - 4, oy)], fill=(80, 60, 110, 255))
    sheet.alpha_composite(im, (int(round(ox - o[0])), int(round(oy - o[1]))))
    d.text((cx + 6, cy + 6), lab, fill=(255, 220, 120, 255))
    if ossos:
        for b, (fx, fy) in bones.items():
            x, y = ox + fx * PXM, oy - fy * PXM
            col = (255, 60, 60, 255) if b.endswith("_r") else (60, 200, 255, 255) if b.endswith("_l") else (255, 255, 80, 255)
            r = 4 if b.startswith(("hand", "foot", "head")) else 2.5
            d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=(0, 0, 0, 255))
        d.ellipse([ox - 3, oy - 3, ox + 3, oy + 3], outline=(255, 255, 255, 255))
if esc != 1.0:
    sheet = sheet.resize((int(sheet.size[0] * esc), int(sheet.size[1] * esc)), Image.LANCZOS)
sheet.save(out)
print("sheet", out, sheet.size)
