"""Voronoi 3D simples (numpy) para o Solennar: F1, F2, id da célula."""
import numpy as np
from solennar_noise import hash1


def voronoi_simple(P, cell, seed):
    Q = np.asarray(P, np.float64) / cell
    base = np.floor(Q).astype(np.int64)
    f1 = np.full(len(Q), 9.0); f2 = np.full(len(Q), 9.0); i1 = np.zeros(len(Q), np.int64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = base + np.array([dx, dy, dz])
                key = (c[:, 0] * 73856093) ^ (c[:, 1] * 19349663) ^ (c[:, 2] * 83492791)
                j = np.stack([hash1(key, seed), hash1(key, seed + 1), hash1(key, seed + 2)], 1)
                d = np.linalg.norm(c + 0.1 + 0.8 * j - Q, axis=1)
                m1 = d < f1
                f2 = np.where(m1, f1, np.minimum(f2, d)); i1 = np.where(m1, key, i1); f1 = np.where(m1, d, f1)
    return f1 * cell, f2 * cell, i1
