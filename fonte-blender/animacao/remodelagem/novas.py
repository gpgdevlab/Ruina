"""Animações novas que saem das poses que o lutador já tem.
  crouch_hit           quem apanha agachado: as pernas ficam como estão e o tronco, a cabeça e os braços levam o mesmo tranco do hit_high
  dash_fwd, dash_back  só para quem não tem: a corrida de outro lutador, aplicada como diferença em cima da guarda deste
uso: python novas.py <modelo.blend> <poses.npz> <saida.npz> [corre=<poses.npz de quem empresta a corrida>]
     [braco=l:0.2]   para quem guarda a mão colada no rosto: quanto do tranco passa para o braço de cada lado (Vessra), ou "direto": o braço faz o mesmo que no hit_high (Thallow)
Rodar depois do juntas.py. Se a arma encostar no chão, rodar pano.py (seco) e assenta.py só para as ações novas."""
import bpy, sys
import numpy as np
ent, pz, sai = sys.argv[1:4]; EXT = dict(a.split("=", 1) for a in sys.argv[4:]); bpy.ops.wm.open_mainfile(filepath=ent); BS = next(o for o in bpy.data.objects if o.type == "ARMATURE").data.bones
Z = dict(np.load(pz)); OS = [str(b) for b in Z["ossos"]]; inv = np.linalg.inv
def alto(b):
    """osso da cintura para cima (os dedos seguem a mão)"""
    b = BS.get(b)
    while b:
        if b.name == "spine_01": return True
        b = b.parent
    return False
def soma(base, de, para, quais, forca=1.):
    """pose base + a diferença de "de" para "para", só nos ossos escolhidos (cada giro no eixo do próprio osso)"""
    L = np.repeat(base[None], len(para), 0)
    for i, b in enumerate(OS):
        if b in BS and quais(b): L[:, i] = base[i] @ mistura(inv(de[i]) @ para[:, i], forca)
    return L
def mistura(M, f):
    if f == 1: return M
    R = M[:, :3, :3]; e = np.stack([R[:, 2, 1] - R[:, 1, 2], R[:, 0, 2] - R[:, 2, 0], R[:, 1, 0] - R[:, 0, 1]], 1); n = np.linalg.norm(e, axis=1); g = np.arctan2(n, np.trace(R, axis1=1, axis2=2) - 1) * f; e = np.where(n[:, None] > 1e-7, e / np.maximum(n, 1e-9)[:, None], [0, 0, 1.])
    K = np.zeros((len(M), 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -e[:, 2], e[:, 1], e[:, 2], -e[:, 0], -e[:, 1], e[:, 0]
    S = M.copy(); S[:, :3, :3] = np.eye(3) + np.sin(g)[:, None, None] * K + (1 - np.cos(g))[:, None, None] * (K @ K); S[:, :3, 3] *= f; return S
BR = dict(x.split(":") for x in EXT["braco"].split(",")) if "braco" in EXT else {}; do_braco = lambda b, s: b.rsplit("_", 1)[0] in ("upperarm", "lowerarm", "hand") and b[-1] == s
Z["crouch_hit|L"] = soma(Z["crouch|L"][0], Z["idle|L"][0], Z["hit_high|L"], alto); Z["crouch_hit|T"] = np.repeat(Z["crouch|T"][:1], len(Z["hit_high|L"]), 0)
for s, f in BR.items():      # agachado, a mão da guarda fica rente ao rosto: com o tranco inteiro ela subia para cima da cabeça, como uma orelha
    n = len(Z["hit_high|L"]); w = np.interp(np.arange(n) / (n - 1), [0, .17, .34, .55, 1], [0, .85, 1, 1, 0]); X = Z["crouch_hit|L"] if f == "direto" else soma(Z["crouch|L"][0], Z["idle|L"][0], Z["hit_high|L"], alto, float(f))
    for i in [i for i, b in enumerate(OS) if do_braco(b, s)]:
        for q in range(n): Z["crouch_hit|L"][q, i] = Z["crouch|L"][0][i] @ mistura(inv(Z["crouch|L"][0][i])[None] @ Z["hit_high|L"][q:q + 1, i], w[q])[0] if f == "direto" else X[q, i]
if "corre" in EXT:
    C = np.load(EXT["corre"]); assert [str(b) for b in C["ossos"]] == OS or not print("ossos diferentes: uso só os que os dois têm"); jx = {str(b): i for i, b in enumerate(C["ossos"])}; ord_ = [jx.get(b, -1) for b in OS]
    for a in ("dash_fwd", "dash_back"):
        P = np.stack([C[a + "|L"][:, j] if j >= 0 else np.repeat(np.eye(4)[None], len(C[a + "|L"]), 0) for j in ord_], 1); I = np.stack([C["idle|L"][0][j] if j >= 0 else np.eye(4) for j in ord_])
        Z[a + "|L"] = soma(Z["idle|L"][0], I, P, lambda b: True); Z[a + "|T"] = Z["idle|T"][:1] + C[a + "|T"] - C["idle|T"][:1]
np.savez_compressed(sai, **Z); print("NOVAS OK", [a for a in ("crouch_hit", "dash_fwd", "dash_back") if a + "|L" in Z])
