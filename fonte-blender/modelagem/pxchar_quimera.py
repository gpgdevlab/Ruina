"""Rampas de pixel da QUIMERA (uma por fera, para as cinco partes se separarem de longe)."""
import numpy as np
def _r(h): return [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in h.split()]
def _m(nome, h, ks=0.35):
    p = _r(h); return {'nome': nome, 'pal': p, 'thr': [0.14, 0.40, 0.68, 0.92], 'kd': 0.75, 'ka': 0.25, 'ks': ks, 'sp': 14, 'crev': 0.0, 'line': tuple(int(c * 0.34) for c in p[0])}
def _l(nome, h, voto=4.0):
    p = _r(h); return {'nome': nome, 'pal': p, 'glow': True, 'thr': [0.05, 0.12], 'line': tuple(int(c * 0.3) for c in p[0]), 'voto': voto}
CATS = [
    _l('energia', "8a48f0 c890ff eed8ff", 3.0), _l('cristal', "4c1ab0 8438f0 b878ff"), _l('ambar', "b85010 f09020 ffd048"), _l('jade', "14804c 34d080 80ffb8"), _l('ciano', "147098 2cb8e0 78f0ff"),
    _l('magenta', "8c1470 e434b4 ff84dc"), _m('noite', "0a0912 16152a 26263e 43455f 8a8eb0", 0.6),
    _m('marfim', "4a4260 8a8096 c4baba ece4d2 fffcf0"), _m('ouro', "5c2c1c a05a20 dc9430 f8cc60 fff4b8", 0.6), _m('aco', "100e1c 1e1c30 34344c 52566e 868ea4", 0.5), _m('prata', "2c3048 50586e 848ea4 bcc6d2 f0f6fa", 0.6),
    _m('vermelho', "420c24 86142a c42c2c ee5c3a ffa878"), _m('gelo', "122448 1e4874 2f7aa4 62b4cc baecf0"), _m('ocre', "4c2414 8c4a18 cc8024 f0b440 ffe898"), _m('verde', "0c2a2c 145040 248050 58b45c b8e488"),
]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass
