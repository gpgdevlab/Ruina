"""área visível da asa (px finais) por quadro, a partir dos passes crus (raw/*.npz). uso: python asa_area.py <raw_dir> [acoes]"""
import numpy as np, glob, os, sys, collections
d = sys.argv[1]; only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
R = collections.defaultdict(dict)
for f in sorted(glob.glob(d + "/*.npz")):
    nm = os.path.basename(f)[:-4]; an, i = nm.rsplit("_", 1)
    if only and an not in only: continue
    z = np.load(f); names = list(z["matnames"]); ss = int(z["ss"])
    ia = [k for k, n in enumerate(names) if "asa" in str(n)]
    m = np.isin(z["mat"], ia) & z["alpha"]
    R[an][int(i)] = m.sum() / ss / ss
worst_all = 0
for an, v in R.items():
    a = [v[i] for i in sorted(v)]
    rat = [max(a[i], a[i - 1]) / max(1, min(a[i], a[i - 1])) for i in range(1, len(a))]
    dif = [abs(a[i] - a[i - 1]) for i in range(1, len(a))]
    w = max(rat) if rat else 1
    print(f"{an:13s} min {min(a):4.0f} max {max(a):4.0f}  maior razão seguida {w:4.2f}  maior salto {max(dif) if dif else 0:4.0f}px  |", " ".join(f"{x:.0f}" for x in a))
