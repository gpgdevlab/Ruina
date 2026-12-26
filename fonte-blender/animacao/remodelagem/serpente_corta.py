"""O que a SERPENTE tem abaixo do chão não aparece: apaga essas linhas dos quadros em que ela entra ou sai dele.
uso: python serpente_corta.py <pasta do render> [id] [ação,ação]     (entre o pixel_render e o atlas_novo)"""
import sys, os, json; import numpy as np
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(A, "..", "..", "pipeline"), os.path.join(A, "..", "..", "modelagem")]
import pixelB_style as ST
r = sys.argv[1]; n = 0; ID = (sys.argv[2:] or ["serpente"])[0]; AC = sys.argv[3].split(",") if len(sys.argv) > 3 else ("special", "serpente_irrompe", "serpente_arco")
for a in AC:
    for q in json.load(open(f"{r}/meta/{a}.json"))["quadros"]:
        f = f"{r}/raw/{q['arquivo'][:-4]}.npz"; z = dict(np.load(f, allow_pickle=True)); ch = (int(z["org"][1]) + 1) * int(z["ss"]); alfa = "alpha"
        if z[alfa].shape[0] <= ch or not z[alfa][ch:].any(): continue
        z[alfa][ch:] = 0; np.savez_compressed(f, **z); ST.save_png(f"{r}/frames/{q['arquivo']}", ST.stylize(ST.load_raw(f), ST.config(ID))); n += 1
print("CORTA OK", n, "quadros")
