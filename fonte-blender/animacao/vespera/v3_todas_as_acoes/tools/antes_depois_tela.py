"""antes_depois_tela.png: 17/12 em cima, novo embaixo, a 480x270 (tamanho real), dos 5 golpes principais (desenho do
quadro ativo = membro mais esticado), sobre um fundo do jogo. uso: python antes_depois_tela.py <dir_velho> <dir_novo> <fundo.png> <saida>"""
import json, sys
from PIL import Image, ImageDraw
OLD, NEW, BG, OUT = sys.argv[1:5]
G = [("jab", "hand_l", "hand_r"), ("cross", "hand_r", "hand_l"), ("kick_front", "foot_l", "foot_r"), ("kick_round", "foot_l", "foot_r"),
     ("crouch_kick", "foot_l", "foot_r")]
def sprite(base, an, bones):
    d = json.load(open(f"{base}/vespera.json")); q = d["animacoes"][an]["quadros"]
    b = max(bones, key=lambda k: max(x["ossos"][k][0] for x in q))
    i = max(range(len(q)), key=lambda i: q[i]["ossos"][b][0]); r = q[i]
    pg = Image.open(f"{base}/vespera_{r['pagina']}.png").convert("RGBA")
    x, y, w, h = r["rect"]; return pg.crop((x, y, x + w, y + h)), r["origem"], i
bg = Image.open(BG).convert("RGBA").resize((480, 270))
rows = []
for base, tag in ((OLD, "17/12"), (NEW, "novo")):
    row = Image.new("RGBA", (480 * len(G), 270))
    for k, (an, *bones) in enumerate(G):
        tile = bg.copy(); im, org, i = sprite(base, an, bones)
        gx, gy = 170, 232                     # pés no chão do cenário
        tile.alpha_composite(im, (gx - org[0], gy - org[1]))
        ImageDraw.Draw(tile).text((4, 4), f"{tag} {an} q{i}", fill=(255, 255, 0))
        row.paste(tile, (480 * k, 0))
    rows.append(row)
o = Image.new("RGBA", (rows[0].width, 540)); o.paste(rows[0], (0, 0)); o.paste(rows[1], (0, 270)); o.save(OUT); print(OUT, o.size)
