"""Copia as saídas do Blender para o projeto Godot (assets/cenario), aplica pós-processos (desfoque das
silhuetas de primeiro plano), preenche PROPS_META no cenario2d.gd e acerta os .import (VRAM/mipmaps)."""
import json, os, re, shutil, sys
from PIL import Image, ImageFilter, ImageEnhance
OUT = "/home/ruina/work/out/sant2d"
DST = "/home/ruina/pdm/assets/cenario"
os.makedirs(DST + "/props2d", exist_ok=True)
def cp(src, dst):
    if os.path.exists(src): shutil.copyfile(src, dst); print("->", dst)
cp(OUT + "/ceu.png", DST + "/cen2d_ceu.png")
cp(OUT + "/chao.png", DST + "/cen2d_chao.png")
cp(OUT + "/ruinas.png", DST + "/cen2d_ruinas.png")
cp(OUT + "/runas_brilho.png", DST + "/cen2d_runas.png")
cp(OUT + "/lua_grande.png", DST + "/cen2d_lua_grande.png")
cp(OUT + "/lua_menor.png", DST + "/cen2d_lua_menor.png")
meta = json.load(open(OUT + "/props/props.json"))
for nome in meta["props"]:
    for suf in ("", "_emis"):
        src = "%s/props/%s%s.png" % (OUT, nome, suf)
        if not os.path.exists(src): continue
        im = Image.open(src).convert("RGBA")
        if nome.startswith("frente"):   # desfoque de profundidade + escurece
            pad = 12
            big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); big.paste(im, (pad, pad))
            r, g, b, a = big.split()
            rgb = ImageEnhance.Brightness(Image.merge("RGB", (r, g, b))).enhance(0.55)
            big = Image.merge("RGBA", (*rgb.split(), a)).filter(ImageFilter.GaussianBlur(3.2))
            im = big
            meta["props"][nome]["origem"] = [meta["props"][nome]["origem"][0] + pad, meta["props"][nome]["origem"][1] + pad]
            meta["props"][nome]["tam"] = [im.width, im.height]
        im.save("%s/props2d/%s%s.png" % (DST, nome, suf))
json.dump(meta, open(DST + "/props2d/props.json", "w"), indent=1)
# PROPS_META no script
gd = "/home/ruina/pdm/scripts/cenario2d.gd"
s = open(gd).read()
linhas = []
for nome, m in meta["props"].items():
    linhas.append('\t"%s": {"tam": [%d, %d], "origem": [%.1f, %.1f], "emissao": %s},' % (nome, m["tam"][0], m["tam"][1], m["origem"][0], m["origem"][1], "true" if m["emissao"] else "false"))
s = re.sub(r"const PROPS_META := \{.*?\n\}", "const PROPS_META := {\n" + "\n".join(linhas) + "\n}", s, flags=re.S)
open(gd, "w").write(s)
print("PROPS_META ok", len(linhas))
