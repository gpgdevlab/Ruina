import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from cmp import frames
import json
A, N = sys.argv[1], sys.argv[2]
acts = json.load(open(N + "/calyx.json"))["animacoes"]
for a in acts:
    fa, fn = frames(A, a), frames(N, a); ds = []
    for k in range(max(len(fa), len(fn))):
        x = fa[min(k * len(fa) // max(len(fn), 1), len(fa) - 1)]; y = fn[k] if k < len(fn) else fn[-1]
        C = np.zeros((400, 400, 2), bool)
        for i, (f, o) in enumerate((x, y)):
            m = np.array(f)[..., 3] > 0; oy, ox = 200 - o[1], 200 - o[0]
            C[oy:oy + m.shape[0], ox:ox + m.shape[1], i] = m
        u = (C[..., 0] | C[..., 1]).sum(); ds.append((C[..., 0] ^ C[..., 1]).sum() / max(u, 1))
    print(f"{a:13s} quadros {len(fa):2d}->{len(fn):2d}  silhueta diferente: média {100*np.mean(ds):4.0f}%  máx {100*max(ds):4.0f}%")
