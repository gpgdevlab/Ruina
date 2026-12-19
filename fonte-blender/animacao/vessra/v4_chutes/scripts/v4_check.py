"""prévia rápida (sem render): palitos na câmera do jogo + saltos por quadro (px a 63 px/m) das mãos, pés e bacia,
troca com a guarda e posição do pé que chuta. uso: ~/bvenv/bin/python v4_check.py -- acoes [saida.png]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v3_lib as L, v3_posekit as K, v4_poses as PZ
arm = L.open_src(); rig = K.Rig(arm); h = L.Helper(rig)
M = PZ.moves(h)
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
only = a[0].split(",") if a else ["kick_front", "kick_round", "crouch_kick", "jump_kick"]
out = a[1] if len(a) > 1 else "/root/anim4/vessra/prev/st_v4.png"
d, right, up = L.view_dirs()
PTS = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
GOLPE = {"kick_front": "foot_r", "kick_round": "foot_r", "crouch_kick": "foot_r", "jump_kick": "foot_r"}
def proj(v): return (v.dot(right) * 63, v.dot(up) * 63)
for nm in only:
    full = K.expand([(2 * g + 1, P, *e) for g, P, *e in M[nm]])
    n = int(full[-1][0]); fr = list(range(1, n + 1, 2))
    Hs = []
    for f in fr:
        _, _, H = rig.solve(K.sample(full, f)); Hs.append({k: proj(H[k]) for k in PTS + ["thigh_r", "calf_r", "head"]})
    print("==", nm, "quadros", len(fr))
    for i in range(1, len(Hs)):
        bad = [(k, math.dist(Hs[i][k], Hs[i - 1][k])) for k in PTS]
        s = " ".join("%s=%.1f" % (k[:6], x) for k, x in bad if x > 6)
        fx, fy = Hs[i]["foot_r"]; px_ = Hs[i]["pelvis"]
        flag = " !!" if any(x > 10 and k != GOLPE.get(nm) for k, x in bad) else ""
        print("  q%d pe_r=(%.0f,%.0f) pel=(%.0f,%.0f) cab_y=%.0f mL=(%.0f,%.0f) mR=(%.0f,%.0f) %s%s" % (i, fx, fy, px_[0], px_[1], Hs[i]["head"][1], *Hs[i]["hand_l"], *Hs[i]["hand_r"], s, flag))
L.stick_sheet(rig, M, out, scale=2, only=only)
print("OK", out)
