"""Roupa exclusiva do HEXAGOR: MODO FURTIVO. Repinta os dados brutos do render (nada é renderizado de novo, então o
encaixe é igual ao da roupa normal) e monta as páginas no mesmo lugar do atlas normal.
Na abertura as feras chegam meio camufladas e se revelam ao se encaixar; na vitória ele some de novo. Na luta fica sempre visível:
roupa não pode dar vantagem.
uso: python furtivo.py <hexagor.json> <pasta de saída> <pasta raw> [mais pastas raw...]"""
import sys, os, json, glob
from concurrent.futures import ProcessPoolExecutor
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(AQUI, "..", "..", "pipeline"), os.path.join(AQUI, "..", "..", "modelagem")]
import numpy as np
from PIL import Image
import pixelB_style as ST
from brilho import varre
def _r(h): return [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in h.split()]
VERDE, LIMA, TURQ = "0c6a34 28d868 b8ffc8", "3c6c10 90d422 e6ff94", "0c6a58 28d8a8 b4ffe8"
CORES = {  # carvões com um fio de cor cada, para as cinco feras continuarem separadas
    "energia": VERDE, "cristal": VERDE, "magenta": VERDE, "rubi": VERDE, "jade": VERDE, "lava": LIMA, "ambar": LIMA, "faisca": LIMA, "ciano": TURQ, "neve": TURQ,
    "marfim": "15181d 272c33 3b424c 57606c 8b96a4", "ouro": "10150f 202a1c 32412b 4b5f41 7e9470", "prata": "1a1e24 2d343c 465059 68747f 9caab6", "aco": "0a0b10 14161d 21242e 343947 5c6478",
    "noite": "07080c 101219 1b1e29 2c3142 565e78", "abismo": "071016 0e1d27 172e3b 244757 487488", "mar": "071512 0e2622 173a34 25564d 4a8478", "ardosia": "0d1118 181f2b 262f40 3a465c 64738f",
    "basalto": "0b0a0b 161415 232021 363132 5e5656", "madeira": "120e0c 1f1915 2f2620 463a31 6e5f52", "bronze": "14110d 241f18 373025 514737 7c6f58", "ameixa": "100b14 1c1523 2a2034 3e314b 645374", "roxo": "100b14 1c1523 2a2034 3e314b 645374",
    "vermelho": "150c0e 26161a 392228 53343b 80565f", "gelo": "0d161c 192831 283d49 3c5766 688898", "ocre": "14110d 241f18 373025 514737 7c6f58", "verde": "0b1410 16251d 23382c 365341 5e8069",
}
LUZ = np.array(sum((_r(p) for p in (VERDE, LIMA, TURQ)), []), np.uint8)
def camufla(im, n):
    """n: 0 = visível, 1 = quase invisível. Some em pontilhado; o contorno esverdeia e as luzes ficam."""
    if n <= 0: return im
    a = im[..., 3] > 0; luz = (im[..., None, :3] == LUZ).all(-1).any(-1) & a
    v = np.pad(a, 1); borda = a & ~(v[:-2, 1:-1] & v[2:, 1:-1] & v[1:-1, :-2] & v[1:-1, 2:])
    H, W = a.shape; y, x = np.mgrid[:H, :W]; bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])[y % 4, x % 4] / 16.0
    o = im.copy(); o[a & ~luz & ~borda & (bayer < n)] = 0; o[borda & ~luz, :3] = (18, 84, 52); o[borda & ~luz & (bayer < n - .72)] = 0
    return o
def quanto(acao, i):
    if acao == "intro": return max(0.0, min(.92, .23 * (12 - i)))      # 12 = todas as peças no lugar
    if acao == "transforma": return .55 * (1 - max(0.0, min(1.0, (i - 24) / 22)))      # as feras aparecem meio camufladas e vão se revelando nos encaixes
    if acao == "victory": return min(.92, max(0.0, (i - 11) * .13))
    return 0.0
CFG = None
def pinta(args):
    global CFG
    if CFG is None:
        CFG = ST.config("hexagor")
        for c in CFG["cats"]: c["pal"] = _r(CORES[c["nome"]]); c["line"] = tuple(int(v * .42) for v in c["pal"][0]); c["pal_a"] = np.array(c["pal"], np.float32); c["line_a"] = np.array(c["line"], np.float32)
    return ST.stylize(ST.load_raw(args), CFG)
def main():
    fo = json.load(open(sys.argv[1])); dest = sys.argv[2]; PUNHO = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "..", "pun", "raw", "special_05.npz"); raws = {os.path.basename(p)[:-4]: p for d in sys.argv[3:] for p in glob.glob(d + "/*.npz")}
    nomes = [f"{a}_{i:02d}" for a, an in fo["animacoes"].items() for i in range(len(an["quadros"]))]
    with ProcessPoolExecutor(4) as ex: prontos = dict(zip(nomes, ex.map(pinta, [raws[n] for n in nomes], chunksize=8)))
    base = os.path.dirname(sys.argv[1]); os.makedirs(dest, exist_ok=True); pag = {}
    for acao, an in fo["animacoes"].items():
        for i, q in enumerate(an["quadros"]):
            n = q.get("pagina", 0); x, y, w, h = q["rect"]; normal = f"{base}/hexagor_{n}.png"
            if n not in pag: ref = np.array(Image.open(normal).convert("RGBA")); pag[n] = [np.zeros_like(ref), ref]
            im = prontos[f"{acao}_{i:02d}"]; ys, xs = np.nonzero(pag[n][1][y:y + h, x:x + w, 3]); yy, xx = np.nonzero(im[..., 3])
            dy, dx = yy.min() - ys.min(), xx.min() - xs.min(); im = varre(im, i, (200, 255, 214)) if acao == "transforma" else im; im = camufla(im, quanto(acao, i))[dy:dy + h, dx:dx + w]
            pag[n][0][y:y + im.shape[0], x:x + im.shape[1]] = im
    if os.path.exists(PUNHO): im = pinta(PUNHO); ys, xs = np.nonzero(im[..., 3]); Image.fromarray(im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]).save(dest + "/punho.png")
    for n, (im, ref) in pag.items():
        Image.fromarray(im).save(f"{dest}/hexagor_{n}.png", optimize=True); fora = int(((im[..., 3] > 0) & (ref[..., 3] == 0)).sum()); print("FURTIVO página", n, im.shape[:2], "pixels fora do desenho normal:", fora)
if __name__ == "__main__": main()
