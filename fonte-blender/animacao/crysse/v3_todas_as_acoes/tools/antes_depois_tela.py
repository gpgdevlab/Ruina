"""antes_depois_tela.png: 17/12 em cima, novo embaixo; cada painel é uma tela 480x270 (1 px de sprite = 1 px de
tela, como no jogo) com o desenho de maior extensão de cada um dos 5 golpes principais."""
import json, sys
from PIL import Image, ImageDraw
OLD = "/mnt/project-files/ruina-arcana/assets/crysse/pixel"; NEW = "/root/anim3/jogo_crysse/assets/crysse/pixel"
G = [("jab", "hand_l"), ("cross", "hand_r"), ("kick_front", "foot_l"), ("kick_round", "foot_l"), ("crouch_kick", "foot_l")]
def frames(base):
    J = json.load(open(f"{base}/crysse.json")); pg = {}
    out = []
    for an, b in G:
        q = J["animacoes"][an]["quadros"]
        k = max(range(len(q)), key=lambda i: q[i]["ossos"][b][0] + (q[i]["ossos"][b][1] * 0.3 if an == "kick_round" else 0))
        r = q[k]; p = r.get("pagina", 0)
        if p not in pg: pg[p] = Image.open(f"{base}/crysse_{p}.png").convert("RGBA")
        x, y, w, h = r["rect"]; out.append((an, k, pg[p].crop((x, y, x + w, y + h)), r["origem"]))
    return out
def painel(fr, lab):
    an, k, im, org = fr
    o = Image.new("RGBA", (480, 270), (34, 24, 52, 255)); d = ImageDraw.Draw(o)
    d.rectangle((0, 236, 480, 270), fill=(52, 38, 70, 255))
    o.alpha_composite(im, (int(170 - org[0]), int(236 - org[1])))
    d.text((4, 4), f"{lab} {an} q{k}", fill=(255, 230, 120)); return o
rows = [frames(OLD), frames(NEW)]
S = Image.new("RGBA", (480 * 5 + 8 * 4, 270 * 2 + 8), (255, 255, 255, 255))
for j, (row, lab) in enumerate(zip(rows, ("17/12", "novo"))):
    for i, fr in enumerate(row): S.alpha_composite(painel(fr, lab), (i * 488, j * 278))
S.save(sys.argv[1]); print(sys.argv[1], [ (f[0], f[1]) for f in rows[0]], [(f[0], f[1]) for f in rows[1]])
