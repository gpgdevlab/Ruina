import sys, numpy as np
sys.path.insert(0, "/home/ruina/work/scripts")
from bvh_plot import parse, fk
path = sys.argv[1]
joints, data, ft = parse(path)
names = [j["name"] for j in joints]
I = lambda n: names.index(n)
step = 4
P = np.array([fk(joints, data[f]) for f in range(0, len(data), step)])
dt = ft * step
hips = P[:, I("Hips")]; r = P[:, I("RightUpLeg")] - P[:, I("LeftUpLeg")]
r[:, 1] = 0; r /= np.linalg.norm(r, axis=1)[:, None]
fwd = np.cross(np.array([0, 1, 0]), r)  # up x right
v = np.gradient(hips, dt, axis=0)
vf = (v * fwd).sum(1)
k = int(0.25 / dt); vf_s = np.convolve(vf, np.ones(k) / k, mode="same")
hand = np.maximum(np.linalg.norm(P[:, I("LeftHand")] - P[:, I("Spine1")], axis=1),
                  np.linalg.norm(P[:, I("RightHand")] - P[:, I("Spine1")], axis=1))
hthr = np.percentile(hand, 70)
# janelas
def windows(sign):
    ok = (sign * vf_s > 6) & (hand < hthr)
    out = []; i = 0
    while i < len(ok):
        if ok[i]:
            j = i
            while j < len(ok) and ok[j]: j += 1
            if (j - i) * dt > 0.5: out.append((i * step, j * step, round((j - i) * dt, 2), round(float(np.mean(vf_s[i:j])), 1)))
            i = j
        else: i += 1
    return out
print("units/s ~ inches? hips height", round(float(np.median(hips[:,1])),1))
print("FWD", windows(1)[:15]); print("BACK", windows(-1)[:15])
ok = (np.abs(vf_s) < 3) & (hand < np.percentile(hand, 60))
i = 0; out = []
while i < len(ok):
    if ok[i]:
        j = i
        while j < len(ok) and ok[j]: j += 1
        if (j - i) * dt > 1.0: out.append((i * step, j * step, round((j - i) * dt, 2)))
        i = j
    else: i += 1
print("IDLE", out[:10])
