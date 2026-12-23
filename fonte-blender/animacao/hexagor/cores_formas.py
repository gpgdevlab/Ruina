"""As cores das skins de hexagor_formas.py para quem roda fora do Blender (folhas, retratos e desenhos)."""
import os, sys, types
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(A, "..", "..", "pipeline"), os.path.join(A, "..", "..", "modelagem")]
try: import bpy
except ImportError:      # hexagor_formas só usa o Blender para modelar; para ler as cores, módulos vazios bastam
    for n in ("bpy", "bmesh", "mathutils"): sys.modules[n] = types.ModuleType(n)
    sys.modules["mathutils"].Vector = sys.modules["mathutils"].Matrix = None
import numpy as np, pixelB_style as ST
from hexagor_formas import FORMAS
def _r(h): return [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in h.split()]
def rampas(forma): return {n: _r(h) for n, h in FORMAS[forma].CORES.items()}
def cores(forma):
    """materiais do HEXAGOR prontos para pintar, com as rampas da forma no lugar das normais"""
    R = rampas(forma); C = [dict(c) for c in ST.config("hexagor")["cats"]]
    for c in C:
        if c["nome"] in R: p = c["pal"] = R[c["nome"]]; c["line"] = tuple(int(v * (.30 if c.get("glow") else .34)) for v in p[0])
        c["pal_a"] = np.array(c["pal"], np.float32); c["line_a"] = np.array(c["line"], np.float32); c["nb"] = len(c["pal"])
    return C
