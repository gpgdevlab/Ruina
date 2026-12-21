# folha_quadros.py: quadros de uma ou mais animações lado a lado, alinhados pelo pé (origem), com o índice.
# Serve para ver um tranco apontado pelo tools/checar_anim.tscn e para comparar antes/depois de um render.
# Só lê PNG/JSON (precisa do Pillow). As imagens estão no Git LFS: rode "git lfs pull" antes.
#
# Uso: python3 tools/folha_quadros.py <id> <anim[:i-j]>[,...] <saida.png> [--assets=pasta] [--antes=pasta] [--largura=110]
#   ex.: python3 tools/folha_quadros.py nyra idle:0-0,jump_punch:0-4 nyra.png
#        python3 tools/folha_quadros.py ogrum kick_front:12-19,idle:0-0 ogrum.png --antes=/tmp/ogrum_antigo
#   --assets: pasta com <id>/pixel/<id>.json (padrão: assets/ do jogo)
#   --antes:  outra pasta no mesmo formato; cada linha ganha embaixo a mesma animação da versão antiga
import json, os, sys
from PIL import Image, ImageDraw

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
opc = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
if len(args) < 3:
    sys.exit(__doc__ or "uso: folha_quadros.py <id> <anim[:i-j]>[,...] <saida.png>")
cid, pedidos, saida = args[0].lower(), args[1].split(","), args[2]
LARG = int(opc.get("largura", 110)); ALT = 170; PE = 150

def carregar(pasta):
    j = json.load(open(f"{pasta}/{cid}/pixel/{cid}.json"))
    paginas = {}
    def pagina(p):
        if p not in paginas:
            paginas[p] = Image.open(f"{pasta}/{cid}/pixel/{cid}_{p}.png").convert("RGBA")
        return paginas[p]
    return j["animacoes"], pagina

fontes = [("", carregar(opc.get("assets", RAIZ)))]
if "antes" in opc:
    fontes.append(("antes ", carregar(opc["antes"])))

linhas = []
for p in pedidos:
    nome, _, faixa = p.partition(":")
    for rotulo, (anims, pagina) in fontes:
        if nome not in anims:
            print(f"aviso: {rotulo}{nome} não existe"); continue
        qs = anims[nome]["quadros"]
        ini, fim = (int(x) for x in faixa.split("-")) if faixa else (0, len(qs) - 1)
        linhas.append((rotulo + nome, [(i, qs[i]) for i in range(ini, min(fim, len(qs) - 1) + 1)], pagina))

img = Image.new("RGB", (LARG * max(len(l[1]) for l in linhas), ALT * len(linhas)), (40, 40, 52))
d = ImageDraw.Draw(img)
for r, (nome, qs, pagina) in enumerate(linhas):
    for c, (i, q) in enumerate(qs):
        x, y, w, h = q["rect"]; ox, oy = q["origem"]
        sp = pagina(q.get("pagina", 0)).crop((x, y, x + w, y + h))
        img.paste(sp, (c * LARG + 45 - ox, r * ALT + PE - oy), sp)
        d.line([(c * LARG, r * ALT + PE), (c * LARG + LARG - 4, r * ALT + PE)], fill=(90, 90, 110))
        d.line([(c * LARG + 45, r * ALT + PE - 4), (c * LARG + 45, r * ALT + PE + 4)], fill=(255, 90, 90))  # origem
        d.text((c * LARG + 3, r * ALT + 3), f"{nome} {i}", fill=(255, 255, 120))
img.resize((img.width * 2, img.height * 2), Image.NEAREST).save(saida)
print(saida, img.size)
