"""compara.py <base_antes> <base_novo> <saida> [esc] [acoes]: tiras do jogo (antes em cima, novo embaixo)."""
import sys
sys.path.insert(0, "/root/auditoria")
from tira import tira
from PIL import Image, ImageDraw
a, b, out = sys.argv[1:4]; esc = int(sys.argv[4]) if len(sys.argv) > 4 else 3
acoes = sys.argv[5].split(",") if len(sys.argv) > 5 else ["kick_front", "kick_round", "crouch_kick", "jump_kick"]
rows = []
for ac in acoes:
    for lab, base in (("19/12 " + ac, a), ("NOVO " + ac, b)):
        im, _ = tira(base, "vessra", ac, esc); rows.append((lab, im))
W = max(im.width for _, im in rows); H = sum(im.height + 14 for _, im in rows)
o = Image.new("RGBA", (W, H), (28, 28, 40, 255)); d = ImageDraw.Draw(o); y = 0
for lab, im in rows:
    d.text((3, y), lab, fill=(230, 200, 120) if lab.startswith("NOVO") else (200, 200, 200)); y += 14
    o.alpha_composite(im, (0, y)); y += im.height
o.save(out); print(out, o.size)
