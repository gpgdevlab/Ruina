import sys, numpy as np
sys.path.insert(0, "/home/ruina/work/scripts")
from bvh_plot import parse, fk
path, kind = sys.argv[1], sys.argv[2]
joints, data, ft = parse(path)
names = [j["name"] for j in joints]
idx = {n: names.index(n) for n in ("Hips", "Spine1", "LeftHand", "RightHand", "LeftFoot", "RightFoot", "Head")}
step = 2
P = np.array([fk(joints, data[f]) for f in range(0, len(data), step)])
def peaks(sig, thr, mind):
    out = []
    for i in range(1, len(sig) - 1):
        if sig[i] > thr and sig[i] >= sig[max(0, i - mind):i + mind].max(): out.append(i)
    return out
if kind == "punch":
    for h in ("LeftHand", "RightHand"):
        d = np.linalg.norm(P[:, idx[h]] - P[:, idx["Spine1"]], axis=1)
        pk = peaks(d, np.percentile(d, 85), 20)
        print(h, [(i * step, round(d[i], 1)) for i in pk][:25])
elif kind == "kick":
    for f in ("LeftFoot", "RightFoot"):
        hgt = P[:, idx[f], 1] - np.minimum(P[:, idx["LeftFoot"], 1], P[:, idx["RightFoot"], 1])
        pk = peaks(hgt, max(8, np.percentile(hgt, 90)), 30)
        print(f, [(i * step, round(hgt[i], 1)) for i in pk][:25])
elif kind == "move":
    hp = P[:, idx["Hips"]]
    print("hips height", np.round(hp[::30, 1], 1))
    print("hips x", np.round(hp[::30, 0], 1)); print("hips z", np.round(hp[::30, 2], 1))
