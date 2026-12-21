"""martelo.json: fica com 8 poses no sentido da ida e origem no centro da cabeça de ferro (rodar uma vez após o render)."""
import json, sys; sys.path.insert(0, r"C:\home\claude\pylib")
from PIL import Image
import numpy as np
j = json.load(open("atlas/martelo/martelo.json")); q = j["animacoes"]["giro"]["quadros"]
if len(q) == 9:
    im = np.array(Image.open("atlas/martelo/martelo_0.png").convert("RGBA")).astype(int); q = [q[8 - k] for k in range(8)]
    for f in q:
        x, y, w, h = f["rect"]; c = im[y:y + h, x:x + w]; m = (c[..., 3] > 0) & (c[..., 2] > c[..., 0] + 8) & (c[..., :3].sum(-1) > 120); ys, xs = np.nonzero(m)
        f["origem"] = [int(round(xs.mean())), int(round(ys.mean()))]; f["ossos"] = {}
    j["animacoes"]["giro"]["quadros"] = q; json.dump(j, open("atlas/martelo/martelo.json", "w"), separators=(",", ":"))
