"""O que o Peregrino tem de rígido e não cabe entre ele e o chão: caído, o chapéu tomba no rosto e a ponta do cachecol deita ao lado da cabeça.
Acrescenta os ossos "chapeu" e "cauda" às poses, com o giro deles na queda, no levantar e no rolar.
uso: python peregrino_tomba.py <modelo.blend> <poses.npz> <saida.npz>"""
import bpy, sys, math
import numpy as np
from mathutils import Matrix
ent, pz, sai = sys.argv[1:4]; bpy.ops.wm.open_mainfile(filepath=ent); BS = next(o for o in bpy.data.objects if o.type == "ARMATURE").data.bones; Z = dict(np.load(pz)); OS = [str(b) for b in Z["ossos"]]
FALTA = [b for b in ("chapeu", "cauda") if b not in OS]; Z["ossos"] = np.array(OS + FALTA); OS += FALTA
for k in [k for k in Z if k.endswith("|L")]: Z[k] = np.concatenate([Z[k], np.tile(np.eye(4), (len(Z[k]), len(FALTA), 1, 1))], 1) if FALTA else Z[k]
def D(b, w):
    """caído pela metade (w = .5), caído de todo (1)"""
    R0 = np.array(BS[b].matrix_local); p = R0[:3, 3]
    if b == "chapeu": M = np.array(Matrix.Rotation(math.radians(74 * w), 4, "X")); q = p + np.array([0, -.120, -.085]) * w
    else: M = np.array(Matrix.Rotation(math.radians(-34 * w), 4, "Y") @ Matrix.Rotation(math.radians(66 * w), 4, "X")); q = p + np.array([-.02, 0, 0]) * w
    M[:3, 3] = q - M[:3, :3] @ p; return np.linalg.inv(R0) @ M @ R0
PESO = {"knockdown": {"chapeu": ((4, 0), (8, 1)), "cauda": ((2, 0), (6, 1))}, "getup": {"chapeu": ((0, 1), (3, 0)), "cauda": ((0, 1), (4, 0))}, "rola": {"chapeu": ((0, 1), (4, .55), (7, 0)), "cauda": ((0, 1), (4, 1), (7, 0))}}
for a, d in PESO.items():
    for b, c in d.items():
        for i in range(len(Z[a + "|L"])): Z[a + "|L"][i, OS.index(b)] = D(b, float(np.interp(i, *zip(*c))))
np.savez_compressed(sai, **Z); print("TOMBA OK")
