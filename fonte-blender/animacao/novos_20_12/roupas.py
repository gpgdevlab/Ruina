"""Visuais extras por troca de paleta: cada tom da rampa de um material vira o tom da rampa nova. Silhueta e layout iguais.
uso: python roupas.py <id> [pasta_do_jogo]"""
import sys, os, json, importlib
N = r"C:\home\claude\v4\novos"; sys.path[:0] = [r"C:\home\claude\pylib", os.path.join(N, "modelagem")]
import numpy as np
from PIL import Image
cid = sys.argv[1]; J = os.path.join(N, sys.argv[2] if len(sys.argv) > 2 else "jogo"); D = os.path.join(J, "assets", cid, "pixel")
LIGA = [(86, 94, 120), (146, 156, 180), (204, 212, 226), (236, 242, 248), (255, 255, 255)]      # cerâmica branca
GRAF = [(18, 20, 30), (34, 38, 54), (58, 64, 86), (96, 104, 130), (150, 160, 186)]              # grafite
CROMO = [(40, 48, 70), (84, 98, 128), (140, 158, 188), (202, 216, 234), (252, 254, 255)]
def r(*c): return list(c)
def neon(a, b, c): return [a, b, c]
R = {
 "varko": {
  "futurista": ("FUTURISTA", dict(lona=LIGA, malha=GRAF, calca=GRAF, ferrugem=CROMO, borracha=GRAF, pano=r((120, 30, 0), (196, 64, 8), (255, 112, 24), (255, 176, 90)), osso=CROMO, brasa=neon((255, 90, 10), (255, 160, 50), (255, 236, 180)))),
  "propria": ("FERRO-VELHO", dict(lona=r((58, 30, 16), (100, 54, 24), (150, 88, 36), (200, 132, 58), (236, 184, 104)), malha=r((30, 22, 20), (50, 38, 34), (78, 60, 52), (112, 90, 76)), calca=r((30, 40, 58), (48, 64, 90), (76, 98, 128), (118, 144, 172)), pano=r((14, 60, 60), (24, 100, 94), (44, 150, 134), (96, 204, 178)), ferrugem=r((28, 44, 44), (46, 78, 74), (78, 122, 110), (130, 176, 152)), brasa=neon((30, 170, 90), (110, 240, 120), (226, 255, 200))))},
 "tisne": {
  "futurista": ("FUTURISTA", dict(mancha=r((14, 18, 34), (28, 36, 64), (52, 68, 110), (96, 122, 176)), bruma=r((30, 60, 110), (48, 100, 160), (86, 156, 210), (150, 214, 244)), sol=neon((20, 150, 230), (90, 220, 255), (230, 252, 255)), _linha=(40, 190, 255))),
  "propria": ("LUA NEGRA", dict(mancha=r((24, 8, 18), (46, 14, 32), (78, 26, 50), (124, 46, 78)), bruma=r((60, 14, 34), (104, 26, 52), (158, 48, 78), (210, 92, 120)), sol=neon((190, 200, 226), (226, 234, 250), (255, 255, 255)), _linha=(206, 216, 240)))},
 "roma": {
  "futurista": ("FUTURISTA", dict(bronze=LIGA, ferro=GRAF, crista=r((110, 10, 70), (184, 24, 110), (246, 62, 156), (255, 150, 206)), couro=GRAF, malha=GRAF, nucleo=neon((220, 30, 130), (255, 110, 190), (255, 226, 244)))),
  "propria": ("LEGIÃO BRANCA", dict(bronze=r((96, 92, 112), (150, 146, 166), (204, 200, 214), (238, 236, 244), (255, 255, 255)), ferro=r((84, 56, 18), (140, 96, 28), (200, 146, 46), (240, 198, 92), (255, 240, 180)), crista=r((20, 30, 96), (34, 54, 158), (62, 98, 218), (130, 170, 250)), couro=r((24, 32, 74), (40, 52, 112), (66, 84, 158), (106, 128, 200)), nucleo=neon((230, 150, 20), (255, 214, 80), (255, 250, 210))))},
 "limiar": {
  "futurista": ("FUTURISTA", dict(ouro=LIGA, obsidiana=GRAF, salto=neon((236, 120, 10), (255, 190, 60), (255, 246, 200)))),
  "propria": ("PORTA DE JADE", dict(ouro=r((10, 58, 50), (18, 100, 80), (44, 154, 116), (110, 208, 160), (206, 250, 218)), obsidiana=r((44, 24, 10), (84, 48, 16), (140, 88, 28), (200, 142, 56), (246, 208, 120))))},
 "vaelor": {
  "futurista": ("FUTURISTA", dict(basalto=GRAF, crosta=LIGA, lava=neon((20, 120, 230), (60, 190, 255), (220, 248, 255)), energia=neon((60, 180, 255), (150, 226, 255), (240, 252, 255)))),
  "propria": ("ENXOFRE", dict(basalto=r((40, 18, 12), (76, 38, 20), (122, 68, 30), (172, 110, 50)), crosta=r((84, 48, 20), (138, 88, 32), (194, 138, 54), (240, 198, 104)), lava=neon((40, 130, 20), (110, 210, 40), (214, 255, 120)), energia=neon((90, 200, 30), (176, 246, 80), (244, 255, 206))))},
 "nyra": {
  "futurista": ("FUTURISTA", dict(malha=GRAF, casaca=LIGA, cobre=CROMO, couro=GRAF, raio=neon((230, 60, 20), (255, 140, 60), (255, 236, 200)))),
  "propria": ("TEMPESTADE", dict(malha=r((40, 16, 58), (68, 30, 92), (104, 54, 134), (152, 96, 180)), casaca=r((110, 74, 20), (168, 120, 36), (222, 172, 66), (250, 220, 130)), cobre=CROMO, couro=r((24, 18, 40), (44, 34, 66), (72, 58, 98), (110, 94, 138)), raio=neon((170, 60, 220), (226, 130, 255), (252, 226, 255))))},
 "sael": {
  "futurista": ("FUTURISTA", dict(la=LIGA, agua=GRAF, latao=CROMO, couro=GRAF, cristal=neon((20, 110, 230), (80, 180, 255), (226, 246, 255)))),
  "propria": ("CREPUSCULO", dict(la=r((92, 54, 78), (144, 88, 112), (198, 136, 150), (240, 192, 190)), agua=r((58, 24, 74), (94, 42, 112), (138, 72, 156), (190, 124, 202)), couro=r((40, 24, 44), (66, 42, 68), (100, 68, 98), (144, 106, 138)), cristal=neon((230, 110, 30), (255, 180, 80), (255, 244, 206))))},
 "thor": {
  "futurista": ("FUTURISTA", dict(manto=GRAF, la=LIGA, tunica=GRAF, escama=LIGA, couro=GRAF, bronze=r((120, 30, 0), (196, 64, 8), (255, 112, 24), (255, 176, 90), (255, 226, 170)), ferro=CROMO, calca=GRAF, raio=neon((255, 90, 10), (255, 160, 50), (255, 236, 180)))),
  "propria": ("INVERNO LONGO", dict(cabelo=r((96, 96, 116), (148, 150, 168), (204, 208, 220), (246, 248, 252)), manto=r((10, 34, 30), (20, 58, 48), (38, 90, 70), (78, 132, 100)), la=r((44, 38, 44), (72, 64, 70), (108, 98, 102), (152, 142, 142)), tunica=r((36, 28, 28), (60, 48, 46), (92, 76, 70), (132, 114, 104)), bronze=r((74, 84, 104), (118, 130, 152), (168, 180, 198), (214, 222, 234), (250, 252, 255)), raio=neon((60, 190, 170), (130, 246, 220), (232, 255, 250))))},
 "cassio": {
  "futurista": ("FUTURISTA", dict(sobretudo=LIGA, gola=GRAF, vinho=GRAF, gravata=neon((20, 110, 230), (80, 180, 255), (226, 246, 255)), calca=GRAF, couro=GRAF, sapato=CROMO, latao=CROMO, neon=neon((20, 110, 230), (80, 180, 255), (226, 246, 255)))),
  "propria": ("CASO NOTURNO", dict(sobretudo=r((26, 22, 48), (46, 40, 78), (76, 68, 118), (120, 110, 166)), gola=r((12, 10, 26), (24, 20, 44), (42, 36, 70), (72, 64, 106)), vinho=r((84, 56, 18), (140, 96, 28), (200, 146, 46), (240, 198, 92)), gravata=r((70, 14, 30), (120, 24, 44), (176, 44, 62), (220, 92, 98)), calca=r((38, 34, 40), (62, 56, 64), (94, 86, 96), (136, 126, 134)), neon=neon((230, 130, 20), (255, 190, 70), (255, 244, 206))))},
 "kessa": {
  "futurista": ("FUTURISTA", dict(aco=LIGA, ferro=GRAF, cobre=CROMO, capa=GRAF, tunica=GRAF, calca=GRAF, couro=GRAF, runa=neon((210, 30, 120), (255, 90, 180), (255, 220, 240)))),
  "propria": ("AMBAR E MUSGO", dict(aco=r((36, 48, 30), (60, 78, 46), (96, 118, 68), (146, 166, 104), (206, 218, 160)), capa=r((70, 24, 20), (112, 38, 28), (160, 60, 40), (206, 104, 70)), cobre=r((74, 66, 50), (118, 106, 80), (166, 152, 118), (212, 200, 164), (246, 240, 214)), calca=r((40, 34, 28), (66, 56, 46), (98, 84, 68), (140, 122, 100)), runa=neon((200, 110, 10), (255, 176, 50), (255, 244, 190))))},
}
cats = importlib.import_module("pxchar_" + cid).CATS
cats = {c["nome"]: c for c in cats}
def reamostra(p, n): return [tuple(p[round(i * (len(p) - 1) / (n - 1))]) for i in range(n)]
paginas = sorted(f for f in os.listdir(D) if f.startswith(cid + "_") and f.endswith(".png") and f[len(cid) + 1:-4].isdigit())
for sid, (nome, mapa) in R[cid].items():
    de, para = [], []
    for nc, c in cats.items():
        novo = mapa.get(nc); pal = [tuple(x) for x in c["pal"]]
        q = reamostra(novo, len(pal)) if novo else pal
        ln = mapa.get("_linha") or (tuple(int(v * .38) for v in q[0]) if novo else tuple(c["line"]))
        de += pal + [tuple(c["line"])]; para += q + [ln]
    de = np.array(de, float); para = np.array(para, float)
    dst = os.path.join(D, "skins", sid); os.makedirs(dst, exist_ok=True); longe = tot = 0
    for f in paginas + [x for x in ("lamina.png",) if os.path.exists(os.path.join(D, x))] + ["sem/" + x for x in paginas if os.path.exists(os.path.join(D, "sem", x))] + [x for x in ("extra/martelo_0.png",) if os.path.exists(os.path.join(D, x))]:
        a = np.array(Image.open(os.path.join(D, f)).convert("RGBA")); m = a[..., 3] > 0
        u, inv, cnt = np.unique(a[m][:, :3], axis=0, return_inverse=True, return_counts=True)
        d = ((u[:, None].astype(float) - de[None]) ** 2).sum(-1); i = d.argmin(1); e = np.sqrt(d.min(1))
        v = np.clip(para[i] + (u - de[i]) * .6, 0, 255).astype(np.uint8)          # o desvio do tom (luz de borda) continua
        longe += cnt[e > 40].sum(); tot += cnt.sum()
        a[m] = np.concatenate([v[inv.ravel()], a[m][:, 3:]], 1); os.makedirs(os.path.dirname(os.path.join(dst, f)), exist_ok=True); Image.fromarray(a, "RGBA").save(os.path.join(dst, f), optimize=True)
    json.dump({"id": sid, "nome": nome, "personagem": cid}, open(os.path.join(dst, "skin.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(cid, sid, len(paginas), "páginas; longe da paleta %.1f%%" % (100 * longe / tot))
