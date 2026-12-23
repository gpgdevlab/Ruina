"""Punho gigante do LIMIAR (Golpe Distante): o braço esticado do "special" (quadro 7) do modelo pronto, renderizado grande pela mesma linha de
pixel e recortado do cotovelo para a frente. Sai deitado (punho.png) e de pé (punho_baixo.png), uma cópia por roupa.
uso: python punho_limiar.py <tudo.blend> <pasta de trabalho> <pasta pixel de saída>"""
import sys, os, json
import numpy as np
from PIL import Image
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(A, "..", "..", "pipeline"), os.path.join(A, "..", "..", "modelagem")]
blend, tr, sai = map(os.path.abspath, sys.argv[1:4]); PXM = 340
import pixel_render as R, pixelB_style as ST, pxchar_limiar as PX
import bpy
R.PXM = PXM; cena = R.setup_scene
def maior(opt, meshes):      # punho de estátua: a mão um pouco maior que a do corpo
    for a in bpy.data.objects:
        if a.type == "ARMATURE":
            for ac in bpy.data.actions:      # a escala da mão mora na animação
                for ly in getattr(ac, "layers", []):
                    for st in ly.strips:
                        for cb in st.channelbags:
                            for f in cb.fcurves:
                                if f.data_path == 'pose.bones["hand_l"].scale':
                                    for k in f.keyframe_points: k.co[1] *= 1.12
                                    f.update()
    return cena(opt, meshes)
R.setup_scene = maior; sys.argv = ["x", "--", "--id", "limiar", "--blend", blend, "--out", tr, "--actions", "special", "--only", "special:7", "--nopack", "1", "--threads", "4"]; R.main()
q = [x for x in json.load(open(tr + "/meta/special.json"))["quadros"] if x["i"] == 7][0]; p = lambda o: (q["origem"][0] + q["ossos"][o][0] * PXM, q["origem"][1] - q["ossos"][o][1] * PXM); e, m = p("lowerarm_l"), p("hand_l"); d = ST.load_raw(tr + "/raw/special_07.npz")
def ligado(a):
    """só o pedaço ligado ao braço (tira coxa e peito que entrem na faixa)"""
    v = np.zeros(a.shape, bool); v[:, a.shape[1] // 2] = a[:, a.shape[1] // 2]
    while True:
        n = v.copy(); n[1:] |= v[:-1]; n[:-1] |= v[1:]; n[:, 1:] |= v[:, :-1]; n[:, :-1] |= v[:, 1:]; n &= a
        if (n == v).all(): return v
        v = n
cx = None
for nome in ("normal", *PX.VISUAIS):
    cats = PX.visual(nome)
    for c in cats: c["pal_a"] = np.array(c["pal"], np.float32); c["line_a"] = np.array(c["line"], np.float32); c["nb"] = len(c["pal"])
    cfg = {"id": "limiar", "cats": cats}; im = ST.finalize(*ST.rotula(d, cfg), d, cfg); cy = (e[1] + m[1]) / 2; c = im[max(0, int(cy - 58)):int(cy + 58), int(e[0] + (m[0] - e[0]) * .12):].copy(); c[~ligado(c[..., 3] > 0)] = 0
    if cx is None: ys, xs = np.where(c[..., 3] > 0); cx = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    c = Image.fromarray(c[cx], "RGBA"); o = os.path.join(sai, *(["skins", nome] if nome != "normal" else [])); os.makedirs(o, exist_ok=True); c.save(o + "/punho.png"); c.transpose(Image.ROTATE_270).save(o + "/punho_baixo.png"); print("PUNHO", nome, c.size)
