"""Rampas de pixel de tisne (gerado por cores.py)."""
import numpy as np
CATS = [
    {'nome': 'mancha', 'pal': [(12, 8, 24), (22, 16, 42), (40, 30, 72), (72, 56, 118)], 'thr': [0.18, 0.48, 0.8], 'kd': 0.78, 'ka': 0.22, 'ks': 0.0, 'sp': 1, 'crev': 0.0, 'line': (255, 178, 44)},
    {'nome': 'bruma', 'pal': [(30, 20, 56), (56, 38, 98), (92, 66, 146), (138, 106, 190)], 'thr': [0.18, 0.48, 0.8], 'kd': 0.78, 'ka': 0.22, 'ks': 0.0, 'sp': 1, 'crev': 0.0, 'line': (255, 178, 44)},
    {'nome': 'sol', 'pal': [(236, 124, 14), (255, 190, 46), (255, 244, 176)], 'glow': True, 'thr': [0.05, 0.12], 'line': (66, 34, 3), 'voto': 6.0}
]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass
