import sys
from PIL import Image, ImageDraw
sys.path.insert(0, "/root/anim3/ysolde")
from folha import tira
OLD = "/mnt/project-files/ruina-arcana/assets/ysolde/pixel/ysolde.json"; NEW = sys.argv[1]
G = {"socos": ["jab", "cross"], "chutes": ["kick_front", "kick_round"], "agachados": ["crouch_punch", "crouch_kick"],
     "pulo_ar": ["jump", "jump_punch", "jump_kick"], "dano_queda": ["hit_high", "hit_low", "knockdown", "getup"]}
def faixa(jp, acoes):
    ts = [tira(jp, a, ALT=125, LARG=95) for a in acoes]
    W = sum(t.width for t in ts) + 12 * (len(ts) - 1); o = Image.new("RGBA", (W, 125), (15, 15, 22, 255)); x = 0
    for t in ts: o.alpha_composite(t, (x, 0)); x += t.width + 12
    return o
def rot(w, txt):
    l = Image.new("RGBA", (w, 14), (10, 10, 14, 255)); ImageDraw.Draw(l).text((3, 1), txt, fill=(235, 205, 120, 255)); return l
for g, acoes in G.items():
    ref = Image.open(f"/root/anim3/ysolde/ref/ref_{g}.png").convert("RGBA")
    a = faixa(OLD, acoes); b = faixa(NEW, acoes)
    W = max(ref.width, a.width, b.width)
    parts = [rot(W, f"REFERÊNCIA (só lógica do movimento, comparação interna) — {g}"), ref,
             rot(W, "17/12: " + ", ".join(acoes)), a, rot(W, "NOVO (18/12, 3a passada): " + ", ".join(acoes)), b]
    o = Image.new("RGBA", (W, sum(p.height for p in parts)), (10, 10, 14, 255)); y = 0
    for p in parts: o.alpha_composite(p, (0, y)); y += p.height
    o.save(f"/root/anim3/ysolde/ref_x_novo_{g}_1x.png"); o.resize((W * 2, o.height * 2), Image.NEAREST).save(f"/root/anim3/ysolde/ref_x_novo_{g}_2x.png")
    print(g, o.size)
# antes/depois na tela 480x270: quadro de pico de cada golpe, 17/12 em cima e novo embaixo
import json
import importlib.util
def pico(jp, a, osso):
    d = json.load(open(jp)); q = d["animacoes"][a]["quadros"]
    cand = {"jab": ["hand_l", "hand_r"], "cross": ["hand_r", "hand_l"], "kick_front": ["foot_r", "foot_l"],
            "kick_round": ["foot_r", "foot_l"], "crouch_kick": ["foot_r", "foot_l"]}[a]
    best = None
    for o in cand:
        xs = [r["ossos"][o][0] for r in q]; ip = max(range(len(xs)), key=lambda i: xs[i]); av = xs[ip] - xs[0]
        if best and av <= best[1] + 0.08: continue
        best = (ip, av)
    return best[0]
from folha import carrega
GOL = [("jab", "hand_l"), ("cross", "hand_r"), ("kick_front", "foot_r"), ("kick_round", "foot_l"), ("crouch_kick", "foot_r")]
OSS_OLD = {"jab": "hand_l", "cross": "hand_r", "kick_front": "foot_r", "kick_round": "foot_r", "crouch_kick": "foot_l"}
tela = Image.new("RGBA", (480, 270), (24, 22, 34, 255)); dr = ImageDraw.Draw(tela)
for row, (jp, lab) in enumerate(((OLD, "17/12"), (NEW, "NOVO"))):
    d, img = carrega(jp); y0 = 135 * row
    dr.line([(0, y0 + 128), (480, y0 + 128)], fill=(60, 56, 80, 255)); dr.text((3, y0 + 2), lab, fill=(235, 205, 120, 255))
    for k, (a, o) in enumerate(GOL):
        i = pico(jp, a, OSS_OLD[a] if jp == OLD else o); r = d["animacoes"][a]["quadros"][i]
        x, y, w, h = r["rect"]; im = img(r["pagina"]).crop((x, y, x + w, y + h))
        tela.alpha_composite(im, (20 + k * 92 - r["origem"][0] + 20, y0 + 128 - r["origem"][1]))
        dr.text((8 + k * 92, y0 + 14), f"{a}[{i}]", fill=(150, 150, 170, 255))
tela.save("/root/anim3/ysolde/antes_depois_tela.png"); tela.resize((1440, 810), Image.NEAREST).save("/root/anim3/ysolde/antes_depois_tela_3x.png")
print("tela ok")
