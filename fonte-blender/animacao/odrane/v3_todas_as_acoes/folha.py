"""folha: para cada ação, 17/12 em cima e o novo embaixo (escala esc). uso: folha.py <dir_novo_com_json> <saida> esc acao,..."""
import sys, json
sys.path.insert(0, "/root/auditoria")
from PIL import Image
import importlib.util, os
def tira(jsonp, acao, esc):
    d = json.load(open(jsonp)); base = os.path.dirname(jsonp); q = d['animacoes'][acao]['quadros']; pags = {}
    ox = max(r['origem'][0] for r in q); W2 = max(r['rect'][2] - r['origem'][0] for r in q) + ox
    oy = max(r['origem'][1] for r in q); H = max(r['rect'][3] - r['origem'][1] for r in q) + oy
    out = Image.new('RGBA', (W2 * len(q), H + 4), (28, 28, 40, 255))
    for k, r in enumerate(q):
        p = r['pagina']
        if p not in pags: pags[p] = Image.open(f"{base}/odrane_{p}.png").convert('RGBA')
        x, y, w, h = r['rect']; im = pags[p].crop((x, y, x + w, y + h))
        out.alpha_composite(im, (k * W2 + ox - r['origem'][0], oy - r['origem'][1] + 2))
    return out.resize((out.width * esc, out.height * esc), Image.NEAREST)
if __name__ == "__main__":
    novo, dst, esc, acts = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4].split(",")
    old = "/mnt/project-files/ruina-arcana/assets/odrane/pixel/odrane.json"
    rows = []
    for a in acts:
        rows += [tira(old, a, esc), tira(novo, a, esc)]
    W = max(r.width for r in rows); H = sum(r.height + 6 for r in rows)
    o = Image.new('RGBA', (W, H), (10, 10, 14, 255)); y = 0
    for r in rows: o.paste(r, (0, y)); y += r.height + 6
    o.save(dst); print(dst, o.size)
