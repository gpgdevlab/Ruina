"""Retratos das skins (24, 32, 64 e 96) a partir dos dados brutos do retrato normal: nada é renderizado de novo, só as rampas mudam.
O recorte sai da comparação com o retrato que já está no jogo, então o enquadramento é o mesmo. Se os dados forem de outra pose do mesmo lutador,
a troca é cor por cor em cima do retrato pronto (cada cor do desenho pertence a uma rampa só).
uso: python retrato_skins.py <id> <pasta de trabalho do retrato.py (a que tem r96, r64...)> <pasta dos retratos normais> <pasta de saida> [só conferir = 1]"""
import sys, os, glob, importlib
import numpy as np
from PIL import Image
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(A, "..", "..", "pipeline"), os.path.join(A, "..", "..", "modelagem"), os.path.join(A, "..", "hexagor")]
import pixelB_style as ST
def roupas(cid):
    """{skin: materiais com as rampas dela}; a do Hexagor é pintada por fora do VISUAIS"""
    m = importlib.import_module("pxchar_" + cid)
    if cid != "hexagor": R = {v: m.visual(v) for v in ("normal", *m.VISUAIS)}
    else: f = importlib.import_module("furtivo"); R = {"normal": [dict(c) for c in m.CATS], "furtivo": [dict(c, pal=f._r(f.CORES[c["nome"]]), line=tuple(int(v * .42) for v in f._r(f.CORES[c["nome"]])[0])) for c in m.CATS]}
    for cats in R.values():
        for c in cats: c["pal_a"] = np.array(c["pal"], np.float32); c["line_a"] = np.array(c["line"], np.float32); c["nb"] = len(c["pal"])
    return R
def recorte(im, ref):
    """onde o retrato foi cortado no render: (x0, y0, pixels diferentes)"""
    n = len(ref); P = np.pad(im, ((n, n), (n, n), (0, 0))); P[P[..., 3] == 0] = 0; ref = np.where(ref[..., 3:] > 0, ref, 0); ys, xs = np.nonzero(ref[..., 3]); k = np.random.default_rng(1).choice(len(ys), min(90, len(ys)), replace=False)
    h, w = P.shape[0] - n, P.shape[1] - n; V = np.zeros((h, w), int)
    for y, x in zip(ys[k], xs[k]): V += (P[y:y + h, x:x + w] == ref[y, x]).all(2)
    y0, x0 = np.unravel_index(V.argmax(), V.shape); return x0 - n, y0 - n, int((P[y0:y0 + n, x0:x0 + n] != ref).any(2).sum())
def cor_por_cor(ref, a, b, M):
    """aprende em (a, b) para que cor vai cada cor e aplica no retrato pronto; cor que não apareceu segue a mais parecida"""
    q = a[..., 3] > 0; M.update(zip(map(tuple, a[q][:, :3].tolist()), map(tuple, b[q][:, :3].tolist()))); K = np.array(list(M)); o = ref.copy()
    for y, x in zip(*np.nonzero(ref[..., 3])):
        c = tuple(ref[y, x, :3].tolist()); k = c if c in M else tuple(K[((K - c) ** 2).sum(1).argmin()].tolist()); o[y, x, :3] = np.clip(np.array(M[k]) + np.array(c) - k, 0, 255)
    return o
def main():
    cid, tmp, jogo, sai = sys.argv[1:5]; so = len(sys.argv) > 5; R = roupas(cid); r = []; mapas = {v: {} for v in R}
    for n in (96, 64, 32, 24):
        ref = np.array(Image.open(f"{jogo}/{cid}_{n}.png").convert("RGBA")); melhor = None
        for z in ((.09,) if cid == "hexagor" else (.030, .055)):      # a linha interna depende da escala do render: fica a que bate
            ST.ZLINE = z; d = ST.load_raw(glob.glob(f"{tmp}/r{n}/raw/*.npz")[0]); rot = ST.rotula(d, {"id": cid, "cats": R["normal"]}); im = ST.finalize(*rot, d, {"id": cid, "cats": R["normal"]}); c = recorte(im, ref)
            if melhor is None or c[2] < melhor[0][2]: melhor = (c, z, d, rot, im)
        (x0, y0, dif), ST.ZLINE, d, rot, nor = melhor; r.append(dif)
        if so: continue
        for v in list(R)[1:]:
            im = ST.finalize(*rot, d, {"id": cid, "cats": R[v]})
            if dif > .03 * n * n: o = Image.fromarray(cor_por_cor(ref, nor, im, mapas[v]), "RGBA")
            else: o = Image.new("RGBA", (n, n)); o.paste(Image.fromarray(im, "RGBA").crop((x0, y0, x0 + n, y0 + n)), (0, 0))
            o.save(f"{sai}/{cid}_{v}_{n}.png")
    print(cid, "RETRATOS DE", ", ".join(list(R)[1:]), "| pixels diferentes do normal (96, 64, 32, 24):", *r)
if __name__ == "__main__": main()
