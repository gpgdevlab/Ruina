"""O brilho do fim da transformação: uma faixa de luz inclinada que varre a armadura pronta. Fica dentro da silhueta e não
toca no contorno. Usado aqui para a roupa normal e por furtivo.py para o MODO FURTIVO.
uso: python brilho.py <pasta frames>      (troca os quadros transforma_XX.png; rodar uma vez, logo depois do render)"""
import sys
import numpy as np
from PIL import Image
INI, FIM = 50, 58          # quadros em que a faixa entra e sai
def varre(im, i, cor=(255, 252, 238)):
    if not INI <= i <= FIM: return im
    a = im[..., 3] > 0; v = np.pad(a, 1); dentro = a & v[:-2, 1:-1] & v[2:, 1:-1] & v[1:-1, :-2] & v[1:-1, 2:]
    y, x = np.mgrid[:a.shape[0], :a.shape[1]]; d = x - y * .7; lim = d[a]; k = (i - INI + .5) / (FIM - INI + 1); c = lim.min() - 12 + (lim.max() - lim.min() + 24) * k; o = im.copy()
    for larg, forca in ((15, .30), (9, .62), (4, 1.0)):                       # três degraus de luz, sem degradê liso
        m = dentro & (abs(d - c) < larg); o[m, :3] = (im[m, :3] * (1 - forca) + np.array(cor) * forca).astype(np.uint8)
    m = dentro & (abs(d - c + 24) < 2); o[m, :3] = (im[m, :3] * .5 + np.array(cor) * .5).astype(np.uint8)      # um fio atrás da faixa
    return o
if __name__ == "__main__":
    for i in range(INI, FIM + 1): p = "%s/transforma_%02d.png" % (sys.argv[1], i); Image.fromarray(varre(np.array(Image.open(p).convert("RGBA")), i)).save(p)
    print("BRILHO", INI, FIM)
