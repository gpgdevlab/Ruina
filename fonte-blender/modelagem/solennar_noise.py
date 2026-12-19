"""Ruído 3D vetorizado (numpy) — cópia para o Solennar."""
import numpy as np
M32 = np.int64(0xFFFFFFFF)

def _h(ix, iy, iz, seed):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761 + 1013904223)
    h = h & M32
    h = (h ^ (h >> 13)) * 1274126177 & M32
    h = (h ^ (h >> 16)) * 2246822519 & M32
    h = h ^ (h >> 15)
    return (h & M32).astype(np.float64) / 4294967296.0

def hash1(k, seed=0):
    k = np.asarray(k, dtype=np.int64)
    return _h(k, k * 7 + 3, k * 13 + 5, seed)

def vnoise(P, seed=0):
    """value noise suave em [0,1]; P (N,3)"""
    P = np.asarray(P, dtype=np.float64)
    i = np.floor(P).astype(np.int64); f = P - i
    u = f * f * f * (f * (f * 6 - 15) + 10)
    ix, iy, iz = i[:, 0], i[:, 1], i[:, 2]
    ux, uy, uz = u[:, 0], u[:, 1], u[:, 2]
    def c(dx, dy, dz): return _h(ix + dx, iy + dy, iz + dz, seed)
    x00 = c(0, 0, 0) * (1 - ux) + c(1, 0, 0) * ux
    x10 = c(0, 1, 0) * (1 - ux) + c(1, 1, 0) * ux
    x01 = c(0, 0, 1) * (1 - ux) + c(1, 0, 1) * ux
    x11 = c(0, 1, 1) * (1 - ux) + c(1, 1, 1) * ux
    y0 = x00 * (1 - uy) + x10 * uy
    y1 = x01 * (1 - uy) + x11 * uy
    return y0 * (1 - uz) + y1 * uz

def fbm(P, freq, octaves=4, seed=0, gain=0.5):
    P = np.asarray(P, dtype=np.float64)
    a, s, tot = 1.0, 0.0, 0.0
    for o in range(octaves):
        s = s + a * vnoise(P * freq * (2.0 ** o) + o * 17.31, seed + o * 101)
        tot += a; a *= gain
    return s / tot

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)
