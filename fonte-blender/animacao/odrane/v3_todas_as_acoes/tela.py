"""antes_depois_tela.png: quadro ativo dos 5 golpes principais, 1x, em painéis 480x270 (17/12 em cima, novo embaixo)."""
import json, sys, glob
from PIL import Image, ImageDraw
sys.path.insert(0, "/root/anim3/odrane")
OLD = "/mnt/project-files/ruina-arcana/assets/odrane/pixel"; NEW = "/root/anim3/odrane/pixelB/odrane"
G = [("jab", ["hand_l", "hand_r"]), ("cross", ["hand_r", "hand_l"]), ("kick_front", ["foot_r", "foot_l"]),
     ("kick_round", ["foot_r", "foot_l"]), ("crouch_kick", ["foot_r", "foot_l"])]
bg = None
caps = sorted(glob.glob("/root/auditoria/odrane/_tmp/cap_a/cap_*.png"))
bg = None  # a captura de fundo já tinha lutadores; fundo liso
def pico(qs, c):
    best = None
    for o in c:
        xs = [q["ossos"][o][0] for q in qs]; ip = max(range(len(xs)), key=lambda i: xs[i]); av = xs[ip] - xs[0]
        if best and av <= best[2] + 0.08: continue
        best = (o, ip, av)
    return best[1]
def painel(base, a, c):
    d = json.load(open(f"{base}/odrane.json")); qs = d["animacoes"][a]["quadros"]; i = pico(qs, c); r = qs[i]
    pg = Image.open(f"{base}/odrane_{r['pagina']}.png").convert("RGBA"); x, y, w, h = r["rect"]
    p = Image.new("RGBA", (480, 270), (20, 22, 34, 255))
    if bg: p = bg.copy(); p.alpha_composite(Image.new("RGBA", (480, 270), (0, 0, 0, 150)))
    gx, gy = 200, 240
    ImageDraw.Draw(p).line((0, gy, 480, gy), fill=(90, 90, 110, 255))
    p.alpha_composite(pg.crop((x, y, x + w, y + h)), (gx - r["origem"][0], gy - r["origem"][1]))
    ImageDraw.Draw(p).text((4, 4), f"{a} q{i}", fill=(255, 220, 90))
    return p
o = Image.new("RGBA", (480 * 5, 270 * 2 + 4), (0, 0, 0, 255))
for k, (a, c) in enumerate(G):
    o.paste(painel(OLD, a, c), (480 * k, 0)); o.paste(painel(NEW, a, c), (480 * k, 274))
ImageDraw.Draw(o).text((4, 258), "17/12", fill=(255, 255, 255)); ImageDraw.Draw(o).text((4, 532), "novo", fill=(255, 255, 255))
o.save("/root/anim3/odrane/antes_depois_tela.png"); print(o.size)
