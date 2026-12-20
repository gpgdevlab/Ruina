"""Rampas de pixel de limiar (gerado por cores.py)."""
import numpy as np
CATS = [
    {'nome': 'ouro', 'pal': [(96, 48, 16), (162, 94, 26), (216, 152, 44), (246, 204, 92), (255, 242, 178)], 'thr': [0.14, 0.4, 0.68, 0.92], 'kd': 0.75, 'ka': 0.25, 'ks': 0.5, 'sp': 24, 'crev': 0.0, 'line': (36, 18, 6), 'voto': 1.4},
    {'nome': 'obsidiana', 'pal': [(10, 12, 28), (22, 26, 52), (40, 50, 88), (76, 96, 144), (150, 186, 224)], 'thr': [0.14, 0.4, 0.68, 0.92], 'kd': 0.75, 'ka': 0.25, 'ks': 0.5, 'sp': 24, 'crev': 0.0, 'line': (3, 4, 10), 'voto': 1.4},
    {'nome': 'salto', 'pal': [(236, 150, 34), (255, 214, 92), (255, 250, 214)], 'glow': True, 'thr': [0.05, 0.12], 'line': (66, 42, 9), 'voto': 6.0}
]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass
