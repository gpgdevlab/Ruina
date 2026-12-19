"""Ajusta os .import das texturas do cenário 2D: VRAM comprimido + mipmaps nas camadas grandes."""
import glob, re
D = "/home/ruina/pdm/assets/cenario/"
grandes = {"cen2d_ceu.png": (2, True), "cen2d_chao.png": (2, True), "cen2d_ruinas.png": (2, True)}
for f in glob.glob(D + "cen2d_*.png.import") + glob.glob(D + "props2d/*.png.import"):
    nome = f.split("/")[-1][:-7]
    s = open(f).read()
    modo, mip = grandes.get(nome, (0, False))
    s = re.sub(r"compress/mode=\d", "compress/mode=%d" % modo, s)
    s = re.sub(r"mipmaps/generate=\w+", "mipmaps/generate=%s" % ("true" if mip else "false"), s)
    if nome == "cen2d_runas.png":
        s = re.sub(r"process/fix_alpha_border=\w+", "process/fix_alpha_border=false", s)
    open(f, "w").write(s); print(nome, modo, mip)
