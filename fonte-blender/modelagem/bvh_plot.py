"""Plota quadros de um BVH (vista frontal) pra escolher trechos. uso: bvh_plot.py arquivo f0 f1 n out.png"""
import sys, numpy as np, math
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def parse(path):
    lines = open(path).read().split("\n"); i = 0
    joints = []; stack = []; chans = []
    while not lines[i].strip().startswith("MOTION"):
        t = lines[i].split()
        if t and t[0] in ("ROOT", "JOINT"):
            joints.append({"name": t[1], "parent": stack[-1] if stack else -1, "off": None, "ch": []})
            cur = len(joints) - 1
        elif t and t[0] == "End":
            joints.append({"name": "end", "parent": stack[-1], "off": None, "ch": []}); cur = len(joints) - 1
        elif t and t[0] == "{": stack.append(cur)
        elif t and t[0] == "}": stack.pop()
        elif t and t[0] == "OFFSET": joints[stack[-1]]["off"] = np.array([float(x) for x in t[1:4]])
        elif t and t[0] == "CHANNELS": joints[stack[-1]]["ch"] = t[2:]
        i += 1
    nf = int(lines[i + 1].split()[1]); ft = float(lines[i + 2].split()[2])
    data = np.array([[float(x) for x in l.split()] for l in lines[i + 3:i + 3 + nf] if l.strip()])
    return joints, data, ft
def R(axis, a):
    c, s = math.cos(a), math.sin(a)
    if axis == "X": return np.array([[1,0,0],[0,c,-s],[0,s,c]])
    if axis == "Y": return np.array([[c,0,s],[0,1,0],[-s,0,c]])
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def fk(joints, row):
    k = 0; P = []; M = []
    for j in joints:
        rot = np.eye(3); pos = j["off"].copy()
        for c in j["ch"]:
            v = row[k]; k += 1
            if c.endswith("position"): pos["XYZ".index(c[0])] = v if False else pos["XYZ".index(c[0])]
            if c.endswith("position"): pos["XYZ".index(c[0])] = v
            else: rot = rot @ R(c[0], math.radians(v))
        if j["parent"] < 0: M.append(rot); P.append(pos)
        else:
            pm = M[j["parent"]]; M.append(pm @ rot); P.append(P[j["parent"]] + pm @ j["off"])
    return np.array(P)
if __name__ == "__main__":
    path, f0, f1, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    view = sys.argv[6] if len(sys.argv) > 6 else "side"
    joints, data, ft = parse(path)
    f1 = min(f1, len(data) - 1)
    frames = np.linspace(f0, f1, n).astype(int)
    cols = min(n, 8); rows = (n + cols - 1) // cols
    fig, axs = plt.subplots(rows, cols, figsize=(cols * 1.6, rows * 2.4))
    for ax, f in zip(np.array(axs).flat, frames):
        P = fk(joints, data[f])
        h = 0 if view == "front" else 2
        for j, jj in enumerate(joints):
            if jj["parent"] >= 0:
                a, b = P[jj["parent"]], P[j]
                col = "r" if "Left" in jj["name"] or "LH" in jj["name"] else ("b" if "Right" in jj["name"] else "k")
                ax.plot([a[h], b[h]], [a[1], b[1]], col, lw=1.5)
        c = P[0]; ax.set_xlim(c[h] - 22, c[h] + 22); ax.set_ylim(-2, 40); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(str(f), fontsize=7)
    plt.tight_layout(); plt.savefig(out, dpi=70)
    print("frames", len(data), "ft", ft)
