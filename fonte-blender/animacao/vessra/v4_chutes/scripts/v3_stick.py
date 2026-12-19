import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v3_lib as L, v3_posekit as K, v3_poses as PZ
arm = L.open_src()
rig = K.Rig(arm); h = L.Helper(rig)
print("LEN", {k: tuple(round(x, 3) for x in v) for k, v in rig.len.items()})
M = PZ.moves(h)
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
only = a[0].split(",") if a else None
out = a[1] if len(a) > 1 else "/root/anim4/vessra/prev/sticks.png"
Hg = h.heads(PZ.G)
print("G shoulders", {k: tuple(round(x, 3) for x in Hg[k]) for k in ("upperarm_r", "upperarm_l", "thigh_r", "thigh_l", "head", "spine_03")})
L.stick_sheet(rig, M, out, scale=2, only=only)
print("OK", out)
