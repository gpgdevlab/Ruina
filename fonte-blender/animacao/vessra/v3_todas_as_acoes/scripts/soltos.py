"""conta pedaços soltos (>=8px) num json+atlas qualquer (mesma regra do pedacos.py). uso: soltos.py <pasta_com_vessra.json>"""
import json, sys, numpy as np
from PIL import Image
exec(open('/root/auditoria/pedacos.py').read().split("ids=")[0])
D = sys.argv[1]; d = json.load(open(D + '/vessra.json')); pg = {}; tot = []
for a, v in d['animacoes'].items():
    for k, r in enumerate(v['quadros']):
        p = r['pagina']
        if p not in pg: pg[p] = np.asarray(Image.open(f'{D}/vessra_{p}.png').convert('RGBA'))
        x, y, w, h = r['rect']; lab, n = label(pg[p][y:y + h, x:x + w, 3] > 0)
        if n <= 1: continue
        s = np.sort(np.bincount(lab.ravel())[1:])[::-1]; sol = [int(z) for z in s[1:] if z >= 8]
        if sol: tot.append((a, k, sol))
print(len(tot), tot)
