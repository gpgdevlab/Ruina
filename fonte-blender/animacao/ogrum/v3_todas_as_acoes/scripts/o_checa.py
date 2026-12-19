"""checagem rápida sem render: projeta ossos na tela (63 px/m, yaw 20/pitch 6) e mede saltos entre quadros do jogo
(1 de cada 2), troca idle<->ação, giro do peito e comprimento de ossos.  uso: o_checa.py -- --blend X"""
import bpy, sys, math
sys.path.insert(0, "/home/ruina/work/scripts")
from mathutils import Vector
import sprite_common as S
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[a.index("--blend") + 1])
arm = bpy.data.objects["Ogrum"]; sc = bpy.context.scene
d, right, up = S.view_dirs()
K = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis", "head"]
def px(v): return (v.dot(right) * 63, v.dot(up) * 63)
def yaw(pb):
    R = pb.matrix.to_3x3() @ pb.bone.matrix_local.to_3x3().inverted()
    f = R @ Vector((0, -1, 0)); return math.degrees(math.atan2(-f.x, -f.y))
L0 = {b.name: b.length for b in arm.data.bones}
def pose(act, f):
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]; sc.frame_set(f)
    P = arm.pose.bones
    feet_min = min(P["foot_l"].head.z, P["foot_r"].head.z)
    out = {k: px(P[k].head) for k in K}
    lens = max(abs((P[b].tail - P[b].head).length / L0[b] - 1) for b in L0 if L0[b] > 0.02)
    SEG = [("head", "neck_01", 0.081), ("spine_03", "pelvis", 0.497)]
    for s_ in "lr":
        SEG += [("upperarm_" + s_, "lowerarm_" + s_, 0.028), ("lowerarm_" + s_, "hand_" + s_, 0.022),
                ("thigh_" + s_, "calf_" + s_, 0.100), ("calf_" + s_, "foot_" + s_, 0.061)]
    m = sum(w for *_, w in SEG)
    com = sum((P[a_].head + P[b_].head).dot(right) / 2 * w for a_, b_, w in SEG) / m
    ch = [P["foot_" + s_].head.dot(right) for s_ in "lr" if P["foot_" + s_].head.z < 0.16]
    fora = 0.0
    if ch: fora = max(min(ch) - 0.06 - com, com - max(ch) - 0.18, 0)
    out["_fora"] = fora
    return out, yaw(P["spine_03"]), lens
idle0, _, _ = pose(bpy.data.actions["idle"], 1)
cr0, _, _ = pose(bpy.data.actions["crouch"], 1)
jt, _, _ = pose(bpy.data.actions["jump"], 17)
REF = {"crouch": cr0, "crouch_block": cr0, "crouch_punch": cr0, "crouch_kick": cr0, "jump_kick": jt, "jump_punch": jt}
for act in sorted(bpy.data.actions, key=lambda x: x.name):
    n = int(act.frame_range[1]); fr = list(range(1, n + 1, 2))
    poses = [pose(act, f) for f in fr]
    ref = REF.get(act.name, idle0)
    big = []
    worst = (0, None); yw = [p[1] for p in poses]; ln = max(p[2] for p in poses)
    for i in range(1, len(poses)):
        for k in K:
            a0, b0 = poses[i - 1][0][k], poses[i][0][k]
            dd = math.hypot(a0[0] - b0[0], a0[1] - b0[1])
            if dd > worst[0]: worst = (dd, f"q{i-1}->{i} {k}")
            if dd > 10 and k != "head": big.append(f"{i-1}>{i}{k[0]}{k[-1]}:{dd:.0f}")
    fo = [f"q{i}:{p[0]['_fora']*100:.0f}" for i, p in enumerate(poses) if p[0]['_fora'] > 0.01]
    tr = max(math.hypot(poses[0][0][k][0] - ref[k][0], poses[0][0][k][1] - ref[k][1]) for k in K)
    tr2 = max(math.hypot(poses[-1][0][k][0] - ref[k][0], poses[-1][0][k][1] - ref[k][1]) for k in K)
    print(f"{act.name:13s} n={len(fr):2d} salto max {worst[0]:5.1f}px {worst[1]}  idle->q0 {tr:4.1f} fim->idle {tr2:4.1f}  peito yaw {min(yw):+.0f}..{max(yw):+.0f}  osso {ln*100:.1f}%\n      >10px: {' '.join(big)}  fora_base(cm): {' '.join(fo)}")
